#!/usr/bin/env python3
"""Screen Switch HF RC1 candidates against the rev 0.6 board and enclosure.

All distances are mm. See README.md for assumptions, data sources and scope.
"""
import argparse
import ast
import math
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
CASE = HERE.parent / 'enclosure'
KICAD = HERE.parents[1] / 'kicad'
PCB = KICAD / 'rig-iq/rig-iq.kicad_pcb'
DONOR = KICAD / 'rig-iq-rev07/rig-iq-rev07.kicad_pcb'
sys.dont_write_bytecode = True
sys.path.insert(0, str(CASE))
import pcbparse as pcb  # noqa: E402

# [DS] Fair-Rite 5943000301, uncoated, limiting dimensions.
OD, ID, DEPTH = 12.95, 6.95, 4.90
# [EST] Allow one build per outside face, one bond line between adjacent cores.
BUILD, BOND, LIFT, STUB = 0.60, 0.20, 1.00, 1.80
# [DS] Omron max height plus [EST] assembly allowance.
RELAY_H = 5.40 + 0.60


def case_parameters():
    """Read literal dimensions without importing the solid modelling stack."""
    tree = ast.parse((CASE / 'enclosure.py').read_text(encoding='utf-8'))
    return {s.targets[0].id: s.value.value for s in tree.body
            if isinstance(s, ast.Assign) and isinstance(s.value, ast.Constant)
            and isinstance(s.targets[0], ast.Name)}


def mesh(path):
    data = path.read_bytes()
    count, = struct.unpack_from('<I', data, 80)
    if len(data) != 84 + 50 * count:
        raise ValueError(f'{path}: expected binary STL in assembly coordinates')
    for row in struct.iter_unpack('<12x9f2x', data[84:]):
        yield row[:3], row[3:6], row[6:]


def clipped_z(triangles, box):
    """Z range on STL surfaces above the closed XY rectangle, incl. sloped faces."""
    x0, y0, x1, y1 = box
    lo, hi = math.inf, -math.inf
    for poly in triangles:
        for axis, bound, sign in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
            out = []
            a = poly[-1]
            da = sign * (a[axis] - bound)
            for b in poly:
                db = sign * (b[axis] - bound)
                if (da < 0) != (db < 0):
                    t = da / (da - db)
                    out.append(tuple(p + t * (q - p) for p, q in zip(a, b)))
                if db >= 0:
                    out.append(b)
                a, da = b, db
            if not out:
                break
            poly = out
        else:
            for _, _, z in poly:
                lo, hi = min(lo, z), max(hi, z)
    if lo > hi:
        raise ValueError(f'No mesh surface above {box}')
    return lo, hi


def footprints(path):
    return {fp['ref']: fp for fp in pcb.load(path)['footprints']}


def pad_map(path, ref):
    """Pad locations in the footprint frame, preserving numbers and drill sizes."""
    root = pcb.parse_sexp(path.read_text(encoding='utf-8'))
    fp, = [f for f in pcb.children(root, 'footprint')
           if ['Reference', ref] in [p[1:3] for p in pcb.children(f, 'property')]]
    result = {}
    for pad in pcb.children(fp, 'pad'):
        x, y = map(float, pcb.child(pad, 'at')[1:3])
        drill = pcb.child(pad, 'drill')
        result[pad[1]] = x, y, float(drill[1]) if drill else None
    return result


def rectangle(x, y, w, h):
    return x - w/2, y - h/2, x + w/2, y + h/2


def gap(a, b):
    """Euclidean separation, negative minimum translation for intersecting boxes."""
    dx, dy = [max(a[i] - b[i+2], b[i] - a[i+2]) for i in (0, 1)]
    return math.hypot(max(dx, 0), max(dy, 0)) if max(dx, dy) > 0 else max(dx, dy)


def nearest(box, obstacles, exclude=()):
    return min((gap(box, fp['courtyard']), ref) for ref, fp in obstacles.items()
               if fp['courtyard'] and ref not in exclude)


def dimensions(n):
    return n * DEPTH + (n - 1) * BOND + 2 * BUILD, OD + 2 * BUILD, OD + 2 * BUILD + LIFT


class Screen:
    def __init__(self):
        p = case_parameters()
        self.bottom = p['FLOOR'] + p['STANDOFF']
        self.top = self.bottom + p['PCB_T']
        self.outline = pcb.load(PCB)['outline']
        x0, y0, x1, y1 = self.outline
        self.cx, self.cy = (x0+x1)/2, (y0+y1)/2
        self.outer = (x1-x0 + 2*(p['FLANGE_T'] + p['GAP_X'] + p['WALL']),
                      y1-y0 + 2*(p['GAP_Y'] + p['WALL']),
                      self.top + p['HEADROOM'] + p['LID_T'])
        self.lid = list(mesh(CASE / 'out/rig-iq-lid.stl'))
        self.base = list(mesh(CASE / 'out/rig-iq-base.stl'))
        self.parts, self.donors = footprints(PCB), footprints(DONOR)
        self.pads = {1: pad_map(PCB, 'T1'), 2: pad_map(DONOR, 'T302')}

    def frame(self, box):
        x0, y0, x1, y1 = box
        return x0-self.cx, self.cy-y1, x1-self.cx, self.cy-y0

    def lid_gap(self, box, height):
        return clipped_z(self.lid, self.frame(box))[0] - self.top - height

    def leads(self, ref, n, base=None):
        fp = self.parts[ref]
        for k, (u, v, d) in self.pads[n].items():
            x, y = pcb._xform(fp['x'], fp['y'], fp['rot'], u, v)
            box = rectangle(x, y, d, d)
            yield k, x, y, self.bottom - clipped_z(self.base if base is None else base, self.frame(box))[1] - STUB

    def relay(self):
        """Place relay so pad 6 aligns with SDR Y. Also try a remote reserve."""
        x0, y0, x1, y1 = self.donors['K1001']['courtyard']
        dx, dy, _ = pad_map(DONOR, 'K1001')['6']
        j = self.parts['J4']
        for x, y in ((169., j['y']-dy), (167., 130.)):
            box = rectangle(x, y, x1-x0, y1-y0)
            yield x, y, box, math.hypot(j['x']-x-dx, j['y']-y-dy)


def bounds(triangles):
    return tuple(fn(point[i] for tri in triangles for point in tri)
                 for fn in (min, max) for i in range(3))


def check_base(s, base):
    """Require same outer spans and full standoff space at both lead patterns."""
    if any(abs(a-b) > 0.05 for a, b in zip(bounds(s.base), bounds(base))):
        raise ValueError('Base XYZ limits changed or mesh is in a different frame')
    floor = case_parameters()['FLOOR']
    errors = []
    for ref in ('T1', 'T2'):
        for n in (1, 2):
            for k, x, y, g in s.leads(ref, n, base):
                z = s.bottom - g - STUB
                if abs(z-floor) > 0.05:
                    errors.append(f'{ref}.{k} x{n} at ({x:.1f},{y:.1f}) reaches Z {z:.2f}')
    return errors


def reliefs(s):
    """Apply the same underside allowance as enclosure.bottom_keepouts()."""
    extra = case_parameters()['THT_KEEPOUT']
    for ref in ('T1', 'T2'):
        fp = s.parts[ref]
        for k, (u, v, drill) in s.pads[2].items():
            if s.pads[1][k] == (u, v, drill):
                continue
            x, y = pcb._xform(fp['x'], fp['y'], fp['rot'], u, v)
            yield f'{ref}.{k}', x-s.cx, s.cy-y, drill/2 + extra


def write_scad(s, path):
    """Non-destructive OpenSCAD overlay. Keep the floor intact."""
    base = Path(os.path.relpath(CASE / 'out/rig-iq-base.stl', path.resolve().parent))
    floor = case_parameters()['FLOOR']
    with path.open('x', encoding='utf-8') as out:
        print('// Switch HF RC1 base relief, mm in assembly coordinates', file=out)
        print('difference() {', file=out)
        print(f'  import("{base.as_posix()}");', file=out)
        for name, x, y, radius in reliefs(s):
            print(f'  // {name}', file=out)
            print(f'  translate([{x:.3f}, {y:.3f}, {floor:.3f}]) '
                  f'cylinder(h={s.bottom-floor+0.2:.3f}, r={radius:.3f}, $fn=96);', file=out)
        print('}', file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-scad', type=Path, help='create a local OpenSCAD cut overlay')
    parser.add_argument('--verify-base', type=Path, help='check a corrected binary STL')
    args = parser.parse_args()
    s = Screen()
    if args.write_scad:
        write_scad(s, args.write_scad)
    if args.verify_base:
        errors = check_base(s, list(mesh(args.verify_base)))
        if errors:
            raise SystemExit('Base clearance failed\n' + '\n'.join(errors))
        print('Base XYZ bounds and both lead patterns pass the mesh screen.')
        return
    print('All lengths in mm. Negative gaps flag possible interference.')
    print('Board XY bounds', s.outline, 'case', ' x '.join(f'{v:.2f}' for v in s.outer))
    for n, pads in s.pads.items():
        depth, width, h = dimensions(n)
        print(f'\n{n} core(s) each, wound depth/width/installed height {depth:.2f}/{width:.2f}/{h:.2f}')
        print(f'Wound bore {ID - 2*BUILD:.2f}, face to coax pad centre {abs(pads["1"][0]) - depth/2:.2f}')
        print('Pad centres in local axes (X, Y, drill)', pads)
        for ref in ('T1', 'T2'):
            fp = s.parts[ref]
            box = rectangle(fp['x'], fp['y'], depth, width)
            cy = fp['courtyard']
            inset = min(box[0]-cy[0], box[1]-cy[1], cy[2]-box[2], cy[3]-box[3])
            dist, other = nearest(cy, s.parts, (ref,))
            print(f'{ref} body inset {inset:.3f}, adjacent courtyard {other} {dist:.2f}, '
                  f'body to lid {s.lid_gap(box,h):.2f}, full courtyard to lid {s.lid_gap(cy,h):.2f}')
            print('  stub to base by pad', ', '.join(
                f'{k} ({x:.1f},{y:.1f}) {g:.2f}' for k,x,y,g in s.leads(ref,n)))
    for x, y, box, dist in s.relay():
        clashes = sorted(r for r,f in s.parts.items() if f['courtyard'] and gap(box,f['courtyard']) <= 0)
        margin, other = nearest(box, s.parts, clashes)
        print(f'\nRelay ({x:.1f},{y:.1f}), courtyard {box}, lid gap {s.lid_gap(box,RELAY_H):.2f}, '
              f'pad 6 to J4.1 {dist:.2f}, clashes {clashes}, next {other} {margin:.2f}')


if __name__ == '__main__':
    main()

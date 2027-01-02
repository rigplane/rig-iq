#!/usr/bin/env python3
"""Move a non-fastener hold-down on a copy of the compact lid. No PCB edits."""
import argparse
from collections import Counter
from pathlib import Path
import tempfile

from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse

import relay_fit as layout
import trial_base as cad
from trial_base import fit, require

NAME = 'switch-hf-rc1-relay-lid-trial'


def cylinder(screen, point, radius, z1, z2):
    x0, y0 = screen.outline[:2]
    axis = cad.gp_Ax2(cad.gp_Pnt(point[0]+x0-screen.cx, screen.cy-point[1]-y0, z1),
                      cad.gp_Dir(0, 0, 1))
    return cad.BRepPrimAPI_MakeCylinder(axis, radius, z2-z1).Shape()


def build(directory):
    s = fit.Screen()
    pars = fit.case_parameters()
    original = cad.read_step(fit.CASE / 'out/rig-iq-lid.step')
    ceiling = s.top + pars['HEADROOM']
    pin_z = s.top + pars['PIN_GAP']
    radius = pars['PIN_D']/2
    cut_z = ceiling-pars['LID_RIB_D']
    tool = cylinder(s, layout.OLD_PIN, radius+.01, pin_z-.1, cut_z)
    cut = cad.BRepAlgoAPI_Cut(original, tool)
    require(cut.IsDone(), 'Pin cut failed')
    drop = cad.volume(original)-cad.volume(cut.Shape())
    require(abs(drop-3.14159265359*radius**2*(cut_z-pin_z)) < .01, 'Old pin removal mismatch')
    pin = cylinder(s, layout.NEW_PIN, radius, pin_z, ceiling+.01)
    add = BRepAlgoAPI_Fuse(cut.Shape(), pin)
    require(add.IsDone(), 'Pin relocation failed')
    result = add.Shape()
    cad.valid_solid(result, 'Updated lid')
    step, stl = [directory / (NAME + ext) for ext in ('.step', '.stl')]
    writer = cad.STEPControl_Writer()
    require(writer.Transfer(result, cad.STEPControl_AsIs) == cad.IFSelect_RetDone, 'STEP transfer')
    require(writer.Write(str(step)) == cad.IFSelect_RetDone, 'STEP write')
    check = cad.read_step(step)
    delta = max(abs(a-b) for a,b in zip(cad.extents(original),cad.extents(check)))
    require(delta < .0001, 'Outer dimensions changed')
    require(abs(cad.volume(check)-cad.volume(result)) < .001, 'Volume mismatch')
    mesh = cad.BRepMesh_IncrementalMesh(check, .02, False, .15, False)
    require(mesh.IsDone(), 'Meshing failed')
    export = cad.StlAPI_Writer()
    export.ASCIIMode = False
    require(export.Write(check,str(stl)), 'STL export failed')
    s.lid = list(fit.mesh(stl))
    edges = Counter((a,b) for t in s.lid for a,b in zip(t,t[1:]+t[:1]))
    require(all(a != b and n == 1 and edges[b,a] == 1 for (a,b),n in edges.items()),
            'STL edge mismatch')
    base, new, old, pairs, gaps, edge = layout.compare(s)
    require(min(gaps.values()) > 1 and min(old)[0] > 0 and min(pairs)[0] > 0 and edge > 0,
            'Clearance failure')
    for ref in ('T1','T2'):
        require(s.lid_gap(s.parts[ref]['courtyard'],fit.dimensions(2)[2]) > 1, 'Transformer clash')
    xy = layout.NEW_PIN
    clear = min(fit.gap(xy+xy,b) for b in [*base.values(), *new.values()])
    require(clear >= pars['PIN_CLEAR'], 'Component near new pin')
    new_pt = fit.rectangle(xy[0]+s.outline[0],xy[1]+s.outline[1],1,1)
    require(abs(s.lid_gap(new_pt,0)-pars['PIN_GAP']) < .001, 'Pin does not reach PCB')
    print(f'Valid solid. Bounds delta {delta:.6f} mm. STL {len(s.lid)} triangles.')
    print(f'K901 {gaps["K901"]:.2f}, K1001 {gaps["K1001"]:.2f}, '
          f'min. reserve {min(gaps.values()):.2f}, pin centre to courtyard {clear:.2f} mm.')
    return step, stl


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    folder = parser.parse_args().directory.resolve()
    require(not folder.is_relative_to(fit.HERE.parents[1]), 'Use a new directory outside checkout')
    folder.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for item in build(Path(tmp)):
            item.rename(folder / item.name)

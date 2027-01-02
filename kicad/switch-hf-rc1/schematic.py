"""Generate only the external-SDR HF prototype. Run in a fresh Python process."""
import csv
import os
from pathlib import Path
import sys
import uuid

import design as D
import gen_rev07_sch as G

NAME = 'switch-hf-rc1'
HERE = D.HERE
DONOR = HERE.parent / 'rig-iq-rev07'
SHARE = Path(os.environ.get('KICAD_SHARE', '/usr/share/kicad'))
NS = uuid.UUID('76cb7786-7353-4440-973a-04ce4918da98')


def title(text):
    return ['title_block', ['title', G.q('rig-iq Switch HF / ' + text)],
            ['date', G.q('2027-01-02')], ['rev', G.q('RC1-D study')], ['company', G.q('rig-iq')]]


def libraries():
    local = HERE / 'rc1.pretty'
    local.mkdir(exist_ok=True)
    body = ''.join(G.pad(i, x, y, 1.8, .8) for x, nums in ((-3.5, '1234'), (3.5, '8765'))
                   for i, y in zip(nums, (-3.8, -.6, 1.6, 3.8)))
    body += """
 (fp_rect (start -4.65 -5.25) (end 4.65 5.25) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))
 (fp_rect (start -3.25 -5) (end 3.25 5) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))
 (fp_line (start -3.2 -4.8) (end 3.2 -4.8) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))
 (fp_line (start -3.2 4.8) (end 3.2 4.8) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))
 (fp_circle (center -4 -4.81) (end -3.8 -4.81) (stroke (width 0.15) (type solid)) (fill yes) (layer "F.SilkS"))
"""
    (local/'G6K-2F-Y.kicad_mod').write_text(G.mod('G6K-2F-Y', 'Omron G6K-2F-Y, physical pin numbers', body))
    # Compact connector land centres match the USB hardware on the existing board.
    # Trim only the printed side markings to stay within the board edge.
    usb = """
 (fp_rect (start -5.32 -5.27) (end 5.32 4.15) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))
 (fp_rect (start -4.47 -3.45) (end 4.47 3.9) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))
"""
    for sign in (-1, 1):
        usb += f' (pad "" np_thru_hole circle (at {2.89*sign} -2.6) (size 0.65 0.65) (drill 0.65) (layers "*.Cu" "*.Mask"))\n'
        for y, h, slot in [(-3.13,2.1,1.7),(1.05,1.6,1.2)]:
            usb += f' (pad "SH" thru_hole oval (at {4.32*sign} {y}) (size 1 {h}) (drill oval 0.6 {slot}) (layers "*.Cu" "*.Mask"))\n'
        for y1,y2 in [(-1.9,.1),(2,3.3)]:
            usb += f' (fp_line (start {4.7*sign} {y1}) (end {4.7*sign} {y2}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))\n'
    for row, xs in [('A',[-3.25,-2.45,-1.25,-.25,.25,1.25,2.45,3.25]),
                    ('B',[3.25,2.45,1.75,.75,-.75,-1.75,-2.45,-3.25])]:
        for i,x in zip([1,4,5,6,7,8,9,12],xs):
            w = .6 if abs(x)>2 else .3
            usb += f' (pad "{row}{i}" smd roundrect (at {x} -4.045) (size {w} 1.45) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio 0.25))\n'
    (local/'Type-C-31-M-12.kicad_mod').write_text(G.mod('Type-C-31-M-12', 'USB 2.0 Type-C, edge silk', usb))
    supervisor = G.symbol('TLV803EA', 'U', 'Open-drain supervisor, standard DBZ',
                          'Package_TO_SOT_SMD:SOT-23', 'https://www.ti.com/lit/ds/symlink/tlv803e.pdf',
                          [G.rect(-7.62, 5.08, 7.62, -5.08)], [
                              G.pin('power_in', -10.16, 2.54, 0, 'VDD', '3'),
                              G.pin('power_in', -10.16, -2.54, 0, 'GND', '1'),
                              G.pin('open_collector', 10.16, 0, 180, '~{RESET}', '2')])
    relay = G.symbol('G6K', 'K', 'Omron G6K-2F-Y, de-energized state', 'rc1:G6K-2F-Y',
                     'https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf',
                     [G.rect(-10.16, 11.43, 10.16, -11.43)], [
                         G.pin('passive', -12.7, y, 0, name, num)
                         for num, y, name in zip('1234', [7.62, 2.54, -2.54, -7.62], ['Coil+', 'NC1', 'C1', 'NO1'])
                     ] + [
                         G.pin('passive', 12.7, y, 180, name, num)
                         for num, y, name in zip('8765', [7.62, 2.54, -2.54, -7.62], ['Coil-', 'NC2', 'C2', 'NO2'])
                     ])
    extra = D.inhibit.symbols(G) | D.detector.symbols(G)
    (HERE/'rc1.kicad_sym').write_text(G.dump(['kicad_symbol_lib', ['version','20241209'],
        ['generator', G.q('rc1')], supervisor, relay, *extra.values()])+'\n')
    G._libs['rc1'] = {'TLV803EA': supervisor, 'G6K': relay, **extra}
    for key, fn, suffix in [('sym','symbols','kicad_sym'), ('fp','footprints','pretty')]:
        table = (DONOR/(key+'-lib-table')).read_text().replace('${KIPRJMOD}/','${KIPRJMOD}/../rig-iq-rev07/')
        (HERE/(key+'-lib-table')).write_text(table.rstrip()[:-1] +
            '  (lib (name "rc1")(type "KiCad")(uri "${KIPRJMOD}/rc1.'+suffix+'")(options "")(descr "HF RC1"))\n)\n')


def configure():
    G.PRJ, G.D, G.NAME, G.SHARE, G.NS, G.title_block = HERE, D, NAME, SHARE, NS, title
    # Use existing pinned symbol definitions for the donors. Never regenerate the other projects.
    cache = {}
    for path in [G.OLD/'rig-iq.kicad_sch', *sorted(DONOR.glob('*.kicad_sch'))]:
        for sym in G.kids(G.kid(G.parse(path.read_text()), 'lib_symbols'), 'symbol'):
            cache[str(sym[1])] = sym
    orig = G.flat_symbol
    G.flat_symbol = lambda lib: cache.get(lib) or orig(lib)


def emit():
    configure()
    libraries()
    G.emit_sheets()
    with (HERE/'population.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Reference','Value','Footprint','MPN','Part ID','Process'])
        for ref,p in sorted(D.ALL.items()):
            proc = 'Pads' if not p.bom else 'Through hole' if ref in ('T301','T302','J701') else 'SMT'
            w.writerow([ref,p.value,p.fp,p.mpn,p.lcsc,proc])


if __name__ == '__main__':
    if len(sys.argv) == 2:
        G.D = D
        raise SystemExit(G.check_netlist(sys.argv[1]))
    emit()

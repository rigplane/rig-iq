"""Check the actual donor outputs, then screen the proposed panel envelopes."""
import csv
import unittest
from pathlib import Path
from xml.etree import ElementTree

import check_fit as fit


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


class TestDonor(unittest.TestCase):
    def test_assembly_variants(self):
        root = fit.DONOR.parent
        for rf in ('HF', 'VU', 'D4', 'D1'):
            for suffix in ('', '-Lite', '-Wide'):
                model = rf + suffix
                with self.subTest(model=model):
                    prefix = 'rig-iq-rev07-' + model
                    bom = rows(root / 'output' / ('bom-' + model + '.csv'))
                    jf = rows(root / 'fab' / (prefix + '-bom-jlc.csv'))
                    cpl = rows(root / 'fab' / (prefix + '-cpl-jlc.csv'))
                    parts = {r: row for row in bom for r in row['Ref'].split(',')}
                    self.assertEqual(parts['K1001']['MPN'], 'G6K-2F-Y-TR DC5')
                    self.assertEqual(parts['U801']['MPN'], 'PE42540G-Z')
                    jlc = [r.strip() for row in jf for r in row['Designator'].split(',')]
                    placements = [row['Designator'] for row in cpl]
                    for ref in ('K1001 U801 Q1001 C1002 D1002 C1003 R1006 R1008 '
                                'R1009 R1010 D1001 D1003 D1004 D1005').split():
                        self.assertIn(ref, parts)
                        self.assertEqual(jlc.count(ref), 1, ref)
                        self.assertEqual(placements.count(ref), 1, ref)

    def test_relay_nets_on_pcb(self):
        pcb = fit.pcb
        tree = pcb.parse_sexp(fit.DONOR.read_text(encoding='utf-8'))
        nets = {}
        for fp in pcb.children(tree, 'footprint'):
            ref = next(p[2] for p in pcb.children(fp, 'property') if p[1] == 'Reference')
            nets[ref] = {p[1]: pcb.child(p, 'net')[1] for p in pcb.children(fp, 'pad')
                         if pcb.child(p, 'net')}
        fs, out, coil = '/output/FS_NODE', '/output/SDR_OUT', '/output/RLY_COIL'
        self.assertEqual(nets['K1001'], {
            '1': '+5V', '2': 'GND', '3': fs, '4': 'unconnected-(K1001-Pad4)',
            '5': 'unconnected-(K1001-Pad5)', '6': fs, '7': 'GND', '8': coil})
        self.assertEqual(nets['Q1001']['3'], coil)
        self.assertEqual(nets['R1006']['2'], fs)
        self.assertEqual(nets['C1003'], {'1': fs, '2': out})
        self.assertEqual(nets['J1001']['1'], out)
        for diode in ('D1001', 'D1003', 'D1004', 'D1005'):
            self.assertEqual(set(nets[diode].values()), {fs, 'GND'})
        self.assertNotIn('K1001', fit.footprints(fit.PCB))


class TestPanel(unittest.TestCase):
    def test_envelopes(self):
        import panel
        for source, width, short, long, clearance in (
                (fit.PCB, 80, 100, 116, .67), (fit.DONOR, 100, 144, 160, 1.25)):
            for depth, height in ((panel.SHORT, short), (panel.LONG, long)):
                p = panel.Panel(source, depth)
                self.assertEqual((p.size[0], p.height), (width, height))
                (gap, _, _), launch = p.clearance()
                self.assertAlmostEqual(gap, clearance)
                self.assertGreaterEqual(launch, .5)
                self.assertEqual(len(set(p.lanes)), 4)
                self.assertGreaterEqual(depth-2*panel.LAUNCH[1], 14)
                for x in p.lanes:
                    self.assertGreaterEqual(min(x, width-x), panel.LAUNCH[0])
                for xs in p.tabs:
                    for x in xs:
                        self.assertGreaterEqual(min(x, width-x), panel.CUT[0]/2)
                for x, y in p.fiducials():
                    self.assertAlmostEqual(min(y, height-y), 3.85)
                    self.assertGreater(min(x, width-x), 6)

    def test_panel_limit_includes_rails_and_routing(self):
        import panel
        self.assertTrue(panel.fits_limit(100, 100))
        self.assertFalse(panel.fits_limit(100.01, 80))
        self.assertFalse(panel.fits_limit(80, 100.01))
        choices = [panel.Panel(src, depth) for src in (fit.PCB, fit.DONOR)
                   for depth in (panel.SHORT, panel.LONG)]
        self.assertEqual([p for p in choices if p.within_limit], [panel.Panel(fit.PCB)])
        self.assertEqual(panel.Panel(fit.PCB).separate_main, (80, 72))
        self.assertTrue(panel.fits_limit(*panel.Panel(fit.PCB).separate_main))
        self.assertFalse(panel.fits_limit(*panel.Panel(fit.DONOR).separate_main))

    def test_drawing_matches_source(self):
        import panel
        expected = panel.drawing()
        ElementTree.fromstring(expected)
        self.assertEqual(expected, Path(__file__).with_name('panel.svg').read_text(encoding='utf-8'))

    def test_nominal_comparison(self):
        here = Path(__file__).resolve().parent
        data = here.parents[1] / 'sim/switch_hf_rc1/limiter'
        rx = rows(data / 'limiter_rx.csv')
        cw = rows(data / 'limiter_cw.csv')
        table = (here / 'PANEL.md').read_text(encoding='utf-8').split('## All modeled alternatives')[1]
        actual = [line for line in table.splitlines() if line.startswith('| ')][1:]
        expected = []
        for row in rx:
            if row['case'] != 'nom':
                continue
            name = row['design']
            level = max(float(r['output_dBm']) for r in cw
                        if r['design'] == name and r['case'] == 'nom'
                        and float(r['input_dBm']) == 30 and float(r['load_ohm']) == 50)
            expected.append(f"| {name} | {float(row['loss_dB']):.3f} | "
                            f"{float(row['return_dB']):.2f} | {level:+.2f} |")
        self.assertEqual(actual, expected)

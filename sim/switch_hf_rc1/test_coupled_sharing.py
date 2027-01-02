"""Check multi-device TAP wiring, transient windows and simultaneous sharing."""
from dataclasses import replace
from shutil import which
import unittest

import coupled as hf
import coupled_sharing as sharing


class Bank(unittest.TestCase):
    def test_mixed(self):
        for n in (4, 6, 8, 12):
            net = hf.deck(hf.Run(state='rx'), tap_count=n)
            self.assertEqual(net.count('.meas tran ptap'), n)
            self.assertEqual(net.count('.meas tran pfs'), 4)
            self.assertEqual(net.count('IS=2.4e-07'), 2)
            self.assertEqual(net.count('IS=8.6e-09'), n//2)
        with self.assertRaises(ValueError):
            hf.bank('tap', 'mixed', 7)

    def test_perturbations(self):
        q = sharing.Stress(12, .99, 54, 0, pad_pct=(-1, 1, -1), arm=8.2, r612=18000)
        for r, expected in zip(q.pad(), (8.118, 393.9, 8.118)):
            self.assertAlmostEqual(r, expected)
        self.assertIn('R612 div 0 18000.0', sharing.circuit(q))
        self.assertIn('Rsw tap 0 1meg', sharing.circuit(q))
        with self.assertRaises(ValueError):
            replace(q, cycles=8).run()
        with self.assertRaises(ValueError):
            replace(q, pad_pct=(0, 2, 1)).pad()

    def test_coverage(self):
        for name, expected in [('phase', 384), ('candidate', 96), ('heat', 128), ('fine', 744),
                               ('confirm', 12), ('opposite', 248), ('between', 192), ('divider', 6)]:
            cases = list(sharing.sweep(name))
            self.assertEqual(len(set(cases)), expected)
            targets = {'between': {.75, .9, .95, .975}, 'opposite': {.975, .99}}
            self.assertEqual({q.gamma for q in cases}, targets.get(name, {.5, .99}))
            self.assertEqual({q.mhz for q in cases}, {1.8} if name == 'divider' else {1.8, 54})

    def test_preserve_joint_cases(self):
        first = dict(n=12, gamma=.99, mhz=1.8, arm=8.2, r612=18000, peak_mA=106, end_mA=94)
        last = dict(first, peak_mA=95, end_mA=95)
        rows = list(sharing.select('candidate', [first, last, dict(first, peak_mA=100)]))
        self.assertEqual(rows, [dict(profile='candidate', **r) for r in (first, last)])


@unittest.skipUnless(which('ngspice'), 'requires ngspice')
class Currents(unittest.TestCase):
    def test_simultaneous(self):
        q = sharing.Stress(12, .99, 1.8, 30, case='weak_hot', pad_pct=(-1, 1, -1),
                           arm=8.2, r612=18000)
        row = sharing.simulate(q)
        self.assertGreater(row['start_mA'], row['end_mA'])
        self.assertAlmostEqual(row['peak_mA'], 106.52, delta=.5)
        self.assertGreater(row['start_mA'], row['start_peer_mA'])
        for part in ('start', 'end'):
            # At the 1.8 MHz extrema the reverse displacement residual is tiny.
            estimate = row[part+'_mA'] + 5*row[part+'_peer_mA']
            self.assertAlmostEqual(estimate, row[part+'_bank_mA'], delta=.1)
        refined = sharing.simulate(replace(q, points=144, cycles=32))
        for key in ('peak_mA', 'end_mA', 'pkg_mW', 'R806_mW', 'R808_mW'):
            self.assertAlmostEqual(row[key], refined[key], delta=.02*refined[key])

    def test_equal_sharing_and_endpoint(self):
        q = sharing.Stress(4, .5, 1.8, 270)
        row = sharing.simulate(q)
        self.assertGreater(row['end_mA'], 100)
        equal = sharing.simulate(replace(q, n=8, bat='nom'))
        self.assertAlmostEqual(equal['end_share_pct'], 25, delta=.02)


if __name__ == '__main__':
    unittest.main()

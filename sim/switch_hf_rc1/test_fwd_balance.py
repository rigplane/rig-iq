"""Offline tests for the RC1-D sensitivity model. No ngspice required."""
import cmath
import itertools
import math
import unittest

import fwd_balance as m


class BalanceTests(unittest.TestCase):
    def test_selected_against_ngspice(self):
        import csv
        from pathlib import Path
        with Path(__file__).with_name("coupled_ac.csv").open() as source:
            ref, = (row for row in csv.DictReader(source) if row['pad']=='RC1D')
        row = m.evaluate((200, 210, 210, 210))
        for a,b in [('ANT_SDR_min_dB','ANT_J1001_min_dB'),('ANT_SDR_max_dB','ANT_J1001_max_dB'),
                    ('nom_min_D_dB','directivity_min_dB'),('through_loss_max_dB','through_loss_max_dB'),
                    ('return_loss_min_dB','through_RL_min_dB')]:
            self.assertAlmostEqual(row[a],float(ref[b]),delta=1e-6)

    def test_real_ratio_matches_nodal_solution(self):
        for f, bank, k1, stress in itertools.product(
                (1.8, 14.1, 54), (47.5, 50, 51.85185, 52.5), (0.096, 0.1, 0.103), (-1, 0, 1)):
            signals = m.response(f, bank, k1, stress)
            y = 50 * (1 / bank + m.detector_admittance(f, stress))
            null = -m.db(m.leakage(y, k1 / m.K2))
            self.assertAlmostEqual(signals.ant_sdr_db - signals.radio_sdr_db, null, places=9)

    def test_physical_resistor_corners(self):
        # Independently vary four resistors and sample gain/phase interiors.
        # Spot-check that no sampled interior is worse than endpoint screen.
        parts = (200, 210, 210, 210)
        screen = m.worst(m.parallel(parts), stresses=(-1, 0, 1))
        loads = {m.parallel(tuple(x * t for x, t in zip(parts, signs)))
                 for signs in itertools.product((0.99, 1.0, 1.01), repeat=4)}
        ratios = [cmath.rect(10**(g / 20), math.radians(p))
                  for g, p in itertools.product((-.1, -.05, 0, .05, .1), (-1, -.5, 0, .5, 1))]
        lowest = min(-m.db(m.leakage(50 / z + 50 * m.detector_admittance(f, s), r))
                     for z, f, s, r in itertools.product(loads, (1.8, 9.7, 14.1, 30, 54), (-1, 0, 1), ratios))
        self.assertAlmostEqual(screen.db, lowest, places=8)
        self.assertEqual(screen.mhz, 54)
        self.assertEqual(screen.stress, -1)
        self.assertAlmostEqual(screen.db, 32.04567949, places=6)

    def test_35_mixes_and_shortlist(self):
        rows = [(m.worst(m.parallel(p)).db, p)
                for p in itertools.combinations_with_replacement((200, 205, 210, 215), 4)]
        self.assertEqual(len(rows), 35)
        self.assertEqual(max(rows)[1], (205, 205, 210, 210))
        shortlist = [row for row in rows if set(row[1]) <= {200, 210}]
        self.assertEqual(max(shortlist)[1], (200, 210, 210, 210))
        self.assertLess(max(rows)[0] - max(shortlist)[0], 0.04)
        self.assertLess(m.worst(50).db, 30)
        self.assertGreater(m.worst(52.5).db, 30)
        self.assertAlmostEqual(m.worst(52.5).mhz, 9.7)

    def test_weak_signal(self):
        for mhz in m.FREQUENCIES:
            ref = m.response(mhz, 50)
            case = m.response(mhz, m.parallel((200, 210, 210, 210)))
            self.assertTrue(0.0133 < case.ant_sdr_db - ref.ant_sdr_db < 0.0141)
            self.assertTrue(0.1669 < case.radio_fwd_db - ref.radio_fwd_db < 0.1701)

    def test_invalid(self):
        for bank in ((200,), (200, 200, 200, -1), (200, 200, 200, math.nan)):
            with self.assertRaises(ValueError):
                m.parallel(bank)
        with self.assertRaises(ValueError):
            m.worst(50, pct=100)


if __name__ == "__main__":
    unittest.main()

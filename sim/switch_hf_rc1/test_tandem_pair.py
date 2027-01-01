import math
import unittest

from tandem_pair import directivity, flux_t2_tesla, imbalance, screen


class TandemTests(unittest.TestCase):
    def test_matching(self):
        self.assertEqual(directivity(imbalance(0, 0)), math.inf)
        self.assertAlmostEqual(imbalance(0, 10), math.tan(math.radians(5)))
        self.assertAlmostEqual(imbalance(1, 0), imbalance(-1, 0))
        self.assertTrue(38.9 < directivity(imbalance(.15, .8)) < 39.3)

    def test_pair_sweep(self):
        rows = [(1.8 + 28.2 * n / 100, -.13, .65, .01, .1) for n in range(101)]
        self.assertEqual(screen(rows, 30, pair=True), [])
        self.assertTrue(screen(rows, 54, pair=True))
        rows[0] = (1.8, .145, .65, .01, .1)
        self.assertTrue(screen(rows, 30, pair=True))
        rows[0] = (1.8, -.13, -.71, .01, .1)
        self.assertTrue(screen(rows, 30, pair=True))

    def test_flux(self):
        single = flux_t2_tesla(100, 3, 1.8, 1)
        self.assertTrue(.1027 < single < .1029)
        self.assertAlmostEqual(single / 2, flux_t2_tesla(100, 3, 1.8, 2))
        self.assertAlmostEqual(single / 1.5, flux_t2_tesla(100, 1, 1.8, 1))

    def test_guard_abs_limits(self):
        for col, value in ((1, -22.99), (1, -19.01), (3, -.199), (3, .049), (4, -20.01)):
            with self.subTest(col=col, value=value):
                rows = [[1.8 + 52.2 * n / 100, -21, -53, -.16, -29, -70] for n in range(101)]
                rows[12][col] = value
                self.assertTrue(screen(rows))

    def test_board_and_fixture_screen(self):
        rows = [(1.8 + 52.2 * n / 100, -21, -53, -.16, -29, -70) for n in range(101)]
        self.assertEqual(screen(rows), [])
        self.assertTrue(screen([]))
        self.assertTrue(screen(rows[1:]))
        self.assertTrue(screen(rows[:10] + rows[11:]))
        self.assertTrue(screen(rows[::-1]))
        # A measured 30 dB null at the nominal boundary can hide coherent leakage.
        ambiguous = [(f, -21, -51, -.16, -30, -61) for f, *_ in rows]
        self.assertTrue(screen(ambiguous))
        for col, value in [(1, -18), (2, -49), (3, -.21), (4, -18), (5, -59), (3, math.nan)]:
            with self.subTest(column=col):
                bad = list(rows)
                row = list(bad[10])
                row[col] = value
                bad[10] = row
                self.assertTrue(screen(bad))


if __name__ == "__main__":
    unittest.main()

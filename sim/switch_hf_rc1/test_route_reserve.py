import unittest
from shutil import which

from inhibit_timing import output_ms
import tap_route


class RC1D(unittest.TestCase):
    def test_output_only(self):
        self.assertAlmostEqual(output_ms(4, 80, 3.25, 0), 5.0)
        self.assertAlmostEqual(output_ms(2.54), 7.884, delta=.002)
        self.assertEqual(output_ms(1, start=3), 0)
        self.assertLess(output_ms(4), output_ms(2.54))
        self.assertLess(output_ms(4), output_ms(4, esr_ohms=0))
        with self.assertRaises(ValueError):
            output_ms(0)

    def test_trunk_and_arms(self):
        for i in range(6):
            net = tap_route.deck(next(tap_route.selected()), i, .5)
            self.assertIn(f'Vtap0p arm{i}p ', net)
            self.assertIn(f'Vtap0m arm{i}m ', net)
            self.assertIn('Rw0 tap ', net)
            self.assertIn('Rw2 tap ', net)
            self.assertIn('Rw5 row4 ', net)
            self.assertEqual(net.count('meas tran peak'), 12)
            self.assertEqual(net.count('\nLw'), 18)

    @unittest.skipUnless(which('ngspice'), 'ngspice is required')
    def test_transient(self):
        result = tap_route.simulate((next(tap_route.selected()), 2, .5))
        self.assertGreater(result[-1], 30)
        self.assertLess(result[-1], 120)

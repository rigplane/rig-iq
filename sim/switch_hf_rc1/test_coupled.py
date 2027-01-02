"""Offline regression checks for the coupled HF screen."""
from shutil import which
import unittest

import coupled


class Network(unittest.TestCase):
    def test_network(self):
        net = coupled.deck(coupled.Run(state='rx'))
        for line in ('R806 raw mid 8.2', 'R807 mid 0 390', 'R808 mid tap 8.2',
                     'R305 tap 0 100k', 'Rpath tap fs 2', 'Rjack sdr 0 50',
                     'E301 radio ant 0 raw 0.1', 'F301 raw 0 E301 0.1',
                     'E302 raw fwd radio 0 0.1', 'F302 0 radio E302 0.1'):
            self.assertIn(line, net.splitlines())
        self.assertEqual(net.count('Vrf src'), 1)
        self.assertNotIn('Rsrc src fwd', net)
        self.assertEqual(net.count('.meas tran ptap'), 12)
        self.assertEqual(net.count('.meas tran pfs'), 4)

    def test_termination_and_adc(self):
        r = coupled.Run()
        self.assertEqual(coupled.FWD, (200, 210, 210, 210))
        self.assertAlmostEqual(coupled.term(0), 1/(1/200+3/210))
        self.assertIn('R612 div 0 18000.0', coupled.deck(r))
        self.assertIn('R612 div 0 20000.0', coupled.deck(r, r612=20000))
        self.assertIn('R612 div 0 22000.0', coupled.deck(r, r612=22000))

    def test_reflection(self):
        for deg, expected in [(0, 150), (180, 50/3), (90, 30), (270, 30)]:
            load = coupled.load(coupled.Run(deg=deg))
            self.assertAlmostEqual(float(load.split()[3]), expected)
            self.assertEqual('Lant' in load, deg == 90)
            self.assertEqual('Cant' in load, deg == 270)
        with self.assertRaises(ValueError):
            coupled.load(coupled.Run(gamma=1))

    def test_pad(self):
        loss, rl = coupled.pad_stats('RC1D')
        self.assertAlmostEqual(loss, 1.9441, places=4)
        self.assertAlmostEqual(rl, 21.80, places=2)
        self.assertAlmostEqual(coupled.pad_stats('series10')[0], .82785, places=5)
        self.assertNotIn('R807', coupled.deck(coupled.Run(pad='direct')))


@unittest.skipUnless(which('ngspice'), 'requires ngspice')
class Spice(unittest.TestCase):
    def test_small_signal(self):
        ac = coupled.linear('RC1D')
        self.assertAlmostEqual(ac['ANT_J1001_min_dB'], -22.20, delta=.05)
        self.assertAlmostEqual(ac['directivity_min_dB'], 38.77, delta=.1)
        self.assertLess(ac['through_loss_max_dB'], .05)

    def test_stress_and_resolution(self):
        a, b = (coupled.simulate(coupled.Run(mhz=1.8, points=n)) for n in (128, 256))
        for field in ('R601_mW', 'tap_peak_mA', 'tap_pkg_mW', 'R806_mW', 'R807_mW', 'R808_mW'):
            self.assertAlmostEqual(a[field], b[field], delta=.02*b[field])
        self.assertAlmostEqual(a['R301to4_W'], 1.385, delta=.01)
        self.assertAlmostEqual(a['tap_peak_mA'], 45.57, delta=1)
        self.assertAlmostEqual(a['tap_pkg_mW'], 6.84, delta=.5)
        self.assertAlmostEqual(a['R301_W']+3*a['R302_each_W'], a['R301to4_W'], delta=1e-5)
        self.assertAlmostEqual(a['ADC_est_V']+a['margin_3V_mV']/1000, 3, places=5)
        self.assertIsNone(a['J1001_dBm'])

    def test_detector_and_jack(self):
        a = coupled.simulate(coupled.Run(mhz=54, watts=.5, deg=180, state='rx', bat='nom'))
        self.assertGreater(a['trough_mV'], a['trip_mV'])
        self.assertAlmostEqual(a['J1001_dBm'], -3.44, delta=.05)
        self.assertGreater(a['fs_peak_mA'], 0)


if __name__ == '__main__':
    unittest.main()

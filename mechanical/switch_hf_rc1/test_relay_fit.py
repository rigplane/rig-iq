"""Regression tests for the independent bypass and shunt reserves."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

import relay_fit as layout
from relay_fit import fit


class RelayFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.screen = fit.Screen()
        cls.base, cls.new, cls.old, cls.pairs, cls.lid, cls.edge = layout.compare(cls.screen)

    def test_reserves(self):
        self.assertGreaterEqual(min(self.old[0][0], self.pairs[0][0]), .40)
        self.assertGreaterEqual(self.edge, 1.4)
        self.assertNotIn('C5', self.base)
        self.assertTrue({'K901', 'U903', 'K1001', 'C1003'} <= self.new.keys())

    def test_lid_change_required(self):
        self.assertLess(self.lid['K901'], -5)
        self.assertGreater(self.lid['K1001'], 7.9)
        xy = layout.NEW_PIN
        clearance = min(fit.gap(xy+xy, b) for b in [*self.base.values(), *self.new.values()])
        self.assertGreaterEqual(clearance, fit.case_parameters()['PIN_CLEAR'])

    def test_signal_pins(self):
        pads = fit.pad_map(fit.DONOR, 'K1001')
        for pin, x, y in [('6', 55.5, 25.65), ('3', 62.5, 25.65), ('5', 55.5, 23.45),
                          ('4', 62.5, 23.45), ('7', 55.5, 27.85), ('2', 62.5, 27.85)]:
            a, b = fit.pcb._xform(*layout.PLACES['K901'], *pads[pin][:2])
            self.assertAlmostEqual(a, x)
            self.assertAlmostEqual(b, y)

    def test_original_tracks(self):
        tracks = list(layout.rf_tracks(self.screen))
        for name in ('/ANT', '/RADIO', '/TAP'):
            gap = min(fit.gap(b, t) for b in self.new.values() for n, t in tracks if n == name)
            self.assertGreater(gap, 1.19)
        for name in ('/SW_OUT', '/SDR_OUT'):
            self.assertLess(min(fit.gap(self.new['K1001'], t) for n, t in tracks if n == name), 0)

    def test_figure(self):
        svg = layout.drawing(self.screen)
        ET.fromstring(svg)
        self.assertEqual(svg, Path(__file__).with_name('relay-fit.svg').read_text())


if __name__ == '__main__':
    unittest.main()

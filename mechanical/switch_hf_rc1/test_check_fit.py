"""Dependency-free regression tests against the checked-in donor geometry."""
import tempfile
import unittest
from pathlib import Path

import check_fit as fit


class TestScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = fit.Screen()

    def test_clipping_inside_sloping_triangle(self):
        tri = ((0, 0, 1), (10, 0, 11), (0, 10, 21))
        lo, hi = fit.clipped_z([tri], (1, 2, 2, 3))
        self.assertAlmostEqual(lo, 6)
        self.assertAlmostEqual(hi, 9)
        with self.assertRaises(ValueError):
            fit.clipped_z([tri], (7, 7, 8, 8))

    def test_board_and_donor(self):
        s = self.s
        self.assertEqual(s.outline, (100, 100, 180, 156))
        self.assertEqual(fit.pad_map(fit.PCB, 'T2'), s.pads[1])
        self.assertEqual([s.parts[r]['rot'] for r in ('T1', 'T2')], [0, 180])
        for ref in ('T1', 'T2'):
            cy = s.parts[ref]['courtyard']
            self.assertAlmostEqual(s.lid_gap(cy, fit.dimensions(2)[2]), 1.85, places=4)
        self.assertEqual(s.parts['J4']['value'], 'SDR')
        self.assertAlmostEqual(s.outer[0], 88.14)

    def test_relay_options(self):
        a, b = self.s.relay()
        for x, y, box, dist in (a, b):
            self.assertAlmostEqual(self.s.lid_gap(box, fit.RELAY_H), 8, places=4)
        self.assertEqual(fit.nearest(a[2], self.s.parts)[1], 'C5')
        self.assertAlmostEqual(fit.nearest(a[2], self.s.parts, ('C5',))[0], 0.70)
        self.assertAlmostEqual(fit.nearest(b[2], self.s.parts)[0], 0.90)

    def test_base_conflict_and_cut_geometry(self):
        s = self.s
        self.assertEqual(fit.check_base(s, s.base),
                         ['T1.4 x2 at (149.8,118.6) reaches Z 6.00'])
        centre = s.frame(fit.rectangle(149.8, 118.6, 0, 0))
        self.assertAlmostEqual(fit.clipped_z(s.base, centre)[1], s.bottom)
        cuts = list(fit.reliefs(s))
        self.assertEqual(len(cuts), 6)
        self.assertIn(('T1.4', 9.8, 9.4, 2.45),
                      [(r, round(x, 2), round(y, 2), d) for r,x,y,d in cuts])
        for ref in ('T1', 'T2'):
            for k, x, y, g in s.leads(ref, 2):
                if k in ('1', '2'):
                    continue
                name, cx, cy, radius = next(c for c in cuts if c[0] == f'{ref}.{k}')
                self.assertAlmostEqual(cx, x - s.cx)
                self.assertAlmostEqual(cy, s.cy - y)
                self.assertGreater(radius, s.pads[2][k][2] / 2)
        with tempfile.TemporaryDirectory(dir=fit.HERE) as d:
            path = Path(d) / 'base.scad'
            fit.write_scad(s, path)
            self.assertIn('translate([9.800, 9.400, 2.000]) cylinder(h=4.200, r=2.450', path.read_text())
            with self.assertRaises(FileExistsError):
                fit.write_scad(s, path)

    def test_verifier_floor_fixture(self):
        # Synthetic planar floor, with outer bounds retained by corner triangles.
        x0, y0, z0, x1, y1, z1 = fit.bounds(self.s.base)
        a, b, c, d = (x0, y0, 2), (x1, y0, 2), (x1, y1, 2), (x0, y1, 2)
        floor = [(a, b, c), (a, c, d), (a, b, (x0, y0, z0)), (c, d, (x1, y1, z1))]
        self.assertEqual(fit.check_base(self.s, floor), [])

    def test_verifier_rejects_moved_mesh(self):
        shifted = [[(x, y, z + 1) for x, y, z in tri] for tri in self.s.base]
        with self.assertRaises(ValueError):
            fit.check_base(self.s, shifted)


if __name__ == '__main__':
    unittest.main()

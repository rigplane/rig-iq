"""Check U801 with the router's actual polygons against pSemi Fig. 22."""
from itertools import combinations, product
import unittest
from unittest.mock import patch

from review import D, kid, kids, number, parse
import pcb07_model as M

FP = 'rc1:PE42540-HF'
SOURCE = D.HERE / 'rc1.pretty' / 'PE42540-HF.kicad_mod'


class LandPattern(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.footprint = parse(SOURCE.read_text())
        cls.nodes = kids(cls.footprint, 'pad')
        cls.pads = {int(p[1]): p for p in cls.nodes if p[1]}
        # Isolate this local library from the machine's KiCad installation.
        with patch.object(M, 'fp_path', return_value=SOURCE), patch.object(M.Footprint, 'cache', {}):
            cls.part = M.Comp('U801', FP, 'PE42540', 0, 0, 0)

    def test_numbering_and_pitch(self):
        self.assertEqual(self.footprint[1], 'PE42540-HF')
        self.assertCountEqual([p[1] for p in self.nodes if p[1]], map(str, range(1, 34)))
        self.assertEqual(self.part.crtyd(), (-2.75, -2.75, 2.75, 2.75))
        for i in range(32):
            pad = self.part.pad(i + 1)
            self.assertEqual(pad.angle, 0)
            self.assertEqual(self.part.pos(i + 1), M.rot(-1.75 + .5 * (i % 8), 2.2075, 90 * (i // 8)))
            self.assertCountEqual(kid(self.pads[i + 1], 'layers')[1:], ['F.Cu', 'F.Paste', 'F.Mask'])
            x0, y0, x1, y1 = M.bbox(self.part.pad_shape(pad))
            self.assertEqual(sorted([round(x1 - x0, 6), round(y1 - y0, 6)]), [.34, .485])
            self.assertAlmostEqual(max(map(abs, (x0, y0, x1, y1))), 2.45)

    def test_corner_shape_and_spacing(self):
        corners = {1, 8, 9, 16, 17, 24, 25, 32}
        self.assertEqual({i for i, p in self.pads.items() if p[3] == 'custom'}, corners)
        for i in corners:
            p = self.pads[i]
            polygon = kid(kid(p, 'primitives'), 'gr_poly')
            self.assertEqual(kid(polygon, 'width')[1], '0')
            self.assertEqual(kid(polygon, 'fill')[1], 'yes')
            pts, radius = self.part.pad(i).local_shape()
            self.assertEqual((len(pts), radius), (5, 0))
            chamfers = [(abs(x - u), abs(y - v)) for (x, y), (u, v) in zip(pts, pts[1:] + pts[:1])
                        if x != u and y != v]
            self.assertEqual(len(chamfers), 1)
            for leg in chamfers[0]:
                self.assertAlmostEqual(leg, .0611)
            # The KiCad anchor must fit entirely inside the router polygon.
            w, h = number(p, 'size')
            self.assertTrue(all(M.inside(x, y, pts) for x, y in product((-w/2, w/2), (-h/2, h/2))))
        gaps = {}
        for a, b in combinations(range(1, 34), 2):
            gaps[a, b] = M.shape_dist(self.part.pad_shape(self.part.pad(a)),
                                      self.part.pad_shape(self.part.pad(b)))
            self.assertGreaterEqual(gaps[a, b], .15, (a, b))
        self.assertEqual({pair for pair, gap in gaps.items() if gap < .15999},
                         {(1, 32), (8, 9), (16, 17), (24, 25)})
        for pair in ((1, 2), (7, 8), (17, 18), (23, 24)):
            self.assertAlmostEqual(gaps[pair], .16)

    def test_exposed_pad_and_stencil(self):
        self.assertEqual(self.part.pos(33), (0, 0))
        self.assertEqual(number(self.pads[33], 'size'), (3.08, 3.08))
        self.assertCountEqual(kid(self.pads[33], 'layers')[1:], ['F.Cu', 'F.Mask'])
        paste = [p for p in self.nodes if not p[1]]
        self.assertCountEqual([number(p, 'at') for p in paste], product((-.75, .75), repeat=2))
        for aperture in paste:
            self.assertEqual(kid(aperture, 'layers')[1:], ['F.Paste'])
            self.assertEqual(number(aperture, 'size'), (1.1, 1.1))


if __name__ == '__main__':
    unittest.main()

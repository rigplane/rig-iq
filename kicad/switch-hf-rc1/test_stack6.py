"""Offline RC1 stack regression tests. DRC and zone refill are separate gates."""
from decimal import Decimal
from itertools import combinations
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import stack6
from review import BOARD, kid, kids, net, number, parse
import pcb07_kio as K
import stackup


class Stack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = parse(BOARD.read_text())
        cls.zones = kids(cls.root, 'zone')

    def test_stack_and_finish(self):
        copper = [layer[:2] for layer in kid(self.root, 'layers')[1:] if layer[1].endswith('.Cu')]
        self.assertEqual(copper, [['0', 'F.Cu'], ['4', 'In1.Cu'], ['6', 'In2.Cu'],
                                  ['8', 'In3.Cu'], ['10', 'In4.Cu'], ['2', 'B.Cu']])
        stack = kid(kid(self.root, 'setup'), 'stackup')
        self.assertEqual(kid(stack, 'copper_finish')[1], 'ENIG')
        self.assertEqual(kid(stack, 'dielectric_constraints')[1], 'yes')
        layers = [l for l in kids(stack, 'layer') if kid(l, 'type')[1] in ('core', 'prepreg', 'copper')]
        self.assertEqual([l[1] for l in layers[::2]], [name for _, name in copper])
        self.assertEqual([kid(l, 'type')[1] for l in layers[1::2]],
                         ['prepreg', 'core', 'prepreg', 'core', 'prepreg'])
        self.assertEqual([float(kid(l, 'epsilon_r')[1]) for l in layers[1::2]], [4.4, 4.6, 4.4, 4.6, 4.4])
        t = [Decimal(kid(l, 'thickness')[1]) for l in layers]
        self.assertEqual(list(map(float, t)), [.035, .2104, .0152, .4, .0152, .2028,
                                              .0152, .4, .0152, .2104, .035])
        self.assertEqual(sum(t), Decimal('1.5544'))
        self.assertEqual(sum(t[1:8]), Decimal('1.2588'))
        self.assertEqual(Decimal(kid(kid(self.root, 'general'), 'thickness')[1]), sum(t))

    def test_planes(self):
        self.assertEqual(len({kid(z, 'uuid')[1] for z in self.zones}), len(self.zones))
        planes = [z for z in self.zones if net(z) == 'GND']
        self.assertCountEqual([kid(z, 'layer')[1] for z in planes], stack6.COPPER)
        for zone in planes:
            self.assertEqual(kid(zone, 'polygon'), kid(planes[0], 'polygon'))
        self.assertEqual([kid(z, 'layer')[1] for z in self.zones if net(z) and net(z) != 'GND'],
                         ['In2.Cu'])
        self.assertEqual([net(z) for z in self.zones if net(z) and net(z) != 'GND'], ['3V3D'])
        self.assertEqual({kid(s, 'layer')[1] for s in kids(self.root, 'segment')},
                         {'F.Cu', 'In2.Cu', 'B.Cu'})
        self.assertFalse(kids(self.root, 'arc'))

    def test_windows(self):
        windows = [z for z in self.zones if kid(z, 'keepout')]
        self.assertCountEqual([kid(z, 'name')[1] for z in windows], stack6.WINDOWS)
        for z in windows:
            self.assertEqual(kid(z, 'layers')[1:], ['In1.Cu', 'In2.Cu', 'In3.Cu'])
            for feature in ('tracks', 'copperpour'):
                self.assertEqual(kid(kid(z, 'keepout'), feature)[1], 'not_allowed')
            self.assertEqual(kid(kid(z, 'keepout'), 'vias')[1], 'allowed')
        stack6._check_windows(self.root, windows)
        self.assertCountEqual([stack6._polygon(z)[0] for z in windows],
                              [[(100, 106.4), (180, 106.4), (180, 113.6), (100, 113.6)],
                               [(123.2, 110), (130.4, 110), (130.4, 123), (123.2, 123)]])

    def test_feature_sizes(self):
        holes = []
        for via in kids(self.root, 'via'):
            diameter = float(kid(via, 'size')[1])
            drill = float(kid(via, 'drill')[1])
            holes.append((number(via, 'at'), drill / 2))
            self.assertGreaterEqual(drill, .2)
            self.assertGreaterEqual((diameter - drill) / 2, .12)
        for (p, r), (q, s) in combinations(holes, 2):
            self.assertGreaterEqual(dist(p, q) - r - s, .2 - 1e-6, (p, q))
        for seg in kids(self.root, 'segment'):
            self.assertGreaterEqual(float(kid(seg, 'width')[1]), .15)


class Conversion(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.file = Path(scratch.name) / 'trial.kicad_pcb'
        self.source = parse(f'''(kicad_pcb (general (thickness 1.6))
            (layers (0 "F.Cu" signal) (4 "In1.Cu" power) (6 "In2.Cu" power) (2 "B.Cu" signal))
            (setup {stackup.STACKUP_4L})
            (segment (start 102 125) (end 154 125) (layer "In2.Cu") (width 0.2) (net "CTL")))''')
        for name, layer in [('GND plane L2', 'In1.Cu'), ('GND bottom', 'B.Cu')]:
            self.source.append(K.zone('GND', layer, [(0, 0), (80, 0), (80, 56), (0, 56)], 0, name, .25))
        for name, y in zip(stack6.WINDOWS, (10, 20)):
            self.source.append(K.keepout(['In1.Cu'], [(5, y), (10, y), (10, y+2), (5, y+2)], name))

    def test_idempotent_and_preserves_tracks(self):
        self.file.write_text(K.G.dump(self.source))
        stack6.apply(self.file)
        result = self.file.read_text()
        self.assertEqual(kid(parse(result), 'segment'), kid(self.source, 'segment'))
        self.assertEqual(len(kids(parse(result), 'zone')), 6)
        stack6.apply(self.file)
        self.assertEqual(self.file.read_text(), result)

    def test_rejects_intrusion_without_writing(self):
        # Both endpoints outside. Only the edge of the trace crosses the window.
        for feature in ('(segment (start 102 109.95) (end 111 109.95) (layer "In2.Cu") (width 0.2) (net "CTL"))',
                        '(via (at 108 121) (size 0.6) (layers "F.Cu" "B.Cu") (net "CTL"))'):
            source = K.G.dump(self.source + [parse(feature)])
            self.file.write_text(source)
            with self.assertRaisesRegex(ValueError, 'CTL crosses'):
                stack6.apply(self.file)
            self.assertEqual(self.file.read_text(), source)


if __name__ == '__main__':
    unittest.main()

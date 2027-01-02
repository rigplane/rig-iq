"""Exercise the generated pin map and the separate timing screen."""
from itertools import product
from pathlib import Path
import sys
import unittest

import design as d
import gen_rev07_sch as G
import inhibit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'sim' / 'switch_hf_rc1'))
import inhibit_timing as sim


def check_priority(case, nets):
    """Check each physical gate. Q is prior history subject to asynchronous clear."""
    inputs = 'RAILS_OK ARM_REQ GAIN_REQ BIAS_REQ CMP_HF_N PTT_N HOLD_OK CTL1_IN CTL2_IN'.split()
    for bits in product((False, True), repeat=len(inputs) + 1):
        rails, arm, gain, bias, rf, ptt, held, c1, c2, prior = bits
        v = dict(zip(inputs, bits[:-1]), GND=False, **{'3V3D': True})

        def read(ref, pin):
            return v[nets[ref, pin]]

        def gate(ref, out, *pins):
            v[nets[ref, out]] = all(read(ref, pin) for pin in pins)

        for pin, out in ((1, 7), (3, 5), (6, 2)):
            gate('U708', out, pin)
        v[nets['U709', 5]] = read('U709', 6) and prior
        gate('U706', 7, 1, 2)
        gate('U706', 3, 5, 6)
        gate('U703', 4, 1, 3, 6)
        v[nets['U704', 4]] = read('U704', 3 if read('U704', 6) else 1)
        gate('U705', 7, 1, 2)
        gate('U705', 3, 5, 6)
        gate('U707', 4, 1, 3, 6)
        armed = rails and arm and prior
        receive = armed and ptt and rf and held
        case.assertEqual((v['ARMED'], v['GAIN_COIL'], v['TX_HOLD_N'], v['LNA_EN'],
                          read('U801', 30), read('U801', 29)),
                         (armed, armed and gain, receive, receive and gain and bias,
                          receive and c1, receive and c2), bits)


class Inhibit(unittest.TestCase):
    def pins(self, ref, row):
        self.assertEqual(d.ALL[ref].pins,
                         {str(i): None if value == '-' else value
                          for i, value in enumerate(row.split(), 1)}, ref)

    def test_package_pinouts(self):
        lib = inhibit.symbols(G)
        saved = G.kid(G.parse((d.HERE / 'interlock.kicad_sch').read_text()), 'lib_symbols')
        embedded = {str(sym[1]): sym for sym in G.kids(saved, 'symbol')}
        for ref, names in [('U708', '1A 3Y 2A GND 2Y 3A 1Y VCC'),
                           ('U709', 'CLK D ~{Q} GND Q ~{CLR} ~{PRE} VCC'),
                           ('U710', '~{RESET} GND ~{MR} CT SENSE VDD')]:
            key = d.ALL[ref].lib
            for symbol in (lib[key.split(':')[1]], embedded[key]):
                labels = {int(G.kid(pin, 'number')[1]): str(G.kid(pin, 'name')[1])
                          for unit in G.kids(symbol, 'symbol') for pin in G.kids(unit, 'pin')}
                self.assertEqual(labels, dict(enumerate(names.split(), 1)), ref)
        self.pins('U103', 'GND RAILS_OK +5V')
        self.pins('U104', 'GND RAILS_OK 3V3D')
        self.pins('U106', 'GND RAILS_OK 3V3_SAFE')
        self.assertEqual(d.ALL['U106'].mpn, d.ALL['U104'].mpn)
        self.pins('R715', '3V3D PTT_N')
        self.pins('U708', 'PTT_N ARM_CLK RAILS_OK GND CLR_N ARM_REQ SEND_N 3V3D')
        self.pins('U709', 'ARM_CLK 3V3D - GND ARM_Q CLR_N 3V3D 3V3D')
        self.pins('U710', 'HOLD_OK GND CMP_N - 3V3_SAFE 3V3_SAFE')
        self.pins('U704', 'GND GND HOLD_OK TX_HOLD_N 3V3_SAFE CMP_N')
        self.pins('U703', 'CMP_HF_N GND ARMED CMP_N 3V3D SEND_N')
        self.pins('R722', '3V3_SAFE HOLD_OK')
        self.pins('R728', 'CMP_N GND')
        self.pins('R729', 'TX_HOLD_N GND')
        self.assertFalse({'R721', 'D704', 'C705'} & d.ALL.keys())

    def test_sot505_lands(self):
        # Nexperia SOT505-2, Fig. 2 offsets the wider outer lands by 50 um.
        self.assertEqual(d.ALL['U708'].mpn, '74LVC3G17DP,125')
        self.assertEqual(d.ALL['U708'].fp, 'rc1:SOT505-2')
        fp = G.parse((d.HERE / 'rc1.pretty' / 'SOT505-2.kicad_mod').read_text())
        pads = {int(p[1]): p for p in G.kids(fp, 'pad')}
        self.assertEqual(set(pads), set(range(1, 9)))
        for x, pins in ((-1.775, (1, 2, 3, 4)), (1.775, (8, 7, 6, 5))):
            for pin, y in zip(pins, (-1.025, -0.325, 0.325, 1.025)):
                pad = pads[pin]
                self.assertEqual(tuple(map(float, G.kid(pad, 'at')[1:])), (x, y))
                self.assertEqual(tuple(map(float, G.kid(pad, 'size')[1:])),
                                 (0.85, 0.50 if abs(y) > 1 else 0.40))
                self.assertEqual(float(G.kid(pad, 'solder_paste_margin')[1]), -0.05)
                self.assertEqual(float(G.kid(pad, 'solder_mask_margin')[1]), 0.05)

    def test_permission(self):
        check_priority(self, {(ref, int(pin)): net for ref, p in d.ALL.items()
                              for pin, net in p.pins.items() if pin.isdigit()})

    def test_arm_sequences(self):
        # Each step is a settled condition. Exclude setup/hold violations.
        def read(ref, pin):
            return v[d.ALL[ref].pins[str(pin)]]

        # Simulate faults that the open-drain supervisors have recognized.
        # A missing supervisor supply alone cannot guarantee assertion.
        supplies = ('+5V', '3V3D', '3V3_SAFE')
        for failed in supplies:
            rails = dict.fromkeys(supplies, True)
            last_clk = q = False
            for good, arm, expected in [(0, 1, 0), (1, 1, 0), (1, 0, 0), (1, 1, 1),
                                         (0, 1, 0), (1, 1, 0), (1, 1, 0), (1, 0, 0),
                                         (1, 1, 1), (1, 0, 0), (0, 0, 0), (0, 1, 0),
                                         (1, 1, 0), (1, 0, 0), (1, 1, 1)]:
                rails[failed] = good
                v = {'ARM_REQ': arm, '3V3D': True}
                v['RAILS_OK'] = all(rails[d.ALL[u].pins['3']] for u in ('U103', 'U104', 'U106'))
                for pin, out in ((3, 5), (6, 2)):
                    v[d.ALL['U708'].pins[str(out)]] = read('U708', pin)
                clk = read('U709', 1)
                if not read('U709', 6):
                    q = False
                elif clk and not last_clk:
                    q = read('U709', 2)
                last_clk = clk
                v[d.ALL['U709'].pins['5']] = q
                self.assertEqual(read('U706', 1) and read('U706', 2), expected,
                                 (failed, good, arm))

    def test_reserve_domain(self):
        self.pins('R105', '3V3_SAFE RAILS_OK')
        self.pins('C120', 'VIN_SAFE GND')
        self.pins('R106', '+5V SAFE_CHG')
        self.pins('D103', 'VIN_SAFE SAFE_CHG')
        self.pins('U105', 'VIN_SAFE GND VIN_SAFE - 3V3_SAFE')
        self.pins('C117', 'VIN_SAFE GND')
        self.assertIn('VIN_SAFE', d.power.flags)
        for ref in ('C118', 'C119', 'R107', 'C706', 'C707', 'C713', 'C801', 'C802'):
            self.pins(ref, '3V3_SAFE GND')
        self.assertEqual(d.ALL['U801'].pins['27'], '3V3_SAFE')
        self.assertEqual(d.ALL['U705'].pins['8'], '3V3_SAFE')
        for ref, value in [('R106', '68R'), ('R107', '3k'), ('R715', '10k'),
                           ('R722', '100k'), ('R728', '2.2k'), ('R729', '22k'),
                           ('C117', '10uF'), ('C120', '10uF'), ('C118', '2.2uF'), ('C119', '100nF')]:
            self.assertEqual(d.ALL[ref].value.split()[0], value, ref)

    def test_pulses(self):
        for delay in (12000, 20000, 28000):
            for width in (1, 3, 100000):
                self.assertEqual(sim.inhibit_intervals([(0, width)], delay), [(0, width + delay)])
            self.assertEqual(sim.inhibit_intervals([(0, 3), (11999, 12002)], delay),
                             [(0, 12002 + delay)])
        # A sufficiently short event can leave a gap or miss the timer.
        self.assertEqual(len(sim.inhibit_intervals([(0, 0.1)])), 2)
        self.assertEqual(sim.inhibit_intervals([(0, 3)], capture_us=4), [(0, 3)])

    def test_budget_and_failure_corners(self):
        self.assertLess(max(map(sim.budget_ma, (True, False))), 1.7)
        self.assertAlmostEqual(sim.reserve_us(), 688.8, places=1)
        self.assertGreater(sim.reserve_us(4, 2.2), 96)
        self.assertGreater(sim.reserve_us(8, 2.2, 0.50), 96)
        self.assertLess(sim.reserve_us(4, 2.2, 0.50), 96)
        self.assertGreater(sim.reserve_us(4, 1.7, 0.50), 96)
        low, fall = sim.cmp_discharge()
        self.assertLess(low, 0.2)
        self.assertLess(fall, 0.2)
        low, high = sim.send_levels()
        self.assertLess(low, 0.60)
        self.assertGreater(high, 2.40)


if __name__ == '__main__':
    unittest.main()

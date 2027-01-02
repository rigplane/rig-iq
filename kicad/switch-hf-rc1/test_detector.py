"""Detector population, actual symbol pins and optional ngspice regressions."""
import csv
import shutil
import sys
import unittest

from review import D, boardside, kid, kids, parse

sys.path.insert(0, str(D.HERE.parents[1]/'sim/switch_hf_rc1'))
import detector_sweep as sweep


class Detector(unittest.TestCase):
    def test_schematic_pin_maps(self):
        for sheet, ref, names, nets in [
                ('coupler', 'D601', 'A K common', 'N_HF N_HF GND'),
                ('coupler', 'D602', 'K A', 'OUT_HF N_HF'),
                ('interlock', 'U701', 'OUT VEE IN+ IN- VCC', 'CMP_HF_N GND REF_HF OUT_HF 3V3D')]:
            saved = (D.HERE/(sheet+'.kicad_sch')).read_text()
            self.assertNotRegex(saved, r'SMS76[23]|MCP6561')
            lib = kid(parse(saved), 'lib_symbols')
            sym = next(s for s in kids(lib, 'symbol') if s[1] == D.ALL[ref].lib)
            pins = {kid(p, 'number')[1]: kid(p, 'name')[1]
                    for unit in kids(sym, 'symbol') for p in kids(unit, 'pin')}
            self.assertEqual(pins, dict(zip('12345', names.split())), ref)
            self.assertEqual(D.ALL[ref].pins, dict(zip('12345', nets.split())), ref)
        self.assertIn('Cathode band to pad 1', D.ALL['D602'].note)

    def test_population(self):
        _, board = boardside()
        with (D.HERE/'population.csv').open() as f:
            bom = {p['Reference']: p for p in csv.DictReader(f)}
        for ref, mpn, code, footprint in [
                ('D601', 'BAS70-04,215', 'C389351', 'SOT-23'),
                ('D602', 'RB751S40T1G', 'C232576', 'D_SOD-523'),
                ('U701', 'TLV7011DCKR', 'C193688', 'SOT-353_SC-70-5'),
                ('R601', 'HQ06W2F8200T5E', 'C2792801', 'R_1206_3216Metric'),
                ('R602', '0603WAF2201T5E', 'C4190', 'R_0603_1608Metric'),
                ('R609', '0402WGF2202TCE', 'C25768', 'R_0402_1005Metric'),
                ('R612', '0402WGF2202TCE', 'C25768', 'R_0402_1005Metric')]:
            p = bom[ref]
            self.assertEqual((p['MPN'], p['Part ID'], p['Footprint'].split(':')[1]),
                             (mpn, code, footprint), ref)
            self.assertEqual((D.ALL[ref].mpn, D.ALL[ref].lcsc), (mpn, code), ref)
            properties = {k[1]: k[2] for k in kids(board[ref], 'property')}
            self.assertEqual((properties['MPN'], properties['LCSC'], properties['Value']),
                             (mpn, code, p['Value']), ref)

    def test_network_and_threshold(self):
        for ref, value, a, b in [
                ('R601', '820R', 'FWD_HF', 'N_HF'), ('R602', '2.2k', 'N_HF', 'GND'),
                ('C601', '100pF C0G', 'OUT_HF', 'GND'), ('R603', '100k', 'OUT_HF', 'DIV_HF'),
                ('R612', '22k', 'DIV_HF', 'GND'), ('R609', '22k', 'ADC_HF_O', 'FB_HF'),
                ('R610', '1k', 'FB_HF', 'GND'), ('R611', '1k', 'ADC_HF_O', 'FWD_HF_ADC'),
                ('R701', '49.9k', '3V3D', 'V_REF'), ('R702', '1k', 'V_REF', 'GND'),
                ('R703', '1k', 'V_REF', 'REF_HF'), ('R705', '1M', 'CMP_HF_N', 'REF_HF')]:
            self.assertEqual((D.ALL[ref].value, D.ALL[ref].pins),
                             (value, {'1': a, '2': b}), ref)
        self.assertEqual([D.ALL['U601'].pins[n] for n in '123'], ['ADC_HF_O', 'FB_HF', 'DIV_HF'])
        self.assertEqual(D.ALL['U201'].pins['10'], 'FWD_HF_ADC')
        self.assertAlmostEqual(sweep.reference(), .0712271, places=6)
        self.assertAlmostEqual(sweep.reference(high=False), .0647049, places=6)
        self.assertAlmostEqual(sweep.level(sweep.Case()), .0733271, places=6)

    @unittest.skipUnless(shutil.which('ngspice'), 'ngspice is optional')
    def test_passive_envelope(self):
        for f in (1.8, 54):
            nominal = sweep.simulate(sweep.Case(), f, .5)
            self.assertGreater(nominal['vmin'], sweep.level(sweep.Case())+.01)
            self.assertLess(nominal['onset'], 4e-6)
            hot = sweep.simulate(sweep.DESIGNS['strong_hot'], f, 100)
            self.assertLess(hot['divpk'], .12)
            self.assertLess((hot['divpk']+.002)*(1+22*1.01/.99), 2.8)
            self.assertLess(hot['vser']**2/(820*.99), .08)
        # Retain a negative control for the cold, weakly coupled case.
        self.assertNotIn('onset', sweep.simulate(sweep.DESIGNS['weak_cold'], 54, 1))


if __name__ == '__main__':
    unittest.main()

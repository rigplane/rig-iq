import csv
from pathlib import Path
import unittest
import candidate_e as e

HERE = Path(__file__).resolve().parent


def read_csv(path):
    with (HERE/path).open() as f:
        return list(csv.DictReader(f))


class AssemblyE(unittest.TestCase):
    def test_pad(self):
        rows = read_csv('../../kicad/switch-hf-rc1/population.csv')
        parts = {p['Reference']:(p['Value'],p['Part ID']) for p in rows}
        for r in ('R806','R808'):
            self.assertEqual(parts[r],('15R','C2078730'))
        self.assertEqual(parts['R807'],('1k','C4410'))
        q = e.option(next(e.route.selected()),(15,1000))
        self.assertEqual(q.pad(),(14.85,1010.,14.85))
        self.assertEqual(q.r612,18000)
        self.assertIn('R807 mid 0 1010.0',e.route.deck(q,0,.8))

    def test_route_grid(self):
        rows = read_csv('etrace.csv')
        self.assertEqual(len(rows),712)
        self.assertEqual({float(r['low_Vf_y_mm']) for r in rows},set(e.route.ROWS))
        self.assertEqual({(r['arm'],r['shunt']) for r in rows},{('15','1000')})
        for g,peak in ((.5,57.472),(.99,96.191)):
            a = [r for r in rows if float(r['gamma'])==g]
            self.assertEqual(set(range(0,360,15))-{int(r['degrees']) for r in a},set())
            self.assertAlmostEqual(max(float(r['peak_mA']) for r in a),peak,delta=.02)

    def test_heat_profiles(self):
        rows=read_csv('epower.csv')
        self.assertEqual(len(rows),128)
        for k,mw in [('R806_mW',575.48),('R807_mW',11.78),('R808_mW',556.77)]:
            self.assertAlmostEqual(max(float(x[k]) for x in rows),mw,delta=.02)

    def test_extended_trace_and_detector(self):
        rows = read_csv('ecopper.csv')
        self.assertEqual(len(rows),96)
        self.assertEqual({x['state'] for x in rows},{'open','tx','rx'})
        self.assertAlmostEqual(max(float(x['peak_mA']) for x in rows),96.65225,delta=.03)
        self.assertAlmostEqual(max(float(x['RF3_peak_V']) for x in rows),.66543,delta=.003)
        reference, = [r for r in read_csv('echeck.csv') if r['arm']=='15' and r['shunt']=='1000']
        self.assertLess(float(reference['cold_0p5W_mV']),73.33)
        self.assertGreater(float(reference['stuck_RX_dBm']),0)
        self.assertAlmostEqual(float(reference['A_min_dB']),-22.812,delta=.003)

    def test_ngspice_link(self):
        from shutil import which
        if not which('ngspice'):
            self.skipTest('ngspice required')
        q=e.option(list(e.route.selected())[-1],(15,1000))
        result=e.copper_trial((q,0,.8,False))
        row, = [x for x in read_csv('ecopper.csv') if x['MHz']=='54' and x['gamma']=='0.99'
                and x['state']=='open' and x['low_Vf_y_mm']=='29.25' and x['nH_per_mm']=='0.8'
                and x['low_Vf_return_nH']=='0.25']
        for actual,k in zip(result[-3:],('peak_mA','RF3_peak_V','RF3_final_rms_V')):
            self.assertAlmostEqual(actual,float(row[k]),delta=.001)

    def test_phase_and_transfer(self):
        rows = read_csv('ephase.csv')
        self.assertEqual(len(rows),120)
        for w in (.5,1,2,4,6):
            group = [r for r in rows if float(r['watts'])==w]
            self.assertEqual({int(r['degrees']) for r in group},set(range(0,360,15)))
            for r in group:
                if w <= 2:
                    self.assertLess(float(r['crest_mV']),float(r['trip_mV']))
                else:
                    self.assertGreater(float(r['trough_mV']),float(r['trip_mV']))
        curves = read_csv('etransfer.csv')
        self.assertEqual(len(curves),27)
        margins = {(x['common_db'],x['series_ohms']):float(x['margin_dB'])
                   for x in curves if x['pad']=='E'}
        self.assertGreater(margins['0','2'],0)
        self.assertLess(margins['-0.2','2'],0)
        self.assertLess(margins['0','6'],0)

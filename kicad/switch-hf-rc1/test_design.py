"""Offline regression checks against the saved board and assembly map."""
import csv
from itertools import product
import unittest

from review import D, BOARD, boardside, fit, kid, kids, net, number, placements


class Design(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root, cls.fp = boardside()
        cls.n = {(r,int(p[1]) if p[1].isdigit() else p[1]): net(p)
                 for r,f in cls.fp.items() for p in kids(f,'pad') if p[1]}

    def test_board_nets(self):
        self.assertEqual(set(self.fp)-set(D.ALL),set('H1 H2 H3 H4 TH1 TH2 TH3'.split()))
        for ref,p in D.ALL.items():
            f = self.fp[ref]
            self.assertEqual(p.fp,f[1])
            pads = [pad for pad in kids(f,'pad') if pad[1]]
            self.assertEqual(set(p.pins), {pad[1] for pad in pads},ref)
            for pad in pads:
                self.assertEqual(p.pins[pad[1]], net(pad), (ref,pad[1]))
        self.assertEqual(sum(len(p.pins) for p in D.ALL.values()),434)

    def test_compact_interfaces(self):
        a,b = fit.footprints(fit.PCB),fit.footprints(BOARD)
        self.assertEqual(fit.pcb.load(BOARD)['outline'],(100.,100.,180.,156.))
        for ref,old in zip('J301 J302 J801 J1001 J101 J201 T301 T302'.split(),
                           'J1 J2 J3 J4 J6 J7 T1 T2'.split()):
            for field in ('x','y','rot'):
                self.assertAlmostEqual(a[old][field]%360,b[ref][field]%360,msg=ref)
        for ref in ('T301','T302'):
            self.assertEqual(fit.pad_map(BOARD,ref),fit.pad_map(fit.DONOR,'T302'))
        self.assertEqual(sorted((x,y) for x,y,_ in a['J6']['holes']),
                         sorted((x,y) for x,y,_ in b['J101']['holes']))

    def test_population(self):
        rows = list(placements(self.root,self.fp))
        with (D.HERE/'placement.csv').open() as f:
            self.assertEqual(list(csv.reader(f))[1:],[list(map(str,row)) for row in rows])
        self.assertEqual(len(rows),140)
        self.assertEqual({row[0] for row in rows if row[1]!='SMT'}, {'T301','T302','J701'})
        self.assertTrue(all(row[5]=='F.Cu' for row in rows))
        self.assertFalse(any('PE4239' in p.mpn for p in D.ALL.values()))
        self.assertEqual(D.ALL['U801'].mpn,'PE42540G-Z')
        self.assertEqual(D.ALL['U903'].mpn,'ERA-3SM+')

    def test_contacts(self):
        self.assertEqual({r for r in D.ALL if r.startswith('K')},{'K901','K1001'})
        for ref in ('K901','K1001'):
            self.assertEqual(fit.pad_map(BOARD,ref),fit.pad_map(fit.DONOR,'K1001'))
        for ref,names in [('K901','+5V BYP_LINE RXOUT SWB_LNA SWA_LNA RXOUT_RAW BYP_LINE GAIN_RETURN'),
                          ('K1001','+5V GND FS_NODE - - FS_NODE GND RLY_COIL'),
                          ('R1006','RXOUT FS_NODE'),('C1003','FS_NODE SDR_OUT'),
                          ('U903','LNA_IN GND LNA_OUT GND'),('C902','SWA_LNA LNA_IN'),
                          ('C903','LNA_OUT SWB_LNA'),('J701','PTT_IN GND'),
                          ('R716','PTT_IN PTT_N'),('R1008','ARMED RLY_G'),
                          ('R906','GAIN_COIL GAIN_GATE'),('Q903','GAIN_GATE GND GAIN_RETURN'),
                          ('Q1001','RLY_G GND RLY_COIL'),('U103','GND RAILS_OK +5V'),
                          ('U104','GND RAILS_OK 3V3D')]:
            self.assertEqual([self.n[ref,i+1] or '-' for i in range(len(names.split()))],names.split(),ref)
        for pin,expect in ((2,'ISO50_4'),(7,'RXANT_SW'),(13,'RXOUT_RAW'),(18,'ISO50_1'),
                           (23,'TAP_HF'),(29,'CTL2'),(30,'CTL1')):
            self.assertEqual(self.n['U801',pin],expect)
        for ref in ('R725','R726','R727'):
            self.assertEqual(self.n[ref,2],'GND')

    def test_static_priority(self):
        # Boolean levels only. The Schmitt RC state is an independent input.
        inputs = 'RAILS_OK ARM_REQ GAIN_REQ BIAS_REQ CMP_HF_N PTT_N HOLD_RC CTL1_IN CTL2_IN'.split()
        for bits in product((False,True),repeat=len(inputs)):
            rails,arm,gain,bias,rf,ptt,held,c1,c2 = bits
            v = dict(zip(inputs,bits),GND=False)
            def read(ref,i):
                return v[self.n[ref,i]]
            def gate(ref,out,*pins):
                v[self.n[ref,out]] = all(read(ref,i) for i in pins)
            gate('U706',7,1,2)
            gate('U706',3,5,6)
            gate('U703',4,1,3,6)
            v[self.n['U704',4]] = read('U704',3 if read('U704',6) else 1)
            gate('U705',7,1,2)
            gate('U705',3,5,6)
            gate('U707',4,1,3,6)
            armed = rails and arm
            receive = armed and rf and ptt and held
            self.assertEqual((v['ARMED'],v['GAIN_COIL'],v['TX_HOLD_N'],v['LNA_EN'],
                              read('U801',30),read('U801',29)),
                             (armed,armed and gain,receive,receive and gain and bias,
                              receive and c1,receive and c2),bits)

    def test_rf_tracks(self):
        keys = set('ANT_HF RADIO_HF TAP_HF FWD_HF RXOUT_RAW BYP_LINE SWA_LNA LNA_IN LNA_OUT SWB_LNA RXOUT FS_NODE SDR_OUT RXANT_SW RXANT_IN'.split())
        self.assertFalse({net(v) for v in kids(self.root,'via')} & keys)
        tracks = [seg for seg in kids(self.root,'segment') if net(seg) in keys]
        self.assertEqual(keys,{net(seg) for seg in tracks})
        self.assertTrue(all(kid(seg,'layer')[1]=='F.Cu' for seg in tracks))
        for seg in tracks:
            if net(seg) in ('ANT_HF','RADIO_HF') and all(107.1<=number(seg,p)[0]<=172.9 for p in ('start','end')):
                self.assertGreaterEqual(float(kid(seg,'width')[1]),2.0)


if __name__ == '__main__':
    unittest.main()

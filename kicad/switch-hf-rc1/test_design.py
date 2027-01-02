"""Offline regression checks against the saved board and assembly map."""
import csv
from math import dist
from test_inhibit import check_priority
import unittest

from review import D, BOARD, boardside, fit, kid, kids, net, number, placements


class Design(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root, cls.fp = boardside()
        cls.n = {(r,int(p[1]) if p[1].isdigit() else p[1]): net(p)
                 for r,f in cls.fp.items() for p in kids(f,'pad') if p[1]}

    def test_board_nets(self):
        self.assertEqual(set(self.fp)-set(D.ALL),set('H1 H2 H3 H4 TH1 TH2 TH3 FID1 FID2 FID3'.split()))
        for ref,p in D.ALL.items():
            f = self.fp[ref]
            self.assertEqual(p.fp,f[1])
            pads = [pad for pad in kids(f,'pad') if pad[1]]
            self.assertEqual(set(p.pins), {pad[1] for pad in pads},ref)
            for pad in pads:
                self.assertEqual(p.pins[pad[1]], net(pad), (ref,pad[1]))
        self.assertEqual(sum(len(p.pins) for p in D.ALL.values()),533)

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
        self.assertEqual(len(rows),179)
        self.assertEqual(kid(kid(self.root,'title_block'),'rev')[1],'RC1-D')
        self.assertIn('exclude_from_pos_files',kid(self.fp['J201'],'attr'))
        self.assertEqual({row[0] for row in rows if row[1]!='SMT'}, {'T301','T302','J701'})
        self.assertTrue({'C906','C907'} <= {r[0] for r in rows})
        self.assertTrue(all(row[5]=='F.Cu' for row in rows))
        self.assertFalse(any('PE4239' in p.mpn for p in D.ALL.values()))
        self.assertEqual(D.ALL['U801'].mpn,'PE42540G-Z')
        self.assertEqual(D.ALL['U903'].mpn,'ERA-3SM+')

    def test_contacts(self):
        self.assertEqual({r for r in D.ALL if r.startswith('K')},{'K901','K1001'})
        for ref in ('K901','K1001'):
            self.assertEqual(fit.pad_map(BOARD,ref),fit.pad_map(fit.DONOR,'K1001'))
        for ref,names in [('T301','RADIO_HF ANT_HF GND TAP_RAW GND'),
                          ('T302','TAP_RAW FWD_HF RADIO_HF GND GND'),
                          ('R806','TAP_RAW TAP_MID'),('R807','TAP_MID GND'),('R808','TAP_MID TAP_HF'),
                          ('K901','+5V BYP_LINE RXOUT SWB_LNA SWA_LNA RXOUT_RAW BYP_LINE GAIN_RETURN'),
                          ('K1001','+5V GND FS_NODE - - FS_NODE GND RLY_COIL'),
                          ('R1006','RXOUT FS_NODE'),('C1003','FS_NODE SDR_OUT'),
                          ('U903','LNA_IN GND LNA_OUT GND'),('C902','SWA_LNA IN_MATCH'),
                          ('R908','IN_MATCH LNA_IN'),('R909','LNA_OUT OUT_MATCH'),
                          ('C906','IN_MATCH GND'),('C907','OUT_MATCH GND'),
                          ('Q701','TX_LED_GATE 3V3D TX_LED_DRIVE'),
                          ('D702','GND LED_TX_A'),('R730','TX_HOLD_N TX_LED_GATE'),
                          ('C903','OUT_MATCH SWB_LNA'),('J701','PTT_IN GND'),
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

    def test_rc1d_parts(self):
        for ref, value, code in [('R806','8.2R','C5925377'),('R808','8.2R','C5925377'),
                                 ('R807','390R','C4491'),('R601','820R','C2792801'),
                                 ('C902','10nF','C15195'),('C903','10nF','C15195')]:
            part = D.ALL[ref]
            self.assertEqual((part.value,part.lcsc), (value,code), ref)
            if ref[0]=='R':
                self.assertIn('1206',self.fp[ref][1])
        self.assertEqual({(ref,p) for (ref,p),n in self.n.items() if n=='TAP_RAW'},
                         {('T301',4),('T302',1),('R806',1)})
        for ref in ('D801','D803','D804','D805') + tuple('D'+str(i) for i in range(809,817)):
            self.assertEqual({self.n[ref,1], self.n[ref,2]}, {'TAP_HF','GND'})

    def test_monitor_and_reserve(self):
        for ref, pin, signal, fb, ohms in [
                ('R210',1,'CLR_N','CLR_FB','1k'), ('R211',2,'TX_HOLD_N','HOLD_FB','22k'),
                ('R212',3,'CMP_HF_N','RF_FB','1k'), ('R213',12,'SEND_N','SEND_FB','1k')]:
            self.assertEqual((self.n['U201',pin],self.n[ref,1],self.n[ref,2],D.ALL[ref].value),
                             (fb,signal,fb,ohms))
        for ref, a, b in [('C121','3V3_SAFE','GND'),('D1002','RLY_COIL','GND'),
                          ('D901','+5V','GAIN_RETURN'),('R910','SWA_LNA','GND'),
                          ('R911','SWB_LNA','GND')]:
            self.assertEqual((self.n[ref,1],self.n[ref,2]),(a,b))
        self.assertEqual([D.ALL['R'+str(i)].lcsc for i in range(301,305)],
                         ['C2765767'] + ['C620871']*3)
        self.assertEqual([D.ALL[r].value for r in ['C906','C907','R908','R909','D1002']],
                         ['15pF','15pF','10R','10R','BZT52C15S'])
        self.assertEqual(D.ALL['C121'].mpn,'T520B107M010ATE070')
        self.assertEqual(sum(self.n.get((r,1))=='TAP_HF' for r in D.ALL if r.startswith('D')),6)
        self.assertEqual(sum(self.n.get((r,2))=='TAP_HF' for r in D.ALL if r.startswith('D')),6)

    def test_polarity_witnesses(self):
        # Top side, +Y up and lower-left datum, independent of feeder angles.
        from math import cos, sin, radians
        by_ref = {row[0]:row for row in placements(self.root,self.fp)}
        for ref, angle, x1, y1 in [('D1002',270,70.25,27.80), ('C121',180,13.95,40.38)]:
            row = by_ref[ref]
            self.assertEqual((row[4],row[5]),(angle,'F.Cu'))
            p = next(p for p in kids(self.fp[ref],'pad') if p[1]=='1')
            dx,dy = number(p,'at')
            t = radians(row[4])
            self.assertAlmostEqual(float(row[2])+dx*cos(t)+dy*sin(t),x1)
            self.assertAlmostEqual(float(row[3])+dx*sin(t)-dy*cos(t),y1)

    def test_user_legends(self):
        labels = {g[1]:g for g in kids(self.root,'gr_text') if kid(g,'layer')[1]=='B.SilkS'}
        for title in ('SDR','RX ANT','NO TX','1','GND','SEND','DRY CONTACT'):
            self.assertIn('mirror',kid(kid(labels[title],'effects'),'justify'))
        for name,x in [('1',158.5),('GND',161.04)]:
            self.assertAlmostEqual(number(labels[name],'at')[0],x)

    def test_static_priority(self):
        check_priority(self, self.n)

    def test_switch_requests(self):
        # pSemi DOC-77985-6.01 tables 5 and 7. V1 then V2 is the reverse
        # of the firmware request order. Read the physical pad nets.
        selected_pin = {(0,0):18, (1,0):7, (0,1):23, (1,1):2}
        for request, source in [('00','ISO50_1'), ('01','RXANT_SW'),
                                ('10','TAP_HF'), ('11','ISO50_4')]:
            levels = dict(zip(('CTL1','CTL2'),map(int, request)))
            code = tuple(levels[self.n['U801', n]] for n in (29,30))
            self.assertEqual(self.n['U801',selected_pin[code]], source)

    def test_short_routes(self):
        for key, limit, holes in [('TX_HOLD_N', 30, 4), ('+5V_SW', 5, 0),
                                  ('N_HF', 6, 0), ('OUT_HF', 20, 0)]:
            seg = [s for s in kids(self.root,'segment') if net(s)==key]
            self.assertTrue(seg, key)
            length = sum(dist(number(s,'start'),number(s,'end')) for s in seg)
            self.assertLess(length, limit, key)
            self.assertLessEqual(sum(net(v)==key for v in kids(self.root,'via')),holes,key)
        # Local bypass links on the component layer to U801 pin 27.
        direct = {frozenset((number(t,'start'),number(t,'end')))
                  for t in kids(self.root,'segment') if net(t)=='3V3_SAFE'
                  and kid(t,'layer')[1]=='F.Cu' and float(kid(t,'width')[1])>=.25}
        path = [(145.7925,135.75),(144.25,135.75),(144.2,134.575),(142.35,134.575)]
        for a,b in zip(path,path[1:]):
            self.assertIn(frozenset((a,b)), direct)
        for t in kids(self.root,'segment'):
            if net(t)!='+5V' or kid(t,'layer')[1]!='F.Cu':
                continue
            a,b = number(t,'start'), number(t,'end')
            for k in range(int(10*dist(a,b))+1):
                f = k/max(1,int(10*dist(a,b)))
                x,y = (u+(v-u)*f for u,v in zip(a,b))
                self.assertFalse(156.6<x<162.2 and 114.2<y<119.0, (x,y))

    def test_rf_tracks(self):
        keys = set('ANT_HF RADIO_HF TAP_RAW TAP_MID TAP_HF FWD_HF RXOUT_RAW BYP_LINE SWA_LNA IN_MATCH LNA_IN LNA_OUT OUT_MATCH SWB_LNA RXOUT FS_NODE SDR_OUT RXANT_SW RXANT_IN'.split())
        self.assertFalse({net(v) for v in kids(self.root,'via')} & keys)
        tracks = [seg for seg in kids(self.root,'segment') if net(seg) in keys]
        self.assertEqual(keys,{net(seg) for seg in tracks})
        self.assertTrue(all(kid(seg,'layer')[1]=='F.Cu' for seg in tracks))
        for seg in tracks:
            if net(seg) in ('ANT_HF','RADIO_HF') and all(107.1<=number(seg,p)[0]<=172.9 for p in ('start','end')):
                self.assertGreaterEqual(float(kid(seg,'width')[1]),2.0)


if __name__ == '__main__':
    unittest.main()

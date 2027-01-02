"""Generate the compact board using a routing core and an explicit six-layer reference stack."""
import sys
import schematic as sch
import design as D
import pcb07_gen as A
import pcb07_model as M
import pcb07_kio as K
import pcb07_layout as L
import pcb07_render as render

root = D.HERE
M.NAME = sch.NAME
M.PRJ = root
M.G.SHARE = sch.SHARE
M.D = K.D = D
K.NS = sch.NS
M.Footprint.cache.clear()


def library(fp):
    lib, name = fp.split(':')
    directory = {'rig-iq': sch.DONOR / 'footprints', 'rc1': root}.get(lib, sch.SHARE/'footprints')
    return directory / (lib+'.pretty') / (name+'.kicad_mod')


M.fp_path = library
A.Board.W, A.Board.H = L.W, L.H = 80, 56
L.MOUNT_M3 = [(20,4),(60,4),(4,24),(76,24)]
L.TOOLING = [(2,2),(78,2),(72.4,54.5)]
L.FIDUCIALS = [(6, 2.15), (74, 2.15), (2.2, 48.6)]
L.LAUNCHES = ['J301','J302','J801','J1001']
L.CUTOUTS = []
L.HF_VOID = (0,6.4,80,13.6)
L.BRANCH_VOIDS = [('voltage sample takeoff', [(23.2,10),(30.4,10),(30.4,23),(23.2,23)])]
L.CPL_POUR_KEEPOUT = (-12,-12,-10,-10)
L.CPL_X0, L.CPL_X1, L.CPL_YM, L.CPL_YT, L.Y_VU = -12,-10,-12,-12,65
L.SMALL_VIAS = set()
L.SIGNAL_VIAS = [('USB_DM',13.05,44.5),('USB_DP',14.95,44.5),
                 ('USB_DM',29.95,47.43),('USB_DP',29.95,48.23)]
L.V33_POLYS = [[(1,36),(44,36),(44,43.8),(63.8,43.8),(63.8,54.9),(1,54.9)]]
# Only slow control and supply nets may cross the RX pickoff on the back.
# Two new ground planes separate L6 from the top-side receiver.
L.GATE_NETS = {'+5V', '+5V_RF', 'GAIN_COIL', 'LNA_EN', 'ARMED', '3V3D', 'GAIN_RETURN', 'RLY_COIL'}
L.GATES = [('under RX antenna', 52.2, 41, 64.5, 49.5),
           ('to output and relay coils', 55.2, 30, 71, 41)]
A.HV = {'ANT_HF','RADIO_HF'}
A.VU_THRU = set()
L.FENCED = A.KEEPSET = A.RF = A.HV | set('TAP_RAW TAP_MID TAP_HF FWD_HF ISO50_1 ISO50_4 RXANT_IN RXANT_SW RXOUT_RAW RXOUT BYP_LINE SWA_LNA SWB_LNA IN_MATCH OUT_MATCH LNA_IN LNA_OUT FS_NODE SDR_OUT'.split())
A.POWER |= {'GAIN_RETURN', '3V3_SAFE', 'VIN_SAFE', 'SAFE_CHG'}
L.TEXTS = [('rig-iq   /   HF RC1-E', 37, 1.35), ('RADIO', 8.5, 4.0), ('ANT', 70, 4.0)]
# Dense board. Give test pads the same designator placement rules as other parts.
K.TP.labels = lambda b: []
K.REFS.PASSIVE = {name for name,_ in K.REFS.CLASSES} | {'probe pads'}
K.REFS.CLASSES = [('probe pads', r'TP\d+')] + K.REFS.CLASSES
L.FIXED = {
    'J302':(2.7,10,180), 'J301':(77.3,10,0), 'T301':(44,10,0), 'T302':(21,28,180),
    'R301':(2.1,35,90), 'R302':(6.15,35,90), 'R303':(2.1,43,270), 'R304':(6.15,43,270),
    'J101':(14,52.3,0), 'D102':(14,44.5,-90), 'U201':(34,46.5,180),
    'D702':(2,51,0), 'D201':(2,53.6,0), 'SW201':(41,52.6,0), 'J201':(46.5,53.6,90),
    'J701':(58.5,53.6,90),
    'U801':(48,36.5,0), 'R801':(50.75, 32.99, 0), 'R802':(46.75, 40.83, -90),
    'D801':(44.45,29.25,180), 'D803':(49.05,29.25,180),
    'D804':(44.45,31.3,180), 'D805':(49.05,31.3,180),
    'R806':(39.2, 23.4, 270), 'R808':(40.35, 27.15, 0), 'R807':(41.55, 23.4, 90),
    'R305':(51.6, 29.1, 270),
    'D809':(44.45,27.25,180),'D810':(49.05,27.25,180),
    'D811':(44.45,25.3,180),'D812':(49.05,25.3,180),
    'D813':(44.45,23.34,180),'D814':(49.05,23.34,180),
    'D815':(44.45,21.38,180),'D816':(49.05,21.38,180),
    'R910':(54.25, 21.32, 180), 'R911':(63.87, 20.90, 90),
    'R210':(39.12, 47.22, 180),'R211':(43.25, 41.5, 180),
    'R212':(25.26, 42.10, 90),'R213':(25.34, 44.15, 270),
    'C121':(12.41, 15.62, 180),
    'K901':(59,27.25,180), 'U903':(59.4,16.6,-90),
    'C902':(55.90, 20.85, 90), 'C903':(62.90, 20.85, 270),
    'L902':(64.65,17.1,180), 'L901':(68.15,17.1,180), 'R905':(72.1,17.25,180),
    'C110':(73.75,15.05,0), 'C109':(76.45,16.8,0), 'FB102':(49.995, 50.23, 90),
    'Q901':(70.45, 20.6, 0), 'Q902':(66.43, 20.15, 0), 'C905':(74,18.95,0),
    'R902':(70,23.6,0), 'R903':(65.2,23.6,0), 'R904':(67.55,23.6,0),
    'K1001':(62.85,38.05,0), 'J1001':(77.3,37,0),
    'D1001':(68.65,37.15,90), 'D1003':(68.65,42.15,90),
    'D1004':(70.75,37.15,90), 'D1005':(70.75,42.15,90),
    'R1006':(57.15,39.65,0), 'R1005':(56.4,41.65,-90),
    'C1003':(72.66,39.65,0), 'R1011':(73.45,35.82,90),
    'J801':(77.3,50,0), 'C803':(72.7,50,180), 'R804':(73.5,48.15,90),
    'D802':(69.9,47.5,90), 'D806':(69.9,52.5,90), 'D807':(67.8,47.5,90), 'D808':(67.8,52.5,90),
    'R805':(65.6,50.825,-90),
}
L.STRIP_FENCES = []
L.FIXED.update({
    'C1002': (71.0, 27.0, 0),
    'C101': (23.88, 46.5, 0),
    'C102': (21.25, 54.25, 0),
    'C103': (27.5, 50.25, 0),
    'C104': (27.0, 51.75, 0),
    'C113': (48.25, 47.0, 180),
    'C114': (48.75, 48.5, 270),
    'C115': (23.75, 54.92, 0),
    'C116': (27.0, 53.0, 0),
    'C203': (29.57, 46.12, 90),
    'C601': (13.25, 38.0, 90),
    'C603': (16.79, 42.3, 0),
    'C604': (22.5, 37.75, 90),
    'C701': (25.75, 36.75, 180),
    'C702': (25.0, 38.0, 0),
    'C704': (34.42, 37.5, 90),
    'C706': (37.53, 31.85, 90),
    'C707': (38.69, 39.21, 0),
    'C708': (53.75, 51.25, 180),
    'C709': (43.0, 46.0, 0),
    'C710': (44.5, 46.5, 90),
    'C801': (42.35, 33.80, 90),
    'C802': (44.2, 33.80, 90),
    'R908': (57.34, 20.85, 90), 'R909': (61.46, 20.85, 270),
    'C906': (58.45, 20.85, 90), 'C907': (60.35, 20.85, 90),
    'Q701': (6.48, 48.78, 0), 'R730': (36.10, 36.07, 0),
    'C901': (64.75, 31.75, 0),
    'D1002': (70.25, 29.25, 270),
    'D101': (24.68, 51.78, 90),
    'D601': (10.30, 42.45, 270),
    'D602': (13.01, 39.82, 180),
    'D703': (52.75, 48.93, 180),
    'D901': (67.0, 26.25, 0),
    'F101': (21.5, 50.5, 270),
    'FB101': (20.88, 46.5, 180),
    'JP201': (35.25, 40.25, 90),
    'JP202': (32.5, 41.0, 90),
    'Q1001': (71.75, 32.75, 180),
    'Q101': (46.0, 49.5, 0),
    'Q903': (67.25, 29.25, 180),
    'R1008': (72.0, 30.0, 270),
    'R1009': (73.25, 29.75, 90),
    'R101': (11.5, 45.75, 90),
    'R102': (16.5, 45.75, 90),
    'R103': (43.0, 48.5, 180),
    'R104': (43.0, 49.75, 180),
    'R105': (29.0, 53.0, 0),
    'R202': (38.94, 49.7, 270),
    'R209': (5.25, 53.0, 180),
    'R601': (9.32, 38.15, 270),
    'R602': (11.27, 37.50, 90),
    'R612': (16.79, 43.47, 0),
    'R603': (13.0, 41.25, 180),
    'R609': (13.25, 36.25, 180),
    'R610': (18.75, 42.5, 0),
    'R611': (22.75, 39.25, 0),
    'R701': (27.0, 38.0, 0),
    'R702': (27.75, 36.75, 0),
    'R703': (27.75, 39.25, 180),
    'R705': (27.75, 40.5, 0),
    'R707': (37.25, 41.7, 270),
    'R710': (37.10, 38.98, 90),
    'R711': (35.5, 37.5, 90),
    'R712': (44.3, 38.75, 270),
    'R713': (41.98, 39.45, 0),
    'R714': (5.5, 51.02, 180),
    'R715': (55.52, 48.48, 90),
    'R716': (58.105, 47.22, 0),
    'R722': (36.9, 29.36, 0),
    'R723': (40.03, 34.36, 0),
    'R724': (39.93, 40.99, 0),
    'R725': (42.75, 47.25, 180),
    'R726': (41.0, 46.0, 0),
    'R727': (46.25, 47.0, 0),
    'R906': (69.0, 32.0, 90),
    'R907': (67.25, 31.75, 180),
    'TP101': (35.25, 53.5, 0),
    'TP103': (23.5, 44.5, 0),
    'TP104': (21.25, 43.0, 0),
    'TP1002': (75.5, 30.0, 0),
    'TP107': (35.25, 51.25, 0),
    'TP601': (23.5, 42.0, 0),
    'TP701': (19.0, 44.25, 0),
    'TP702': (38.875, 42.75, 0),
    'TP703': (51.85, 38.47, 0),
    'TP704': (52.92, 40.6, 0),
    'TP705': (36.44, 34.5, 0),
    'TP706': (34.35, 28.985, 0),
    'TP707': (64, 53.35, 0),
    'U101': (27.10, 47.25, 270),
    'U103': (32.0, 52.0, 180),
    'U104': (28.0, 43.25, 0),
    'U601': (18.0, 39.0, 0),
    'U701': (25.25, 39.75, 180),
    'U703': (31.75, 37.5, 180),
    'U704': (35, 31.7, 0),
    'U705': (40.50, 37, 180),
    'U706': (42.75, 43.75, 180),
    'U707': (47.5, 44.40, 90),
    'U710': (40.23, 30.5, 0), 'C713': (37.1, 28.29, 0),
    'U708': (53.82, 45.32, 180), 'C711': (50.86, 45.55, 270),
    'U709': (59.0, 49.63, 0), 'C712': (62.28, 50.5, 270),
    'R728': (34.12, 34.35, 0),
    'R729': (49.79, 43.56, 90),
    'R106': (8.86, 19.07, 90), 'D103': (8.86, 15.69, 270),
    'C120': (15.96, 15.62, 90),
    'U106': (19.96, 15.62, 180), 'C119': (17.48, 15.62, 90),
    'U105': (35.7, 22.15, 180), 'C117': (34.2, 24.98, 180),
    'C118': (32.82, 22.26, 90), 'R107': (22.48, 15.62, 90),
})


def paths():
    r = []
    def add(net, *points, w=.34):
        r.append((net,'F',w,points))
    for net, ref, x, direction, num in [('RADIO_HF','J302',5.1,1,1),('ANT_HF','J301',74.9,-1,2)]:
        add(net,(ref,1),(x,10),w=1.2)
        add(net,(x,10),(x+direction,10),w=1.5)
        add(net,(x+direction,10),(x+2*direction,10),w=1.8)
        add(net,(x+2*direction,10),('T301',num),w=2)
    add('RADIO_HF',(26.8,10),('T302',3),w=2)
    add('FWD_HF',('T302',2),(11.5,32.5),(10.9,32.5),(4.4,39),(2.1,39),w=.6)
    for i in (301,302,303,304):
        x = 2.1 if i%2 else 6.15
        add('FWD_HF',('R'+str(i),1),(x,39),w=.6)
    add('FWD_HF',(4.4,39),(6.15,39),w=.6)
    add('FWD_HF',(9.32,34.08),('R601',1))
    add('TAP_RAW',('T302',1),(34.67,28),(37.93,24.74),(37.93,23.2075),('R806',1))
    add('TAP_RAW',('R806',1),(42.5375,18.6),('T301',4))
    add('TAP_MID',('R806',2),('R807',1))
    add('TAP_MID',('R806',2),(39.2,27.15),('R808',1))
    add('TAP_HF',('R808',2),(42.1,27.15),(43.225,28.275),(46.75,28.275))
    add('TAP_HF',(46.75,21.35),(46.75,33.35),('U801',23))
    for a,b in ((801,803),(804,805),(809,810),(811,812),(813,814),(815,816)):
        add('TAP_HF',('D'+str(a),1),('D'+str(b),2))
    add('TAP_HF',('R305',1),(51.6,28.275),(46.75,28.275))
    add('ISO50_1',('U801',18),(49.25,32.99),('R801',1))
    add('ISO50_4',('U801',2),('R802',1))
    add('CTL2',('U705',3),(44,36.675),(44.075,36.75),('U801',29),w=.20)
    add('CTL1',('U801',30),(44.5,37.25),(44.3,37.45),('R712',1),w=.20)
    add('RXOUT_RAW',('U801',13),(51.8,36.25))
    add('RXOUT_RAW',(51.8,36.25),(52.55,35.5),(52.55,27),(53.9,25.65),('K901',6))
    add('BYP_LINE',('K901',7),('K901',2))
    for a, p, q in [('C902',5,1),('C903',4,3)]:
        add('SWA_LNA' if p==5 else 'SWB_LNA',('K901',p),(55.5 if p==5 else 62.5,21.85),(a,1 if p==5 else 2))
    add('SWA_LNA',('R910',1),('C902',1),w=.2)
    add('SWB_LNA',('R911',1),('C903',2),w=.2)
    add('IN_MATCH',('C902',2),(56.35,20.37),(56.65,20.67),(56.65,21.06),(56.95,21.36),('R908',1),('C906',1))
    add('LNA_IN',('R908',2),('U903',1))
    add('OUT_MATCH',('C903',1),(62.45,20.37),(62.15,20.67),(62.15,21.06),(61.85,21.36),('R909',2),('C907',1))
    add('LNA_OUT',('R909',1),('U903',3))
    # VDD27 exits between the two grounded LGA lands. Stay on top to the HF bypass.
    rail = D.ALL['U801'].pins['27']
    add(rail,('U801',27),(44.25,35.75),('C802',1),w=.25)
    add(rail,('C802',1),('C801',1),w=.32)
    add('LNA_OUT',('U903',3),('L902',2))
    add('RXOUT',('K901',3),(64,25.65),(64,29.05),(63.4,29.65),(61.1,29.65),(60.7,30.05),(60.7,32.05),(60.25,32.5),(57.4,32.5),(56.64,33.26),('R1006',1))
    add('RXOUT',('R1006',1),('R1005',1))
    add('FS_NODE',('R1006',2),('K1001',3),('K1001',6),('C1003',1))
    for a,b in ((1001,1003),(1004,1005)):
        add('FS_NODE',('D'+str(a),1),('D'+str(b),2))
    add('SDR_OUT',('C1003',2),(73.435,37),('J1001',1))
    add('SDR_OUT',('R1011',1),(73.45,37))
    add('RXANT_IN',('J801',1),('C803',1))
    add('RXANT_IN',('R804',1),(73.5,50))
    add('RXANT_SW',('U801',7),(49.25,40))
    add('RXANT_SW',(49.25,40),(52.5,43.25),(58.5,43.25),(65.25,50),('C803',2))
    for a,b in ((802,806),(807,808)):
        add('RXANT_SW',('D'+str(a),1),('D'+str(b),2))
    add('RXANT_SW',('R805',1),(65.6,50))
    # Keep the detector envelope on the top layer through the amplifier pin gaps.
    add('OUT_HF',('D602',1),(14.16,40.27),(21.5,40.27),(21.88,40.65),
        (23.5,40.65),('TP601',1),w=.2)
    add('OUT_HF',(23.5,40.65),(23.5,40.0125),('U701',4),w=.2)
    add('OUT_HF',('D602',1),(13.25,39.36),('C601',1),w=.2)
    add('OUT_HF',('D602',1),(13.51,40.02),('R603',1),w=.2)
    # Avoid a long loop between the two sides of each reversible USB contact.
    add('USB_DP',('J101','A6'),(13.75,47.25),(14.75,47.25),('J101','B6'),w=.2)
    add('USB_DP',(14.75,47.25),(14.95,47.05),('D102',6),('D102',1),w=.2)
    add('USB_DM',('J101','A7'),(14.25,49.25),(13.25,49.25),('J101','B7'),w=.2)
    add('USB_DM',('J101','B7'),(13.25,47.25),(13.05,47.05),('D102',4),('D102',3),w=.2)
    # Route the long USB pair together on B.Cu. Same transition count, no vias in pads.
    r.append(('USB_DM','B',.21,[(13.05,44.5),(13.81,43.74),(15.5,43.74),
                                (19.165,47.405),(29.40,47.405),(29.95,47.43)]))
    r.append(('USB_DP','B',.21,[(14.95,44.5),(15.74,44.5),
                                (19.025,47.785),(29.505,47.785),(29.95,48.23)]))
    add('USB_DM',(29.95,47.43),('U201',17),w=.21)
    add('USB_DP',(29.95,48.23),('U201',18),w=.21)
    # Neck down at the five LGA signal escapes to clear adjacent ground spokes.
    return [(net,layer,.25 if any(q[0]=='U801' for q in pts) else w, pts)
            for net,layer,w,pts in r]


L.routes = paths


def make():
    b = A.Board()
    A.place_fixed(b)
    if set(b.parts).difference(b.comps):
        raise RuntimeError('Unplaced components')
    A.hand_route(b)
    return b


if __name__ == '__main__':
    b = make()
    clear, court, opened = A.check(b)
    print('clearance',clear[:25], 'courts',court[:15])
    print('open RF', [e for e in opened if e.split(':')[0] in A.RF])
    render.render(b,root/'output'/'trial.png',[M.F],scale=15)


def seat_reserve_branch(path):
    """Seat an L6 branch at the geometric intersection, eliminating a grid stub."""
    from uuid import uuid5
    from copy import deepcopy
    g = sch.G
    pcb = g.parse(path.read_text())
    def find(start,end):
        return next((seg for seg in g.kids(pcb,'segment')
                     if g.kid(seg,'layer')[1] == 'B.Cu' and g.kid(seg,'net')[1] == '3V3_SAFE'
                     and tuple(map(float,g.kid(seg,'start')[1:])) == start
                     and tuple(map(float,g.kid(seg,'end')[1:])) == end),None)
    stub = find((128.875,126.875),(129,126.875))
    if stub is None:
        return
    branch = find((122.875,120.875),(128.875,126.875))
    trunk = find((131.875,124.125),(128.75,127.25))
    if branch is None or trunk is None:
        raise ValueError('Recheck 3V3_SAFE junction')
    pcb.remove(stub)
    tail = deepcopy(trunk)
    g.kid(tail,'uuid')[1] = g.q(uuid5(K.NS,'reserve/junction'))
    for obj,tag in [(trunk,'end'),(tail,'start'),(branch,'end')]:
        g.kid(obj,tag)[1:] = ['129','127']
    pcb.insert(pcb.index(trunk)+1,tail)
    path.write_text(g.dump(pcb)+'\n')


def release_metadata(path):
    """Keep probe-only parts out of native assembly exports too."""
    g = sch.G
    pcb = g.parse(path.read_text())
    if not g.kid(pcb, 'title_block'):
        pcb.insert(pcb.index(g.kid(pcb,'layers')), [
            'title_block', ['title', g.q('rig-iq Switch HF engineering study')],
            ['rev',g.q('RC1-E')], ['date',g.q('2027-01-02')],
            ['comment','1',g.q('Qualification pending - fabrication on hold')]])
    for fp in g.kids(pcb,'footprint'):
        if g.kid(fp,'property')[2] == 'J201':
            attr = g.kid(fp,'attr')
            if 'exclude_from_pos_files' not in attr:
                attr.append('exclude_from_pos_files')
    path.write_text(g.dump(pcb)+'\n')


def legends(path):
    # Viewed from below: pad 1 of J701 is on the right.
    g = sch.G
    pcb = g.parse(path.read_text())
    for title, x, y, h in [
            ('SDR', 71.0, 37, 1.2), ('RX ANT', 69.5, 49.25, 1.0),
            ('NO TX', 69.5, 51, 1.0), ('1', 58.5, 51.28, .9),
            ('GND', 61.04, 51.28, .85), ('SEND', 59.77, 49.5, 1.1),
            ('DRY CONTACT', 59.77, 47.65, .95)]:
        text = K.board_text(title, x, y, 'B.SilkS', h)
        text[-1].append(['justify', 'mirror'])
        pcb.append(text)
    path.write_text(g.dump(pcb) + '\n')


def route(b):
    # Keep the upper layer free of automatic routes through the RF amplifier
    # and the exposed underside of the USB shell. Hand escapes are already in place.
    b.keepouts += [[(56,15.3),(62.8,15.3),(62.8,18.1),(56,18.1)],
                   [(10.6,49.8),(17.4,49.8),(17.4,55.4),(10.6,55.4)]]
    left = A.fanout(b)
    A.fences(b)
    # Stitch both sides of the voltage transformer shield return before logic routing.
    for x, y in [(26.8,32.5),(30.2,32.5)]:
        if not b.via_free('GND', x, y):
            raise RuntimeError('T302 shield return via blocked')
        b.add_via('GND',x,y)
    print('Fanout defer',[(it.owner,it.num) for it in left])
    A.MAX_ROUTE_S, A.MAX_PASS, A.MAX_ROUNDS, A.MAX_REPAIR_S = 130, 32, 4, 22
    # Reuse the router's inner-layer exclusion grid. Never emit these temporary
    # masks as copper. Keep the entire field-solver window clear on L3.
    b.keepouts.extend(poly for _,poly in L.BRANCH_VOIDS)
    original = L.V33_POLYS
    L.V33_POLYS = original + [poly for _,poly in L.BRANCH_VOIDS] + [
        [(0,6.4),(80,6.4),(80,13.6),(0,13.6)]]
    try:
        b.failures = A.autoroute(b,left)
    finally:
        L.V33_POLYS = original
    A.prune_unused(b)
    A.clear_lga(b)
    A.stitching(b)
    result = A.check(b)
    print('Final', result)
    if b.failures or any(result):
        raise RuntimeError('Unresolved routing or placement conflicts')
    K.write_project(b,A.HV,A.RF,A.POWER,standalone=True)
    K.write_board(b,standalone=True)
    import stack6
    stack6.apply(root / (sch.NAME + '.kicad_pcb'))
    seat_reserve_branch(root / (sch.NAME + '.kicad_pcb'))
    legends(root / (sch.NAME + '.kicad_pcb'))
    release_metadata(root / (sch.NAME + '.kicad_pcb'))


if __name__ == '__main__' and '--route' in sys.argv:
    route(b)

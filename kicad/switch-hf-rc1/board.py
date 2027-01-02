"""Generate the compact board using the existing four-layer placement and routing engine."""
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
L.FIDUCIALS = []
L.LAUNCHES = ['J301','J302','J801','J1001']
L.CUTOUTS = []
L.HF_VOID = (0,6.4,80,13.6)
L.BRANCH_VOIDS = [('voltage sample takeoff', [(23.2,10),(30.4,10),(30.4,23),(23.2,23)])]
L.CPL_POUR_KEEPOUT = (-12,-12,-10,-10)
L.CPL_X0, L.CPL_X1, L.CPL_YM, L.CPL_YT, L.Y_VU = -12,-10,-12,-12,65
L.SMALL_VIAS = set()
L.SIGNAL_VIAS = [('USB_DM',13.05,44.5),('USB_DP',14.95,44.5),
                 ('USB_DM',29.95,47.43),('USB_DP',29.95,48.23)]
L.V33_POLYS = [[(1,36),(44,36),(44,54.9),(1,54.9)]]
L.GATES = []
A.HV = {'ANT_HF','RADIO_HF'}
A.VU_THRU = set()
L.FENCED = A.KEEPSET = A.RF = A.HV | set('TAP_HF FWD_HF ISO50_1 ISO50_4 RXANT_IN RXANT_SW RXOUT_RAW RXOUT BYP_LINE SWA_LNA SWB_LNA LNA_IN LNA_OUT FS_NODE SDR_OUT'.split())
A.POWER |= {'GAIN_RETURN'}
L.TEXTS = [('rig-iq   /   HF RC1', 37, 1.35), ('RADIO', 8.5, 4.0), ('ANT', 70, 4.0)]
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
    'U801':(48,36.5,0), 'R801':(50.75,33.15,0), 'R802':(46.75,40.5,-90),
    'D801':(44.45,29.25,180), 'D803':(49.05,29.25,180),
    'D804':(44.45,31.3,180), 'D805':(49.05,31.3,180),
    'R305':(44.45,27.5,180),
    'K901':(59,27.25,180), 'U903':(59.4,16.6,-90),
    'C902':(56.65,20.95,0), 'C903':(62.15,20.95,0),
    'L902':(64.65,17.1,180), 'L901':(68.15,17.1,180), 'R905':(71.9,17.1,180),
    'C110':(73.5,15.05,0), 'C109':(76.45,16.8,0), 'FB102':(76.9,19,0),
    'Q901':(70.2,20.6,0), 'Q902':(65.91,19.99,0), 'C905':(74,18.95,0),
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
    'C603': (16.75, 42.5, 0),
    'C604': (22.5, 37.75, 90),
    'C701': (25.75, 36.75, 180),
    'C702': (25.0, 38.0, 0),
    'C704': (35.0, 38.0, 0),
    'C705': (36.5, 30.5, 0),
    'C706': (36.75, 31.75, 0),
    'C707': (38.5, 34.5, 0),
    'C708': (53.75, 51.25, 180),
    'C709': (43.0, 46.0, 0),
    'C710': (44.5, 46.5, 90),
    'C801': (41.25, 32.25, 0),
    'C802': (39.5, 30.5, 0),
    'C901': (64.75, 31.75, 0),
    'D1002': (70.25, 29.25, 270),
    'D101': (24.68, 51.78, 90),
    'D601': (10.25, 42.5, 270),
    'D602': (12.75, 39.75, 180),
    'D703': (52.75, 48.75, 180),
    'D704': (34.5, 31.0, 90),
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
    'R601': (9.75, 39.5, 0),
    'R602': (11.0, 37.75, 0),
    'R603': (13.0, 41.25, 180),
    'R609': (13.25, 36.25, 180),
    'R610': (18.75, 42.5, 0),
    'R611': (22.75, 39.25, 0),
    'R701': (27.0, 38.0, 0),
    'R702': (27.75, 36.75, 0),
    'R703': (27.75, 39.25, 180),
    'R705': (27.75, 40.5, 0),
    'R707': (37.25, 41.25, 270),
    'R710': (37.25, 38.75, 90),
    'R711': (37.25, 36.75, 90),
    'R712': (44.5, 36.25, 90),
    'R713': (42.5, 39.25, 0),
    'R714': (5.25, 50.75, 180),
    'R715': (55.75, 49.0, 180),
    'R716': (56.5, 50.75, 180),
    'R721': (34.5, 33.75, 270),
    'R722': (38.25, 32.5, 90),
    'R723': (41.25, 34.25, 180),
    'R724': (36.5, 34.0, 90),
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
    'TP702': (39.0, 40.5, 0),
    'TP703': (51.75, 38.5, 0),
    'TP704': (50.5, 45.25, 0),
    'TP705': (40.68, 47.75, 0),
    'TP706': (37.75, 25.75, 0),
    'TP707': (52.75, 45.5, 0),
    'U101': (27.10, 47.25, 270),
    'U103': (32.0, 52.0, 180),
    'U104': (28.0, 43.25, 0),
    'U601': (18.0, 39.0, 0),
    'U701': (25.25, 39.75, 180),
    'U703': (31.75, 37.5, 180),
    'U704': (34.75, 24.75, 270),
    'U705': (40.75, 36.75, 180),
    'U706': (42.75, 43.75, 180),
    'U707': (47.5, 44.25, 90),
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
    add('FWD_HF',('T302',2),(11.5,32.5),(5,39),(2.1,39),w=.6)
    for i in (301,302,303,304):
        x = 2.1 if i%2 else 6.15
        add('FWD_HF',('R'+str(i),1),(x,39),w=.6)
    add('FWD_HF',(5,39),(6.15,39),w=.6)
    add('FWD_HF',(6.15,39),(7.8,39),(8.3,39.5),('R601',1))
    add('TAP_HF',('T302',1),(39.8,28),('T301',4))
    add('TAP_HF',(46.75,21.467),(46.75,33.35))
    add('TAP_HF',(46.75,33.35),('U801',23))
    for a,b in ((801,803),(804,805)):
        add('TAP_HF',('D'+str(a),1),('D'+str(b),2))
    add('TAP_HF',('R305',1),(46.75,27.5))
    add('ISO50_1',('U801',18),(49.25,33.15),('R801',1))
    add('ISO50_4',('U801',2),('R802',1))
    add('RXOUT_RAW',('U801',13),(51.8,36.25))
    add('RXOUT_RAW',(51.8,36.25),(52.55,35.5),(52.55,27),(53.9,25.65),('K901',6))
    add('BYP_LINE',('K901',7),('K901',2))
    for a, p, q in [('C902',5,1),('C903',4,3)]:
        add('SWA_LNA' if p==5 else 'SWB_LNA',('K901',p),(55.5 if p==5 else 62.5,21.6),(a,1 if p==5 else 2))
        add('LNA_IN' if q==1 else 'LNA_OUT',(a,2 if p==5 else 1),('U903',q))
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
    add('RXANT_SW',(49.25,40),(52.5,43.25),(56.5,43.25),(63.25,50),('C803',2))
    for a,b in ((802,806),(807,808)):
        add('RXANT_SW',('D'+str(a),1),('D'+str(b),2))
    add('RXANT_SW',('R805',1),(65.6,50))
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


def route(b):
    left = A.fanout(b)
    A.fences(b)
    # Stitch both sides of the voltage transformer shield return before logic routing.
    for x, y in [(26.8,32.5),(30.2,32.5)]:
        if not b.via_free('GND', x, y):
            raise RuntimeError('T302 shield return via blocked')
        b.add_via('GND',x,y)
    print('Fanout defer',[(it.owner,it.num) for it in left])
    A.MAX_ROUTE_S, A.MAX_PASS, A.MAX_ROUNDS, A.MAX_REPAIR_S = 60, 16, 2, 12
    b.failures = A.autoroute(b,left)
    A.prune_unused(b)
    A.clear_lga(b)
    A.stitching(b)
    result = A.check(b)
    print('Final', result)
    if b.failures or any(result):
        raise RuntimeError('Unresolved routing or placement conflicts')
    K.write_project(b,A.HV,A.RF,A.POWER,standalone=True)
    K.write_board(b,standalone=True)


if __name__ == '__main__' and '--route' in sys.argv:
    route(b)

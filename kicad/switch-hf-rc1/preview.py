"""Annotated component-side RF map from the saved board. Geometry in mm."""
from review import D, boardside, fit, kid, kids, net, number

ink, muted, white = '#112e38','#42606a','#f8fcfb'
orange, mint, blue, gold = '#ffac51','#69ebcc','#8dbdff','#ffe581'
root, parts = boardside()
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1344" height="1344" viewBox="-16 -22 112 112">',
       '<title>rig-iq Switch HF RC1-C, front copper and selected component references</title>',
       '<g font-family="Arial, Helvetica, sans-serif">']
add = svg.append


def rect(x,y,w,h,r,c,edge='none'):
    add(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{r}" fill="{c}" stroke="{edge}" stroke-width=".09"/>')


def label(x,y,msg,size,color=ink,anchor='middle',weight=600):
    add(f'<text x="{x:.3f}" y="{y:.3f}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{msg}</text>')


def dot(x,y,r,c):
    add(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{c}"/>')


def color(n):
    if n in ('RADIO_HF','ANT_HF'):
        return orange
    if n in ('RXANT_IN','RXANT_SW'):
        return blue
    if n in ('SWA_LNA','SWB_LNA','IN_MATCH','OUT_MATCH','LNA_IN','LNA_OUT'):
        return gold
    if n in ('TAP_RAW','TAP_MID','TAP_HF','RXOUT_RAW','RXOUT','BYP_LINE','FS_NODE','SDR_OUT'):
        return mint
    return None


rect(-16,-15,112,98,0,'#f1f5f3')
label(-12,-10,'rig-iq   /   SWITCH HF                                       RC1-C   •     COMPONENT SIDE',1.55,muted,'start')
label(-12,-4.2,'Receive path and protection',3.72,ink,'start',700)
label(92,-4.3,'80 × 56 mm   /   6 layers',1.82,muted,'end')
rect(0,0,80,56,.12,ink)
for stage in (False, True):
    for s in kids(root,'segment'):
        c = color(net(s))
        if bool(c)!=stage or kid(s,'layer')[1]!='F.Cu':
            continue
        a,b = number(s,'start')
        x,y = number(s,'end')
        w = kid(s,'width')[1]
        add(f'<path d="M{a-100:.3f} {b-100:.3f} L{x-100:.3f} {y-100:.3f}" stroke="{c or "#264953"}" stroke-width="{w}" stroke-linecap="round"/>')
for ref,f in parts.items():
    ax,ay = number(f,'at')
    rot = float(kid(f,'at')[3])
    for pad in kids(f,'pad'):
        x,y = fit.pcb._xform(ax-100,ay-100,rot,*number(pad,'at'))
        w,h = number(pad,'size')
        if len(kid(pad,'at'))>3 and float(kid(pad,'at')[3])%180==90:
            w,h = h,w
        rect(x-w/2,y-h/2,w,h,min(w,h)/2 if pad[3] in ('oval','circle') else .09,
             color(net(pad)) or ('#abbcb6' if ref.startswith('H') else '#547179'))
        hole = kid(pad,'drill')
        if hole and hole[1]!='oval':
            dot(x,y,float(hole[1])/2,white if ref.startswith(('H','TH')) else '#08181c')
for ref,role,w,h,col in [('K901','GAIN',5.3,9,gold), ('K1001','SHUNT',5.3,9,mint),
                         ('U801','RF',4.25,4.25,mint), ('U903','LNA',4,3.1,gold),
                         ('U201','USB',4.6,6.25,white), ('T301','CURRENT',11,6,orange),
                         ('T302','VOLTAGE',11,6,mint)]:
    x,y = (v-100 for v in number(parts[ref],'at'))
    rect(x-w/2,y-h/2,w,h,.35,'#0a2029',col)
    t = 1.55 if ref.startswith('T') else 1.04 if w>5 else .96
    label(x,y-.12,ref,t,white)
    label(x,y+t,role,t*.84,col)
for x,y,txt in [(-7,10,'RADIO'),(87,10,'ANT'),(87,37,'SDR'),(87,50,'RX ANT')]:
    label(x,y+.5,txt,1.8)
for x,txt in [(14,'USB-C'),(50.3,'SWD'),(59.8,'SEND')]:
    label(x,59.2,txt,1.6)
for x,c,txt in [(-12,orange,'Through line'),(14,mint,'Tap and output'),(42,blue,'RX antenna'),(67,gold,'Gain branch')]:
    rect(x,63.35,3.7,1.3,.45,c,muted)
    label(x+5,64.7,txt,1.75,ink,'start')
rect(-12,68,104,.07,0,'#b6cac6')
label(-12,72,'K901 selects the gain stage. K1001 shunts the internal output when unpowered.',1.83,ink,'start')
label(-12,76,'U801 selects a terminated port on TX. The two relays do not follow each PTT cycle.',1.83,ink,'start')
label(-12,80,'Engineering study   /   Component bodies simplified. Internal pours omitted. RF protection pending bench tests.',1.49,muted,'start',400)
add('</g></svg>')
(D.HERE/'layout.svg').write_text('\n'.join(svg)+'\n')

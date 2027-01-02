"""RC1-E comparison, including the distributed TAP and the old solder pattern."""
import csv
import sys
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import tap_route as route
from tap_route import cs


@dataclass(frozen=True)
class Pad(cs.Stress):
    shunt: float = 1000

    def pad(self):
        a, b, c = super().pad()
        return a, b*self.shunt/390, c


def option(q, resistors):
    a,b = resistors
    return Pad(**dict(vars(q), arm=a, shunt=b))


def routed():
    yield ['arm','shunt','gamma','MHz','degrees','corner','nH_per_mm','low_Vf_y_mm','peak_row_leg','peak_mA']
    def cases():
        for q, i, nh in product(route.selected(), range(6), (.25,.50,.80)):
            yield option(q,(15,1000)), i, nh
        # Both hot corners. Screen phases beyond the four previous worst cases.
        for g, f, d, corner, i in product((.5,.99),(1.8,54),range(0,360,15),
                                        ('weak_hot','strong_hot'),(0,5)):
            yield Pad(12,g,f,d,case=corner,pad_pct=(-1,1,-1),arm=15,r612=18000), i,.80
        for g, f, d, corner in product((.5,.99),(1.8,54),range(14,46),('weak_hot','strong_hot')):
            yield Pad(12,g,f,d if g==.99 else d+197,case=corner,pad_pct=(-1,1,-1),
                      arm=15,r612=18000), 0,.80
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(route.simulate,cases()):
            yield [15,1000,*r]


def heat():
    cases=[option(q,(15,1000)) for q in cs.sweep('heat') if q.n==12 and q.arm==8.2]
    if not cases:
        raise RuntimeError('Missing heat profiles')
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,r in enumerate(pool.map(cs.simulate,cases)):
            if not i:
                yield list(r)
            yield list(r.values())


def exposure():
    """Fixed-state comparisons. Keep the D configuration as an explicit reference."""
    from dataclasses import replace
    hf=cs.hf
    choices = [(8.2,390),(10,390),(13,620),(15,1000),(15,2000)]
    yield ['arm','shunt','pad_loss_dB','pad_RL_dB','A_min_dB','D_min_dB',
           'nominal_0p5W_mV','cold_0p5W_mV','weak_minus1_4W_mV','weak_minus1_4W_trip_mV',
           'stuck_RX_dBm','fault_54MHz_mA']
    def run(option_id):
        a,b = option_id
        pad=(a,b,a)
        low=hf.Run(watts=.5,deg=180,state='rx',bat='nom')
        worst=replace(low, watts=4, case='weak_cold', coupling_db=-1, points=128,us=48)
        ac=hf.linear('RC1D',pad_ohms=pad)
        sims=[hf.simulate(r,pad_ohms=pad) for r in (low,replace(low,case='cold'),
              worst,hf.Run(state='rx',bat='high'))]
        q=option(list(route.selected())[-1],option_id)
        return [a,b,*hf.pad_stats('RC1D',pad),ac['ANT_J1001_min_dB'],ac['directivity_min_dB'],
                *(x['trough_mV'] for x in sims[:3]),sims[2]['trip_mV'],sims[3]['J1001_dBm'],
                route.simulate((q,0,.80))[-1]]
    with ThreadPoolExecutor(max_workers=4) as pool:
        yield from pool.map(run,choices)


def copper_trial(args):
    """Add input and selector feed, unequal return inductance and separate RF3 monitor."""
    from tempfile import TemporaryDirectory
    import subprocess, re, math
    q, easy, nh, flip = args
    net = route.deck(q,easy,nh)
    edges = route.trace('src','sourcepad','tap',5.40349,nh)
    edges += route.trace('sw','row1','rf3',2.9925,nh)
    net = net.replace('R808 mid tap ', 'R808 mid sourcepad ')
    net = net.replace('Rsw tap 0 ', 'Rsw rf3 0 ').replace('Rpath tap fs ', 'Rpath rf3 fs ')
    net = net.replace('R305 tap 0 ', 'R305 rf3 0 ')
    # [EST] Bracket the row returns. Values are scenarios, not a via extraction.
    order = [easy] + [i for i in range(6) if i != easy]
    for i,row in enumerate(order):
        val=.25 if (row==easy) != flip else 1.0
        for p in ('p','m'):
            tag=f'tap{i}{p}'
            net=net.replace(f'{tag} gtap ', f'{tag} ret{tag} ')
            net=net.replace(f'gtap {tag} ', f'ret{tag} {tag} ')
            edges.append(f'Lret{tag} ret{tag} gtap {val}n')
    net=net.replace('.control', chr(10).join(edges+['.control']))
    metrics = ['let vrf = abs(v(rf3))','meas tran pkvolt max vrf',
               'meas tran rmsvolt rms v(rf3) from='+str((q.cycles-4)*1e-6/q.mhz)]
    net=net.replace('quit',chr(10).join(metrics+['quit']))
    if 'R808 mid sourcepad' not in net or not ('Rpath rf3' in net or 'Rsw rf3' in net):
        raise ValueError('Missing RF path')
    with TemporaryDirectory() as tmp:
        p=subprocess.run(['ngspice','-b','-n'],text=True,input=net,capture_output=True,cwd=tmp,timeout=90)
    m={k:float(v) for k,v in re.findall(r'^(peak[0-5][pm]|pkvolt|rmsvolt)\s+=\s+([-+.\deE]+)',p.stdout,re.M)}
    if p.returncode or len(m)!=14 or not all(map(math.isfinite,m.values())) or 'aborted' in p.stderr.lower():
        raise RuntimeError((args,p.stderr[-240:]))
    return [q.gamma,q.mhz,q.deg,q.state,route.ROWS[easy],nh,1.0 if flip else .25,
            1000*max(v for k,v in m.items() if k.startswith('peak')),m['pkvolt'],m['rmsvolt']]


def copper():
    from dataclasses import replace
    yield ['gamma','MHz','deg','state','low_Vf_y_mm','nH_per_mm','low_Vf_return_nH',
           'peak_mA','RF3_peak_V','RF3_final_rms_V']
    cases=((replace(option(q,(15,1000)),state=s),i,h,r) for q,s,i,h,r in
           product(route.selected(),('open','rx','tx'),(0,5),(.25,.80),(False,True)))
    with ThreadPoolExecutor(max_workers=4) as pool:
        yield from pool.map(copper_trial,cases)


if __name__=='__main__':
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerows({'heat':heat, 'route':routed, 'exposure':exposure,'copper':copper}[sys.argv[1]]())

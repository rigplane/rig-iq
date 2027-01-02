"""Transient HF detector screen. See docs/reviews/hf-detector.md for sources.

Run with Python 3 and ngspice. All voltages are in V unless labelled.
"""
from dataclasses import dataclass
from math import ceil, log10, sqrt
import re
import subprocess
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class Case:
    temp: int = 25
    series: float = 820
    shunt: float = 2200
    hold: float = 100       # pF
    stress: int = 0         # -1 weak signal, +1 high output
    old: bool = False


DESIGNS = {
    'initial': Case(series=2200, shunt=510, old=True),
    'nominal': Case(),
    'cold': Case(temp=-20),
    'hot': Case(temp=70),
    'weak_cold': Case(temp=-20, stress=-1),
    'weak_hot': Case(temp=70, stress=-1),
    'strong_cold': Case(temp=-20, stress=1),
    'strong_hot': Case(temp=70, stress=1),
}


def reference(rail=3.3, high=True, error=0, droop=0):
    """RC1 steady-state voltage at U701.3 with one positive feedback path."""
    a, b = 49900 * (1-error), 1000 * (1+error)
    c, d = 1000 * (1+error), 1e6 * (1-error)
    r = a*b/(a+b) + c
    return (d*rail*b/(a+b) + r*(rail-droop if high else droop))/(r+d)


def level(c):
    """Rising OUT_HF threshold. Half the internal hysteresis is above center."""
    if c.stress == -1:
        return reference(3.45, error=.01) + .008 + .014/2
    if c.stress == 1:
        return reference(3.0, error=-.01, droop=.3) - .008 + .0012/2
    return reference() + (.003 if c.old else .0042)/2


def source_db(c):
    # +/- 1 dB coupling spread, SWR 3 and 20 dB directivity at the FWD port.
    return -20.1 + c.stress + 20*log10(1 + c.stress*.5*.1)


def circuit(c, mhz, watts, points=40, duration=40):
    """Return a self-contained ngspice deck. duration is in microseconds."""
    s = c.stress
    # Skyworks parameters from sim/vu/skyworks/models.py. New cards are fits.
    if c.old:
        clamp = 'IS=40n N=1.05 RS=12 CJO=0.10p VJ=0.51 M=0.35 TT=10p'
        diode = 'IS=5u N=1.05 RS=20 CJO=0.14p VJ=0.34 M=0.4 TT=10p'
        package = 'C1 n 0 0.30p\nC2 n out 0.15p'
        readout = 'R603 out 0 100k\nCinput out 0 5p'
        sense = 'out'
    else:
        ic, ir, cc, cr = {
            -1: (8, 1.4, 2, 3.25),
             0: (3, 12, 1.8, 2.6),
             1: (1, 38, 1.6, 2.3),
        }[s]  # IS in nA, CJO in pF
        clamp = f'IS={ic}n N=1.08 RS=24 CJO={cc}p VJ=0.45 M=0.50'
        diode = f'IS={ir}n N=1.06 RS=2.7 CJO={cr}p VJ=0.65 M=0.37'
        package = ''
        readout = f'R603 out div {100000*(1-.01*s)}\nR612 div 0 {18000*(1+.01*s)}\nCinput div 0 5p'
        sense = 'div'
    stray = {-1: 2, 0: 1, 1: .5}[s]
    amplitude = 2*sqrt(100*watts)*10**(source_db(c)/20)
    period = 1e-6/mhz
    stop = ceil(duration*mhz)*period
    span = f'FROM={stop-4*period} TO={stop}'
    return f"""HF detector, from a 50 ohm source with matched FWD calibration
.options tnom=25 reltol=0.0002 abstol=1e-12 vntol=1e-8
.temp {c.temp}
.model CL D({clamp} EG=0.69 XTI=2)
.model RD D({diode} EG=0.69 XTI=2)
Vrf src 0 SIN(0 {amplitude} {mhz}meg)
Rsrc src fwd 50
Rload fwd 0 {50*(1+.05*s)}
R601 fwd n {c.series*(1-.01*s)}
R602 n 0 {c.shunt*(1+.01*s)}
Cpad n 0 {stray}p
Vpa n pa 0
Vpb n pb 0
D601a pa 0 CL
D601b 0 pb CL
Vprobe n an 0
D602 an out RD
{package}
C601 out 0 {c.hold*(1-.05*s)}p
Ctrace out 0 6p
{readout}
.tran {period/points} {stop} 0 {period/points}
.meas tran vmin MIN v(out) {span}
.meas tran vavg AVG v(out) {span}
.meas tran vmax MAX v(out) {span}
.meas tran divpk MAX v({sense})
.meas tran vsamp RMS v(fwd) {span}
.meas tran vser RMS par('v(fwd)-v(n)') {span}
.meas tran vn RMS v(n) {span}
.meas tran vrev MAX par('v(out)-v(n)')
.meas tran irect MAX i(Vprobe)
.meas tran ipa MAX i(Vpa)
.meas tran ipb MIN i(Vpb)
.meas tran onset WHEN v(out)={level(c)} CROSS=LAST
.end
"""


def simulate(c, mhz, watts, **kw):
    with TemporaryDirectory() as tmp:
        run = subprocess.run(['ngspice', '-n', '-b'], input=circuit(c, mhz, watts, **kw),
                             text=True, capture_output=True, cwd=tmp, timeout=90)
    data = {k: float(v) for k, v in re.findall(r'^([a-z]+)\s+=\s+([-+\d.eE]+)', run.stdout, re.M)}
    required = 'vmin vavg vmax divpk vsamp vser vn vrev irect ipa ipb'.split()
    if run.returncode or not set(required) <= data.keys():
        raise RuntimeError(run.stderr[-1000:] + run.stdout[-1500:])
    if data['vmin'] <= level(c):
        data.pop('onset', None)
    elif 'onset' not in data:
        raise RuntimeError('Missing sustained crossing for a high final envelope')
    return data


def crossing(c, mhz):
    """Bracket the onset of a sustained high envelope, assuming monotonicity."""
    lo, hi = 0., 1.
    while 'onset' not in simulate(c, mhz, hi):
        lo, hi = hi, 2*hi
        if hi > 100:
            raise ValueError('No sustained crossing within the power search range')
    while hi-lo > .01:
        mid = (hi+lo)/2
        if 'onset' in simulate(c, mhz, mid):
            hi = mid
        else:
            lo = mid
    return lo, hi


def row(name, mhz, watts, **kw):
    c = DESIGNS[name]
    d = simulate(c, mhz, watts, **kw)
    s = c.stress
    r = c.series*(1-.01*s)
    p601 = d['vser']**2/r
    p602 = d['vn']**2/(c.shunt*(1+.01*s))
    # Mean N_HF input power from <vN*(vFWD-vN)> / R601, including R602.
    pn = (d['vsamp']**2-d['vser']**2-d['vn']**2)/(2*r)
    termination = d['vsamp']**2/(50*(1+.05*s))
    gain = 1 + (9.1 if c.old else 22)*1.01/.99
    adc = (d['divpk']+.002)*gain
    result = [d[k]*1000 for k in ('vmin','vavg','vmax')]
    result.extend((d['divpk']*1000, adc, p601*1000, p602*1000, pn*1000,
                   termination, d['vrev'], d['irect']*1000, max(d['ipa'], -d['ipb'])*1000))
    delay = '-' if 'onset' not in d else f"{d['onset']*1e6:.4f}"
    print(name, mhz, watts, *(f'{x:.4f}' for x in result), delay, flush=True)


if __name__ == '__main__':
    print('case MHz W min_mV avg_mV max_mV divpk_mV adc_V R601_mW R602_mW '
          'node_mW term_W reverse_V D602_mA D601_mA sustained_us')
    for name in DESIGNS:
        for f in (1.8, 14.1, 54):
            samples = (.1, .2, .5, 1, 100) if name in ('initial','nominal') else (.5, 1, 3, 100)
            for p in samples:
                row(name, f, p)
    # A denser, longer rerun at the high-frequency edge.
    row('nominal', 54, .5, points=80, duration=80)
    print('case MHz rising_mV below_W above_W')
    for name in ('initial', 'nominal', 'weak_cold'):
        for f in (1.8, 14.1, 54):
            case = DESIGNS[name]
            lo, hi = crossing(case, f)
            print(name, f, round(level(case)*1000, 3), lo, hi, flush=True)

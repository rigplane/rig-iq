"""RC1-D coupled HF screen. See coupled.md. Python stdlib + ngspice.
All results are simulations of fixed switch states, without electrothermal feedback.
"""
import argparse
import cmath
import csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from functools import partial
from math import ceil, log10, pi, sqrt
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import detector_sweep as det


# R806 series, R807 shunt, R808 series in ohms. None means no shunt.
PADS = {
    'direct': (.0005, None, .0005),
    'series10': (5, None, 5),
    'T1': (2.87, 432, 2.87),
    'T1.5': (4.32, 287, 4.32),
    'T3': (8.45, 143, 8.45),
    'arm6.8': (6.8, 390, 6.8),
    'RC1D': (8.2, 390, 8.2),
}


@dataclass(frozen=True)
class Run:
    mhz: float = 54
    watts: float = 100          # incident at the RADIO port
    gamma: float = .5           # magnitude at ANT, at the fundamental
    deg: float = 0
    pad: str = 'RC1D'
    state: str = 'tx'           # tx terminated, open diagnostic, rx still conducting
    bat: str = 'mixed'          # nominal, high VF, mixed, absent
    case: str = 'nominal'       # detector_sweep diode, temperature and passive corners
    coupling_db: float = 0      # common perturbation of both ideal ratios
    points: int = 64
    us: float = 24


def pad_stats(pad, pad_ohms=None):
    """Matched small-signal loss and input return loss of the resistors alone."""
    a, b, c = PADS[pad] if pad_ohms is None else pad_ohms
    z = 1 / (1 / (50 + c) + (1 / b if b else 0))
    gain = 2 * z / (50 + a + z) * 50 / (50 + c)
    return -20*log10(gain), -20*log10(abs((a + z - 50)/(a + z + 50)))


def load(r):
    if not 0 <= r.gamma < 1:
        raise ValueError('Use a passive finite load')
    g = cmath.rect(r.gamma, pi*r.deg/180)
    z = 50*(1 + g)/(1 - g)
    if abs(z.imag) < 1e-8:
        return f'Rant ant 0 {z.real}'
    omega = 2*pi*r.mhz*1e6
    part = f'Lant ax 0 {z.imag/omega}' if z.imag > 0 else f'Cant ax 0 {-1/(omega*z.imag)}'
    return f'Rant ant ax {z.real}\n{part}'


def bank(node, fit, count=4):
    """One model per antiparallel pair. RF15 fits and lead/return model from limiter/limiter.py."""
    if count not in (4, 6, 8, 12):
        raise ValueError('Expected 4, 6, 8 or 12 BAT15 packages')
    n = count // 2
    high = {'nom': (False,)*n, 'high': (True,)*n, 'mixed': (False,) + (True,)*(n-1)}
    if fit == 'off':
        return []
    lines = [f'Lg{node} g{node} 0 .15n']
    for i, stiff in enumerate(high[fit]):
        sat, rs = (8.6e-9, 5.5) if stiff else (2.4e-7, 3.5)
        tag = f'{node}{i}'
        lines.append(f'.model d{tag} D(IS={sat} N=1.05 RS={rs} CJO=.25p VJ=.35 M=.40 EG=.69 XTI=2)')
        for polarity in ('p', 'm'):
            leg = tag + polarity
            pins = f'{leg} g{node}' if polarity == 'p' else f'g{node} {leg}'
            lines += [f'V{leg} {node} x{leg} 0', f'L{leg} x{leg} {leg} 1.8n',
                      f'D{leg} {pins} d{tag}', f'C{leg} {pins} .05p']
    return lines


# R301, R302, R303, R304. Worst correlated manufacturing tolerance.
FWD = (200, 210, 210, 210)


def term(stress):
    return (1 + .01 * stress) / sum(1/r for r in FWD)


def deck(r, *, tap_count=12, pad_ohms=None, r612=18000):
    if r.state not in ('tx', 'rx', 'open') or r.points < 16 or r.us*r.mhz < 8:
        raise ValueError('Invalid state or transient window')
    case = det.DESIGNS[r.case]
    if case.old:
        raise ValueError('Use the revised detector')
    a, b, c = PADS[r.pad] if pad_ohms is None else pad_ohms
    k = .1 * 10**(r.coupling_db/20)
    # Each E/F pair imposes voltage and reciprocal current constraints with
    # zero net winding power. Signs follow T301/T302 in rev07_design.py.
    lines = [f'Vrf src 0 SIN(0 {2*sqrt(100*r.watts)} {r.mhz}meg)',
             'Rsrc src radio 50', load(r),
             f'E301 radio ant 0 raw {k}', f'F301 raw 0 E301 {k}',
             f'E302 raw fwd radio 0 {k}', f'F302 0 radio E302 {k}',
             'R305 tap 0 100k', f'R806 raw mid {a}', f'R808 mid tap {c}']
    if b:
        lines.append(f'R807 mid 0 {b}')
    lines += bank('tap', r.bat, tap_count)
    if r.state == 'rx':
        lines += ['Rpath tap fs 2', 'R1005 fs 0 100k', 'C1003 fs sdr 100n',
                  'Rjack sdr 0 50'] + bank('fs', r.bat)
    else:
        lines.append('Rsw tap 0 ' + ('50' if r.state == 'tx' else '1meg'))

    # Reuse the detector components, tolerances, timing and thresholds.
    # Remove its independent source and the separate source_db correction.
    template = det.circuit(case, r.mhz, r.watts, r.points, r.us)
    head = template[:template.index('Vrf src')]
    rest = template[template.index('Rload fwd'):template.index('.meas tran onset')]
    # Replace the legacy 5% 50-ohm termination, keeping the detector itself.
    if not rest.startswith('Rload fwd 0 '):
        raise ValueError('Unexpected termination')
    rest = f'Rload fwd 0 {term(case.stress)}\n' + rest.split('\n', 1)[1]
    if r612 not in (18000, 20000, 22000):
        raise ValueError('Unsupported ADC divider')
    if r612 != 18000:
        value = r612*(1+.01*case.stress)
        rest, changes = re.subn(r'^R612 div 0 .+$', f'R612 div 0 {value}', rest, flags=re.M)
        if changes != 1:
            raise ValueError('Unexpected ADC divider')
    period = 1e-6/r.mhz
    stop = ceil(r.us*r.mhz)*period
    span = f'from={stop-4*period} to={stop}'
    measures = ['.meas tran crest max v(out)']
    for node in ('raw', 'mid', 'tap', 'radio') + (('sdr',) if r.state == 'rx' else ()):
        measures.append(f'.meas tran {node}r rms v({node}) {span}')
    for tag, pins in [('left', 'raw,mid'), ('right', 'mid,tap')]:
        measures.append(f".meas tran {tag} rms par('v({pins})') {span}")
    # Measure all SOD-323s separately. Use passive sign on the lead even for
    # reverse-connected devices. Voltage excludes series lead inductance.
    if r.bat != 'off':
        for node in ('tap', 'fs') if r.state == 'rx' else ('tap',):
            pairs = tap_count // 2 if node == 'tap' else 2
            for leg in (f'{i}{sign}' for i in range(pairs) for sign in 'pm'):
                key = node + leg
                op = 'max' if leg.endswith('p') else 'min'
                measures += [f'.meas tran i{key} {op} i(V{key})',
                             f".meas tran p{key} avg par('v({key},g{node})*i(V{key})') {span}"]
    return head + '\n'.join(lines) + '\n' + rest + '\n'.join(measures) + '\n.end\n'


def simulate(r, *, tap_count=12, pad_ohms=None, r612=18000):
    net = deck(r, tap_count=tap_count, pad_ohms=pad_ohms, r612=r612)
    with TemporaryDirectory() as tmp:
        p = subprocess.run(['ngspice', '-n', '-b'], input=net, cwd=tmp, text=True,
                           capture_output=True, timeout=180)
    m = {k: float(v) for k, v in re.findall(r'^([a-z0-9]+)\s+=\s+([-+\d.eE]+)', p.stdout, re.M)}
    missing = set(re.findall(r'^\.meas tran (\w+)', net, re.M)) - m.keys()
    if p.returncode or 'aborted' in p.stderr.lower() or missing:
        raise RuntimeError((r, missing, p.stderr[-800:], p.stdout[-500:]))
    case = det.DESIGNS[r.case]
    a, b, c = PADS[r.pad] if pad_ohms is None else pad_ohms
    loss, rl = pad_stats(r.pad, pad_ohms)
    adc = (m['divpk']+.002)*(1+22*1.01/.99)
    result = dict(**asdict(r), tap_count=tap_count, R612_ohm=r612, pad_dB=loss, pad_RL_dB=rl,
                  trip_mV=1000*det.level(case), ADC_est_V=adc, margin_3V_mV=1000*(3-adc),
                  trough_mV=m['vmin']*1000, crest_mV=m['crest']*1000,
                  divpk_mV=m['divpk']*1000, line_Vrms=m['radior'], FWD_Vrms=m['vsamp'],
                  raw_Vrms=m['rawr'], TAP_Vrms=m['tapr'],
                  R601_mW=1000*m['vser']**2/(case.series*(1-.01*case.stress)),
                  R301to4_W=m['vsamp']**2/term(case.stress),
                  R301_W=m['vsamp']**2/(FWD[0]*(1+.01*case.stress)),
                  R302_each_W=m['vsamp']**2/(FWD[1]*(1+.01*case.stress)),
                  R806_mW=1000*m['left']**2/a, R807_mW=1000*m['midr']**2/b if b else 0,
                  R808_mW=1000*m['right']**2/c,
                  J1001_dBm=10*log10(20*m['sdrr']**2) if 'sdrr' in m else None)
    for node in ('tap', 'fs'):
        for param, label in [('i', 'peak_mA'), ('p', 'pkg_mW')]:
            values = [v for k, v in m.items() if k.startswith(param+node)]
            result[node+'_'+label] = 1000*max(map(abs, values)) if values else None
    return {k: round(v, 6) if isinstance(v, float) else v for k, v in result.items()}


def linear(pad, *, tap_count=12, pad_ohms=None, r612=18000, coupling_db=0, series_ohms=2):
    """Small-signal ANT and RADIO excitation separately, both matched, bypass RX."""
    net = deck(Run(pad=pad, gamma=0, bat='nom', state='rx', coupling_db=coupling_db), tap_count=tap_count,
               pad_ohms=pad_ohms, r612=r612).split('.tran ')[0]
    if series_ohms < 0 or net.count('Rpath tap fs 2\n') != 1:
        raise ValueError('Check bypass series model')
    net = net.replace('Rpath tap fs 2\n',f'Rpath tap fs {series_ohms}\n')
    source = net[net.index('Vrf src'):net.index('E301 radio')]
    traces = []
    for drive, receive in [('ant', 'radio'), ('radio', 'ant')]:
        circuit = net.replace(source, f'Vrf src 0 DC 0 AC 2\nRsrc src {drive} 50\nRload2 {receive} 0 50\n')
        circuit += f""".control
set numdgt=12
ac lin 523 1.8meg 54meg
wrdata sweep db(v(sdr)) db(v({receive})) db(v({drive})-1)
quit
.endc
.end
"""
        with TemporaryDirectory() as tmp:
            p = subprocess.run(['ngspice', '-n', '-b'], input=circuit, cwd=tmp, text=True,
                               capture_output=True, timeout=30, check=True)
            with open(f'{tmp}/sweep') as stream:
                trace = [list(map(float, line.split())) for line in stream]
            if len(trace) != 523 or any(abs(r[0] - 1.8e6 - i*1e5) > 1 for i, r in enumerate(trace)):
                raise RuntimeError('Incomplete small-signal sweep: ' + p.stderr[-500:])
            traces.append(trace)
    return dict(pad=pad, tap_count=tap_count, R612_ohm=r612,
                ANT_J1001_min_dB=min(r[1] for r in traces[0]),
                ANT_J1001_max_dB=max(r[1] for r in traces[0]),
                directivity_min_dB=min(a[1]-b[1] for a, b in zip(*traces)),
                through_loss_max_dB=-min(r[3] for trace in traces for r in trace),
                through_RL_min_dB=-max(r[5] for trace in traces for r in trace))


def trials(pads):
    for pad in pads:
        yield Run(pad=pad, mhz=1.8, points=128)
        yield Run(pad=pad, mhz=1.8, points=128, deg=180, case='strong_hot')
        yield Run(pad=pad, watts=.5, deg=180, state='rx', bat='nom')
        yield Run(pad=pad, watts=4, deg=180, state='rx', bat='nom', case='weak_cold')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--compare', action='store_true', help='screen all resistor options')
    mode.add_argument('--ac', action='store_true', help='small-signal comparison of all pads')
    parser.add_argument('--tap-count', type=int, choices=(4, 6, 8, 12), default=12)
    parser.add_argument('--r612', type=int, choices=(18000, 20000, 22000), default=18000)
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    runs = list(trials(PADS if args.compare else ['RC1D']))
    if args.compare:
        runs.extend(Run(pad=pad, state='open', deg=270, coupling_db=1, us=8, points=128)
                    for pad in PADS)
    elif not args.ac:
        runs.extend(Run(deg=phase) for phase in (0, 90, 180, 270))
        runs.extend([Run(gamma=0), Run(state='open', coupling_db=1),
                     Run(case='strong_hot', coupling_db=1, bat='nom'),
                     Run(watts=4, state='rx', bat='nom', deg=180, case='weak_cold', coupling_db=-1),
                     Run(watts=.5, state='rx', bat='nom', deg=180, case='cold'),
                     Run(state='rx', bat='high'),
                     Run(state='open', deg=270, coupling_db=1),
                     Run(watts=6, state='rx', bat='nom', deg=180, case='weak_cold', coupling_db=-1),
                     Run(watts=4, state='rx', bat='nom', deg=180, case='weak_cold', coupling_db=-1,
                         points=128, us=48)])
        # Keep near-total reflection separate from the SWR 3 operating screen.
        for freq in (1.8, 54):
            runs.extend(Run(mhz=freq, gamma=g, coupling_db=1, case='strong_hot', bat='nom',
                            points=128 if freq == 1.8 else 64) for g in (.99, .5))
            runs.append(Run(mhz=freq, gamma=.99, deg=30, case='weak_hot', coupling_db=1,
                            state='open', points=128 if freq == 1.8 else 64))
    task = partial(linear if args.ac else simulate, tap_count=args.tap_count, r612=args.r612)
    with ThreadPoolExecutor(args.jobs) as pool:
        writer = None
        for row in pool.map(task, PADS if args.ac else runs):
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
            sys.stdout.flush()


if __name__ == '__main__':
    main()

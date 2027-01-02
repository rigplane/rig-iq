"""RC1-D BAT15 stress comparison, separate from coupled.py's reference CSV.
See coupled_sharing.md for physical assumptions, run commands and limitations.
"""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from itertools import product
import math
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import coupled as hf


@dataclass(frozen=True)
class Stress:
    n: int
    gamma: float
    mhz: float
    deg: float
    case: str = 'nominal'
    bat: str = 'mixed'
    # Individual deviations in percent, in R806, R807, R808 order.
    pad_pct: tuple = (0, 0, 0)
    state: str = 'open'
    cycles: int = 16
    points: int = 72
    coupling_db: float = 1
    watts: float = 100
    arm: float = 6.8
    r612: int = 22000

    def run(self):
        if self.cycles < 12 or self.bat not in ('nom', 'high', 'mixed'):
            raise ValueError('Need populated clamps and at least twelve cycles')
        # Add one guard cycle. ngspice rounds MAX_AT substitutions, so an
        # endpoint peak can otherwise put the simultaneous FIND beyond stop.
        return hf.Run(mhz=self.mhz, watts=self.watts, gamma=self.gamma, deg=self.deg,
                      state=self.state, bat=self.bat, case=self.case, coupling_db=self.coupling_db,
                      points=self.points, us=(self.cycles+.5)/self.mhz)

    def pad(self):
        if len(self.pad_pct) != 3 or any(abs(i) > 1 for i in self.pad_pct):
            raise ValueError('Expected three pad deviations in the +/-1 percent range')
        return tuple(r*(1+i*.01) for r, i in zip((self.arm, 390, self.arm), self.pad_pct))


def circuit(q):
    """Run the very same nonlinear circuit with additional synchronous probes."""
    r = q.run()
    base = hf.deck(r, tap_count=q.n, pad_ohms=q.pad(), r612=q.r612).split('.meas tran vmin')[0]
    period = 1e-6/q.mhz
    early = f'to={4*period}'
    full = f'to={q.cycles*period}'
    late = f'from={(q.cycles-4)*period} {full}'
    commands = ['.control', 'set numdgt=13', 'run']
    # Positive forward direction for both legs. In the mixed model the first
    # pair has lower VF, all remaining pairs have identical high-VF models.
    for pol, sign in [('p', ''), ('m', '-')]:
        commands.append(f'let easy{pol} = {sign}i(vtap0{pol})')
        commands.append(f'let hard{pol} = {sign}i(vtap1{pol})')
        for i in range(q.n//2):
            leg = f'tap{i}{pol}'
            commands += [f'let loss{leg} = v({leg},gtap)*i(v{leg})',
                         f'meas tran pkg{i}{pol} avg loss{leg} {late}']
        for part, span in [('start', early), ('end', late), ('all', full)]:
            key = part + pol
            commands += [f'meas tran pk{key} max easy{pol} {span}',
                         f'meas tran ht{key} max hard{pol} {span}']
            if part == 'all':
                continue
            # Probe the other legs and shared return at the actual peak time.
            # Independent maxima need not coincide even with a periodic input.
            t = 'time' + key
            commands += [f'meas tran {t} max_at easy{pol} {span}',
                         f'meas tran peer{key} find hard{pol} at=$&{t}',
                         f'meas tran bank{key} find i(lgtap) at=$&{t}']
    for key, expr in [('left', 'v(raw,mid)'), ('mid', 'v(mid)'), ('right', 'v(mid,tap)'),
                      ('series', 'v(fwd,n)'), ('fwd', 'v(fwd)'), ('tap', 'v(tap)')]:
        commands += [f'let val{key} = {expr}', f'meas tran {key}r rms val{key} {late}']
    commands += [f'meas tran divpk max v(div) {full}', 'quit', '.endc', '.end', '']
    return base + '\n'.join(commands)


def measurements(q):
    net = circuit(q)
    with TemporaryDirectory() as tmp:
        p = subprocess.run(['ngspice', '-b', '-n'], input=net, cwd=tmp, text=True,
                           capture_output=True, timeout=240)
    m = {k: float(v) for k, v in re.findall(r'^([a-z0-9]+)\s+=\s+([-+\d.eE]+)', p.stdout, re.M)}
    missing = set(re.findall(r'^meas tran (\w+)', net, re.M)) - m.keys()
    if p.returncode or 'aborted' in p.stderr.lower() or missing or not all(map(math.isfinite, m.values())):
        raise RuntimeError((q, missing, p.stderr[-500:], p.stdout[-900:]))
    return m


def simulate(q):
    m = measurements(q)
    a, b, c = q.pad()
    case = hf.det.DESIGNS[q.case]
    scale = 1+.01*case.stress
    result = asdict(q)
    result['pad_pct'] = '/'.join(map(str, q.pad_pct))
    result['peak_mA'] = 1000*max(m[tag+'all'+p] for tag in ('pk', 'ht') for p in 'pm')
    for part in ('start', 'end'):
        pol = max('pm', key=lambda p: m['pk'+part+p])
        key = part + pol
        # Net return includes displacement current in the opposite polarity.
        easy = m['pk'+key]
        peer = m['peer'+key]
        bank = abs(m['bank'+key])
        result[part+'_mA'] = 1000*easy
        result[part+'_leg'] = pol
        result[part+'_cycle'] = m['time'+key]*q.mhz*1e6
        result[part+'_peer_mA'] = 1000*peer
        result[part+'_bank_mA'] = 1000*bank
        result[part+'_share_pct'] = 100*easy/(easy+(q.n//2-1)*peer)
        result[part+'_peer_peak_mA'] = 1000*max(m['ht'+part+p] for p in 'pm')
    result.update(pkg_mW=1000*max(v for key, v in m.items() if key.startswith('pkg')),
                  bank_mW=1000*sum(v for key, v in m.items() if key.startswith('pkg')),
                  TAP_Vrms=m['tapr'], divpk_mV=1000*m['divpk'],
                  R806_mW=1000*m['leftr']**2/a, R807_mW=1000*m['midr']**2/b,
                  R808_mW=1000*m['rightr']**2/c,
                  R601_mW=1000*m['seriesr']**2/(case.series*(1-.01*case.stress)),
                  R301_W=m['fwdr']**2/(hf.FWD[0]*scale),
                  R302_each_W=m['fwdr']**2/(hf.FWD[1]*scale),
                  R301to4_W=m['fwdr']**2/hf.term(case.stress))
    return {k: round(v, 6) if isinstance(v, float) else v for k, v in result.items()}


def sweep(profile):
    """Fixed sets for the two pads. All phases refer to reflection at ANT."""
    if profile == 'phase':
        for n, g, f, d in product((4, 6, 8, 12), (.5, .99), (1.8, 54), range(0, 360, 15)):
            yield Stress(n, g, f, d)
    elif profile == 'fine':
        for g, f, (n, arm, divider) in product((.5, .99), (1.8, 54),
                                               ((8, 6.8, 22000), (12, 6.8, 22000), (12, 8.2, 18000))):
            # Refine around coarse startup maxima. Include both hot corners.
            for case, d in product(('weak_hot', 'strong_hot'),
                                   range(210, 241) if g == .5 else range(15, 46)):
                yield Stress(n, g, f, d, case=case, pad_pct=(-1, 1, -1), arm=arm, r612=divider)
    elif profile == 'candidate':
        for g, f, d in product((.5, .99), (1.8, 54), range(0, 360, 15)):
            yield Stress(12, g, f, d, arm=8.2, r612=18000)
    elif profile == 'opposite':
        # The initial coarse sweep also shows a second lobe roughly half
        # a turn away. Check both hot corners there with the final pad.
        for g, f, case, d in product((.975, .99), (1.8, 54), ('weak_hot', 'strong_hot'), range(195, 226)):
            yield Stress(12, g, f, d, case=case, pad_pct=(-1, 1, -1), arm=8.2, r612=18000)
    elif profile == 'between':
        for g, f, d in product((.75, .90, .95, .975), (1.8, 54), range(0, 360, 15)):
            yield Stress(12, g, f, d, case='weak_hot', pad_pct=(-1, 1, -1),
                         arm=8.2, r612=18000)
    elif profile == 'confirm':
        for g, f, d in ((.5, 1.8, 227), (.5, 54, 226), (.99, 1.8, 29), (.99, 54, 28)):
            q = Stress(12, g, f, d, case='strong_hot' if g == .5 else 'weak_hot',
                       pad_pct=(-1, 1, -1), arm=8.2, r612=18000, cycles=64, points=144)
            yield q
            yield replace(q, deg=0, case='weak_hot')
            yield replace(q, deg=0, case='weak_hot', state='tx', bat='nom', pad_pct=(1, -1, -1))
    elif profile == 'divider':
        for g, r612 in product((.5, .99), (18000, 20000, 22000)):
            yield Stress(12, g, 1.8, 0, case='strong_hot', bat='nom', state='tx', arm=8.2,
                         r612=r612, cycles=44, points=128)
    elif profile == 'heat':
        # Hold phase at the resistive high-voltage extremum, then perturb
        # temperatures, diode sharing, switch termination and resistor corners.
        for g, f, (case, bat, state), errors in product(
                (.5, .99), (1.8, 54),
                [('weak_hot', 'nom', 'tx'), ('strong_hot', 'nom', 'tx'),
                 ('weak_cold', 'mixed', 'open'), ('weak_hot', 'mixed', 'open')],
                product((-1, 1), repeat=3)):
            yield Stress(12, g, f, 0, case=case, bat=bat, state=state,
                         pad_pct=errors, arm=8.2, r612=18000)
    else:
        raise ValueError('Unknown profile')


PROFILES = ('phase', 'candidate', 'fine', 'opposite', 'between', 'heat', 'confirm', 'divider')


def select(profile, rows, full=False):
    """Keep actual joint rows. Never create a synthetic corner from separate maxima."""
    if full or profile in ('confirm', 'divider'):
        for row in rows:
            yield dict(profile=profile, **row)
        return
    metrics = ('peak_mA', 'end_mA')
    if profile == 'heat':
        metrics += ('R806_mW', 'R807_mW', 'R808_mW', 'R601_mW', 'R301_W', 'pkg_mW', 'divpk_mV')
    winners = {}
    for row in rows:
        key = tuple(row[k] for k in ('n', 'gamma', 'mhz', 'arm', 'r612'))
        for metric in metrics:
            old = winners.get((key, metric))
            if old is None or float(row[metric]) > float(old[metric]):
                winners[key, metric] = row
    seen = set()
    for row in winners.values():
        identity = tuple(row.values())
        if identity not in seen:
            yield dict(profile=profile, **row)
            seen.add(identity)


def report(stream, batches, full=False):
    writer = None
    for profile, rows in batches:
        for row in select(profile, rows, full):
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
        stream.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=('all', *PROFILES), default='all')
    parser.add_argument('--jobs', type=int, default=3, help='concurrent ngspice processes')
    parser.add_argument('--full', action='store_true', help='emit every case instead of selected maxima')
    args = parser.parse_args()
    profiles = PROFILES if args.profile == 'all' else (args.profile,)
    with ThreadPoolExecutor(args.jobs) as pool:
        report(sys.stdout, ((p, pool.map(simulate, sweep(p))) for p in profiles), args.full)


if __name__ == '__main__':
    main()

"""[EST] RC1-D TAP_HF distributed stress sensitivity. See coupled_sharing.md."""
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import product
import math
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import coupled_sharing as cs

# Positive y toward the bottom of the PCB. One antiparallel pair on each row.
ROWS = (29.25, 31.30, 27.25, 25.30, 23.34, 21.38)
FEED = 28.275


def trace(i, a, b, length, nh):
    # Rough series-only sensitivity. 0.25 mm line or transverse 1.25 mm arm.
    return [f'Rw{i} {a} tw{i} {length*.003:.7f}',
            f'Lw{i} tw{i} {b} {length*nh:.7f}n']


def deck(q, easy, nh):
    if q.n != 12 or q.bat != 'mixed' or easy not in range(6) or nh <= 0:
        raise ValueError('Use one low-Vf pair on a six-row TAP')
    base = cs.hf.deck(q.run(), tap_count=q.n, pad_ohms=q.pad(), r612=q.r612).split('.meas tran vmin')[0]
    edges = []
    for i, y in enumerate(ROWS):
        prev = 'tap' if i in (0, 2) else f'row{i-1}'
        dy = abs(y - (FEED if prev == 'tap' else ROWS[i-1]))
        edges += trace(str(i), prev, f'row{i}', dy, nh)
    # Move only the easy pair. Both polarities and all twelve packages are probed.
    order = [easy] + [x for x in range(6) if x != easy]
    probes = []
    for i, row in enumerate(order):
        for p, sign in [('p',''), ('m','-')]:
            v = f'Vtap{i}{p}'
            name = f'{row}{p}'
            if base.count(v + ' tap ') != 1:
                raise ValueError(v)
            base = base.replace(v + ' tap ', v + ' arm' + name + ' ')
            edges += trace(name, f'row{row}', 'arm'+name, 1.25, nh)
            probes += [f'let a{name} = {sign}i({v.lower()})',
                       f'meas tran peak{name} max a{name} to={q.cycles*1e-6/q.mhz}']
    return '\n'.join([base, *edges, '.control', 'set numdgt=12', 'run', *probes,
                      'quit', '.endc', '.end', ''])


def simulate(args):
    q, easy, nh = args
    with TemporaryDirectory() as folder:
        p = subprocess.run(['ngspice','-b','-n'], text=True, input=deck(q, easy, nh),
                           cwd=folder, capture_output=True, timeout=100)
    peaks = {k:float(v) for k,v in re.findall(r'^peak([0-5][pm])\s+=\s+([-+.\deE]+)',p.stdout,re.M)}
    if len(peaks) != 12 or p.returncode or 'aborted' in p.stderr.lower() or not all(
            math.isfinite(v) and v > 0 for v in peaks.values()):
        raise RuntimeError((args,p.stderr[-200:],p.stdout[-400:]))
    return [q.gamma,q.mhz,q.deg,q.case,nh,ROWS[easy],max(peaks,key=peaks.get),
            round(1000*max(peaks.values()),5)]


def selected():
    for q in cs.sweep('confirm'):
        if q.deg:
            yield q


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['gamma','MHz','degrees','corner','nH_per_mm','low_Vf_y_mm','peak_row_leg','peak_mA'])
    with ThreadPoolExecutor(max_workers=4) as pool:
        out.writerows(pool.map(simulate,product(selected(),range(6),(.25,.50,.80))))

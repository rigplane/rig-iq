"""Extract engineering placement data from KiCad. No feeder-specific adjustments."""
import csv
from pathlib import Path
import sys

import design as D
from gen_rev07_sch import kid, kids, parse

BOARD = D.HERE/'switch-hf-rc1.kicad_pcb'
sys.path.insert(0, str(D.HERE.parents[1]/'mechanical/switch_hf_rc1'))
import check_fit as fit


def boardside():
    root = parse(BOARD.read_text())
    return root, {kid(f,'property')[2]: f for f in kids(root,'footprint')}


def number(item, name):
    return tuple(map(float, kid(item,name)[1:3]))


def net(item):
    tag = kid(item,'net')
    if tag and not tag[1].startswith('unconnected-'):
        return tag[1].rsplit('/',1)[-1]
    return None


def placements(root, parts):
    x0,y0 = number(kid(root,'setup'),'aux_axis_origin')
    with (D.HERE/'population.csv').open() as f:
        for row in csv.DictReader(f):
            if row['Process'] == 'Pads':
                continue
            ref = row['Reference']
            part = parts[ref]
            x,y = number(part,'at')
            a = kid(part,'at')
            yield [ref,row['Process'],f'{x-x0:.4f}',f'{y0-y:.4f}',float(a[3])%360 if len(a)>3 else 0.,
                   kid(part,'layer')[1],part[1]]


if __name__ == '__main__':
    with (D.HERE/'placement.csv').open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['Reference','Process','X mm','Y mm','KiCad degrees','Side','Footprint'])
        w.writerows(placements(*boardside()))

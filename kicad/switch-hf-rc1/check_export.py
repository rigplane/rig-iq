"""Compare native KiCad front placement and Gerber job with this study."""
import csv
import json
from pathlib import Path
import math
import sys

HERE = Path(__file__).resolve().parent


def unique(path, key):
    with Path(path).open(encoding='utf-8-sig') as f:
        data = list(csv.DictReader(f))
    rows = {a[key]: a for a in data}
    if not rows or len(rows) != len(data) or '' in rows:
        raise ValueError(f'Empty or duplicate reference in {path}')
    return rows


def verify(native, job):
    fitted = {r:v for r,v in unique(HERE/'population.csv','Reference').items() if v['Process']!='Pads'}
    positions = unique(HERE/'placement.csv','Reference')
    exported = unique(native,'Ref')
    if set(fitted) != set(positions) or set(exported)!=set(fitted) or len(fitted)!=179:
        raise ValueError(('Mismatched assembly lists',set(fitted)^set(positions),set(fitted)^set(exported)))
    for k,a in positions.items():
        b = exported[k]
        if (b['Side'] != 'top' or a['Side'] != 'F.Cu' or fitted[k]['Value']!=b['Val'] or
                a['Footprint']!=fitted[k]['Footprint'] or a['Footprint'].split(':')[-1]!=b['Package']):
            raise ValueError(('Wrong side, value or package',k))
        for i,j in [('X mm','PosX'),('Y mm','PosY'),('KiCad degrees','Rot')]:
            delta = float(a[i]) - float(b[j])
            if j == 'Rot':
                delta = math.remainder(delta,360)
            if not math.isfinite(delta) or abs(delta) > 0.0001:
                raise ValueError(('Wrong placement',k,j,delta))
    j = json.loads(Path(job).read_text())
    g = j['GeneralSpecs']
    if (g['ProjectId']['Revision']!='RC1-E' or g['LayerNumber']!=6 or g['Finish']!='ENIG'
            or g['BoardThickness']!=1.5544 or not g['ImpedanceControlled']):
        raise ValueError('Recheck job stack, revision and finish')
    layers = {a['Path'] for a in j['FilesAttributes']}
    suffixes = {'.gtl','.g1','.g2','.g3','.g4','.gbl','.gto','.gbo','.gts','.gbs','.gtp','.gm1'}
    if len(layers)!=12 or {Path(a).suffix for a in layers}!=suffixes:
        raise ValueError('Check layer export selection')
    for name in [*layers, 'switch-hf-rc1.drl']:
        if Path(name).name!=name or (Path(job).parent/name).stat().st_size==0:
            raise ValueError(f'Check export file {name}')
    return len(exported)


if __name__ == '__main__':
    print(verify(*sys.argv[1:]), 'placements agree. Verify feeder rotations and DFM separately.')

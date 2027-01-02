"""Build fresh mechanical trials against the routed RC1 footprint positions."""
import argparse
from collections import Counter
from pathlib import Path
import sys
import tempfile

from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'mechanical/switch_hf_rc1'))
import trial_lid as lid
from trial_lid import cad, fit, require

OLD = [(35,53), (65,52), (40,24.5), (58,31.5)]
NEW = [(30,15), (64,46), (4.75,17), (55,35.5)]
BOARD = HERE/'switch-hf-rc1.kicad_pcb'


def save(folder, name, source, shape):
    cad.valid_solid(shape, name)
    step, stl = [folder/('switch-hf-rc1-'+name+ext) for ext in ('.step','.stl')]
    writer = cad.STEPControl_Writer()
    require(writer.Transfer(shape, cad.STEPControl_AsIs) == cad.IFSelect_RetDone, 'STEP transfer')
    require(writer.Write(str(step)) == cad.IFSelect_RetDone, 'STEP write')
    solid = cad.read_step(step)
    delta = max(abs(a-b) for a,b in zip(cad.extents(source), cad.extents(solid)))
    require(delta < .0001 and abs(cad.volume(solid)-cad.volume(shape)) < .001, name+' round trip')
    require(cad.BRepMesh_IncrementalMesh(solid, .02, False, .15, False).IsDone(), 'Meshing')
    export = cad.StlAPI_Writer()
    export.ASCIIMode = False
    require(export.Write(solid,str(stl)), 'STL export')
    triangles = list(fit.mesh(stl))
    edges = Counter((a,b) for t in triangles for a,b in zip(t,t[1:]+t[:1]))
    require(all(a != b and n == 1 and edges[b,a] == 1 for (a,b),n in edges.items()),
            name+' STL edge mismatch')
    return triangles


def build(folder):
    s, p = fit.Screen(), fit.case_parameters()
    require(fit.pcb.load(BOARD)['outline'] == s.outline, 'Unexpected outline')
    parts = fit.footprints(BOARD)
    x0, y0 = s.outline[:2]
    source = cad.read_step(fit.CASE/'out/rig-iq-lid.step')
    result = source
    ceiling = s.top+p['HEADROOM']
    pin_z = s.top+p['PIN_GAP']
    radius = p['PIN_D']/2
    cut_z = ceiling-p['LID_RIB_D']
    for xy in OLD:
        tool = lid.cylinder(s, xy, radius+.01, pin_z-.1, cut_z)
        cut = cad.BRepAlgoAPI_Cut(result, tool)
        require(cut.IsDone(), 'Pin cut failed')
        drop = cad.volume(result)-cad.volume(cut.Shape())
        require(abs(drop-3.14159265359*radius**2*(cut_z-pin_z)) < .01, f'Old pin mismatch {xy}')
        result = cut.Shape()
    for xy in NEW:
        pin = lid.cylinder(s, xy, radius, pin_z, ceiling+.01)
        op = BRepAlgoAPI_Fuse(result, pin)
        require(op.IsDone(), 'Pin relocation')
        result = op.Shape()
    s.lid = save(folder, 'lid', source, result)
    # [EST] Conservative envelope for the custom package without a courtyard.
    amp = parts['U903']
    amp['courtyard'] = fit.rectangle(amp['x'],amp['y'],6.6,6.6)
    for x,y in NEW:
        centre = (x+x0,y+y0)
        gap, ref = fit.nearest(centre+centre, parts)
        require(gap >= p['PIN_CLEAR'], f'Post at {x,y} too near {ref} ({gap:.3f})')
        require(abs(s.lid_gap(fit.rectangle(*centre,1,1),0)-p['PIN_GAP']) < .001, 'Post gap')
        print(f'Post {x,y} nearest {ref} at {gap:.3f} mm from centre')
    gaps = {}
    for ref, part in parts.items():
        # Existing apertures, light pipes and board holes are outside this test.
        if ref in ('J101','SW201','J301','J302','J801','J1001','D201','D702') or ref.startswith(('H','TH')):
            continue
        height = (fit.RELAY_H if ref.startswith('K') else fit.dimensions(2)[2]
                  if ref in ('T301','T302') else 2.3 if ref == 'C121' else 11 if ref == 'J701' else 0
                  if ref == 'J201' or ref.startswith(('TP', 'FID')) else 2.0)
        gaps[ref] = s.lid_gap(part['courtyard'],height)
    print('Lid reserve mm', {ref:round(gaps[ref],3) for ref in ('K901','K1001','T301','T302','J701')})
    print('Minimum', min((g,r) for r,g in gaps.items()))
    print('Lid interferences', {r:g for r,g in gaps.items() if g <= 0})
    require(min(gaps.values()) > 0, 'Lid clash')
    source = cad.read_step(cad.SOURCE)
    result = source
    leads = [(ref,x,y,d) for ref in ('T301','T302','J701') for x,y,d in parts[ref]['holes']]
    for ref,x,y,d in leads:
        tool = lid.cylinder(s, (x-x0,y-y0), d/2+p['THT_KEEPOUT'],p['FLOOR'],s.bottom+.2)
        op = cad.BRepAlgoAPI_Cut(result,tool)
        require(op.IsDone(), 'Base cut '+ref)
        result = op.Shape()
    base = save(folder, 'base', source, result)
    reserve = min(s.bottom-fit.clipped_z(base,s.frame(fit.rectangle(x,y,d,d)))[1]-fit.STUB
                  for ref,x,y,d in leads)
    print(f'Lead clearance {reserve:.3f} mm')
    require(reserve > 0, 'Lead clash')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    out = cli.parse_args().directory.resolve()
    out.mkdir(exist_ok=False, parents=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        build(Path(tmp))
        for file in Path(tmp).iterdir():
            file.rename(out/file.name)

#!/usr/bin/env python3
"""Cut and validate a reversible Switch HF base trial with Open CASCADE."""
import argparse
from collections import Counter
from pathlib import Path
import tempfile

from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

import check_fit as fit

SOURCE = fit.CASE / 'out/rig-iq-base.step'
BASENAME = 'switch-hf-rc1-base-trial'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def valid_solid(shape, label):
    require(not shape.IsNull() and BRepCheck_Analyzer(shape).IsValid(),
            f'{label} is invalid')
    solids = TopExp_Explorer(shape, TopAbs_SOLID)
    require(solids.More(), f'{label} has no solid')
    solids.Next()
    require(not solids.More(), f'{label} has multiple solids')


def read_step(path):
    reader = STEPControl_Reader()
    require(reader.ReadFile(str(path)) == IFSelect_RetDone, 'STEP read failed')
    require(reader.TransferRoots() == 1, 'Expected one STEP root')
    result = reader.OneShape()
    valid_solid(result, path.name)
    return result


def extents(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    return box.CornerMin().Coord() + box.CornerMax().Coord()


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props, True)
    return props.Mass()


def build(directory):
    screen = fit.Screen()
    original = read_step(SOURCE)
    model = original
    floor = fit.case_parameters()['FLOOR']
    tools = {}
    for name, x, y, radius in fit.reliefs(screen):
        axis = gp_Ax2(gp_Pnt(x, y, floor), gp_Dir(0, 0, 1))
        tool = BRepPrimAPI_MakeCylinder(axis, radius, screen.bottom - floor + 0.2).Shape()
        tools[name] = tool
        op = BRepAlgoAPI_Cut(model, tool)
        require(op.IsDone(), f'Cut failed at {name}')
        model = op.Shape()
    valid_solid(model, 'Cut result')
    require(volume(model) < volume(original), 'No material removed')

    step = directory / (BASENAME + '.step')
    writer = STEPControl_Writer()
    require(writer.Transfer(model, STEPControl_AsIs) == IFSelect_RetDone, 'STEP transfer failed')
    require(writer.Write(str(step)) == IFSelect_RetDone, 'STEP write failed')
    restored = read_step(step)
    delta = max(abs(a - b) for a, b in zip(extents(original), extents(restored)))
    require(delta < 0.0001, 'Base XYZ bounds changed')
    require(abs(volume(model) - volume(restored)) < 0.001, 'STEP volume changed')
    for name, tool in tools.items():
        common = BRepAlgoAPI_Common(restored, tool)
        require(common.IsDone(), f'Intersection failed at {name}')
        require(abs(volume(common.Shape())) < 0.000001, f'Residual material at {name}')

    stl = directory / (BASENAME + '.stl')
    mesher = BRepMesh_IncrementalMesh(restored, 0.02, False, 0.15, False)
    require(mesher.IsDone(), 'Meshing failed')
    exporter = StlAPI_Writer()
    exporter.ASCIIMode = False
    require(exporter.Write(restored, str(stl)), 'STL write failed')
    triangles = list(fit.mesh(stl))
    edges = Counter((a, b) for tri in triangles for a, b in zip(tri, tri[1:] + tri[:1]))
    require(all(a != b and count == 1 and edges[b, a] == 1
                for (a, b), count in edges.items()), 'STL edges do not pair oppositely')
    errors = fit.check_base(screen, triangles)
    require(not errors, 'Lead clearance failed: ' + ', '.join(errors))
    gap = min(g for ref in ('T1', 'T2') for n in screen.pads
              for _, _, _, g in screen.leads(ref, n, triangles))
    print('Reopened STEP: one valid solid. Maximum XYZ bound change %.8f mm.' % delta)
    print(f'Volume {volume(original):.4f} -> {volume(restored):.4f} mm^3, '
          f'removed {volume(original)-volume(restored):.4f} mm^3.')
    print(f'{len(tools)} keepouts clear, {len(triangles)} triangles, '
          f'minimum lead stub gap {gap:.3f} mm.')
    return step, stl


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='output folder outside the checkout')
    directory = parser.parse_args().directory.resolve()
    require(not directory.is_relative_to(fit.HERE.parents[1]), 'Use a folder outside the checkout')
    directory.mkdir(parents=True, exist_ok=True)
    for suffix in ('.step', '.stl'):
        if (directory / (BASENAME + suffix)).exists():
            raise FileExistsError(f'{BASENAME}{suffix} exists. Select a fresh directory.')
    with tempfile.TemporaryDirectory(dir=directory) as work:
        for path in build(Path(work)):
            path.rename(directory / path.name)


if __name__ == '__main__':
    main()

"""Convert the unfilled RC1 board from pcb07_kio to JLC06161H-7628.

Run after write_board(), before zone refill. The router uses through vias,
so its In2.Cu routes and power island stay together on physical L3.
"""
from copy import deepcopy
from pathlib import Path
from uuid import uuid5

from schematic import G, NS
from pcb07_model import shape_dist
import stackup

# [PUB] https://jlcpcb.com/impedance, 1.6 mm JLC06161H-7628 (not 7628D).
COPPER = ('F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu')
DIELECTRICS = (0.2104, 0.4, 0.2028, 0.4, 0.2104)
THICKNESS = '1.5544'  # mm over copper, excluding mask
WINDOWS = ('L2 void under the HF through line', 'voltage sample takeoff')


def _stack():
    # Retain the shared mask, paste, silk, finish and dielectric constraints.
    layers = G.parse(stackup.STACKUP_4L)
    middle = []
    for i, (name, height) in enumerate(zip(COPPER, DIELECTRICS), 1):
        middle.append(G.parse(stackup._copper(name, 0.035 if i == 1 else 0.0152)))
        kind, dk = ('prepreg', 4.4) if i % 2 else ('core', 4.6)
        middle.append(G.parse(stackup._dielectric(i, kind, height, dk)))
    start, end = (next(i for i, item in enumerate(layers) if item[1] == name)
                  for name in ('F.Cu', 'B.Cu'))
    layers[start:end] = middle
    return layers


def _value(item, key):
    return G.kid(item, key)[1]


def _polygon(zone):
    points = G.kid(G.kid(zone, 'polygon'), 'pts')
    return [tuple(map(float, p[1:])) for p in G.kids(points, 'xy')], 0


def _check_windows(board, windows):
    def clear(item, points, diameter):
        shape = [tuple(map(float, G.kid(item, tag)[1:3])) for tag in points], float(diameter) / 2
        for window in windows:
            if shape_dist(shape, _polygon(window)) <= 0:
                raise ValueError(f"{_value(item, 'net')} crosses {_value(window, 'name')}")

    if G.kids(board, 'arc'):
        raise ValueError('The RC1 window check only accepts straight tracks')
    for track in G.kids(board, 'segment'):
        layer = _value(track, 'layer')
        if layer == 'In2.Cu':
            clear(track, ('start', 'end'), _value(track, 'width'))
        elif layer not in ('F.Cu', 'B.Cu'):
            raise ValueError(f'Unexpected track on reference plane {layer}')
    for via in G.kids(board, 'via'):
        if G.kid(via, 'layers')[1:] != ['F.Cu', 'B.Cu']:
            raise ValueError('RC1 requires through vias')
        if _value(via, 'net') != 'GND':
            clear(via, ('at',), _value(via, 'size'))


def apply(path: Path):
    """Update a generated board in place. Never write a failed conversion."""
    board = G.parse(path.read_text())
    layers = G.kid(board, 'layers')
    active = tuple(item[1] for item in layers[1:] if item[1].endswith('.Cu'))
    stack = G.kid(G.kid(board, 'setup'), 'stackup')
    zones = {_value(z, 'name'): z for z in G.kids(board, 'zone')}
    windows = [zones[name] for name in WINDOWS]
    _check_windows(board, windows)
    if active == COPPER:
        for layer in (4, 5):
            zone = zones[f'GND plane L{layer}']
            if _value(zone, 'layer') != COPPER[layer - 1] or _value(zone, 'net') != 'GND':
                raise ValueError(f'Invalid L{layer} reference plane')
        for window in windows:
            keepout = G.kid(window, 'keepout')
            if (G.kid(window, 'layers')[1:] != list(COPPER[1:4]) or
                    any(_value(keepout, k) != 'not_allowed' for k in ('copperpour', 'tracks'))):
                raise ValueError('Invalid HF keepout')
        if stack != _stack() or _value(G.kid(board, 'general'), 'thickness') != THICKNESS:
            raise ValueError('Unexpected six-layer stack')
        return
    if active != COPPER[:3] + COPPER[-1:] or stack != G.parse(stackup.STACKUP_4L):
        raise ValueError('Expected the four-layer pcb07_kio stack')
    if any(G.kid(zone, 'filled_polygon') for zone in zones.values()):
        raise ValueError('Convert before zone fill')

    bottom = layers.index(G.kid(layers, '2'))
    layers[bottom:bottom] = [['8', G.q('In3.Cu'), 'power'], ['10', G.q('In4.Cu'), 'power']]
    G.kid(G.kid(board, 'general'), 'thickness')[1] = THICKNESS
    stack[:] = _stack()

    for layer in (4, 5):
        plane = deepcopy(zones['GND plane L2'])
        name = f'GND plane L{layer}'
        G.kid(plane, 'layer')[1] = G.q(COPPER[layer - 1])
        G.kid(plane, 'name')[1] = G.q(name)
        G.kid(plane, 'uuid')[1] = G.q(uuid5(NS, 'zone:' + name))
        board.insert(board.index(zones['GND bottom']), plane)

    # The 2 mm strip references L5. Retain ground fence vias and THT pads.
    for window in windows:
        G.kid(window, 'layers')[1:] = [G.q(name) for name in COPPER[1:4]]
        G.kid(G.kid(window, 'keepout'), 'tracks')[1] = 'not_allowed'
    path.write_text(G.dump(board) + '\n')

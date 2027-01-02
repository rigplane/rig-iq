#!/usr/bin/env python3
"""Offline comparison of both relay reserves with the compact board [EST]."""
from itertools import combinations
from pathlib import Path

import check_fit as fit

OLD_PIN = (58, 31.5)
NEW_PIN = (49, 31.5)

# Board-local mm, x right and y down. Last field is KiCad rotation.
# Optional donor aliases borrow only the package envelope.
PLACES = {
    'K1001': (69, 35.4, 0), 'K901': (59, 27.25, 180),
    'C1003': (72, 42.35, 0),  # relocated C5 function
    'U903': (59.4, 16.6, -90),
    'C902': (56.65, 20.95, 0), 'C903': (62.15, 20.95, 180),
    'L902': (64.65, 17.1, 180), 'L901': (68.15, 17.1, 180),
    'R905': (71.9, 17.1, 180),
    'C110': (73.5, 15.05, 0), 'C109': (76.45, 16.8, 0),
    'FB102': (76.9, 19, 0),
    'Q901': (70.2, 20.6, 0), 'Q902': (65.91, 19.99, 0),
    'C905': (74, 18.95, 0), 'R902': (70, 23.6, 0),
    'R903': (65.2, 23.6, 0), 'R904': (67.55, 23.6, 0),
    'Q903': (60.82, 37.45, 90), 'D901': (60.55, 33.95, 0),
    'R906': (63.47, 35.25, 90), 'R907': (63.47, 37.65, 90),
    'C901': (55.45, 33.9, 0),
    'Q1001': (69.75, 27, 90), 'D1002': (65.9, 28.25, 0),
    'R1008': (73.5, 29, 0), 'R1009': (75.85, 29, 0),
    'C1002': (75.2, 30.55, 0), 'R1010': (77.65, 30.55, 0),
}
ALIASES = {'K901': 'K1001', 'Q903': 'Q1001', 'D901': 'D1002'}


def shifted(box, x, y):
    a, b, c, d = box
    return a+x, b+y, c+x, d+y


def box(screen, ref):
    x, y, angle = PLACES[ref]
    source = screen.donors[ALIASES.get(ref, ref)]
    if ref == 'U903':
        # The Micro-X library part has no F.CrtYd. Include the land span and clearance.
        w = h = 6.6
    else:
        left, top, right, bottom = source['courtyard']
        w, h = right-left, bottom-top
        if (source['rot']-angle) % 180:
            w, h = h, w
    return fit.rectangle(x, y, w, h)


def compare(screen):
    ox, oy, xmax, ymax = screen.outline
    base = {ref: shifted(f['courtyard'], -ox, -oy) for ref, f in screen.parts.items()
            if f['courtyard'] and ref != 'C5'}
    new = {ref: box(screen, ref) for ref in PLACES}
    old_pairs = [(fit.gap(b, o), r, k) for r, b in new.items() for k, o in base.items()]
    new_pairs = [(fit.gap(new[r], new[k]), r, k) for r, k in combinations(new, 2)]
    lid = {ref: screen.lid_gap(shifted(b, ox, oy), fit.RELAY_H if ref.startswith('K') else 3)
           for ref, b in new.items()}
    edge = min(min(a, b, xmax-ox-c, ymax-oy-d) for a, b, c, d in new.values())
    return base, new, sorted(old_pairs), sorted(new_pairs), lid, edge


def rf_tracks(screen):
    """Screen original copper segment boxes, not the unbuilt compact reroute."""
    pcb = fit.pcb
    root = pcb.parse_sexp(fit.PCB.read_text())
    x, y = screen.outline[:2]
    for seg in pcb.children(root, 'segment'):
        net = pcb.child(seg, 'net')[1]
        if net not in ('/ANT', '/RADIO', '/TAP', '/SW_OUT', '/SDR_OUT'):
            continue
        a, b = map(float, pcb.child(seg, 'start')[1:3])
        c, d = map(float, pcb.child(seg, 'end')[1:3])
        half = float(pcb.child(seg, 'width')[1])/2
        yield net, (min(a,c)-x-half, min(b,d)-y-half, max(a,c)-x+half, max(b,d)-y+half)


def drawing(screen):
    """Component side, 12 SVG units per mm. Draw placement envelopes only."""
    base, new, *_ = compare(screen)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 960" width="1240" height="960">',
           '<title>rig-iq Switch HF RC1. Trial DPDT placement, component side.</title>',
           '<rect width="1240" height="960" fill="#f7fafc"/>',
           '<g font-family="Arial, sans-serif" fill="#153348">']

    def label(x, y, value, size=18, color='#153348', align='start', weight=400):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
                   f'text-anchor="{align}" font-weight="{weight}">{value}</text>')

    def rect(b, color, border, radius=3):
        x, y, x1, y1 = b
        out.append(f'<rect x="{140+12*x:.2f}" y="{110+12*y:.2f}" width="{12*(x1-x):.2f}" '
                   f'height="{12*(y1-y):.2f}" rx="{radius}" fill="{color}" stroke="{border}"/>')

    label(40, 47, 'rig-iq   /   Switch HF RC1     •     Two-relay trial', 31, weight=700)
    label(40, 79, 'Component side    /    80 × 56 mm    /    Estimated clearances [EST]    /    Placement only', 20)
    rect((0, 0, 80, 56), '#ecf4f6', '#274963', 10)
    for name, b in sorted(base.items()):
        rect(b, '#d1dfe6', '#93aabb')
        if name in ('T1', 'T2', 'U1', 'J1', 'J2', 'J3', 'J4', 'J6'):
            label(140+6*(b[0]+b[2]), 116+6*(b[1]+b[3]), name, 17, align='middle', weight=700)
    colors = {'K901': '#aa4c13', 'K1001': '#006d68', 'U903': '#624797'}
    for name, b in sorted(new.items()):
        rect(b, colors.get(name, '#94c9e9'), '#36678a')
        if name in colors:
            x, y = 140+6*(b[0]+b[2]), 110+6*(b[1]+b[3])
            label(x, y-6, name, 17, 'white', 'middle', 700)
            label(x, y+15, {'K901': 'Bypass', 'U903': 'LNA', 'K1001': 'Protection'}[name],
                  14, 'white', 'middle')
    for (x, y), c, dashed in [(OLD_PIN, '#b62937', '5 3'), (NEW_PIN, '#167450', 'none')]:
        out.append(f'<circle cx="{140+12*x}" cy="{110+12*y}" r="21" fill="white" '
                   f'stroke="{c}" stroke-width="3" stroke-dasharray="{dashed}"/>')
    out.append('<path d="M813 488 H753 m11 -8 l-11 8 11 8" fill="none" stroke="#153348" stroke-width="3"/>')
    label(728, 495, 'B', 18, '#167450', 'middle', 700)
    label(836, 495, 'A', 18, '#b62937', 'middle', 700)
    label(40, 833, 'A → B    Move the lid hold-down 9 mm left. Exterior dimensions stay the same.', 23, weight=700)
    label(40, 874, 'Grey marks existing courtyards. Light blue marks the proposed driver, bias and passive parts.', 20)
    label(40, 911, 'C5 moves to the C1003 position. RF output routing and qualification are pending.', 20)
    return '\n'.join(out + ['</g>', '</svg>', ''])


if __name__ == '__main__':
    screen = fit.Screen()
    base, new, old_pairs, new_pairs, lid, edge = compare(screen)
    print(f'Min. original/new {old_pairs[0][0]:.2f}, new/new {new_pairs[0][0]:.2f}, edge {edge:.2f} mm')
    print(f'Original lid K901 {lid["K901"]:.2f}, K1001 {lid["K1001"]:.2f} mm')
    tracks = list(rf_tracks(screen))
    for net in sorted({n for n, _ in tracks}):
        d, ref = min((fit.gap(b, ob), r) for r, b in new.items() for n, ob in tracks if net == n)
        print(f'{net} segment box to {ref}: {d:.2f} mm')
    Path(__file__).with_name('relay-fit.svg').write_text(drawing(screen), encoding='utf-8')

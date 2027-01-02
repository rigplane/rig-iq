#!/usr/bin/env python3
"""Dimensioned panel envelopes [EST]. No fabrication or electrical output."""
from dataclasses import dataclass
from functools import lru_cache
from html import escape
from pathlib import Path

import check_fit as fit

HERE = Path(__file__).resolve().parent
RAIL, SLOT, TAB = 6, 2, 4
# Half width and on-board depth of a rotated reference edge launch, rounded up.
LAUNCH = (4, 6)
# Reserve an extra router radius along each end of a tab, 1 mm onto the PCB.
CUT = (TAB + SLOT, 2)
SHORT, LONG = 26, 42
MAX_SIDE = 100  # mm, complete panel including handling features


def fits_limit(width, height):
    return 0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE


@lru_cache(maxsize=2)
def board(path):
    return fit.pcb.load(path)


@dataclass(frozen=True)
class Panel:
    source: Path
    coupon: int = SHORT

    @property
    def size(self):
        a, b, c, d = board(self.source)['outline']
        return c-a, d-b

    @property
    def height(self):
        return self.size[1] + self.coupon + 2*RAIL + 3*SLOT

    @property
    def within_limit(self):
        return fits_limit(self.size[0], self.height)

    @property
    def separate_main(self):
        """Main PCB alone with the same rails and a slot at each end."""
        width, height = self.size
        return width, height + 2*(RAIL + SLOT)

    @property
    def lanes(self):
        w = self.size[0]
        pitch = 17 if self.source == fit.PCB else 20
        return tuple(w/2 + pitch*k for k in (-1.5, -.5, .5, 1.5))

    @property
    def tabs(self):
        if self.source == fit.PCB:
            return (7, 40, 73), (5, 31, 61, 76.7)
        return (10, 50, 90), (10, 40, 70, 95)

    def clearance(self):
        """Main tab-to-courtyard and fixture tab-to-launch distances in mm."""
        b = board(self.source)
        x0, y0, _, y1 = b['outline']
        parts = {f['ref']: f for f in b['footprints']}
        top, bottom = self.tabs
        main = min((*fit.nearest(fit.rectangle(x0+x, y, *CUT), parts), x)
                   for y, xs in ((y0, top), (y1, bottom)) for x in xs)
        launch = min(abs(x-t) for x in self.lanes for t in top) - CUT[0]/2 - LAUNCH[0]
        return main, launch

    def fiducials(self):
        w = self.size[0]
        return (12, 3.85), (w-12, 3.85), (12, self.height-3.85)


def drawing():
    """Same scale for the target and excluded comparison. Components shown are selected envelopes."""
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 218 218" width="1308" height="1308">',
           '<title>rig-iq HF switch and a detachable four-path RF fixture</title>',
           '<desc>The larger panel exceeds the 100 mm limit. Its board includes a routed relay. '
           'The smaller uses a proposed relay position on an earlier outline.</desc>']
    dark, sub, teal = '#102e40', '#426175', '#087669'
    pale, rail, brass = '#d6eee7', '#c0cdd8', '#ad691c'

    def rect(x, y, w, h, color):
        svg.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{color}"/>')

    def dot(x, y, radius, color):
        svg.append(f'<circle cx="{x:g}" cy="{y:g}" r="{radius:g}" fill="{color}"/>')

    def label(x, y, s, size=2.6, color=dark, bold=False, anchor='start'):
        svg.append(f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size:g}" '
                   f'font-weight="{700 if bold else 400}" text-anchor="{anchor}" '
                   f'font-family="Arial, sans-serif">{escape(s)}</text>')

    rect(0, 0, 218, 218, '#f6f8fa')
    label(10, 10, 'rig-iq   /   HF switch + RF3 test fixture', 5.7, dark, True)
    label(208, 9.5, 'ENVELOPE STUDY   /   [EST]   /   mm', 2.7, sub, True, 'end')
    label(10, 16, 'Identical scale    ·    shaded shapes mark selected courtyards only    ·    no fabrication data', 2.9, sub)
    for left, path in ((10, fit.PCB), (108, fit.DONOR)):
        compact = path == fit.PCB
        p = Panel(path)
        w, h = p.size
        title = 'RC1 target' if p.within_limit else 'Over limit · reference only'
        label(left, 25, f'{title}    /    {w:g} × {p.height:g}', 3.9, dark if p.within_limit else '#9c4212', True)
        svg.append(f'<g transform="translate({left} 29)">')
        for y in (0, p.height-RAIL):
            rect(0, y, w, RAIL, rail)
            for x in (4, w-4):
                dot(x, y+RAIL/2, 1, '#ffffff')
        for x, y in p.fiducials():
            dot(x, y, 1, '#ffffff')
            dot(x, y, .5, dark)
        top, bottom = p.tabs
        cy = RAIL+SLOT
        my = cy+p.coupon+SLOT
        for y, xs in ((RAIL, top), (my-SLOT, top), (my+h, bottom)):
            for x in xs:
                rect(x-TAB/2, y, TAB, SLOT, brass)
        rect(0, cy, w, p.coupon, pale)
        for x, name, value in zip(p.lanes, 'ABCD', ['THRU', 'BAT15', '1.5 Ω', '0 Ω']):
            for y in (cy, cy+p.coupon-LAUNCH[1]):
                rect(x-LAUNCH[0], y, 2*LAUNCH[0], LAUNCH[1], teal)
            label(x, cy+12, name, 4, teal, True, 'middle')
            label(x, cy+16.5, value, 2.5, dark, True, 'middle')
        rect(0, my, w, h, dark)
        b = board(path)
        ox, oy = b['outline'][:2]
        for f in b['footprints']:
            ref = f['ref']
            if not f['courtyard'] or not ref.startswith(('J', 'H', 'TH', 'T1', 'T2', 'T3', 'K')):
                continue
            x1, y1, x2, y2 = f['courtyard']
            if ref.startswith('J') and x1 >= ox and x2 <= ox+w and y2 <= oy+h:
                continue
            a, z = max(x1-ox, 0), min(x2-ox, w)
            color = '#799bae' if ref.startswith('J') else '#345467'
            rect(a, my+y1-oy, z-a, y2-y1, '#f0b759' if ref == 'K1001' else color)
        if compact:
            rect(67-4.65, my+30-5.25, 9.30, 10.50, '#f0b759')
            label(67, my+31, 'K*', 2.9, dark, True, 'middle')
            label(28, my+33, '80 × 56', 4.6, '#ffffff', True)
            label(28, my+39, 'Rev 0.6 outline', 3, '#d4e4ee')
        else:
            label(15, my+58.9, 'K', 2.9, dark, True, 'middle')
            label(50, my+42, '100 × 100', 4.8, '#ffffff', True, 'middle')
            label(50, my+49, 'Rev 0.7 layout', 3, '#d4e4ee', False, 'middle')
        svg.append('</g>')
    label(10, 138, 'K*   /   Relay space only', 3.5, dark, True)
    label(10, 143, 'Move K1001 and its driver to the compact board.', 2.8, sub)
    label(10, 151, 'K   /   Existing relay · reference only', 3.5, dark, True)
    label(10, 156, 'The larger panel exceeds the 100 × 100 mm limit.', 2.8, sub)
    label(10, 164, 'Main board alone   /   80 × 72 mm with rails', 3.5, dark, True)
    label(10, 169, 'Separate fixture option   /   80 × 26 mm or 80 × 42 mm', 2.8, sub)
    rect(10, 179, 198, .3, '#b9ccd3')
    for x, first, second in ((10, 'A   /   Through', 'Low-level reference'),
                             (60, 'B   /   Control', '4 × BAT15 + link'),
                             (110, 'C   /   Split', '3 × BAT54S + 120 nH + 1.5 Ω'),
                             (166, 'D   /   Split', '3 × BAT54S + 120 nH + 0 Ω')):
        label(x, 186, first, 3.1, teal, True)
        label(x, 192, second, 2.7, sub)
    label(10, 204, 'TOP VIEW    /    Detach the fixture as one piece. Fit edge launches after trimming the tabs.', 2.9, sub, True)
    label(10, 210, 'Use a terminated test setup. The through path has no limiter. Panel and protection qualification remain open.', 2.7, sub)
    svg.append('</svg>')
    return '\n'.join(svg) + '\n'


if __name__ == '__main__':
    for src in (fit.PCB, fit.DONOR):
        for depth in (SHORT, LONG):
            panel = Panel(src, depth)
            (distance, part, at), margin = panel.clearance()
            status = "IN LIMIT" if panel.within_limit else "EXCLUDED"
            print(f'{status} {src.stem} {panel.size[0]:g} x {panel.height:g} mm '
                  f'nearest {part} at tab x={at:g}, gap {distance:.2f} mm, '
                  f'fixture gap {margin:.2f} mm, central depth {depth-2*LAUNCH[1]} mm')
    (HERE / 'panel.svg').write_text(drawing(), encoding='utf-8')

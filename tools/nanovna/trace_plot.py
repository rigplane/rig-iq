"""Offline SVG preview of a forward NanoVNA sweep, using linear frequency."""
import math


def draw(rows, diagnostic):
    width, height = 920, 460
    left, top, right, bottom = 72, 80, 892, 392
    lo, hi = rows[0][0],rows[-1][0]
    levels = [[20*math.log10(abs(z)) if z else None for z in tr]
              for tr in zip(*(r[1:] for r in rows))]
    valid = [v for trace in levels for v in trace if v is not None]
    low = 10*math.floor(min([-20]+valid)/10)
    high = 10*math.ceil(max([0]+valid)/10)
    dx = (right-left)/(hi-lo)
    dy = (bottom-top)/(high-low)
    status = "DIAGNOSTIC" if diagnostic else "COMPLEX MEAN"
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">',
           '<title>NanoVNA forward sweep, magnitude in dB</title>',
           '<rect width="100%" height="100%" fill="#f9fbfa"/>',
           '<g font-family="Helvetica,Arial,sans-serif" fill="#193940" font-size="13">',
           f'<text x="{left}" y="34" font-size="21" font-weight="700">NanoVNA  /  Magnitude</text>',
           f'<text x="{right}" y="34" text-anchor="end">{status}  /  {len(rows)} points</text>',
           '<text x="28" y="64">dB</text>',
           f'<text x="{(left+right)/2}" y="447" text-anchor="middle">Frequency (MHz)</text>']
    step=10*math.ceil((high-low)/100)
    for d in range(high,low-1,-step):
        y=top+(high-d)*dy
        svg += [f'<path d="M{left} {y:.2f} H{right}" stroke="#cededc"/>',
                f'<text x="{left-10}" y="{y+4:.2f}" text-anchor="end">{d}</text>']
    for i in range(6):
        f=lo+(hi-lo)*i/5
        x=left+(f-lo)*dx
        svg += [f'<path d="M{x:.2f} {top} V{bottom}" stroke="#e0ebe8"/>',
                f'<text x="{x:.2f}" y="{bottom+22}" text-anchor="middle">{f/1e6:.7g}</text>']
    for j,(values,color,name) in enumerate(zip(levels,("#1767a2","#b84712"),("S11","S21"))):
        svg.append(f'<text x="{left+60*j}" y="65" fill="{color}" font-weight="700">{name}</text>')
        line=[]
        op="M"
        for row,value in zip(rows,values):
            if value is None:
                op="M"
                continue
            line.append(f"{op}{left+(row[0]-lo)*dx:.3f} {top+(high-value)*dy:.3f}")
            op="L"
        if line:
            svg.append(f'<path d="{" ".join(line)}" fill="none" stroke="{color}" stroke-width="2"/>')
    return "\n".join(svg+["</g></svg>"])

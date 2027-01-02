"""Offline RF3 comparison. 50 ohm reference planes, available power in dBm.
See LIMITER.md for sources, assumptions and limits. No hardware I/O.
Run with Python 3, NumPy and ngspice. All ngspice traces are temporary.
"""
import csv
import math
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

OUT = Path(__file__).parent
# family: IS, N, RS, CJ0 (pF), VJ, M, package L per arm (nH).
# RF15 reproduces the legacy and high-VF fits from ../vu/skyworks.
# S54 and P40 are approximate curve fits, not vendor SPICE cards.
FITS = {
    "RF15": ((2.4e-7, 1.05, 3.5, .25, .35, .40, 1.8),
             (8.6e-9, 1.05, 5.5, .25, .35, .40, 1.8)),
    "S54": ((3.0e-7, 1.10, 2.45, 9, .38, .50, 1.5),
            (4.0e-8, 1.10, 3.80, 9, .38, .50, 1.5)),
    "P40": ((2.3e-7, 1.10, .28, 46, .38, .50, 1.5),
            (1.5e-8, 1.10, .30, 46, .38, .50, 1.5)),
}
# Input L, shunt 1, mid resistance including ESR, shunt 2, output L, optional mid L
# in nH and ohms. Each entry in a shunt denotes one antiparallel pair.
A, B, C = ("RF15",), ("S54",), ("P40",)
DESIGNS = {
    "ref2": (0, A*2, 0, (), 0),
    "ref6": (0, A*6, 0, (), 0),
    "s2": (0, B*2, 0, (), 0),
    "s3": (0, B*3, 0, (), 0),
    "s4": (0, B*4, 0, (), 0),
    "s3t68": (68, B*3, 0, (), 68),
    "s4t82": (82, B*4, 0, (), 82),
    "hybrid": (0, B*2, 4.7, A*2, 0),
    "p1": (0, C, 0, (), 0),
    "p1t120": (120, C, 0, (), 120),
    "split120": (0, B*2, 1.0, B, 0, 120),
    "split120r": (0, B*2, 2.5, B, 0, 120),
    "trim": (39, B*2, 2.5, B, 0, 100),
    "hybrid47": (47, B*2, 2.2, A, 47),
}
FREQ = (1.8, 3.5, 7, 10, 14, 18, 21, 24.9, 28, 50, 54)
CORNERS = ("nom", "high", "mixed", "cplus", "mismatch", "backhigh")
FINALISTS = ("split120", "split120r", "trim", "hybrid47")
EXTRA = ("hot", "cold", "lmin", "lmax", "cmin", "esrlo", "esrhi")

# Extra combinations for split120r only. L and ESR are independent screens.
# Each tuple is (ambient C, L scale, effective series ohms including resistor,
# capacitance scale, curve). Common-resistance model, no magnetic nonlinearity.
STACK = {
    "cold_stiff": (-20, .9, 1.685, 1., "high"),
    "cold_spread": (-20, .9, 1.685, 1., "mixed"),
    "cold_c": (-20, 1.1, 1.685, 2., "high"),
    "hot_c": (60, 1.1, 4.3, 2., "nom"),
    "hot_spread": (60, 1.1, 4.3, 1., "mixed"),
    "low_L": (25, .9, 1.685, .75, "nom"),
    "high_L": (25, 1.1, 4.3, 1., "nom"),
}


def resistance(corner, base, series):
    if corner in STACK:
        return STACK[corner][2]
    if series:
        return base + {"esrlo": -.65, "esrhi": 1.}.get(corner, 0.)
    return base


def build(name, corner, load=50):
    left, first, r, second, right, *series = DESIGNS[name]
    parts = ["* RF3 " + name, "Rs src port 50"]
    if not name.startswith("ref"):
        temp = {"hot": 60, "cold": -20}.get(corner, 25)
        if corner in STACK:
            temp = STACK[corner][0]
        parts += [f".temp {temp}", ".options tnom=25"]
    lscale = {"lmin": .95, "lmax": 1.05}.get(corner, 1.)
    r = resistance(corner, r, series)
    cscale = 1.
    if corner in STACK:
        if name != "split120r":
            raise ValueError("combined tolerances only apply to split120r")
        _, lscale, _, cscale, corner = STACK[corner]
    probes = []
    node = "port"
    for tag, val, bank in (("a", left, first), ("b", r, second), ("c", right, ())):
        if val:
            if tag == "b":
                if series:
                    parts.append(f"Lmid {node} mid {series[0]*lscale}n")
                    node = "mid"
                parts.append(f"Rb {node} b {val}")
            else:
                # Lumped series loss sensitivity, including AC loss.
                parts.extend([f"L{tag} {node} x{tag} {val*lscale}n", f"R{tag} x{tag} {tag} 0.45"])
            node = tag
        if not bank:
            continue
        parts.append(f"Lg{tag} g{tag} 0 {0.3/len(bank)}n")
        for i, family in enumerate(bank):
            code = f"{tag}{i}"
            worst = corner == "high" or (corner == "mixed" and i != 0)
            if corner == "mismatch":
                worst = tag == "a" and bool(second)
            if corner == "backhigh":
                worst = tag == "b"
            sat, n, rs, cj, vj, m, lead = FITS[family][int(worst)]
            cj *= cscale
            if corner == "cplus":
                cj *= 1.5
            if corner == "cmin":
                cj *= .75
            parts.append(f".model d{code} D(IS={sat} N={n} RS={rs} CJO={cj}p VJ={vj} M={m} EG=.69 XTI=2)")
            for polarity in ("p", "m"):
                branch = code + polarity
                link = f"{branch} g{tag}" if polarity == "p" else f"g{tag} {branch}"
                parts.extend([f"L{branch} {node} {branch} {lead}n", f"D{branch} {link} d{code}"])
                if family == "RF15":
                    parts.append(f"C{branch} {link} .05p")
            probes.append(f"v({node},g{tag}) i(L{code}p) i(L{code}m)")
    parts += [f"Rl {node} 0 {load}", ".options reltol=1e-5 abstol=1e-12 vntol=1e-9 itl4=120"]
    return parts, node, probes


def spice(lines, analysis, signals):
    net = "\n".join(lines + [".control", "set noaskquit", "set numdgt=13",
                             analysis, "wrdata trace " + signals, "quit", ".endc", ".end", ""])
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "case.cir").write_text(net)
        p = subprocess.run(["ngspice", "-b", "case.cir"], cwd=tmp, capture_output=True,
                           text=True, timeout=75)
        if p.returncode or not (path / "trace").exists() or "aborted" in p.stderr.lower():
            raise RuntimeError((p.stdout + p.stderr)[-900:])
        data = np.loadtxt(path / "trace")
    if not np.isfinite(data).all():
        raise ValueError("non-finite ngspice output")
    return data


def ac(name, corner):
    lines, end, _ = build(name, corner)
    data = spice(lines + ["Vs src 0 DC 0 AC 1"], "ac lin 523 1.8meg 54meg", f"v(port) v({end})")
    np.testing.assert_allclose(data[:, 0], np.linspace(1.8e6, 54e6, 523))
    gamma = 2 * (data[:, 1] + 1j * data[:, 2]) - 1
    transfer = 2 * (data[:, 4] + 1j * data[:, 5])
    return dict(loss_dB=-20*np.log10(np.abs(transfer).min()), return_dB=-20*np.log10(np.abs(gamma).max()))


def source_peak(dbm):
    return 2 * math.sqrt(100 * 10**((dbm - 30) / 10))


def cw(name, corner, mhz, dbm, load=50, steps=192):
    lines, end, probes = build(name, corner, load)
    period = 1e-6 / mhz
    lines.append(f"Vs src 0 SIN(0 {source_peak(dbm)} {mhz*1e6})")
    dt = period / steps
    raw = spice(lines, f"tran {dt} {period*22} 0 {dt}",
                " ".join([f"v(port) v({end}) i(Vs)"] + probes))
    t = np.arange(14*steps*2, 22*steps*2) * dt/2
    if raw[-1, 0] < t[-1]:
        raise ValueError("incomplete transient")
    vi, vo, isrc, *legs = [np.interp(t, raw[:, 0], y) for y in raw[:, 1::2].T]
    v, ia, ib = np.array(legs).reshape(-1, 3, len(t)).transpose(1, 0, 2)
    total = (ia + ib).sum(axis=0)
    np.testing.assert_allclose(-isrc - vo/load, total, atol=2e-7)
    pairs = np.mean(v * (ia+ib), axis=1)
    left, first, r, second, right, *series = DESIGNS[name]
    r = resistance(corner, r, series)
    passive = np.zeros_like(t)
    imid = np.zeros_like(t)
    if left:
        passive += .45 * isrc**2
    if right:
        passive += .45 * (vo/load)**2
    if r:
        imid = -isrc - (ia+ib)[:len(first)].sum(axis=0)
        passive += r * imid**2
    error = np.mean(-vi*isrc - vo**2/load - passive) - pairs.sum()
    if abs(error) > 1e-4:
        raise ValueError(f"power balance error {name} {mhz} {error}")
    n = len(first)
    return dict(design=name, case=corner, MHz=mhz, input_dBm=dbm, load_ohm=load,
                output_dBm=10*np.log10(np.mean(vo**2)*1000/load),
                peak_V=np.max(np.abs(vo)), first_peak_mA=1000*np.abs([ia[:n], ib[:n]]).max(),
                last_peak_mA=1000*np.abs([ia[n:], ib[n:]]).max() if second else 0.,
                pair_mW=1000*pairs.max(), series_mW=1000*passive.mean(),
                mid_peak_mA=1000*np.abs(imid).max(), mid_rms_mA=1000*np.sqrt(np.mean(imid**2)),
                leg_mW=1000*np.mean([v*ia, v*ib], axis=2).max(),
                imbalance_uW=abs(error)*1e6)


def point(args):
    return cw(*args)


def save(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({key: round(float(val), 5) if isinstance(val, (float, np.floating)) else val
                        for key, val in row.items()})


def extra():
    with ProcessPoolExecutor(3) as pool:
        jobs = [("split120r", c, f, p) for c in STACK for f in FREQ for p in (24, 30, 31)]
        rows = list(pool.map(point, jobs))
        rx = {c: ac("split120r", c) for c in STACK}
        save(OUT / "limiter_stack.csv", [dict(row, **rx[row["case"]]) for row in rows])


def main():
    with ProcessPoolExecutor(3) as pool:
        dc = [(d, c) for d in DESIGNS for c in CORNERS
              if DESIGNS[d][3] or c not in ("mismatch", "backhigh")]
        dc.extend((d, c) for d in FINALISTS for c in EXTRA)
        jobs = [(d, c, f, p) for d, c in dc for f in FREQ for p in (24, 30)]
        jobs += [(d, c, f, 30, z) for d in FINALISTS for c in ("nom", "high", "mixed", "cplus")
                 for f in FREQ for z in (25, 100)]
        rows = list(pool.map(point, jobs))
        save(OUT / "limiter_cw.csv", rows)
        save(OUT / "limiter_rx.csv", [dict(design=d, case=c, **ac(d, c)) for d, c in dc])


if __name__ == "__main__":
    main()
    extra()

"""Coherent two-tone sensitivity check at the RF3 input, 50 ohm ports."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.interpolate import CubicSpline

from limiter import OUT, FINALISTS, build, save, source_peak, spice


def measure(args):
    name, case, mhz, dbm, density = args
    lines, end, _ = build(name, case)
    v = source_peak(dbm)
    f = mhz * 1e6
    df = 500e3
    dt = 1 / (density * (f + df))
    lines.pop()  # Replace the transient options with the IM3 tolerances.
    lines.extend([f"V1 src drive SIN(0 {v} {f})", f"V2 drive 0 SIN(0 {v} {f+df})",
                  ".options reltol=1e-7 vntol=1e-11 abstol=1e-14 gmin=1e-14 chgtol=1e-17 itl4=200 trtol=3 method=gear"])
    raw = spice(lines, f"tran {dt} {1.5/df} 0 {dt}", f"v({end})")
    t = (0.5 + np.arange(32768)/32768) / df
    if raw[-1, 0] < t[-1]:
        raise ValueError("incomplete two-tone analysis")
    times, pos = np.unique(raw[:, 0], return_index=True)
    y = CubicSpline(times, raw[pos, 1])(t)
    power = (2/len(y))**2 * np.abs(np.fft.rfft(y))**2 / 100
    k = round(f / df)
    wanted = power[k:k+2].min()
    im3 = max(power[k-1], power[k+2])
    return dict(design=name, case=case, first_MHz=mhz, per_tone_dBm=dbm, density=density,
                wanted_dBm=10*np.log10(wanted*1000), worst_IM3_dBc=10*np.log10(im3/wanted),
                worst_IM3_dBm=10*np.log10(im3*1000))


if __name__ == "__main__":
    jobs = [(d, c, f, p, k) for d in ("ref2", "ref6", "s3", *FINALISTS)
            for c in ("nom", "cplus") for f in (14, 50) for p in (-40, -20) for k in (64, 128)]
    with ProcessPoolExecutor(2) as pool:
        save(OUT / "limiter_im3.csv", list(pool.map(measure, jobs)))

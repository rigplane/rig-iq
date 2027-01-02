"""Transient sensitivity at the RF3 fixture only. No claim about the SDR jack."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from limiter import OUT, build, save, source_peak, spice


def edge(job):
    design, corner, mhz, rise_ns, phase, load = job
    parts, end, probes = build(design, corner, load)
    # Ramp modulates the open-circuit RF voltage. Start the sine and the
    # ramp together after 10 ns. 90 degrees starts on a carrier crest.
    rise = rise_ns * 1e-9
    freq = mhz * 1e6
    wait = 1e-8
    stop = wait + rise + 1.1e-6
    parts.extend([f"Vrf carrier 0 SIN(0 {source_peak(30)} {freq} {wait} 0 {phase})",
                  f"Vgate env 0 PWL(0 0 {wait} 0 {wait+rise} 1)",
                  "Bdrive src 0 V=v(carrier)*v(env)"])
    raw = spice(parts, f"tran 0.1n {stop} 0 0.1n",
                " ".join([f"v(port) v({end})", *probes]))
    if raw[-1, 0] < stop * .999999:
        raise ValueError("incomplete RF start")
    t, _, vo, *branches = [raw[:, 0], *raw[:, 1::2].T]
    v, ia, ib = np.array(branches).reshape(-1, 3, len(t)).transpose(1, 0, 2)
    pos = np.abs(vo).argmax()
    # Integral of v^2/R at the model load during the first 1 us only.
    y = np.interp(wait + np.linspace(0, 1e-6, 10001), t, vo)
    energy = np.trapezoid(y**2 / load, dx=1e-10)
    return dict(design=design, case=corner, MHz=mhz, rise_ns=rise_ns,
                phase_deg=phase, load_ohm=load, peak_V=abs(vo[pos]),
                peak_at_ns=(t[pos]-wait)*1e9, first_us_nJ=energy*1e9,
                lead_peak_mA=np.max(np.abs([ia, ib]))*1000)


if __name__ == "__main__":
    jobs = [(d, c, f, rise, phase, load)
            for d, c in (("ref2", "nom"), ("split120r", "nom"),
                         ("split120r", "cold_stiff"), ("split120r", "hot_spread"))
            for f in (1.8, 14, 54) for rise in (10, 100, 1000)
            for phase in (0, 90) for load in (25, 50, 100, 1_000_000)]
    with ProcessPoolExecutor(3) as pool:
        save(OUT / "limiter_edge.csv", list(pool.map(edge, jobs)))

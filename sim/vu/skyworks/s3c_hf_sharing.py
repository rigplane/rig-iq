"""HF stress screen at the clamp, with explicit probes on every BAT15 leg.

The mixed case is a sensitivity study, not a production distribution.
Local 50 ohm source and load, no relay. Same stimulus
as clamp.large(). Port levels exclude the downstream switch and receiver.
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import root

import models
from clamp import net_clamp
from s3b_bat15_maxvf import register_high_vf


# Retain the original two models at ngspice defaults for direct comparison.
# The additional fits pair the min, typical or max VF values at 25 C in
# Infineon BAT15-03W v1.0, table 3. Endpoints need not occur on one die.
VF_V = {"lo25": (0.16, 0.25), "typ25": (0.25, 0.35), "hi25": (0.32, 0.41)}
CASES = ("nominal", "high", "mixed", *VF_V, "spread25")


def register_models():
    register_high_vf()
    current = np.array([1e-3, 10e-3])
    nvt = models.CHIP["BAT15"]["N"] * 8.617333262e-5 * 298.15
    for name, target in VF_V.items():
        def residual(params):
            log_is, rs = params
            return nvt * np.log1p(current / np.exp(log_is)) + current * rs - target

        fit = root(residual, [np.log(1e-7), 3.5])
        np.testing.assert_allclose(residual(fit.x), 0, atol=1e-8)
        models.CHIP[name] = dict(models.CHIP["BAT15"], IS=np.exp(fit.x[0]), RS=fit.x[1])


def circuit(n, corner):
    if corner in VF_V or corner == "spread25":
        types = ["lo25"] + ["hi25"] * (n - 1) if corner == "spread25" else [corner] * n
        extra = ".temp 25\n.options tnom=25\n"
        extra += "".join(models.model_card(name, name) + "\n" for name in VF_V)
    else:
        count = {"nominal": n, "mixed": 1, "high": 0}[corner]
        types = ["DCL"] * count + ["DHI"] * (n - count)
        extra = models.model_card("BAT15max", "DHI") + "\n"
    return net_clamp("BAT15", "BAT15", n, pair_models=types, extra=extra)


def rx_loss(n, corner, frequencies):
    tag = f"ac_hf_{n}_{corner}"
    out = Path(models.WORK) / (tag + ".txt")
    net = f"""* RX loss {tag}
{circuit(n, corner)}
Vs src 0 DC 0 AC 1
Rs src n 50
Rl n 0 50
.control
set noaskquit
ac lin 523 1.8e6 54e6
wrdata {out} v(n)
quit
.endc
.end"""
    out.unlink(missing_ok=True)
    models.run_ngspice(net, tag)
    f, re, im = np.loadtxt(out).T
    np.testing.assert_allclose(f, np.linspace(1.8e6, 54e6, 523))
    loss = -20 * np.log10(2 * np.hypot(re, im))
    return np.interp(np.array(frequencies) * 1e6, f, loss)


def sample(job):
    n, corner, mhz, dbm, loss = job
    tag = f"hf_{n}_{corner}_{mhz}_{dbm}"
    out = Path(models.WORK) / (tag + ".txt")
    period = 1e-6 / mhz
    emf = 2 * np.sqrt(100 * 10 ** ((dbm - 30) / 10))
    network = circuit(n, corner)
    probes = " ".join(f"i(Lca{k}) i(Lcb{k})" for k in range(n))
    net = f"""* HF stress {tag}
{network}
Vs src 0 SIN(0 {emf:.9g} {mhz * 1e6:.9g})
Rs src n 50
Rl n 0 50
.options reltol=1e-5 abstol=1e-12 vntol=1e-9 gmin=1e-14 itl4=100
.tran {period / 240:.10g} {40 * period:.10g} 0 {period / 240:.10g}
.control
set noaskquit
run
wrdata {out} v(n) i(Vs) i(Lg) v(g) {probes}
quit
.endc
.end"""
    out.unlink(missing_ok=True)
    models.run_ngspice(net, tag)
    raw = np.loadtxt(out)
    t = np.arange(28 * 400, 40 * 400) * (period / 400)
    if raw[-1, 0] < t[-1] or not np.isfinite(raw).all():
        raise ValueError(f"Incomplete transient: {tag}")
    v, source, ground, vg, *branches = [np.interp(t, raw[:, 0], a) for a in raw[:, 1::2].T]
    currents = np.array(branches).reshape(n, 2, -1)
    pair = currents.sum(axis=1)
    np.testing.assert_allclose(pair.sum(axis=0), ground, atol=1e-7)
    np.testing.assert_allclose(-source - v / 50, ground, atol=1e-7)
    # Exclude the shared return inductor from individual package powers.
    packages = np.mean((v - vg) * currents, axis=2)
    losses = packages.sum(axis=1)
    np.testing.assert_allclose(losses.sum(), np.mean((v - vg) * (-source - v / 50)), atol=1e-7)
    np.testing.assert_allclose(losses.sum(), np.mean(v * (-source - v / 50)), atol=1e-5)
    # Lcb is oriented against forward conduction. Lead currents include C.
    currents[:, 1] *= -1
    return dict(pairs=n, model=corner, f_MHz=mhz, available_dBm=dbm,
                load_dBm=10 * np.log10(np.mean(v * v) / 50 * 1000),
                peak_V=np.max(np.abs(v)), max_leg_peak_mA=1000 * np.max(np.abs(currents)),
                max_leg_avg_pos_mA=1000 * np.maximum(currents, 0).mean(axis=2).max(),
                max_package_mW=1000 * packages.max(), max_pair_mW=1000 * losses.max(),
                bank_mW=1000 * losses.sum(), RX_loss_dB=loss)


def main():
    register_models()
    freqs = (1.8, 7, 14, 28, 50, 54)
    jobs = []
    for n in (2, 3, 4, 5, 6):
        for corner in CASES:
            for mhz, loss in zip(freqs, rx_loss(n, corner, freqs)):
                jobs.extend((n, corner, mhz, dbm, loss) for dbm in (24, 24.5, 29, 30))
    with ProcessPoolExecutor(3, initializer=register_models) as pool:
        rows = list(pool.map(sample, jobs))
    with open("data/s3c_hf_sharing.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(float(v), 4) if isinstance(v, (float, np.floating)) else v
                             for k, v in row.items()})


if __name__ == "__main__":
    main()

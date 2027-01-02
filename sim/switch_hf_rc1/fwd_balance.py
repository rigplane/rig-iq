#!/usr/bin/env python3
"""RC1-D FWD termination study. Python standard library, no hardware I/O.

Run python3 -B fwd_balance.py for a design table. Add --csv for all mixes.
Topology from sim/switch_hf_rc1/coupled.py, nominal and stressed detector
parameters from detector_sweep.py. This is a linear model at 25 C. It
cannot determine detector trip, distortion, transient power or core heating.

Ports are 50 ohms. Let X=TAP_RAW, R=RADIO, A=ANT and F=FWD. The ideal
transformer relations A=R+k1*X and F=X-k2*R reduce the nodal system to
  [ 2G+k2^2*Yf, k1*G-k2*Yf ] [R]   [G*(Va+Vr)]
  [ k1*G-k2*Yf, Yx+k1^2*G+Yf ] [X] = [G*k1*Va]
where G=1/50, Yf includes the detector, Yx includes the receive path, and
Va and Vr are the Thevenin sources. X(B)/X(A) cancels Yx and the determinant.
For sensitivity only, perturb the effective complex ratio in this quotient.
No physical delay, loss, dispersion or layout is inferred from that proxy.
"""
import argparse
import cmath
import csv
import itertools
import math
import sys
from functools import lru_cache
from typing import NamedTuple

FREQUENCIES = tuple(i / 10 for i in range(18, 541))
K2 = 0.1
G = 1 / 50


def db(v):
    return 20 * math.log10(abs(v)) if v else -math.inf


def parallel(parts):
    if len(parts) != 4 or not all(math.isfinite(x) and x > 0 for x in parts):
        raise ValueError("Four positive resistance values required")
    return 1 / math.fsum(1 / x for x in parts)


def diode(s, isat, ideality, cjo, rs):
    vt = 8.617333262e-5 * 298.15
    return 1 / (rs + 1 / (isat / (ideality * vt) + s * cjo + 1e-12))


@lru_cache(None)
def detector_admittance(mhz, stress=0):
    """Detector only. Three joint component sets at 25 C, no R301..304."""
    ic, ir, cc, cr, stray = {
        -1: (8, 1.4, 2, 3.25, 2),
        0: (3, 12, 1.8, 2.6, 1),
        1: (1, 38, 1.6, 2.3, 0.5),
    }[stress]
    s = 2j * math.pi * mhz * 1e6
    low, high = 1 - 0.01 * stress, 1 + 0.01 * stress
    clamp = diode(s, ic * 1e-9, 1.08, cc * 1e-12, 24)
    rect = diode(s, ir * 1e-9, 1.06, cr * 1e-12, 2.7)
    out = s * (106 - 5 * stress) * 1e-12 + 1 / (100e3 * low + 1 / (1 / (18e3 * high) + s * 5e-12))
    n = 1 / (2200 * high) + s * stray * 1e-12 + 2 * clamp + 1 / (1 / rect + 1 / out)
    return 1 / (820 * low + 1 / n)


@lru_cache(None)
def receive(mhz):
    """Return Yx and V(J1001)/V(TAP_RAW) for the RC1-D bypass in coupled.py."""
    s = 2j * math.pi * mhz * 1e6
    leg = s * 1.8e-9 + 1 / (diode(s, 2.4e-7, 1.05, 0.25e-12, 3.5) + s * 0.05e-12)
    bank = 1 / (s * 0.15e-9 + leg / 4)
    out = 50 + 1 / (s * 100e-9)
    fs = 1 / (1e-5 + bank + 1 / out)
    tap_bank = 1 / (s * 0.15e-9 + leg / 12)
    tap = 1 / (1e-5 + tap_bank + 1 / (2 + fs))
    mid = 1 / (1 / 390 + 1 / (8.2 + tap))
    yx = 1 / (8.2 + mid)
    gain = mid * yx * tap / (8.2 + tap) * fs / (2 + fs) * 50 / out
    return yx, gain


class Signals(NamedTuple):
    ant_sdr_db: float
    radio_sdr_db: float
    radio_fwd_db: float
    ant_fwd_db: float
    through_loss_db: float
    return_loss_db: float


def response(mhz, ohm, k1=0.1, stress=0):
    """Full matched small-signal network for a real turns ratio. FWD is loaded.

    Linear voltage ratios use a unit incident wave. No instrument is attached
    to FWD. Through and return results use the worse direction at each point.
    """
    yf = 1 / ohm + detector_admittance(mhz, stress)
    yx, gain = receive(mhz)
    a, b, d = 2 * G + K2**2 * yf, k1 * G - K2 * yf, yx + k1**2 * G + yf
    scale = 2 * G / (a * d - b**2)
    ra, xa = (d - b * k1) * scale, (a * k1 - b) * scale
    rr, xr = d * scale, -b * scale
    aa, ar = ra + k1 * xa, rr + k1 * xr
    return Signals(db(xa * gain), db(xr * gain), db(xr - K2 * rr), db(xa - K2 * ra),
                   -min(db(ra), db(ar)), -max(db(aa - 1), db(rr - 1)))


def leakage(y, r):
    """RADIO/ANT amplitude ratio at SDR. y=50*Yf and r=k1/k2."""
    return abs((y - r) / (r + y * (1 + K2**2 * r)))


class Worst(NamedTuple):
    db: float
    mhz: float
    bank_pct: float
    gain_db: float
    phase_deg: float
    stress: int


def worst(ohm, pct=1, gain_db=0.1, phase_deg=1, stresses=(0,)):
    """Sweep extrema of a rectangular small-signal sensitivity screen.

    All +/- resistor combinations lie between the parallel bank endpoints.
    For the stated ranges the mismatch is largest at a bank endpoint. We
    sample gain and phase endpoints. This is a corner study, not a guarantee
    between frequency samples or for unmodeled parameter combinations.
    """
    if not (math.isfinite(ohm) and ohm > 0 and 0 <= pct < 100
            and 0 <= gain_db <= 2 and 0 <= phase_deg <= 15 and stresses):
        raise ValueError("Invalid sweep parameters")
    def edges(x):
        return (-x, x) if x else (0,)
    ratios = [(g, p, cmath.rect(10**(g / 20), math.radians(p)))
              for g in edges(gain_db) for p in edges(phase_deg)]
    largest = -1
    for stress, freq in itertools.product(stresses, FREQUENCIES):
        det = 50 * detector_admittance(freq, stress)
        for offset in edges(pct):
            y = det + 50 / (ohm * (1 + offset / 100))
            for g, p, ratio in ratios:
                residual = leakage(y, ratio)
                if residual > largest:
                    largest = residual
                    case = freq, offset, g, p, stress
    return Worst(-db(largest), *case)


def evaluate(parts):
    ohm = parallel(parts)
    nom = worst(ohm, 0, 0, 0)
    varied = worst(ohm)
    extended = worst(ohm, stresses=(-1, 0, 1))
    data = [response(f, ohm) for f in FREQUENCIES]
    return dict(parts_ohm="+".join(map(str, parts)), bank_ohm=ohm, nom_min_D_dB=nom.db,
                min_D_dB=varied.db, MHz=varied.mhz, bank_pct=varied.bank_pct,
                gain_dB=varied.gain_db, phase_deg=varied.phase_deg,
                extended_D_dB=extended.db, extended_MHz=extended.mhz, stress=extended.stress,
                extended_bank_pct=extended.bank_pct, extended_gain_dB=extended.gain_db,
                extended_phase_deg=extended.phase_deg,
                ANT_SDR_min_dB=min(row.ant_sdr_db for row in data),
                ANT_SDR_max_dB=max(row.ant_sdr_db for row in data),
                RADIO_FWD_min_dB=min(row.radio_fwd_db for row in data),
                RADIO_FWD_max_dB=max(row.radio_fwd_db for row in data),
                through_loss_max_dB=max(row.through_loss_db for row in data),
                return_loss_min_dB=min(row.return_loss_db for row in data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="All 35 combinations, ranked by minimum D")
    args = parser.parse_args()
    mixes = itertools.combinations_with_replacement((200, 205, 210, 215), 4)
    rows = sorted(map(evaluate, mixes), key=lambda r: -r['min_D_dB'])
    if args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 8) if isinstance(v, float) else v for k,v in row.items()})
        return
    print("[SIM] 523 points at 1.8-54 MHz, 25 C, matched ports. All levels in dB.")
    print("D: nominal, then bank +/-1%, ratio +/-0.1 dB and +/-1 deg, then detector sets too.")
    print("Ohms per part      Bank   Dnom   Dvar   Dext   ANT>SDR min/max   RADIO>FWD min/max")
    for row in rows:
        print("{parts_ohm:16} {bank_ohm:6.3f} {nom_min_D_dB:6.2f} {min_D_dB:6.2f} "
              "{extended_D_dB:6.2f} {ANT_SDR_min_dB:8.3f} {ANT_SDR_max_dB:7.3f} "
              "{RADIO_FWD_min_dB:9.3f} {RADIO_FWD_max_dB:7.3f}".format(**row))
    print("Absolute gains use nominal values only. FWD is loaded. No power or trip prediction.")


if __name__ == "__main__":
    main()

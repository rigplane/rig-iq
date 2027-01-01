#!/usr/bin/env python3
"""Outsourced HF tandem-pair tolerance budget and powered-board VNA screen."""
import argparse
import cmath
import csv
import json
import math
from pathlib import Path

STACKS = {"1+1": "single (ref)", "1+2": "T2 stacked x2", "2+2": "T1+T2 stacked x2"}
BASELINE = Path(__file__).resolve().parents[1] / "failsafe" / "sim3_results.json"
PAIR_FIELDS = ("mhz", "delta_gain_db", "delta_phase_deg",
               "gain_unc_db", "phase_unc_deg")
FIELDS = ("mhz", "ant_to_sdr_db", "radio_to_sdr_db", "through_db", "s11_db", "floor_db")


def imbalance(gain_db, phase_deg):
    """Reverse/forward amplitude for two contributions with complex ratio q."""
    q = cmath.rect(10 ** (gain_db / 20), math.radians(phase_deg))
    return abs(1 - q) / abs(1 + q)


def directivity(residual):
    return -20 * math.log10(residual) if residual else math.inf


def flux_t2_tesla(forward_w, swr, mhz, cores):
    """Worst local line voltage across the ten-turn voltage winding; sine wave."""
    gamma = (swr - 1) / (swr + 1)
    vpk = math.sqrt(2 * 50 * forward_w) * (1 + gamma)
    area = 12.9e-6  # effective area per ring in m², Fair-Rite 5943000301
    return vpk / (2 * math.pi * mhz * 1e6 * 10 * area * cores)


def report():
    reference = json.loads(BASELINE.read_text())
    spread = imbalance(0.15, 0.8)
    print("Assumed differential 0.15 dB and 0.8 deg: pair-only D = "
          f"{directivity(spread):.2f} dB")
    print("T1+T2  MHz   SPICE RX dB  nominal D dB  stressed D dB  T2 peak mT*")
    for name, key in STACKS.items():
        baseline = reference["ideal|" + key]
        for requested in (1.8, 14, 28, 54):
            nearest = min(baseline, key=lambda f: abs(float(f) - requested))
            mhz = float(nearest)
            row = baseline[nearest]
            nominal = "sym. null" if name != "1+2" else f"{row['dir_tap']:.2f}"
            leakage = 0 if name != "1+2" else 10 ** (-row["dir_tap"] / 20)
            # Unknown phase: budget the two normalized residuals coherently.
            stressed = directivity(leakage + spread)
            flux = flux_t2_tesla(100, 3, mhz, int(name[-1]))
            print(f"{name:5} {mhz:5.2f} {row['tap_rx']:12.2f} {nominal:>13}"
                  f" {stressed:14.2f} {1000 * flux:13.2f}")
    print("* 100 W forward, SWR 3, voltage antinode. Differential imbalance and")
    print("  calculated flux are estimates. No board leakage or core-loss fit.")


def screen(rows, stop_mhz=54, pair=False):
    """Check frequency coverage and either pair tolerance or powered-board limits."""
    if not rows:
        return ["empty sweep"]
    issues = []
    fields = PAIR_FIELDS if pair else FIELDS
    last = None
    for index, row in enumerate(rows, start=1):
        if len(row) != len(fields) or not all(math.isfinite(v) for v in row):
            return [f"row {index}: invalid numeric data"]
        mhz = row[0]
        if last is not None and not 0 < mhz - last <= 0.601:
            issues.append(f"row {index}: frequency order or gap")
        last = mhz
        if pair:
            _, gain, phase, gain_unc, phase_unc = row
            if not (0 < gain_unc <= 0.0375 and 0 < phase_unc <= 0.2):
                issues.append(f"{mhz:g} MHz: pair measurement uncertainty not qualified")
            if abs(gain) + gain_unc > 0.15 or abs(phase) + phase_unc > 0.8:
                issues.append(f"{mhz:g} MHz: differential gain or phase out of tolerance")
            continue
        _, wanted, reverse, through, s11, floor = row
        # "floor" bounds total additive complex measurement error, including
        # coherent leakage on both traces. Compare (a-e)/(b+e) >= 10^(30/20).
        # Normalize all amplitudes to the wanted trace to avoid subtracting dB.
        if floor < wanted and reverse < wanted:
            residual = 10 ** ((floor - wanted) / 20)
            reverse_ratio = 10 ** ((reverse - wanted) / 20)
            qualified = 1 - residual >= 10 ** (30 / 20) * (reverse_ratio + residual)
        else:
            qualified = False
        # Check absolute limits with the same worst-case additive error.
        # Reject out-of-range dB first to keep exponentiation bounded.
        if not (-23 <= wanted <= -19 and -0.20 <= through <= 0.05 and s11 <= -20
                and floor <= wanted - 40):
            issues.append(f"{mhz:g} MHz: out of bounds or inadequate floor")
            continue
        err = 10 ** (floor / 20)
        a, t, reflection = (10 ** (level / 20) for level in (wanted, through, s11))
        if not (10 ** (-23 / 20) + err <= a <= 10 ** (-19 / 20) - err and qualified):
            issues.append(f"{mhz:g} MHz: RX coupling or directivity")
        if not (10 ** (-0.20 / 20) + err <= t <= 10 ** (0.05 / 20) - err and reflection + err <= 0.1):
            issues.append(f"{mhz:g} MHz: through loss/gain or input match")
    if abs(rows[0][0] - 1.8) > 1e-4 or abs(rows[-1][0] - stop_mhz) > 1e-4:
        issues.append(f"missing 1.8 or {stop_mhz:g} MHz endpoint")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pair", type=Path, help="screen pair variation from fixture reference")
    mode.add_argument("--sweep", type=Path, help="screen powered-board sweep CSV")
    parser.add_argument("--stop-mhz", type=int, choices=(30, 54), default=54,
                        help="last required frequency for the supplied sweep")
    args = parser.parse_args()
    source_path = args.pair or args.sweep
    if not source_path:
        report()
        return 0
    try:
        with source_path.open(newline="") as source:
            reader = csv.reader(source)
            fields = PAIR_FIELDS if args.pair else FIELDS
            if tuple(next(reader, [])) != fields:
                raise ValueError("expected CSV header: " + ",".join(fields))
            rows = [tuple(map(float, row)) for row in reader]
        issues = screen(rows, args.stop_mhz, pair=bool(args.pair))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, str(error) + "\n")
    print("\n".join(issues) if issues else "PASS: small-signal sweep only")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())

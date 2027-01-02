#!/usr/bin/env python3
"""Convert three matched NanoVNA Touchstone v1 sweeps to tandem_pair.py CSV.

Only the standard library is needed. No device access or qualification.
See notes.md for port connections and the additive error bound.
"""
import argparse
import csv
import math
import re
from pathlib import Path

FIELDS = ("mhz", "ant_to_sdr_db", "radio_to_sdr_db", "through_db", "s11_db", "floor_db")
UNITS = {"HZ": 1e-6, "KHZ": 1e-3, "MHZ": 1.0, "GHZ": 1e3}
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


def number(token):
    if not NUMBER.fullmatch(token) or not math.isfinite(float(token)):
        raise ValueError(f"expected a finite number, got {token!r}")
    return float(token)


def level(fmt, first, second):
    if fmt == "DB":
        return first
    mag = first if fmt == "MA" else math.hypot(first, second)
    if not math.isfinite(mag) or mag <= 0:
        raise ValueError("S11 and S21 must have finite nonzero magnitude")
    return 20 * math.log10(mag)


def load_s2p(path):
    """Require explicit options. Parse complete pairs, including wrapped records."""
    path = Path(path)
    if path.suffix.lower() != ".s2p":
        raise ValueError(f"{path}: expected a .s2p file")
    options, pending, rows = None, [], []
    with path.open(encoding="utf-8-sig") as source:
        for line_no, line in enumerate(source, 1):
            line = line.partition("!")[0].strip()
            if not line:
                continue
            try:
                if line.startswith("#"):
                    parts = line[1:].upper().split()
                    if (options is not None or len(parts) != 5 or parts[0] not in UNITS
                            or parts[1] != "S" or parts[2] not in ("RI", "MA", "DB")
                            or parts[3] != "R" or number(parts[4]) != 50):
                        raise ValueError("require one '# <unit> S <RI|MA|DB> R 50' header")
                    options = parts[0], parts[2]
                    continue
                if options is None or line.startswith("["):
                    raise ValueError("expected Touchstone v1 with explicit options before data")
                unit, fmt = options
                values = [number(t) for t in line.split()]
                if (len(values) % 2 != (0 if pending else 1) or len(values) < 2
                        or len(pending) + len(values) > 9):
                    raise ValueError("expected frequency and four complete S-parameter pairs")
                pending.extend(values)
                if len(pending) < 9:
                    continue
                # Touchstone v1 two-port order is S11, S21, S12, S22.
                # NanoVNA reverse placeholders can be zero. Only use S11 and S21.
                if fmt == "MA" and min(pending[1::2]) < 0:
                    raise ValueError("negative MA magnitude")
                mhz = pending[0] * UNITS[unit]
                if not math.isfinite(mhz) or mhz <= 0 or (rows and mhz <= rows[-1][0]):
                    raise ValueError("frequencies must be finite, positive and increasing")
                rows.append((mhz, level(fmt, *pending[1:3]), level(fmt, *pending[3:5])))
                pending.clear()
            except ValueError as exc:
                raise ValueError(f"{path}:{line_no}: {exc}") from exc
    if pending or not rows:
        raise ValueError(f"{path}: empty or truncated sweep")
    return options, rows


def convert(ant, radio, through, error_db, stop_mhz=54):
    """Return signed log magnitudes on an identical grid, without interpolation."""
    if not math.isfinite(error_db) or error_db >= 0 or 10**(error_db / 20) == 0:
        raise ValueError("provide a finite negative --error-db bound in dB relative to excitation")
    if stop_mhz not in (30, 54):
        raise ValueError("stop frequency must be 30 or 54 MHz")
    paths = list(map(Path, (ant, radio, through)))
    if any(a.samefile(b) for i, a in enumerate(paths) for b in paths[:i]):
        raise ValueError("A, B and through must be different files")
    sweeps = [load_s2p(p) for p in paths]
    if len({opts for opts, _ in sweeps}) != 1:
        raise ValueError("use identical frequency units and data format for all exports")
    traces = [rows for _, rows in sweeps]
    if len({len(rows) for rows in traces}) != 1:
        raise ValueError("different point counts")
    if any(a == b for i, a in enumerate(traces) for b in traces[:i]):
        raise ValueError("duplicate S11/S21 sweep, check file assignments")
    result = []
    for i, (a, b, t) in enumerate(zip(*traces), 1):
        f = a[0]
        if f != b[0] or f != t[0]:
            raise ValueError(f"point {i}: different frequencies, export the same grid")
        if result and f - result[-1][0] > 0.601:
            raise ValueError(f"point {i}: gap exceeds 0.60 MHz plus 0.001 MHz tolerance")
        result.append((f, a[2], b[2], t[2], max(a[1], b[1], t[1]), error_db))
    if abs(result[0][0] - 1.8) > 1e-4 or abs(result[-1][0] - stop_mhz) > 1e-4:
        raise ValueError(f"expected a complete 1.8 to {stop_mhz} MHz sweep")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("ant", type=Path, help="A, ANT to SDR")
    parser.add_argument("radio", type=Path, help="B, RADIO to SDR")
    parser.add_argument("through", type=Path, help="through, ANT to RADIO")
    parser.add_argument("--error-db", required=True, type=float,
                        help="upper bound on total additive complex error for all traces, in dB")
    parser.add_argument("--stop-mhz", type=int, choices=(30, 54), default=54)
    parser.add_argument("-o", "--output", type=Path, required=True, help="new CSV file")
    args = parser.parse_args(argv)
    try:
        rows = convert(args.ant, args.radio, args.through, args.error_db, args.stop_mhz)
        if args.output.suffix.lower() != ".csv":
            raise ValueError("the output must be a new .csv file")
        with args.output.open("x", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(rows)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"Converted {len(rows)} points to {args.output}. Run tandem_pair.py --sweep separately.")


if __name__ == "__main__":
    main()

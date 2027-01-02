"""Synthetic sweeps only. No device, instrument trace or receiver required."""
import contextlib
import csv
import io
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import vna_import as vna


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.paths = [Path(tmp.name) / (n + ".s2p") for n in ("a", "b", "through")]
        self.out = Path(tmp.name) / "sweep.csv"
        self.export()

    def export(self, unit="MHZ", fmt="DB", stop=54):
        for path, reflection, transmission in zip(self.paths, (-31, -29, -32), (-21, -53, -0.16)):
            lines = ["! Synthetic sweep", f"# {unit.lower()} s {fmt.lower()} r 50.0 ! options"]
            def pair(db):
                value = 10**(db / 20)
                if fmt == "RI":
                    return f"{value * .6} {-value * .8}"
                return f"{value if fmt == 'MA' else db} -14"
            for i in range(101):
                freq = (1.8 + i * (stop - 1.8) / 100) / vna.UNITS[unit]
                # Wrapped records, unrelated S12, dummy S22 and inline comments.
                lines.append(f"{freq:.12e} {pair(reflection)} {pair(transmission)} ! forward")
                lines.append(f"  {pair(-3)} 0 0")
            path.write_text("\n".join(lines), encoding="utf-8-sig")

    def test_formats_units_order(self):
        for fmt in ("DB", "MA", "RI"):
            for unit in vna.UNITS:
                self.export(unit, fmt)
                rows = vna.convert(*self.paths, -70)
                self.assertEqual(len(rows), 101)
                for actual, expected in zip(rows[0], (1.8, -21, -53, -.16, -29, -70)):
                    self.assertAlmostEqual(actual, expected, places=8)
                self.assertAlmostEqual(rows[-1][0], 54)

    def test_cli_and_no_overwrite(self):
        args = [*map(str, self.paths), "-o", str(self.out)]
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            vna.main(args)
        self.assertFalse(self.out.exists())
        args += ["--error-db", "-71"]
        with contextlib.redirect_stdout(io.StringIO()):
            vna.main(args)
        with self.out.open(newline="") as source:
            rows = list(csv.reader(source))
        self.assertEqual(rows[0], "mhz,ant_to_sdr_db,radio_to_sdr_db,through_db,s11_db,floor_db".split(","))
        self.assertEqual(len(rows), 102)
        self.assertEqual(float(rows[-1][-1]), -71)
        before = self.out.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            vna.main(args)
        self.assertEqual(self.out.read_bytes(), before)

    def test_mismatch_and_errors(self):
        for bound in (math.nan, math.inf, -math.inf, 0, 0.1, -1e9):
            with self.assertRaises(ValueError):
                vna.convert(*self.paths, bound)
        with self.assertRaises(ValueError):
            vna.convert(self.paths[0], self.paths[0], self.paths[2], -70)
        second = self.paths[1]
        text = second.read_text(encoding="utf-8-sig")
        for old, replacement in (("db r", "ri r"), ("r 50", "r 75"), (" s db", " z db"),
                                 ("-53", "nan"), ("1.800000000000e+00", "1.801"),
                                 ("1.800000000000e+00", "2.4")):
            self.assertIn(old, text)
            second.write_text(text.replace(old, replacement, 1))
            with self.assertRaises(ValueError):
                vna.convert(*self.paths, -70)
        second.write_bytes(self.paths[0].read_bytes())
        with self.assertRaises(ValueError):
            vna.convert(*self.paths, -70)

    def test_band_and_gaps(self):
        self.export(stop=30)
        with self.assertRaises(ValueError):
            vna.convert(*self.paths, -70)
        self.assertEqual(len(vna.convert(*self.paths, -70, 30)), 101)
        self.export()
        for path in self.paths:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            path.write_text("\n".join(lines[:10] + lines[12:]))
        with self.assertRaisesRegex(ValueError, "gap"):
            vna.convert(*self.paths, -70)

    def test_unwrapped_and_malformed(self):
        path = self.paths[0]
        header = "# Hz S RI R 50\n"
        sample = "1800000 1 0 .25 0 0 0 0 0"
        path.write_text(header + sample)
        self.assertAlmostEqual(vna.load_s2p(path)[1][0][2], 20 * math.log10(.25))
        for bad in ("", sample, "[Version] 2.0\n" + header + sample,
                    header + sample[:-4], header + header + sample,
                    header + "1800000 1 0 0 0 0 0 0 0", header + sample + " 0 0",
                    header + sample + "\n" + sample):
            path.write_text(bad)
            with self.assertRaises(ValueError):
                vna.load_s2p(path)


if __name__ == "__main__":
    unittest.main()

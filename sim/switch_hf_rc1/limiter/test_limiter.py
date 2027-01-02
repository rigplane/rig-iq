"""Sanity and reproducibility checks for the local shunt model."""
import csv
import unittest

import numpy as np

from limiter import OUT, ac, build, cw, source_peak
from limiter_edge import edge
from limiter_im3 import measure


def rows(name):
    with (OUT / ("limiter_" + name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


class LimiterTest(unittest.TestCase):
    def test_power_convention_and_topology(self):
        self.assertAlmostEqual(source_peak(30), 20.)
        parts, node, probes = build("split120r", "nom")
        self.assertEqual(len(probes), 3)
        self.assertEqual(node, "b")
        self.assertIn("Lmid port mid 120.0n", parts)
        self.assertIn("Rb mid b 2.5", parts)
        self.assertIn("Da0p a0p ga da0", parts)
        self.assertIn("Da0m ga a0m da0", parts)

    def test_corrected_reference(self):
        # Compare with a separately generated netlist, waveform grid and model.
        reference = OUT.parents[1] / "vu/skyworks/data/s3c_hf_sharing.csv"
        with reference.open() as stream:
            row = next(r for r in csv.DictReader(stream) if r["pairs"] == "2" and
                       r["model"] == "nominal" and float(r["f_MHz"]) == 54 and float(r["available_dBm"]) == 30)
        r = cw("ref2", "nom", 54, 30)
        self.assertAlmostEqual(r["output_dBm"], float(row["load_dBm"]), delta=.005)
        self.assertAlmostEqual(r["first_peak_mA"], float(row["max_leg_peak_mA"]), delta=.2)
        self.assertAlmostEqual(r["pair_mW"], float(row["max_pair_mW"]), delta=.1)

    def test_sweep_shape_and_conservation(self):
        for name, count in (("cw", 2420), ("rx", 94), ("stack", 231), ("edge", 288), ("im3", 112)):
            data = rows(name)
            self.assertEqual(len(data), count)
            for r in data:
                self.assertTrue(all(np.isfinite(float(v)) for k, v in r.items() if k not in ("case", "design")))
                if "imbalance_uW" in r:
                    self.assertLess(float(r["imbalance_uW"]), 100.)
                    self.assertLess(float(r["output_dBm"]), float(r["input_dBm"]))
                    self.assertLessEqual(float(r["leg_mW"]), float(r["pair_mW"]) + .001)

    def test_resolution_and_rx(self):
        for case, f in (("cold_stiff", 1.8), ("mixed", 54)):
            a, b = (cw("split120r", case, f, 30, steps=n) for n in (192, 384))
            self.assertAlmostEqual(a["output_dBm"], b["output_dBm"], delta=.005)
            self.assertAlmostEqual(a["first_peak_mA"], b["first_peak_mA"], delta=.5)
        self.assertLess(ac("split120r", "nom")["loss_dB"], ac("s3", "nom")["loss_dB"])
        self.assertLess(ac("ref2", "nom")["loss_dB"], ac("split120r", "nom")["loss_dB"])

    def test_tone_and_edge(self):
        a, b = (measure(("split120r", "nom", 50, -20, k)) for k in (64, 128))
        self.assertAlmostEqual(a["worst_IM3_dBc"], b["worst_IM3_dBc"], delta=.3)
        x = edge(("split120r", "nom", 54, 10, 90, 50))
        self.assertGreater(x["first_us_nJ"], 0)
        self.assertLess(x["first_us_nJ"], x["peak_V"]**2 / 50 * 1000)


if __name__ == "__main__":
    unittest.main()

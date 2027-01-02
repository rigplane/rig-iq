"""Regression checks for per-branch and per-pair clamp metrics."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import clamp
import models
import s3c_hf_sharing as hf


class PairStressTest(unittest.TestCase):
    def test_one_trace_already_represents_one_pair(self):
        # An intentionally asymmetric synthetic trace exercises signed DC too.
        f = 1e6
        t = np.arange(201) / (200 * f)
        u = np.sin(2 * np.pi * f * t)
        a = np.maximum(u, 0) * 0.12
        b = np.minimum(u, 0) * 0.08
        trace = np.column_stack((t, u, t, a, t, b))
        for n in (1, 2, 3):
            with self.subTest(pairs=n), patch.object(clamp, "run_ngspice"), \
                    patch.object(np, "loadtxt", return_value=trace):
                r = clamp.large("BAT15", "BAT15", f, 29, n=n, ncyc=1, nlast=1)
                self.assertAlmostEqual(r["Ipk_diode"], 0.12)
                self.assertAlmostEqual(r["Iavg_diode"], a[:-1].mean())
                self.assertAlmostEqual(r["Idc_check"], (a + b)[:-1].mean())
                self.assertAlmostEqual(r["Pdiss_pair_W"], 0.05)

    def test_ngspice_current_and_power_balance(self):
        # Add independent current probes without changing the device circuit.
        def probe(net, tag):
            return models.run_ngspice(net.replace("i(Lcb0)", "i(Lcb0) i(Lg) i(Vs)"), tag)

        with tempfile.TemporaryDirectory() as tmp, patch.object(models, "WORK", tmp), \
                patch.object(clamp, "WORK", tmp), patch.object(clamp, "run_ngspice", probe):
            for chip, n, relay in (("BAT15", 1, None), ("BAT15", 2, None),
                                   ("SMS7621", 3, None), ("BAT15", 2, "closed")):
                with self.subTest(chip=chip, pairs=n, relay=relay):
                    tag = f"balance_{chip}_{n}_{relay}"
                    r = clamp.large(chip, chip, 54e6, 29, n=n, relay=relay, tag=tag)
                    raw = np.loadtxt(Path(tmp) / (tag + ".txt"))
                    t = np.arange(28 * 200, 40 * 200) / (54e6 * 200)
                    self.assertGreater(raw[-1, 0], t[-1])
                    v, ia, ib, total, source, *contact = [
                        np.interp(t, raw[:, 0], col) for col in raw[:, 1::2].T
                    ]
                    np.testing.assert_allclose(total, n * (ia + ib), atol=1e-7)
                    net = -source - v / 50 - (contact[0] if contact else 0)
                    np.testing.assert_allclose(total, net, atol=1e-7)
                    self.assertAlmostEqual(n * r["Pdiss_pair_W"], np.mean(v * net), places=7)
                    self.assertAlmostEqual(r["Ipk_diode"], np.max(np.abs([ia, ib])), places=7)
                    self.assertAlmostEqual(r["Iavg_diode"], np.maximum(ia, 0).mean(), places=7)
                    self.assertAlmostEqual(r["Idc_check"], total.mean() / n, places=7)


    def test_hf_bank_matches_reference_and_detects_unequal_sharing(self):
        hf.register_models()
        with tempfile.TemporaryDirectory() as tmp, patch.object(models, "WORK", tmp), \
                patch.object(clamp, "WORK", tmp):
            ref = clamp.large("BAT15", "BAT15", 54e6, 29, n=2)
            equal = hf.sample((2, "nominal", 54, 29, 0))
            self.assertAlmostEqual(equal["load_dBm"], ref["P_total_dBm"], delta=0.002)
            self.assertAlmostEqual(equal["max_pair_mW"], ref["Pdiss_pair_W"] * 1000, delta=0.02)
            self.assertAlmostEqual(equal["max_leg_peak_mA"], ref["Ipk_diode"] * 1000, delta=0.05)
            self.assertAlmostEqual(equal["bank_mW"], 2 * equal["max_pair_mW"], places=6)
            self.assertAlmostEqual(equal["max_pair_mW"], 2 * equal["max_package_mW"], delta=0.01)
            for name in ("mixed", "spread25"):
                with self.subTest(corner=name):
                    result = hf.sample((2, name, 54, 29, 0))
                    self.assertGreater(result["max_pair_mW"], 0.55 * result["bank_mW"])
                    self.assertGreater(result["max_leg_peak_mA"], equal["max_leg_peak_mA"])


if __name__ == "__main__":
    unittest.main()

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from guesuite.zeros import ZeroScanConfig, find_zeros


class ZeroScanTests(unittest.TestCase):
    def test_exact_grid_points_use_one_root_each(self):
        cfg = ZeroScanConfig(t_min=0, t_max=3, dt=1, max_zeros=2)
        self.assertEqual(find_zeros(lambda x: (x - 1) * (x - 2), cfg), [1, 2])

    def test_adjacent_brackets_can_have_roots_closer_than_one_step(self):
        cfg = ZeroScanConfig(t_min=0, t_max=3, dt=1, max_zeros=2)
        roots = find_zeros(lambda x: (x - 0.9) * (x - 1.1), cfg)
        self.assertEqual(len(roots), 2)
        self.assertAlmostEqual(roots[0], 0.9)
        self.assertAlmostEqual(roots[1], 1.1)

    def test_both_endpoints_and_zero_budget(self):
        cfg = ZeroScanConfig(t_min=0, t_max=2, dt=1)
        self.assertEqual(find_zeros(lambda x: x * (x - 2), cfg), [0, 2])
        cfg.max_zeros = 0
        self.assertEqual(find_zeros(lambda x: x, cfg), [])

    def test_empty_and_one_spacing_reports_are_valid_json(self):
        script = Path(__file__).resolve().parents[1] / "run_full_experiment.py"
        with tempfile.TemporaryDirectory() as outdir:
            run = subprocess.run(
                [sys.executable, str(script), "--t-min", "14", "--t-max", "22",
                 "--dt", "0.25", "--p-max", "7", "--outdir", outdir],
                capture_output=True, text=True, check=True,
            )
            payload = (Path(outdir) / "summary.json").read_text()
            self.assertEqual(run.stdout.strip(), payload)
            report = json.loads(payload, parse_constant=self.fail)
            empty = report["rs_phase_randomized"]["spacing_summary"]
            self.assertEqual(empty["n"], 0)
            self.assertTrue(all(v is None for k, v in empty.items() if k != "n"))
            one = report["full_zeta"]["spacing_summary"]
            self.assertEqual(one["n"], 1)
            self.assertEqual(one["mean"], 1.0)
            self.assertIsNone(one["r_mean"])

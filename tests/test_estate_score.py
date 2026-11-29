"""Runs the Repository Excellence Score self-test: every check is proven to fail when its evidence is removed,
and every scorer defect (D-RES-01 to D-RES-09) has a regression test."""
import subprocess
import sys
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "tools" / "estate_score.py"


class EstateScoreSelfTest(unittest.TestCase):
    def test_selftest_passes(self):
        r = subprocess.run([sys.executable, "-I", str(TOOL), "--selftest"], capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])
        self.assertIn("PASS: 0 failure(s)", r.stdout)
        self.assertGreaterEqual(r.stdout.count("PASS "), 45, "the self-test must not shrink")


if __name__ == "__main__":
    unittest.main()

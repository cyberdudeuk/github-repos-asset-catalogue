"""D-REFRESH-02: the refresh failed on its own guard.

apply.py's C-REF-06 compares the government layer's checks before and after the refresh. C-REF-06 is itself written into
xgov_checks.txt, so from the second refresh on it was "lost" every time and step 5 stopped the refresh.
"""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build" / "refresh"))
spec = importlib.util.spec_from_file_location("refresh_apply", ROOT / "build" / "refresh" / "apply.py")
apply = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apply)

AFTER = ["PASS C-X-01 x", "PASS C-X-05 y"]


class LostChecks(unittest.TestCase):
    def test_own_guard_from_the_last_refresh_is_not_lost(self):
        self.assertEqual(apply.lost_checks({"C-X-01": "", "C-X-05": "", "C-REF-06": ""}, AFTER), [])

    def test_negative_a_real_loss_is_still_caught(self):
        self.assertEqual(apply.lost_checks({"C-X-01": "", "C-X-05": "", "C-X-09": "", "C-REF-06": ""}, AFTER), ["C-X-09"])


class CarriedDate(unittest.TestCase):
    """D-REFRESH-03: a carried check keeps the date it was first read, once."""
    LINE = "PASS C-X-03 every listed repo Pages-probed   [guards: g]"

    def test_second_refresh_keeps_the_first_date_once(self):
        twice = apply.carry(apply.carry(self.LINE, "2026-10-08"), "2026-11-10")
        self.assertEqual(twice.count("Pages read on"), 1)
        self.assertIn("8 October 2026", twice)

    def test_negative_the_old_rule_stacks_dates(self):
        old = lambda line, read: line.replace("   [guards:", f" (Pages read on {apply.long_date(read)}, carried with the rows)   [guards:")
        self.assertEqual(old(old(self.LINE, "2026-10-08"), "2026-11-10").count("Pages read on"), 2)


if __name__ == "__main__":
    unittest.main()

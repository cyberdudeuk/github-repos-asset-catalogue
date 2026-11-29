"""Independent regression tests for conformance score denominators and verdicts."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class ConformanceScoringTests(unittest.TestCase):
    def test_manual_should_check_remains_in_denominator(self):
        result = CONFORMANCE.verdict({
            "SC-06": ("MANUAL", "owner confirmation needed"),
            "GT-01": ("PASS", "main")
        })
        self.assertEqual(result["should_total"], 2)
        self.assertEqual(result["should_met"], 1)

    def test_na_should_check_is_excluded_but_manual_is_not(self):
        result = CONFORMANCE.verdict({
            "SC-06": ("N/A", "not applicable"),
            "GT-01": ("MANUAL", "settings unavailable")
        })
        self.assertEqual(result["should_total"], 1)
        self.assertEqual(result["should_met"], 0)

    def test_all_na_should_checks_have_zero_denominator(self):
        result = CONFORMANCE.verdict({
            "SC-06": ("N/A", "not applicable"),
            "GT-01": ("N/A", "not applicable")
        })
        self.assertEqual(result["should_total"], 0)
        self.assertEqual(result["should_met"], 0)

    def test_manual_must_check_is_incomplete_not_ready(self):
        result = CONFORMANCE.verdict({"SC-01": ("MANUAL", "evidence missing")})
        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["must_total"], 1)
        self.assertEqual(result["must_met"], 0)

    def test_na_must_check_is_excluded(self):
        result = CONFORMANCE.verdict({"SC-01": ("N/A", "private repository")})
        self.assertEqual(result["verdict"], "READY")
        self.assertEqual(result["must_total"], 0)


if __name__ == "__main__":
    unittest.main()

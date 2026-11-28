"""Independent regression tests for GT-02 commit summary length and empty messages."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class CommitSummaryLengthTests(unittest.TestCase):
    def assess(self, summaries):
        with tempfile.TemporaryDirectory() as tmp:
            return CONFORMANCE.evaluate(pathlib.Path(tmp), {
                "visibility": "public", "commit_summaries": summaries
            })["checks"]["GT-02"]

    def test_all_short_nonempty_summaries_pass(self):
        status, evidence = self.assess(["Add tests", "Fix parser"])
        self.assertEqual(status, "PASS")
        self.assertIn("2 of 2", evidence)
        self.assertIn("0 are empty", evidence)

    def test_twenty_percent_overlong_is_within_existing_tolerance(self):
        status, evidence = self.assess(["Short one", "Short two", "Short three", "Short four", "x" * 60])
        self.assertEqual(status, "PASS")
        self.assertIn("1 exceed 50", evidence)

    def test_more_than_twenty_percent_overlong_fails(self):
        status, evidence = self.assess(["Short one", "Short two", "x" * 60, "y" * 60, "Short five"])
        self.assertEqual(status, "FAIL")
        self.assertIn("2 exceed 50", evidence)

    def test_empty_summary_fails_even_though_zero_characters(self):
        status, evidence = self.assess(["Short message", ""])
        self.assertEqual(status, "FAIL")
        self.assertIn("1 are empty", evidence)

    def test_missing_history_is_manual(self):
        self.assertEqual(self.assess(None)[0], "MANUAL")

    def test_empty_history_is_manual(self):
        self.assertEqual(self.assess([])[0], "MANUAL")


if __name__ == "__main__":
    unittest.main()

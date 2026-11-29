"""Independent tests for substantive contributing guidance."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class ContributingGuidanceTests(unittest.TestCase):
    def status(self, content):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            if content is not None:
                (root / "CONTRIBUTING.md").write_text(content, encoding="utf-8")
            return CONFORMANCE.evaluate(root, {"visibility": "public"})["checks"]["SC-06"][0]

    def test_missing_contributing_file_fails(self):
        self.assertEqual(self.status(None), "FAIL")

    def test_empty_contributing_file_fails(self):
        self.assertEqual(self.status("  \n"), "FAIL")

    def test_short_placeholder_contributing_file_fails(self):
        self.assertEqual(self.status("# Contributing\nPlease help.\n"), "FAIL")

    def test_substantive_contributing_guidance_passes(self):
        content = """# Contributing
Please open an issue before starting substantial work so maintainers can discuss the proposed change.
Fork the repository, create a focused branch, and make changes with clear commit messages.
Run the documented tests locally and include regression coverage for behaviour you change.
Submit a pull request describing the motivation, implementation, validation performed, and any known limitations.
"""
        self.assertEqual(self.status(content), "PASS")


if __name__ == "__main__":
    unittest.main()

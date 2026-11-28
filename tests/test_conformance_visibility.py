"""Independent tests for fail-closed visibility and handling instructions."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class VisibilityTests(unittest.TestCase):
    def evaluate(self, root, meta):
        return CONFORMANCE.evaluate(root, meta)["checks"]

    def test_unknown_visibility_makes_applicability_manual(self):
        with tempfile.TemporaryDirectory() as tmp:
            checks = self.evaluate(pathlib.Path(tmp), {})
            for key in ("SC-03", "SC-04", "SC-05", "MS-01"):
                self.assertEqual(checks[key][0], "MANUAL", key)

    def test_private_repository_requires_nonempty_handling_instructions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "HANDLING_INSTRUCTIONS.md").write_text("  \n", encoding="utf-8")
            self.assertEqual(self.evaluate(root, {"visibility": "private"})["MS-01"][0], "FAIL")

    def test_private_repository_with_nonempty_handling_instructions_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "HANDLING_INSTRUCTIONS.md").write_text("# Handling instructions\nAccess is restricted to authorised maintainers.\n", encoding="utf-8")
            self.assertEqual(self.evaluate(root, {"visibility": "private"})["MS-01"][0], "PASS")

    def test_public_repository_handling_instructions_are_not_applicable(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.evaluate(pathlib.Path(tmp), {"visibility": "public"})["MS-01"][0], "N/A")


if __name__ == "__main__":
    unittest.main()

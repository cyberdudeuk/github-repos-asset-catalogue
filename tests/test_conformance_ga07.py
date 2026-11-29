"""Independent regression tests for CODEOWNERS workflow coverage."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class CodeownersCoverageTests(unittest.TestCase):
    def test_global_pattern_covers_workflows(self):
        self.assertEqual(CONFORMANCE.codeowners_workflow_coverage("* @team")[0], "PASS")

    def test_github_directory_pattern_covers_workflows(self):
        self.assertEqual(CONFORMANCE.codeowners_workflow_coverage("/.github/ @team")[0], "PASS")

    def test_workflows_directory_pattern_covers_all_workflows(self):
        self.assertEqual(CONFORMANCE.codeowners_workflow_coverage("/.github/workflows/ @team")[0], "PASS")

    def test_workflows_wildcard_covers_direct_workflow_files(self):
        self.assertEqual(CONFORMANCE.codeowners_workflow_coverage("/.github/workflows/* @team")[0], "PASS")

    def test_single_workflow_file_pattern_is_manual_not_full_coverage(self):
        self.assertEqual(CONFORMANCE.codeowners_workflow_coverage("/.github/workflows/ci.yml @team")[0], "MANUAL")

    def test_unrelated_pattern_fails(self):
        self.assertEqual(CONFORMANCE.codeowners_workflow_coverage("docs/* @team")[0], "FAIL")

    def test_github_precedence_prefers_dotgithub_codeowners(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / ".github").mkdir()
            (root / ".github" / "CODEOWNERS").write_text("docs/* @docs-team\n", encoding="utf-8")
            (root / "CODEOWNERS").write_text("* @root-team\n", encoding="utf-8")
            self.assertEqual(CONFORMANCE.codeowners_file(root), root / ".github" / "CODEOWNERS")
            self.assertEqual(CONFORMANCE.codeowners_workflow_coverage(CONFORMANCE.codeowners_file(root).read_text())[0], "FAIL")

    def test_root_codeowners_is_used_when_dotgithub_file_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "CODEOWNERS").write_text("/.github/workflows/ @team\n", encoding="utf-8")
            self.assertEqual(CONFORMANCE.codeowners_file(root), root / "CODEOWNERS")


if __name__ == "__main__":
    unittest.main()

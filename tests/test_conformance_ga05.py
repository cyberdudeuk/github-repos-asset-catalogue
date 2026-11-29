"""Independent regression tests for personal access token detection in workflow YAML."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class PersonalAccessTokenTests(unittest.TestCase):
    def status(self, workflow):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            path = root / ".github" / "workflows" / "ci.yml"
            path.parent.mkdir(parents=True)
            path.write_text(workflow, encoding="utf-8")
            return CONFORMANCE.evaluate(root, {"visibility": "public"})["checks"]["GA-05"][0]

    def workflow(self, step):
        return "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: " + step + "\n"

    def test_pat_named_secret_fails(self):
        self.assertEqual(self.status(self.workflow("echo ${{ secrets.MY_PAT }}")), "FAIL")

    def test_bracket_notation_pat_secret_fails(self):
        self.assertEqual(self.status(self.workflow("echo ${{ secrets['GITHUB_PAT'] }}")), "FAIL")

    def test_gh_token_named_secret_fails(self):
        self.assertEqual(self.status(self.workflow("echo ${{ secrets.GH_TOKEN }}")), "FAIL")

    def test_builtin_github_token_is_allowed(self):
        self.assertEqual(self.status(self.workflow("echo ${{ secrets.GITHUB_TOKEN }}")), "PASS")

    def test_hard_coded_classic_pat_pattern_fails(self):
        self.assertEqual(self.status(self.workflow("echo " + "ghp" + "_abcdefghijklmnopqrstuvwxyz1234567890")), "FAIL")

    def test_hard_coded_fine_grained_pat_pattern_fails(self):
        self.assertEqual(self.status(self.workflow("echo github_pat_abcdefghijklmnopqrstuvwxyz1234567890")), "FAIL")

    def test_commented_out_pat_reference_is_not_active(self):
        source = "name: ci\non: [push]\n# uses secrets.MY_PAT\njobs:\n  build:\n    steps:\n      - run: echo safe\n"
        self.assertEqual(self.status(source), "PASS")

    def test_app_private_key_is_not_misclassified_as_a_pat(self):
        self.assertEqual(self.status(self.workflow("echo ${{ secrets.APP_PRIVATE_KEY }}")), "PASS")


if __name__ == "__main__":
    unittest.main()

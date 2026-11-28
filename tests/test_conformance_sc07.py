"""Independent regression tests for public CI test execution."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class PublicCITests(unittest.TestCase):
    def assess(self, source):
        return CONFORMANCE.assess_public_ci_tests([("ci.yml", source)])[0]

    def test_npm_test_on_push_passes(self):
        source = "name: ci\non: [push]\njobs:\n  test:\n    steps:\n      - run: npm test\n"
        self.assertEqual(self.assess(source), "PASS")

    def test_pytest_on_pull_request_passes(self):
        source = "name: ci\non: [pull_request]\njobs:\n  test:\n    steps:\n      - run: python -m pytest\n"
        self.assertEqual(self.assess(source), "PASS")

    def test_workflow_without_recognised_test_command_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: echo build\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_local_test_script_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  test:\n    steps:\n      - run: ./scripts/test.sh\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_scheduled_workflow_is_not_public_push_ci(self):
        source = "name: ci\non: [schedule]\njobs:\n  test:\n    steps:\n      - run: pytest\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_test_command_in_comment_does_not_pass(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: |\n          # pytest\n          echo build\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_malformed_workflow_is_manual(self):
        self.assertEqual(self.assess("name: ci\non: [\njobs: {}\n"), "MANUAL")

    def test_no_workflows_fails(self):
        self.assertEqual(CONFORMANCE.assess_public_ci_tests([])[0], "FAIL")


if __name__ == "__main__":
    unittest.main()

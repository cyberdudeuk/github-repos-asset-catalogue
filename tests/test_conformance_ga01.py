"""Independent regression tests for active third-party GitHub Actions pinning."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class ActionPinningTests(unittest.TestCase):
    def status(self, source):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            path = root / ".github" / "workflows" / "ci.yml"
            path.parent.mkdir(parents=True)
            path.write_text(source, encoding="utf-8")
            return CONFORMANCE.evaluate(root, {"visibility": "public"})["checks"]["GA-01"][0]

    def test_sha_pinned_third_party_action_passes(self):
        sha = "a" * 40
        source = f"name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: thirdparty/action@{sha}\n"
        self.assertEqual(self.status(source), "PASS")

    def test_tag_pinned_third_party_action_fails(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: thirdparty/action@v1\n"
        self.assertEqual(self.status(source), "FAIL")

    def test_commented_unpinned_action_is_ignored(self):
        source = "name: ci\non: [push]\n# uses: thirdparty/action@v1\njobs:\n  build:\n    steps:\n      - uses: actions/checkout@v4\n"
        self.assertEqual(self.status(source), "PASS")

    def test_first_party_actions_are_exempt(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: actions/checkout@v4\n      - uses: github/codeql-action/init@v3\n"
        self.assertEqual(self.status(source), "PASS")

    def test_alphagov_actions_are_not_assumed_first_party(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: alphagov/some-action@v1\n"
        self.assertEqual(self.status(source), "FAIL")

    def test_docker_action_requires_digest_pin(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: docker://alpine:3.19\n"
        self.assertEqual(self.status(source), "FAIL")

    def test_digest_pinned_docker_action_passes(self):
        digest = "a" * 64
        source = f"name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: docker://alpine:3.19@sha256:{digest}\n"
        self.assertEqual(self.status(source), "PASS")

    def test_local_action_is_exempt_from_sha_requirement(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: ./.github/actions/build\n"
        self.assertEqual(self.status(source), "PASS")

    def test_reusable_workflow_reference_is_checked(self):
        sha = "b" * 40
        source = f"name: ci\non: [push]\njobs:\n  call:\n    uses: thirdparty/reusable/.github/workflows/ci.yml@{sha}\n"
        self.assertEqual(self.status(source), "PASS")

    def test_unpinned_reusable_workflow_fails(self):
        source = "name: ci\non: [push]\njobs:\n  call:\n    uses: thirdparty/reusable/.github/workflows/ci.yml@main\n"
        self.assertEqual(self.status(source), "FAIL")

    def test_malformed_workflow_yaml_is_manual(self):
        self.assertEqual(self.status("name: ci\non: [\njobs: {}\n"), "MANUAL")

    def test_empty_workflow_yaml_is_manual(self):
        self.assertEqual(self.status(""), "MANUAL")


if __name__ == "__main__":
    unittest.main()

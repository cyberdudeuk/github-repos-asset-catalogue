"""Independent regression tests for AWS authentication conformance."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class AWSAuthenticationTests(unittest.TestCase):
    def status(self, workflow):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            path = root / ".github" / "workflows" / "ci.yml"
            path.parent.mkdir(parents=True)
            path.write_text(workflow, encoding="utf-8")
            return CONFORMANCE.evaluate(root, {"visibility": "public"})["checks"]["GA-06"][0]

    def test_no_aws_integration_is_not_applicable(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: echo hello\n"
        self.assertEqual(self.status(source), "N/A")

    def test_aws_usage_without_oidc_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  deploy:\n    steps:\n      - run: aws s3 ls\n"
        self.assertEqual(self.status(source), "MANUAL")

    def test_aws_access_key_secret_fails(self):
        source = "name: ci\non: [push]\njobs:\n  deploy:\n    steps:\n      - env:\n          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}\n        run: aws s3 ls\n"
        self.assertEqual(self.status(source), "FAIL")

    def test_hard_coded_aws_access_key_identifier_fails(self):
        source = "name: ci\non: [push]\njobs:\n  deploy:\n    steps:\n      - run: aws configure set aws_access_key_id " + "AKIA" + "1234567890ABCDEF\n"
        self.assertEqual(self.status(source), "FAIL")

    def test_oidc_with_role_to_assume_passes(self):
        source = """name: ci
on: [push]
permissions:
  contents: read
  id-token: write
jobs:
  deploy:
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/deploy
      - run: aws s3 ls
"""
        self.assertEqual(self.status(source), "PASS")

    def test_role_to_assume_without_id_token_write_is_manual(self):
        source = """name: ci
on: [push]
permissions:
  contents: read
jobs:
  deploy:
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/deploy
      - run: aws s3 ls
"""
        self.assertEqual(self.status(source), "MANUAL")

    def test_job_level_permission_override_is_respected(self):
        source = """name: ci
on: [push]
permissions:
  contents: read
  id-token: write
jobs:
  deploy:
    permissions:
      contents: read
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/deploy
      - run: aws s3 ls
"""
        self.assertEqual(self.status(source), "MANUAL")

    def test_every_aws_workflow_needs_oidc(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            folder = root / ".github" / "workflows"
            folder.mkdir(parents=True)
            good = """name: deploy
on: [push]
permissions:
  id-token: write
jobs:
  deploy:
    steps:
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/deploy
      - run: aws s3 ls
"""
            bad = "name: other\non: [push]\njobs:\n  deploy:\n    steps:\n      - run: aws s3 ls\n"
            (folder / "good.yml").write_text(good, encoding="utf-8")
            (folder / "bad.yml").write_text(bad, encoding="utf-8")
            self.assertEqual(CONFORMANCE.evaluate(root, {"visibility": "public"})["checks"]["GA-06"][0], "MANUAL")


if __name__ == "__main__":
    unittest.main()

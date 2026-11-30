"""Independent regression tests for effective GitHub Actions permissions."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class EffectivePermissionsTests(unittest.TestCase):
    def assess(self, permissions, jobs=None, default=None):
        jobs = jobs or "  build:\n    runs-on: ubuntu-latest\n"
        prefix = "name: test\non: [push]\n"
        if permissions is not None:
            prefix += permissions
        return CONFORMANCE.assess_workflow_permissions(
            "ci.yml", prefix + "jobs:\n" + jobs, default
        )

    def test_top_level_read_scope_applies_to_jobs(self):
        status, evidence = self.assess("permissions:\n  contents: read\n")
        self.assertEqual(status, "PASS")
        self.assertIn("workflow permissions", evidence)

    def test_job_level_scope_is_valid_without_top_level_block(self):
        status, evidence = self.assess(None, "  build:\n    runs-on: ubuntu-latest\n    permissions: { contents: read }\n")
        self.assertEqual(status, "PASS")
        self.assertIn("job permissions", evidence)

    def test_write_all_is_rejected_at_workflow_level(self):
        self.assertEqual(self.assess("permissions: write-all\n")[0], "FAIL")

    def test_write_all_is_rejected_at_job_level(self):
        self.assertEqual(self.assess(None, "  build:\n    permissions: write-all\n")[0], "FAIL")

    def test_empty_permissions_mapping_means_no_token_permissions(self):
        self.assertEqual(self.assess("permissions: {}\n")[0], "PASS")

    def test_missing_permissions_and_unknown_default_is_manual(self):
        self.assertEqual(self.assess(None)[0], "MANUAL")

    def test_verified_read_default_is_used_when_no_override_exists(self):
        self.assertEqual(self.assess(None, default="read")[0], "PASS")

    def test_verified_write_default_is_not_accepted(self):
        self.assertEqual(self.assess(None, default="write")[0], "FAIL")

    def test_malformed_yaml_is_manual(self):
        self.assertEqual(self.assess("permissions: [\n")[0], "MANUAL")

    def test_duplicate_permissions_key_is_manual(self):
        self.assertEqual(self.assess("permissions:\n  contents: read\npermissions:\n  contents: write\n")[0], "MANUAL")

    def test_anchors_and_aliases_are_resolved(self):
        source = "name: test\non: [push]\npermissions: &least { contents: read }\njobs:\n  build:\n    permissions: *least\n"
        status, _ = CONFORMANCE.assess_workflow_permissions("ci.yml", source, None)
        self.assertEqual(status, "PASS")

    def test_unknown_scope_is_manual_not_pass(self):
        self.assertEqual(self.assess("permissions:\n  future-scope: read\n")[0], "MANUAL")

    def test_one_unresolved_job_makes_workflow_manual(self):
        jobs = "  safe:\n    permissions: { contents: read }\n  unknown:\n    runs-on: ubuntu-latest\n"
        self.assertEqual(self.assess(None, jobs)[0], "MANUAL")


    def test_read_all_permissions_are_manual(self):
        self.assertEqual(self.assess("permissions: read-all\\n")[0], "MANUAL")

    def test_explicit_write_scope_requires_manual_justification(self):
        self.assertEqual(self.assess("permissions:\\n  contents: write\\n")[0], "MANUAL")
        jobs = "  build:\\n    runs-on: ubuntu-latest\\n    permissions: { contents: write }\\n"
        self.assertEqual(self.assess(None, jobs)[0], "MANUAL")

    def test_read_all_job_permissions_are_manual(self):
        jobs = "  build:\\n    runs-on: ubuntu-latest\\n    permissions: read-all\\n"
        self.assertEqual(self.assess(None, jobs)[0], "MANUAL")

if __name__ == "__main__":
    unittest.main()

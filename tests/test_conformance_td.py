"""Independent regression tests for Dependabot and Renovate policy parsing."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


VALID_DEPENDABOT = """version: 2
updates:
  - package-ecosystem: npm
    directory: /
    schedule:
      interval: weekly
    open-pull-requests-limit: 10
    cooldown:
      default-days: 7
  - package-ecosystem: pip
    directory: /
    schedule:
      interval: weekly
    open-pull-requests-limit: 12
    cooldown:
      semver-major-days: 30
      semver-minor-days: 7
      semver-patch-days: 3
"""


class DependencyPolicyTests(unittest.TestCase):
    def assess(self, filename, content):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            path = root / ".github" / filename
            path.parent.mkdir(parents=True)
            path.write_text(content, encoding="utf-8")
            result = CONFORMANCE.evaluate(root, {"visibility": "public"})["checks"]
            return result["TD-01"][0], result["TD-02"][0], result["TD-03"][0]

    def test_valid_dependabot_policy_passes_all_three_checks(self):
        self.assertEqual(self.assess("dependabot.yml", VALID_DEPENDABOT), ("PASS", "PASS", "PASS"))

    def test_comment_mentioning_cooldown_does_not_pass(self):
        source = "version: 2\nupdates:\n  - package-ecosystem: npm\n    directory: /\n    schedule: {interval: weekly}\n    open-pull-requests-limit: 10\n# cooldown: {default-days: 7}\n"
        self.assertEqual(self.assess("dependabot.yml", source)[1], "FAIL")

    def test_every_update_entry_needs_cooldown(self):
        source = VALID_DEPENDABOT.replace("    cooldown:\n      semver-major-days: 30\n      semver-minor-days: 7\n      semver-patch-days: 3\n", "")
        self.assertEqual(self.assess("dependabot.yml", source)[1], "FAIL")

    def test_invalid_cooldown_values_are_manual(self):
        source = VALID_DEPENDABOT.replace("default-days: 7", "default-days: many")
        self.assertEqual(self.assess("dependabot.yml", source)[1], "MANUAL")

    def test_partial_semver_cooldown_coverage_is_manual(self):
        source = VALID_DEPENDABOT.replace("      semver-patch-days: 3\n", "")
        self.assertEqual(self.assess("dependabot.yml", source)[1], "MANUAL")

    def test_each_update_limit_must_be_at_least_ten(self):
        source = VALID_DEPENDABOT.replace("open-pull-requests-limit: 12", "open-pull-requests-limit: 5")
        self.assertEqual(self.assess("dependabot.yml", source)[2], "FAIL")

    def test_missing_limit_uses_dependabot_default_and_fails(self):
        source = VALID_DEPENDABOT.replace("    open-pull-requests-limit: 10\n", "")
        self.assertEqual(self.assess("dependabot.yml", source)[2], "FAIL")

    def test_missing_required_dependabot_update_fields_is_manual(self):
        source = "version: 2\nupdates:\n  - open-pull-requests-limit: 10\n    cooldown: {default-days: 7}\n"
        self.assertEqual(self.assess("dependabot.yml", source), ("MANUAL", "MANUAL", "MANUAL"))

    def test_malformed_yaml_is_manual(self):
        self.assertEqual(self.assess("dependabot.yml", "version: [\n"), ("MANUAL", "MANUAL", "MANUAL"))

    def test_renovate_policy_passes_with_minimum_age_and_concurrency(self):
        source = '{"minimumReleaseAge": "3 days", "prConcurrentLimit": 10}'
        self.assertEqual(self.assess("renovate.json", source), ("PASS", "PASS", "PASS"))

    def test_zero_renovate_release_age_fails(self):
        source = '{"minimumReleaseAge": "0 days", "prConcurrentLimit": 10}'
        self.assertEqual(self.assess("renovate.json", source)[1], "FAIL")

    def test_unrecognised_renovate_duration_is_manual(self):
        source = '{"minimumReleaseAge": "soon", "prConcurrentLimit": 10}'
        self.assertEqual(self.assess("renovate.json", source)[1], "MANUAL")

    def test_package_rule_only_renovate_minimum_age_is_manual(self):
        source = '{"packageRules": [{"matchPackageNames": ["*"], "minimumReleaseAge": "3 days"}], "prConcurrentLimit": 10}'
        self.assertEqual(self.assess("renovate.json", source)[1], "MANUAL")

    def test_nested_zero_renovate_override_fails(self):
        source = '{"minimumReleaseAge": "3 days", "packageRules": [{"matchPackageNames": ["*"], "minimumReleaseAge": "0 days"}], "prConcurrentLimit": 10}'
        self.assertEqual(self.assess("renovate.json", source)[1], "FAIL")

    def test_missing_config_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            result = CONFORMANCE.evaluate(root, {"visibility": "public"})["checks"]
            self.assertEqual((result["TD-01"][0], result["TD-02"][0], result["TD-03"][0]), ("FAIL", "FAIL", "FAIL"))


if __name__ == "__main__":
    unittest.main()

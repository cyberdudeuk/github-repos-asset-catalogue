"""Independent SC-05 regression tests; these do not call the checker's self-test."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class SC05EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.meta = {
            "visibility": "public",
            "third_party_impact": True,
            "third_party_impact_evidence": "Owner assessment 2026-11-28: docs/impact.md",
        }
        (self.root / "CHANGELOG.md").write_text("## 1.2.3\n", encoding="utf-8")
        (self.root / "RELEASE_NOTES.md").write_text("Release 1.2.3\n", encoding="utf-8")
        (self.root / "KNOWN_ISSUES.md").write_text("No known issues\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def status(self, meta=None):
        return CONFORMANCE.evaluate(self.root, self.meta if meta is None else meta)["checks"]["SC-05"][0]

    def test_missing_impact_decision_is_manual(self):
        self.assertEqual(self.status({ "visibility": "public" }), "MANUAL")

    def test_no_impact_requires_evidence_reference(self):
        self.assertEqual(self.status({**self.meta, "third_party_impact": False, "third_party_impact_evidence": ""}), "MANUAL")

    def test_referenced_no_impact_is_not_applicable(self):
        self.assertEqual(self.status({**self.meta, "third_party_impact": False}), "N/A")

    def test_owner_evidence_must_include_a_date(self):
        meta = {**self.meta, "third_party_impact_evidence": "Owner assessment: docs/impact.md"}
        self.assertEqual(self.status(meta), "MANUAL")

    def test_owner_evidence_date_must_be_a_real_calendar_date(self):
        meta = {**self.meta, "third_party_impact_evidence": "Owner assessment 2026-02-30: docs/impact.md"}
        self.assertEqual(self.status(meta), "MANUAL")

    def test_owner_evidence_must_include_a_reference(self):
        meta = {**self.meta, "third_party_impact_evidence": "Owner assessment 2026-11-28"}
        self.assertEqual(self.status(meta), "MANUAL")

    def test_owner_evidence_accepts_a_dated_url(self):
        meta = {**self.meta, "third_party_impact": False,
                "third_party_impact_evidence": "Owner assessment 2026-11-28: https://example.invalid/impact"}
        self.assertEqual(self.status(meta), "N/A")

    def test_each_required_record_is_independently_required(self):
        for name in ("CHANGELOG.md", "RELEASE_NOTES.md", "KNOWN_ISSUES.md"):
            with self.subTest(missing=name):
                path = self.root / name
                original = path.read_text(encoding="utf-8")
                path.unlink()
                self.assertEqual(self.status(), "FAIL")
                path.write_text(original, encoding="utf-8")

    def test_complete_evidence_passes(self):
        self.assertEqual(self.status(), "PASS")

    def test_semver_must_be_present(self):
        (self.root / "CHANGELOG.md").write_text("## Unreleased\n", encoding="utf-8")
        self.assertEqual(self.status(), "FAIL")

    def test_semver_token_outside_a_release_heading_is_not_enough(self):
        (self.root / "CHANGELOG.md").write_text("This document mentions dependency 1.2.3 but has no release entry.\n", encoding="utf-8")
        self.assertEqual(self.status(), "FAIL")

    def test_empty_release_notes_are_not_evidence(self):
        (self.root / "RELEASE_NOTES.md").write_text("  \n", encoding="utf-8")
        self.assertEqual(self.status(), "FAIL")

    def test_empty_known_issues_record_is_not_evidence(self):
        (self.root / "KNOWN_ISSUES.md").write_text("  \n", encoding="utf-8")
        self.assertEqual(self.status(), "FAIL")

    def test_metadata_flags_cannot_replace_release_records(self):
        (self.root / "RELEASE_NOTES.md").unlink()
        self.assertEqual(self.status({**self.meta, "release_notes_present": True}), "FAIL")
        (self.root / "KNOWN_ISSUES.md").unlink()
        self.assertEqual(self.status({**self.meta, "known_issues_present": True}), "FAIL")

    def test_unverified_release_tag_cannot_replace_changelog_version(self):
        (self.root / "CHANGELOG.md").write_text("## Unreleased\\n", encoding="utf-8")
        self.assertEqual(self.status({**self.meta, "latest_release_tag": "v1.2.3"}), "FAIL")


if __name__ == "__main__":
    unittest.main()

"""Independent tests for asserted SPDX metadata and licence files."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class LicenceMetadataTests(unittest.TestCase):
    def status(self, meta):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "LICENSE").write_text("MIT License\nPermission is hereby granted, free of charge, to any person\n", encoding="utf-8")
            (root / "CONTENT-LICENCE.md").write_text("Open Government Licence v3.0\n", encoding="utf-8")
            return CONFORMANCE.evaluate(root, meta)["checks"]["SC-03"][0]

    def test_public_repository_with_mit_spdx_and_both_files_passes(self):
        self.assertEqual(self.status({"visibility": "public", "license": {"spdx_id": "MIT"}}), "PASS")

    def test_missing_spdx_metadata_is_manual(self):
        self.assertEqual(self.status({"visibility": "public"}), "MANUAL")

    def test_noassertion_spdx_metadata_is_manual(self):
        self.assertEqual(self.status({"visibility": "public", "license": {"spdx_id": "NOASSERTION"}}), "MANUAL")

    def test_unaccepted_spdx_license_fails(self):
        self.assertEqual(self.status({"visibility": "public", "license": {"spdx_id": "GPL-3.0"}}), "FAIL")

    def test_private_repository_licence_check_is_not_applicable(self):
        self.assertEqual(self.status({"visibility": "private"}), "N/A")


if __name__ == "__main__":
    unittest.main()

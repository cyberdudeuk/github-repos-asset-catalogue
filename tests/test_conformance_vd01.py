"""Independent tests for live security.txt publication evidence."""
import hashlib
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class SecurityTxtPublicationTests(unittest.TestCase):
    def evaluate(self, files, meta):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for name, value in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value, encoding="utf-8")
            return CONFORMANCE.evaluate(root, meta)["checks"]["VD-01"][0]

    def test_no_published_site_is_not_applicable(self):
        self.assertEqual(self.evaluate({}, {"has_pages": False}), "N/A")

    def test_repository_security_txt_without_live_verification_is_manual(self):
        files = {".well-known/security.txt": "Contact: https://vdp.cabinetoffice.gov.uk/\n"}
        self.assertEqual(self.evaluate(files, {"has_pages": True}), "MANUAL")

    def test_published_security_txt_with_verified_url_passes(self):
        files = {".well-known/security.txt": "Contact: https://vdp.cabinetoffice.gov.uk/\n"}
        pages = "https://example.invalid"
        source = files[".well-known/security.txt"].encode("utf-8")
        meta = {"has_pages": True, "pages_url": pages, "security_txt_url_verified": True,
                "security_txt_url": pages + "/.well-known/security.txt",
                "security_txt_sha256": hashlib.sha256(source).hexdigest()}
        self.assertEqual(self.evaluate(files, meta), "PASS")

    def test_verification_flag_without_digest_is_manual(self):
        files = {".well-known/security.txt": "Contact: https://vdp.cabinetoffice.gov.uk/\n"}
        meta = {"has_pages": True, "pages_url": "https://example.invalid",
                "security_txt_url_verified": True,
                "security_txt_url": "https://example.invalid/.well-known/security.txt"}
        self.assertEqual(self.evaluate(files, meta), "MANUAL")

    def test_published_digest_mismatch_fails(self):
        files = {".well-known/security.txt": "Contact: https://vdp.cabinetoffice.gov.uk/\n"}
        meta = {"has_pages": True, "pages_url": "https://example.invalid",
                "security_txt_url_verified": True,
                "security_txt_url": "https://example.invalid/.well-known/security.txt",
                "security_txt_sha256": "a" * 64}
        self.assertEqual(self.evaluate(files, meta), "FAIL")

    def test_published_site_without_security_txt_fails(self):
        self.assertEqual(self.evaluate({}, {"has_pages": True}), "FAIL")

    def test_unknown_pages_status_is_manual(self):
        files = {".well-known/security.txt": "Contact: https://vdp.cabinetoffice.gov.uk/\n"}
        self.assertEqual(self.evaluate(files, {}) , "MANUAL")


if __name__ == "__main__":
    unittest.main()

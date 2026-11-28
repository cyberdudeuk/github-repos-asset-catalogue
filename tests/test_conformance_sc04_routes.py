"""Independent regression tests for public security disclosure routes."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class SecurityDisclosureRouteTests(unittest.TestCase):
    def evaluate(self, files, meta):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            for name, value in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value, encoding="utf-8")
            return CONFORMANCE.evaluate(root, meta)["checks"]["SC-04"][0]

    def test_private_vulnerability_reporting_is_a_valid_route_without_email(self):
        self.assertEqual(self.evaluate({}, {"visibility": "public", "private_vulnerability_reporting": True}), "PASS")

    def test_cabinet_office_vdp_route_is_valid_without_email(self):
        files = {"SECURITY.md": "Report vulnerabilities at https://vdp.cabinetoffice.gov.uk/\n"}
        self.assertEqual(self.evaluate(files, {"visibility": "public", "private_vulnerability_reporting": False}), "PASS")

    def test_no_email_and_no_private_route_fails(self):
        files = {"SECURITY.md": "# Security\nPlease contact the maintainers through ordinary issues.\n"}
        self.assertEqual(self.evaluate(files, {"visibility": "public", "private_vulnerability_reporting": False}), "FAIL")

    def test_security_email_is_valid_route(self):
        files = {"SECURITY.md": "Report vulnerabilities to security@example.org\n"}
        self.assertEqual(self.evaluate(files, {"visibility": "public"}), "PASS")

    def test_private_repository_route_check_is_not_applicable(self):
        self.assertEqual(self.evaluate({}, {"visibility": "private"}), "N/A")


if __name__ == "__main__":
    unittest.main()

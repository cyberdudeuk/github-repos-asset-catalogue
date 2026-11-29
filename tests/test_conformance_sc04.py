"""Independent SC-04 vulnerability disclosure URL regression tests."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class SC04DisclosureRouteTests(unittest.TestCase):
    def test_cabinet_office_programme_host(self):
        self.assertTrue(CONFORMANCE.links_to_vdp("Contact: https://vdp.cabinetoffice.gov.uk/"))

    def test_exact_govuk_route(self):
        self.assertTrue(CONFORMANCE.links_to_vdp("Report: https://www.gov.uk/help/report-vulnerability"))

    def test_trailing_slash_is_valid(self):
        self.assertTrue(CONFORMANCE.links_to_vdp("Report: https://www.gov.uk/help/report-vulnerability/"))

    def test_nested_route_is_valid(self):
        self.assertTrue(CONFORMANCE.links_to_vdp("Report: https://www.gov.uk/help/report-vulnerability/how-to"))

    def test_lookalike_path_suffix_is_rejected(self):
        self.assertFalse(CONFORMANCE.links_to_vdp("Report: https://www.gov.uk/help/report-vulnerability-evil"))

    def test_lookalike_host_is_rejected(self):
        self.assertFalse(CONFORMANCE.links_to_vdp("Report: https://evil.example/vdp.cabinetoffice.gov.uk/"))

    def test_wrong_govuk_path_is_rejected(self):
        self.assertFalse(CONFORMANCE.links_to_vdp("Report: https://www.gov.uk/help/report-vulnerabilities"))


if __name__ == "__main__":
    unittest.main()

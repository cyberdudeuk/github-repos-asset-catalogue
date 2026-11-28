"""Independent YAML trigger parsing regression tests."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class WorkflowTriggerParsingTests(unittest.TestCase):
    def test_mapping_form_detects_risky_event(self):
        status, events, _ = CONFORMANCE.workflow_trigger_events("name: ci\non:\n  pull_request_target:\n    types: [opened]\njobs: {}\n")
        self.assertEqual(status, "PASS")
        self.assertIn("pull_request_target", events)

    def test_list_form_detects_risky_event(self):
        status, events, _ = CONFORMANCE.workflow_trigger_events("name: ci\non: [push, workflow_run]\njobs: {}\n")
        self.assertEqual(status, "PASS")
        self.assertEqual(events, {"push", "workflow_run"})

    def test_flow_mapping_is_parsed(self):
        status, events, _ = CONFORMANCE.workflow_trigger_events("name: ci\non: { issue_comment: {}, push: {} }\njobs: {}\n")
        self.assertEqual(status, "PASS")
        self.assertIn("issue_comment", events)

    def test_quoted_on_key_is_preserved(self):
        status, events, _ = CONFORMANCE.workflow_trigger_events("name: ci\n'on': [push, pull_request]\njobs: {}\n")
        self.assertEqual(status, "PASS")
        self.assertEqual(events, {"push", "pull_request"})

    def test_yaml_11_boolean_interpretation_does_not_erase_on(self):
        status, events, _ = CONFORMANCE.workflow_trigger_events("name: ci\non: push\njobs: {}\n")
        self.assertEqual(status, "PASS")
        self.assertEqual(events, {"push"})

    def test_comments_do_not_create_false_triggers(self):
        status, events, _ = CONFORMANCE.workflow_trigger_events("name: ci\n# on: [workflow_run]\non: [push]\njobs: {}\n")
        self.assertEqual(status, "PASS")
        self.assertEqual(events, {"push"})

    def test_anchor_and_alias_trigger_mapping_is_resolved(self):
        source = "name: ci\nevents: &events { workflow_run: {}, push: {} }\non: *events\njobs: {}\n"
        status, events, _ = CONFORMANCE.workflow_trigger_events(source)
        self.assertEqual(status, "PASS")
        self.assertEqual(events, {"workflow_run", "push"})

    def test_missing_trigger_is_fail(self):
        self.assertEqual(CONFORMANCE.workflow_trigger_events("name: ci\njobs: {}\n")[0], "FAIL")

    def test_malformed_yaml_is_manual(self):
        self.assertEqual(CONFORMANCE.workflow_trigger_events("name: ci\non: [\njobs: {}\n")[0], "MANUAL")

    def test_duplicate_trigger_key_is_manual(self):
        source = "name: ci\non: [push]\non: [workflow_run]\njobs: {}\n"
        self.assertEqual(CONFORMANCE.workflow_trigger_events(source)[0], "MANUAL")

    def test_ambiguous_trigger_shape_is_manual(self):
        self.assertEqual(CONFORMANCE.workflow_trigger_events("name: ci\non: 7\njobs: {}\n")[0], "MANUAL")

    def test_unknown_event_name_is_manual(self):
        self.assertEqual(CONFORMANCE.workflow_trigger_events("name: ci\non: not_a_real_github_event\njobs: {}\n")[0], "MANUAL")

    def test_schedule_event_is_recognised(self):
        source = "name: ci\non:\n  schedule:\n    - cron: '0 9 * * 1'\njobs: {}\n"
        status, events, _ = CONFORMANCE.workflow_trigger_events(source)
        self.assertEqual(status, "PASS")
        self.assertEqual(events, {"schedule"})

    def test_schedule_is_not_a_risky_trigger(self):
        source = "name: ci\non:\n  schedule:\n    - cron: '0 9 * * 1'\njobs: {}\n"
        events = CONFORMANCE.triggers(source)
        self.assertFalse(events.intersection(CONFORMANCE.RISKY))


if __name__ == "__main__":
    unittest.main()

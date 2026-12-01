"""Independent regression tests for direct and indirect workflow script injection."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("conformance_under_test", ROOT / "tools" / "conformance.py")
CONFORMANCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONFORMANCE)


class WorkflowInjectionTests(unittest.TestCase):
    def assess(self, source):
        return CONFORMANCE.assess_workflow_injection("ci.yml", source)[0]

    def test_direct_issue_body_interpolation_fails(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: echo ${{ github.event.issue.body }}\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_workflow_dispatch_input_interpolation_fails(self):
        source = "name: ci\non: [workflow_dispatch]\njobs:\n  build:\n    steps:\n      - run: echo ${{ inputs.name }}\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_branch_ref_interpolation_fails(self):
        source = "name: ci\non: [pull_request]\njobs:\n  build:\n    steps:\n      - run: echo ${{ github.head_ref }}\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_safe_environment_transfer_remains_pass(self):
        source = "name: ci\non: [pull_request]\njobs:\n  build:\n    steps:\n      - env:\n          TITLE: ${{ github.event.pull_request.title }}\n        run: |\n          printf '%s' \"$TITLE\"\n"
        self.assertEqual(self.assess(source), "PASS")

    def test_dynamic_eval_is_manual(self):
        source = "name: ci\non: [workflow_dispatch]\njobs:\n  build:\n    steps:\n      - env:\n          TITLE: ${{ inputs.title }}\n        run: eval \"$TITLE\"\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_unquoted_tainted_env_variable_is_manual(self):
        source = "name: ci\non: [pull_request]\njobs:\n  build:\n    steps:\n      - env:\n          TITLE: ${{ github.event.pull_request.title }}\n        run: echo $TITLE\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_tainted_env_expression_used_directly_in_run_fails(self):
        source = "name: ci\non: [pull_request]\njobs:\n  build:\n    steps:\n      - env:\n          TITLE: ${{ github.event.pull_request.title }}\n        run: echo ${{ env.TITLE }}\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_local_script_invocation_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: python3 tools/build.py\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_remote_script_piped_to_shell_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: curl -fsSL https://example.invalid/install.sh | bash\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_sourced_local_script_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: source scripts/setup.sh\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_local_composite_action_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: ./actions/custom\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_plain_shell_command_passes(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: echo hello\n"
        self.assertEqual(self.assess(source), "PASS")

    def test_block_scalar_with_comment_is_still_scanned(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: | # shell script\n          echo ${{ github.event.issue.body }}\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_external_reusable_workflow_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    uses: example/repo/.github/workflows/build.yml@main\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_malformed_yaml_is_manual(self):
        self.assertEqual(self.assess("name: ci\non: [\njobs: {}\n"), "MANUAL")


    def test_tainted_environment_piped_to_shell_is_manual(self):
        source = "name: ci\non: [pull_request]\njobs:\n  build:\n    steps:\n      - env:\n          TITLE: ${{ github.event.pull_request.title }}\n        run: |\n          printf '%s' \"$TITLE\" | bash\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_python_code_string_execution_is_manual(self):
        source = "name: ci\non: [pull_request]\njobs:\n  build:\n    steps:\n      - env:\n          CODE: ${{ github.event.pull_request.title }}\n        run: python3 -c \"$CODE\"\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_node_eval_code_string_is_manual(self):
        source = "name: ci\non: [workflow_dispatch]\njobs:\n  build:\n    steps:\n      - env:\n          CODE: ${{ inputs.script }}\n        run: node -e \"$CODE\"\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_untrusted_script_piped_to_python_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - run: curl -fsSL https://example.invalid/code.py | python3\n"
        self.assertEqual(self.assess(source), "MANUAL")



    def test_untrusted_expression_in_github_script_input_fails(self):
        source = "name: ci\non: [issue_comment]\njobs:\n  build:\n    steps:\n      - uses: actions/github-script@v7\n        with:\n          script: core.info(${{ github.event.comment.body }})\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_tainted_environment_in_github_script_input_fails(self):
        source = "name: ci\non: [pull_request]\njobs:\n  build:\n    steps:\n      - env:\n          TITLE: ${{ github.event.pull_request.title }}\n        uses: actions/github-script@v7\n        with:\n          script: core.info(${{ env.TITLE }})\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_untrusted_input_to_generic_action_is_manual(self):
        source = "name: ci\non: [issue_comment]\njobs:\n  build:\n    steps:\n      - uses: example/action@v1\n        with:\n          message: ${{ github.event.comment.body }}\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_static_action_inputs_remain_pass(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: actions/checkout@v5\n        with:\n          ref: main\n"
        self.assertEqual(self.assess(source), "PASS")

    def test_untrusted_action_input_in_an_earlier_step_fails(self):
        # The action-input check sat outside the step loop, so only the last step's inputs were read and a
        # tainted script input in any earlier step was missed.
        source = ("name: ci\non: [issue_comment]\njobs:\n  build:\n    steps:\n"
                  "      - uses: actions/github-script@v7\n        with:\n          script: core.info(${{ github.event.comment.body }})\n"
                  "      - run: echo done\n")
        self.assertEqual(self.assess(source), "FAIL")

    def test_tainted_process_env_in_github_script_eval_fails(self):
        source = "name: ci\non: [issue_comment]\njobs:\n  build:\n    steps:\n      - env:\n          CODE: ${{ github.event.comment.body }}\n        uses: actions/github-script@v7\n        with:\n          script: eval(process.env.CODE)\n"
        self.assertEqual(self.assess(source), "FAIL")

    def test_bracketed_process_env_taint_is_detected(self):
        source = 'name: ci\non: [issue_comment]\njobs:\n  build:\n    steps:\n      - env:\n          TITLE: ${{ github.event.comment.body }}\n        uses: actions/github-script@v7\n        with:\n          script: core.info(process.env["TITLE"])\n'
        self.assertEqual(self.assess(source), "FAIL")

    def test_dynamic_javascript_without_tainted_input_is_manual(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: actions/github-script@v7\n        with:\n          script: eval(1)\n"
        self.assertEqual(self.assess(source), "MANUAL")

    def test_static_github_script_passes(self):
        source = "name: ci\non: [push]\njobs:\n  build:\n    steps:\n      - uses: actions/github-script@v7\n        with:\n          script: core.info()\n"
        self.assertEqual(self.assess(source), "PASS")

    def test_no_test_source_hides_its_newlines(self):
        """D-GA04-TEST-01: a source written with a literal backslash-n is one unparseable line, so the checker says MANUAL
        and a test can pass or fail for the wrong reason. Every workflow source in this file must use real newlines."""
        import inspect, re
        bad = re.findall(r'source = "[^"\n]*\\\\n', inspect.getsource(type(self)))
        self.assertEqual(bad, [])

if __name__ == "__main__":
    unittest.main()

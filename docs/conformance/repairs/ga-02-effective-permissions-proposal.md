# Conformance checker repair proposal — GA-02 permissions

## Confirmed defect
The checker currently searches workflow text for a top-level `permissions:` and rejects `permissions: write-all`. This is a structural heuristic, not an evaluation of GitHub Actions effective token permissions. It can misclassify job-scoped permissions, miss YAML variants/quoting/anchors, and does not reason about reusable workflow permission propagation or repository/org defaults.

## Required correction
- Parse workflow YAML with a maintained YAML parser where possible; no regex-only permission parsing.
- Inspect workflow-level and job-level `permissions` blocks and compute the effective permission context for each job (including default/inherited semantics where the GitHub Actions policy allows).
- Treat `permissions: write-all`, wildcard/unknown permission values, invalid YAML, unsupported constructs, and ambiguous inherited context as FAIL or MANUAL (never PASS).
- Recognize valid job-level least-privilege declarations; do not fail solely because a workflow has permissions scoped only at job level. Policy may separately recommend workflow-level `permissions: {}` defaults, but do not conflate recommendation with validity.
- Audit reusable workflows and called workflows: document the limits of what can be determined locally; unverified external workflow permission context stays MANUAL.
- Evidence strings must show the workflow and each job's evaluated permissions. Preserve parser errors and uncertainty in output.

## Regression scenarios
1. Explicit top-level `permissions: contents: read` => accepted as constrained (subject to validation).
2. Job-level `permissions: contents: read` => evaluated as scoped; not automatically FAIL because top-level absent.
3. `permissions: write-all` => FAIL.
4. Job-level `permissions: write-all` => FAIL.
5. Empty top-level `permissions: {}` with job scopes => evaluated with job scopes and defaults.
6. No permissions block => MANUAL/FAIL depending on verified repository policy and documented default; never PASS based on assumptions.
7. Malformed YAML, quoted keys, flow mappings, anchors/aliases and nested blocks => correct parse or explicit MANUAL, not false PASS.
8. Called reusable workflow with unobservable permission context => MANUAL for the affected job.
9. Confirm parser and output artifacts preserve job-by-job status and explain decisions.

## Verification gate
This is a proposed correction only. The checker implementation and tests have not yet been changed or executed for GA-02.

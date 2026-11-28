# GA-02 effective permissions — implementation record

## Confirmed defect
The checker currently searches workflow text for a top-level `permissions:` and rejects `permissions: write-all`. This is a structural heuristic, not an evaluation of GitHub Actions effective token permissions. It can misclassify job-scoped permissions, miss YAML variants/quoting/anchors, and does not reason about reusable workflow permission propagation or repository/org defaults.

## Implemented correction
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

## Implemented on the PR branch

- Added a pinned PyYAML 6.0.3 dependency and a safe YAML loader that preserves the on key, supports aliases and rejects duplicate keys.
- Evaluates workflow-level and job-level permissions per job. A job-level declaration overrides the workflow declaration; otherwise the workflow declaration applies.
- Captures the repository's default_workflow_permissions through the read-only metadata script. A verified read-only default is modelled as contents: read and packages: read; a verified write default fails; an unavailable default remains MANUAL.
- write-all fails; read-all and valid scoped mappings are evaluated; unknown scopes, invalid values, malformed YAML and unsupported structures remain MANUAL.
- Independent tests cover workflow/job scopes, write-all, empty mappings, absent settings, read/write repository defaults, malformed YAML, duplicate keys, aliases, unknown scopes and mixed job declarations.

## Limits still requiring review

- This is a local static evaluation of workflow files and the repository default. It does not inspect organisation-level policy, external reusable workflow internals, action implementation behaviour or runtime token use.
- A future permission scope not in the maintained allowlist becomes MANUAL until reviewed.
- The independent GA-02 suite initially exposed a loader defect (BaseLoader did not implement merge flattening). The implementation was changed to SafeLoader with YAML 1.1 boolean resolution disabled; the corrected run is pending. No PASS claim is made until the corrected CI suite succeeds.

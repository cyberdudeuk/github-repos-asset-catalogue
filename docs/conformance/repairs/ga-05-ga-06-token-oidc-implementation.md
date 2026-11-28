# GA-05 and GA-06 token/authentication checker implementation

## GA-05 — personal access tokens

- Workflow YAML is parsed before scanning, so commented-out examples do not create findings.
- Both dot and bracket references in the secrets context are inspected.
- Secret names that indicate personal tokens (PAT, PERSONAL, GH_TOKEN) fail; the built-in GITHUB_TOKEN and GitHub App private-key references are not misclassified.
- Recognisable classic and fine-grained GitHub PAT literal prefixes fail.
- Malformed YAML is MANUAL rather than PASS.
- Independent tests cover dot/bracket syntax, GH_TOKEN, GITHUB_TOKEN, both literal token families, comments and GitHub App private-key references.

## GA-06 — AWS OIDC

- No AWS integration in active workflow YAML is N/A.
- AWS access-key secret references and recognisable hard-coded AKIA identifiers fail.
- AWS integration without verifiable OIDC configuration is MANUAL, not PASS.
- PASS requires every detected AWS workflow to have id-token: write effective for the deploying job and aws-actions/configure-aws-credentials configured with role-to-assume.
- A job-level permissions override is respected; workflow-level id-token: write does not grant OIDC to a job that overrides permissions without it.
- Malformed YAML is MANUAL.
- Independent tests cover no-AWS N/A, AWS use without OIDC, secret and literal long-lived keys, valid OIDC, missing id-token permission and job-level override, and a mixed multi-workflow case where one AWS workflow lacks OIDC.

## Limits

The checks are conservative static analysis. They do not recursively inspect external actions, downloaded scripts or arbitrary local programs. Alternative AWS OIDC implementations are MANUAL until separately supported and tested. GA-01 still checks third-party action SHA pinning, and GA-02 independently checks least-privilege permissions.

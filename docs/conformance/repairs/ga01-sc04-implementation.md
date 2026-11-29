# GA-01 and SC-04 checker hardening

## GA-01 — active workflow action pinning

- Workflow YAML is parsed before action references are assessed; comments no longer create false action findings.
- Both step-level actions and job-level reusable workflows are checked.
- Local actions and GitHub-maintained actions under actions/ or github/ remain exempt. GOV.UK organisation actions are not assumed first-party. Other third-party actions and reusable workflows require a full 40-character commit SHA; Docker actions require an immutable sha256 digest.
- Malformed or empty workflow YAML is MANUAL, not PASS.
- Independent tests cover pinned/unpinned actions, comments, first-party and local actions, reusable workflows and malformed/empty YAML.

## SC-04 — security disclosure routes

- A public repository passes the MUST only when it provides a security contact email.
- GitHub private vulnerability reporting or the Cabinet Office VDP route does not replace the email requirement; it can support a recorded SC-04 exception. Without an email or a working private route, the check fails even if an exception is recorded.
- Private/internal repositories receive N/A; unknown visibility remains MANUAL.
- Independent route tests cover email, GitHub private reporting, Cabinet Office VDP, no-route failure and private-repository N/A.

## Limits

The static checks validate workflow declarations and route references, not runtime behaviour. External action implementations and the live reachability of a VDP endpoint are not independently probed by these checks.

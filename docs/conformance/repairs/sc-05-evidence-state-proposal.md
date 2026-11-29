# Conformance checker repair proposal — SC-05

## Confirmed defect
The current `evaluate()` logic treats missing `third_party_impact` metadata as if third-party impact were possible, but still produces a binary result using only changelog presence, a SemVer-shaped token anywhere in that file, and `has_issues` (defaulting to true). These proxies are insufficient evidence for the GDS Way requirement: when third parties are affected, the repository needs changelog, release notes, known issues and semantic versioning.

## Required correction (fail closed)
- If public visibility cannot be established, SC-05 is MANUAL (the source metadata script must not silently default visibility to public).
- If `third_party_impact` is missing or null: MANUAL with explicit evidence text. Never infer impact.
- If owner evidence explicitly states `third_party_impact: false`: N/A, record this owner assertion in report evidence.
- If `third_party_impact: true`: MANUAL until human-reviewable evidence is provided for each requirement. Presence-only heuristics may be displayed as signals, but must not generate PASS.
- Separate signals for changelog, release notes, known-issues register and semantic-version policy. Don't equate GitHub Issues enabled with known-issues evidence.
- A dated/referenced exception may remain EXCEPTION under the existing exception policy, but must not turn heuristic signals into PASS.

## Regression scenarios
1. Public repo with no impact metadata => SC-05 MANUAL; verdict INCOMPLETE (assuming no other failures).
2. Public repo with `third_party_impact: false` => SC-05 N/A, evidence contains owner assertion.
3. Public repo with `third_party_impact: true`, changelog with a random SemVer token, Issues enabled => SC-05 MANUAL, never PASS.
4. Explicit impact true and one or more missing release/known-issues evidence items => MANUAL with each missing item enumerated.
5. All candidate files present, but no evidence review attestation => MANUAL.
6. Private repo => SC-05 N/A, not a public-publishing rule.
7. Missing or malformed impact metadata => MANUAL; checker must not crash or default optimistic.
8. Report generation and JSON output must preserve status and detailed reason consistently.

## Proposed metadata schema
```json
{
  "visibility": "public",
  "third_party_impact": true,
  "third_party_impact_evidence": {
    "reviewed": "YYYY-MM-DD",
    "reference": "owner-confirmed decision record URL or repository path"
  },
  "release_evidence_review": {
    "reviewed": "YYYY-MM-DD",
    "reference": "review record path/URL",
    "changelog": "CHANGELOG.md",
    "release_notes": "release notes path or URL",
    "known_issues": "known-issues path or URL",
    "semantic_versioning": "version policy reference"
  }
}
```

The checker should validate shape/required keys, but human evidence review remains MANUAL unless the source and policy explicitly support automated verification. Do not claim that file existence proves completeness or truth.

## Verification gate
No source-code implementation or test execution has been performed in this proposal. It is a repair specification only; implementation remains outstanding.

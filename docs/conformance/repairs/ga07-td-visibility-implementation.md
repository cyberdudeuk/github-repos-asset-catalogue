# GA-07, TD-01 to TD-03, and visibility/handling checker implementation

## GA-07 — CODEOWNERS coverage

- Uses GitHub's CODEOWNERS precedence: .github/CODEOWNERS, root CODEOWNERS, then docs/CODEOWNERS.
- Recognises only broad patterns that cover all workflow files (global ownership, .github/, or .github/workflows/ coverage).
- Partial workflow-only patterns become MANUAL; no relevant ownership pattern fails.
- Tests cover broad patterns, partial patterns, missing coverage and file precedence.

## TD-01 to TD-03 — dependency update policy

- Dependabot YAML and Renovate JSON are parsed, not scanned for matching words in comments.
- Dependabot must declare version 2, a non-empty updates list, and required ecosystem, directory and schedule fields for each update entry.
- Every Dependabot update entry must have a positive cooldown: default-days, or all three semver-major/minor/patch day values. Partial category coverage is MANUAL.
- Every Dependabot update entry must set open-pull-requests-limit to at least 10; the GitHub default of 5 is treated as a failure.
- Renovate must declare a positive global minimumReleaseAge and prConcurrentLimit of at least 10. Package-rule-only age settings are MANUAL because universal coverage is not established; nested overrides are checked for zero/invalid values.
- Malformed YAML/JSON or unsupported values are MANUAL.
- Tests cover valid and malformed configurations, comments, missing cooldowns/limits, incomplete category coverage, zero/invalid ages, nested overrides and missing configuration.

## Visibility and handling

- Missing or unrecognised repository visibility is MANUAL for public/private applicability checks; it is never silently assumed public.
- HANDLING_INSTRUCTIONS.md must be non-empty for private/internal repositories. Public repositories receive N/A for this private-handling check.
- Tests cover unknown visibility, empty/non-empty instructions and public applicability.

## Limits

The checker still does not prove that every CODEOWNERS glob behaves as GitHub's implementation for every possible escaped-space or nested pattern; complex/partial cases are MANUAL. Renovate package-rule-only minimum-age coverage remains MANUAL. Owner/security decisions and runtime verification remain outside static analysis.

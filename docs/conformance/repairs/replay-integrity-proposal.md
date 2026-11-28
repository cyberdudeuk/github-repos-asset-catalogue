# Canonical replay integrity repair proposal

## Confirmed gap
The replay verifier currently compares generated `checks` and `verdict` in result.json, and repository name. It copies four outputs (report.md, result.json, badge.svg, badge.json) into the canonical-output directory but does not compare all four byte-for-byte to committed canonical artifacts, nor cross-check report, badge JSON and badge SVG consistency. The replay therefore confirms only a subset of output integrity.

## Proposed controls
- Generate outputs in a clean temporary tree and avoid copying generated artifacts into source evidence directories before comparison.
- Compare all four canonical output files using SHA-256 digests and byte comparison against committed expectations.
- Validate JSON structure and check-count/status consistency between result and report; confirm badge label/message/color matches verdict and totals; verify SVG accessible name/title/text and colour against badge.json.
- Keep explicit source commit SHAs and checker SHA in replay metadata; verify detached checkout resolves exactly to requested SHA.
- Validate metadata and source repo identifiers against expected targets.
- Preserve report and outputs as artifacts only after successful comparisons; use failure on missing or extra files.
- Report per-file digest/size and mismatch details for forensic evidence.

## Gate
Proposal only; implementation and regression execution outstanding.

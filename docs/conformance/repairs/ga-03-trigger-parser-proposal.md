# GA-03 YAML trigger assessment — implementation record

## Confirmed limits
The current trigger extraction uses regex-based parsing of the `on` key and has some tested mapping and flow cases. It is not a full YAML parser and can be fooled by comments, quoted keys, aliases, nested structures, malformed YAML, and unusual formatting. The presence of a trigger name in a regex result does not prove the workflow trigger semantics are correct.

## Implemented correction
- Parse YAML using a proper parser and account for YAML 1.1/1.2 `on` key interpretation.
- Assess actual event names and event-specific configuration, not token presence.
- Preserve mapping, list, flow, quoted-key, and anchor semantics; explicitly test all supported shapes.
- Malformed/unsupported YAML must be reported as FAIL (invalid workflow) or MANUAL when parser limitations prevent reliable interpretation; never PASS.
- Separate a risky-event finding from whether it is actually exploitable: `pull_request_target`, `workflow_run`, `issue_comment`, and similar triggers require security-context review of checkout, secrets, write permissions, and untrusted inputs.
- Provide per-file trigger evidence and parser error detail.

## Independent regression cases
mapping-form, list-form, flow-form, quoted `on`, YAML 1.1 boolean behavior, comments, anchors/aliases, nested event config, invalid YAML, benign events, risky events and event configurations.

## Implemented on the PR branch

- Replaced regex trigger extraction with the same safe YAML parser used for GA-02, preserving quoted/plain on, list, mapping, flow mapping, comments and aliases.
- Added an allowlist of recognised GitHub Actions event names. Unknown event names and unsupported shapes become MANUAL rather than being treated as safe.
- Missing or empty trigger declarations fail; malformed YAML, duplicate keys and ambiguous shapes become MANUAL.
- GA-03 reports risky events separately from parse uncertainty; risky events continue to require a documented security decision.

The independent suite covers mapping/list/flow forms, quoted on, YAML 1.1 boolean-resolution behaviour, comments, aliases, missing/malformed/duplicate declarations, unknown event names and risky triggers. The corrected loader and both new suites are awaiting a complete CI result.

## Limits still requiring review

This parses trigger declarations but does not determine exploitability. pull_request_target, workflow_run, issue_comment and other risky contexts still need a separate review of checkout refs, token permissions, secrets, untrusted data flow and called workflows.

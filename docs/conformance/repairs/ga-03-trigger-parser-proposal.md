# GA-03 trigger assessment repair proposal

## Confirmed limits
The current trigger extraction uses regex-based parsing of the `on` key and has some tested mapping and flow cases. It is not a full YAML parser and can be fooled by comments, quoted keys, aliases, nested structures, malformed YAML, and unusual formatting. The presence of a trigger name in a regex result does not prove the workflow trigger semantics are correct.

## Proposed correction
- Parse YAML using a proper parser and account for YAML 1.1/1.2 `on` key interpretation.
- Assess actual event names and event-specific configuration, not token presence.
- Preserve mapping, list, flow, quoted-key, and anchor semantics; explicitly test all supported shapes.
- Malformed/unsupported YAML must be reported as FAIL (invalid workflow) or MANUAL when parser limitations prevent reliable interpretation; never PASS.
- Separate a risky-event finding from whether it is actually exploitable: `pull_request_target`, `workflow_run`, `issue_comment`, and similar triggers require security-context review of checkout, secrets, write permissions, and untrusted inputs.
- Provide per-file trigger evidence and parser error detail.

## Test cases
mapping-form, list-form, flow-form, quoted `on`, YAML 1.1 boolean behavior, comments, anchors/aliases, nested event config, invalid YAML, benign events, risky events and event configurations.

## Gate
Proposal only; implementation and regression execution outstanding.

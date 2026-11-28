# GA-04 workflow injection analysis — implementation record

## Confirmed limitations
Current analysis is regex-based and inspects extracted `run:` lines/blocks. It can identify direct interpolations and some multiline cases, but it is not a shell or GitHub expression parser. It does not comprehensively trace data through environment variables, local scripts, composite actions, reusable workflows, or indirect command construction. It must not be presented as proof of injection absence.

## Implemented correction
- Rename/report the result as a static heuristic unless an AST/taint engine actually supports the claim.
- Use a YAML parser to identify script blocks accurately.
- Inspect referenced local scripts and composite actions; resolve reusable workflow references where safely available and pin/record external dependencies.
- Distinguish direct interpolation inside `run:` from safe environment-variable transfer; evaluate quoting and shell context cautiously.
- Provide warnings and MANUAL for unsupported constructs or external code paths; false-positive and false-negative limits must be explicit.
- Add fixtures for direct interpolation, env transfer, indirect scripts, multiline commands, expression contexts, comments, quoting, composite actions, and reusable workflow boundaries.

## Implemented on the PR branch

- Expanded direct untrusted-expression detection to all github.event payload fields, github.ref/head_ref/base_ref and workflow inputs when interpolated directly into run commands.
- Parses workflow YAML structurally to extract actual step run scripts, including block scalars with trailing comments.
- Added MANUAL outcomes for dynamic shell execution (eval/exec or shell -c), local/remote script invocation without recursive analysis, local composite actions and called reusable workflows that are not recursively inspected.
- Tracks workflow-, job- and step-level env values sourced from untrusted event/input expressions. Direct env-context interpolation into run fails; unquoted tainted-variable use is MANUAL; ordinary quoted data use remains PASS.
- Malformed YAML is MANUAL for this assessment.
- Added independent regression tests for direct event data, workflow inputs, branch refs, safe env transfer, eval, local scripts, sourced scripts, remote scripts piped to a shell, local composite actions, external reusable workflows, block-scalar comments, tainted env flows, quoted/unquoted expansions, benign commands and malformed YAML.

## Limits still requiring review

This remains a bounded static heuristic, not a shell AST or taint engine. It does not trace data through external actions, remote scripts, dynamically constructed filenames, all shell dialects, environment-variable indirection or arbitrary helper programs. Such patterns must be manually reviewed; the checker must not describe the result as proof that injection is impossible. The GA-04 suite and complete CI run are pending.

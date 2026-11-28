# GA-04 injection analysis repair proposal

## Confirmed limitations
Current analysis is regex-based and inspects extracted `run:` lines/blocks. It can identify direct interpolations and some multiline cases, but it is not a shell or GitHub expression parser. It does not comprehensively trace data through environment variables, local scripts, composite actions, reusable workflows, or indirect command construction. It must not be presented as proof of injection absence.

## Proposed correction
- Rename/report the result as a static heuristic unless an AST/taint engine actually supports the claim.
- Use a YAML parser to identify script blocks accurately.
- Inspect referenced local scripts and composite actions; resolve reusable workflow references where safely available and pin/record external dependencies.
- Distinguish direct interpolation inside `run:` from safe environment-variable transfer; evaluate quoting and shell context cautiously.
- Provide warnings and MANUAL for unsupported constructs or external code paths; false-positive and false-negative limits must be explicit.
- Add fixtures for direct interpolation, env transfer, indirect scripts, multiline commands, expression contexts, comments, quoting, composite actions, and reusable workflow boundaries.

## Gate
Proposal only; implementation and regression execution outstanding.

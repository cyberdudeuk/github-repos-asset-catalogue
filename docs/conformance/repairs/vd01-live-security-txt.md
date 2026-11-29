# VD-01 published security.txt verification

A repository file is not proof that a Pages site publishes the same file. VD-01 now distinguishes:
- no Pages site: N/A;
- unknown Pages status: MANUAL;
- Pages enabled but no repository security.txt pointing to the Cabinet Office VDP route: FAIL;
- a repository security.txt with the right route but no live verification: MANUAL;
- PASS only when the metadata collector fetches the published /.well-known/security.txt or /security.txt from the repository Pages URL, confirms the VDP route, and records the exact URL plus a SHA-256 digest that must match the repository source file.

The read-only metadata script uses the GitHub Pages API and curl. A failed API request, unavailable network, missing file or non-matching VDP contact leaves the check MANUAL or FAIL; it is never inferred from repository-file presence alone.

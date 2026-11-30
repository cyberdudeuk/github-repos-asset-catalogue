# What the starter pack meets, and what it leaves to others

Self-assessed. This is our reading of each standard, not an audit or a statement by any standard's owner.
**V** means the reference was checked at its source on 30 November 2026; **K** means it was not re-checked this time.

## Standards used

| Standard | Owner | Status | Checked |
|---|---|---|---|
| [GDS Way](https://gds-way.digital.cabinet-office.gov.uk/) (licensing page reviewed 18 August 2026) | GDS | Expected practice for GDS teams | V |
| [Software Security Code of Practice](https://www.gov.uk/government/publications/software-security-code-of-practice) (May 2025, updated 15 January 2026): 14 principles in four themes | DSIT and NCSC | Voluntary; NCSC does not expect open source developers to adapt it | V |
| [Open Source Project Security Baseline](https://baseline.openssf.org/) (version 2026.08.28) | OpenSSF | Three maturity levels; maps to the EU Cyber Resilience Act and NIST SSDF | V |
| [Standard for Public Code](https://standard.publiccode.net/) | Foundation for Public Code | Draft, heading for 1.0 | V |
| [publiccode.yml](https://yml.publiccode.tools/) | publiccode.yml community (started by Italy) | Version 0.4 | V |
| [Digital Public Goods Standard](https://digitalpublicgoods.net/standard) | Digital Public Goods Alliance (UN-endorsed) | Nine indicators | V |
| Technology Code of Practice, Secure by Design | DSIT (formerly CDDO) | Central government | K |

## Item by item

NCSC themes: 1 Secure design and development, 2 Build environment security, 3 Secure deployment and maintenance,
4 Communication with customers. The theme for each item is our reading.

| Item | GDS Way | NCSC theme | OSPS Baseline | Standard for Public Code |
|---|---|---|---|---|
| `CONTRIBUTING.md`, including the AI-assistance rule | Use GitHub; code review | 1 | OSPS-GV-03.01 | Welcome contributors; Make contributing easy |
| `SECURITY.md`: two private routes, 5-working-day acknowledgement | Vulnerability disclosure | 4 | OSPS-VM-01.01, VM-02.01, VM-03.01 | K |
| Issue forms with a linked privacy notice | K | 4 | OSPS-DO-02.01, GV-02.01 | Make contributing easy |
| Pull request template | Code review | 1 | OSPS-QA-03.01 (with the ruleset) | Require review of contributions |
| CodeQL templates (pinned, least privilege, no persisted credentials) | Use code scanning | 1, 2 | OSPS-BR-01.03 | K |
| Dependency review template | Manage dependencies | 1, 3 | K | K |
| Scorecard template | K | 3 | Independent evidence for several controls | K |
| `dependabot.yml` with a 7-day cooldown | Manage dependencies | 2, 3 | K | K |
| `LICENCE` (MIT, Crown Copyright (Government Digital Service)) | Licensing: file name, title, copyright line | none | K | Publish with an open license |
| Template README: what it is for, do no harm | Documentation | 1 | OSPS-DO-01 (K) | Bundle policy and source code; Document codebase objectives |
| `CODEOWNERS` | Code review | 1 | K | Require review of contributions |
| `CHANGELOG.md`, ADR 0001 | Document decisions | 3 | K | Maintain version control |
| `publiccode.yml` | Make code findable (K) | none | OSPS-QA-04.01 (catalogue of codebases) | Make the codebase reusable and portable |
| Default-branch ruleset (setting, step 3) | Protect branches (K) | 2 | OSPS-AC-03.01, AC-03.02, QA-03.01 | Maintain version control |
| Secret scanning and push protection (setting) | Do not commit secrets | 2 | K | Code in the open (safely) |
| Private vulnerability reporting (setting) | Vulnerability disclosure | 4 | OSPS-VM-03.01 | K |

## Not covered by this pack

Each needs a decision or a different artefact. None can be met by a file that every repository inherits.

| Gap | Why it is not here | Where it belongs |
|---|---|---|
| Software bill of materials and build provenance for releases | Only repositories that publish releases need them | The repository's release workflow |
| Archiving releases to Software Heritage (France's practice) (K) | An organisation choice | gds-dtx engineering standards |
| A UK code inventory like the US `code.json` under the SHARE IT Act, covering private repositories too | Needs a cross-government owner | Repository catalogues, including this one |
| Accessibility statement, privacy impact assessment, algorithmic transparency record | Only for services, personal data or algorithmic tools | The service's own repository |
| EU Cyber Resilience Act reporting | Non-monetised free and open source software is outside it, so it rarely applies | Only if a repository becomes part of a product sold in the EU |

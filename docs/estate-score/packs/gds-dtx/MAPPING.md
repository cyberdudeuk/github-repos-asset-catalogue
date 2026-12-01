# What the starter pack meets, and what it leaves to others

Self-assessed. This is our reading of each standard, not an audit or a statement by any standard's owner.
Each standard says whether it was checked at its source on 30 November 2026. In the tables, a reference followed
by (K) was not re-checked this time.

## Standards used

| Standard | Owner | Status |
|---|---|---|
| [GDS Way](https://gds-way.digital.cabinet-office.gov.uk/) (licensing page reviewed 18 August 2026) (checked) | GDS | Expected practice for GDS teams |
| [Software Security Code of Practice](https://www.gov.uk/government/publications/software-security-code-of-practice) (May 2025, updated 15 January 2026): 14 principles in four themes (checked) | DSIT and NCSC | Voluntary; NCSC does not expect open source developers to adapt it |
| [Open Source Project Security Baseline](https://baseline.openssf.org/) (version 2026.08.28) (checked) | OpenSSF | Three maturity levels; maps to the EU Cyber Resilience Act and NIST SSDF |
| [Standard for Public Code](https://standard.publiccode.net/) (checked) | Foundation for Public Code | Draft, heading for 1.0 |
| [publiccode.yml](https://yml.publiccode.tools/) (checked) | publiccode.yml community (started by Italy) | Version 0.4 |
| [Digital Public Goods Standard](https://digitalpublicgoods.net/standard) (checked) | Digital Public Goods Alliance (UN-endorsed) | Nine indicators |
| Technology Code of Practice, Secure by Design (not re-checked) | DSIT (formerly CDDO) | Central government |

## Item by item

Two tables, so each stays readable on a narrow screen. "Not mapped" means we found no clear match in that
standard. The NCSC theme for each item is our reading.

### UK government guidance

| Item | GDS Way | NCSC theme |
|---|---|---|
| `CONTRIBUTING.md`, including the AI-assistance rule | Use GitHub; code review | Secure design and development |
| `SECURITY.md`: two private routes, 5-working-day acknowledgement | Vulnerability disclosure | Communication with customers |
| Issue forms with a linked privacy notice | Not mapped | Communication with customers |
| Pull request template | Code review | Secure design and development |
| CodeQL templates (pinned, least privilege, no persisted credentials) | Use code scanning | Secure design and development; Build environment security |
| Dependency review template | Manage dependencies | Secure design and development; Secure deployment and maintenance |
| Scorecard template | Not mapped | Secure deployment and maintenance |
| `dependabot.yml` with a 7-day cooldown | Manage dependencies | Build environment security; Secure deployment and maintenance |
| `LICENCE` (MIT, Crown Copyright (Government Digital Service)) | Licensing: file name, title, copyright line | Not mapped |
| Template README: what it is for, do no harm | Documentation | Secure design and development |
| `CODEOWNERS` | Code review | Secure design and development |
| `CHANGELOG.md`, ADR 0001 | Document decisions | Secure deployment and maintenance |
| `publiccode.yml` | Make code findable (K) | Not mapped |
| Default-branch ruleset (setting, step 3) | Protect branches (K) | Build environment security |
| Secret scanning and push protection (setting) | Do not commit secrets | Build environment security |
| Private vulnerability reporting (setting) | Vulnerability disclosure | Communication with customers |

### Open source standards

| Item | OpenSSF baseline | Standard for Public Code |
|---|---|---|
| `CONTRIBUTING.md`, including the AI-assistance rule | OSPS-GV-03.01 | Welcome contributors; Make contributing easy |
| `SECURITY.md`: two private routes, 5-working-day acknowledgement | OSPS-VM-01.01, VM-02.01, VM-03.01 | Not mapped |
| Issue forms with a linked privacy notice | OSPS-DO-02.01, GV-02.01 | Make contributing easy |
| Pull request template | OSPS-QA-03.01 (with the ruleset) | Require review of contributions |
| CodeQL templates (pinned, least privilege, no persisted credentials) | OSPS-BR-01.03 | Not mapped |
| Dependency review template | Not mapped | Not mapped |
| Scorecard template | Independent evidence for several controls | Not mapped |
| `dependabot.yml` with a 7-day cooldown | Not mapped | Not mapped |
| `LICENCE` (MIT, Crown Copyright (Government Digital Service)) | Not mapped | Publish with an open license |
| Template README: what it is for, do no harm | OSPS-DO-01 (K) | Bundle policy and source code; Document codebase objectives |
| `CODEOWNERS` | Not mapped | Require review of contributions |
| `CHANGELOG.md`, ADR 0001 | Not mapped | Maintain version control |
| `publiccode.yml` | OSPS-QA-04.01 (catalogue of codebases) | Make the codebase reusable and portable |
| Default-branch ruleset (setting, step 3) | OSPS-AC-03.01, AC-03.02, QA-03.01 | Maintain version control |
| Secret scanning and push protection (setting) | Not mapped | Code in the open (safely) |
| Private vulnerability reporting (setting) | OSPS-VM-03.01 | Not mapped |

## Not covered by this pack

Each needs a decision or a different artefact. None can be met by a file that every repository inherits.

| Gap | Why it is not here | Where it belongs |
|---|---|---|
| Software bill of materials and build provenance for releases | Only repositories that publish releases need them | The repository's release workflow |
| Archiving releases to Software Heritage (France's practice) (K) | An organisation choice | gds-dtx engineering standards |
| A UK code inventory like the US `code.json` under the SHARE IT Act, covering private repositories too | Needs a cross-government owner | Repository catalogues, including this one |
| Accessibility statement, privacy impact assessment, algorithmic transparency record | Only for services, personal data or algorithmic tools | The service's own repository |
| EU Cyber Resilience Act reporting | Non-monetised free and open source software is outside it, so it rarely applies | Only if a repository becomes part of a product sold in the EU |

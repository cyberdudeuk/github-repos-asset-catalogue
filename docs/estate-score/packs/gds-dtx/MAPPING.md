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

A list rather than a table, so it reads on any screen. "Not mapped" means we found no clear match in that standard.
The NCSC theme for each item is our reading.

**`CONTRIBUTING.md`, including the AI-assistance rule**
- GDS Way: Use GitHub; code review
- NCSC theme: Secure design and development
- OpenSSF baseline: OSPS-GV-03.01
- Standard for Public Code: Welcome contributors; Make contributing easy

**`SECURITY.md`: two private routes, 5-working-day acknowledgement**
- GDS Way: Vulnerability disclosure
- NCSC theme: Communication with customers
- OpenSSF baseline: OSPS-VM-01.01, VM-02.01, VM-03.01
- Standard for Public Code: Not mapped

**Issue forms with a linked privacy notice**
- GDS Way: Not mapped
- NCSC theme: Communication with customers
- OpenSSF baseline: OSPS-DO-02.01, GV-02.01
- Standard for Public Code: Make contributing easy

**Pull request template**
- GDS Way: Code review
- NCSC theme: Secure design and development
- OpenSSF baseline: OSPS-QA-03.01 (with the ruleset)
- Standard for Public Code: Require review of contributions

**CodeQL templates (pinned, least privilege, no persisted credentials)**
- GDS Way: Use code scanning
- NCSC theme: Secure design and development; Build environment security
- OpenSSF baseline: OSPS-BR-01.03
- Standard for Public Code: Not mapped

**Dependency review template**
- GDS Way: Manage dependencies
- NCSC theme: Secure design and development; Secure deployment and maintenance
- OpenSSF baseline: Not mapped
- Standard for Public Code: Not mapped

**Scorecard template**
- GDS Way: Not mapped
- NCSC theme: Secure deployment and maintenance
- OpenSSF baseline: Independent evidence for several controls
- Standard for Public Code: Not mapped

**`dependabot.yml` with a 7-day cooldown**
- GDS Way: Manage dependencies
- NCSC theme: Build environment security; Secure deployment and maintenance
- OpenSSF baseline: Not mapped
- Standard for Public Code: Not mapped

**`LICENCE` (MIT, Crown Copyright (Government Digital Service))**
- GDS Way: Licensing: file name, title, copyright line
- NCSC theme: Not mapped
- OpenSSF baseline: Not mapped
- Standard for Public Code: Publish with an open license

**Template README: what it is for, do no harm**
- GDS Way: Documentation
- NCSC theme: Secure design and development
- OpenSSF baseline: OSPS-DO-01 (K)
- Standard for Public Code: Bundle policy and source code; Document codebase objectives

**`CODEOWNERS`**
- GDS Way: Code review
- NCSC theme: Secure design and development
- OpenSSF baseline: Not mapped
- Standard for Public Code: Require review of contributions

**`CHANGELOG.md`, ADR 0001**
- GDS Way: Document decisions
- NCSC theme: Secure deployment and maintenance
- OpenSSF baseline: Not mapped
- Standard for Public Code: Maintain version control

**`publiccode.yml`**
- GDS Way: Make code findable (K)
- NCSC theme: Not mapped
- OpenSSF baseline: OSPS-QA-04.01 (catalogue of codebases)
- Standard for Public Code: Make the codebase reusable and portable

**Default-branch ruleset (setting, step 3)**
- GDS Way: Protect branches (K)
- NCSC theme: Build environment security
- OpenSSF baseline: OSPS-AC-03.01, AC-03.02, QA-03.01
- Standard for Public Code: Maintain version control

**Secret scanning and push protection (setting)**
- GDS Way: Do not commit secrets
- NCSC theme: Build environment security
- OpenSSF baseline: Not mapped
- Standard for Public Code: Code in the open (safely)

**Private vulnerability reporting (setting)**
- GDS Way: Vulnerability disclosure
- NCSC theme: Communication with customers
- OpenSSF baseline: OSPS-VM-03.01
- Standard for Public Code: Not mapped

## Not covered by this pack

Each needs a decision or a different artefact. None can be met by a file that every repository inherits.

| Gap | Why it is not here | Where it belongs |
|---|---|---|
| Software bill of materials and build provenance for releases | Only repositories that publish releases need them | The repository's release workflow |
| Archiving releases to Software Heritage (France's practice) (K) | An organisation choice | gds-dtx engineering standards |
| A UK code inventory like the US `code.json` under the SHARE IT Act, covering private repositories too | Needs a cross-government owner | Repository catalogues, including this one |
| Accessibility statement, privacy impact assessment, algorithmic transparency record | Only for services, personal data or algorithmic tools | The service's own repository |
| EU Cyber Resilience Act reporting | Non-monetised free and open source software is outside it, so it rarely applies | Only if a repository becomes part of a product sold in the EU |

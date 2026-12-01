# Repository Excellence Score: results

Scored on 2026-11-29 with [`tools/estate_score.py`](../../tools/estate_score.py). 433 repositories scored (403 live, 30 archived); 56 could not be read (renamed, deleted or private). Every figure below is generated from [`scores.json`](scores.json) and [`own-scores.json`](own-scores.json) by [`tools/estate_summary.py`](../../tools/estate_summary.py).

## By organisation (live repositories)

| Organisation | Repositories | Mean score | Median | Meet their target | Exemplar | Strong | Sound | Developing | At risk |
|---|---|---|---|---|---|---|---|---|---|
| gds-dtx | 34 | 41.7 | 42.6 | 1 | 0 | 1 | 3 | 14 | 16 |
| co-cddo (being deprecated) | 117 | 46.5 | 44.2 | 3 | 0 | 4 | 24 | 40 | 49 |
| alphagov (GOV.UK register) | 131 | 63.8 | 66.3 | 5 | 1 | 7 | 92 | 25 | 6 |
| cyberdudeuk (this estate) | 30 | 85.6 | 86.0 | 16 | 13 | 13 | 3 | 1 | 0 |
| Other public-sector organisations in the catalogue | 91 | 55.3 | 53.7 | 2 | 0 | 14 | 23 | 42 | 12 |

Archived repositories retired properly (archived, README says so, licence kept): 10 of 30.

## Most common gaps (live repositories)

| Check | Points | Repositories failing | Share | What to do | Standard |
|---|---|---|---|---|---|
| DG-05 Machine-readable metadata | 2 | 376 | 93% | Add publiccode.yml or CITATION.cff so catalogues can harvest it | GDSW |
| CH-05 Issue forms or templates (own or organisation default) | 3 | 348 | 86% | Add issue forms (bug, idea, question) here or in the organisation's .github repository | GH |
| DG-04 Decision records | 2 | 344 | 85% | Record significant decisions as ADRs in docs/adr/ | GDSW |
| DG-02 Change log or release notes | 3 | 334 | 82% | Add CHANGELOG.md and record each release | GDSW |
| DG-03 Code owners declared | 4 | 333 | 82% | Add .github/CODEOWNERS naming the owning team | GH, GDSW |
| CH-02 Contributing guide (own or organisation default) | 4 | 319 | 79% | Add CONTRIBUTING.md here or in the organisation's .github repository | GH |
| DG-01 Documentation beyond the README | 4 | 262 | 65% | Add a docs/ folder or documentation site, split into tutorials, how-to, reference and explanation | GDSW |
| SH-04 Actions pinned to a commit | 4 | 243 | 60% | Pin every 'uses:' to a full commit SHA with the version in a comment | OSSF Pinned-Dependencies, GDSW |
| FD-04 README says how to get help or contribute | 4 | 198 | 49% | Add a 'Get help' or 'Contributing' line linking to the issue form or contributing guide | GH |
| AL-03 Ownership declared | 3 | 191 | 47% | Name the owning team or role in the README or CODEOWNERS | DTX, CHAOSS |
| SH-01 Dependency updates automated | 7 | 190 | 47% | Add .github/dependabot.yml for every package ecosystem used, including github-actions | OSSF Dependency-Update-Tool, GDSW |
| CH-03 Code of conduct (own or organisation default) | 3 | 173 | 42% | Add CODE_OF_CONDUCT.md here or in the organisation's .github repository | GH |
| SH-05 Least-privilege workflow tokens | 4 | 170 | 42% | Declare 'permissions:' (read-only by default) in every workflow | OSSF Token-Permissions, GDSW |
| AL-02 More than one recent author | 5 | 164 | 40% | Give a second person merge rights and record them as a maintainer | CHAOSS bus factor, OSSF Contributors |
| FD-05 README states its status | 4 | 158 | 39% | State whether this is experimental, active, maintained, deprecated or archived | DTX |
| FD-03 README shows how to start | 4 | 143 | 35% | Add a 'Getting started' or 'Usage' section with a first step that works | GDSW |
| SH-02 Continuous integration | 6 | 126 | 31% | Add a workflow that runs the tests and linters on every pull request | OSSF CI-Tests, GDSW |
| AL-01 Changed in the last 12 months | 7 | 116 | 28% | Make a maintenance release, or archive the repository and say so in the README | OSSF Maintained, CHAOSS |
| CH-01 Licence file in the repository | 6 | 110 | 27% | Add a LICENSE file (it cannot be inherited from .github) | GH, OSSF License, GDSW |
| CH-04 Security policy (own or organisation default) | 4 | 76 | 18% | Add SECURITY.md pointing to the vulnerability disclosure route | GH, OSSF Security-Policy, GDSW |
| FD-02 README explains what it is | 4 | 34 | 8% | Open the README with two or three plain sentences on what this is and who it is for | GH, DTX |
| FD-01 README present | 4 | 21 | 5% | Add a README.md | GH |
| SH-06 No secret-bearing files committed | 4 | 6 | 1% | Remove the file, rotate anything it held, and add it to .gitignore | GDSW, DTX |
| SH-03 Code scanning | 5 | 6 | 1% | Add CodeQL (free for public repositories) or the OpenSSF Scorecard action | OSSF SAST, GDSW |

Code scanning could not be seen from outside on 341 repositories (GitHub's built-in CodeQL setup leaves no file); those points are left out of their scores and the owner is asked to confirm.

## Exemplars to copy (live repositories scoring 90 or more)

| Repository | Score | Kind |
|---|---|---|
| [cyberdudeuk/cdo-connect-hub](https://github.com/cyberdudeuk/cdo-connect-hub) | 100.0 | service or library |
| [cyberdudeuk/github-repos-asset-catalogue](https://github.com/cyberdudeuk/github-repos-asset-catalogue) | 100.0 | tool or guidance |
| [cyberdudeuk/dcat-ap-uk](https://github.com/cyberdudeuk/dcat-ap-uk) | 100.0 | service or library |
| [cyberdudeuk/dq-commons](https://github.com/cyberdudeuk/dq-commons) | 100.0 | service or library |
| [cyberdudeuk/ndl-pubsec-mcp](https://github.com/cyberdudeuk/ndl-pubsec-mcp) | 95.0 | service or library |
| [cyberdudeuk/cyberdudeuk.github.io](https://github.com/cyberdudeuk/cyberdudeuk.github.io) | 95.0 | service or library |
| [cyberdudeuk/ai-capability-governance](https://github.com/cyberdudeuk/ai-capability-governance) | 95.0 | service or library |
| [cyberdudeuk/dam-capability-playbooks](https://github.com/cyberdudeuk/dam-capability-playbooks) | 95.0 | tool or guidance |
| [cyberdudeuk/black-mixed-heritage](https://github.com/cyberdudeuk/black-mixed-heritage) | 95.0 | service or library |
| [cyberdudeuk/plainspoken](https://github.com/cyberdudeuk/plainspoken) | 94.0 | service or library |
| [cyberdudeuk/uk-youth-parliament-amplify](https://github.com/cyberdudeuk/uk-youth-parliament-amplify) | 92.0 | service or library |
| [alphagov/govuk-frontend](https://github.com/alphagov/govuk-frontend) | 91.6 | service or library |
| [cyberdudeuk/awards-and-recognition-hub](https://github.com/cyberdudeuk/awards-and-recognition-hub) | 91.0 | service or library |
| [cyberdudeuk/whole-life-360](https://github.com/cyberdudeuk/whole-life-360) | 91.0 | service or library |

## How to read a score

| Band | Score |
|---|---|
| Exemplar | 90 or more |
| Strong | 75 or more |
| Sound | 60 or more |
| Developing | 40 or more |
| At risk | 0 or more |

**Target by kind of repository** (the standard each should strive for; the kind is inferred from the name and description unless the owner declares it):

| Kind | Target | Why |
|---|---|---|
| service or library | Exemplar (90+) | Others build on it, so it should be the example they copy |
| tool or guidance | Strong (75+) | Others use it directly, so it must be easy to start with and to trust |
| infrastructure as code | Strong (75+) | Security and ownership matter more than community files here |
| prototype or experiment | Sound (60+) | Must say it is a prototype and who owns it; full polish is not expected |
| profile or configuration | Sound (60+) | Small by design; needs a clear README and licence |
| archived | Retired properly | Archived on GitHub, and the README says so and points to any successor |

## Limits

- Files only. Settings (branch protection, private vulnerability reporting, rulesets, code scanning default setup) cannot be read without the owner's access; use OpenSSF Scorecard alongside for those.
- So a score of 100 is not a clean bill of health. This catalogue's own score is a case in point: read it alongside its [weekly settings report](https://github.com/cyberdudeuk/github-repos-asset-catalogue/issues?q=label%3Ahealth), which checks the settings the score cannot see.
- A check proves a file or pattern is present, not that it is good. A thin README section passes.
- The kind of repository, and so its target, is inferred and may be wrong; owners can declare it.
- co-cddo's list is from the catalogue's 8 October 2026 listing; alphagov is limited to the repositories in GOV.UK's developer-docs register plus those the catalogue links to; gds-dtx is its 35 public repositories.
- A low score is a to-do list, not a judgement of the team: many repositories predate these practices.

## Scorer defects found and fixed

| Id | Defect | Fix and regression test |
|---|---|---|
| D-RES-01 | READMEs that start people with 'Choose your way in', 'Build and check locally' or 'How it is built and run' failed FD-03 | Start headings widened; tests prove an unrelated heading still fails |
| D-RES-02 | Private repositories failed SH-03 although GitHub code scanning on private repositories needs a paid plan | SH-03 is not applicable on private repositories unless a free scanner runs; test proves a public repository still fails |
| D-RES-03 | Repositories keeping decisions in DECISIONS.md or as numbered ADR ids inside other documents failed DG-04 | Decision logs and two or more ADR ids count; test proves a passing mention does not |
| D-RES-04 | A start written as a lead line ('**Use it:** link', 'Start with HANDOVER.md', '[Open the Hub](...)') failed FD-03 | Lead lines count; test proves prose that merely mentions 'used it' still fails |
| D-RES-05 | Reading up to 400 files per repository made the scan crawl, because each read of a tree-only clone is a fetch | Reads limited to 25 likely documents, including top-level data and site files; test proves ids in data/ still count |
| D-RES-06 | SH-06 judged secret files by name, flagging Rails secrets.yml that reads environment variables and .env.development holding URLs | Files are judged by content (key files, known token formats, literal production secrets); tests cover both directions |
| D-RES-07 | Decision records named docs/arch/adr-001-*.md (alphagov's convention) failed DG-04 | Files named adr-NNN count wherever they sit |
| D-RES-08 | Repositories whose owning team is recorded in a central register (GOV.UK repos.yml) failed AL-03 | A registered owner counts |
| D-RES-09 | Code scanning set up through GitHub settings leaves no file, so outside scans marked it missing | Unknown where settings cannot be seen: left out of the score and the owner asked to confirm |
| D-RES-10 | Where the owner's settings were readable, a repository with CodeQL default setup on still failed SH-03, and the remediation added a duplicate workflow that GitHub rejected | Default setup read from the API counts as code scanning; the duplicate workflow was removed from dam-policy-explorer |
| D-RES-11 | Personal projects the owner runs alone by design were told to find a second maintainer, an action that cannot be taken | Where the owner declares a repository solo by design and it has a continuity note (MAINTAINERS.md), AL-02 is not applicable and listed as an accepted risk; tests cover both directions |
## Per-organisation reports

- [gds-dtx: the new home](gds-dtx.md)
- [co-cddo: before deprecation](co-cddo.md)
- [alphagov: GOV.UK register](alphagov.md)

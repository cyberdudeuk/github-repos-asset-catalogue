# gds-dtx starter pack: meet the estate recipe by default

Two ready-to-use sets of files, so that every gds-dtx repository meets the [Repository Excellence Score](../../README.md)
from its first commit, rather than being fixed one by one later.

| Set | Where it goes | What it does |
|---|---|---|
| [`dotgithub/`](dotgithub/) | the root of `gds-dtx/.github` | Organisation-wide defaults. GitHub shows them in every repository that has no file of its own |
| [`template-repository/`](template-repository/) | a new repository marked as a template, for example `gds-dtx/repository-template` | What a new repository starts with: front-door README, owners, dependency updates, change log, first decision record |

## Why the organisation defaults come first

gds-dtx's `.github` repository already holds a code of conduct, an Open Government Licence and a privacy notice. It has no
contributing guide, security policy or issue forms. Scoring all 34 live gds-dtx repositories with and without complete
defaults (`tools/estate_score.py`, 29 November 2026):

| | Mean score | Developing or At risk |
|---|---|---|
| Today | 41.7 | 30 of 34 |
| With these defaults | 52.3 | 24 of 34 |

That is one pull request to one repository. The same change in co-cddo would take its live mean from 46.5 to 56.2, and in
alphagov from 63.8 to 70.8.

## How to adopt

1. Copy everything in `dotgithub/` into the root of `gds-dtx/.github` (keep the existing `CODE_OF_CONDUCT.md`,
   `LICENCE.md`, `PRIVACY.md` and `profile/`).
2. Create `gds-dtx/repository-template` from `template-repository/`, then tick **Template repository** in its settings.
3. In `gds-dtx/engineering-standards`, point new teams at the template.
4. Re-run the score: `python3 tools/estate_score.py --repos gds-dtx.txt --out out/`.

Nothing here needs a paid GitHub feature. CodeQL and Scorecard are free on public repositories.

## What each file meets

| File | Check | Standard |
|---|---|---|
| `CONTRIBUTING.md` | CH-02 | GitHub community profile |
| `SECURITY.md` | CH-04 | GitHub community profile, OpenSSF Security-Policy, GDS Way |
| `SUPPORT.md` | FD-04 | GitHub community profile |
| `.github/ISSUE_TEMPLATE/*` | CH-05 | GitHub community profile |
| `.github/PULL_REQUEST_TEMPLATE.md` | review quality | GDS Way |
| `workflow-templates/codeql.yml` | SH-03, SH-04, SH-05 | OpenSSF SAST, Pinned-Dependencies, Token-Permissions |
| `workflow-templates/scorecard.yml` | independent check | OpenSSF Scorecard |
| `template-repository/README.md` | FD-01 to FD-05, AL-03 | GitHub, gds-dtx profile |
| `template-repository/.github/CODEOWNERS` | DG-03, AL-03 | GitHub, GDS Way |
| `template-repository/.github/dependabot.yml` | SH-01 | OpenSSF Dependency-Update-Tool, GDS Way |
| `template-repository/CHANGELOG.md` | DG-02 | GDS Way |
| `template-repository/docs/adr/0001-*.md` | DG-04 | GDS Way |
| `template-repository/publiccode.yml` | DG-05 | publiccode.yml standard |

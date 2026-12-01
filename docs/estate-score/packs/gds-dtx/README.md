# gds-dtx starter pack: meet the estate recipe by default

Two ready-to-use sets of files, so that every gds-dtx repository meets the [Repository Excellence Score](../../README.md)
from its first commit, rather than being fixed one by one later.

- [`dotgithub/`](dotgithub/) goes in the root of `gds-dtx/.github`. Organisation-wide defaults. GitHub shows them in every repository that has no file of its own
- [`template-repository/`](template-repository/) becomes a new repository marked as a template, for example `gds-dtx/repository-template`. What a new repository starts with: front-door README, owners, dependency updates, change log, first decision record

Files alone are not enough. Some of what matters most (protecting the main branch, stopping secrets being pushed)
are **settings**, which no file can switch on. They are in step 3 of [How to adopt](#how-to-adopt).

How each file and setting lines up with the GDS Way, NCSC guidance, the OpenSSF baseline and the Standard for
Public Code is in [MAPPING.md](MAPPING.md). Every defect found in the pack, and the check that now guards it, is under
[Defects found and fixed](#defects-found-and-fixed).

## Why the organisation defaults come first

gds-dtx's `.github` repository already holds a code of conduct, an Open Government Licence and a privacy notice. It has no
contributing guide, security policy or issue forms. Scoring all 34 live gds-dtx repositories with and without complete
defaults (`tools/estate_score.py`, 29 November 2026):

| | Mean score | Developing or At risk |
|---|---|---|
| Today | 41.7 | 30 of 34 |
| With these defaults (modelled) | 52.3 | 24 of 34 |

That is one pull request to one repository. The same change in co-cddo would take its live mean from 46.5 to 56.2, and in
alphagov from 63.8 to 70.8.

**Read these as upper bounds.** They are modelled, not measured. An organisation default only applies to a repository
that has no file of its own, and a workflow template is only offered when someone adds a workflow: nothing makes a
repository use it. Re-run the score after adoption to see the real change.

## How to adopt

1. Copy everything in `dotgithub/` into the root of `gds-dtx/.github` (keep the existing `CODE_OF_CONDUCT.md`,
   `LICENCE.md`, `PRIVACY.md` and `profile/`).
2. Create `gds-dtx/repository-template` from `template-repository/`, then tick **Template repository** in its settings.
3. Switch on the settings files cannot provide. In the organisation's settings:
   - **A ruleset for every repository's default branch:** require a pull request with one approval, require status
     checks to pass, and block force pushes and deletion (OpenSSF baseline OSPS-AC-03, OSPS-QA-03).
   - **Code security:** dependency graph, Dependabot alerts and security updates, secret scanning and push protection,
     and private vulnerability reporting (the route `SECURITY.md` gives reporters).
   - **CodeQL default setup**, which finds each repository's languages by itself. Use the advanced templates in
     `workflow-templates/` only where default setup is not enough.
   - **Create the labels the issue forms use** if any repository has removed GitHub's defaults: `bug`, `enhancement`
     and `question`.
4. In `gds-dtx/engineering-standards`, point new teams at the template.
5. Re-run the score: `python3 tools/estate_score.py --repos gds-dtx.txt --out out/`.

### What is free and what is not

Everything here is free for **public** repositories. For **private and internal** repositories, code scanning and
dependency review need GitHub Code Security, and secret scanning needs GitHub Secret Protection: both are paid. If
gds-dtx keeps private repositories, decide whether to buy them or accept the gap, and record the decision.

## Before you copy anything

Replace every value marked "Replace" in `template-repository/publiccode.yml` and the README, and the team in
`CODEOWNERS`. The check below fails while the pack is inconsistent with itself, but cannot know your team's name.

```sh
python3 -I tools/check_starter_pack.py            # checks the pack in this repository
python3 -I tools/check_starter_pack.py --self-test # proves each check fails on the mistake it exists for
```

## Decisions for gds-dtx

These are choices for the organisation's owners, not for this pack:

**Who is named in `publiccode.yml`**
- Options: The standard requires a named person, not a team. Name the maintainer, or set `maintenance.type: none` where nobody maintains the repository
- Recommended: Name a maintainer for maintained repositories; most catalogues filter on it

**How long a new release waits before Dependabot proposes it**
- Options: GitHub's default of 3 days, or the 7 days set here
- Recommended: 7 days: security updates are never delayed

**How quickly reports are acknowledged**
- Options: `SECURITY.md` says 5 working days, matching `CONTRIBUTING.md`
- Recommended: Confirm the owning teams can meet it, or change both

**Private repositories**
- Options: Buy Code Security and Secret Protection, make the repository public, or accept the gap
- Recommended: Decide per repository and record it

## What each file meets

Each file, the Repository Excellence Score check it meets, and the standard behind it.

- `CONTRIBUTING.md`: CH-02; GitHub community profile, OSPS-GV-03
- `SECURITY.md`: CH-04; GitHub community profile, OpenSSF Security-Policy, OSPS-VM-01 to VM-03, GDS Way
- `SUPPORT.md`: FD-04; GitHub community profile
- `.github/ISSUE_TEMPLATE/*`: CH-05; GitHub community profile, OSPS-DO-02
- `.github/PULL_REQUEST_TEMPLATE.md`: review quality; GDS Way
- `workflow-templates/codeql-*.yml`: SH-03, SH-04, SH-05; OpenSSF SAST, Pinned-Dependencies, Token-Permissions
- `workflow-templates/dependency-review.yml`: SH-01; OpenSSF Vulnerabilities
- `workflow-templates/scorecard.yml`: independent check; OpenSSF Scorecard
- `template-repository/README.md`: FD-01 to FD-05, AL-03; GitHub, gds-dtx profile, Standard for Public Code
- `template-repository/LICENCE`: CH-01; GDS Way licensing (file name, title, copyright line)
- `template-repository/.github/CODEOWNERS`: DG-03, AL-03; GitHub, GDS Way
- `template-repository/.github/dependabot.yml`: SH-01; OpenSSF Dependency-Update-Tool, GDS Way
- `template-repository/CHANGELOG.md`: DG-02; GDS Way
- `template-repository/docs/adr/0001-*.md`: DG-04; GDS Way
- `template-repository/publiccode.yml`: DG-05; publiccode.yml standard

## Defects found and fixed

Every defect has a check in [`tools/check_starter_pack.py`](../../../../tools/check_starter_pack.py) that fails on the
version that had it, and the script's self-test brings each mistake back to prove its check still catches it. This
section is written by hand: nothing regenerates it, and SP-10 fails if a defect the script cites is missing from it.

**D-PACK-01**
- What went wrong, and why: The template licence was named `LICENSE` and titled "MIT License"; the GDS Way asks for `LICENCE` and "The MIT License". Copied from a non-GDS template
- Fix, and the check that guards it: Renamed and retitled. SP-01 (name, title, copyright line), SP-08 (links to it resolve)

**D-PACK-02**
- What went wrong, and why: `publiccode.yml` would fail validation: no `longDescription` or `features`, empty contacts with type `internal`, copyright owner differing from the licence. Written from memory, not from the standard
- Fix, and the check that guards it: Mandatory keys added as placeholders; owner matches the licence. SP-02

**D-PACK-03**
- What went wrong, and why: The Question form said people could delete their issue; only repository administrators can. Not checked against GitHub's documentation
- Fix, and the check that guards it: Says people can edit, and ask for removal. SP-03

**D-PACK-04**
- What went wrong, and why: The CodeQL template scanned JavaScript and Python on a branch called `main`, so it failed or did nothing on most repositories
- Fix, and the check that guards it: One template per language, with file patterns and `$default-branch`. SP-04

**D-PACK-05**
- What went wrong, and why: Dependabot switched on npm and pip with no manifests, and set no cooldown
- Fix, and the check that guards it: Only github-actions on; a 7-day cooldown on every entry. SP-05

**D-PACK-06**
- What went wrong, and why: Issue forms used a `triage` label GitHub does not create, and named a privacy notice without linking it
- Fix, and the check that guards it: GitHub's default labels only; privacy notice linked. SP-03

**D-PACK-07**
- What went wrong, and why: The README said nothing needed a paid feature, true only for public repositories. The first version of the check searched the whole file and passed with the claim unqualified
- Fix, and the check that guards it: A "What is free and what is not" section. SP-06 reads that section only

**D-PACK-08**
- What went wrong, and why: `SECURITY.md` had no acknowledgement time and no private route in the repository. The first version of the check matched a heading and passed with the route removed
- Fix, and the check that guards it: Private vulnerability reporting route and a 5-working-day acknowledgement. SP-07

**D-PACK-09**
- What went wrong, and why: On a phone, GitHub cannot make a table narrower than its longest words, so the pack's tables with prose or long paths pushed their last columns off-screen, and cells holding only "K" or a theme number read as nothing. Found by visual inspection at narrow width; splitting the five-column table into three-column ones was not enough, as a second inspection showed
- Fix, and the check that guards it: Prose now goes in lists; the only table left holds short figures; themes and "Not mapped" are written in full. SP-09

**D-PACK-10**
- What went wrong, and why: `CONTRIBUTING.md` linked to files that only exist once the pack is copied into gds-dtx, so the links were broken wherever the pack itself is read. SP-08 only looked at one README
- Fix, and the check that guards it: Absolute links to gds-dtx/.github; SP-08 now reads every Markdown file in the pack

**D-PACK-11**
- What went wrong, and why: The rows for D-PACK-01 to 08 were written into `docs/defects.md`, which `build/dama/write_docs.py` generates; the next data refresh rewrote the file and they were lost
- Fix, and the check that guards it: This section, which nothing regenerates. SP-10 fails if a cited defect has no row here

**D-PACK-12**
- What went wrong, and why: The pull request that added the pack was merged while its build was still running, and `main` stayed red (C-DIST-05) until the next page rebuild. Nothing required the build to pass
- Fix, and the check that guards it: Pull request template now asks for `dist/` to be rebuilt when files are added or removed. The weekly self-routines report flags `main` being unprotected. **Open** until the owner adds the ruleset

# Changelog

All notable changes to this repository are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/) where the repository publishes versions.

Changes before this file was started are recorded in the git history.

## Unreleased

### Added (mirror to Microsoft Fabric OneLake, 5 December 2026)

- `.github/workflows/onelake-mirror.yml` and `.onelake-mirror.yaml`: copy the catalogue's built data (`build/`, `dist/data`, estate scores, conformance, analytics) to a Fabric lakehouse under `Files/github-repos-asset-catalogue/`, and turn everything shaped like a table into a Delta table starting `catalogue_` (about 100), so it shows in the OneLake catalog, with each file's licence recorded in `catalogue_mirror_manifest`. Uses the shared mirror script in cyberdudeuk/dq-commons (`integrations/fabric/`), into the same lakehouse as dq-commons and opengovernment-uk. Signs in with GitHub's identity token through an Entra ID federated credential, so no secret is stored. Runs when the data changes on main, on Mondays and on demand, and does nothing until four repository variables are set.

### Fixed (licence of the geography boundaries, 5 December 2026)

- `LICENCE-CONTENT.md` now names the ONS boundaries in `build/geo/sources` and their terms (Open Government Licence v3.0; contains OS data).

### Fixed (monthly refresh reminder, 3 December 2026)

- D-REFRESH-06: the check against GitHub (`build/dama/ghverify.json`) isn't part of `run.sh`, because it needs a signed-in browser. So the 30 November refresh left it behind, and the monthly reminder never mentioned it: on 2 December the data was 2 days old but the check 31 days old. `build/refresh/due.py` now reads the check's date, treats the refresh as due when the check is more than 30 days old (five days before the self-routines flag it at 35), and lists it as step 2b. Four new negative tests in `due.py --self-test` cover a stale, a fresh and a missing check, and the step being listed; three of them fail without the fix.

### Fixed (gds-dtx starter pack, 1 December 2026)

- D-PACK-09: on a phone the pack's tables pushed columns off-screen and showed bare codes. Prose now goes in lists, and the only table left holds short figures. Found by visual inspection at narrow width (twice: three columns were still too wide). Check SP-09.
- D-PACK-10: links in the pack's CONTRIBUTING only worked after copying into gds-dtx; they are now absolute, and SP-08 reads every Markdown file in the pack.
- D-PACK-11: the pack's defect rows had been written into the generated `docs/defects.md` and were lost on the next refresh. They now live in the pack README's "Defects found and fixed" section, and SP-10 fails if a cited defect has no row.
- D-PACK-12 (open): #60 merged while its build was running, so `main` stayed red until the next page rebuild. The pull request template now covers it; a ruleset on `main` (owner's setting) closes it.
- The Repository Excellence Score's limits now say a score of 100 is not a clean bill of health, and point to the weekly settings report.

### Fixed (tests)

- D-GA04-TEST-01: three GA-04 tests wrote their workflow with a literal backslash-n, so the checker read one unparseable line and answered MANUAL. Two failed on `main` and the third passed for the wrong reason. They now use real newlines, and `test_no_test_source_hides_its_newlines` fails if a literal one comes back.

### Fixed (gds-dtx starter pack, 30 November 2026)

- Eight defects in `docs/estate-score/packs/gds-dtx` (D-PACK-01 to D-PACK-08, recorded in the pack README, "Defects found and fixed"; first written into the generated `docs/defects.md` and lost, see D-PACK-11): the licence file name and title, an invalid `publiccode.yml`, a false claim in the Question form, a CodeQL template that failed on most repositories, Dependabot entries for missing manifests and no cooldown, an unlinked privacy notice and a label GitHub does not create, an unqualified 'free' claim, and a security policy with no timeframe or private route.
- `tools/check_starter_pack.py`: checks SP-01 to SP-08, one per defect, with a self-test that plants 18 versions of the original mistakes. Runs in CI.

### Added (gds-dtx starter pack, 30 November 2026)

- `MAPPING.md`: each file and setting against the GDS Way, NCSC's Software Security Code of Practice, the OpenSSF baseline and the Standard for Public Code, with what the pack leaves to others.
- A dependency review workflow template; the settings no file can provide (default-branch ruleset, secret scanning and push protection, private vulnerability reporting); a 'Decisions for gds-dtx' table; an AI-assistance rule in CONTRIBUTING and the pull request template; 'what this is for' and 'do no harm' sections in the template README.

### Fixed (data refresh, 30 November 2026)

- `build/refresh/run.sh` ran steps 1 to 3 twice: #52 added `GHRAC_FROM` but left the old unconditional lines below the new block, so `GHRAC_FROM=4` still re-fetched, re-reconciled and re-probed (D-REFRESH-01, `tests/test_refresh_runsh.py`).
- `build/refresh/apply.py` failed on its own guard: C-REF-06 is written into `xgov_checks.txt` by the refresh, so from the second refresh on it counted itself as a lost check and stopped step 5 (D-REFRESH-02, `tests/test_refresh_apply.py`).
- With both fixed, steps 4 to 6 run; step 6 now stops at C-CAT-02 because the scraper added 178 public-sector accounts that its account-to-body mapping does not cover yet (193 of 406 mapped, against an 80% floor). That needs a decision, so the refresh data is not in this change.

### Fixed (data refresh completed, 30 November 2026)

- The scraper now shows 178 more UK accounts, which GitHub's government registry added on 16 November, after the catalogue's stored copy of it (8 October). Steps 6 onwards stopped on them. Four defects were fixed, each with a check that has a negative test:
  - D-REFRESH-03: the upstream account-to-body mapping does not cover these accounts yet. `build/catalogue/org-mapping-local.csv` links 161 of them to a public body, each with an evidence note. 50 are left unmapped on purpose, where the body is not certain. Checked by C-CAT-08 and C-CAT-08n, with five negative tests.
  - D-REFRESH-04: five accounts that have since graduated to the registry were still on the supplement list. They are removed, and C-ACC-01 to C-ACC-03 pass.
  - D-REFRESH-05: the GitHub read was reconciled against the wrong catalogue snapshot. It is now reconciled against the snapshot it was read against, `build/dama/gh_crawl_baseline.json.gz`. Checked by C-GHV-04; its negative test shows that 32 accounts are unexplained against the wrong baseline.
  - D-REFRESH-06: none of the 178 accounts had a recorded provenance (C-SEC-03). `build/dama/provenance_registry.py` records each one's listing from the registry files themselves (`governments.yml` and `research.yml`, read on 30 November 2026, with their SHA-256 kept). Checked by C-SEC-08, with negative tests.
- C-SAN-01: "Robert Jones" and "Agnes Hunt" are part of an NHS trust's official name, not personal names, and are no longer flagged as personal data.
- C-DS-08: a new data.gov.uk address, datasciencescotland/scottish-contact-survey, was checked with git.

### Added (Power BI model of the Repository Excellence Score, 30 November 2026)

- `analytics/powerbi/`: a Power BI semantic model over `docs/estate-score/` (tables ScoredRepos, RepoChecks and Checks; 13 measures with descriptions), generated from code and read anonymously from GitHub, so it needs only Power BI Pro.
- `analytics/powerbi/check_model.py`: checks E-1 to E-6, each with a negative test in `tests/test_powerbi_estate.py`. The live model was verified on 30 November 2026 against the 29 November scores; the values read back are in `analytics/powerbi/evidence/`.
- CI now runs the Repository Excellence Score self-test (`tests/test_estate_score.py`), which was not in the workflow before, and the Power BI model checks.

### Fixed (30 November 2026)

- `DEFRA/quke` and `Defra/quke` were counted as two repositories. GitHub owner names are case-insensitive, so they are one repository, and Power BI refused the relationship on the duplicate key. The model now merges keys case-insensitively (check E-6): 489 repositories, not 490. The catalogue still lists both spellings; that is to be corrected where the catalogue is built.

### Added (Repository Excellence Score, 29 November 2026)

- `tools/estate_score.py`: scores any repository out of 100 on 24 checks drawn from GitHub's community profile, OpenSSF Scorecard, the GDS Way, the gds-dtx organisation profile and CHAOSS; gives each a band, a target by kind of repository and a ranked list of remedial actions. Reads tree-only clones, so it needs no token and is not rate limited. Self-test proves every check fails when its evidence is removed (`tests/test_estate_score.py`).
- `docs/estate-score/`: results for 434 repositories across gds-dtx, co-cddo, alphagov (GOV.UK register), this estate and the other public-sector organisations the catalogue links to, with the summary generated by `tools/estate_summary.py`.
- Nine scorer defects found while checking results against real repositories (D-RES-01 to D-RES-09), each fixed with a regression test and listed in `docs/estate-score/README.md`.

### Added (sister portal, 24 November 2026)

- The Public Sector Tech Hub is linked as a sister portal: Related elsewhere on the Legacy and technical debt and the Data tools and suppliers views, the footer and the README table. `check_sisters.py` reads its links too.

### Added (7.22.0, 20 November 2026)

- The API view shows which government API catalogue entries relate to data exchanges between public bodies, and each entry links to its exchanges (R88). Figures from the Digital Economy Act register are given with their limits. The exchanges come from a pinned copy of the NDL PubSec MCP feed (`build/dama/sources/`), checked by SHA-256 and joined by `build/dama/exchanges.py` (checks C-XCH-01 to C-XCH-05).
- The Directory of data catalogues view names two registers that belong beside the catalogues: the Digital Economy Act register of information sharing agreements and the government API catalogue.

### Found

- V722-1: the merged API catalogue records providers as ids in one file and names in the other. The exchanges join handles both; normalising the providers waits for the next refresh.

### Added (repository standards for the move to gds-dtx, 17 November 2026)

- This changelog.
- An exceptions register in `docs/compliance/exceptions.yaml`.
- Pre-commit hooks: detect-secrets against a new `.secrets.baseline`, YAML and JSON checks, whitespace fixes, and gitlint for GDS Way commit messages (`.gitlint`).
- `.secrets.baseline` with every candidate audited, and the audit recorded in `docs/compliance/secrets-audit.md`.

### Changed

- The cleaner expands the old team acronym to Government Data Directorate.

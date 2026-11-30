# Changelog

All notable changes to this repository are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/) where the repository publishes versions.

Changes before this file was started are recorded in the git history.

## Unreleased

### Fixed (data refresh, 30 November 2026)

- D-REFRESH-01b: step 3b (`sbom.py`) moves inside the `GHRAC_FROM` block with the other public steps, so resuming from step 4 no longer re-reads the SBOM or stops when its file is briefly missing upstream. `tests/test_refresh_runsh.py` now covers it, with a negative test.
- D-REFRESH-03: on a second refresh the two Pages checks carried from 8 October gained a second, wrong date. `apply.py` now keeps the date a check was first read, once, tested in `tests/test_refresh_apply.py`.
- RM-28: five of the six accounts found outside the X-Gov list are now in it. `supplement.py` keeps them as a record and C-ACC-04 checks they stay; West Midlands Combined Authority is still shown beside the catalogue.

### Changed (data refresh, 30 November 2026)

- Refresh data to 30 November 2026, steps 1 to 12. Held from the page: C-CAT-02 fails (193 of 406 accounts mapped to a public body) until the body mapping covers the accounts GitHub's government register added on 16 November.

### Fixed (gds-dtx starter pack, 30 November 2026)

- Eight defects in `docs/estate-score/packs/gds-dtx` (D-PACK-01 to D-PACK-08 in `docs/defects.md`): the licence file name and title, an invalid `publiccode.yml`, a false claim in the Question form, a CodeQL template that failed on most repositories, Dependabot entries for missing manifests and no cooldown, an unlinked privacy notice and a label GitHub does not create, an unqualified 'free' claim, and a security policy with no timeframe or private route.
- `tools/check_starter_pack.py`: checks SP-01 to SP-08, one per defect, with a self-test that plants 18 versions of the original mistakes. Runs in CI.

### Added (gds-dtx starter pack, 30 November 2026)

- `MAPPING.md`: each file and setting against the GDS Way, NCSC's Software Security Code of Practice, the OpenSSF baseline and the Standard for Public Code, with what the pack leaves to others.
- A dependency review workflow template; the settings no file can provide (default-branch ruleset, secret scanning and push protection, private vulnerability reporting); a 'Decisions for gds-dtx' table; an AI-assistance rule in CONTRIBUTING and the pull request template; 'what this is for' and 'do no harm' sections in the template README.

### Fixed (data refresh, 30 November 2026)

- `build/refresh/run.sh` ran steps 1 to 3 twice: #52 added `GHRAC_FROM` but left the old unconditional lines below the new block, so `GHRAC_FROM=4` still re-fetched, re-reconciled and re-probed (D-REFRESH-01, `tests/test_refresh_runsh.py`).
- `build/refresh/apply.py` failed on its own guard: C-REF-06 is written into `xgov_checks.txt` by the refresh, so from the second refresh on it counted itself as a lost check and stopped step 5 (D-REFRESH-02, `tests/test_refresh_apply.py`).
- With both fixed, steps 4 to 6 run; step 6 now stops at C-CAT-02 because the scraper added 178 public-sector accounts that its account-to-body mapping does not cover yet (193 of 406 mapped, against an 80% floor). That needs a decision, so the refresh data is not in this change.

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

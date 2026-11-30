# Repository Excellence Score: Power BI model

A Power BI semantic model over the Repository Excellence Score results in
[`docs/estate-score/`](../../docs/estate-score/). It reads the published CSV and JSON files anonymously
from GitHub, so it needs no gateway, no credentials and no Fabric capacity (Power BI Pro is enough).

Everything in the model is generated from this folder and checked against the source files, so the
figures on a dashboard can always be reproduced from the repository.

## What is in the model

| Table | One row per | Source |
| --- | --- | --- |
| `ScoredRepos` | repository (own estate first, then the catalogue; own scores win on overlap) | `own-scores.csv`, `scores.csv` |
| `RepoChecks` | repository and check (24 checks per repository) | the same two files, unpivoted |
| `Checks` | check: points, standard, title, action, effort | `scores.json` |

Relationships are many-to-one and single direction: `RepoChecks[Repo]` to `ScoredRepos[Repo]`, and
`RepoChecks[CheckId]` to `Checks[CheckId]`.

Measures (display folders `1 Estate` and `2 Checks`): Repositories, Repositories scored, Mean score,
Meeting their target, Share meeting their target, Exemplar, At risk, Could not be read, Own estate
mean score, Checks met, Checks assessed, Check pass rate, Checks not read. Each carries a description
that Power BI shows as a tooltip. The ratio measures do not reference other measures, so a TMDL script
that creates them all at once validates.

## Files

| File | What it is |
| --- | --- |
| `gen_queries.py` | Writes the Power Query (M) for each table to `queries/` (commented) and `flat/` (one line, for pasting into Power Query Online) |
| `gen_tmdl.py` | Writes the measures (`model.tmdl`) and relationships (`relationships.tmdl`) as TMDL scripts |
| `tmdl_common.py` | TMDL writer shared with the DQ Commons models |
| `check_model.py` | Checks E-1 to E-6 (below); exits non-zero on any failure |
| `evidence/` | Values read back from the live model, one file per verification |

## Checks

| Check | What it proves | The defect behind it |
| --- | --- | --- |
| E-1 | Every live measure equals the value recomputed here from the source files (to 4 decimal places) | None yet: guards against measure drift |
| E-2 | Relationships are many-to-one, single direction, in the script and in the live model | An auto-detected one-to-one, both-directions link in the NDL model stopped refresh |
| E-3 | Conversions are strict and a guard step fails the refresh on any bad value | `try ... otherwise null` silently blanked 30,308 values in the data.gov.uk model |
| E-4 | Committed queries and TMDL equal what the generators write now | Hand edits that drift from the generator |
| E-5 | `RepoChecks` has repositories × 24 rows | A merge or unpivot that drops or duplicates rows |
| E-6 | Repository keys are merged case-insensitively | `DEFRA/quke` and `Defra/quke` were counted as two repositories; the model engine treats them as one key and refused the relationship |

E-1 and E-5 are skipped, not failed, when the latest evidence was captured on a different scoring
date. Each check has a negative test in `tests/test_powerbi_estate.py`, which runs in CI.

## Changing the model

1. Edit `gen_queries.py` or `gen_tmdl.py`, then run both generators and `python3 -I analytics/powerbi/check_model.py`.
2. In Power BI, open the model, switch to **Editing**, and open **TMDL view**.
3. For a query change, right-click the table in the Data pane, choose **Script TMDL to > Script tab**, and
   replace the partition's `source` expression with the line from `flat/<table>.pq`. Apply, then refresh
   that table (**Refresh > Schema and data**).
4. For measures or relationships, paste the script built from `model.tmdl` and `relationships.tmdl` and
   apply. A relationship to a table whose key is not unique is refused, which is the model telling you the
   data is wrong.
5. In **DAX query view**, evaluate every measure (ratios as `FORMAT(..., "0.0000")`) and
   `INFO.VIEW.RELATIONSHIPS()`, save the values as `evidence/<date>-measures.json`, and run the checker.

## Effort to run

When the scores are regenerated, the model only needs a refresh (no hands-on time once a refresh is scheduled in the model's settings), plus
about 10 minutes to read the measures back and record the evidence. A change to a query or measure
takes about 30 minutes end to end. Nothing here costs money: Power BI Pro, public files, no gateway.

## Known limits

- The source catalogue still lists `DEFRA/quke` and `Defra/quke` as two entries. The model de-duplicates
  them (E-6); the catalogue itself should be corrected where it is built.
- Scores describe what is visible in a repository's files and settings, not the quality of the service
  it runs. See [`docs/estate-score/README.md`](../../docs/estate-score/README.md) for the method and its limits.

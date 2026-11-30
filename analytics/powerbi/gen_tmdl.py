"""Measures and relationships for "Repository Excellence Score". Each measure carries a description, shown as its tooltip.

Run:  python3 analytics/powerbi/gen_tmdl.py   (writes model.tmdl and relationships.tmdl)
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from tmdl_common import build  # noqa: E402

E, C = "1 Estate", "2 Checks"
S = "ScoredRepos"
M = {
    S: [
        ("Repositories", f"COUNTROWS({S})", "#,0", "Repositories in the estate score, including those that could not be read.", E),
        ("Repositories scored", f"CALCULATE(COUNTROWS({S}), NOT ISBLANK({S}[Score])) + 0", "#,0", "Repositories that could be read and scored.", E),
        ("Mean score", f"AVERAGE({S}[Score])", "0.0", "Average Repository Excellence Score (0 to 100) of the scored repositories.", E),
        ("Meeting their target", f"CALCULATE(COUNTROWS({S}), {S}[MeetsTarget] = TRUE()) + 0", "#,0", "Repositories at or above the target band set for their kind.", E),
        ("Share meeting their target", f"DIVIDE(CALCULATE(COUNTROWS({S}), {S}[MeetsTarget] = TRUE()), CALCULATE(COUNTROWS({S}), NOT ISBLANK({S}[Score])))", "0.0%", "Repositories meeting their target, as a share of those scored.", E),
        ("Exemplar", f"CALCULATE(COUNTROWS({S}), {S}[Band] = \"Exemplar\") + 0", "#,0", "Repositories in the Exemplar band (90 and over).", E),
        ("At risk", f"CALCULATE(COUNTROWS({S}), {S}[Band] = \"At risk\") + 0", "#,0", "Repositories in the At risk band (under 40).", E),
        ("Could not be read", f"CALCULATE(COUNTROWS({S}), {S}[Band] = \"unreadable\") + 0", "#,0", "Repositories that were renamed, deleted or private when scored.", E),
        ("Own estate mean score", f"CALCULATE(AVERAGE({S}[Score]), {S}[Source] = \"Own estate\")", "0.0", "Average score of the owner's own repositories.", E),
    ],
    "RepoChecks": [
        ("Checks met", "SUM(RepoChecks[Met]) + 0", "#,0", "Repository checks met.", C),
        ("Checks assessed", "COUNT(RepoChecks[Met]) + 0", "#,0", "Repository checks that apply and could be read (met or not met).", C),
        ("Check pass rate", "DIVIDE(SUM(RepoChecks[Met]), COUNT(RepoChecks[Met]))", "0.0%", "Checks met as a share of checks that apply and could be read.", C),
        ("Checks not read", "CALCULATE(COUNTROWS(RepoChecks), RepoChecks[Status] = \"Could not be read\") + 0", "#,0", "Checks that could not be read, so are neither met nor failed.", C),
    ],
}

# Measures are self-contained (no [Measure] references), so a script that creates them together validates.
# Many-to-one links: each fact table points at the table that holds one row per key.
R = [
    ("RepoChecks_Repo", "RepoChecks.Repo", "ScoredRepos.Repo", ()),
    ("RepoChecks_Check", "RepoChecks.CheckId", "Checks.CheckId", ()),
]


def main():
    (HERE / "model.tmdl").write_text(build(M))
    # Relationships are kept apart: auto-detect may create them when the model is first saved; apply only what
    # is missing or wrong, so a second active path is never created.
    (HERE / "relationships.tmdl").write_text(build({}, R))
    print(sum(len(v) for v in M.values()), "measures,", len(R), "relationships")


if __name__ == "__main__":
    main()

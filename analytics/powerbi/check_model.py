"""Checks for the "Repository Excellence Score" Power BI model.

  E-1  Every measure read back from the live model equals the value recomputed here from docs/estate-score/.
       Skipped (not failed) when the evidence was captured against a different scoring date.
  E-2  Relationships are many-to-one, single direction (the NDL model's auto-detect once made a one-to-one,
       both-directions link that would have stopped refresh; the same guard applies here).
  E-3  No silent coercion in the queries. The first draft converted values with `try ... otherwise null`,
       which turns a bad value into a blank without failing; the data.gov.uk model lost 30,308 values that
       way. Conversions must be strict and a guard step must fail the refresh on any error.
  E-4  The committed queries, flat queries and TMDL equal what the generators write now (no hand edits).
  E-5  RepoChecks has one row per repository and check: repositories x 24.
  E-6  Repository keys are merged case-insensitively. The catalogue lists DEFRA/quke and Defra/quke (GitHub
       owner names are case-insensitive, so one repository); Python counted two, the model engine saw a
       duplicate key and refused the ScoredRepos relationship. Every query that merges the two score files
       must compare keys with Text.Lower and de-duplicate with Comparer.OrdinalIgnoreCase.
"""
import csv
import io
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent.parent
SCORES = ROOT / "docs" / "estate-score"
sys.path.insert(0, str(HERE))
import gen_queries  # noqa: E402
import gen_tmdl  # noqa: E402
from tmdl_common import build  # noqa: E402


def load_rows(scores_dir=SCORES):
    """Own-estate rows, then catalogue rows not in the own estate (own scores win), as the query does."""
    with io.open(scores_dir / "own-scores.csv", encoding="utf-8") as f:
        own = list(csv.DictReader(f))
    with io.open(scores_dir / "scores.csv", encoding="utf-8") as f:
        cat = list(csv.DictReader(f))
    # Keys compare case-insensitively, as the model engine does; the first row for a key wins.
    seen, rows = set(), []
    for r in own + cat:
        key = r["repo"].lower()
        if key not in seen:
            seen.add(key)
            rows.append(r)
    return own, rows


def expected_from_source(scores_dir=SCORES):
    own, rows = load_rows(scores_dir)
    scores = [float(r["score"]) for r in rows if (r.get("score") or "") != ""]
    own_scores = [float(r["score"]) for r in own if (r.get("score") or "") != ""]
    cells = [(r.get(c) or "") for r in rows for c in gen_queries.CHECKS]
    met, failed = cells.count("1"), cells.count("0")
    meeting = sum(1 for r in rows if r.get("meets_target") == "True")
    return {
        "Repositories": len(rows),
        "Repositories scored": len(scores),
        "Mean score": round(sum(scores) / len(scores), 4),
        "Meeting their target": meeting,
        "Share meeting their target": round(meeting / len(scores), 4),
        "Exemplar": sum(1 for r in rows if r.get("band") == "Exemplar"),
        "At risk": sum(1 for r in rows if r.get("band") == "At risk"),
        "Could not be read": sum(1 for r in rows if r.get("band") == "unreadable"),
        "Own estate mean score": round(sum(own_scores) / len(own_scores), 4),
        "Checks met": met,
        "Checks assessed": met + failed,
        "Check pass rate": round(met / (met + failed), 4),
        "Checks not read": cells.count("?"),
        "RepoChecks rows": len(rows) * len(gen_queries.CHECKS),
    }


def asof(scores_dir=SCORES):
    return json.loads((scores_dir / "scores.json").read_text())["asof"]


def check_measures(evidence, expected):
    """E-1. Measures compare at 4 decimal places (DAX query results are read as text and rounded)."""
    if evidence["asof"] != expected["_asof"]:
        return None
    out = []
    for k, v in evidence["measures"].items():
        e = expected.get(k)
        if e is None:
            out.append(f"{k}: no expected value")
        elif round(float(v), 4) != e:
            out.append(f"{k}: live {v} expected {e}")
    return out


def check_relationships(rel_text, live=None):
    """E-2. In the script, and (when evidence holds them) in the live model."""
    out = []
    if re.search(r"bothDirections|fromCardinality:\s*one|toCardinality:\s*many", rel_text):
        out.append("relationships.tmdl sets a one-to-one, many-side 'to', or both-directions link")
    for r in (live or []):
        if r.get("fromCardinality") != "many" or r.get("toCardinality", "one") != "one" or r.get("crossFilter", "single") != "single":
            out.append(f"live {r.get('name')}: {r}")
    return out


def check_strict_queries(m_texts):
    """E-3."""
    out = []
    for name, m in m_texts.items():
        if re.search(r"otherwise\s+null", m):
            out.append(f"{name}: 'otherwise null' turns bad values into silent blanks")
        if "error Error.Record" not in m:
            out.append(f"{name}: no guard step that fails the refresh")
    return out


def check_case_insensitive_keys(m_texts, merging=("ScoredRepos", "RepoChecks")):
    """E-6."""
    out = []
    for name in merging:
        m = m_texts.get(name, "")
        if "Text.Lower([repo])" not in m:
            out.append(f"{name}: own-estate overlap is matched case-sensitively")
        if "Comparer.OrdinalIgnoreCase" not in m:
            out.append(f"{name}: merged rows are not de-duplicated case-insensitively")
    return out


def check_drift(here=HERE):
    """E-4."""
    out = []
    for name, m in gen_queries.QUERIES.items():
        if (here / "queries" / f"{name}.pq").read_text() != m + "\n":
            out.append(f"queries/{name}.pq differs from gen_queries.py")
        if (here / "flat" / f"{name}.pq").read_text() != gen_queries.flat(m) + "\n":
            out.append(f"flat/{name}.pq differs from gen_queries.py")
    if (here / "model.tmdl").read_text() != build(gen_tmdl.M):
        out.append("model.tmdl differs from gen_tmdl.py")
    if (here / "relationships.tmdl").read_text() != build({}, gen_tmdl.R):
        out.append("relationships.tmdl differs from gen_tmdl.py")
    return out


def check_row_count(evidence, expected):
    """E-5."""
    if evidence["asof"] != expected["_asof"]:
        return None
    got = evidence["row_counts"]["RepoChecks"]
    return [] if got == expected["RepoChecks rows"] else [f"RepoChecks rows {got} expected {expected['RepoChecks rows']}"]


def latest_evidence(here=HERE):
    files = sorted((here / "evidence").glob("*-measures.json"))
    return json.loads(files[-1].read_text()) if files else None


def main():
    exp = expected_from_source()
    exp["_asof"] = asof()
    ev = latest_evidence()
    results = {
        "E-1": check_measures(ev, exp) if ev else None,
        "E-2": check_relationships((HERE / "relationships.tmdl").read_text(), ev.get("relationships") if ev else None),
        "E-3": check_strict_queries({n: (HERE / "queries" / f"{n}.pq").read_text() for n in gen_queries.QUERIES}),
        "E-4": check_drift(),
        "E-5": check_row_count(ev, exp) if ev else None,
        "E-6": check_case_insensitive_keys({n: (HERE / "queries" / f"{n}.pq").read_text() for n in gen_queries.QUERIES}),
    }
    bad = False
    for k, v in results.items():
        if v is None:
            print(k, "skipped (no evidence for the current scoring date)")
        else:
            print(k, "FAIL " + "; ".join(v) if v else "pass")
            bad = bad or bool(v)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

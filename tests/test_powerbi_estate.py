"""Regression tests for the "Repository Excellence Score" Power BI model (analytics/powerbi/check_model.py).

Each check has a negative test that proves it fails when it should.
"""
import importlib.util
import pathlib
import shutil
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PBI = ROOT / "analytics" / "powerbi"


def _load():
    import sys
    sys.path.insert(0, str(PBI))
    spec = importlib.util.spec_from_file_location("estate_check_model", PBI / "check_model.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cm = _load()
HEADER = "repo,kind,kind_inferred,score,band,target,meets_target,gap,last_commit,recent_authors,top_actions," + ",".join(cm.gen_queries.CHECKS)


def _row(repo, score, band, meets, cells):
    vals = cells + [""] * (24 - len(cells))
    return f"{repo},service or library,,{score},{band},Exemplar,{meets},0,2026-11-01,1,," + ",".join(vals)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "own-scores.csv").write_text("\n".join([HEADER, _row("me/a", "90", "Exemplar", "True", ["1", "1", "0"])]) + "\n")
        (self.dir / "scores.csv").write_text("\n".join([
            HEADER,
            _row("me/a", "10", "At risk", "False", ["0"]),  # overlaps the own estate: must be dropped
            _row("org/b", "50", "Developing", "False", ["1", "?", "0"]),
            "org/c,,,,unreadable",  # a repository that could not be read: short row
            _row("ORG/b", "50", "Developing", "False", ["1", "?", "0"]),  # same repository, owner in another case
        ]) + "\n")
        (self.dir / "scores.json").write_text('{"asof": "2026-11-29", "checks": []}')

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_own_estate_wins_and_unreadable_counts(self):
        e = cm.expected_from_source(self.dir)
        self.assertEqual(e["Repositories"], 3)
        self.assertEqual(e["Repositories scored"], 2)
        self.assertEqual(e["Mean score"], 70.0)  # 90 (own, not 10) and 50
        self.assertEqual(e["Exemplar"], 1)
        self.assertEqual(e["At risk"], 0)
        self.assertEqual(e["Could not be read"], 1)
        self.assertEqual(e["Checks met"], 3)
        self.assertEqual(e["Checks assessed"], 5)
        self.assertEqual(e["Checks not read"], 1)
        self.assertEqual(e["RepoChecks rows"], 72)

    def test_e6_reference_counts_a_case_variant_once(self):
        # Negative: a case-sensitive reference would count ORG/b and org/b as two repositories (4, not 3).
        own, rows = cm.load_rows(self.dir)
        raw = (self.dir / "own-scores.csv").read_text().splitlines()[1:] + (self.dir / "scores.csv").read_text().splitlines()[1:]
        self.assertEqual(len({line.split(",")[0] for line in raw}), 4)
        self.assertEqual(len(rows), 3)


class Checks(unittest.TestCase):
    def setUp(self):
        self.exp = cm.expected_from_source()
        self.exp["_asof"] = cm.asof()

    def evidence(self, **over):
        ev = {"asof": self.exp["_asof"], "measures": {k: v for k, v in self.exp.items() if not k.startswith("_") and k != "RepoChecks rows"},
              "row_counts": {"RepoChecks": self.exp["RepoChecks rows"]}}
        ev.update(over)
        return ev

    def test_e1_passes_on_matching_evidence(self):
        self.assertEqual(cm.check_measures(self.evidence(), self.exp), [])

    def test_e1_fails_on_a_wrong_measure(self):
        ev = self.evidence()
        ev["measures"]["Mean score"] = 99.9
        self.assertTrue(cm.check_measures(ev, self.exp))

    def test_e1_skips_other_scoring_dates(self):
        self.assertIsNone(cm.check_measures(self.evidence(asof="2000-01-01"), self.exp))

    def test_e2_passes_on_committed_script(self):
        self.assertEqual(cm.check_relationships((PBI / "relationships.tmdl").read_text()), [])

    def test_e2_fails_on_both_directions_or_one_to_one(self):
        self.assertTrue(cm.check_relationships("crossFilteringBehavior: bothDirections"))
        self.assertTrue(cm.check_relationships("", [{"name": "x", "fromCardinality": "one", "toCardinality": "one"}]))

    def test_e3_passes_on_generated_queries(self):
        self.assertEqual(cm.check_strict_queries(cm.gen_queries.QUERIES), [])

    def test_e3_fails_on_silent_coercion_and_missing_guard(self):
        self.assertTrue(cm.check_strict_queries({"Q": 'try Number.From(_) otherwise null error Error.Record'}))
        self.assertTrue(cm.check_strict_queries({"Q": "let Result = 1 in Result"}))

    def test_e4_passes_on_committed_files(self):
        self.assertEqual(cm.check_drift(), [])

    def test_e4_fails_on_a_hand_edit(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        try:
            for d in ("queries", "flat"):
                shutil.copytree(PBI / d, tmp / d)
            for f in ("model.tmdl", "relationships.tmdl"):
                shutil.copy(PBI / f, tmp / f)
            (tmp / "model.tmdl").write_text((tmp / "model.tmdl").read_text() + "-- hand edit\n")
            self.assertTrue(cm.check_drift(tmp))
        finally:
            shutil.rmtree(tmp)

    def test_e6_passes_on_generated_queries(self):
        qs = {n: (PBI / "queries" / f"{n}.pq").read_text() for n in cm.gen_queries.QUERIES}
        self.assertEqual(cm.check_case_insensitive_keys(qs), [])

    def test_e6_fails_on_case_sensitive_merge(self):
        qs = {n: (PBI / "queries" / f"{n}.pq").read_text() for n in cm.gen_queries.QUERIES}
        qs["ScoredRepos"] = qs["ScoredRepos"].replace("Text.Lower([repo])", "[repo]")
        qs["RepoChecks"] = qs["RepoChecks"].replace("Comparer.OrdinalIgnoreCase", "Comparer.Ordinal")
        self.assertEqual(len(cm.check_case_insensitive_keys(qs)), 2)

    def test_e5_fails_on_wrong_row_count(self):
        self.assertEqual(cm.check_row_count(self.evidence(), self.exp), [])
        self.assertTrue(cm.check_row_count(self.evidence(row_counts={"RepoChecks": 1}), self.exp))


if __name__ == "__main__":
    unittest.main()

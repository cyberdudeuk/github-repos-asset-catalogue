"""Power Query (M) for the Power BI semantic model "Repository Excellence Score".

Reads docs/estate-score/ (written by tools/estate_score.py) straight from GitHub. The repository is public,
so the connection is anonymous. Own-estate scores (own-scores.csv) take precedence over the catalogue-wide
file where a repository is in both.

Values are converted strictly: an empty cell becomes null, and anything else must parse. A value that does not
parse raises an error, and a guard step fails the refresh, so a bad value can never load as a silent blank
(the defect behind check E-3; see check_model.py).

Run:  python3 analytics/powerbi/gen_queries.py
Writes queries/ (readable) and flat/ (one line each, to paste into Power Query Online's formula bar).
"""
import pathlib
import re

HERE = pathlib.Path(__file__).parent
CHECKS = ["FD-01", "FD-02", "FD-03", "FD-04", "FD-05", "CH-01", "CH-02", "CH-03", "CH-04", "CH-05",
          "DG-01", "DG-02", "DG-03", "DG-04", "DG-05", "SH-01", "SH-02", "SH-03", "SH-04", "SH-05", "SH-06",
          "AL-01", "AL-02", "AL-03"]
BASE = "cyberdudeuk/github-repos-asset-catalogue/main/docs/estate-score/"


def csv(name):
    return ('Table.PromoteHeaders(Csv.Document(Web.Contents("https://raw.githubusercontent.com", '
            f'[RelativePath = "{BASE}{name}"]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), '
            '[PromoteAllScalars = false])')


def quoted(xs):
    return "{" + ", ".join('"%s"' % x for x in xs) + "}"


# Empty or missing becomes null; anything else must parse, or the row errors and the guard fails the refresh.
NUM = 'each if _ = null or _ = "" then null else Number.From(_, "en-GB")'
INT = 'each if _ = null or _ = "" then null else Int64.From(_)'
DAT = 'each if _ = null or _ = "" then null else Date.FromText(_, [Format = "yyyy-MM-dd"])'
LOG = 'each if _ = null or _ = "" then null else if _ = "True" then true else if _ = "False" then false else error "meets_target: " & _'

SCORED = f'''let
    // Every scored repository: catalogue-wide scores plus the owner's own estate (own scores win on overlap)
    Own = Table.AddColumn({csv("own-scores.csv")}, "Source", each "Own estate", type text),
    All = Table.AddColumn({csv("scores.csv")}, "Source", each "Catalogue", type text),
    // Repo keys compare case-insensitively, as the model engine does (DEFRA/quke = Defra/quke)
    OwnKeys = List.Buffer(List.Transform(Own[repo], Text.Lower)),
    Rest = Table.SelectRows(All, each not List.Contains(OwnKeys, Text.Lower([repo]))),
    Both = Table.Distinct(Table.Buffer(Table.Combine({{Own, Rest}})), {{{{"repo", Comparer.OrdinalIgnoreCase}}}}),
    Org = Table.AddColumn(Both, "Organisation", each Text.BeforeDelimiter([repo], "/"), type text),
    Kept = Table.RemoveColumns(Org, {quoted(CHECKS)}),
    Num = Table.TransformColumns(Kept, {{{{"score", {NUM}, type number}}, {{"gap", {NUM}, type number}}, {{"recent_authors", {INT}, Int64.Type}}, {{"last_commit", {DAT}, type date}}, {{"meets_target", {LOG}, type logical}}}}),
    R = Table.RenameColumns(Num, {{{{"repo", "Repo"}}, {{"kind", "Kind"}}, {{"kind_inferred", "KindInferred"}}, {{"score", "Score"}}, {{"band", "Band"}}, {{"target", "Target"}}, {{"meets_target", "MeetsTarget"}}, {{"gap", "Gap"}}, {{"last_commit", "LastCommit"}}, {{"recent_authors", "RecentAuthors"}}, {{"top_actions", "TopActions"}}}}),
    Typed = Table.TransformColumnTypes(R, {{{{"Repo", type text}}, {{"Kind", type text}}, {{"KindInferred", type text}}, {{"Band", type text}}, {{"Target", type text}}, {{"TopActions", type text}}}}),
    Errors = Table.RowCount(Table.SelectRowsWithErrors(Typed, {{"Score", "Gap", "RecentAuthors", "LastCommit", "MeetsTarget"}})),
    Result = if Errors > 0 then error Error.Record("Estate score error", Text.From(Errors) & " rows have a value that does not parse") else Typed
in
    Result'''

REPO_CHECKS = f'''let
    // One row per repository and check: 1 met, 0 not met, ? could not be read, empty not applicable
    Own = {csv("own-scores.csv")},
    All = {csv("scores.csv")},
    OwnKeys = List.Buffer(List.Transform(Own[repo], Text.Lower)),
    Rest = Table.SelectRows(All, each not List.Contains(OwnKeys, Text.Lower([repo]))),
    Merged = Table.Distinct(Table.Buffer(Table.Combine({{Own, Rest}})), {{{{"repo", Comparer.OrdinalIgnoreCase}}}}),
    Both = Table.SelectColumns(Merged, {{"repo"}} & {quoted(CHECKS)}, MissingField.UseNull),
    Filled = Table.ReplaceValue(Both, null, "", Replacer.ReplaceValue, {quoted(CHECKS)}),
    Long = Table.UnpivotOtherColumns(Filled, {{"repo"}}, "CheckId", "Raw"),
    Bad = Table.RowCount(Table.SelectRows(Long, each not List.Contains({{"1", "0", "?", ""}}, [Raw]))),
    S = Table.AddColumn(Long, "Status", each if [Raw] = "1" then "Met" else if [Raw] = "0" then "Not met" else if [Raw] = "?" then "Could not be read" else "Not applicable", type text),
    M = Table.AddColumn(S, "Met", each if [Raw] = "1" then 1 else if [Raw] = "0" then 0 else null, Int64.Type),
    R = Table.RenameColumns(Table.RemoveColumns(M, {{"Raw"}}), {{{{"repo", "Repo"}}}}),
    Result = if Bad > 0 then error Error.Record("Estate score error", Text.From(Bad) & " check cells are not 1, 0, ? or empty") else R
in
    Result'''

CHECKS_Q = f'''let
    // The check catalogue (points, standard, action, effort) as tools/estate_score.py defines it
    J = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "{BASE}scores.json"])),
    T = Table.FromRecords(J[checks], {{"id", "points", "standard", "title", "action", "effort"}}, MissingField.UseNull),
    Area = Table.AddColumn(T, "CheckGroup", each Text.Start([id], 2), type text),
    R = Table.RenameColumns(Area, {{{{"id", "CheckId"}}, {{"points", "Points"}}, {{"standard", "Standard"}}, {{"title", "Check"}}, {{"action", "Action"}}, {{"effort", "Effort"}}}}),
    Typed = Table.TransformColumnTypes(R, {{{{"CheckId", type text}}, {{"Points", Int64.Type}}, {{"Standard", type text}}, {{"Check", type text}}, {{"Action", type text}}, {{"Effort", type text}}}}),
    Dated = Table.AddColumn(Typed, "ScoredOn", each Date.FromText(J[asof], [Format = "yyyy-MM-dd"]), type date),
    Errors = Table.RowCount(Table.SelectRowsWithErrors(Dated, {{"Points", "ScoredOn"}})),
    Result = if Errors > 0 then error Error.Record("Estate score error", Text.From(Errors) & " checks have points or a date that does not parse") else Dated
in
    Result'''

QUERIES = {"ScoredRepos": SCORED, "RepoChecks": REPO_CHECKS, "Checks": CHECKS_Q}


def flat(m):
    """One line, comments removed, for Power Query Online's formula bar."""
    no_comments = re.sub(r"^\s*//.*$", "", m, flags=re.M)
    return re.sub(r"\s*\n\s*", " ", no_comments).strip()


def main():
    for d in ("queries", "flat"):
        (HERE / d).mkdir(exist_ok=True)
    for name, m in QUERIES.items():
        (HERE / "queries" / f"{name}.pq").write_text(m + "\n")
        (HERE / "flat" / f"{name}.pq").write_text(flat(m) + "\n")
    print(len(QUERIES), "queries")


if __name__ == "__main__":
    main()

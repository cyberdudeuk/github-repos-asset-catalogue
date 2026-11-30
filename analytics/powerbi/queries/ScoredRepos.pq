let
    // Every scored repository: catalogue-wide scores plus the owner's own estate (own scores win on overlap)
    Own = Table.AddColumn(Table.PromoteHeaders(Csv.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/github-repos-asset-catalogue/main/docs/estate-score/own-scores.csv"]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = false]), "Source", each "Own estate", type text),
    All = Table.AddColumn(Table.PromoteHeaders(Csv.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/github-repos-asset-catalogue/main/docs/estate-score/scores.csv"]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = false]), "Source", each "Catalogue", type text),
    // Repo keys compare case-insensitively, as the model engine does (DEFRA/quke = Defra/quke)
    OwnKeys = List.Buffer(List.Transform(Own[repo], Text.Lower)),
    Rest = Table.SelectRows(All, each not List.Contains(OwnKeys, Text.Lower([repo]))),
    Both = Table.Distinct(Table.Buffer(Table.Combine({Own, Rest})), {{"repo", Comparer.OrdinalIgnoreCase}}),
    Org = Table.AddColumn(Both, "Organisation", each Text.BeforeDelimiter([repo], "/"), type text),
    Kept = Table.RemoveColumns(Org, {"FD-01", "FD-02", "FD-03", "FD-04", "FD-05", "CH-01", "CH-02", "CH-03", "CH-04", "CH-05", "DG-01", "DG-02", "DG-03", "DG-04", "DG-05", "SH-01", "SH-02", "SH-03", "SH-04", "SH-05", "SH-06", "AL-01", "AL-02", "AL-03"}),
    Num = Table.TransformColumns(Kept, {{"score", each if _ = null or _ = "" then null else Number.From(_, "en-GB"), type number}, {"gap", each if _ = null or _ = "" then null else Number.From(_, "en-GB"), type number}, {"recent_authors", each if _ = null or _ = "" then null else Int64.From(_), Int64.Type}, {"last_commit", each if _ = null or _ = "" then null else Date.FromText(_, [Format = "yyyy-MM-dd"]), type date}, {"meets_target", each if _ = null or _ = "" then null else if _ = "True" then true else if _ = "False" then false else error "meets_target: " & _, type logical}}),
    R = Table.RenameColumns(Num, {{"repo", "Repo"}, {"kind", "Kind"}, {"kind_inferred", "KindInferred"}, {"score", "Score"}, {"band", "Band"}, {"target", "Target"}, {"meets_target", "MeetsTarget"}, {"gap", "Gap"}, {"last_commit", "LastCommit"}, {"recent_authors", "RecentAuthors"}, {"top_actions", "TopActions"}}),
    Typed = Table.TransformColumnTypes(R, {{"Repo", type text}, {"Kind", type text}, {"KindInferred", type text}, {"Band", type text}, {"Target", type text}, {"TopActions", type text}}),
    Errors = Table.RowCount(Table.SelectRowsWithErrors(Typed, {"Score", "Gap", "RecentAuthors", "LastCommit", "MeetsTarget"})),
    Result = if Errors > 0 then error Error.Record("Estate score error", Text.From(Errors) & " rows have a value that does not parse") else Typed
in
    Result

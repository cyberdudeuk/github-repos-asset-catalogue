let
    // One row per repository and check: 1 met, 0 not met, ? could not be read, empty not applicable
    Own = Table.PromoteHeaders(Csv.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/github-repos-asset-catalogue/main/docs/estate-score/own-scores.csv"]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = false]),
    All = Table.PromoteHeaders(Csv.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/github-repos-asset-catalogue/main/docs/estate-score/scores.csv"]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = false]),
    OwnKeys = List.Buffer(List.Transform(Own[repo], Text.Lower)),
    Rest = Table.SelectRows(All, each not List.Contains(OwnKeys, Text.Lower([repo]))),
    Merged = Table.Distinct(Table.Buffer(Table.Combine({Own, Rest})), {{"repo", Comparer.OrdinalIgnoreCase}}),
    Both = Table.SelectColumns(Merged, {"repo"} & {"FD-01", "FD-02", "FD-03", "FD-04", "FD-05", "CH-01", "CH-02", "CH-03", "CH-04", "CH-05", "DG-01", "DG-02", "DG-03", "DG-04", "DG-05", "SH-01", "SH-02", "SH-03", "SH-04", "SH-05", "SH-06", "AL-01", "AL-02", "AL-03"}, MissingField.UseNull),
    Filled = Table.ReplaceValue(Both, null, "", Replacer.ReplaceValue, {"FD-01", "FD-02", "FD-03", "FD-04", "FD-05", "CH-01", "CH-02", "CH-03", "CH-04", "CH-05", "DG-01", "DG-02", "DG-03", "DG-04", "DG-05", "SH-01", "SH-02", "SH-03", "SH-04", "SH-05", "SH-06", "AL-01", "AL-02", "AL-03"}),
    Long = Table.UnpivotOtherColumns(Filled, {"repo"}, "CheckId", "Raw"),
    Bad = Table.RowCount(Table.SelectRows(Long, each not List.Contains({"1", "0", "?", ""}, [Raw]))),
    S = Table.AddColumn(Long, "Status", each if [Raw] = "1" then "Met" else if [Raw] = "0" then "Not met" else if [Raw] = "?" then "Could not be read" else "Not applicable", type text),
    M = Table.AddColumn(S, "Met", each if [Raw] = "1" then 1 else if [Raw] = "0" then 0 else null, Int64.Type),
    R = Table.RenameColumns(Table.RemoveColumns(M, {"Raw"}), {{"repo", "Repo"}}),
    Result = if Bad > 0 then error Error.Record("Estate score error", Text.From(Bad) & " check cells are not 1, 0, ? or empty") else R
in
    Result

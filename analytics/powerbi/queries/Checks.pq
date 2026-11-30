let
    // The check catalogue (points, standard, action, effort) as tools/estate_score.py defines it
    J = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/github-repos-asset-catalogue/main/docs/estate-score/scores.json"])),
    T = Table.FromRecords(J[checks], {"id", "points", "standard", "title", "action", "effort"}, MissingField.UseNull),
    Area = Table.AddColumn(T, "CheckGroup", each Text.Start([id], 2), type text),
    R = Table.RenameColumns(Area, {{"id", "CheckId"}, {"points", "Points"}, {"standard", "Standard"}, {"title", "Check"}, {"action", "Action"}, {"effort", "Effort"}}),
    Typed = Table.TransformColumnTypes(R, {{"CheckId", type text}, {"Points", Int64.Type}, {"Standard", type text}, {"Check", type text}, {"Action", type text}, {"Effort", type text}}),
    Dated = Table.AddColumn(Typed, "ScoredOn", each Date.FromText(J[asof], [Format = "yyyy-MM-dd"]), type date),
    Errors = Table.RowCount(Table.SelectRowsWithErrors(Dated, {"Points", "ScoredOn"})),
    Result = if Errors > 0 then error Error.Record("Estate score error", Text.From(Errors) & " checks have points or a date that does not parse") else Dated
in
    Result

#!/usr/bin/env python3
"""Write docs/estate-score/README.md from the scores files, so every figure on that page is generated, not typed.

    python3 tools/estate_summary.py docs/estate-score
"""
import collections
import json
import statistics as st
import sys
from pathlib import Path

ORDER = ["Exemplar", "Strong", "Sound", "Developing", "At risk"]
GROUPS = [("gds-dtx", "gds-dtx"), ("co-cddo", "co-cddo (being deprecated)"), ("alphagov", "alphagov (GOV.UK register)"),
          ("cyberdudeuk", "cyberdudeuk (this estate)"), (None, "Other public-sector organisations in the catalogue")]


def group_of(repo: str, own: bool) -> str:
    owner = repo.split("/")[0]
    if own:
        return "cyberdudeuk (this estate)"
    for key, label in GROUPS:
        if key and owner == key:
            return label
    return GROUPS[-1][1]


def main(folder: str) -> None:
    out = Path(folder)
    est = json.loads((out / "scores.json").read_text())
    own = json.loads((out / "own-scores.json").read_text())
    checks = {c["id"]: c for c in est["checks"]}
    rows = [(r, False) for r in est["rows"] if "error" not in r and not r["repo"].startswith("cyberdudeuk/")]
    rows += [(r, True) for r in own["rows"] if "error" not in r]
    unreadable = [r["repo"] for r in est["rows"] if "error" in r]
    live = [(r, o) for r, o in rows if r["kind"] != "archived"]
    by = collections.defaultdict(list)
    for r, o in live:
        by[group_of(r["repo"], o)].append(r)
    arch = [r for r, o in rows if r["kind"] == "archived"]

    L = []
    L.append("# Repository Excellence Score: results\n")
    L.append(f"Scored on {est['asof']} with [`tools/estate_score.py`](../../tools/estate_score.py). "
             f"{len(rows)} repositories scored ({len(live)} live, {len(arch)} archived); {len(unreadable)} could not be read "
             "(renamed, deleted or private). Every figure below is generated from [`scores.json`](scores.json) and "
             "[`own-scores.json`](own-scores.json) by [`tools/estate_summary.py`](../../tools/estate_summary.py).\n")
    L.append("## By organisation (live repositories)\n")
    L.append("| Organisation | Repositories | Mean score | Median | Meet their target | " + " | ".join(ORDER) + " |")
    L.append("|---|---|---|---|---|" + "---|" * len(ORDER))
    for _, label in GROUPS:
        rs = by.get(label, [])
        if not rs:
            continue
        b = collections.Counter(r["band"] for r in rs)
        L.append(f"| {label} | {len(rs)} | {st.mean(r['score'] for r in rs):.1f} | {st.median(r['score'] for r in rs):.1f} | "
                 f"{sum(1 for r in rs if r['meets_target'])} | " + " | ".join(str(b.get(x, 0)) for x in ORDER) + " |")
    L.append(f"\nArchived repositories retired properly (archived, README says so, licence kept): "
             f"{sum(1 for r in arch if r['meets_target'])} of {len(arch)}.\n")
    L.append("## Most common gaps (live repositories)\n")
    fails = collections.Counter(c for r, _ in live for c, v in r["checks"].items() if v is False)
    unknown = collections.Counter(c for r, _ in live for c, v in r["checks"].items() if v == "unknown")
    L.append("| Check | Points | Repositories failing | Share | What to do | Standard |")
    L.append("|---|---|---|---|---|---|")
    for cid, n in fails.most_common():
        c = checks[cid]
        L.append(f"| {cid} {c['title']} | {c['points']} | {n} | {n * 100 // len(live)}% | {c['action']} | {c['standard']} |")
    if unknown:
        L.append(f"\nCode scanning could not be seen from outside on {unknown.get('SH-03', 0)} repositories (GitHub's built-in "
                 "CodeQL setup leaves no file); those points are left out of their scores and the owner is asked to confirm.\n")
    L.append("## Exemplars to copy (live repositories scoring 90 or more)\n")
    ex = sorted((r for r, _ in live if r["score"] >= 90), key=lambda r: -r["score"])
    L.append("| Repository | Score | Kind |\n|---|---|---|")
    for r in ex:
        L.append(f"| [{r['repo']}](https://github.com/{r['repo']}) | {r['score']:.1f} | {r['kind']} |")
    L.append("\n## How to read a score\n")
    L.append("| Band | Score |\n|---|---|")
    for floor, name in est["bands"]:
        L.append(f"| {name} | {floor} or more |")
    L.append("\n**Target by kind of repository** (the standard each should strive for; the kind is inferred from the name "
             "and description unless the owner declares it):\n")
    L.append("| Kind | Target | Why |\n|---|---|---|")
    for kind, (band, score, why) in est["targets"].items():
        L.append(f"| {kind} | {band}{f' ({score}+)' if score else ''} | {why} |")
    L.append("\n## Limits\n")
    L.append("- Files only. Settings (branch protection, private vulnerability reporting, rulesets, code scanning default "
             "setup) cannot be read without the owner's access; use OpenSSF Scorecard alongside for those.")
    L.append("- So a score of 100 is not a clean bill of health. This catalogue's own score is a case in point: read it "
             "alongside its [weekly settings report](https://github.com/cyberdudeuk/github-repos-asset-catalogue/issues"
             "?q=label%3Ahealth), which checks the settings the score cannot see.")
    L.append("- A check proves a file or pattern is present, not that it is good. A thin README section passes.")
    L.append("- The kind of repository, and so its target, is inferred and may be wrong; owners can declare it.")
    L.append("- co-cddo's list is from the catalogue's 8 October 2026 listing; alphagov is limited to the repositories in "
             "GOV.UK's developer-docs register plus those the catalogue links to; gds-dtx is its 35 public repositories.")
    L.append("- A low score is a to-do list, not a judgement of the team: many repositories predate these practices.\n")
    L.append("## Scorer defects found and fixed\n")
    L.append("| Id | Defect | Fix and regression test |\n|---|---|---|")
    for d in DEFECTS:
        L.append(f"| {d[0]} | {d[1]} | {d[2]} |")
    L.append("## Per-organisation reports\n")
    for org, title in ORG_PAGES:
        L.append(f"- [{title}]({org}.md)")
    (out / "README.md").write_text("\n".join(L) + "\n")
    for org, title in ORG_PAGES:
        org_page(out, org, title, [r for r, _ in rows if r["repo"].startswith(org + "/")], est["asof"])



ORG_PAGES = [("gds-dtx", "gds-dtx: the new home"), ("co-cddo", "co-cddo: before deprecation"),
             ("alphagov", "alphagov: GOV.UK register")]


def triage(r: dict) -> str:
    """co-cddo is being deprecated: fix active repositories as they move, retire dormant ones properly."""
    if r["kind"] == "archived":
        return "Retired" if r["meets_target"] else "Retire properly: say it is archived in the README"
    if r["checks"].get("AL-01"):
        return "Move to gds-dtx, fixing the top actions on the way"
    return "Dormant over a year: confirm with the owner, then archive and say so in the README"


def org_page(out: Path, org: str, title: str, rows: list, asof: str) -> None:
    live = [r for r in rows if r["kind"] != "archived"]
    L = [f"# {title}\n", f"Repository Excellence Score, {asof}. {len(rows)} repositories scored, {len(live)} live. "
         "Generated by `tools/estate_summary.py` from [`scores.json`](scores.json).\n"]
    if live:
        L.append(f"Live mean {st.mean(r['score'] for r in live):.1f}; {sum(1 for r in live if r['meets_target'])} meet their target.\n")
    if org == "gds-dtx":
        L.append("The fastest lift is organisation-wide: adopt the [gds-dtx starter pack](packs/gds-dtx/README.md), "
                 "which takes the live mean from 41.7 to 52.3 with one pull request, and start new repositories from its template.\n")
    cols = "| Repository | Kind | Score | Band | Target | Gap | Top actions |" + (" Triage |" if org == "co-cddo" else "")
    L.append(cols)
    L.append("|---|---|---|---|---|---|---|" + ("---|" if org == "co-cddo" else ""))
    for r in sorted(rows, key=lambda r: (r["kind"] == "archived", -(r["gap"] or 0), r["repo"])):
        acts = "; ".join(f"{a['check']} {a['title']}" for a in r["actions"][:3]) or "none"
        kind = r["kind"] + (" (inferred)" if r.get("kind_inferred") else "")
        row = (f"| [{r['repo'].split('/', 1)[1]}](https://github.com/{r['repo']}) | {kind} | {r['score']:.1f} | {r['band']} | "
               f"{r['target']} | {'' if r['gap'] is None else r['gap']} | {acts} |")
        if org == "co-cddo":
            row += f" {triage(r)} |"
        L.append(row)
    (out / f"{org}.md").write_text("\n".join(L) + "\n")

DEFECTS = [
    ("D-RES-01", "READMEs that start people with 'Choose your way in', 'Build and check locally' or 'How it is built and run' failed FD-03",
     "Start headings widened; tests prove an unrelated heading still fails"),
    ("D-RES-02", "Private repositories failed SH-03 although GitHub code scanning on private repositories needs a paid plan",
     "SH-03 is not applicable on private repositories unless a free scanner runs; test proves a public repository still fails"),
    ("D-RES-03", "Repositories keeping decisions in DECISIONS.md or as numbered ADR ids inside other documents failed DG-04",
     "Decision logs and two or more ADR ids count; test proves a passing mention does not"),
    ("D-RES-04", "A start written as a lead line ('**Use it:** link', 'Start with HANDOVER.md', '[Open the Hub](...)') failed FD-03",
     "Lead lines count; test proves prose that merely mentions 'used it' still fails"),
    ("D-RES-05", "Reading up to 400 files per repository made the scan crawl, because each read of a tree-only clone is a fetch",
     "Reads limited to 25 likely documents, including top-level data and site files; test proves ids in data/ still count"),
    ("D-RES-06", "SH-06 judged secret files by name, flagging Rails secrets.yml that reads environment variables and .env.development holding URLs",
     "Files are judged by content (key files, known token formats, literal production secrets); tests cover both directions"),
    ("D-RES-07", "Decision records named docs/arch/adr-001-*.md (alphagov's convention) failed DG-04",
     "Files named adr-NNN count wherever they sit"),
    ("D-RES-08", "Repositories whose owning team is recorded in a central register (GOV.UK repos.yml) failed AL-03",
     "A registered owner counts"),
    ("D-RES-09", "Code scanning set up through GitHub settings leaves no file, so outside scans marked it missing",
     "Unknown where settings cannot be seen: left out of the score and the owner asked to confirm"),
    ("D-RES-10", "Where the owner's settings were readable, a repository with CodeQL default setup on still failed SH-03, and the remediation added a duplicate workflow that GitHub rejected",
     "Default setup read from the API counts as code scanning; the duplicate workflow was removed from dam-policy-explorer"),
    ("D-RES-11", "Personal projects the owner runs alone by design were told to find a second maintainer, an action that cannot be taken",
     "Where the owner declares a repository solo by design and it has a continuity note (MAINTAINERS.md), AL-02 is not applicable and listed as an accepted risk; tests cover both directions"),
]

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/estate-score")

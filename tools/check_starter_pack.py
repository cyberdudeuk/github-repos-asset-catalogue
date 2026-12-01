"""Check the gds-dtx starter pack (docs/estate-score/packs/gds-dtx) against the rules it claims to meet.

Each check exists because of a defect in the pack's own register (the pack README, "Defects found and fixed"):

  SP-01  template licence is named LICENCE, titled "The MIT License", with the GDS Way copyright line   D-PACK-01
  SP-02  publiccode.yml has every mandatory key, and its copyright owner matches the licence             D-PACK-02
  SP-03  issue forms link the privacy notice, use only GitHub's default labels, and claim nothing false  D-PACK-03, D-PACK-06
  SP-04  workflow templates use $default-branch, one CodeQL language each, file patterns, pinned actions  D-PACK-04
  SP-05  dependabot.yml: a cooldown of 7 days or more, and only ecosystems whose manifest exists         D-PACK-05
  SP-06  the pack README says what is not free on private repositories                                   D-PACK-07
  SP-07  SECURITY.md gives a private route on GitHub and an acknowledgement time                         D-PACK-08
  SP-08  every relative link in every Markdown file of the pack points to a file in the pack            D-PACK-01, D-PACK-10
  SP-09  pack documents: prose goes in lists; a table holds only short values and no bare codes        D-PACK-09
  SP-10  every defect id this script cites has a row in the README register, naming a check that exists  D-PACK-11

Usage:  python3 -I tools/check_starter_pack.py [--pack DIR] [--self-test]
Standard library plus PyYAML, which CI installs.
"""
import argparse
import json
import pathlib
import re
import shutil
import sys
import tempfile

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACK = ROOT / "docs" / "estate-score" / "packs" / "gds-dtx"
COPYRIGHT = re.compile(r"^Copyright \(c\) \d{4}(-\d{4})? (Crown Copyright \(Government Digital Service\))$", re.M)
DEFAULT_LABELS = {"bug", "documentation", "duplicate", "enhancement", "good first issue", "help wanted",
                  "invalid", "question", "wontfix"}
MANIFESTS = {"npm": ["package.json"], "pip": ["requirements.txt", "pyproject.toml", "setup.py"],
             "github-actions": None}
PINNED = re.compile(r"uses:\s*[\w.-]+/[\w./-]+@[0-9a-f]{40} # v\d")


def _licence(t):
    names = [p.name for p in t.iterdir() if p.is_file() and p.name.lower().startswith("licen")]
    return names


def sp01(pack):
    t = pack / "template-repository"
    names = _licence(t)
    if not names:
        return ["no licence file in the template"]
    out = []
    for n in names:
        if not re.fullmatch(r"LICENCE(\.md)?", n):
            out.append(f"{n}: the GDS Way asks for LICENCE or LICENCE.md (British spelling)")
    good = [n for n in names if re.fullmatch(r"LICENCE(\.md)?", n)]
    for n in good:
        text = (t / n).read_text(encoding="utf-8")
        first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        if first != "The MIT License":
            out.append(f"{n}: first line is '{first}', the GDS Way asks for the title 'The MIT License'")
        if not COPYRIGHT.search(text):
            out.append(f"{n}: no 'Copyright (c) YEAR Crown Copyright (Government Digital Service)' line")
    return out


def _holder(pack):
    for n in _licence(pack / "template-repository"):
        m = COPYRIGHT.search((pack / "template-repository" / n).read_text(encoding="utf-8"))
        if m:
            return m.group(2)
    return None


def sp02(pack):
    p = pack / "template-repository" / "publiccode.yml"
    try:
        d = yaml.safe_load(p.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        return [f"publiccode.yml unreadable: {e}"]
    out = []
    for key in ("publiccodeYmlVersion", "name", "url", "platforms", "developmentStatus", "softwareType",
                "description", "legal", "maintenance", "localisation"):
        if key not in d:
            out.append(f"publiccode.yml: mandatory key '{key}' missing")
    descs = (d.get("description") or {}).values()
    if not any(150 <= len(str(x.get("longDescription", ""))) <= 10000 for x in descs):
        out.append("publiccode.yml: no language has a longDescription of 150 to 10,000 characters")
    if not any(isinstance(x.get("features"), list) and x.get("features") for x in descs):
        out.append("publiccode.yml: no language lists any features")
    m = d.get("maintenance") or {}
    if m.get("type") in ("internal", "community"):
        contacts = m.get("contacts") or []
        if not contacts or not all(isinstance(c, dict) and c.get("name") for c in contacts):
            out.append("publiccode.yml: maintenance type internal or community needs contacts, each with a name")
    loc = d.get("localisation") or {}
    if "localisationReady" not in loc or not loc.get("availableLanguages"):
        out.append("publiccode.yml: localisation needs localisationReady and availableLanguages")
    owner = (d.get("legal") or {}).get("mainCopyrightOwner")
    holder = _holder(pack)
    if owner and holder and owner != holder:
        out.append(f"publiccode.yml: mainCopyrightOwner '{owner}' differs from the licence's '{holder}'")
    return out


def sp03(pack):
    out = []
    for f in sorted((pack / "dotgithub" / ".github" / "ISSUE_TEMPLATE").glob("*.yml")):
        if f.name == "config.yml":
            continue
        text = f.read_text(encoding="utf-8")
        d = yaml.safe_load(text)
        if "PRIVACY.md" not in text:
            out.append(f"{f.name}: privacy notice is not linked")
        if re.search(r"delete your issue", text, re.I):
            out.append(f"{f.name}: says people can delete their issue, but only administrators can")
        extra = set(d.get("labels") or []) - DEFAULT_LABELS
        if extra:
            out.append(f"{f.name}: labels {sorted(extra)} are not GitHub defaults, so they may silently not apply")
    return out


def sp04(pack):
    out = []
    wt = pack / "dotgithub" / "workflow-templates"
    for f in sorted(wt.glob("*.yml")):
        text = f.read_text(encoding="utf-8")
        d = yaml.safe_load(text)
        if re.search(r"branches:\s*\[\s*main\s*\]|^\s*-\s*main\s*$", text, re.M):
            out.append(f"{f.name}: names the branch 'main'; use $default-branch")
        for line in re.findall(r"^\s*-?\s*uses:.*$", text, re.M):
            if not PINNED.search(line):
                out.append(f"{f.name}: action not pinned to a commit with a version comment: {line.strip()}")
        top = d.get("permissions")
        if top is None or (isinstance(top, dict) and "write" in top.values()) or top == "write-all":
            out.append(f"{f.name}: top-level permissions missing or include write")
        props = wt / (f.stem + ".properties.json")
        if not props.exists():
            out.append(f"{f.name}: no {props.name}")
        if f.name.startswith("codeql"):
            langs = set(re.findall(r"languages:\s*([\w-]+)", text))
            if re.search(r"languages:\s*\$\{\{", text):
                out.append(f"{f.name}: languages come from a matrix; each CodeQL template should scan one fixed language")
            elif len(langs) != 1:
                out.append(f"{f.name}: a CodeQL template should scan exactly one fixed language, got {sorted(langs)}")
            elif props.exists() and langs != {"actions"} and not json.loads(props.read_text()).get("filePatterns"):
                out.append(f"{props.name}: no filePatterns, so GitHub suggests it to repositories without the language")
    return out


def sp05(pack):
    t = pack / "template-repository"
    d = yaml.safe_load((t / ".github" / "dependabot.yml").read_text(encoding="utf-8"))
    out = []
    for u in d.get("updates") or []:
        eco = u.get("package-ecosystem")
        days = (u.get("cooldown") or {}).get("default-days")
        if not isinstance(days, int) or days < 7:
            out.append(f"dependabot.yml {eco}: cooldown default-days is {days}, want 7 or more")
        need = MANIFESTS.get(eco, [])
        if need is not None and not any((t / m).exists() for m in need):
            out.append(f"dependabot.yml {eco}: switched on but the template has no {' or '.join(need) or 'manifest'}")
    return out


def sp06(pack):
    # Look only in the section that makes the claim: the product names also appear in the decisions table, so a
    # whole-file search passed with the claim unqualified (found by the self-test, D-PACK-07).
    text = (pack / "README.md").read_text(encoding="utf-8")
    m = re.search(r"^### What is free and what is not\n(.*?)(?=^#)", text, re.M | re.S)
    if not m:
        return ["README has no 'What is free and what is not' section"]
    sec = m.group(1)
    if not (re.search(r"private", sec, re.I) and "Code Security" in sec and "Secret Protection" in sec):
        return ["README's free section does not say private repositories need Code Security and Secret Protection"]
    return []


def sp07(pack):
    text = (pack / "dotgithub" / "SECURITY.md").read_text(encoding="utf-8")
    out = []
    # The route itself (Security tab, then the button), not the "## Report a vulnerability" heading, which a
    # plain substring search matched (found by the self-test, D-PACK-08).
    if not re.search(r"\*\*Security\*\*.{0,40}\*\*Report a vulnerability\*\*", text, re.S):
        out.append("SECURITY.md: no private reporting route on GitHub (Security > Report a vulnerability)")
    if not re.search(r"\b\d+ working days\b", text):
        out.append("SECURITY.md: no acknowledgement time (OSPS-VM-01.01 asks for a clear timeframe)")
    return out


def sp08(pack):
    # Every Markdown file, not just the template README: CONTRIBUTING linked files that only exist after the
    # pack is copied into gds-dtx/.github, so the links were broken wherever the pack itself is read (D-PACK-10).
    out = []
    for md in sorted(pack.rglob("*.md")):
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", md.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:", target):
                continue
            rel = pathlib.PurePosixPath(md.relative_to(pack).parent) / target
            # A link that leaves the pack is checked against the real repository, so a copy of the pack (as in
            # the self-test) neither breaks it nor lets it hide a planted defect.
            base = PACK if ".." in rel.parts else pack
            if not (base / rel).exists():
                out.append(f"{md.relative_to(pack)} links to {target}, which does not exist")
    return out


def sp09(pack):
    # On a phone, GitHub cannot make a table narrower than its longest words, so any table with prose or long paths
    # pushed its last column off-screen, even at three columns (D-PACK-09, found twice by visual inspection).
    # Rule: prose goes in lists; a table may only hold short values (12 characters or fewer after the first column).
    out = []
    for name in ("README.md", "MAPPING.md"):
        lines = (pack / name).read_text(encoding="utf-8").splitlines()
        for n, line in enumerate(lines, 1):
            if not line.startswith("|") or set(line) <= set("|-: "):
                continue
            if n < len(lines) and set(lines[n]) <= set("|-: ") and lines[n].startswith("|"):
                continue  # header row: its words wrap
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if any(c in ("K", "V") for c in cells):
                out.append(f"{name}:{n}: a cell holds only a code; write what it means")
            if len(cells) > 3 or any(len(c) > 12 for c in cells[1:]):
                out.append(f"{name}:{n}: prose in a table overflows a phone screen; use a list")
        # A comment after a command sat off-screen on a phone, so two commands looked identical (D-PACK-09).
        fenced = False
        for n, line in enumerate(lines, 1):
            if line.startswith("```"):
                fenced = not fenced
            elif fenced and re.search(r"\S\s+#\s", line):
                out.append(f"{name}:{n}: comment after a command; put it on its own line above")
    return out


def sp10(pack):
    # The rows explaining D-PACK-01 to 08 lived in a generated file and were lost on the next refresh (D-PACK-11).
    cited = set(re.findall(r"D-PACK-\d+", pathlib.Path(__file__).read_text(encoding="utf-8").split('"""')[1]))
    text = (pack / "README.md").read_text(encoding="utf-8")
    if "## Defects found and fixed" not in text:
        return ["README has no 'Defects found and fixed' section"]
    reg_text = text.split("## Defects found and fixed", 1)[1]
    rows = {m.group(1): m.group(2) for m in re.finditer(r"^\*\*(D-PACK-\d+)\*\*\n((?:- .*\n?)+)", reg_text, re.M)}
    out = [f"{d} is cited by this script but has no row in the README register" for d in sorted(cited - set(rows))]
    for d, rest in sorted(rows.items()):
        for sp in re.findall(r"SP-\d+", rest):
            if sp not in CHECKS:
                out.append(f"README register {d} names {sp}, which is not a check")
    return out


CHECKS = {"SP-01": sp01, "SP-02": sp02, "SP-03": sp03, "SP-04": sp04, "SP-05": sp05, "SP-06": sp06,
          "SP-07": sp07, "SP-08": sp08, "SP-09": sp09, "SP-10": sp10}


def run(pack):
    return {cid: fn(pack) for cid, fn in CHECKS.items()}


def _sub(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text, f"self-test fixture is stale: {old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def self_test():
    """Plant each original defect in a copy of the pack and require the matching check to fail."""
    failures = [f"{c}: {m}" for c, ms in run(PACK).items() for m in ms]
    if failures:
        print("The pack itself fails:\n  " + "\n  ".join(failures))
        return 1
    t = "template-repository"
    d = "dotgithub"
    plants = {
        "SP-01": lambda p: (p / t / "LICENCE").rename(p / t / "LICENSE"),
        "SP-01b": lambda p: _sub(p / t / "LICENCE", "The MIT License", "MIT License"),
        "SP-02": lambda p: _sub(p / t / "publiccode.yml", "    features:\n", "    unused:\n"),
        "SP-02b": lambda p: _sub(p / t / "publiccode.yml", "    - name: Replace with the maintainer's name\n", "    []\n"),
        "SP-02c": lambda p: _sub(p / t / "publiccode.yml", "Crown Copyright (Government Digital Service)", "Crown copyright"),
        "SP-03": lambda p: _sub(p / d / ".github/ISSUE_TEMPLATE/question.yml", "You can edit what you wrote at any time.",
                                "You can delete your issue at any time."),
        "SP-03b": lambda p: _sub(p / d / ".github/ISSUE_TEMPLATE/bug_report.yml", '["bug"]', '["bug", "triage"]'),
        "SP-03c": lambda p: _sub(p / d / ".github/ISSUE_TEMPLATE/bug_report.yml",
                                 "[Privacy notice](https://github.com/gds-dtx/.github/blob/main/PRIVACY.md)", "Privacy notice"),
        "SP-04": lambda p: _sub(p / d / "workflow-templates/codeql-python.yml", "branches: [$default-branch]", "branches: [main]"),
        "SP-04b": lambda p: _sub(p / d / "workflow-templates/codeql-python.yml", "languages: python",
                                 "languages: ${{ matrix.language }}"),
        "SP-04c": lambda p: _sub(p / d / "workflow-templates/codeql-python.properties.json", '"filePatterns"', '"unused"'),
        "SP-04d": lambda p: _sub(p / d / "workflow-templates/scorecard.yml",
                                 "ossf/scorecard-action@23f22cd43608bae7a1f1fa2603d7314dee9538a5 # v2.6.0",
                                 "ossf/scorecard-action@v2.6.0"),
        "SP-05": lambda p: _sub(p / t / ".github/dependabot.yml", "cooldown: {default-days: 7}\n    groups",
                                "groups"),
        "SP-05b": lambda p: _sub(p / t / ".github/dependabot.yml", "  # - package-ecosystem: npm          # needs package.json\n"
                                 "  #   directory: \"/\"\n  #   schedule: {interval: weekly, day: monday}\n"
                                 "  #   cooldown: {default-days: 7}\n",
                                 "  - package-ecosystem: npm\n    directory: \"/\"\n    schedule: {interval: weekly, day: monday}\n"
                                 "    cooldown: {default-days: 7}\n"),
        "SP-06": lambda p: _sub(p / "README.md", "GitHub Code Security", "nothing extra"),
        "SP-07": lambda p: _sub(p / d / "SECURITY.md", "**5 working days**", "**promptly**"),
        "SP-07b": lambda p: _sub(p / d / "SECURITY.md", "**Report a vulnerability**", "**report it**"),
        "SP-08": lambda p: _sub(p / t / "README.md", "(LICENCE)", "(LICENSE)"),
        "SP-08b": lambda p: _sub(p / d / "CONTRIBUTING.md", "(https://github.com/gds-dtx/.github/blob/main/LICENCE.md)",
                                 "(LICENCE.md)"),
        "SP-09": lambda p: _sub(p / "README.md", "| Today | 41.7 | 30 of 34 |",
                                "| Today | 41.7 | 30 of 34 | x |"),
        "SP-09d": lambda p: _sub(p / "README.md", "| Today | 41.7 | 30 of 34 |",
                                 "| Today | 41.7 | 30 of the 34 live repositories |"),
        "SP-09c": lambda p: _sub(p / "MAPPING.md", "**`CODEOWNERS`**\n",
                                 "| Item | GDS Way | NCSC theme |\n|---|---|---|\n| `CODEOWNERS` | Code review | Secure design and development |\n\n**`CODEOWNERS`**\n"),
        "SP-10": lambda p: _sub(p / "README.md", "**D-PACK-05**", "**D-PACK-X5**"),
        "SP-10b": lambda p: _sub(p / "README.md", "Only github-actions on; a 7-day cooldown on every entry. SP-05\n", "Only github-actions on; a 7-day cooldown on every entry. SP-55\n"),
        "SP-09b": lambda p: _sub(p / "README.md", "| Today | 41.7 | 30 of 34 |", "| Today | K | 30 of 34 |"),
        "SP-09e": lambda p: _sub(p / "README.md", "python3 -I tools/check_starter_pack.py --self-test\n",
                                 "python3 -I tools/check_starter_pack.py --self-test  # proves each check\n"),
    }
    bad = []
    for name, plant in plants.items():
        cid = name[:5]
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp) / "pack"
            shutil.copytree(PACK, copy)
            plant(copy)
            try:
                result = CHECKS[cid](copy)
            except Exception as e:  # a crash is not a detection
                result = []
                bad.append(f"{name}: check crashed: {e!r}")
                continue
            if not result:
                bad.append(f"{name}: planted defect was not detected")
            else:
                print(f"ok  {name} detected: {result[0]}")
    if bad:
        print("SELF-TEST FAILED:\n  " + "\n  ".join(bad))
        return 1
    print(f"self-test passed: the pack meets all {len(CHECKS)} checks and all {len(plants)} planted defects were caught")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pack", type=pathlib.Path, default=PACK)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    results = run(a.pack)
    failed = 0
    for cid, msgs in results.items():
        print(f"{'FAIL' if msgs else 'pass'}  {cid}")
        for m in msgs:
            print(f"      {m}")
        failed += bool(msgs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

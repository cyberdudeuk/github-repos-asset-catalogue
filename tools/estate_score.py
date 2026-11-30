#!/usr/bin/env python3
"""Repository Excellence Score (RES): score any GitHub repository against the estate recipe.

Why this exists
    The estate recipe (docs/estate-recipe.md) says what makes a repository easy to find,
    use, trust and sustain. This tool turns that recipe into 26 checks worth 100 points,
    so every repository in an organisation, or in the whole catalogue, can be scored the
    same way, given a target standard and told exactly what to fix.

What it reuses rather than reinvents
    Each check names the existing standard it comes from: GitHub's community profile
    checklist (GH), OpenSSF Scorecard (OSSF), the GDS Way (GDSW), the gds-dtx organisation
    profile (DTX) and CHAOSS (CHAOSS). Where Scorecard already runs on a repository, its
    own score is the better security measure; RES covers the human layer Scorecard does not.

How it works
    For each repository it makes a tree-only clone (no file contents are downloaded until
    a check reads one), reads the last 50 commits, and takes in organisation-wide defaults
    from the owner's .github repository, which GitHub applies to every repository that
    lacks its own copy. It never calls the GitHub API, so it needs no token and is not rate
    limited, and it cannot see settings (branch protection, private vulnerability reporting).

Usage
    python3 tools/estate_score.py --selftest
    python3 tools/estate_score.py --repos repos.txt --out out/ [--meta meta.json] [--asof YYYY-MM-DD]
    repos.txt holds one owner/name per line. meta.json maps owner/name to
    {"archived": bool, "private": bool, "type": "..."} where those facts are known.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

GIT = ["git", "-c", "protocol.version=2"]
SHA = re.compile(r"@[0-9a-f]{40}\b")
USES = re.compile(r"^\s*-?\s*uses:\s*([^\s#]+)", re.M)
STATUS_WORDS = re.compile(
    r"\b(status|alpha|beta|live|prototype|experiment(al)?|proof of concept|discovery|"
    r"maintained|unmaintained|no longer maintained|deprecated|archived|retired|work in progress|wip|"
    r"not (actively )?maintained|actively maintained|production)\b", re.I)
# D-RES-01: READMEs written for mixed audiences start people with "Choose your way in", "Three things to try
# first", "Open the catalogue" or "Build and check locally"; those are ways to start too.
START_WORDS = re.compile(r"^#+\s*(\[?(getting started|get started|start here|quick ?start|install(ation|ing)?|usage|how to use|"
                         r"how to run|running|run (it|locally)|set ?up|setup|local development|developing|use it|"
                         r"choose your way in|try (it|first)|three things to try|open the|build( and check)? locally|"
                         r"first steps|using (it|this|the)|how it is built and run|build and (check|run)|run the checks|change it|changing it|"
                         r"build (it|both))|.*\b(get started|try first|run locally|build and check locally)\b)", re.I | re.M)
START_LINES = re.compile(r"^\s*(\*\*|__)?(use it|read it|try it|open it|start with|start here|to develop)\b[^\n]*|"
                         r"\[(\*\*)?open the [^\]]+\]\(https?://", re.I | re.M)
HELP_WORDS = re.compile(r"(contribut|support|get(ting)? help|contact|feedback|raise an issue|report (a|an) "
                        r"(issue|bug|problem)|issues/new|questions?)", re.I)
OWNER_WORDS = re.compile(r"(maintain(ed|er|ers)? by|owner|owned by|product owner|team:|responsible (team|role))", re.I)
SECRET_FILES = re.compile(r"(^|/)(\.env(\.[a-z]+)?|id_rsa|id_ed25519|credentials\.json|.*\.pem|.*\.p12|.*\.pfx|"
                          r"secrets?\.(ya?ml|json))$", re.I)
SECRET_ALLOW = re.compile(r"(\.env\.(example|sample|template|dist)$|/fixtures?/|/test(s)?/|example)", re.I)

# (id, points, standard, short title, remedial action, effort for one person)
CHECKS = [
    ("FD-01", 4, "GH", "README present", "Add a README.md", "30 minutes"),
    ("FD-02", 4, "GH, DTX", "README explains what it is", "Open the README with two or three plain sentences on what this is and who it is for", "15 minutes"),
    ("FD-03", 4, "GDSW", "README shows how to start", "Add a 'Getting started' or 'Usage' section with a first step that works", "30 minutes"),
    ("FD-04", 4, "GH", "README says how to get help or contribute", "Add a 'Get help' or 'Contributing' line linking to the issue form or contributing guide", "10 minutes"),
    ("FD-05", 4, "DTX", "README states its status", "State whether this is experimental, active, maintained, deprecated or archived", "5 minutes"),
    ("CH-01", 6, "GH, OSSF License, GDSW", "Licence file in the repository", "Add a LICENSE file (it cannot be inherited from .github)", "10 minutes"),
    ("CH-02", 4, "GH", "Contributing guide (own or organisation default)", "Add CONTRIBUTING.md here or in the organisation's .github repository", "1 hour once per organisation"),
    ("CH-03", 3, "GH", "Code of conduct (own or organisation default)", "Add CODE_OF_CONDUCT.md here or in the organisation's .github repository", "15 minutes once per organisation"),
    ("CH-04", 4, "GH, OSSF Security-Policy, GDSW", "Security policy (own or organisation default)", "Add SECURITY.md pointing to the vulnerability disclosure route", "15 minutes once per organisation"),
    ("CH-05", 3, "GH", "Issue forms or templates (own or organisation default)", "Add issue forms (bug, idea, question) here or in the organisation's .github repository", "30 minutes once per organisation"),
    ("DG-01", 4, "GDSW", "Documentation beyond the README", "Add a docs/ folder or documentation site, split into tutorials, how-to, reference and explanation", "2 hours"),
    ("DG-02", 3, "GDSW", "Change log or release notes", "Add CHANGELOG.md and record each release", "20 minutes"),
    ("DG-03", 4, "GH, GDSW", "Code owners declared", "Add .github/CODEOWNERS naming the owning team", "10 minutes"),
    ("DG-04", 2, "GDSW", "Decision records", "Record significant decisions as ADRs in docs/adr/", "30 minutes"),
    ("DG-05", 2, "GDSW", "Machine-readable metadata", "Add publiccode.yml or CITATION.cff so catalogues can harvest it", "20 minutes"),
    ("SH-01", 7, "OSSF Dependency-Update-Tool, GDSW", "Dependency updates automated", "Add .github/dependabot.yml for every package ecosystem used, including github-actions", "15 minutes"),
    ("SH-02", 6, "OSSF CI-Tests, GDSW", "Continuous integration", "Add a workflow that runs the tests and linters on every pull request", "1 hour"),
    ("SH-03", 5, "OSSF SAST, GDSW", "Code scanning", "Add CodeQL (free for public repositories) or the OpenSSF Scorecard action", "20 minutes"),
    ("SH-04", 4, "OSSF Pinned-Dependencies, GDSW", "Actions pinned to a commit", "Pin every 'uses:' to a full commit SHA with the version in a comment", "20 minutes"),
    ("SH-05", 4, "OSSF Token-Permissions, GDSW", "Least-privilege workflow tokens", "Declare 'permissions:' (read-only by default) in every workflow", "15 minutes"),
    ("SH-06", 4, "GDSW, DTX", "No secret-bearing files committed", "Remove the file, rotate anything it held, and add it to .gitignore", "1 hour plus rotation"),
    ("AL-01", 7, "OSSF Maintained, CHAOSS", "Changed in the last 12 months", "Make a maintenance release, or archive the repository and say so in the README", "varies"),
    ("AL-02", 5, "CHAOSS bus factor, OSSF Contributors", "More than one recent author", "Give a second person merge rights and record them as a maintainer", "a conversation"),
    ("AL-03", 3, "DTX, CHAOSS", "Ownership declared", "Name the owning team or role in the README or CODEOWNERS", "5 minutes"),
]
POINTS = {c[0]: c[1] for c in CHECKS}
assert sum(POINTS.values()) == 100, sum(POINTS.values())

BANDS = [(90, "Exemplar"), (75, "Strong"), (60, "Sound"), (40, "Developing"), (0, "At risk")]
# What each kind of repository should strive for. A target is a minimum band.
TARGETS = {
    "service or library": ("Exemplar", 90, "Others build on it, so it should be the example they copy"),
    "tool or guidance": ("Strong", 75, "Others use it directly, so it must be easy to start with and to trust"),
    "infrastructure as code": ("Strong", 75, "Security and ownership matter more than community files here"),
    "prototype or experiment": ("Sound", 60, "Must say it is a prototype and who owns it; full polish is not expected"),
    "profile or configuration": ("Sound", 60, "Small by design; needs a clear README and licence"),
    "archived": ("Retired properly", None, "Archived on GitHub, and the README says so and points to any successor"),
}


def band(score: float) -> str:
    return next(name for floor, name in BANDS if score >= floor)


def classify(name: str, description: str = "", archived: bool = False, declared: str | None = None) -> tuple[str, bool]:
    """Return (kind, inferred). Name and description heuristics; an owner-declared type wins."""
    if archived:
        return "archived", False
    if declared:
        return declared, False
    text = f"{name} {description}".lower()
    if re.search(r"(^\.github$|^[^/]+$)", name) and name.lower() in {".github", "profile"}:
        return "profile or configuration", True
    if re.search(r"(-iac\b|\biac\b|terraform|-tf\b|\btf-|dns|infra(structure)?\b|ansible|helm|k8s|kubernetes-config)", text):
        return "infrastructure as code", True
    if re.search(r"(prototype|experiment|\bpoc\b|proof[- ]of[- ]concept|sandbox|spike|\balpha\b|playground|hackathon|demo|test-?repo|placeholder)", text):
        return "prototype or experiment", True
    if re.search(r"(guid(e|ance)|standards?|handbook|playbook|framework|docs?\b|documentation|manual|catalogue|learning|templates?|patterns?|toolkit|cli\b|tool)", text):
        return "tool or guidance", True
    return "service or library", True


class Repo:
    """A tree-only clone, read through git so no file content is fetched until needed."""

    def __init__(self, path: Path):
        self.path = path
        out = self._git("ls-tree", "-r", "--name-only", "HEAD")
        self.files = [f for f in out.splitlines() if f]
        self.lower = {f.lower(): f for f in self.files}

    def _git(self, *args: str) -> str:
        r = subprocess.run(GIT + ["-C", str(self.path), *args], capture_output=True, text=True, timeout=300)
        return r.stdout if r.returncode == 0 else ""

    def read(self, name: str, limit: int = 200_000) -> str:
        return self._git("show", f"HEAD:{name}")[:limit]

    def find(self, pattern: str) -> list[str]:
        rx = re.compile(pattern, re.I)
        return [f for f in self.files if rx.search(f)]

    def commits(self) -> list[tuple[str, str]]:
        out = self._git("log", "-50", "--format=%cI%x09%ae")
        return [tuple(line.split("\t", 1)) for line in out.splitlines() if "\t" in line]


KEY_FILES = re.compile(r"(^|/)(id_rsa|id_ed25519|.*\.pem|.*\.p12|.*\.pfx|credentials\.json)$", re.I)
TOKEN_PATTERNS = re.compile(r"(-----BEGIN [A-Z ]*PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bghp_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}|"
                            r"\bxox[baprs]-[A-Za-z0-9-]{10,}|\bAIza[0-9A-Za-z_-]{35}\b|\bsk-[A-Za-z0-9]{32,})")
LITERAL_SECRET = re.compile(r"^\s*[\w.-]*(secret|token|password|passwd|api[_-]?key|private[_-]?key)[\w.-]*\s*[:=]\s*['\"]?"
                            r"(?!<%|\$\{|ENV|env\(|changeme|example|placeholder|xxx|dummy|test|dev|fake|replace)([A-Za-z0-9+/_=-]{20,})['\"]?\s*$",
                            re.I | re.M)


def holds_secret(name: str, repo: "Repo") -> bool:
    """D-RES-06: judge a secret-like file by what it holds, not by its name. Rails config/secrets.yml usually reads
    environment variables, and .env.development often holds only URLs; literal values under development or test are
    local defaults and low risk. Key files and recognised token formats always count."""
    if KEY_FILES.search(name):
        return True
    text = repo.read(name, 100_000)
    if TOKEN_PATTERNS.search(text):
        return True
    section, risky = "", False
    for line in text.splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):\s*$", line)
        if top:
            section = top.group(1).lower()
            continue
        if section in {"development", "test", "dev"} or re.search(r"\.env\.(development|test|dev)$", name, re.I):
            continue
        if LITERAL_SECRET.match(line):
            risky = True
            break
    return risky


def readme_name(files_lower: dict[str, str]) -> str | None:
    for cand in ("readme.md", "readme.rst", "readme.txt", "readme", "docs/readme.md", ".github/readme.md"):
        if cand in files_lower:
            return files_lower[cand]
    return None


def has_any(files_lower: dict[str, str], names: list[str]) -> bool:
    return any(n in files_lower for n in names)


def community(files_lower: dict[str, str], kind: str) -> bool:
    """GitHub looks for these in the root, docs/ and .github/."""
    table = {
        "contributing": ["contributing.md", "contributing.rst", "contributing"],
        "conduct": ["code_of_conduct.md", "code-of-conduct.md", "code_of_conduct.rst"],
        "security": ["security.md", "security.rst"],
    }[kind]
    return any(f"{d}{n}" in files_lower for d in ("", "docs/", ".github/") for n in table)


def issue_forms(files_lower: dict[str, str]) -> bool:
    return any(re.match(r"(\.github/)?issue_template(/[^/]+\.(md|ya?ml))?$", f) and not f.endswith("config.yml")
               for f in files_lower) or ".github/issue_template.md" in files_lower


def adr_ids(repo: Repo) -> int:
    """Count distinct numbered decision ids (ADR-11, ADR-W08, ADR 3) in the repository's text documents."""
    ids: set[str] = set()
    # D-RES-05: every read of a tree-only clone is a network fetch, so read only documents likely to hold decisions.
    likely = [f for f in repo.find(r"\.(md|json|ya?ml|html?)$")
              if not f.startswith(("node_modules/", "vendor/", "dist/"))
              and re.search(r"(^readme|adr|decision|architect|design|charter|changelog|(^|/)docs?/[^/]+$|sad|hld|lld|"
                                       r"^(data|site)/[^/]+\.(json|html?)$)", f, re.I)]
    for f in likely[:25]:
        ids.update(m.upper() for m in re.findall(r"\bADR[- ]?[A-Z]?-?\d{1,3}\b", repo.read(f, 400_000)))
        if len(ids) >= 2:
            break
    return len(ids)


def workflow_checks(repo: Repo) -> dict[str, bool | None]:
    wfs = repo.find(r"^\.github/workflows/[^/]+\.ya?ml$")
    if not wfs:
        return {"SH-02": False, "SH-03": False, "SH-04": None, "SH-05": None}
    texts = {w: repo.read(w) for w in wfs}
    uses = [(w, u) for w, t in texts.items() for u in USES.findall(t)]
    remote = [(w, u) for w, u in uses if not u.startswith("./") and not u.startswith("docker://")]
    pinned = all(SHA.search("@" + u.split("@", 1)[1]) for _, u in remote if "@" in u) and all("@" in u for _, u in remote)
    perms = all(re.search(r"^\s*permissions\s*:", t, re.M) for t in texts.values())
    scanning = any(re.search(r"(github/codeql-action|ossf/scorecard-action|semgrep|snyk|trivy|bandit|zizmor)", t, re.I)
                   for t in texts.values())
    tests = any(re.search(r"\b(test|pytest|jest|vitest|rspec|rake|go test|mvn|gradle|tox|lint|check|build)\b", t, re.I)
                for t in texts.values())
    return {"SH-02": tests, "SH-03": scanning, "SH-04": pinned if remote else None, "SH-05": perms}


def score_repo(repo: Repo, org_defaults: dict[str, bool], asof: dt.date, archived: bool = False,
               private: bool = False, owner_registered: bool = False, settings_visible: bool = True,
               code_scanning_default: bool = False, solo_by_design: bool = False) -> dict:
    fl = repo.lower
    res: dict[str, bool | None] = {}
    rn = readme_name(fl)
    readme = repo.read(rn) if rn else ""
    prose = re.sub(r"(```.*?```|<[^>]+>|!\[[^\]]*\]\([^)]*\)|\[!\[.*?\)\]\(.*?\))", "", readme, flags=re.S)
    res["FD-01"] = bool(rn) and len(readme.strip()) >= 50
    res["FD-02"] = len(re.sub(r"\s+", " ", prose).strip()) >= 300
    # D-RES-04: a start can be a lead line rather than a heading: "**Use it:** <link>", "Start with HANDOVER.md",
    # "[Open the Hub](...)" or "To develop:".
    res["FD-03"] = bool(START_WORDS.search(readme)) or bool(START_LINES.search(readme))
    res["FD-04"] = bool(HELP_WORDS.search(readme))
    res["FD-05"] = bool(STATUS_WORDS.search(readme))
    res["CH-01"] = has_any(fl, ["license", "license.md", "license.txt", "licence", "licence.md", "licence.txt",
                                "copying", "license-code.md", "unlicense"]) or bool(repo.find(r"^licen[cs]e[-_.]"))
    res["CH-02"] = community(fl, "contributing") or org_defaults.get("contributing", False)
    res["CH-03"] = community(fl, "conduct") or org_defaults.get("conduct", False)
    res["CH-04"] = community(fl, "security") or org_defaults.get("security", False)
    own_forms = issue_forms(fl)
    has_own_template_dir = any(f.startswith(".github/issue_template/") for f in fl)
    # GitHub uses the organisation's templates only when the repository has no ISSUE_TEMPLATE folder of its own.
    res["CH-05"] = own_forms or (not has_own_template_dir and org_defaults.get("issue_forms", False))
    res["DG-01"] = bool(repo.find(r"^(docs?|documentation|guides?)/.+\.(md|rst|html|adoc|ya?ml|erb|njk)$")) or has_any(
        fl, ["mkdocs.yml", "docusaurus.config.js", "_config.yml", "book.toml", "conf.py"])
    res["DG-02"] = bool(repo.find(r"^(changelog|changes|history|release[-_ ]?notes)(\.[a-z]+)?$")) or bool(
        repo.find(r"^docs/(changelog|release[-_ ]?notes)"))
    res["DG-03"] = has_any(fl, ["codeowners", ".github/codeowners", "docs/codeowners"])
    # D-RES-03: many repositories keep decisions in one log (DECISIONS.md) or number them inside other documents
    # (ADR-11, ADR-W08); those are decision records too.
    # D-RES-07: alphagov keeps records as docs/arch/adr-001-....md, so a file named adr-NNN counts wherever it sits.
    res["DG-04"] = bool(repo.find(r"(^|/)(adrs?|decisions?|architecture[-_]decisions?)/.+\.md$")) or bool(
        repo.find(r"(^|/)adr[-_]?\d{1,4}[^/]*\.md$")) or bool(
        repo.find(r"(^|/)(decisions?|decision[-_]log|adr[-_]?log|adrs?)\.(md|ya?ml|json)$")) or adr_ids(repo) >= 2
    res["DG-05"] = has_any(fl, ["publiccode.yml", "publiccode.yaml", "citation.cff", "catalog-info.yaml", "codemeta.json"])
    res["SH-01"] = bool(repo.find(r"^\.github/dependabot\.ya?ml$")) or bool(
        repo.find(r"^(\.github/)?renovate(\.json5?|rc(\.json)?)?$|^\.renovaterc"))
    res.update(workflow_checks(repo))
    if code_scanning_default and not res["SH-03"]:
        # D-RES-10: GitHub's built-in CodeQL setup leaves no workflow file; where the owner's settings were read and it is
        # on, code scanning is met. Adding a workflow there would be rejected as a duplicate configuration.
        res["SH-03"] = True
    if not settings_visible and not res["SH-03"]:
        # D-RES-09: GitHub's built-in CodeQL setup leaves no file behind, and its settings cannot be read from outside,
        # so for repositories we cannot inspect a missing workflow is unknown, and those points leave the denominator.
        res["SH-03"] = "unknown"
    if private and not res["SH-03"]:
        # D-RES-02: GitHub code scanning on a private repository needs a paid plan, so under a free-only
        # policy it is not applicable rather than a gap. A free scanner in a workflow still earns the credit.
        res["SH-03"] = None
    secrets = [f for f in repo.files if SECRET_FILES.search(f) and not SECRET_ALLOW.search(f) and holds_secret(f, repo)]
    res["SH-06"] = not secrets
    commits = repo.commits()
    last = dt.date.fromisoformat(commits[0][0][:10]) if commits else None
    age = (asof - last).days if last else None
    res["AL-01"] = age is not None and age <= 365
    recent = {e.lower() for d, e in commits if (asof - dt.date.fromisoformat(d[:10])).days <= 365
              and "[bot]" not in e and ("noreply" + "@" + "github.com") != e.lower()}
    res["AL-02"] = len(recent) >= 2
    # D-RES-11: a personal project the owner has declared solo by design has no second maintainer to find. Asking for one
    # is a non-action, so AL-02 becomes not applicable, but only where a continuity note (MAINTAINERS.md) says what
    # happens if the owner is unavailable. The risk is still reported as accepted, never hidden.
    accepted = []
    if solo_by_design and not res["AL-02"]:
        if has_any(fl, ["maintainers.md", "maintainers"]):
            res["AL-02"] = None
            accepted.append("AL-02")
    # D-RES-08: an owning team recorded in the organisation's central register (such as GOV.UK's repos.yml) counts.
    res["AL-03"] = res["DG-03"] or owner_registered or bool(OWNER_WORDS.search(readme)) or has_any(fl, ["maintainers.md", "maintainers", "owners"])

    earned, possible = 0.0, 0
    for cid, pts, *_ in CHECKS:
        v = res.get(cid)
        if v == "unknown":
            continue
        possible += pts
        if v is None:          # not applicable (no workflows to pin or scope): full credit, nothing to fix
            earned += pts
        elif v:
            earned += pts
        elif cid == "AL-01" and age is not None and age <= 730:
            earned += pts / 2  # changed within two years: half credit
    earned = earned * 100 / possible if possible else 0.0
    return {
        "checks": res,
        "accepted_risks": accepted,
        "solo_by_design": solo_by_design,
        "score": round(earned, 1),
        "band": band(earned),
        "last_commit": last.isoformat() if last else None,
        "recent_authors": len(recent),
        "secret_files": secrets[:5],
        "files": len(repo.files),
    }


def actions_for(result: dict, kind: str) -> list[dict]:
    out = []
    for cid, pts, std, title, action, effort in CHECKS:
        if result["checks"].get(cid) is False or (result["checks"].get(cid) == "unknown" and cid == "SH-03"):
            if kind == "archived" and cid not in {"FD-05", "CH-01"}:
                continue  # an archived repository only needs to say so and keep its licence
            if result["checks"].get(cid) == "unknown":
                action = "Confirm code scanning is on (Settings > Code security); if not, enable CodeQL default setup"
            if cid == "AL-02" and result.get("solo_by_design"):
                action = "Add MAINTAINERS.md: one maintainer by design, and what happens if the maintainer is unavailable"
                effort = "10 minutes"
            out.append({"check": cid, "points": pts, "standard": std, "title": title, "action": action, "effort": effort})
    out.sort(key=lambda a: -a["points"])
    return out


def org_defaults_from(path: Path | None) -> dict[str, bool]:
    if not path or not path.exists():
        return {}
    r = Repo(path)
    fl = r.lower
    return {
        "contributing": community(fl, "contributing"),
        "conduct": community(fl, "conduct"),
        "security": community(fl, "security"),
        "issue_forms": issue_forms(fl),
    }


def clone(full: str, dest: Path) -> bool:
    if (dest / ".git").exists():
        return True
    r = subprocess.run(GIT + ["clone", "-q", "--depth", "50", "--filter=blob:none", "--no-checkout",
                              f"https://github.com/{full}", str(dest)], capture_output=True, text=True, timeout=600)
    return r.returncode == 0


def unique_repos(lines: list[str]) -> list[str]:
    """One entry per repository. GitHub owner and repository names are case-insensitive, so DEFRA/quke and Defra/quke
    are the same repository; the first spelling is kept (D-RES-12)."""
    seen, out = set(), []
    for line in lines:
        key = line.lower()
        if key not in seen:
            seen.add(key)
            out.append(line)
    return out


def run(repos: list[str], out: Path, meta: dict, asof: dt.date, work: Path) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    defaults: dict[str, dict] = {}
    rows = []
    for owner in sorted({r.split("/", 1)[0] for r in repos}):
        d = work / f"{owner}__dotgithub"
        defaults[owner] = org_defaults_from(d if clone(f"{owner}/.github", d) else None)

    def one(full: str) -> dict:
        owner, name = full.split("/", 1)
        m = meta.get(full, {})
        dest = work / full.replace("/", "__")
        if not clone(full, dest):
            return {"repo": full, "error": "could not be read (private, renamed or deleted)"}
        res = score_repo(Repo(dest), defaults[owner], asof, m.get("archived", False), m.get("private", False),
                         m.get("owner_registered", False), m.get("settings_visible", False),
                         m.get("code_scanning_default", False), m.get("solo_by_design", False))
        kind, inferred = classify(name, m.get("description", ""), m.get("archived", False), m.get("type"))
        target_band, target_score, why = TARGETS[kind]
        gap = None if target_score is None else max(0.0, round(target_score - res["score"], 1))
        if kind == "archived":
            meets = res["checks"]["FD-05"] and res["checks"]["CH-01"]
        else:
            meets = gap == 0
        return {"repo": full, "kind": kind, "kind_inferred": inferred, "target": target_band,
                "target_reason": why, "meets_target": meets, "gap": gap, **res,
                "actions": actions_for(res, kind), "sources": m.get("sources", [])}

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=int(os.environ.get("RES_WORKERS", "8"))) as pool:
        rows = list(pool.map(one, repos))
    (out / "scores.json").write_text(json.dumps({"asof": asof.isoformat(), "method": "tools/estate_score.py",
                                                  "checks": [dict(zip(("id", "points", "standard", "title", "action", "effort"), c, strict=True)) for c in CHECKS],
                                                  "bands": BANDS, "targets": TARGETS, "org_defaults": defaults,
                                                  "rows": rows}, indent=1))
    with (out / "scores.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "kind", "kind_inferred", "score", "band", "target", "meets_target", "gap", "last_commit",
                    "recent_authors", "top_actions"] + [c[0] for c in CHECKS])
        for r in rows:
            if "error" in r:
                w.writerow([r["repo"], "", "", "", "unreadable"]); continue
            w.writerow([r["repo"], r["kind"], r["kind_inferred"], r["score"], r["band"], r["target"], r["meets_target"],
                        r["gap"], r["last_commit"], r["recent_authors"],
                        "; ".join(a["check"] for a in r["actions"][:5])] +
                       ["" if r["checks"].get(c[0]) is None else ("?" if r["checks"][c[0]] == "unknown" else int(bool(r["checks"][c[0]]))) for c in CHECKS])
    return rows


# ---------------------------------------------------------------- self-test (each check proven to fail when it should)

def _mk(files: dict[str, str], commits: list[tuple[str, str]] | None = None) -> Path:
    d = Path(tempfile.mkdtemp(prefix="res-"))
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    for k, v in files.items():
        p = d / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(v)
    env = dict(os.environ)
    for i, (date, email) in enumerate(commits or [("2026-11-01T00:00:00+00:00", "a@example.com")]):
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date, GIT_AUTHOR_EMAIL=email, GIT_COMMITTER_EMAIL=email,
                   GIT_AUTHOR_NAME="t", GIT_COMMITTER_NAME="t")
        (d / f".touch{i}").write_text(str(i))
        subprocess.run(["git", "-C", str(d), "add", "-A"], check=True, env=env)
        subprocess.run(["git", "-C", str(d), "commit", "-q", "-m", f"c{i}"], check=True, env=env)
    return d


GOOD_README = ("# Widget\n\nWidget turns catalogue records into a searchable list for data teams across government. "
               "It is used by analysts who need to find datasets quickly and by engineers who publish them. " * 2 +
               "\n\nStatus: beta, actively maintained by the Data team.\n\n## Getting started\n\nRun `make`.\n\n"
               "## Get help\n\nRaise an issue using the issue form.\n")
GOOD_WF = ("name: ci\non: [pull_request]\npermissions:\n  contents: read\njobs:\n  t:\n    runs-on: ubuntu-latest\n"
           "    steps:\n      - uses: actions/checkout@" + "a" * 40 + " # v4\n      - run: make test\n"
           "      - uses: github/codeql-action/analyze@" + "b" * 40 + " # v3\n")
GOOD = {"README.md": GOOD_README, "LICENSE": "MIT", "CONTRIBUTING.md": "x", "CODE_OF_CONDUCT.md": "x",
        "SECURITY.md": "x", ".github/ISSUE_TEMPLATE/bug.yml": "x", "docs/how-to.md": "x", "CHANGELOG.md": "x",
        ".github/CODEOWNERS": "* @team", "docs/adr/0001.md": "x", "publiccode.yml": "x",
        ".github/dependabot.yml": "x", ".github/workflows/ci.yml": GOOD_WF}
TWO = [("2026-10-01T00:00:00+00:00", "a@example.com"), ("2026-11-01T00:00:00+00:00", "b@example.com")]
ASOF = dt.date(2026, 11, 29)


def selftest() -> int:
    fails = 0

    def expect(label, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + label)
        fails += 0 if cond else 1

    expect("D-RES-12: repository names that differ only in case are scored once, first spelling kept",
           unique_repos(["DEFRA/quke", "x/y", "Defra/quke"]) == ["DEFRA/quke", "x/y"])
    expect("D-RES-12: different repositories are all kept", len(unique_repos(["a/b", "a/c", "b/b"])) == 3)
    base = score_repo(Repo(_mk(GOOD, TWO)), {}, ASOF)
    expect("a complete repository scores 100", base["score"] == 100 and base["band"] == "Exemplar")
    # Negative tests: break one thing at a time and the matching check must fail.
    breaks = {
        "FD-01": ({"README.md": None}, {}), "FD-02": ({"README.md": "# W\n\nStatus: beta\n## Usage\nrun\ncontact us"}, {}),
        "FD-03": ({"README.md": GOOD_README.replace("## Getting started", "## Notes")}, {}),
        "FD-04": ({"README.md": re.sub(r"(?i)get help|raise an issue|issue form", "x", GOOD_README)}, {}),
        "FD-05": ({"README.md": re.sub(r"(?i)status: beta, actively maintained", "x", GOOD_README)}, {}),
        "CH-01": ({"LICENSE": None}, {}), "CH-02": ({"CONTRIBUTING.md": None}, {}),
        "CH-03": ({"CODE_OF_CONDUCT.md": None}, {}), "CH-04": ({"SECURITY.md": None}, {}),
        "CH-05": ({".github/ISSUE_TEMPLATE/bug.yml": None, ".github/ISSUE_TEMPLATE/config.yml": "blank_issues_enabled: false"}, {}),
        "DG-01": ({"docs/how-to.md": None, "docs/adr/0001.md": None, "adr/0001.md": "x"}, {}),
        "DG-02": ({"CHANGELOG.md": None}, {}), "DG-03": ({".github/CODEOWNERS": None}, {}),
        "DG-04": ({"docs/adr/0001.md": None}, {}), "DG-05": ({"publiccode.yml": None}, {}),
        "SH-01": ({".github/dependabot.yml": None}, {}), "SH-02": ({".github/workflows/ci.yml": None}, {}),
        "SH-03": ({".github/workflows/ci.yml": GOOD_WF.replace("github/codeql-action/analyze", "actions/cache")}, {}),
        "SH-04": ({".github/workflows/ci.yml": GOOD_WF.replace("@" + "a" * 40, "@v4")}, {}),
        "SH-05": ({".github/workflows/ci.yml": GOOD_WF.replace("permissions:\n  contents: read\n", "")}, {}),
        "SH-06": ({".env": "API_TOKEN=" + "Zq7xR2mK9vB4nP8wL3tY6cH1" + "\n"}, {}),  # D-RES-06: a realistic secret, not TOKEN=1
    }
    for cid, (change, _) in breaks.items():
        files = dict(GOOD)
        for k, v in change.items():
            if v is None:
                files.pop(k, None)
            else:
                files[k] = v
        r = score_repo(Repo(_mk(files, TWO)), {}, ASOF)
        expect(f"{cid} fails when broken", r["checks"][cid] is False)
    old = score_repo(Repo(_mk(GOOD, [("2023-01-01T00:00:00+00:00", "a@example.com")])), {}, ASOF)
    expect("AL-01 fails for a repository untouched for over a year", old["checks"]["AL-01"] is False)
    solo = score_repo(Repo(_mk(GOOD, [("2026-11-01T00:00:00+00:00", "a@example.com")])), {}, ASOF)
    expect("AL-02 fails with a single recent author", solo["checks"]["AL-02"] is False)
    bots = score_repo(Repo(_mk(GOOD, [("2026-11-01T00:00:00+00:00", "a@example.com"),
                                       ("2026-11-02T00:00:00+00:00", "49699333+dependabot[bot]" + "@" + "users.noreply.github.com")])), {}, ASOF)
    expect("AL-02 does not count a bot as a second maintainer", bots["checks"]["AL-02"] is False)
    one_author = [("2026-11-01T00:00:00+00:00", "a@example.com")]
    files = dict(GOOD); files["MAINTAINERS.md"] = "# Maintainers\n\nSole maintainer by design. Continuity: see below.\n"
    solo_ok = score_repo(Repo(_mk(files, one_author)), {}, ASOF, solo_by_design=True)
    expect("D-RES-11: solo by design with a continuity note makes AL-02 not applicable",
           solo_ok["checks"]["AL-02"] is None and solo_ok["accepted_risks"] == ["AL-02"])
    files = dict(GOOD); files.pop("MAINTAINERS.md", None)
    solo_bare = score_repo(Repo(_mk(files, one_author)), {}, ASOF, solo_by_design=True)
    expect("D-RES-11: solo by design without a continuity note still fails AL-02",
           solo_bare["checks"]["AL-02"] is False and solo_bare["accepted_risks"] == [])
    bare_action = next(a for a in actions_for(solo_bare, "tool") if a["check"] == "AL-02")["action"]
    expect("D-RES-11: a solo-by-design repository is asked for a continuity note, not a second person",
           bare_action.startswith("Add MAINTAINERS.md"))
    expect("D-RES-11: without the owner's declaration a continuity note alone does not pass AL-02",
           score_repo(Repo(_mk(dict(GOOD, **{"MAINTAINERS.md": "x"}), one_author)), {}, ASOF)["checks"]["AL-02"] is False)
    files = dict(GOOD); files.pop(".github/CODEOWNERS"); files["README.md"] = GOOD_README.replace("maintained by the Data team", "x")
    expect("AL-03 fails with no owner named", score_repo(Repo(_mk(files, TWO)), {}, ASOF)["checks"]["AL-03"] is False)
    # Organisation defaults: inherited files count, but a repository's own ISSUE_TEMPLATE folder hides the org's forms.
    files = dict(GOOD)
    for k in ("CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md", ".github/ISSUE_TEMPLATE/bug.yml"):
        files.pop(k)
    inh = score_repo(Repo(_mk(files, TWO)), {"contributing": True, "conduct": True, "security": True, "issue_forms": True}, ASOF)
    expect("organisation defaults are inherited", all(inh["checks"][c] for c in ("CH-02", "CH-03", "CH-04", "CH-05")))
    files[".github/ISSUE_TEMPLATE/config.yml"] = "blank_issues_enabled: false"
    hid = score_repo(Repo(_mk(files, TWO)), {"issue_forms": True}, ASOF)
    expect("a repository's own ISSUE_TEMPLATE folder hides the organisation's forms", hid["checks"]["CH-05"] is False)
    allow = dict(GOOD); allow[".env.example"] = "TOKEN="
    expect("an .env.example is not treated as a secret", score_repo(Repo(_mk(allow, TWO)), {}, ASOF)["checks"]["SH-06"])
    expect("a licence cannot be inherited", "licence" not in str(org_defaults_from(None)))
    expect("classification: terraform is infrastructure", classify("ukps-dns-iac")[0] == "infrastructure as code")
    expect("classification: archived wins", classify("anything", archived=True)[0] == "archived")
    f3 = dict(GOOD); f3["README.md"] = GOOD_README.replace("## Getting started", "## Choose your way in")
    expect("D-RES-01: 'Choose your way in' counts as a way to start", score_repo(Repo(_mk(f3, TWO)), {}, ASOF)["checks"]["FD-03"])
    f3["README.md"] = GOOD_README.replace("## Getting started", "### Build and check locally")
    expect("D-RES-01: 'Build and check locally' counts as a way to start", score_repo(Repo(_mk(f3, TWO)), {}, ASOF)["checks"]["FD-03"])
    f3["README.md"] = GOOD_README.replace("## Getting started", "## Background")
    expect("D-RES-01: an unrelated heading still fails FD-03", score_repo(Repo(_mk(f3, TWO)), {}, ASOF)["checks"]["FD-03"] is False)
    f4 = dict(GOOD); f4[".github/workflows/ci.yml"] = GOOD_WF.replace("github/codeql-action/analyze", "actions/cache")
    f3["README.md"] = GOOD_README.replace("## Getting started", "## How it is built and run")
    expect("D-RES-01: 'How it is built and run' counts as a way to start", score_repo(Repo(_mk(f3, TWO)), {}, ASOF)["checks"]["FD-03"])
    expect("D-RES-02: missing code scanning on a private repo is not applicable",
           score_repo(Repo(_mk(f4, TWO)), {}, ASOF, private=True)["checks"]["SH-03"] is None)
    expect("D-RES-02: the same repo in public still fails SH-03",
           score_repo(Repo(_mk(f4, TWO)), {}, ASOF, private=False)["checks"]["SH-03"] is False)
    f5 = dict(GOOD); f5.pop("docs/adr/0001.md"); f5["docs/DECISIONS.md"] = "# Decisions"
    expect("D-RES-03: a DECISIONS.md log counts", score_repo(Repo(_mk(f5, TWO)), {}, ASOF)["checks"]["DG-04"])
    f5.pop("docs/DECISIONS.md"); f5["docs/architecture.md"] = "See ADR-11 and ADR-W08."
    expect("D-RES-03: two numbered ADR ids in a document count", score_repo(Repo(_mk(f5, TWO)), {}, ASOF)["checks"]["DG-04"])
    f5["docs/architecture.md"] = "We might write an ADR one day."
    expect("D-RES-03: a passing mention of ADRs does not count", score_repo(Repo(_mk(f5, TWO)), {}, ASOF)["checks"]["DG-04"] is False)
    for lead in ("**Use it:** https://example.org/", "Start with **[HANDOVER.md](HANDOVER.md)**.", "[Open the Hub](https://example.org/) · x"):
        f3["README.md"] = GOOD_README.replace("## Getting started\n\nRun `make`.", lead)
        expect(f"D-RES-04: lead line {lead[:18]!r} counts as a way to start", score_repo(Repo(_mk(f3, TWO)), {}, ASOF)["checks"]["FD-03"])
    f3["README.md"] = GOOD_README.replace("## Getting started\n\nRun `make`.", "We used it in 2024.")
    expect("D-RES-04: prose that merely mentions 'used it' still fails", score_repo(Repo(_mk(f3, TWO)), {}, ASOF)["checks"]["FD-03"] is False)
    f6 = dict(GOOD); f6.pop("docs/adr/0001.md"); f6["data/portal-data.json"] = '{"decisions": ["ADR-01 one", "ADR-11 two"]}'
    expect("D-RES-05: decision ids kept in a top-level data file still count", score_repo(Repo(_mk(f6, TWO)), {}, ASOF)["checks"]["DG-04"])
    f7 = dict(GOOD); f7.pop("docs/adr/0001.md"); f7["docs/arch/adr-001-sign-in.md"] = "x"
    expect("D-RES-07: docs/arch/adr-001-*.md counts as a decision record", score_repo(Repo(_mk(f7, TWO)), {}, ASOF)["checks"]["DG-04"])
    f8 = dict(GOOD); f8["config/secrets.yml"] = "production:\n  secret_key_base: <%= ENV['SECRET_KEY_BASE'] %>\ntest:\n  secret_key_base: " + "a" * 64 + "\n"
    expect("D-RES-06: Rails secrets.yml reading ENV is not a secret", score_repo(Repo(_mk(f8, TWO)), {}, ASOF)["checks"]["SH-06"])
    f8["config/secrets.yml"] = "production:\n  secret_key_base: " + "9f" * 32 + "\n"
    expect("D-RES-06: a literal production secret still fails", score_repo(Repo(_mk(f8, TWO)), {}, ASOF)["checks"]["SH-06"] is False)
    f8 = dict(GOOD); f8[".env.development"] = "API_BASE_URL=https://example.org\nGOOGLE_ANALYTICS=G-123\n"
    expect("D-RES-06: an .env.development with URLs only is not a secret", score_repo(Repo(_mk(f8, TWO)), {}, ASOF)["checks"]["SH-06"])
    f8[".env"] = "STRIPE=" + "sk-" + "A1b2C3d4" * 5 + "\n"
    expect("D-RES-06: a recognised token format in .env fails", score_repo(Repo(_mk(f8, TWO)), {}, ASOF)["checks"]["SH-06"] is False)
    f9 = dict(GOOD); f9.pop(".github/CODEOWNERS"); f9["README.md"] = GOOD_README.replace("maintained by the Data team", "x")
    expect("D-RES-08: an owner in the central register counts", score_repo(Repo(_mk(f9, TWO)), {}, ASOF, owner_registered=True)["checks"]["AL-03"])
    f10 = dict(GOOD); f10[".github/workflows/ci.yml"] = GOOD_WF.replace("github/codeql-action/analyze", "actions/cache")
    u = score_repo(Repo(_mk(f10, TWO)), {}, ASOF, settings_visible=False)
    expect("D-RES-09: unseen code scanning is unknown and leaves the denominator", u["checks"]["SH-03"] == "unknown" and u["score"] == 100)
    expect("D-RES-09: the action still asks the owner to confirm", any(a["check"] == "SH-03" for a in actions_for(u, "service or library")))
    expect("D-RES-10: code scanning on through settings meets SH-03",
           score_repo(Repo(_mk(f10, TWO)), {}, ASOF, code_scanning_default=True)["checks"]["SH-03"] is True)
    expect("D-RES-10: without it, a visible repository with no scanning still fails",
           score_repo(Repo(_mk(f10, TWO)), {}, ASOF, settings_visible=True)["checks"]["SH-03"] is False)
    expect("bands are ordered", [band(s) for s in (95, 80, 65, 45, 10)] == ["Exemplar", "Strong", "Sound", "Developing", "At risk"])
    print(f"{'FAIL' if fails else 'PASS'}: {fails} failure(s)")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--repos")
    ap.add_argument("--meta")
    ap.add_argument("--declarations", default="docs/estate-score/owner-declarations.json",
                    help="owner decisions merged into --meta, such as solo_by_design")
    ap.add_argument("--out", default="out")
    ap.add_argument("--work", default=os.environ.get("RES_WORK", "/tmp/res-work"))
    ap.add_argument("--asof", default=dt.date.today().isoformat())
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    repos = unique_repos([l.strip() for l in Path(a.repos).read_text().splitlines() if l.strip() and not l.startswith("#")])
    meta = json.loads(Path(a.meta).read_text()) if a.meta else {}
    decl = Path(a.declarations)
    if decl.exists():
        # Owner decisions live in the repository, so a re-run anywhere applies them (D-RES-11).
        for full, keys in json.loads(decl.read_text()).get("repos", {}).items():
            meta.setdefault(full, {}).update({k: v for k, v in keys.items() if k != "why"})
    work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
    rows = run(repos, Path(a.out), meta, dt.date.fromisoformat(a.asof), work)
    ok = [r for r in rows if "error" not in r]
    print(f"scored {len(ok)} of {len(rows)}; mean {sum(r['score'] for r in ok)/max(1,len(ok)):.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""conformance.py: is this repository ready to move into gds-dtx, measured against the GDS Way?

Anyone can run it on any repository and get the same answer:

    python3 -I tools/conformance.py PATH/TO/REPO [--meta meta.json] [--write]
    python3 -I tools/conformance.py --self-test

It reads the repository's files. A few checks need repository settings that only GitHub knows
(visibility, default branch, branch protection, private vulnerability reporting). Pass them in a
small JSON file with --meta. `tools/conformance_meta.sh OWNER/REPO` writes that file using the
GitHub CLI. Without --meta those checks are reported as MANUAL, never as a pass.

Every check names the GDS Way page and section it comes from, the strength the page uses
(MUST, SHOULD, CONSIDER) and the page's last review date, as read in alphagov/gds-way at
commit 7bc40fb (25 November 2026). Checks marked GDS-DTX follow what the gds-dtx organisation
does in its own repositories (gds-dtx/gds-dtx-github-users-tf). They are good practice there,
not GDS Way rules, and they never make a repository "not ready".

Statuses: PASS, FAIL, EXCEPTION (a FAIL with a recorded, dated, referenced decision in
docs/compliance/exceptions.yaml), N/A, MANUAL (needs a person or a settings check).

Verdict:
  READY                 every MUST check passes
  READY WITH EXCEPTIONS every MUST check passes or has a recorded exception
  NOT READY             a MUST check fails with no recorded exception
  INCOMPLETE            no MUST check fails, but a MUST check still needs a person (MANUAL)

--write puts docs/conformance/report.md, result.json, badge.svg and badge.json (for a
shields.io endpoint badge) into the repository, so the evidence sits next to the code.

Requires PyYAML 6.0.3 for conservative YAML parsing. Each check records the defect or rule that made it exist (DEFECTS), and
--self-test proves every check still fails when its defect is put back.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import tempfile

import yaml

GW = "https://gds-way.digital.cabinet-office.gov.uk/standards/"
SRC = "alphagov/gds-way@7bc40fb (25 Nov 2026)"

# id: (strength, title, source url, page last reviewed)
CHECKS = {
    "SC-01": ("MUST", "README", GW + "source-code/#publish-open-source-code", "2026-03-19"),
    "SC-02": ("MUST", "Informative commit messages", GW + "source-code/#publish-open-source-code", "2026-03-19"),
    "SC-03": ("MUST", "MIT and OGL licence files", GW + "source-code/#publish-open-source-code", "2026-03-19"),
    "SC-04": ("MUST", "An email address for security bug reports", GW + "source-code/#publish-open-source-code", "2026-03-19"),
    "SC-05": ("MUST", "If third parties are affected: changelog, release notes, known issues, semantic version", GW + "source-code/#publish-open-source-code", "2026-03-19"),
    "SC-06": ("SHOULD", "Contributing guidelines", GW + "source-code/#publish-open-source-code", "2026-03-19"),
    "SC-07": ("SHOULD", "Tests run in public CI", GW + "source-code/#publish-open-source-code", "2026-03-19"),
    "GT-01": ("SHOULD", "Default branch is main", GW + "source-code/working-with-git.html#default-branch-name", "2025-02-18"),
    "GT-02": ("SHOULD", "Commit summaries of 50 characters or fewer", GW + "source-code/working-with-git.html#structure", "2025-02-18"),
    "UG-01": ("CONSIDER", "Main branch protected", GW + "source-code/use-github.html#configuring-github-repositories", "2025-07-19"),
    "GA-01": ("MUST", "Third-party actions pinned to a full commit SHA", GW + "source-code/using-github-actions.html#pinning-actions", "2025-08-04"),
    "GA-02": ("MUST", "Workflow permissions set to only what is needed", GW + "source-code/using-github-actions.html#permissions", "2025-08-04"),
    "GA-03": ("MUST", "No risky triggers", GW + "source-code/using-github-actions.html#triggers", "2025-08-04"),
    "GA-04": ("MUST", "No script injection from user-controlled event fields", GW + "source-code/using-github-actions.html#script-injections", "2025-08-04"),
    "GA-05": ("MUST", "No personal access tokens in workflows", GW + "source-code/using-github-actions.html#personal-access-tokens", "2025-08-04"),
    "GA-06": ("MUST", "AWS reached with OIDC, not access keys", GW + "source-code/using-github-actions.html#authenticating-with-aws-and-other-external-services", "2025-08-04"),
    "GA-07": ("CONSIDER", "CODEOWNERS covers .github/workflows", GW + "source-code/using-github-actions.html#user-permissions", "2025-08-04"),
    "TD-01": ("SHOULD", "Automated dependency updates", GW + "tracking-dependencies.html", "2026-09-22"),
    "TD-02": ("SHOULD", "Dependency update cooldown", GW + "tracking-dependencies.html", "2026-09-22"),
    "TD-03": ("SHOULD", "Open update pull request limit of 10 or more", GW + "tracking-dependencies.html", "2026-09-22"),
    "MS-01": ("MUST", "Non-public repositories have HANDLING_INSTRUCTIONS.md", GW + "managing-sensitive-information.html", "2025-10-01"),
    "VD-01": ("SHOULD", "Published sites point security.txt at the Cabinet Office programme", GW + "vulnerability-disclosure.html", "2025-02-18"),
    "AD-01": ("SHOULD", "Architecture decisions recorded", GW + "architecture-decisions.html", "n/a"),
    "DX-01": ("GDS-DTX", "Pre-commit hooks with detect-secrets", "https://github.com/gds-dtx/gds-dtx-github-users-tf/blob/main/.pre-commit-config.yaml", "observed 27 Nov 2026"),
    "DX-02": ("GDS-DTX", "Third-party actions listed for the gds-dtx Actions allowlist", "https://github.com/gds-dtx/gds-dtx-github-users-tf/issues/13", "observed 27 Nov 2026"),
}

DEFECTS = {
    "SC-03": "GDS Way asks for MIT and OGL; a repository with only one would pass a 'has a LICENSE' check",
    "SC-04": "Owner rule (3 Nov 2026): no email address anywhere, so this check can only pass by recorded exception",
    "GA-01": "D20 (catalogue): GDS-owned actions (actions/*, github/*, alphagov/*) count as first party; everything else must be a 40-character SHA",
    "GA-02": "A workflow with no permissions block gets the repository default token, which may be write-all",
    "GA-04": "GDS Way 'Script injections': ${{ github.event.pull_request.title }} inside run: executes attacker text",
    "GA-05": "GDS Way: personal access tokens must not be used; only GITHUB_TOKEN or a GitHub App token",
    "MS-01": "GDS Way: internal or private repositories must carry HANDLING_INSTRUCTIONS.md",
    "GA-03": "D-CONF-02 (found by the self-test, 27 Nov 2026): the on: regex used \\s*, which crossed the newline, so mapping-form triggers such as pull_request_target were missed",
    "GA-04 (env)": "D-CONF-03 (found running on dq-commons and cdo-connect-hub, 27 Nov 2026): env: and with: values were flagged as injection; only run: is executed as script",
    "SC-03/04/05": "D-CONF-04 (found running on private repos, 27 Nov 2026): the GDS Way's 'publish open source code' musts were applied to unpublished code; private and internal repos are judged by MS-01 instead",
    "SC-03 (path)": "D-CONF-05 (found on dam-capability-playbooks, 27 Nov 2026): an OGL file at docs/CONTENT-LICENCE.md was not found",
    "SC-04 (route)": "D-CONF-06 (found on github-repos-asset-catalogue, 27 Nov 2026): SECURITY.md pointed to GitHub private reporting while it was switched off, so the 'no email' exception left no working route",
    "SC-04 (vdp url)": "D-CONF-07 (found on github-repos-asset-catalogue, 27 Nov 2026): a SECURITY.md linking the Cabinet Office programme at gov.uk/help/report-vulnerability was read as having no route",
    "badge": "D-CONF-08 (visual check, 27 Nov 2026): the amber INCOMPLETE badge colour failed WCAG AA contrast with white text",
    "VD-01/SC-04 (host)": "D-CONF-09 (CodeQL py/incomplete-url-substring-sanitization on PR 44, 27 Nov 2026): a substring match let any URL containing the host pass",
    "verdict": "D-CONF-01: settings checks without evidence must be MANUAL, never PASS, so a badge cannot overstate readiness",
}

# Check names used by the earlier repository-standards checker, so existing registers keep working (reuse, not re-record).
ALIASES = {"wf_risky_triggers": "GA-03", "licence_mit_ogl": "SC-03", "security_contact": "SC-04", "wf_pin_sha": "GA-01", "wf_permissions": "GA-02"}

# D-CONF-07: the programme's GOV.UK page is as valid a route as its HackerOne-backed host.
# D-CONF-09 (CodeQL, PR 44): match the parsed host exactly, never a substring, so
# https://evil.example/vdp.cabinetoffice.gov.uk does not count.
VDP_TARGETS = (("vdp.cabinetoffice.gov.uk", ""), ("www.gov.uk", "/help/report-vulnerability"), ("gov.uk", "/help/report-vulnerability"))
URL = re.compile(r"https?://([A-Za-z0-9.-]+)(/[^\s)>\]\"'#?]*)?")


def links_to_vdp(text: str) -> bool:
    for host, path in URL.findall(text):
        h = host.lower().rstrip(".")
        if any(h == th and ((path or "/") == (tp or "/") or (path or "/").startswith((tp or "/").rstrip("/") + "/")) for th, tp in VDP_TARGETS):
            return True
    return False

FIRST_PARTY = ("actions/", "github/")
DOCKER_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$", re.I)
RISKY = ("pull_request_target", "workflow_run", "issue_comment", "issues", "discussion_comment", "discussion", "fork", "watch")
INJECT = re.compile(
    r"\$\{\{\s*(?:github\.event(?:\.[^}]*)?|github\.(?:head_ref|base_ref|ref)|inputs\.[^}]+)\s*\}\}"
)
DYNAMIC_SHELL = re.compile(
    r"\b(?:eval|exec)\b"
    r"|\b(?:bash|sh|dash|zsh|ksh|fish|pwsh|powershell)\s+(?:-c|--command)\b"
    r"|\b(?:python(?:3)?|node|ruby|perl)\s+(?:-c|--command|-e|--eval|--execute|--exec)\b"
    r"|\|\s*(?:bash|sh|dash|zsh|ksh|fish|pwsh|powershell|python(?:3)?|node|ruby|perl)\b"
    r"|\b(?:python(?:3)?|node|ruby|perl)\s+-\s*<<",
    re.I,
)
LOCAL_SCRIPT = re.compile(
    r"(?:^|[;&|]\s*)(?:python3?|node|bash|sh|pwsh|powershell|source|\.)\s+(?:-[^ ]+\s+)*[./A-Za-z0-9_./-]+\.(?:py|js|sh|ps1|psm1)\b"
    r"|(?:^|[;&|]\s*)\./[A-Za-z0-9_./-]+|\b(?:curl|wget)\b[^\n]*\|\s*(?:bash|sh)\b",
    re.I
)
ENV_EXPR = re.compile(r"\$\{\{\s*env\.([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
JS_ENV_EXPR = re.compile(
    r'\bprocess\.env(?:\.([A-Za-z_][A-Za-z0-9_]*)|\[[\'"]([A-Za-z_][A-Za-z0-9_]*)[\'"]\])'
)
DYNAMIC_JS = re.compile(
    r"\b(?:eval|Function)\s*\(|\bvm\.(?:runInContext|runInThisContext|runInNewContext)\s*\(",
    re.I,
)
USES = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^'\"\s#]+)", re.M)
SHA = re.compile(r"@[0-9a-f]{40}$")
SECRET_REF = re.compile(r'''secrets(?:\.([A-Za-z0-9_]+)|\[['"]([A-Za-z0-9_]+)['"]\])''')
PAT_SECRET = re.compile(r"(?:PAT|PERSONAL|GH_TOKEN)", re.I)
PAT_LITERAL = re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")
AWS_KEY_LITERAL = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def read(p: pathlib.Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def first(root: pathlib.Path, *names: str) -> pathlib.Path | None:
    for n in names:
        for cand in (root / n, root / ".github" / n, root / "docs" / n):
            if cand.is_file():
                return cand
    return None


def valid_owner_evidence_reference(value: str) -> bool:
    """Require a real calendar date and a reviewable URL or repository-style path."""
    date_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", value)
    reference_match = re.search(r"(?:https?://[^\s]+|(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+)", value)
    if not date_match or not reference_match:
        return False
    try:
        dt.date.fromisoformat(date_match.group(1))
    except ValueError:
        return False
    return True


def load_exceptions(root: pathlib.Path) -> dict:
    """docs/compliance/exceptions.yaml: an exception counts only with check, rationale, reviewed and reference."""
    text = read(root / "docs" / "compliance" / "exceptions.yaml")
    out, cur = {}, None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("- check:"):
            cur = {"check": line.split(":", 1)[1].strip().strip("\"'")}
            out.setdefault(cur["check"], []).append(cur)
        elif cur is not None and ":" in line and not line.startswith("#"):
            k, _, v = line.partition(":")
            cur[k.strip()] = v.strip().strip("\"'")
    for old, new in ALIASES.items():  # registers written for the earlier repository-standards checker
        if old in out:
            out.setdefault(new, []).extend(out.pop(old))
    return {k: v for k, v in out.items() if any(all(e.get(f) for f in ("rationale", "reviewed", "reference")) for e in v)}


def workflows(root: pathlib.Path) -> list[tuple[str, str]]:
    d = root / ".github" / "workflows"
    return [(p.name, read(p)) for p in sorted(d.glob("*.y*ml"))] if d.is_dir() else []


def yaml_strings(value):
    """Yield active scalar values from parsed YAML; comments are intentionally excluded."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from yaml_strings(key)
            yield from yaml_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from yaml_strings(item)


TEST_COMMAND = re.compile(
    r"(?im)(?:^|[;&|]\s*)(?:"
    r"python(?:3)?\s+-m\s+(?:pytest|unittest)|uv\s+run\s+(?:pytest|unittest)|"
    r"poetry\s+run\s+pytest|pipenv\s+run\s+pytest|pytest|"
    r"npm\s+(?:run\s+)?test|pnpm\s+(?:run\s+)?test|yarn\s+test|"
    r"go\s+test|cargo\s+test|mvn\s+test|gradle\s+test|dotnet\s+test|"
    r"tox|nox|make\s+test|ctest|phpunit|rspec|jest|vitest|playwright\s+test|"
    r"cypress\s+run|bundle\s+exec\s+(?:rspec|rake\s+test)|rake\s+test"
    r")\b"
)


def assess_public_ci_tests(wfs: list[tuple[str, str]]) -> tuple[str, str]:
    candidates, manual = [], []
    for name, source in wfs:
        events = triggers(source)
        if not events:
            manual.append(f"{name}: trigger configuration could not be established")
            continue
        if not events.intersection({"push", "pull_request"}):
            continue
        candidates.append(name)
        try:
            document = yaml.load(source, Loader=UniqueKeyLoader)
        except (yaml.YAMLError, TypeError, ValueError):
            manual.append(f"{name}: workflow YAML cannot be parsed")
            continue
        if not isinstance(document, dict) or not isinstance(document.get("jobs"), dict):
            manual.append(f"{name}: jobs structure is unsupported")
            continue
        for job in document["jobs"].values():
            if not isinstance(job, dict):
                manual.append(f"{name}: job structure is unsupported")
                continue
            if "uses" in job:
                manual.append(f"{name}: reusable workflow test execution is not recursively inspected")
            steps = job.get("steps", [])
            if not isinstance(steps, list):
                manual.append(f"{name}: steps are not a list")
                continue
            for step in steps:
                if not isinstance(step, dict):
                    manual.append(f"{name}: step structure is unsupported")
                    continue
                command = step.get("run")
                if isinstance(command, str):
                    if TEST_COMMAND.search(command):
                        return "PASS", f"{name}: recognised test command runs on push or pull_request"
                    if LOCAL_SCRIPT.search(command):
                        manual.append(f"{name}: test script is invoked but not recursively inspected")
    if not candidates:
        return ("MANUAL", "; ".join(sorted(set(manual))[:4])) if manual else ("FAIL", "no workflow is verified to run on push or pull_request")
    if manual:
        return "MANUAL", "; ".join(sorted(set(manual))[:4])
    return "MANUAL", f"workflow(s) {candidates} run on push or pull_request but no recognised test command was found"


def workflow_uses(document: dict) -> tuple[list[str], list[str]]:
    """Extract active job and step uses references from parsed workflow YAML."""
    if not isinstance(document, dict):
        return [], ["workflow document is not a mapping"]
    jobs = document.get("jobs")
    if not isinstance(jobs, dict):
        return [], ["jobs mapping is missing or malformed"]
    found, manual = [], []
    for job_name, job in jobs.items():
        if not isinstance(job, dict):
            manual.append(f"{job_name}: job structure is unsupported")
            continue
        if "uses" in job:
            if isinstance(job["uses"], str):
                found.append(job["uses"])
            else:
                manual.append(f"{job_name}: reusable workflow uses value is not a string")
        steps = job.get("steps", [])
        if not isinstance(steps, list):
            manual.append(f"{job_name}: steps are not a list")
            continue
        for step in steps:
            if not isinstance(step, dict):
                manual.append(f"{job_name}: step structure is unsupported")
                continue
            if "uses" in step:
                if isinstance(step["uses"], str):
                    found.append(step["uses"])
                else:
                    manual.append(f"{job_name}: action uses value is not a string")
    return found, manual


def nested_config_values(value, key: str):
    if isinstance(value, dict):
        if key in value:
            yield value[key]
        for item in value.values():
            yield from nested_config_values(item, key)
    elif isinstance(value, list):
        for item in value:
            yield from nested_config_values(item, key)


def parse_dependency_config(path: pathlib.Path):
    try:
        if path.name == "renovate.json":
            document = json.loads(read(path))
        else:
            document = yaml.load(read(path), Loader=UniqueKeyLoader)
    except (ValueError, yaml.YAMLError, TypeError):
        return None, "MANUAL", "dependency configuration cannot be parsed"
    if not isinstance(document, dict):
        return None, "MANUAL", "dependency configuration is not a mapping"
    if path.name != "renovate.json":
        updates = document.get("updates")
        if document.get("version") != 2 or not isinstance(updates, list) or not updates:
            return None, "MANUAL", "Dependabot configuration must declare version 2 and a non-empty updates list"
        for index, update in enumerate(updates):
            schedule = update.get("schedule") if isinstance(update, dict) else None
            if (not isinstance(update, dict) or not isinstance(update.get("package-ecosystem"), str)
                    or not isinstance(update.get("directory"), str) or not update.get("directory")
                    or not isinstance(schedule, dict) or not isinstance(schedule.get("interval"), str)):
                return None, "MANUAL", f"Dependabot update entry {index} is missing required ecosystem, directory or schedule fields"
    return document, "PASS", "dependency configuration parsed"


def assess_dependency_cooldown(document: dict, renovate: bool) -> tuple[str, str]:
    if renovate:
        values = list(nested_config_values(document, "minimumReleaseAge"))
        if "minimumReleaseAge" not in document:
            return ("MANUAL", "Renovate minimumReleaseAge is scoped to package rules; universal coverage is not established") if values else ("FAIL", "Renovate minimumReleaseAge is not configured")
        if not values:
            return "FAIL", "Renovate minimumReleaseAge is not configured"
        for value in values:
            if isinstance(value, (int, float)):
                if value <= 0:
                    return "FAIL", "Renovate minimumReleaseAge must be positive"
            elif isinstance(value, str):
                match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(seconds?|minutes?|hours?|days?|weeks?)\s*", value, re.I)
                if not match:
                    return "MANUAL", "Renovate minimumReleaseAge has an unsupported duration format"
                if float(match.group(1)) <= 0:
                    return "FAIL", "Renovate minimumReleaseAge must be positive"
            else:
                return "MANUAL", "Renovate minimumReleaseAge has unsupported values"
        return "PASS", "Renovate global minimumReleaseAge configured"
    updates = document.get("updates")
    if not isinstance(updates, list) or not updates:
        return "MANUAL", "Dependabot updates list is missing or malformed"
    missing, invalid = [], []
    allowed = {"default-days", "semver-major-days", "semver-minor-days", "semver-patch-days"}
    for index, update in enumerate(updates):
        if not isinstance(update, dict):
            invalid.append(index)
            continue
        cooldown = update.get("cooldown")
        if not isinstance(cooldown, dict):
            missing.append(index)
            continue
        values = {k: v for k, v in cooldown.items() if k in allowed}
        covered = "default-days" in values or {"semver-major-days", "semver-minor-days", "semver-patch-days"}.issubset(values)
        if not covered or any(not isinstance(v, int) or v < 1 for v in values.values()):
            invalid.append(index)
    if invalid:
        return "MANUAL", f"Dependabot cooldown has unsupported values in update entries {invalid}"
    if missing:
        return "FAIL", f"Dependabot cooldown missing from update entries {missing}"
    return "PASS", f"valid cooldown configured for all {len(updates)} update entries"


def assess_open_pr_limit(document: dict, renovate: bool) -> tuple[str, str]:
    if renovate:
        value = document.get("prConcurrentLimit")
        if value is None:
            return "FAIL", "Renovate prConcurrentLimit is not configured"
        if not isinstance(value, int):
            return "MANUAL", "Renovate prConcurrentLimit is not an integer"
        return ("PASS", f"Renovate prConcurrentLimit {value}") if value >= 10 else ("FAIL", f"Renovate prConcurrentLimit {value} is below 10")
    updates = document.get("updates")
    if not isinstance(updates, list) or not updates:
        return "MANUAL", "Dependabot updates list is missing or malformed"
    limits = []
    for index, update in enumerate(updates):
        if not isinstance(update, dict):
            return "MANUAL", f"Dependabot update entry {index} is malformed"
        value = update.get("open-pull-requests-limit", 5)
        if not isinstance(value, int):
            return "MANUAL", f"Dependabot open-pull-requests-limit in entry {index} is not an integer"
        limits.append(value)
    low = [v for v in limits if v < 10]
    return ("FAIL", f"Dependabot update limits below 10: {low}") if low else ("PASS", f"all {len(limits)} Dependabot update limits are at least 10")


def codeowners_workflow_coverage(text: str) -> tuple[str, str]:
    """Recognise only CODEOWNERS patterns that provably cover every workflow file."""
    partial = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) < 2 or not any(owner.startswith("@") for owner in fields[1:]):
            continue
        pattern = fields[0]
        normal = pattern.lstrip("/")
        if pattern in ("*", "**", "/**") or normal in (
            ".github", ".github/", ".github/workflows", ".github/workflows/",
            ".github/workflows/*", ".github/workflows/**"
        ):
            return "PASS", f"CODEOWNERS pattern {pattern} covers all workflow files"
        if normal.startswith(".github/workflows/") or normal in (".github/*.yml", ".github/*.yaml"):
            partial.append(pattern)
    if partial:
        return "MANUAL", f"partial workflow ownership patterns need review: {partial[:4]}"
    return "FAIL", "no CODEOWNERS pattern covers .github/workflows"


def codeowners_file(root: pathlib.Path) -> pathlib.Path | None:
    """GitHub precedence: .github/CODEOWNERS, root CODEOWNERS, then docs/CODEOWNERS."""
    for path in (root / ".github" / "CODEOWNERS", root / "CODEOWNERS", root / "docs" / "CODEOWNERS"):
        if path.is_file():
            return path
    return None


def workflow_has_aws_oidc(document: dict) -> bool:
    """Require id-token: write and a configured AWS credentials action with role-to-assume."""
    workflow_permissions = document.get("permissions", {})
    jobs = document.get("jobs", {})
    if not isinstance(jobs, dict):
        return False
    for job in jobs.values():
        if not isinstance(job, dict):
            continue
        permissions = job.get("permissions", workflow_permissions)
        if permissions == "write-all":
            id_token_write = True
        elif isinstance(permissions, dict):
            id_token_write = permissions.get("id-token") == "write"
        else:
            id_token_write = False
        if not id_token_write:
            continue
        steps = job.get("steps", [])
        if not isinstance(steps, list):
            continue
        for step in steps:
            if not isinstance(step, dict):
                continue
            uses = step.get("uses", "")
            with_values = step.get("with", {})
            if (isinstance(uses, str) and uses.startswith("aws-actions/configure-aws-credentials@")
                    and isinstance(with_values, dict) and with_values.get("role-to-assume")):
                return True
    return False


class UniqueKeyLoader(yaml.SafeLoader):
    """Safe YAML loader preserving the GitHub Actions 'on' key and rejecting duplicate keys."""

    yaml_implicit_resolvers = {
        first: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:bool"]
        for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }

    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in mapping:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping", node.start_mark,
                    f"duplicate key {key!r}", key_node.start_mark
                )
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


PERMISSION_SCOPES = {
    "actions", "attestations", "checks", "contents", "deployments", "discussions",
    "id-token", "issues", "models", "packages", "pages", "pull-requests", "repository-projects",
    "security-events", "statuses"
}


def assess_workflow_permissions(name: str, source: str, repository_default: str | None) -> tuple[str, str]:
    """Assess each job's declared token permissions; uncertainty is MANUAL."""
    try:
        document = yaml.load(source, Loader=UniqueKeyLoader)
    except (yaml.YAMLError, TypeError, ValueError) as exc:
        return "MANUAL", f"{name}: YAML cannot be safely interpreted ({type(exc).__name__})"
    if not isinstance(document, dict):
        return "FAIL", f"{name}: workflow document is not a mapping"
    jobs = document.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return "FAIL", f"{name}: jobs mapping is missing or empty"
    workflow_permissions = document.get("permissions")
    if "permissions" in document and not isinstance(workflow_permissions, (dict, str)):
        return "MANUAL", f"{name}: unsupported workflow-level permissions shape"
    findings, statuses = [], []
    for job_name, job in jobs.items():
        if not isinstance(job, dict):
            statuses.append("MANUAL")
            findings.append(f"{job_name}: job definition is not a mapping")
            continue
        if "permissions" in job:
            effective, origin = job["permissions"], "job"
        elif "permissions" in document:
            effective, origin = workflow_permissions, "workflow"
        elif repository_default == "read":
            effective, origin = {"contents": "read", "packages": "read"}, "verified repository default (read)"
        elif repository_default == "write":
            statuses.append("FAIL")
            findings.append(f"{job_name}: verified repository default is write")
            continue
        else:
            statuses.append("MANUAL")
            findings.append(f"{job_name}: no explicit permissions and repository default is unverified")
            continue
        if isinstance(effective, str):
            if effective == "write-all":
                statuses.append("FAIL")
                findings.append(f"{job_name}: {origin} permissions are write-all")
            elif effective == "read-all":
                statuses.append("PASS")
                findings.append(f"{job_name}: {origin} permissions are read-all")
            else:
                statuses.append("MANUAL")
                findings.append(f"{job_name}: unsupported permissions value {effective!r}")
        elif isinstance(effective, dict):
            unknown = sorted(set(effective) - PERMISSION_SCOPES)
            invalid = {k: v for k, v in effective.items() if v not in ("read", "write", "none")}
            if unknown or invalid:
                statuses.append("MANUAL")
                findings.append(f"{job_name}: unknown scopes {unknown}; invalid values {invalid}")
            else:
                statuses.append("PASS")
                summary = ", ".join(f"{k}={v}" for k, v in sorted(effective.items())) or "all none"
                findings.append(f"{job_name}: {origin} permissions ({summary})")
        else:
            statuses.append("MANUAL")
            findings.append(f"{job_name}: unsupported permissions shape")
    status = "FAIL" if "FAIL" in statuses else "MANUAL" if "MANUAL" in statuses else "PASS"
    return status, "; ".join(findings)


KNOWN_EVENTS = {
    "branch_protection_rule", "check_run", "check_suite", "code_scanning_alert",
    "commit_comment", "create", "delete", "dependabot_alert", "deployment",
    "deployment_protection_rule", "deployment_status", "discussion", "discussion_comment",
    "fork", "gollum", "issue_comment", "issues", "label", "merge_group", "milestone",
    "page_build", "public", "pull_request", "pull_request_review",
    "pull_request_review_comment", "pull_request_target", "push", "registry_package",
    "release", "repository_dispatch", "repository_vulnerability_alert",
    "secret_scanning_alert", "secret_scanning_scan", "security_advisory", "status",
    "schedule", "watch", "workflow_call", "workflow_dispatch", "workflow_run"
}


def workflow_trigger_events(text: str) -> tuple[str, set[str], str]:
    """Read event names from YAML, preserving YAML 1.2 'on' semantics and failing closed."""
    try:
        document = yaml.load(text, Loader=UniqueKeyLoader)
    except (yaml.YAMLError, TypeError, ValueError) as exc:
        return "MANUAL", set(), f"workflow YAML cannot be safely interpreted ({type(exc).__name__})"
    if not isinstance(document, dict):
        return "FAIL", set(), "workflow document is not a mapping"
    if "on" not in document:
        return "FAIL", set(), "workflow has no 'on' trigger declaration"
    configured = document["on"]
    if isinstance(configured, str):
        events = {configured}
    elif isinstance(configured, list) and all(isinstance(item, str) for item in configured):
        events = set(configured)
    elif isinstance(configured, dict) and all(isinstance(key, str) for key in configured):
        events = set(configured)
    else:
        return "MANUAL", set(), "unsupported or ambiguous 'on' trigger shape"
    if not events:
        return "FAIL", set(), "workflow trigger declaration is empty"
    unknown = events - KNOWN_EVENTS
    if unknown:
        return "MANUAL", events, f"unrecognised event key(s): {sorted(unknown)}"
    return "PASS", events, f"events: {', '.join(sorted(events))}"


def triggers(text: str) -> set[str]:
    """Compatibility wrapper for consumers that need only parsed event names."""
    return workflow_trigger_events(text)[1]


def assess_workflow_injection(name: str, source: str) -> tuple[str, str]:
    """Detect direct untrusted interpolation; keep indirect execution paths MANUAL."""
    try:
        document = yaml.load(source, Loader=UniqueKeyLoader)
    except (yaml.YAMLError, TypeError, ValueError) as exc:
        return "MANUAL", f"{name}: YAML cannot be safely interpreted for script analysis ({type(exc).__name__})"
    if not isinstance(document, dict) or not isinstance(document.get("jobs"), dict):
        return "MANUAL", f"{name}: jobs cannot be structurally inspected"

    uncertain, direct = [], []
    workflow_env = document.get("env", {})
    if not isinstance(workflow_env, dict):
        return "MANUAL", f"{name}: workflow env structure is unsupported"
    workflow_tainted = {
        key for key, value in workflow_env.items()
        if isinstance(key, str) and isinstance(value, str) and INJECT.search(value)
    }
    if any(not isinstance(key, str) or not isinstance(value, str) for key, value in workflow_env.items()):
        uncertain.append("workflow env contains unsupported values")

    for job_name, job in document["jobs"].items():
        if not isinstance(job, dict):
            uncertain.append(f"{job_name}: job structure is unsupported")
            continue
        if "uses" in job:
            uncertain.append(f"{job_name}: reusable workflow is not recursively inspected")
        job_env = job.get("env", {})
        if not isinstance(job_env, dict):
            uncertain.append(f"{job_name}: job env structure is unsupported")
            job_env = {}
        tainted = set(workflow_tainted)
        tainted.update(key for key, value in job_env.items()
                       if isinstance(key, str) and isinstance(value, str) and INJECT.search(value))
        steps = job.get("steps", [])
        if not isinstance(steps, list):
            uncertain.append(f"{job_name}: steps are not a list")
            continue
        for step in steps:
            if not isinstance(step, dict):
                uncertain.append(f"{job_name}: step structure is unsupported")
                continue
            step_env = step.get("env", {})
            if not isinstance(step_env, dict):
                uncertain.append(f"{job_name}: step env structure is unsupported")
                step_env = {}
            step_tainted = set(tainted)
            step_tainted.update(key for key, value in step_env.items()
                                if isinstance(key, str) and isinstance(value, str) and INJECT.search(value))
            if "run" in step and not isinstance(step["run"], str):
                uncertain.append(f"{job_name}: run value is not a string")
            command = step.get("run")
            if isinstance(command, str):
                if INJECT.search(command):
                    direct.append(command.strip()[:100])
                if any(var in ENV_EXPR.findall(command) for var in step_tainted):
                    direct.append("tainted env value interpolated directly into run")
                if DYNAMIC_SHELL.search(command):
                    uncertain.append(f"{job_name}: dynamic shell execution (eval/exec or shell -c)")
                if LOCAL_SCRIPT.search(command):
                    uncertain.append(f"{job_name}: local or remote script invoked without recursive data-flow analysis")
                for var in step_tainted:
                    for form in ("$" + var, "${" + var + "}"):
                        position = command.find(form)
                        while position >= 0:
                            previous = command[position - 1] if position else ""
                            if previous not in (chr(39), chr(34)):
                                uncertain.append(f"{job_name}: tainted environment variable {var} used unquoted")
                                break
                            position = command.find(form, position + len(form))
            action_ref = step.get("uses")
            with_inputs = step.get("with", {})
            if "with" in step and not isinstance(with_inputs, dict):
                uncertain.append(f"{job_name}: action inputs are not a mapping")
            elif isinstance(with_inputs, dict):
                action_name = action_ref.split("@", 1)[0].lower() if isinstance(action_ref, str) else ""
                action_label = action_name or "unknown action"
                for input_name, input_value in with_inputs.items():
                    if not isinstance(input_value, str):
                        continue
                    env_refs = ENV_EXPR.findall(input_value)
                    tainted_input = bool(INJECT.search(input_value)) or any(ref in step_tainted for ref in env_refs)
                    is_script = action_name == "actions/github-script" and str(input_name).lower() == "script"
                    if is_script:
                        js_env_refs = [dot or bracket for dot, bracket in JS_ENV_EXPR.findall(input_value)]
                        tainted_js = any(ref in step_tainted for ref in js_env_refs)
                        if tainted_input or tainted_js:
                            direct.append(f"{action_name} script input")
                        elif DYNAMIC_JS.search(input_value):
                            uncertain.append(f"{job_name}: dynamic JavaScript execution in github-script without verified data-flow")
                    elif tainted_input:
                        uncertain.append(
                            f"{job_name}: user-controlled data passed to {action_label} "
                            f"input {input_name} without action-specific analysis"
                        )
            if isinstance(action_ref, str) and action_ref.startswith("./"):
                uncertain.append(f"{job_name}: local composite action is not recursively analysed")
    if direct:
        return "FAIL", f"{name}: direct untrusted expression in run: {direct[:4]}"
    if uncertain:
        return "MANUAL", f"{name}: " + "; ".join(sorted(set(uncertain))[:6])
    return "PASS", f"{name}: no direct untrusted expressions or unanalysed shell/action paths found"


def evaluate(root: pathlib.Path, meta: dict | None = None) -> dict:
    meta = meta or {}
    exc = load_exceptions(root)
    res: dict[str, tuple[str, str]] = {}
    wfs = workflows(root)

    def put(cid, ok, evidence, na=False, manual=False):
        if na:
            res[cid] = ("N/A", evidence)
        elif manual:
            res[cid] = ("MANUAL", evidence)
        elif ok:
            res[cid] = ("PASS", evidence)
        elif cid in exc:
            e = exc[cid][0]
            res[cid] = ("EXCEPTION", f"{evidence}. Recorded exception (reviewed {e['reviewed']}): {e['rationale']} [{e['reference']}]")
        else:
            res[cid] = ("FAIL", evidence)

    readme = first(root, "README.md", "README", "README.rst")
    put("SC-01", bool(readme) and len(read(readme).split()) >= 50, f"{readme.relative_to(root)}" if readme else "no README")

    msgs = meta.get("commit_summaries")
    if msgs is None:
        put("SC-02", False, "commit history not supplied (--meta commit_summaries)", manual=True)
        put("GT-02", False, "commit history not supplied", manual=True)
    elif not msgs:
        put("SC-02", False, "no recent commit summaries supplied", manual=True)
        put("GT-02", False, "no recent commit summaries supplied", manual=True)
    else:
        weak = [m for m in msgs if len(m.strip()) < 10 or re.fullmatch(r"(?i)(update|fix|wip|changes?|misc|test)( [\w./-]+)?", m.strip())]
        put("SC-02", len(weak) <= len(msgs) * 0.1, f"{len(msgs) - len(weak)} of {len(msgs)} recent summaries say what changed" + (f"; weak: {weak[:3]}" if weak else ""))
        empty = [m for m in msgs if not m.strip()]
        long = [m for m in msgs if len(m.strip()) > 50]
        within = len(msgs) - len(empty) - len(long)
        gt02_ok = not empty and len(long) <= len(msgs) * 0.2
        evidence = f"{within} of {len(msgs)} recent summaries are non-empty and 50 characters or fewer; {len(long)} exceed 50; {len(empty)} are empty"
        put("GT-02", gt02_ok, evidence)

    visibility = meta.get("visibility")
    visibility_known = visibility in ("public", "private", "internal")
    published = visibility == "public"
    lic = first(root, "LICENSE", "LICENSE.md", "LICENCE", "LICENCE.md")
    # D-CONF-05: the OGL file may sit anywhere at the top level or in docs/ under any *LICEN* name (docs/CONTENT-LICENCE.md was missed)
    ogl = [p for pat in ("*LICEN[CS]E*", "docs/*LICEN[CS]E*") for p in sorted(root.glob(pat)) if p.is_file() and "Open Government Licence" in read(p)]
    mit = bool(lic) and "Permission is hereby granted, free of charge" in read(lic)
    lic_ev = f"MIT: {'yes, ' + lic.name if mit else 'no'}; OGL: {'yes, ' + ogl[0].name if ogl else 'no'}"
    license_meta = meta.get("license")
    spdx = license_meta.get("spdx_id") if isinstance(license_meta, dict) else None
    if not visibility_known:
        put("SC-03", False, "repository visibility is not verified; licence applicability cannot be determined", manual=True)
    elif not published:
        put("SC-03", True, lic_ev + " (applies once the code is published; D-CONF-04)", na=True)
    elif not spdx or spdx == "NOASSERTION":
        put("SC-03", False, f"{lic_ev}; GitHub SPDX licence metadata is not asserted", manual=True)
    elif spdx not in ("MIT", "OGL-UK-3.0"):
        put("SC-03", False, f"{lic_ev}; GitHub SPDX licence metadata is {spdx}, not an accepted GDS Way licence")
    else:
        put("SC-03", mit and bool(ogl), f"{lic_ev}; GitHub SPDX licence metadata {spdx}")

    sec = first(root, "SECURITY.md")
    sec_email = bool(sec) and bool(EMAIL.search(read(sec)))
    sec_ev = f"{sec.relative_to(root)} " + ("gives an email address" if sec_email else "has no email address") if sec else "no SECURITY.md"
    pvr = meta.get("private_vulnerability_reporting")
    vdp = bool(sec) and links_to_vdp(read(sec))
    route = sec_email or vdp or pvr is True
    if not sec_email:
        sec_ev += "; private route: " + ", ".join(x for x, on in (("GitHub private vulnerability reporting", pvr is True), ("Cabinet Office VDP", vdp)) if on) if route else "; no working private route"
    if not visibility_known:
        put("SC-04", False, "repository visibility is not verified; disclosure-route applicability cannot be determined", manual=True)
    elif published and not route:  # D-CONF-06: an exception for 'no email' holds only if another private route works
        res["SC-04"] = ("FAIL", sec_ev + (" (GitHub private vulnerability reporting is off)" if pvr is False else ""))
    else:
        put("SC-04", sec_email, sec_ev if published else sec_ev + " (applies once the code is published)", na=not published)

    chg = first(root, "CHANGELOG.md", "CHANGELOG", "CHANGES.md", "HISTORY.md")
    release_notes = first(root, "RELEASE_NOTES.md", "RELEASENOTES.md", "docs/RELEASE_NOTES.md")
    known_issues = first(root, "KNOWN_ISSUES.md", "KNOWN-ISSUES.md", "docs/KNOWN_ISSUES.md")
    third = meta.get("third_party_impact")
    impact_evidence = str(meta.get("third_party_impact_evidence", "")).strip()
    if not visibility_known:
        put("SC-05", False, "repository visibility is not verified; third-party impact applicability cannot be determined", manual=True)
    elif not published:
        put("SC-05", True, "applies once the code is published", na=True)
    elif third not in (True, False) or not valid_owner_evidence_reference(impact_evidence):
        put("SC-05", False, "third-party impact and a valid dated owner evidence URL/path are required", manual=True)
    elif third is False:
        put("SC-05", True, f"owner attests no third-party impact: {impact_evidence}", na=True)
    else:
        # Only repository artefacts are evidence here. Metadata flags and release-tag
        # strings are caller-supplied claims, not independently verified GitHub evidence.
        changelog_text = read(chg) if chg else ""
        semver = bool(re.search(
            r"(?m)^\s*(?:#{1,6}\s*)?\[?v?\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?\]?(?:\s|$)",
            changelog_text
        ))
        release_ok = bool(release_notes) and bool(read(release_notes).strip())
        known_ok = bool(known_issues) and bool(read(known_issues).strip())
        ok = bool(changelog_text.strip()) and release_ok and known_ok and semver
        put("SC-05", ok, f"impact evidence: {impact_evidence}; changelog: {'yes' if chg else 'no'}; release notes: {'yes' if release_ok else 'no'}; known issues: {'yes' if known_ok else 'no'}; semantic version: {'yes' if semver else 'no'}")

    contributing = first(root, "CONTRIBUTING.md", "CONTRIBUTING")
    contributing_words = len(read(contributing).split()) if contributing else 0
    put("SC-06", contributing_words >= 20,
        f"{contributing.relative_to(root)} contains {contributing_words} words" if contributing else "no CONTRIBUTING file")
    ci_status, ci_evidence = assess_public_ci_tests(wfs)
    if ci_status == "PASS":
        put("SC-07", True, ci_evidence)
    elif ci_status == "MANUAL":
        put("SC-07", False, ci_evidence, manual=True)
    else:
        put("SC-07", False, ci_evidence)

    br = meta.get("default_branch")
    put("GT-01", br == "main", f"default branch {br}" if br else "not supplied", manual=br is None)
    prot = meta.get("branch_protected")
    put("UG-01", bool(prot), "main is protected (ruleset or branch protection)" if prot else "main is not protected", manual=prot is None)

    if not wfs:
        for cid in ("GA-01", "GA-02", "GA-03", "GA-04", "GA-05", "GA-06", "GA-07", "DX-02"):
            put(cid, True, "no workflows", na=True)
    else:
        third_party, unpinned, risky, pats, pat_manual, aws_usage, aws_keys, aws_oidc, aws_missing_oidc, aws_manual, uses_manual = set(), [], [], [], [], [], [], [], [], [], []
        permission_statuses, permission_evidence = [], []
        trigger_statuses, trigger_evidence = [], []
        injection_statuses, injection_evidence = [], []
        for name, t in wfs:
            try:
                uses_document = yaml.load(t, Loader=UniqueKeyLoader)
            except (yaml.YAMLError, TypeError, ValueError):
                uses_manual.append(f"{name}: YAML cannot be safely parsed for action pinning")
            else:
                use_values, use_errors = workflow_uses(uses_document)
                uses_manual.extend(f"{name}: {error}" for error in use_errors)
                for use_value in use_values:
                    if use_value.startswith("./") or use_value.startswith(FIRST_PARTY):
                        continue
                    third_party.add(use_value.split("@")[0])
                    if use_value.startswith("docker://"):
                        if not DOCKER_DIGEST.search(use_value):
                            unpinned.append(f"{name}: Docker action lacks an immutable sha256 digest: {use_value}")
                    elif not SHA.search(use_value):
                        unpinned.append(f"{name}: {use_value}")
            pstatus, pevidence = assess_workflow_permissions(
                name, t, meta.get("default_workflow_permissions")
            )
            permission_statuses.append(pstatus)
            permission_evidence.append(pevidence)
            trigger_status, events, trigger_detail = workflow_trigger_events(t)
            trigger_statuses.append(trigger_status)
            trigger_evidence.append(f"{name}: {trigger_detail}")
            bad = events & set(RISKY)
            if bad:
                risky.append(f"{name}: {', '.join(sorted(bad))}")
            istatus, ievidence = assess_workflow_injection(name, t)
            injection_statuses.append(istatus)
            injection_evidence.append(ievidence)
            try:
                parsed_workflow = yaml.load(t, Loader=UniqueKeyLoader)
            except (yaml.YAMLError, TypeError, ValueError):
                pat_manual.append(f"{name}: YAML cannot be safely parsed for token scanning")
                aws_manual.append(f"{name}: YAML cannot be safely parsed for AWS authentication scanning")
            else:
                values = list(yaml_strings(parsed_workflow))
                if any("aws" in value.lower() for value in values):
                    aws_usage.append(name)
                    if workflow_has_aws_oidc(parsed_workflow):
                        aws_oidc.append(name)
                    else:
                        aws_missing_oidc.append(name)
                for value in values:
                    for secret_match in SECRET_REF.finditer(value):
                        secret_name = secret_match.group(1) or secret_match.group(2)
                        if secret_name.upper() != "GITHUB_TOKEN" and PAT_SECRET.search(secret_name):
                            pats.append(f"{name}: personal-token-like secret {secret_name}")
                        if re.search(r"AWS_(ACCESS|SECRET)", secret_name, re.I):
                            aws_keys.append(f"{name}: AWS key-like secret {secret_name}")
                    if PAT_LITERAL.search(value):
                        pats.append(f"{name}: hard-coded GitHub personal-token pattern")
                    if AWS_KEY_LITERAL.search(value):
                        aws_keys.append(f"{name}: hard-coded AWS access-key identifier")
        if unpinned:
            put("GA-01", False, f"{len(unpinned)} third-party actions not pinned: {unpinned[:4]}")
        elif uses_manual:
            put("GA-01", False, "; ".join(uses_manual[:4]), manual=True)
        else:
            put("GA-01", True, "all active third-party action and reusable-workflow references are SHA-pinned")
        ga02 = "FAIL" if "FAIL" in permission_statuses else "MANUAL" if "MANUAL" in permission_statuses else "PASS"
        if ga02 == "FAIL":
            put("GA-02", False, "; ".join(permission_evidence))
        elif ga02 == "MANUAL":
            put("GA-02", False, "; ".join(permission_evidence), manual=True)
        else:
            put("GA-02", True, "; ".join(permission_evidence))
        if risky or "FAIL" in trigger_statuses:
            put("GA-03", False, "; ".join(risky or trigger_evidence))
        elif "MANUAL" in trigger_statuses:
            put("GA-03", False, "; ".join(trigger_evidence), manual=True)
        else:
            put("GA-03", True, "; ".join(trigger_evidence))
        if "FAIL" in injection_statuses:
            put("GA-04", False, "; ".join(e for s, e in zip(injection_statuses, injection_evidence, strict=True) if s == "FAIL"))
        elif "MANUAL" in injection_statuses:
            put("GA-04", False, "; ".join(e for s, e in zip(injection_statuses, injection_evidence, strict=True) if s == "MANUAL"), manual=True)
        else:
            put("GA-04", True, "; ".join(injection_evidence))
        if pats:
            put("GA-05", False, f"personal access token indicators: {pats[:4]}")
        elif pat_manual:
            put("GA-05", False, "; ".join(pat_manual), manual=True)
        else:
            put("GA-05", True, "no personal access token references or token literals found in active workflow YAML")
        if aws_keys:
            put("GA-06", False, f"AWS long-lived key indicators: {aws_keys[:4]}")
        elif aws_manual:
            put("GA-06", False, "; ".join(aws_manual), manual=True)
        elif not aws_usage:
            put("GA-06", True, "no AWS integration detected", na=True)
        elif aws_missing_oidc:
            put("GA-06", False, f"AWS workflows without verified OIDC role assumption: {sorted(set(aws_missing_oidc))}", manual=True)
        elif aws_oidc:
            put("GA-06", True, f"AWS OIDC role assumption configured in every detected workflow: {sorted(set(aws_oidc))}")
        else:
            put("GA-06", False, f"AWS integration needs OIDC and role-to-assume verification: {sorted(set(aws_usage))}", manual=True)
        co = codeowners_file(root)
        if not co:
            put("GA-07", False, "CODEOWNERS missing")
        else:
            coverage, coverage_evidence = codeowners_workflow_coverage(read(co))
            if coverage == "PASS":
                put("GA-07", True, f"{co.relative_to(root)}: {coverage_evidence}")
            elif coverage == "MANUAL":
                put("GA-07", False, f"{co.relative_to(root)}: {coverage_evidence}", manual=True)
            else:
                put("GA-07", False, f"{co.relative_to(root)}: {coverage_evidence}")
        put("DX-02", True, "third-party actions to allowlist: " + (", ".join(sorted(third_party)) or "none"), manual=bool(third_party))

    dep = first(root, "dependabot.yml", "dependabot.yaml", "renovate.json")
    if not dep:
        put("TD-01", False, "no Dependabot or Renovate config")
        put("TD-02", False, "no dependency update config to assess")
        put("TD-03", False, "no dependency update config to assess")
    else:
        dependency_doc, parse_status, parse_evidence = parse_dependency_config(dep)
        if parse_status != "PASS":
            put("TD-01", False, f"{dep.relative_to(root)}: {parse_evidence}", manual=True)
            put("TD-02", False, parse_evidence, manual=True)
            put("TD-03", False, parse_evidence, manual=True)
        else:
            put("TD-01", True, f"{dep.relative_to(root)} parsed successfully")
            renovate = dep.name == "renovate.json"
            cooldown_status, cooldown_evidence = assess_dependency_cooldown(dependency_doc, renovate)
            if cooldown_status == "PASS":
                put("TD-02", True, cooldown_evidence)
            elif cooldown_status == "MANUAL":
                put("TD-02", False, cooldown_evidence, manual=True)
            else:
                put("TD-02", False, cooldown_evidence)
            limit_status, limit_evidence = assess_open_pr_limit(dependency_doc, renovate)
            if limit_status == "PASS":
                put("TD-03", True, limit_evidence)
            elif limit_status == "MANUAL":
                put("TD-03", False, limit_evidence, manual=True)
            else:
                put("TD-03", False, limit_evidence)

    vis = meta.get("visibility")
    hi_path = root / "HANDLING_INSTRUCTIONS.md"
    hi = hi_path.is_file() and bool(read(hi_path).strip())
    if not visibility_known:
        put("MS-01", False, "repository visibility is not verified; handling requirements cannot be determined", manual=True)
    elif vis == "public":
        put("MS-01", True, "public repository", na=True)
    else:
        put("MS-01", hi, f"{vis}; non-empty HANDLING_INSTRUCTIONS.md {'present' if hi else 'missing or empty'}")

    pages = meta.get("has_pages")
    st = [p for p in (root / ".well-known" / "security.txt", root / "security.txt", root / "dist" / ".well-known" / "security.txt", root / "public" / ".well-known" / "security.txt") if p.is_file()]
    if pages is False:
        put("VD-01", True, "no published site", na=True)
    elif pages is None:
        put("VD-01", False, "Pages status is not verified; publication cannot be assessed", manual=True)
    else:
        good = any(links_to_vdp(read(p)) for p in st)
        if not good:
            put("VD-01", False, "no repository security.txt points at vdp.cabinetoffice.gov.uk")
        else:
            pages_url = str(meta.get("pages_url", "")).rstrip("/")
            security_url = str(meta.get("security_txt_url", ""))
            security_sha = str(meta.get("security_txt_sha256", ""))
            expected_urls = {pages_url + "/.well-known/security.txt", pages_url + "/security.txt"} if pages_url else set()
            source_sha = hashlib.sha256(st[0].read_bytes()).hexdigest() if st else ""
            metadata_complete = (
                meta.get("security_txt_url_verified") is True
                and pages_url.startswith("https://")
                and security_url in expected_urls
                and bool(re.fullmatch(r"[0-9a-f]{64}", security_sha))
            )
            if metadata_complete and security_sha != source_sha:
                put("VD-01", False, f"published security.txt digest differs from {st[0].relative_to(root)}")
            elif metadata_complete:
                put("VD-01", True, f"published security.txt independently verified at {security_url} (SHA-256 {security_sha})")
            else:
                put("VD-01", False, f"{st[0].relative_to(root)} points at vdp.cabinetoffice.gov.uk, but live publication/reachability evidence is incomplete", manual=True)

    adr = [d for d in (root / "docs" / "adr", root / "docs" / "decisions", root / "adr") if d.is_dir() and any(d.iterdir())]
    put("AD-01", bool(adr), f"{adr[0].relative_to(root)}" if adr else "no decision records folder")

    pc = read(root / ".pre-commit-config.yaml")
    put("DX-01", "detect-secrets" in pc, "pre-commit with detect-secrets" if "detect-secrets" in pc else "no pre-commit detect-secrets hook")
    return {"checks": res, "verdict": verdict(res)}


def verdict(res: dict) -> dict:
    must = {c: s for c, (s, _) in res.items() if CHECKS[c][0] == "MUST"}
    should = {c: s for c, (s, _) in res.items() if CHECKS[c][0] in ("SHOULD", "CONSIDER")}
    fails = [c for c, s in must.items() if s == "FAIL"]
    manual = [c for c, s in must.items() if s == "MANUAL"]
    excs = [c for c, s in must.items() if s == "EXCEPTION"]
    if fails:
        v = "NOT READY"
    elif manual:
        v = "INCOMPLETE"
    elif excs:
        v = "READY WITH EXCEPTIONS"
    else:
        v = "READY"
    scored = [s for s in must.values() if s != "N/A"]
    sscored = [s for s in should.values() if s != "N/A"]
    return {"verdict": v, "must_met": sum(s in ("PASS", "EXCEPTION") for s in scored), "must_total": len(scored),
            "should_met": sum(s == "PASS" for s in sscored), "should_total": len(sscored),
            "failing": fails, "manual": manual, "exceptions": excs}


COLOURS = {"READY": "#00703c", "READY WITH EXCEPTIONS": "#1d70b8", "INCOMPLETE": "#8a5a00", "NOT READY": "#d4351c"}


def contrast_white(hex_colour: str) -> float:
    """WCAG contrast of white text on the colour (D-CONF-08: amber #b58840 gave 3.2:1, below AA's 4.5:1)."""
    c = [int(hex_colour.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 1.05 / (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] + 0.05)


def badge(v: dict) -> tuple[str, dict]:
    label, msg = "gds-dtx readiness", f"{v['verdict'].lower()} · MUST {v['must_met']}/{v['must_total']}"
    colour = COLOURS[v["verdict"]]
    lw, mw = 7 * len(label) + 10, 7 * len(msg) + 10
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{lw + mw}" height="20" role="img" aria-label="{label}: {msg}">'
           f"<title>{label}: {msg}</title>"
           f'<rect width="{lw}" height="20" fill="#505a5f"/><rect x="{lw}" width="{mw}" height="20" fill="{colour}"/>'
           f'<g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11">'
           f'<text x="{lw / 2}" y="14" text-anchor="middle">{label}</text><text x="{lw + mw / 2}" y="14" text-anchor="middle">{msg}</text></g></svg>')
    return svg, {"schemaVersion": 1, "label": label, "message": msg, "color": colour.lstrip("#")}


def report(name: str, out: dict, today: str) -> str:
    v = out["verdict"]
    lines = [f"# gds-dtx readiness: {name}", "",
             f"**{v['verdict']}**: {v['must_met']} of {v['must_total']} MUST checks met; {v['should_met']} of {v['should_total']} SHOULD checks met.", "",
             f"Checked on {today} with `tools/conformance.py` from [cyberdudeuk/github-repos-asset-catalogue](https://github.com/cyberdudeuk/github-repos-asset-catalogue/blob/main/tools/conformance.py), "
             f"against the GDS Way as published in {SRC}. Rerun it to check this page is still true.", ""]
    if v["failing"]:
        lines += ["**To be ready, fix:** " + ", ".join(f"{c} ({CHECKS[c][1]})" for c in v["failing"]), ""]
    if v["manual"]:
        lines += ["**Needs a person to confirm:** " + ", ".join(f"{c} ({CHECKS[c][1]})" for c in v["manual"]), ""]
    lines += ["| Check | Strength | What the GDS Way asks | Status | Evidence |", "| --- | --- | --- | --- | --- |"]
    order = {"MUST": 0, "SHOULD": 1, "CONSIDER": 2, "GDS-DTX": 3}
    for cid in sorted(out["checks"], key=lambda c: (order[CHECKS[c][0]], c)):
        s, ev = out["checks"][cid]
        strength, title, url, reviewed = CHECKS[cid]
        lines.append(f"| {cid} | {strength} | [{title}]({url}) (page reviewed {reviewed}) | {s} | {ev.replace('|', '/')} |")
    lines += ["", "## What the statuses mean", "",
              "- **PASS**: the evidence shown meets the check.",
              "- **EXCEPTION**: the check is not met, and a decision with a reason, review date and reference is recorded in `docs/compliance/exceptions.yaml`.",
              "- **FAIL**: not met, and no decision is recorded.",
              "- **MANUAL**: a repository setting or a person has to confirm it. It is never counted as a pass.",
              "- **N/A**: the check does not apply here, for the reason shown.",
              "- **GDS-DTX** checks follow what gds-dtx does in its own repositories. They are good practice, not GDS Way rules, and never decide the verdict.", "",
              "## Do the same for your repository", "",
              "1. Copy `tools/conformance.py` and `tools/conformance_meta.sh` from the catalogue, or run them from a clone of it.",
              "2. `sh tools/conformance_meta.sh OWNER/REPO > meta.json` (needs the GitHub CLI, signed in).",
              "3. `python3 -I tools/conformance.py PATH/TO/REPO --meta meta.json --write`",
              "4. Fix each FAIL, or record a decision for it in `docs/compliance/exceptions.yaml` (check, rationale, reviewed, reference).",
              "5. Commit `docs/conformance/` and add the badge to your README.", ""]
    return "\n".join(lines)


def write(root: pathlib.Path, out: dict, name: str) -> None:
    d = root / "docs" / "conformance"
    d.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    svg, endpoint = badge(out["verdict"])
    (d / "badge.svg").write_text(svg, encoding="utf-8")
    (d / "badge.json").write_text(json.dumps(endpoint, indent=1) + "\n", encoding="utf-8")
    (d / "result.json").write_text(json.dumps({"repo": name, "checked": today, "source": SRC, **out}, indent=1) + "\n", encoding="utf-8")
    (d / "report.md").write_text(report(name, out, today), encoding="utf-8")


def self_test() -> int:
    """Build a repository that passes, then put each defect back and prove the check catches it."""
    good_wf = ("name: ci\non:\n  push:\n  pull_request:\npermissions:\n  contents: read\njobs:\n  t:\n    runs-on: ubuntu-latest\n"
               "    steps:\n      - uses: actions/checkout@v5\n      - uses: astral-sh/setup-uv@" + "a" * 40 + "\n      - run: echo ok\n")
    files = {
        "README.md": "word " * 60, "LICENSE": "MIT License\nPermission is hereby granted, free of charge, to any person",
        "LICENCE-CONTENT.md": "Open Government Licence v3.0", "SECURITY.md": "Report to security" + "@example.org",
        "CHANGELOG.md": "## 1.0.0", "RELEASE_NOTES.md": "Release 1.0.0", "KNOWN_ISSUES.md": "No known issues", "CONTRIBUTING.md": "x", ".github/workflows/ci.yml": good_wf,
        ".github/CODEOWNERS": "* @owner", ".github/dependabot.yml": "version: 2\nupdates:\n  - package-ecosystem: npm\n    directory: /\n    schedule:\n      interval: weekly\n    open-pull-requests-limit: 10\n    cooldown:\n      default-days: 7\n",
        ".well-known/security.txt": "Contact: https://vdp.cabinetoffice.gov.uk/", "docs/adr/0001.md": "x",
        ".pre-commit-config.yaml": "detect-secrets",
    }
    meta = {"visibility": "public", "license": {"spdx_id": "MIT"}, "default_branch": "main", "branch_protected": True, "has_pages": True, "private_vulnerability_reporting": True,
            "commit_summaries": ["Add the conformance checker"] * 10, "third_party_impact": True, "third_party_impact_evidence": "Owner assessment 2026-11-28: docs/impact.md"}
    breaks = {
        "SC-01": ("README.md", None), "SC-03": ("LICENCE-CONTENT.md", None), "SC-04": ("SECURITY.md", "Use the form"),
        "SC-05": ("CHANGELOG.md", None), "GA-01": (".github/workflows/ci.yml", good_wf.replace("@" + "a" * 40, "@v5")),
        "GA-02": (".github/workflows/ci.yml", good_wf.replace("permissions:\n  contents: read\n", "")),
        "GA-03": (".github/workflows/ci.yml", good_wf.replace("  pull_request:\n", "  pull_request_target:\n")),
        "GA-04": (".github/workflows/ci.yml", good_wf.replace("echo ok", "echo ${{ github.event.pull_request.title }}")),
        "GA-05": (".github/workflows/ci.yml", good_wf.replace("echo ok", "echo ${{ secrets.MY_PAT }}")),
        "TD-03": (".github/dependabot.yml", "version: 2\nupdates:\n  - package-ecosystem: npm\n    directory: /\n    schedule:\n      interval: weekly\n    open-pull-requests-limit: 5\n    cooldown:\n      default-days: 7\n"), "VD-01": (".well-known/security.txt", None),
    }
    fails = []
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t)

        def build(over=None):
            for p in root.rglob("*"):
                if p.is_file():
                    p.unlink()
            for k, v in {**files, **(over or {})}.items():
                if v is None:
                    continue
                (root / k).parent.mkdir(parents=True, exist_ok=True)
                (root / k).write_text(v, encoding="utf-8")

        build()
        base = evaluate(root, meta)
        if base["verdict"]["verdict"] != "READY":
            fails.append(f"clean fixture is not READY: {base['verdict']} {[(c, s) for c, (s, _) in base['checks'].items() if s not in ('PASS', 'N/A')]}")
        for cid, (path, content) in breaks.items():
            build({path: content})
            check_meta = {**meta, "private_vulnerability_reporting": False} if cid == "SC-04" else meta
            s = evaluate(root, check_meta)["checks"][cid][0]
            expected = "MANUAL" if cid == "GA-02" else "FAIL"
            if s != expected:
                fails.append(f"{cid} not caught when broken (expected {expected}, got {s})")
        for path in ("CHANGELOG.md", "RELEASE_NOTES.md", "KNOWN_ISSUES.md"):
            build({path: None})
            if evaluate(root, meta)["checks"]["SC-05"][0] != "FAIL":
                fails.append(f"SC-05 did not fail when {path} was absent")
        build()
        if evaluate(root, {k: v for k, v in meta.items() if k not in ("third_party_impact", "third_party_impact_evidence")})["checks"]["SC-05"][0] != "MANUAL":
            fails.append("SC-05 assumed third-party impact when owner evidence was absent")
        if evaluate(root, {**meta, "third_party_impact": False, "third_party_impact_evidence": ""})["checks"]["SC-05"][0] != "MANUAL":
            fails.append("SC-05 accepted a no-impact assertion without its evidence reference")
        if evaluate(root, {**meta, "third_party_impact": False, "third_party_impact_evidence": "Owner assessment 2026-11-28: docs/impact.md"})["checks"]["SC-05"][0] != "N/A":
            fails.append("SC-05 did not honour a referenced owner no-impact assessment")
        build({"SECURITY.md": "Report at https://vdp.cabinetoffice.gov.uk/"})
        (root / "docs" / "compliance").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "compliance" / "exceptions.yaml").write_text("exceptions:\n  - check: SC-04\n    rationale: owner rule\n    reviewed: 2026-11-27\n    reference: docs/x.md\n")
        r = evaluate(root, {**meta, "private_vulnerability_reporting": False})
        if r["checks"]["SC-04"][0] != "EXCEPTION" or r["verdict"]["verdict"] != "READY WITH EXCEPTIONS":
            fails.append(f"recorded exception not honoured: {r['checks']['SC-04'][0]} {r['verdict']['verdict']}")
        (root / "SECURITY.md").write_text("Use the form")
        if evaluate(root, {**meta, "private_vulnerability_reporting": False})["checks"]["SC-04"][0] != "FAIL":
            fails.append("D-CONF-06: 'no email' exception accepted with no working private route")
        (root / "SECURITY.md").write_text("Report through the [programme](https://www.gov.uk/help/report-vulnerability)")
        if evaluate(root, {**meta, "private_vulnerability_reporting": False})["checks"]["SC-04"][0] != "EXCEPTION":
            fails.append("D-CONF-07: GOV.UK vulnerability disclosure page not accepted as a route")
        (root / "SECURITY.md").write_text("Report at https://evil.example/vdp.cabinetoffice.gov.uk or https://vdp.cabinetoffice.gov.uk.evil.example/")
        if evaluate(root, {**meta, "private_vulnerability_reporting": False})["checks"]["SC-04"][0] != "FAIL":
            fails.append("D-CONF-09: a look-alike URL was accepted as the vulnerability disclosure programme")
        (root / "SECURITY.md").write_text("Report through the [programme](https://www.gov.uk/help/report-vulnerability)")
        (root / "docs" / "compliance" / "exceptions.yaml").write_text("exceptions:\n  - check: SC-04\n    rationale: owner rule\n")
        if evaluate(root, meta)["checks"]["SC-04"][0] != "FAIL":
            fails.append("an exception without review date and reference was accepted")
        build()
        r = evaluate(root, {})  # D-CONF-01: no settings evidence
        if r["checks"]["UG-01"][0] != "MANUAL" or r["checks"]["SC-02"][0] != "MANUAL" or r["verdict"]["verdict"] == "READY":
            fails.append(f"missing settings evidence was not MANUAL: {r['verdict']['verdict']}")
        build({".github/workflows/ci.yml": good_wf.replace("      - run: echo ok\n", "      - env:\n          T: ${{ github.event.pull_request.title }}\n        run: |\n          echo \"$T\"\n")})
        if evaluate(root, meta)["checks"]["GA-04"][0] != "PASS":
            fails.append("D-CONF-03: env: passing user text was flagged as injection")
        build({".github/workflows/ci.yml": good_wf.replace("      - run: echo ok\n", "      - run: |\n          echo start\n          echo ${{ github.event.issue.body }}\n")})
        if evaluate(root, meta)["checks"]["GA-04"][0] != "FAIL":
            fails.append("injection inside a multi-line run: block not caught")
        build({".github/workflows/ci.yml": good_wf.replace("      - run: echo ok\n", "      - env:\n          CODE: ${{ github.event.issue.body }}\n        run: python3 -c \"$CODE\"\n")})
        if evaluate(root, meta)["checks"]["GA-04"][0] != "MANUAL":
            fails.append("D-CONF-10: tainted input executed by python -c was not manual")
        build({".github/workflows/ci.yml": good_wf.replace("      - run: echo ok\n", "      - uses: actions/github-script@v7\n        with:\n          script: core.info(${{ github.event.issue.body }})\n")})
        if evaluate(root, meta)["checks"]["GA-04"][0] != "FAIL":
            fails.append("D-CONF-11: untrusted expression in github-script input was not failed")
        build({".github/workflows/ci.yml": good_wf.replace("      - run: echo ok\n", "      - env:\n          CODE: ${{ github.event.issue.body }}\n        uses: actions/github-script@v7\n        with:\n          script: eval(process.env.CODE)\n")})
        if evaluate(root, meta)["checks"]["GA-04"][0] != "FAIL":
            fails.append("D-CONF-13: tainted process.env in github-script eval was not failed")
        build({".github/workflows/ci.yml": good_wf.replace("      - run: echo ok\n", "      - uses: actions/github-script@v7\n        with:\n          script: eval(1)\n")})
        if evaluate(root, meta)["checks"]["GA-04"][0] != "MANUAL":
            fails.append("D-CONF-14: untainted dynamic JavaScript execution was not manual")
        build({"LICENCE-CONTENT.md": None, "docs/CONTENT-LICENCE.md": "Open Government Licence v3.0"})
        if evaluate(root, meta)["checks"]["SC-03"][0] != "PASS":
            fails.append("D-CONF-05: OGL file in docs/CONTENT-LICENCE.md not found")
        build({"LICENCE-CONTENT.md": None})
        priv = evaluate(root, {**meta, "visibility": "private"})
        if priv["checks"]["SC-03"][0] != "N/A" or priv["checks"]["MS-01"][0] != "FAIL":
            fails.append(f"D-CONF-04: private repo judged by publish rules: {priv['checks']['SC-03'][0]}, MS-01 {priv['checks']['MS-01'][0]}")
        build()
        (root / ".github" / "workflows" / "ci.yml").write_text(good_wf.replace("on:\n  push:\n  pull_request:\n", "on: [push, workflow_run]\n"))
        if evaluate(root, meta)["checks"]["GA-03"][0] != "FAIL":
            fails.append("flow-style risky trigger not caught")
    for name, colour in {**COLOURS, "label": "#505a5f"}.items():
        if contrast_white(colour) < 4.5:
            fails.append(f"D-CONF-08: badge colour for {name} ({colour}) is below 4.5:1 with white text")
    for f in fails:
        print("FAIL self-test: " + f)
    print(("PASS" if not fails else "FAIL") + f" self-test: clean fixture READY; {len(breaks)} deliberate breaks, exception rules and missing-evidence rule checked")
    return 1 if fails else 0


def main(argv: list[str]) -> int:
    if "--self-test" in argv:
        return self_test()
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    root = pathlib.Path(argv[0]).resolve()
    meta = json.loads(pathlib.Path(argv[argv.index("--meta") + 1]).read_text()) if "--meta" in argv else {}
    name = meta.get("full_name", root.name)
    out = evaluate(root, meta)
    if "--write" in argv:
        write(root, out, name)
    v = out["verdict"]
    print(f"{name}: {v['verdict']} (MUST {v['must_met']}/{v['must_total']}, SHOULD {v['should_met']}/{v['should_total']})"
          + (f"; fix {v['failing']}" if v["failing"] else "") + (f"; confirm {v['manual']}" if v["manual"] else ""))
    return 0 if v["verdict"] in ("READY", "READY WITH EXCEPTIONS") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

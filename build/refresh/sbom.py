"""What UK public sector code is built on: a summary of the X-Gov scraper's runtime SBOM (R94, D-SBOM-01).

  python3 -I build/refresh/sbom.py [--file runtime.json.gz] [--out build/refresh/sources/sbom-summary.json]
  python3 -I build/refresh/sbom.py --self-test

The X-Gov open-source repo scraper (MIT, maintained by the UK X-Gov Software Community) publishes a consolidated
CycloneDX SBOM of runtime, version-pinned dependencies for every repository GitHub's dependency graph covers. This step
downloads it (about 43 MB compressed, 600 MB of JSON), streams it one repository at a time with the standard library
only, and keeps a small summary the page can carry:

  - per repository: how many runtime components its SBOM lists;
  - per ecosystem (npm, PyPI, Maven, NuGet, RubyGems, Go, Composer), the libraries used by the most organisations;
    npm lockfiles list transitive dependencies too, so its top entries are small helpers rather than frameworks;
  - coverage: how many repositories have an SBOM at all, and by ecosystem.

No vulnerability data is kept or derived: who runs a known-vulnerable library is left to the scraper and to
govreposcrape, which are built for it. Versions are dropped from the summary for the same reason.

Defect this prevents (D-SBOM-01): the catalogue counted repositories and scored readiness to reuse, but ignored the
dependency data its own source already published, so it could not show what teams are actually building on, or which
teams in different organisations share the same building blocks.
"""
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import re
import sys
import urllib.request
from collections import Counter, defaultdict

H = os.path.dirname(os.path.abspath(__file__))
URL = "https://www.uk-x-gov-software-community.org.uk/xgov-opensource-repo-scraper/sbom-runtime.json.gz"
OUT = os.path.join(H, "sources", "sbom-summary.json")
PER_ECO = 12
GOV_MAX = 40
FAMILY = 4
GOV = re.compile(r"(^|[/@:_.-])(govuk|gov-uk|nhsuk|nhs-|notifications-(python|node|java|ruby|net|php)-client|ministryofjustice|moj-|hmcts|hmrc|dwp|ukhomeoffice|home-office|dfe-|defra|ons-|uk-gov|govwifi|alphagov|digital-marketplace)", re.I)
MIN_ECO = 50


def stream_apps(text_stream, chunk=1 << 20):
    """Yield each repository object of the top-level "components" array, decoding one at a time."""
    dec = json.JSONDecoder()
    # Find the top-level "components" key: walk the prefix tracking string state and nesting depth, so a
    # "components" key inside metadata (CycloneDX allows one there) is never mistaken for the repository list.
    depth, in_str, esc, key, last_str, buf, pos = 0, False, False, None, "", "", 0
    while True:
        part = text_stream.read(chunk)
        if not part: return
        buf += part
        hit = None
        while pos < len(buf):
            ch = buf[pos]
            if in_str:
                if esc: esc = False
                elif ch == "\\": esc = True
                elif ch == '"': in_str = False; last_str = buf[key:pos]
                pos += 1; continue
            if ch == '"': in_str, key = True, pos + 1
            elif ch in "{[": depth += 1
            elif ch in "}]": depth -= 1
            elif ch == ":" and depth == 1 and last_str == "components":
                j = pos + 1
                while j < len(buf) and buf[j] in " \n\r\t": j += 1
                if j >= len(buf): break
                if buf[j] == "[": hit = j + 1; break
            pos += 1
        if hit is not None: buf, pos = buf[hit:], 0; break
        if pos >= len(buf) and not in_str: buf, pos, key = "", 0, None
        elif key is not None and in_str: buf, pos, key = buf[key:], pos - key, 0
    while True:
        while True:
            while pos < len(buf) and buf[pos] in " \n\r\t,": pos += 1
            if pos < len(buf): break
            more = text_stream.read(chunk)
            if not more: return
            buf, pos = buf[pos:] + more, 0
        if buf[pos] == "]": return
        try:
            obj, end = dec.raw_decode(buf, pos)
        except json.JSONDecodeError:
            more = text_stream.read(chunk)
            if not more: raise
            buf, pos = buf[pos:] + more, 0
            continue
        yield obj
        buf, pos = buf[end:], 0


def package(purl):
    """pkg:npm/%40scope/name@1.2.3 -> ("npm", "@scope/name"); versions and qualifiers are dropped."""
    if not purl or not purl.startswith("pkg:"): return None
    body = purl[4:].split("?")[0].split("#")[0]
    eco, _, rest = body.partition("/")
    name = rest.rsplit("@", 1)[0] if "@" in rest else rest
    from urllib.parse import unquote
    return eco.lower(), unquote(name)


def summarise(apps, min_eco=None):
    min_eco = MIN_ECO if min_eco is None else min_eco
    repos, eco_repos = {}, Counter()
    pk_orgs, pk_repos = defaultdict(set), Counter()
    for a in apps:
        full = str(a.get("name", ""))
        if "/" not in full: continue
        owner = full.split("/", 1)[0].lower()
        seen = set()
        for c in a.get("components") or []:
            p = package(c.get("purl", ""))
            if p: seen.add(p)
        repos[full] = len(seen)
        for e in {p[0] for p in seen}: eco_repos[e] += 1
        for p in seen:
            pk_orgs[p].add(owner); pk_repos[p] += 1
    # The most shared libraries per ecosystem (with at least MIN_ECO repositories), so one large ecosystem's small
    # transitive helpers (npm's) don't crowd out every other language's building blocks.
    top = []
    for e, n in eco_repos.most_common():
        if n < min_eco: continue
        top += sorted((p for p in pk_orgs if p[0] == e), key=lambda p: (-len(pk_orgs[p]), -pk_repos[p], p))[:PER_ECO]
    # Building blocks published by government itself (GOV.UK and NHS design system packages, GOV.UK Notify clients,
    # departmental libraries) that more than one organisation runs: the reuse the catalogue exists to encourage.
    # A family of scoped npm packages (for example the 30-odd @govuk-react/* parts) counts once, as "@scope/*".
    fam = defaultdict(list)
    for p in pk_orgs:
        if len(pk_orgs[p]) >= 2 and GOV.search(p[1]):
            fam[(p[0], p[1].split("/")[0] + "/*") if p[0] == "npm" and p[1].startswith("@") else p].append(p)
    rows = []
    for (e, name), ps in fam.items():
        if len(ps) < FAMILY: ps, name = ps, (ps[0][1] if len(ps) == 1 else name)
        if len(ps) < FAMILY and len(ps) > 1:
            rows += [dict(eco=p[0], name=p[1], orgs=len(pk_orgs[p]), repos=pk_repos[p]) for p in ps]; continue
        orgs = set().union(*(pk_orgs[p] for p in ps))
        rows.append(dict(eco=e, name=name, orgs=len(orgs), repos=max(pk_repos[p] for p in ps), **({"packages": len(ps)} if len(ps) > 1 else {})))
    rows.sort(key=lambda r: (-r["orgs"], -r["repos"], r["name"]))
    return dict(repos=repos, ecosystems=dict(eco_repos.most_common()),
                government=rows[:GOV_MAX],
                shared=[dict(eco=p[0], name=p[1], orgs=len(pk_orgs[p]), repos=pk_repos[p]) for p in top],
                packages=len(pk_orgs), with_sbom=len(repos), with_components=sum(1 for n in repos.values() if n))


def self_test():
    bad = []
    sample = ('{"bomFormat":"CycloneDX","metadata":{"components":[]},"components":['
              '{"name":"OrgA/r1","components":[{"purl":"pkg:npm/express@4.18.2"},{"purl":"pkg:npm/%40govuk/frontend@5.0.0"}]},'
              '{"name":"OrgB/r2","components":[{"purl":"pkg:npm/express@5.0.0"},{"purl":"pkg:pypi/requests@2.31.0?x=1"}]},'
              '{"name":"OrgB/r3","components":[]},{"name":"no-owner","components":[{"purl":"pkg:npm/x@1"}]}]}')
    s = summarise(stream_apps(io.StringIO(sample), chunk=7), min_eco=1)
    if summarise(stream_apps(io.StringIO(sample), chunk=7))["shared"]: bad.append("an ecosystem below the minimum still lists shared libraries")
    if s["with_sbom"] != 3: bad.append("the streaming reader lost or invented a repository: %d" % s["with_sbom"])
    if s["shared"][0] != dict(eco="npm", name="express", orgs=2, repos=2): bad.append("express across two organisations is not the top shared library: %r" % s["shared"][0])
    if [g["name"] for g in s["government"]] != []: bad.append("a government package used by one organisation is listed as shared")
    s2 = summarise(stream_apps(io.StringIO(sample.replace("express@5.0.0", "govuk-frontend@5.0.0").replace("express@4.18.2", "govuk-frontend@4.0.0"))), min_eco=1)
    if [g["name"] for g in s2["government"]] != ["govuk-frontend"]: bad.append("govuk-frontend in two organisations is not listed as a shared government building block")
    if package("pkg:npm/%40govuk/frontend@5.0.0") != ("npm", "@govuk/frontend"): bad.append("scoped npm names are mangled")
    if s["repos"]["OrgB/r3"] != 0 or s["with_components"] != 2: bad.append("a repository with an empty SBOM is miscounted")
    if any("@" in x["name"].lstrip("@") or x["name"].endswith("2.31.0") for x in s["shared"]): bad.append("a version leaked into the summary")
    return bad


def main():
    if "--self-test" in sys.argv:
        bad = self_test()
        for b in bad: print("FAIL", b)
        print("sbom self-test:", "FAILED" if bad else "8 negative tests pass"); sys.exit(1 if bad else 0)
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    path = arg("--file")
    if not path:
        path = os.path.join(os.environ.get("TMPDIR", "/tmp"), "sbom-runtime.json.gz")
        req = urllib.request.Request(URL, headers={"User-Agent": "github-repos-asset-catalogue-refresh"})
        with urllib.request.urlopen(req, timeout=600) as r, open(path, "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b: break
                f.write(b)
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    with gzip.open(path, "rt", encoding="utf-8") as f:
        s = summarise(stream_apps(f))
    asof = json.load(open(os.path.join(H, "asof.json")))
    s = dict(meta=dict(source=URL, sha256=sha, read=dt.date.today().isoformat(), ref=asof["ref"], per_ecosystem=PER_ECO, min_repositories=MIN_ECO,
                       licence="MIT (X-Gov open-source repo scraper); the SBOMs come from GitHub's dependency graph",
                       note="Runtime, version-pinned dependencies only; dev, build and CI tooling and unresolved versions are left out by the source. Versions and vulnerabilities are not kept."), **s)
    out = arg("--out") or OUT
    with open(out, "w", encoding="utf-8") as f: json.dump(s, f, separators=(",", ":"), ensure_ascii=False, sort_keys=True); f.write("\n")
    print(f"sbom: {s['with_sbom']} repositories with an SBOM ({s['with_components']} list components), {s['packages']} distinct libraries; top shared: "
          + ", ".join(f"{x['name']} ({x['orgs']} orgs)" for x in s["shared"][:5]))


if __name__ == "__main__":
    main()

"""Record provenance for accounts the X-Gov scraper shows that GitHub's government registry now lists (D-REFRESH-06).

The catalogue's government layer is a stored copy of github/government.github.com taken on 8 October 2026. On
16 November the registry added about 180 UK accounts, so after the 30 November refresh they appear as
"X-Gov repo scraper only" with no recorded check (C-SEC-03). Their listing in the registry is the same evidence
the other 215 accounts rely on, so it is recorded here from the registry files themselves, never typed by hand.

Usage: python3 -I provenance_registry.py <governments.yml> <research.yml> <YYYY-MM-DD read>
       python3 -I provenance_registry.py --self-test
"""
import hashlib
import json
import os
import re
import sys

H = os.path.dirname(os.path.abspath(__file__))
PROV = os.path.join(H, "provenance.json")
SECTIONS = {"governments.yml": ("U.K. Central", "U.K. Councils"), "research.yml": ("U.K",)}


def uk_accounts(text, sections):
    """Account names listed under the given top-level sections of a registry YAML file, keyed in lower case."""
    out, sec = {}, None
    for line in text.splitlines():
        if re.match(r"^\S.*:\s*$", line):
            sec = line.rstrip()[:-1].strip()
            continue
        m = re.match(r"^\s*-\s*([A-Za-z0-9_.-]+)\s*$", line)
        if m and sec in sections:
            out[m.group(1).lower()] = sec
    return out


def add_entries(prov, need, listed, read):
    """Add a registry-listing basis for each needed account found in `listed`; return the accounts not found."""
    missing = []
    for a in need:
        where = listed.get(a.lower())
        if not where:
            missing.append(a)
            continue
        prov["accounts"][a] = dict(basis=f"Listed in GitHub's government registry (github/government.github.com, {where[0]}, section '{where[1]}'), read on {read}",
                                   confirmed=True, read=read, registry=True)
    return missing


def registry_problems(prov):
    """Every account recorded on a registry basis must be in the stored list of registry accounts."""
    names = {n.lower() for n in prov.get("registry", {}).get("accounts", [])}
    return sorted(a for a, v in prov["accounts"].items() if v.get("registry") and a.lower() not in names)


def self_test():
    y = "Taiwan:\n  - g0v\nU.K. Central:\n  - alphagov\n  - UKHomeOffice\nU.S. Federal:\n  - usds\n"
    got = uk_accounts(y, ("U.K. Central",))
    bad = []
    if set(got) != {"alphagov", "ukhomeoffice"}: bad.append(f"section parse: {sorted(got)}")
    p = dict(accounts={}, registry=dict(accounts=["alphagov"]))
    miss = add_entries(p, ["AlphaGov", "usds"], {k: ("governments.yml", v) for k, v in got.items()}, "2026-11-30")
    if miss != ["usds"]: bad.append(f"an account outside the UK sections was accepted: {miss}")
    p["accounts"]["ghost"] = dict(basis="x", confirmed=True, registry=True)
    if registry_problems(p) != ["ghost"]: bad.append("a registry basis for an account not in the stored list was not caught")
    return bad


def main():
    if "--self-test" in sys.argv:
        b = self_test()
        print("ok" if not b else b)
        return 1 if b else 0
    gov, res, read = sys.argv[1:4]
    listed, shas, names = {}, {}, []
    for path in (gov, res):
        base = os.path.basename(path)
        raw = open(path, "rb").read()
        shas[base] = hashlib.sha256(raw).hexdigest()
        found = uk_accounts(raw.decode("utf-8"), SECTIONS[base])
        for k, sec in found.items():
            listed.setdefault(k, (base, sec))
        names += [m.group(1) for m in re.finditer(r"(?m)^\s*-\s*([A-Za-z0-9_.-]+)\s*$", raw.decode("utf-8")) if m.group(1).lower() in found]
    need = json.loads(sys.stdin.read())
    prov = json.load(open(PROV))
    missing = add_entries(prov, need, listed, read)
    prov["registry"] = dict(source="https://github.com/github/government.github.com (gh-pages, _data/governments.yml and _data/research.yml)",
                            read=read, sha256=shas, accounts=sorted(set(names), key=str.lower))
    json.dump(prov, open(PROV, "w"), indent=1, ensure_ascii=False)
    print(f"recorded {len(need) - len(missing)} of {len(need)}; not in the registry: {missing}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())

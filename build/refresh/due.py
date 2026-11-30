"""Is the monthly data refresh due? (R93, D-LISTEN-01)

  python3 -I build/refresh/due.py [--today YYYY-MM-DD] [--out FILE] [--github-output FILE] [--offline]
  python3 -I build/refresh/due.py --self-test

Reads build/refresh/asof.json (the snapshot date) and sources/manifest.json (what the last refresh read). Unless
--offline, it also reads the size of the X-Gov scraper's file today (a HEAD request, nothing downloaded), so the
reminder can say whether the source has changed. Writes a short markdown note: how old the data is, what changed at
the source, and the steps. The refresh is due when the snapshot is more than 30 days old. Reads only; writes nothing
in the repository.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

H = os.path.dirname(os.path.abspath(__file__))
MAX_AGE = 30


def age(ref, today):
    return (today - dt.date.fromisoformat(ref)).days


def head_size(url):
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "github-repos-asset-catalogue-refresh-check"})
        with urllib.request.urlopen(req, timeout=60) as r:
            n = r.headers.get("Content-Length")
            return int(n) if n and n.isdigit() else None
    except Exception:
        return None


def note(asof, manifest, today, size_now):
    a = age(asof["ref"], today)
    due = a > MAX_AGE
    src = manifest.get("repos.json", {})
    if size_now is None: change = "The scraper's file could not be read just now, so this note can't say whether it has changed."
    elif size_now == src.get("bytes"): change = f"The scraper's file is the same size as on {src.get('read')} ({size_now:,} bytes): probably unchanged."
    else: change = f"The scraper's file has changed since {src.get('read')}: {src.get('bytes', 0):,} bytes then, {size_now:,} now."
    lines = [f"**The catalogue's data is {a} days old** (snapshot {asof['ref']}; the refresh is due after {MAX_AGE} days). {'The monthly refresh is due.' if due else 'Not due yet.'}", "",
             change, "", "Steps (about an hour of machine time, then a review):",
             "1. In `build/refresh/asof.json`, set `previous` to the current `ref` and `ref` to today's date.",
             "2. Set `GHRAC_INTERNAL` to a checkout of the private companion repository and run `sh build/refresh/run.sh`.",
             "3. Build both editions (`build/inv`), run the tests, review the diff and commit it on a branch; open a pull request.",
             "4. Close this issue when the pull request is merged.", "",
             "Steps 1 to 3 of `run.sh` (download, reconcile, measure activity) need no internal input and can be run ahead of time; their cache lets a stopped run carry on."]
    return due, "\n".join(lines) + "\n"


def self_test():
    bad = []
    A = {"ref": "2026-11-10"}; M = {"repos.json": {"read": "2026-11-10", "bytes": 100}}
    if note(A, M, dt.date(2026, 12, 11), 100)[0] is not True: bad.append("31 days old is not reported as due")
    if note(A, M, dt.date(2026, 12, 10), 100)[0] is not False: bad.append("30 days old is reported as due")
    if "changed" not in note(A, M, dt.date(2026, 12, 11), 120)[1]: bad.append("a changed source is not reported")
    if "could not be read" not in note(A, M, dt.date(2026, 12, 11), None)[1]: bad.append("an unreadable source is not reported")
    return bad


def main():
    if "--self-test" in sys.argv:
        bad = self_test()
        for b in bad: print("FAIL", b)
        print("due self-test:", "FAILED" if bad else "4 negative tests pass"); sys.exit(1 if bad else 0)
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    today = dt.date.fromisoformat(arg("--today")) if arg("--today") else dt.datetime.now(dt.timezone.utc).date()
    asof = json.load(open(os.path.join(H, "asof.json")))
    manifest = json.load(open(os.path.join(H, "sources", "manifest.json")))
    size_now = None if "--offline" in sys.argv else head_size(manifest.get("repos.json", {}).get("url", ""))
    due, text = note(asof, manifest, today, size_now)
    print(text)
    if arg("--out"): open(arg("--out"), "w").write(text)
    if arg("--github-output"): open(arg("--github-output"), "a").write(f"due={'yes' if due else 'no'}\n")


if __name__ == "__main__":
    main()

"""Is the monthly data refresh due? (R93, D-LISTEN-01)

  python3 -I build/refresh/due.py [--today YYYY-MM-DD] [--out FILE] [--github-output FILE] [--offline]
  python3 -I build/refresh/due.py --self-test

Reads build/refresh/asof.json (the snapshot date) and sources/manifest.json (what the last refresh read). Unless
--offline, it also reads the size of the X-Gov scraper's file today (a HEAD request, nothing downloaded), so the
reminder can say whether the source has changed. Writes a short markdown note: how old the data is, what changed at
the source, and the steps. The refresh is due when the snapshot is more than 30 days old, or when the check against
GitHub (build/dama/ghverify.json) is more than 30 days old: its limit in the weekly self-routines is 35 days, and
run.sh doesn't include it, so a refresh could otherwise leave it behind (D-REFRESH-06). Reads only; writes nothing
in the repository.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

H = os.path.dirname(os.path.abspath(__file__))
MAX_AGE = 30
GH_MAX_AGE = 30   # the self-routines flag the check against GitHub after 35 days; this leaves five days to run it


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


def note(asof, manifest, today, size_now, gh_read=None):
    a = age(asof["ref"], today)
    g = age(gh_read, today) if gh_read else None
    gh_due = g is None or g > GH_MAX_AGE
    due = a > MAX_AGE or gh_due
    src = manifest.get("repos.json", {})
    if size_now is None: change = "The scraper's file could not be read just now, so this note can't say whether it has changed."
    elif size_now == src.get("bytes"): change = f"The scraper's file is the same size as on {src.get('read')} ({size_now:,} bytes): probably unchanged."
    else: change = f"The scraper's file has changed since {src.get('read')}: {src.get('bytes', 0):,} bytes then, {size_now:,} now."
    gh_line = ("**The check against GitHub has no read date**, so it needs running." if g is None else
               f"**The check against GitHub was read {g} days ago** ({gh_read}; due after {GH_MAX_AGE} days, flagged as stale after 35). {'It needs running.' if gh_due else 'It can wait.'}")
    lines = [f"**The catalogue's data is {a} days old** (snapshot {asof['ref']}; the refresh is due after {MAX_AGE} days). {'The monthly refresh is due.' if due else 'Not due yet.'}", "",
             gh_line, "", change, "", "Steps (about an hour of machine time, then a review):",
             "1. In `build/refresh/asof.json`, set `previous` to the current `ref` and `ref` to today's date.",
             "2. Set `GHRAC_INTERNAL` to a checkout of the private companion repository and run `sh build/refresh/run.sh`.",
             "2b. Run the check against GitHub, which `run.sh` can't do because it needs a signed-in browser: `build/tools/ghcrawl_browser.js` in the browser console on github.com, save the result as `build/dama/gh_crawl.json`, then `python3 -I build/dama/ghverify.py`. Do it every month, even when only this step is due.",
             "3. Build both editions (`build/inv`), run the tests, review the diff and commit it on a branch; open a pull request.",
             "4. Close this issue when the pull request is merged.", "",
             "Steps 1 to 3 of `run.sh` (download, reconcile, measure activity) need no internal input and can be run ahead of time; their cache lets a stopped run carry on."]
    return due, "\n".join(lines) + "\n"


def self_test():
    bad = []
    A = {"ref": "2026-11-10"}; M = {"repos.json": {"read": "2026-11-10", "bytes": 100}}
    if note(A, M, dt.date(2026, 12, 11), 100, "2026-12-01")[0] is not True: bad.append("31 days old is not reported as due")
    if note(A, M, dt.date(2026, 12, 10), 100, "2026-12-01")[0] is not False: bad.append("30 days old is reported as due")
    if "changed" not in note(A, M, dt.date(2026, 12, 11), 120, "2026-12-01")[1]: bad.append("a changed source is not reported")
    if "could not be read" not in note(A, M, dt.date(2026, 12, 11), None, "2026-12-01")[1]: bad.append("an unreadable source is not reported")
    # D-REFRESH-06: on 2 December 2026 the data was 2 days old but the check against GitHub 31 days old, and nothing said so
    F = {"ref": "2026-11-30"}
    if note(F, M, dt.date(2026, 12, 2), 100, "2026-11-01")[0] is not True: bad.append("a check against GitHub 31 days old is not reported as due")
    if "2b." not in note(F, M, dt.date(2026, 12, 2), 100, "2026-11-01")[1]: bad.append("the steps leave out the check against GitHub")
    if note(F, M, dt.date(2026, 12, 2), 100, "2026-11-30")[0] is not False: bad.append("a fresh check against GitHub and fresh data are reported as due")
    if note(F, M, dt.date(2026, 12, 2), 100, None)[0] is not True: bad.append("a missing check against GitHub is not reported as due")
    return bad


def main():
    if "--self-test" in sys.argv:
        bad = self_test()
        for b in bad: print("FAIL", b)
        print("due self-test:", "FAILED" if bad else "8 negative tests pass"); sys.exit(1 if bad else 0)
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    today = dt.date.fromisoformat(arg("--today")) if arg("--today") else dt.datetime.now(dt.timezone.utc).date()
    asof = json.load(open(os.path.join(H, "asof.json")))
    manifest = json.load(open(os.path.join(H, "sources", "manifest.json")))
    size_now = None if "--offline" in sys.argv else head_size(manifest.get("repos.json", {}).get("url", ""))
    try: gh_read = json.load(open(os.path.join(os.path.dirname(H), "dama", "ghverify.json")))["read"]
    except (OSError, KeyError, ValueError): gh_read = None
    due, text = note(asof, manifest, today, size_now, gh_read)
    print(text)
    if arg("--out"): open(arg("--out"), "w").write(text)
    if arg("--github-output"): open(arg("--github-output"), "a").write(f"due={'yes' if due else 'no'}\n")


if __name__ == "__main__":
    main()

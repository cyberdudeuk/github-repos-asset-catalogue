## What this changes and why

## Checks

- [ ] The root cause is stated, for a fix
- [ ] A check fails without this change and passes with it (and has a negative test)
- [ ] The build passes: `GHRAC_PUBLIC=1 python3 -I build/inv/build_v71.py`
- [ ] `python3 -I build/scan_sensitive.py --sources` finds nothing
- [ ] `dist/index.html` and `docs/` were regenerated. Adding or removing any file changes the count the page records, so C-DIST-05 fails until `dist/` is rebuilt
- [ ] No generated file was edited by hand (`docs/defects.md`, `docs/requirements.md` and the estate score README are rewritten from their sources)
- [ ] No personal names, email addresses, internal or private repository names, or message text from Slack or other private channels

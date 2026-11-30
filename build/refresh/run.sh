#!/bin/sh
# The whole data refresh, in order (R75; defect V717-1: the October refresh could not be repeated because these steps
# were never written down). Set the new date in build/refresh/asof.json first ("ref", with "previous" set to the old ref),
# and GHRAC_INTERNAL to a checkout of the private companion repository.
#
# Network steps read public sources only and never write to them. A person reviews the diff and commits it.
set -eu
cd "$(dirname "$0")/../.."
: "${GHRAC_INTERNAL:?set GHRAC_INTERNAL to the internal companion checkout}"
CACHE="${GHRAC_CACHE:-${TMPDIR:-/tmp}/ghrac-refresh}"
mkdir -p "$CACHE"
# GHRAC_FROM=4 carries on from step 4 when steps 1 to 3 (no internal input needed) were already run and committed for
# this ref date, for example by an assistant on a branch (D-LISTEN-01: the slow public steps no longer wait for the owner).
FROM="${GHRAC_FROM:-1}"
python3 -I build/inv/analyse.py                                   # the bot rule's self-test
if [ "$FROM" -le 3 ]; then
  [ "$FROM" -le 1 ] && python3 -I build/refresh/fetch.py          # 1 scraper file and body mapping, with SHA-256
  [ "$FROM" -le 2 ] && python3 -I build/refresh/reconcile.py      # 2 repositories the scraper dropped: still public, or gone
  python3 -I build/refresh/probe.py --cache "$CACHE/probe"        # 3 human activity with git, for every repository pushed in 12 months
else
  python3 -I -c "import json,sys; a=json.load(open('build/refresh/asof.json'))['ref']; m=json.load(open('build/refresh/sources/manifest.json'))['repos.json']['read']; sys.exit(0 if a == m else 'GHRAC_FROM=4 but steps 1 to 3 were run for ' + m + ', not ' + a)"
fi
python3 -I build/refresh/fetch.py                                 # 1 scraper file and body mapping, with SHA-256
python3 -I build/refresh/reconcile.py                             # 2 repositories the scraper dropped: still public, or gone
python3 -I build/refresh/probe.py --cache "$CACHE/probe"          # 3 human activity with git, for every repository pushed in 12 months
python3 -I build/refresh/sbom.py                                  # 3b what the code is built on: the scraper's runtime SBOM, summarised (R94)
python3 -I build/refresh/readmes.py --cache "$CACHE/readme"       # 4 READMEs, kept in the cache only
git checkout -- build/xgov/xgov.json                              # 5 the previous snapshot's government layer ...
python3 -I build/refresh/apply.py                                 #   ... brought to the new date
(cd build/catalogue && python3 -I build_catalogue.py)             # 6 one record per repository
python3 -I build/dama/pii.py --apply                              # 7 personal names quoted in descriptions removed (R54)
python3 -I build/dama/tool_repos.py --cache "$CACHE/readme"       # 8 tools named in repositories
python3 -I build/procure/collect.py fts --cache "$CACHE/procure"  # 9 tender and contract notices
python3 -I build/procure/collect.py cf --cache "$CACHE/procure"
python3 -I build/procure/gcloud.py                                #   G-Cloud service listings
python3 -I build/dama/guidance_check.py                           # 10 every guidance address answers
python3 -I build/dama/dmbok.py                                    # 11 the DAMA activity model
python3 -I build/dama/tooling.py                                  # 12 tools joined to activities, repositories, notices, listings and case studies
python3 -I build/dama/pii.py --apply                              #   and the new evidence checked for personal names
echo "Refresh done. Build both editions (build/inv), run the tests, review the diff and commit."

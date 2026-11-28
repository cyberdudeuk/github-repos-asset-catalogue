#!/bin/sh
# Write the repository settings tools/conformance.py needs, as JSON, using the GitHub CLI (signed in).
# Usage: sh tools/conformance_meta.sh OWNER/REPO > meta.json
# Reads only. A setting the API will not show is left out, so the checker reports it as MANUAL.
set -eu
R="$1"
gh api "repos/$R" --jq '{full_name, visibility, default_branch, has_pages, has_issues}' > /tmp/cm_repo.json
B=$(jq -r .default_branch /tmp/cm_repo.json)
# Protected if a branch protection rule or an active ruleset covers the default branch.
P=null
if gh api "repos/$R/branches/$B" --jq .protected > /tmp/cm_prot 2>/dev/null; then P=$(cat /tmp/cm_prot); fi
if [ "$P" != "true" ] && gh api "repos/$R/rules/branches/$B" --jq 'length > 0' > /tmp/cm_rules 2>/dev/null; then
  [ "$(cat /tmp/cm_rules)" = "true" ] && P=true
fi
V=null
if gh api "repos/$R/private-vulnerability-reporting" --jq .enabled > /tmp/cm_pvr 2>/dev/null; then V=$(cat /tmp/cm_pvr); fi
D=null
if gh api "repos/$R/actions/permissions/workflow" --jq .default_workflow_permissions > /tmp/cm_default 2>/dev/null; then D=$(cat /tmp/cm_default); fi
PAGE=""
if [ "$(jq -r .has_pages /tmp/cm_repo.json)" = "true" ] && gh api "repos/$R/pages" --jq .html_url > /tmp/cm_pages 2>/dev/null; then PAGE=$(cat /tmp/cm_pages); fi
SECURITY_URL=""
SECURITY_SHA=""
VERIFIED=false
if [ -n "$PAGE" ] && command -v curl >/dev/null 2>&1; then
  BASE=\${PAGE%/}
  for SUFFIX in /.well-known/security.txt /security.txt; do
    if curl --fail --silent --show-error --location --max-time 10 "$BASE$SUFFIX" -o /tmp/cm_security 2>/dev/null; then
      if grep -Eiq 'https?://(vdp\.cabinetoffice\.gov\.uk|www\.gov\.uk/help/report-vulnerability|gov\.uk/help/report-vulnerability)(/|[[:space:]]|$)' /tmp/cm_security; then
        VERIFIED=true
        SECURITY_URL="$BASE$SUFFIX"
        SECURITY_SHA=$(sha256sum /tmp/cm_security | cut -d ' ' -f1)
        break
      fi
    fi
  done
fi
gh api "repos/$R/commits?per_page=30&sha=$B" --jq '[.[].commit.message | split("\n")[0]]' > /tmp/cm_commits.json
jq --argjson p "$P" --argjson v "$V" --argjson d "$D" --argjson security_verified "$VERIFIED" --arg security_url "$SECURITY_URL" --arg security_sha "$SECURITY_SHA" --arg pages_url "$PAGE" --slurpfile c /tmp/cm_commits.json '. + {branch_protected: $p, private_vulnerability_reporting: $v, default_workflow_permissions: $d, pages_url: $pages_url, security_txt_url_verified: $security_verified, security_txt_url: $security_url, security_txt_sha256: $security_sha, commit_summaries: $c[0]}' /tmp/cm_repo.json

#!/usr/bin/env bash
# Downloads the artifacts of THIS run (mutation-baseline, mutation-shard-*, mutation-retry-*) through the REST API with the job's own token
# (permission `actions: read`), without a third-party action. usage: fetch_artifacts.sh <out-dir>
# Needs GITHUB_TOKEN, GITHUB_API_URL, GITHUB_REPOSITORY, GITHUB_RUN_ID. UNVERIFIED on GitHub until the first run (curl drops the token on the redirect to the blob store).
set -euo pipefail
out="${1:?out-dir}"; mkdir -p "$out"
curl -fsSL -H "Authorization: Bearer $GITHUB_TOKEN" -H "Accept: application/vnd.github+json" \
  "$GITHUB_API_URL/repos/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID/artifacts?per_page=100" > "$out/artifacts.json"
python3 -I - "$out" > "$out/list.txt" <<'PY'
import json, sys
d = json.load(open(sys.argv[1] + "/artifacts.json"))
for a in d["artifacts"]:
    if a["name"].startswith(("mutation-shard-", "mutation-retry-", "mutation-baseline")) and not a.get("expired"):
        print(a["name"], a["archive_download_url"])
PY
while read -r name url; do
  mkdir -p "$out/$name"
  curl -fsSL -H "Authorization: Bearer $GITHUB_TOKEN" -o "$out/$name.zip" "$url"
  unzip -q -o "$out/$name.zip" -d "$out/$name"
  rm -f "$out/$name.zip"
done < "$out/list.txt"
echo "fetched $(wc -l < "$out/list.txt") artifacts" >&2

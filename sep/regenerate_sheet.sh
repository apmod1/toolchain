#!/usr/bin/env bash
# Regenerate the ck-test signature sheet for one revision and re-inject it into the ck-test workspace.
# usage: regenerate_sheet.sh <full-40-hex-SHA>
# Stops at the first failure. Does not commit anything; it prints the git status at the end.
set -euo pipefail
REV="${1:-}"
[[ "$REV" =~ ^[0-9a-f]{40}$ ]] || { echo "usage: $0 <full 40-hex commit SHA>" >&2; exit 2; }
SEP="$(cd "$(dirname "$0")" && pwd)"
GIT_DIR="${SEP_GIT_DIR:-$HOME/CipherKey1/.git}"
WORK="$(mktemp -d "$HOME/claude-salvage/sheet-regen.XXXX")"
trap 'rm -rf "$WORK"' EXIT

echo "1. generate the sheet for $REV"
# the header date comes from the commit, not the wall clock, so the same SHA always gives the same bytes
COMMIT_DATE="$(git --git-dir "$GIT_DIR" log -1 --format=%cs "$REV")"
python3 -I "$SEP/sigsheet/gen_signatures.py" --rev "$REV" --git-dir "$GIT_DIR" --date "$COMMIT_DATE" --out "$WORK/SIGNATURES.md" | tail -1

echo "2. self-check"
python3 -I "$SEP/sigsheet/gen_signatures.py" --selfcheck --out "$WORK/SIGNATURES.md" | tail -1

echo "3. leak-check against the forbidden list for the same revision"
python3 -I "$SEP/leakcheck/gen_forbidden.py" --rev "$REV" --git-dir "$GIT_DIR" --out "$WORK/forbidden.json" > /dev/null
python3 -I "$SEP/leakcheck/leakcheck.py" --forbidden "$WORK/forbidden.json" "$WORK/SIGNATURES.md" | tail -1
# leakcheck exits 1 on any hit; with set -e the script stops here

echo "4. re-inject into the ck-test workspace (rebuilds it from the revision, --force)"
cp "$WORK/SIGNATURES.md" "$HOME/claude-salvage/sheet-inject-$REV.md"
python3 -I "$SEP/sb_ws.py" build ck-test --rev "$REV" --inject "$HOME/claude-salvage/sheet-inject-$REV.md=SIGNATURES.md" --force | tail -1
chmod 444 "$HOME/agent-ws/ck-test/SIGNATURES.md"

echo "5. storage check"
# informational: verify_storage also reports unrelated marker-scan hits, so its exit status is not used here
(cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -I "$SEP/verify_storage.py" 2>&1 | sed -n 3,5p) || true

echo "6. git status (nothing is committed by this script; commit the manifest yourself if it changed)"
git -C "$SEP/.." status --short sep/manifests/ck-test.json

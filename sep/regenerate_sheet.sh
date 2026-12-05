#!/usr/bin/env bash
# Regenerate the signature sheet for one revision and re-inject it into the ck-test and ck-spec workspaces.
# usage: regenerate_sheet.sh <full-40-hex-SHA>
# Stops at the first failure. Does not commit anything; it prints the git status at the end.
set -euo pipefail
REV="${1:-}"
[[ "$REV" =~ ^[0-9a-f]{40}$ ]] || { echo "usage: $0 <full 40-hex commit SHA>" >&2; exit 2; }
SEP="$(cd "$(dirname "$0")" && pwd)"
GIT_DIR="${SEP_GIT_DIR:-$HOME/CipherKey1/.git}"
WORK="$(mktemp -d /tmp/sheet-regen.XXXX)"   # temporary only; nothing here is kept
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
python3 -I "$SEP/sb_ws.py" build ck-test --rev "$REV" --inject "$WORK/SIGNATURES.md=SIGNATURES.md" --force | tail -1
chmod 444 "$HOME/agent-ws/ck-test/SIGNATURES.md"

echo "4b. re-inject the same public sheet into the ck-spec workspace (its rules cite it; it can read it and cannot write it)"
python3 -I "$SEP/sb_ws.py" build ck-spec --rev "$REV" --inject "$WORK/SIGNATURES.md=SIGNATURES.md" --force | tail -1
chmod 444 "$HOME/agent-ws/ck-spec/SIGNATURES.md"

echo "5. storage check"
PYTHONDONTWRITEBYTECODE=1 python3 -I "$SEP/verify_storage.py" || { echo "storage check FAILED (see above); nothing committed" >&2; exit 1; }

echo "6. git status (nothing is committed by this script; commit the manifest yourself if it changed)"
git -C "$SEP/.." status --short sep/manifests/ck-test.json

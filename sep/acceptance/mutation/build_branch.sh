#!/usr/bin/env bash
# Assembles the throw-away branch ci/mutation-h12 in a LOCAL worktree. It NEVER pushes: the last thing it prints is the push command, and a push needs the
# owner's word (a push starts the run at once and publishes every local main commit as history of the branch).
#
# usage: build_branch.sh --repo ~/toolchain --list /path/to/MUTANTS.json --checked-sha256 <sha256 of that exact list> [--worktree DIR] [--branch ci/mutation-h12]
#
# What it refuses (each is a stop; the first group of checks runs before anything is created; the worktree and branch are created after them, and an EXIT trap
# removes both again if any later step fails):
#   - a dirty repo (the driver and workflow must be COMMITTED first, so that FROZEN.txt hashes what the branch really holds)
#   - the repo is not on `main`
#   - the branch already exists locally or on origin (a second push to it would mix run attempts)
#   - the list's sha256 is not the one given: --checked-sha256 is the owner-visible statement "the independent anchor_check.py (levels required) and the runner's
#     `check` both passed on exactly these bytes"; this script does not repeat the 30-minute Groovy compiles
#   - the list is not valid: unique ids, a level (report|files|driver) on every mutant, all critical areas present, the runner can load it
# What it does: worktree + branch from HEAD; the list into sep/acceptance/mutation/; the workflow copy into .github/workflows/; FROZEN.txt from h12_freeze.py;
# the SAME verification loop the workflow's first job runs; a secrets scan of the branch diff; one commit (no trailers). Then it prints what is public if pushed.
set -euo pipefail

repo=""; list=""; want_sha=""; wt=""; branch="ci/mutation-h12"
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) repo="$2"; shift 2 ;;
    --list) list="$2"; shift 2 ;;
    --checked-sha256) want_sha="$2"; shift 2 ;;
    --worktree) wt="$2"; shift 2 ;;
    --branch) branch="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; sed -n 2,4p "$0" >&2; exit 2 ;;
  esac
done
[ -n "$repo" ] && [ -n "$list" ] && [ -n "$want_sha" ] || { sed -n 2,4p "$0" >&2; exit 2; }
repo="$(cd "$repo" && pwd)"; list="$(cd "$(dirname "$list")" && pwd)/$(basename "$list")"
[ -n "$wt" ] || wt="$HOME/ck-h10-ci/c7"
die() { echo "STOP: $*" >&2; exit 1; }

# ---- checks, nothing is changed yet ----
cd "$repo"
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || die "the repo is not on main"
[ -z "$(git status --porcelain)" ] || die "the repo has uncommitted changes: commit the driver, the workflow and the scripts first (FROZEN.txt must hash committed files)"
git show-ref --verify --quiet "refs/heads/$branch" && die "branch $branch already exists locally"
if remote="$(git ls-remote --heads origin "$branch" 2>&1)"; then
  [ -z "$remote" ] || die "branch $branch already exists on origin: pushing to it again would mix run attempts"
else
  die "cannot ask origin whether $branch exists ($remote)"
fi
[ ! -e "$wt" ] || die "the worktree folder $wt already exists"
got_sha="$(sha256sum "$list" | cut -d' ' -f1)"
[ "$got_sha" = "$want_sha" ] || die "the list's sha256 is $got_sha, not the checked $want_sha: the independent checks were not made on these bytes"
python3 -I - "$list" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
assert isinstance(m, list) and m, "the list must be a non-empty JSON list"
ids = [x["id"] for x in m]; assert len(set(ids)) == len(ids), "duplicate mutant ids"
bad = [x["id"] for x in m if x.get("level") not in ("report", "files", "driver")]; assert not bad, "mutants without a valid level: %s" % bad[:5]
empty = [x["id"] for x in m if not x.get("edits")]; assert not empty, "mutants with no edits (they would change nothing): %s" % empty[:5]
print("list ok: %d mutants, levels %s" % (len(m), {l: sum(1 for x in m if x["level"] == l) for l in ("report", "files", "driver")}))
PY

# ---- assemble ----
git worktree add -b "$branch" "$wt" HEAD >/dev/null
done_ok=0
cleanup() {      # any failure after this point removes the local worktree and branch (never pushed), so a retry is not blocked by a leftover
  if [ "$done_ok" != 1 ]; then
    cd "$repo" || true
    git worktree remove --force "$wt" 2>/dev/null || true
    git branch -D "$branch" >/dev/null 2>&1 || true
    git worktree prune
    echo "assembly failed: the local worktree $wt and the local branch $branch were removed (nothing was pushed)" >&2
  fi
}
trap cleanup EXIT
cd "$wt"
cp "$list" sep/acceptance/mutation/MUTANTS.json
mkdir -p .github/workflows
cp sep/acceptance/mutation/mutation-h12.yml .github/workflows/mutation-h12.yml
# the runner must load the list, and every critical area must have a mutant (an area with none can never meet the bar)
CK_ROOT="$wt" python3 -I - <<'PY'
import os, sys
sys.path.insert(0, os.path.join(os.environ["CK_ROOT"], "sep/acceptance/mutation"))
import h12_ci
have = {m["area"] for m in h12_ci.RAW}
missing = [a for a in h12_ci.AREAS if a not in have]
assert not missing, "critical areas with no mutant: %s" % missing
print("runner loads the list: %d mutants, all %d critical areas present" % (len(h12_ci.RAW), len(h12_ci.AREAS)))
PY
CK_ROOT="$wt" python3 -I sep/acceptance/mutation/h12_ci.py plan 16 | sed -n 1,2p | cut -c1-80    # sed reads all input (a `head` that exits early could kill the pipeline under pipefail)
# FROZEN.txt AFTER every file it hashes is final
python3 -I sep/acceptance/mutation/h12_freeze.py "$wt" > sep/acceptance/mutation/FROZEN.txt
! grep -q FILL_ME_IN sep/acceptance/mutation/FROZEN.txt || die "FROZEN.txt contains FILL_ME_IN"

# ---- the workflow's own verification loop (same code as its first job), run on the working tree: the sha256 lines must match the files, the blob lines HEAD ----
f=sep/acceptance/mutation/FROZEN.txt; n=0
while read -r a b c; do
  case "$a" in ""|"#"*) continue ;; esac
  n=$((n+1))
  if [ "$a" = "blob" ]; then
    got="$(git rev-parse "HEAD:$b")"; [ "$got" = "$c" ] || die "blob $b: $got differs from FROZEN.txt $c"
  else
    echo "$a  $b" | sha256sum -c - >/dev/null || die "sha256 mismatch for $b"
  fi
done < "$f"
[ "$n" -ge 6 ] || die "FROZEN.txt has only $n entries"
echo "frozen entries verified: $n"

# ---- secrets scan of everything the branch adds ----
git add sep/acceptance/mutation/MUTANTS.json sep/acceptance/mutation/FROZEN.txt .github/workflows/mutation-h12.yml
if git diff --cached | grep -E -n 'ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-ant-[A-Za-z0-9_-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY|simplelogin\.com|CLAUDE_CODE_OAUTH' ; then
  die "the secrets scan found something (lines above): nothing was committed"
fi
echo "secrets scan: clean"

# ---- one commit, no trailers (owner rule) ----
git -c user.name="apmod1" -c user.email="87587380+apmod1@users.noreply.github.com" commit -q -m "ci/mutation-h12: the H12 mutation run (the designer's list, the workflow copy, FROZEN.txt); throw-away branch, never merge, no pull request"
echo "committed $(git rev-parse --short HEAD) on $branch in $wt"
done_ok=1

# ---- what a push would publish (the script does NOT push) ----
cd "$repo"
n_pub="$(git rev-list --count origin/main..main)"
echo
echo "NOT PUSHED. A push of $branch starts the run at once and publishes $n_pub local main commit(s) as history of the branch:"
git log --oneline origin/main..main | head -30
echo
echo "push (only on the owner's word):  git -C $wt push origin $branch"

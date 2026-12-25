#!/bin/bash
# Recreate the plan's three-way-merge assurance for the H12 port AFTER the fact. Read-only towards the repos:
# every file comes out through `git show` into $W; nothing in ~/toolchain or ~/ck-h10-ci is written.
# Usage: recreate.sh [workdir]   (default: ./mergecheck). Needs the helpers hunkcheck.py and astcmp.py next to this script.
set -euo pipefail
R=~/toolchain; H="$(cd "$(dirname "$0")" && pwd)"; W="${1:-$PWD/mergecheck}"; mkdir -p "$W"; cd "$R"
MAIN=102eb4d BR=1d9f19f PORT=HEAD R3=6e5df1d R3B=b7a06a7
GB=$(git merge-base $BR $MAIN)                                    # 9543e08: the COMMIT merge base
for f in ck_run.py handoff.py; do
  git show $GB:sep/runner/$f   > "$W/gbase.$f"; git show $R3:sep/runner/$f > "$W/r3.$f"
  git show $MAIN:sep/runner/$f > "$W/main.$f";  git show $BR:sep/runner/$f > "$W/br.$f"
  git show $PORT:sep/runner/$f > "$W/port.$f"
done
G=sep/ckrunner/ck-structured-failures.init.gradle
git show $BR:$G > "$W/br.listener.gradle"; git show $PORT:$G > "$W/port.listener.gradle"
cd "$W"; sha256sum * > SHA256SUMS
# 0. why the file-level base is 6e5df1d and not the commit merge base: the round-3 runner was committed on BOTH lines
for c in $R3 $R3B 2ce8fc6; do printf "%s ck_run.py %s\n" $c "$(git -C $R show $c:sep/runner/ck_run.py | sha256sum | cut -c1-16)"; done
# 1. the merge, both bases (the commit base is expected to give 4 conflicts, the round-3 base 0)
git merge-file -p main.ck_run.py gbase.ck_run.py br.ck_run.py > M_gbase.ck_run.py || echo "commit base: $? conflict(s)"
git merge-file -p main.ck_run.py r3.ck_run.py br.ck_run.py > M.ck_run.py && echo "round-3 base: clean"
for a in myers patience histogram minimal; do git merge-file -p --diff-algorithm=$a main.ck_run.py r3.ck_run.py br.ck_run.py | sha256sum | cut -c1-16; done
diff3 -m main.ck_run.py r3.ck_run.py br.ck_run.py | sha256sum | cut -c1-16
python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1]).read()); print("M parses")' M.ck_run.py
# 2. the plan's property, on the merge result: against main only H12 hunks, against the branch only O1 hunks
diff -u main.ck_run.py M.ck_run.py > M_vs_main.diff || true; diff -u br.ck_run.py M.ck_run.py > M_vs_branch.diff || true
diff -u r3.ck_run.py main.ck_run.py > O1_side.diff || true;  diff -u r3.ck_run.py br.ck_run.py > H12_side.diff || true
# 3. the residue: every way the committed port differs from the mechanical merge (each hunk must map to a ruling)
diff -U2 M.ck_run.py port.ck_run.py > RESIDUE.diff || true; grep -c '^@@' RESIDUE.diff
python3 -I "$H/astcmp.py" M.ck_run.py port.ck_run.py | tee RESIDUE_ast.txt      # moves and docstring-only edits drop out here
# 4. both directions, per hunk: is every O1 hunk and every H12 hunk still in the port?
python3 -I "$H/hunkcheck.py" r3.ck_run.py main.ck_run.py port.ck_run.py | tee O1_in_port.txt    # expect STRICT for all 7
python3 -I "$H/hunkcheck.py" r3.ck_run.py br.ck_run.py   port.ck_run.py | tee H12_in_port.txt   # every non-STRICT row must fall in a RESIDUE item
python3 -I "$H/astcmp.py" main.ck_run.py port.ck_run.py | tee main_vs_port_ast.txt   # O1 definitions must not be CHANGED
# 5. handoff.py: main never changed it since the base, so the merge is the branch file
git merge-file -p main.handoff.py r3.handoff.py br.handoff.py | cmp - port.handoff.py && echo "handoff: port == merge == branch"
# 6. listener: two-way only (no main-side history): full diff, code-only diff, caveats lost from comments
git diff --no-index --histogram -U0 br.listener.gradle port.listener.gradle > listener.diff || true
for x in br port; do sed -E 's@^[[:space:]]*//.*$@@; s@[[:space:]]+//[^"'"'"']*$@@' $x.listener.gradle | grep -v '^[[:space:]]*$' > $x.listener.code; done
git diff --no-index --histogram -w -U0 br.listener.code port.listener.code > listener_code.diff || true
python3 -I -c '
b=[l.strip() for l in open("br.listener.gradle") if l.strip()]; p=set(l.strip() for l in open("port.listener.gradle"))
m=[l for l in b if l not in p]; print(len(m), "branch lines not in the port"); [print("   ", l[:160]) for l in m]' > listener_lost_lines.txt

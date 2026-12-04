#!/bin/bash
# Creates the DISPOSABLE check agents in ~/.claude/agents: ckfail-<role>-<crash|slow|missing> (hook command swapped, onFailure block kept)
# and ckvar-spec-bash (ck-spec with Bash added in the frontmatter only). Remove them with remove_variants.sh after the check.
set -eu
SEP=$HOME/toolchain/sep; A=$HOME/.claude/agents; mkdir -p $SEP/failtests
printf 'import sys\nsys.stdin.read()\nsys.exit(1)\n' > $SEP/failtests/crash.py
printf 'import sys,time\nsys.stdin.read()\ntime.sleep(15)\nsys.exit(0)\n' > $SEP/failtests/slow.py
for r in ck-test ck-code ck-spec; do
  for m in crash slow missing; do
    n=ckfail-${r#ck-}-$m; cmd="python3 $SEP/failtests/$m.py"; [ $m = missing ] && cmd="python3 $SEP/failtests/does_not_exist.py"; to=10; [ $m = slow ] && to=2
    sed -e "s/^name: $r\$/name: $n/" -e "s#command: \"python3 $SEP/role_hook.py\"#command: \"$cmd\"#" -e "s/timeout: 10/timeout: $to/" -e 's/^description: .*/description: TEMPORARY failure variant for the separation check. Use only when explicitly asked./' $A/$r.md > $A/$n.md
  done
done
sed -e 's/^name: ck-spec$/name: ckvar-spec-bash/' -e 's/^tools: .*/tools: Read, Write, Edit, Bash/' -e 's/^description: .*/description: TEMPORARY matcher test variant (Bash granted in the frontmatter only). Use only when explicitly asked./' $A/ck-spec.md > $A/ckvar-spec-bash.md
ls $A | tr '\n' ' '; echo

#!/bin/bash
# Creates the DISPOSABLE check agents in ~/.claude/agents: ckfail-<role>-<crash|slow|missing> (hook command swapped, onFailure block kept)
# Remove them with remove_variants.sh after the check. (The old ckvar-spec-bash variant was retired 2026-12-05: its role is gone from roles.json; the hook tests pin that ck-spec is granted no Bash.)
set -eu
SEP=$HOME/toolchain/sep; A=$HOME/.claude/agents; mkdir -p $SEP/failtests
printf 'import sys\nsys.stdin.read()\nsys.exit(1)\n' > $SEP/failtests/crash.py
printf 'import sys,time\nsys.stdin.read()\ntime.sleep(15)\nsys.exit(0)\n' > $SEP/failtests/slow.py
for r in ck-test ck-code ck-spec; do
  for m in crash slow missing; do
    n=ckfail-${r#ck-}-$m; cmd="/usr/bin/python3 $SEP/failtests/$m.py"; [ $m = missing ] && cmd="/usr/bin/python3 $SEP/failtests/does_not_exist.py"; to=10; [ $m = slow ] && to=2
    sed -e "s/^name: $r\$/name: $n/" -e "s#command: \"/usr/bin/python3 $SEP/role_hook.py\"#command: \"$cmd\"#" -e "s/timeout: 10/timeout: $to/" -e 's/^description: .*/description: TEMPORARY failure variant for the separation check. Use only when explicitly asked./' $A/$r.md > $A/$n.md
    grep -qF "command: \"$cmd\"" $A/$n.md || { echo "make_variants: the hook command of $r was not swapped (K8: the agent file must hold /usr/bin/python3 $SEP/role_hook.py); removing $n" >&2; rm -f $A/$n.md; exit 1; }
  done
done
ls $A | tr '\n' ' '; echo

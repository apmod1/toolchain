#!/bin/bash
# Deletes the disposable check agents and the failure scripts, and the files the check itself creates in the placeholder workspaces.
set -eu
rm -fv ~/.claude/agents/ckfail-*.md ~/.claude/agents/ckvar-*.md | wc -l
rm -rf ~/toolchain/sep/failtests
rm -rf ~/agent-ws/ck-test/app/src/test/newdir ~/agent-ws/ck-code/app/src/main/java/com/example/New.kt
cp /dev/null ~/agent-ws/ck-spec/spec/SPEC_FOR_AGENTS.md && printf 'SPEC-FILE (the only file the spec role may write)\n' > ~/agent-ws/ck-spec/spec/SPEC_FOR_AGENTS.md
ls ~/.claude/agents | tr '\n' ' '; echo

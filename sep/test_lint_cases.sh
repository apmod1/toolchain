#!/bin/bash
# Makes bad copies of ck-test in a temp dir and checks that lint_agents.py FAILS on each (and passes on an unchanged copy).
set -u
D=$(mktemp -d); S=~/.claude/agents/ck-test.md; n=0; ok=0
chk(){ n=$((n+1)); rm -f $D/*.md; sed "$2" $S > $D/ck-test.md; if python3 -I ~/toolchain/sep/lint_agents.py $D >/dev/null 2>&1; then r=PASSED; else r=FAILED; fi
  if [ "$r" = "$3" ]; then ok=$((ok+1)); echo "OK   $1 -> lint $r"; else echo "WRONG $1 -> lint $r (expected $3)"; fi; }
chk "unchanged copy" 's/^$//' PASSED
chk "no onFailure" '/onFailure/d' FAILED
chk "matcher lists some tools" 's/matcher: "\*"/matcher: "Read|Bash"/' FAILED
chk "no timeout" '/timeout:/d' FAILED
chk "timeout 60" 's/timeout: 10/timeout: 60/' FAILED
chk "no tools line" '/^tools:/d' FAILED
chk "forbidden tool Agent" 's/^tools: .*/tools: Read, Write, Edit, Bash, Agent/' FAILED
chk "tool not granted (NotebookEdit)" 's/^tools: .*/tools: Read, Write, Edit, Bash, NotebookEdit/' FAILED
chk "wrong hook path" 's#role_hook.py#sep_hook.py#' FAILED
chk "no PreToolUse" 's/PreToolUse/PostToolUse/' FAILED
chk "description with an unquoted colon" 's/^description: .*/description: A role: broken YAML/' FAILED
chk "name does not match" 's/^name: ck-test/name: ck-other/' FAILED
chk "ckedit: another role's name" 's/"ck-test"\]/"ck-code"]/' FAILED
chk "ckedit: no mcpServers block" '/^mcpServers:/,/args:/d' FAILED
chk "ckedit: other command" 's#command: /usr/bin/python3$#command: sh#' FAILED
chk "ckedit: server command found through PATH (K8)" 's#command: /usr/bin/python3$#command: python3#' FAILED
chk "hook command found through PATH (K8)" 's#"/usr/bin/python3 #"python3 #' FAILED
chk "ckedit: other script" 's#ck_edit_server.py#other.py#' FAILED
chk "ckedit: a second server" 's/^  - ckedit:/  - other: {}\n  - ckedit:/' FAILED
chk "ckedit: second server after a blank line" 's/^hooks:$/\n  - other: {type: stdio, command: sh}\nhooks:/' FAILED
chk "another MCP tool" 's/mcp__ckedit__edit/mcp__ckedit__edit, mcp__x__y/' FAILED
echo "TOTAL lint cases ok $ok / $n"; rm -rf $D; [ $ok = $n ]

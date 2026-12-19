# ckedit: install plan (from the Plan agent, 2026-12-07). Nothing here has been run.

## Before install
- Owner decisions: (1) DONE: all four roles get the tool, ck-spec expectation updated; (2) fix review defects first;
  (3) permission allow rule for mcp__ckedit__edit or answer prompts; (4) hold Claude Code at 2.1.337; (5) commit after checks.
- Lint gap (second MCP server after a blank line): FIXED, case added (19/19). Still open: mutate_ck_edit.py has no control run and exits 0 on survivors; input size cap untested; consider python3 -B for the server (that one changes install/ files).
- Back up: copy live role_hook.py, roles.json to ~/ck-edit-rollback/ and ~/.claude/agents/ck-*.md to ~/ck-edit-rollback/agents/.

## Install (owner, one line at a time, no role running)
```
sudo install -o root -g root -m 664 /home/vboxuser/ck-edit-proposal/install/ck_edit_server.py /home/vboxuser/toolchain/sep/ck_edit_server.py
sudo install -o root -g root -m 664 /home/vboxuser/ck-edit-proposal/install/role_hook.py /home/vboxuser/toolchain/sep/role_hook.py
sudo install -o root -g root -m 664 /home/vboxuser/ck-edit-proposal/install/roles.json /home/vboxuser/toolchain/sep/roles.json
sudo install -o root -g root -m 664 /home/vboxuser/ck-edit-proposal/install/ck-test.md /home/vboxuser/.claude/agents/ck-test.md
sudo install -o root -g root -m 664 /home/vboxuser/ck-edit-proposal/install/ck-code.md /home/vboxuser/.claude/agents/ck-code.md
sudo install -o root -g root -m 664 /home/vboxuser/ck-edit-proposal/install/ck-spec.md /home/vboxuser/.claude/agents/ck-spec.md
sudo install -o root -g root -m 664 /home/vboxuser/ck-edit-proposal/install/ck-mutant.md /home/vboxuser/.claude/agents/ck-mutant.md
stat -c '%U:%G %a %n' /home/vboxuser/toolchain/sep/ck_edit_server.py /home/vboxuser/toolchain/sep/role_hook.py /home/vboxuser/toolchain/sep/roles.json /home/vboxuser/.claude/agents/ck-*.md
```
Compare sha256sum of each installed file with its install/ source.

## After install
1. Copy into ~/toolchain/sep: lint_agents.py, test_lint_cases.sh, test_ck_edit.py, mutate_ck_edit.py, briefs/agents/ck-*.md.
   Do NOT copy this folder's sep/roles.json or agents/ (paths repointed here).
2. Also copy test_role_hook_offline.py (expectation updated); run every suite in handoff section 6; lint 0 problems.
3. Live check each role from its installed file, from ~, one at a time: refusals identical for existing and missing files
   (ckedit with found/absent/repeated strings; also Read and Write), a role_hook.log line for every call, one allowed edit,
   native Edit absent, nothing else changed. Grade from raw transcripts.
4. One interactive-session check for permission prompts. Then clean the workspaces (sb_ws.py status first, then rebuild).
5. Update COORDINATOR_POLICY.md, REVIEW_AND_STATUS.md (H9), handoff sections 6 and 10. Commit only if told: no trailers, no push.

## Rollback
sudo install the files from ~/ck-edit-rollback/ back over their targets (same owner and mode), then
`sudo rm /home/vboxuser/toolchain/sep/ck_edit_server.py`. Do not use git restore/checkout/stash on root-owned files:
it replaces them with vboxuser-owned ones.

# H10 round 3: agent isolation (DRAFT for the owner)
Tool: `iso.py` in this folder. Each agent is its own `claude -p` inside its own bubblewrap sandbox, not an Agent-tool subagent.

## What each sandbox holds
- Test writer: its work folder (brief, spec, sheet, amendments, two blind suites) and its own empty HOME. No programs.
- Coder: its work folder (brief, spec, amendments, program export of 9543e08) and its own empty HOME. No tests, no history.
- Executor (run by the coordinator): programs and ONE test file, read only, no network. Output has program source lines removed.
- Not mounted anywhere: /home/vboxuser, ~/.claude, /media/temp_storage, /opt, /run (so no docker socket). Own process namespace.
- Inner claude flags: no MCP servers, no skills, tools Read/Write/Edit/Bash/Glob/Grep only, bypassPermissions (the wall is the control).

## Checked (2026-12-08, without a model run)
- `iso.py probe test|code`: host home, toolchain, transcripts, build disk, sudo and docker socket blocked; X display,
  X abstract socket, localhost:37385 and direct internet blocked; proxy refuses example.com and connects api.anthropic.com.
  The one CLAUDE_* variable shown is set by iso.py itself. Test box: no ck_run.py. Code box: no test_*.py.
- Executor with a probe that prints ck_run.py: 513 lines withheld; no network.
- Executor on 9543e08: test_h10_blind.py 266/266. test_h10_deep.py 422/423; the one failure is its control case, which
  wants a pre-H10 SEP_BASELINE while this baseline is 9543e08 (read from the failure text, not re-run with an older one).

## NOT checked
- No inner claude has run (needs a token). Check on first launch: the init event's tool list has no mcp__, WebFetch,
  WebSearch or Agent entries; no user CLAUDE.md is loaded.

## Network (fixed after a real finding)
The first version shared the host network. Checked from inside a box: X display :0 answered (it allows any process of this
user, so a boxed agent could have read the screen) and a `claude` listener on 127.0.0.1:37385 was reachable.
Now: no shared network. The only exit is a proxy socket that allows CONNECT to api.anthropic.com:443 and logs each
request in net/<role>.log. This host-side X setting itself is unchanged.

## Questions from agents
They go to the owner. Only the owner's reply goes back, word for word.

## Limits
- Each agent can read its own login token from its environment.
- The executor filter is line based: short lines (under 8 characters) and source that a test re-encodes would pass.
  Enough for accidental leakage, not for a hostile agent.
- Amendments and briefs are copied at `prepare`: after any edit, remove test-work, code-work and exec/base and prepare again.

## Owner step before launch
In a SEPARATE terminal (not with `!` in the chat, which would put the token in the transcript):
    claude setup-token
    (umask 077; cat > ~/ck-h10-round3/.oauth-token)      # paste the token, Enter, Ctrl-D
Delete the file after round 3. The documentation says the token lasts ONE YEAR and needs Pro, Max, Ultra, Team or
Enterprise (code.claude.com/docs/en/authentication, read 2026-12-08); that page gives no way to revoke it.

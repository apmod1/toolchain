# Agent isolation tooling (used for the H10 round-3 and H12 boxed agents)

These are **verbatim copies** (checked with `cmp`) of the tooling that lived only in `~/ck-h10-round3/` until 2026-12-15. They are kept in git as the record of
how the boxed agents (test writer, coder, mutant designer, structured-capture drafter) were isolated, and so the tooling can be reused. **Not included, on purpose:**
the agents' logs (`logs/`), their homes (`homes/`), proxy logs (`net/`), their work folders and any login token. Do not add those to git without a scan.

Background and the owner-facing description: `../docs/h10/ISOLATION_R3.md` (the design, what was probed, what was not checked) and `../docs/h10/LIMITATIONS.md`
items 11 to 14 (the limits). The briefs the agents received are in `../docs/h10/briefs/`.

## Files

| File | What it does |
|---|---|
| `iso.py` | The driver: `python3 -I iso.py <prepare \| prepare-design \| probe test\|code\|design\|jvm \| run test\|code\|design\|jvm [--resume ID] [--say TEXT] \| execute FILE [--candidate] [--pre-h10]>`. `prepare` builds `test-work/`, `code-work/` and `exec/base` from `git archive 9543e08 sep`, strips tests and documents from the coder's copy, and copies in the spec, amendments and briefs. `probe` runs the wall checks inside a role's sandbox. `run` starts the role's own `claude -p` inside its own bubblewrap box. `execute` runs ONE test file against the programs in a no-network box and prints the output with program source lines removed (what the test writer was allowed to see). |
| `proxy.py` | Host side: a CONNECT-only proxy on a unix socket that allows only `api.anthropic.com:443` and logs every request to `net/<role>.log`. |
| `bridge.py`, `bridge_pump.py` | Run inside a box: forward `127.0.0.1:3128` to the proxy's unix socket, then run the given command. This is the box's only way out. |
| `tools/run_hidden.sh`, `tools/run_hidden_env.sh` | Run one suite in bubblewrap with no network and a fake home (the repo shows up as `/home/vboxuser/toolchain`, the app repository read only). The `_env` variant also provides `SEP_UNDER_TEST` and a pre-H10 `SEP_BASELINE`. This is the "hidden home" rehearsal that the handoff notes call for ("a CI-like local rehearsal must HIDE `/home/vboxuser`"). |
| `tools/h12_gate.sh` | The coordinator's gate on the H12 branch: runs each relevant suite one at a time through `run_hidden_env.sh` and writes the totals to a file. Hard-coded for the `ck-h10-ci/c4` checkout. |

## How the boxes work (summary of `iso.py`; read the file for the exact flags)

- Each agent is its own `claude -p` process inside its own `bwrap --unshare-all` box, never an Agent-tool subagent. Mounted: read-only `/usr`, a few `/etc` files (and `/etc/ssl`, `/etc/hosts` for the agent boxes), the `claude` binary read only, the role's own work folder at `/work`, and an empty home at `/home/agent`. Not mounted: `/home/vboxuser`, `~/.claude`, `/media/temp_storage`, `/opt` (except `/opt/cktools` read only for the `jvm` role), `/run` (so no docker socket). Own process list, no display, no shared network.
- Network: none, except the proxy socket. `proxy.py` allows `CONNECT api.anthropic.com:443` only; the box reaches it through `bridge.py`.
- Inner `claude` flags: `--strict-mcp-config`, `--disable-slash-commands`, tools Read, Write, Edit, Bash, Glob, Grep only, `bypassPermissions` (the wall is the control), model `claude-sonnet-5-5`.
- The login token is read from `.oauth-token` (mode 600, next to `iso.py`) and passed to the box as `CLAUDE_CODE_OAUTH_TOKEN`. The token file was deleted on 2026-12-14; deleting the file does not revoke the token (the documentation read on 2026-12-08 describes no way to revoke it: `LIMITATIONS.md` item 11).
- `execute` runs a test file with no network, with `SEP_UNDER_TEST` and `SEP_BASELINE` set, and drops every output line that matches a line of the programs (line based: lines under 8 characters and re-encoded source pass; enough for accidental leakage, not for a hostile agent; `LIMITATIONS.md` item 12).
- `probe` is the check that the wall holds: it must print `blocked` for the host home, the toolchain, transcripts, the build disk, sudo, the docker socket, the X display and direct internet, and refuse `example.com` at the proxy while accepting `api.anthropic.com`.

## Assumptions baked into the files (check before reuse)

- **The scripts only work from a folder directly under the home directory.** `iso.py` takes `R` = its own folder and `HOME` = the parent of `R`, and expects `~/toolchain` (the repository), `~/ck-h10-draft/` (`SPEC.md`, `SHEET.md`), `~/ck-h10-tests/` (the first blind suites) and the briefs and `AMENDMENTS_R3.md` next to itself. Running it in place from `sep/isolation/` would make `HOME` the `sep` folder and fail. **Copy the folder to `~/<name>/` first, and never put `.oauth-token` inside the repository** (`.gitignore` lists it as a safeguard). The inputs `SPEC.md`, `SHEET.md`, `AMENDMENTS_R3.md` and the briefs are in `../docs/h10/`; the first blind suites (`test_h10_blind.py`, `test_h10_deep.py`, as they were before round 3) are NOT in git (the round-3 versions are `sep/test_h10_*.py`).
- `REV = "9543e08"` (the H10 code of 2026-12-08), `STRIP_FILES` and the keep list in `prepare()` belong to round 3. The `--pre-h10` baseline is `89e7887`.
- `SCRATCH_ROLES` contains a session-scratchpad path (`/tmp/claude-1000/s/106611343284/scratchpad/jvm`) for the `jvm` role of the H12 drafter: stale, point it at your own folder. `prepare_design` and the `design` role were used for the mutant designer.
- `probe` hard-codes host paths (`/home/vboxuser/...`) and a port (`127.0.0.1:37385`, the listener seen on 2026-12-08) of this machine. The `tools/*.sh` scripts hard-code `/home/vboxuser/...` too.
- Needs `bwrap` (bubblewrap), `git`, a Python 3 whose `tarfile.extractall` accepts `filter=` (the system Python here, 3.12 or newer; `bridge_pump.py` uses the walrus operator, so 3.8 at least) and the `claude` binary at `~/.local/bin/claude`.
- Per the handoff, the owner creates the token in a SEPARATE terminal (`claude setup-token`, then `(umask 077; cat > .oauth-token)`), not with `!` in a chat, so it never enters a transcript.

## Status

Not run since 2026-12-14 (the last boxed agents). Offline checks 2026-12-15: all four `.py` files compile and the three scripts pass `bash -n`; nothing was executed. The first-launch checks listed under "NOT checked" in `ISOLATION_R3.md` (tool list without `mcp__`, no user CLAUDE.md loaded) were meant to be repeated at each first launch of a role.

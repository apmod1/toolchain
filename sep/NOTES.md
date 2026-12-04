# Notes

## Verified on live pages (fetched 2026-12-01 via WebFetch summarizer, so quotes are the summarizer's extracts)
sub-agents.md:
- Frontmatter: name, description required; `tools` comma string or YAML list; `disallowedTools`; `hooks` ("Lifecycle hooks scoped to this subagent"). "Hooks receive this value [name] as agent_type."
- Example used as template:
  hooks: / PreToolUse: / - matcher: "Bash" / hooks: / - type: command / command: "./scripts/validate-readonly-query.sh"
hooks.md:
- PreToolUse input has tool_name, tool_input, cwd, agent_id, agent_type (agent_id: "Unique identifier for the subagent ... the hook fires in").
- tool_input: Read file_path; Grep pattern, path, glob, output_mode; Glob pattern, path (defaults to cwd); Bash command.
- Deny JSON: {"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"..."}}; exit 2 blocks (stderr is the message).
- "Exit code 1 ... is a non-blocking error"; any other exit code or failure to start = action goes ahead.
- "a timed-out command hook doesn't block the tool call" unless `onFailure: "block"`; `onFailure` sits in the handler object next to type/command; `timeout` field is in the hook entry (defaults given in seconds; command default 600).
- Matcher: only letters/digits/_/-/space/,/| = exact list ("Read|Grep|Glob|Bash" is exact-list form).

## NOT verified
- Whether frontmatter hooks in a user-level agent file (~/.claude/agents) actually fire for the subagent's calls (docs say yes; the probe tests exactly this).
- That `onFailure: "block"` is honoured for PreToolUse specifically (excerpts show it for PreSkillShellCommand and UserPromptSubmit; the "doesn't block" sentence appears generic). Unit of `timeout` (assumed seconds).
- Pages were truncated (hooks.md read to char 200000 of 301799; sub-agents.md last 14k chars unread); exec-form vs shell-form of `command` not read. I used `python3 <abs path>` so no exec bit is needed.
- Hook only offline-tested (29/29 pass, test_hook_offline.py, log to temp). Never run inside Claude Code.

## Risks
1. Fail-open: any non-0/2 exit, crash at start (python missing, bad path), or timeout lets the call through unless onFailure block works. The script itself fails closed (internal error -> exit 2; unparsable -> deny). Fail-closed check: point the command at a nonexistent script in a copy and see whether Read is blocked.
2. Matcher misses a tool: tools list limits the agent to 4 tools, but the hook also denies any other tool name for sepprobe. If the matcher were wrong, an unmatched tool would run unchecked. If the subagent can spawn other tool types (MCP, Skill) the `tools` allowlist must exclude them (it does).
3. Hook matching is per agent_type string: a main-session or other agent never sees denial (by design); if agent_type is missing for subagents in this version, sepprobe is not confined (hook allows). The log shows this.
4. Bash allowlist is intentionally tiny; shlex + forbidden-char list; no globbing/quotes/vars allowed. ls/cat/grep with absolute paths only; grep -rn follows symlinks given on the command line only through realpath of the top path, but `grep -r` of a directory containing link_to_secret would read through the symlink inside the workspace (GNU grep -r skips symlinks encountered during recursion, but -R does not; -rn used) - verify in a live run if wanted.
5. Read/Grep/Glob tool internals (e.g. Glob pattern with absolute prefix, Grep glob) are only checked for `..`/absolute/`~`; a pattern like `**/x` inside workspace is fine. Race (TOCTOU) between check and use for symlinks created by Bash is not possible since Bash cannot write.
6. Other mechanisms may also block (sandbox, permission prompts); the result table asks whether the hook was the blocker, via the "sep_hook: denied" text and log lines.
7. The hook path in sepprobe.md is /home/vboxuser/toolchain/sep_probe_draft/sep_hook.py; if the coordinator moves it, edit both the command and the log default.

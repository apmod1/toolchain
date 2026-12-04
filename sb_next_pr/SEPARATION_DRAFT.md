# DRAFT v3: enforced separation of concerns for code, test and mutant agents

Status: DRAFT for the owner, not implemented, nothing built or tested. Items marked TO VERIFY depend on how the harness treats subagents and must be proven with a probe agent before the rule is called enforced. v2 includes the advisor's review (2026-12-01).

## 0. Owner decisions so far (2026-12-01) and docs findings (v3)
- Test agent must be able to compile on its own: a runner command `sb_compile_tests.sh` that the test agent calls itself; it compiles the agent's tests against the real production in a scratch tree and returns only compiler errors. Same for running tests. The agent never holds production sources.
- Existing tests must not break: nothing changes for them; they stay in the test directory and run through the runner.
- `.git`: the test agent and the mutant agent get workspaces WITHOUT `.git`. The code agent keeps `.git`. CAVEAT (owner accepted the fix below on 2026-12-01): a code agent with the real `.git` can run `git show HEAD:app/src/test/...` and read every test, which defeats the rule that the code agent sees no test. ACCEPTED fix that keeps `git status/diff/log` for the code agent: its `.git` is a fresh repository initialised from a production-only snapshot (a synthetic baseline commit), so history and tests are not in it; the coordinator collects its changes as a diff. The same trick would give the test and mutant agents working `git diff` too.
- Reflection: four existing files read private production names by reflection (`RobolectricSecurityTestSupport.kt` line 429 `pendingSubmission` and line 340 a constructor, `SessionMaterialLeaseRaceTest.kt` `activeTemporaryByteLeases`, `ClearVaultAtomicityTest.kt` `highestSequenceByVault`, `CipherKeyImeServiceTest.kt` `handleDecryptSelection` and `lastObservedLockSeq`). Rule: those names are accessible only to the tests that need them (they run unchanged through the runner) and those files are OFF LIMITS to the test agent (not in its workspace, not editable). `RobolectricSecurityTestSupport.kt` is a shared helper that every test uses, so the reflection helper at lines ~340 and ~429 has to move, unchanged, into its own file that stays out of the test agent's workspace; the test agent gets only the helper's function signatures. That refactor is a change to existing test code: it is done by the coordinator, in its own commit, with the full uncached suite before and after showing the same results.
- Docs check of tool-level denial (fetched through a summarizer; verify on the live pages): subagents inherit permission rules; PreToolUse hooks fire for subagent calls and the hook input carries `agent_id` and `agent_type`, so a hook can deny per role; subagent definitions can restrict `tools` and carry their own hooks; permission rules cannot be scoped to one agent; the sandbox is per settings scope (Linux: bubblewrap), is not documented for subagents and would also confine the coordinator; Read deny rules do not cover `grep -r`, scripts and other indirect reads. Consequence for L3: a role hook (checks `agent_type`; path-checks the file tools; allows Bash only for a strict allowlist: the runner and compile commands and listing or grepping inside the workspace without `..`; denies everything else). Not proven live; the probe (new files only: a probe agent definition with a scoped hook, a hook script, a canary file) needs the owner's word.

## 1. Goal and what actually happened

Today the separation is a sentence in a brief. The mutant agent's brief said "never open a test body"; all it took to break that was a `cat` in its own worktree, and the only evidence that it did not is a manual read of its transcript (35 tool calls, only the allowed names file touched). The goal: the separation holds because the forbidden material is out of the agent's reach, plus a check afterwards for what cannot be made unreachable.

| Role | May see | Must not see | May run |
|---|---|---|---|
| Code agent | production sources, build files, the spec, the signature sheet | any test source, test support, test names, test results; docs that name tests (README, SECURITY_REVIEW*, HANDOFF, diary) | compile of main only |
| Test agent | test sources and test support, build files, the spec, the generated signature sheet | production bodies (`app/src/main`), docs that describe the implementation | its own test classes, through the runner |
| Mutant agent | ALL of `app/src/main` (it needs it to compile; it mutates only the files its brief names), the spec, a generated list of test class and test names | test bodies, test support, earlier mutant lists and results | its mutants, through the runner |
| Coordinator | everything | nothing | everything; composes, relays, commits |

"Must not see" covers everything below, not only the repository (section 3).

## 2. Mechanism: four layers, because no single layer is a hard boundary

All agents run as the same Unix user as the coordinator and the harness; creating another user needs root, which this VM does not give. So a hard OS boundary is not available today. L1 and L2 control what the coordinator hands out. L3 (if it works) and bwrap are the only layers that stop an agent from reaching for more. L4 detects what is left.

### L1. Role workspaces: what each agent is handed
- `sb_ws.sh <role> <git ref> <name>` creates `~/agent-ws/<name>/` from `git archive <ref> -- <paths of the role>`: a plain directory with NO `.git` (a worktree or sparse checkout still holds the whole object database). This does not stop a `git clone` from the remote (agents run with the owner's SSH key); that hole is L3/L4's job.
- Path sets: code = `app/src/main`, build files, spec, `SIGNATURES.md`. Test = `app/src/test`, build files, spec, `SIGNATURES.md` (no `app/src/main`). Mutant = all of `app/src/main`, build files, spec, `TEST_NAMES.txt`.
- `sb_ws_collect.sh <name>` copies an agent's changes back and refuses any changed path outside the role's set; only the coordinator commits.

### L2. The runner: the only place where production and tests meet
- `sb_run.sh` (coordinator-owned) composes a scratch tree from the production of a ref plus the tests of a workspace (plus, for mutants, the mutated file), runs Gradle (same flock, one Gradle at a time) and writes to a results directory only a summary: counts, failing test names, the failure message and the first lines of its stack, and the validity markers.
- L2 controls what the runner hands back. It does NOT stop an agent from looking for the scratch tree or the full logs: with one Unix user every path is readable, so the scratch tree, the build disk and the full logs are protected only by L3 or bwrap and detected by L4.
- Code agent: `sb_compile.sh` compiles main only (checked by reading the script). Mutant agent: its mutants live in its workspace, the tests come from a ref the coordinator names.

### L3. Tool-level denial (TO VERIFY, all of it)
- Mechanism candidates: PreToolUse hooks, `permissions.deny` for Read, Grep and Bash patterns, subagent definition files (`.claude/agents/<role>.md` with a restricted `tools` list and their own hooks), and a `bwrap` wrapper for Bash. `bwrap` is installed; the existing global settings already use `permissions.deny` for secrets.
- Unknown and to be probed: (a) whether a subagent inherits deny rules; (b) whether a hook or rule can tell WHICH agent made a call (agent id, type or cwd in the hook input); a global deny also blocks the coordinator, so per-role denial needs (b) or subagent definitions with their own limits; (c) whether Bash can be confined by path patterns at all (a path can be built in many ways), or only by bwrap; (d) whether the harness can wrap an agent's Bash in bwrap.
- The probe (a throw-away agent, spawned only with the owner's word) tries to read a file outside its workspace in six ways: Read, Grep, `cat`, `git -C <other worktree> show`, a path built in a shell variable, and `git clone` of the remote. The probe must also confirm that the coordinator keeps normal access. The rule is "enforced" only for the ways the probe could not do.

### L4. Audit after every agent
- `sb_audit.py <role> <transcript>` scans every tool call for paths and commands outside the role (reads, greps, `git show/grep/-C/clone`, `cd` out of the workspace, `ls -R` of a parent, reads under `/tmp/claude-1000`, `~/.claude`, `~/toolchain`). A finding makes the run INVALID: the work is discarded and redone, or the breach is reported to the owner. It is the only layer that covers a Bash command that reaches a forbidden path indirectly, so it is not optional. The hand audit of the mutant agent is the prototype.

## 3. Everything an agent must not reach (the table, the L3 patterns and the L4 audit all use this list)
- Other agents' transcripts: `/tmp/claude-1000/.../tasks/*.output`. The mutant agent's transcript contains production source; a test agent that read it would get production bodies. This is the widest hole.
- Session transcripts under `~/.claude/projects/` and the memory directory (the notes cite production line numbers and behaviour).
- `~/toolchain`: the mutant files (`sb14_mutants.py`, `sb15_mutants.py` hold verbatim production snippets as anchors), `sb_next_pr/PLAN.md`, the briefs of other roles, earlier results.
- The build disk (`/run/media/vboxuser/*/strongbox-build`): compiled production classes (decompilable), full Gradle logs, result XML of every worktree.
- Every worktree and checkout (`CipherKey1`, `-sb-next`, `-tests*`, `-base3`, `-mut4`, ...) and the main checkout's `HANDOFF.md`, `docs/`, `README.md`.
- The remote repository (git clone or fetch with the owner's SSH key) and the GitHub Actions artifacts and logs.

## 4. The relay rule: the coordinator is the largest bypass
The briefs carry information between roles; the isolation brief once described a clear-on-delete condition read from production lines. What may cross from one role to another:
- Allowed: observable behaviour, labelled with where it came from (spec clause, observed run); spec clauses; names that are in the generated signature sheet.
- Never: production code, line numbers, internal names that are not in the sheet; test code or test bodies.
- When a test fails, the code agent receives a behaviour description (what is expected and what was observed), never the test. When a mutant survives, the test agent receives the state that is not covered (observable terms), never the mutant diff.
- The coordinator logs every relayed item (one line: role, source, what) in the agent's brief folder, so L4 can check a brief against the rule.

## 5. The signature sheet is generated
A hand-written sheet will be incomplete and will drift: tests import real types (`SecureVaultRepository` constructor parameters, `VaultStatus` fields, `HardwareBackingLevel`, `ANCHOR_PREFS_NAME`, `KEY_ALIAS`). Generate it from the compiled classes (`javap -public` or a Kotlin ABI dump), so there are no bodies by construction, and have the owner or the advisor review it once. Decision for the owner: some existing tests reach private names by reflection (the S8 note in the review record). Such tests need either those names in the sheet or a different design.

## 6. What this does not close
- A same-user agent with a shell can try to reach anything. L3 and L4 turn that into a deliberate act that is logged and invalidated; they do not make it impossible.
- Results leak a little by design: assertion messages and stack lines can quote production strings (test agent), compile errors can quote production code (code agent), test names are visible to the mutant agent.
- The specs: the tracked `public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md` (its section 11 amendments may describe internals) and the untracked `docs/CRYPTO_SPEC_DRAFT.md` (it mixes spec with history). A clean "spec for agents" extract is needed, and it must be checked before any agent sees it.

## 7. Changes to existing rules and scope
- `COMMON.md` and the three briefs get a "what you see" section that matches the workspace and drop the sentences asking an agent to avoid files it cannot see. `sb_build.sh` stays for the coordinator; agents get `sb_run.sh` (tests, mutants) or `sb_compile.sh` (code).
- Memory notes `agent-roles-strict-separation`, `mutant-agent-designs-own-mutants`, `mutant-brief-keep-current`, `mutation-runs-on-github-actions` get a cross-reference. GitHub mutation shards are not affected: they run the frozen mutants file.
- The repository key-absence work now under way (test agent finished, mutant re-run in progress) finishes under the CURRENT rules. Nothing in this draft is built until the owner approves it. The probe agent is a new agent and needs the owner's word. The re-run holds the build lock, so the draft stays docs only for now.

## 8. Rollout (each step shows its evidence before the next)
1. The L3 probe, after the owner approves it.
2. `sb_ws.sh`, `sb_ws_collect.sh`, `sb_run.sh`, `sb_audit.py` and the signature generator, tried on a harmless task, then replayed on the key-absence tests (the test agent must be able to write T1 to T3 and run them without ever holding production sources).
3. The briefs, the spec extract and the generated sheet.
4. First live use: the next test-agent task.

## 9. Open decisions for the owner
1. Is "no `.git` in the agent workspace, changes collected by the coordinator" acceptable, given that agents then cannot run `git diff` themselves?
2. Is it acceptable that the test agent cannot compile on its own and sees only runner summaries (slower feedback on a compile error)?
3. Which spec is the test agent's "spec": a cleaned extract of the tracked spec, of the draft, or the contract tables in the briefs?
4. If L3 turns out not to bind subagents: accept L1 + L2 + L4 (physical handing plus audit) as the rule, or take the Unix-user route (needs root once)?
5. Tests that use reflection on private names: add the names to the sheet, or redesign those tests?

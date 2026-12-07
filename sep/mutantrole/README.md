# The mutant role (ck-mutant)

A mutant agent invents mutants (small deliberate production changes) so a later mutation run can show which ones no test notices.
It sees ALL of app/src/main, the build files and TEST_NAMES.txt (test class and test function names only). It never sees a test body,
a test support file, a test diagnostic or a test result. Mutation RUNS happen elsewhere (GitHub Actions); this role only produces and validates the list.

## Pieces
- `roles.json` role `ck-mutant` (in the root-owned `roles.json`; edit it only through the sudo install procedure): workspace ~/agent-ws/ck-mutant, archive_paths = app/src/main + build files,
  tools Read/Write/Edit/Bash, read root = the workspace, write root = ONLY `mutants/MUTANTS.json`, app/src/test denied, Bash = `ck_run.sh ck-mutant check`,
  `ck_run.sh ck-mutant compile <MutantId>` (id regex `[A-Za-z0-9_]{1,60}`) and `ls -la <path in the workspace>`.
- `~/.claude/agents/ck-mutant.md`: the agent file (hook on every tool, timeout 10, onFailure block); `lint_agents.py` lints it like the other roles (no lint change needed).
- `runner/ck_run.py`: the two commands. `check` never builds; `compile` builds one mutant with the main-only script (sb_compile.sh) in a tree with no app/src/test.
- `mutantrole/gen_test_names.py`: writes TEST_NAMES.txt from a git revision. `test_mutantrole.py`: its tests plus the `sb_ws build ck-mutant --inject` path.

## MUTANTS.json
A non-empty JSON list. Each mutant has exactly the keys `id`, `description`, `expected_effect`, `edits`; ids match `[A-Za-z0-9_]{1,60}` and are unique;
`edits` is a non-empty list (at most 50) of `{"file": "app/src/main/....kt", "old": "...", "new": "..."}` with exactly those keys, `old` non-empty and different from `new`.
Edits of a mutant apply in order. `old` must occur EXACTLY ONCE (overlapping positions count) in the file at the manifest revision (read from git, never from the workspace)
and again exactly once after the mutant's earlier edits. A file outside app/src/main/ (a test, a build file, an absolute path, `..`) is refused.

## Commands
- `ck_run.sh ck-mutant check`: classifies the workspace like `sb_ws collect`; only `mutants/MUTANTS.json` can be accepted (everything else is counted as rejected and ignored; a symlink is rejected).
  Prints one line per mutant, `OK` or `FAILED: reason`, then `CHECK OK|FAILED: n mutant(s), k OK, m failed`. Exit 0 only when all are OK. No Gradle, no scratch tree.
- `ck_run.sh ck-mutant compile <MutantId>`: refuses an unknown or invalid mutant (no build). Otherwise: `git archive` of the revision without app/src/test, the mutant's edits applied,
  `sb_compile.sh`, then `BUILD SUCCESSFUL|FAILED (exit n)` plus the diagnostics of production files (up to 60) and a count of omitted ones. The workspace is not overlaid,
  so a production file the agent edited by hand never reaches the build. Raw logs go to ~/toolchain/sep/runs/ck-mutant-<id>-<UTC>/.

## Coordinator steps
1. `python3 -I mutantrole/gen_test_names.py --rev origin/main --out /tmp/TEST_NAMES.txt` (default git dir is the CipherKey repository; read-only git).
2. `python3 -I sb_ws.py build ck-mutant --inject /tmp/TEST_NAMES.txt=TEST_NAMES.txt` (the role is built like the others; a workspace exists).
3. Run the agent; then `sb_ws.py collect ck-mutant` yields patch.diff holding only mutants/MUTANTS.json.
4. STOP FOR REVIEW. The agent ends with its report. Read mutants/MUTANTS.json yourself, then have the advisor review it (coverage, equivalents,
   non-compiling ones, missed areas) BEFORE any run (owner rule, 2026-12-01). Send the agent the findings and let it revise. Pass on only
   comments about the production code and the mutants: never test names, test content or earlier results, which the advisor may have seen in
   the coordinator's session and which would steer the agent.
5. Run them on GitHub Actions, on a throw-away `ci/mutation-<name>` branch (owner rule, 2026-12-01; examples: the `ci/mutation-round*` branches of the
   CipherKey repository). The branch holds the reviewed tip, a workflow that triggers only on that branch (`contents: read`, no secrets, no PR) and
   `scripts/ci/mutation/` with the frozen mutants file and driver. A baseline job checks the frozen hashes and must be green before the shards run.
   A mutant that survives the targeted classes is run against the full suite before a verdict.
   Report results in four groups: killed by the new test class; killed only by other targeted classes; killed only by the full suite; survived
   the full suite. Report invalid runs and timeouts separately, never as kills. An "equivalent" verdict must hold over every state production
   can reach, not only the states the new tests reach. Push such a branch only on the owner's word; never merge it.

**Gap:** the existing CI driver (`sb17_ci.py` on `ci/mutation-round4b`) reads Python mutant tuples `(id, description, [(old, new), ...])`, not
MUTANTS.json (`file`, `old`, `new` per edit). No converter exists yet, so step 5 cannot consume this role's output as it is.

## Tests and limits
test_role_hook_offline.py (ck-mutant cases), test_ck_run.py (check, compile with a stub), test_mutantrole.py (names only, no bodies; build with inject).
The generator is a lexer, not a Kotlin compiler: it handles comments, strings, raw strings, backtick names, `@org.junit.Test`, annotation arguments and nested classes;
tests inherited from a base class are listed under the declaring class; Java test files are ignored. A `compile` that passes only shows the mutant builds, not that it behaves as described.

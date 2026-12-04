# The runner (built 2026-12-04, offline-tested; NOT yet run against real Gradle). CipherKey only.
Files: runner/ck_run.sh (wrapper) -> runner/ck_run.py; test_ck_run.py (55/55 with a stub instead of Gradle; 4 of 4 meaningful mutations caught).

Commands the agents may call (exact forms in roles.json bash_forms; the role name is part of the command, so a role cannot call another role's form):
  ck_run.sh ck-test compile | ck_run.sh ck-test test <ClassName> | ck_run.sh ck-test test-all | ck_run.sh ck-code compile.   ck-spec has no Bash.
Per call: classify the role's workspace like `sb_ws.py collect`; keep only ACCEPTED changes; build a private scratch tree on the build disk from `git archive`
of the manifest revision (ck-code: without app/src/test); overlay the accepted files only (a tampered build file or reserved test file is NOT applied);
run sb_compile_tests.sh / sb_build.sh / sb_compile.sh (one shared lock, Gradle home on the build disk); filter; delete the scratch tree and the build disk leftovers.
Agent sees (ck-test): test-file compile diagnostics (private-member messages -> "member is not accessible"), per test pass/fail with the assertion message,
frames from test files only, up to 3 "Caused by" lines (observable messages), counts, the list of rejected workspace changes. Never stdout/stderr, never a path,
line or name of a non-test file; a count of what was omitted. Agent sees (ck-code): production diagnostics, nothing about tests.
Raw logs and result XML: ~/toolchain/sep/runs/<role>-<UTC>/ (outside every role's roots). Writes in prod: none (no checkout, worktree, ref or index is touched;
the workspace is only read). Mutation: none (that is the mutant role; mutation rounds run on GitHub Actions).
Limits: 30 min per call (CK_RUN_TIMEOUT); the filter is a regex filter, so the leak-check script on its output (not built) is still needed; the first real run
downloads ~2 GB into GRADLE_USER_HOME on the build disk (2.7 GB free).
Note: ROLE_CHECK_PROCEDURE.md and check_role_log.py describe the earlier STUB runner (ck_run_stub.sh forms); roles.json no longer has those forms.

## Mutant role (added 2026-12-04; offline-tested only, NOT yet run against real Gradle; details in mutantrole/README.md)
ck_run.sh ck-mutant check (validate mutants/MUTANTS.json: schema, ids unique, every `old` exactly once in the file at the manifest revision read from git, files only under app/src/main; no build)
and ck_run.sh ck-mutant compile <MutantId> (git archive without app/src/test, that mutant's edits, sb_compile.sh; prints BUILD SUCCESSFUL/FAILED and production diagnostics only).
Role ck-mutant: reads app/src/main + build files + TEST_NAMES.txt (class and test names from mutantrole/gen_test_names.py, injected with `sb_ws.py build ck-mutant --inject FILE=TEST_NAMES.txt`);
writes only mutants/MUTANTS.json. Mutation runs stay on GitHub Actions.

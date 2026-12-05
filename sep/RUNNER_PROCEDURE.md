# The runner (built 2026-12-04, offline-tested; run against REAL Gradle on 2026-12-04 for ck-code compile, ck-test compile, ck-test test <Class> and ck-test test-all; NOT yet for ck-mutant, and never with a FAILING test). CipherKey only.
Files: runner/ck_run.sh (wrapper) -> runner/ck_run.py; test_ck_run.py (55/55 with a stub instead of Gradle; 4 of 4 meaningful mutations caught).

Commands the agents may call (exact forms in roles.json bash_forms; the role name is part of the command, so a role cannot call another role's form):
  ck_run.sh ck-test compile | ck_run.sh ck-test test <ClassName> | ck_run.sh ck-test test-all | ck_run.sh ck-code compile.   ck-spec has no Bash.
Per call: classify the role's workspace like `sb_ws.py collect`; keep only ACCEPTED changes; build a private scratch tree on the build disk from `git archive`
of the manifest revision (ck-code: without app/src/test); overlay the accepted files only (a tampered build file or reserved test file is NOT applied);
run sb_compile_tests.sh / sb_build.sh / sb_compile.sh (one shared lock, Gradle home on the build disk); filter; delete the scratch tree and the build disk leftovers.
Standing DO NOT rules for the ck-test agent: briefs/CK_TEST_DO_NOT.md (paste into every brief). Agent sees (ck-test): test-file compile diagnostics (private-member messages -> "member is not accessible"; every other message redacted with the same lists as test results, names the agent typed itself allowed, the deny list always wins, withheld when the lists cannot be built or more than 3 tokens are redacted; item E, 2026-12-05), per test pass/fail with the assertion message,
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

## Real-Gradle results (2026-12-04, rev 747ed8f)
ck-code compile OK (8m29s cold, first run downloads into the Gradle home on /media/temp_storage); ck-test compile OK (4m35s); ck-test test SealedBlobEqualityTest 9/9 and AuthLockDecisionTest 3/3 OK (about 4-5 min per call, every call builds a fresh scratch tree). The class filter is `--tests *.<ClassName>` (was `com.example.<ClassName>`, which could not reach `com.example.crypto.*`). Needs `redirect-build.init.gradle` on the build disk (copy in the repo root). Gradle home after these runs: 1.3 GB.

## libsodium temp copies (2026-12-04)
lazysodium's resource-loader extracts libsodium into java.io.tmpdir (3 x 5.3 MB per test run) and leaves it. `redirect-build.init.gradle` now sets java.io.tmpdir of the unit-test JVMs to `<build disk>/strongbox-build/tmp`; `sb_build.sh` creates it before and wipes it after each run (under the lock), so `/tmp` stays clean. Verified on DiscardNeverForConfiguredVaultTest: before 3 dirs in /tmp, after 0 in /tmp and 0 left on the build disk. Needs the init script on the build disk (repo root has the copy).

## test-all on real Gradle (2026-12-04, rev 747ed8f)
BUILD SUCCESSFUL in 7m13s, 491 tests in 55 classes, 0 failed, 0 skipped; the runner's counts equal the raw result XML. Build disk free before and after: 2.1 GB; /tmp and the build-disk tmp dir clean afterwards (peak usage during the run was not measured). All tests passed, so the filter's handling of real failures is still untested.

## Redaction of test output (2026-12-04)
Failure messages and `Caused by:` text now pass through `runner/redact.py` before the agent sees them. Lists are generated for the exact revision on every call: allow = identifiers in the signature sheet (public names, persisted keys); deny = tokens in the forbidden list. An identifier-shaped token (camelCase, `_`, `$`, letters+digits) is kept only if allowed; any denied token is replaced with `‹internal›`; plain words are kept (production message text passes through, by decision). Exception types are kept only for java/kotlin/junit or public sheet FQNs. More than 3 replacements in one message, or a leak-check hit on the redacted text, withholds the message with a reference `<run-id>#<n>`; the raw text stays in `sep/runs/`. If the lists cannot be built, every message is withheld (fail closed).
Verified on real Gradle: a private-function require() message `Failures do not sum to failedAttempts` reaches the agent as `Failures do not sum to ‹internal›`; a plain production message `Password must not be empty` is unchanged; `test-all` 491/491. Offline: test_redact.py 16/16, 7 of 7 mutants killed; test_ck_run.py 184/184 (now run with -I, the production invocation; it previously hid an import bug).
Known: test-file frame lines (`File.kt:NN`) are shown by design and trip leakcheck's line-number pattern, so leakcheck is run on messages, not on frames.

## Accepted residual risk (decided 2026-12-05)
26 private names that are short (under 6 characters), plain English words or stop-words are NOT on the runner's deny list. They are redacted only when they look like identifiers (camelCase, `_`, `$`, letters mixed with digits). Accepted as LOW severity by the owner: the advisor's assessment, and a straight deny list would redact ordinary words (session, lock, store, value and others) in ordinary messages. The two with a plausible channel (`FAILED`, `prefs`) are now runner-only deny entries. Revisit if a name from this class shows up in agent-facing output.


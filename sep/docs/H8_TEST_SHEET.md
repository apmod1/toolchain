# Signatures and intended behaviour (this is all you get)

## Programs, in the folder named by env var SEP_UNDER_TEST (your test must read that variable; do not open its files)
- `sb_ws.py build <role> --rev <sha> [--modify <app/src/test/...>]... [--force]` : creates the role workspace at roles.json "workspace" from the git revision
  and writes the manifest `$SEP_MANIFESTS/<role>.json` with keys role, rev, files, injected, modifying (list of repo-relative paths), among others.
  `--modify` names an existing test file the agent may read and change.
- `runner/ck_run.py ck-test compile | test <ClassName> | test-all`, `ck-code compile`, `ck-mutant compile <MutantId>` ; invoke as `python3 -I`.
  The runner builds a fresh scratch copy of the revision, overlays the agent's accepted changes, runs the build, and prints a filtered report. Exit 0 on a successful build.

## Environment for offline use
SEP_ROLES (roles.json path), SEP_GIT_DIR (the fixture's .git), SEP_MANIFESTS, SEP_COLLECTED, SEP_WS_ANY_DEST=1, CK_RUN_M (scratch area, create it), CK_RUN_RUNS,
SB_LOCK_DIR, CK_RUN_STUB (executable that REPLACES Gradle), PYTHONDONTWRITEBYTECODE=1.

## Stub contract (you write the stub)
argv: role, cmd, class-or-"-", scratch_dir, M (= CK_RUN_M). It may inspect scratch_dir (record the file list to a JSON file named by an env var of yours).
It must write a log `M/compile-<basename(scratch)>.log` for cmd compile, else `M/build-<basename(scratch)>.log`, containing `BUILD SUCCESSFUL` or `BUILD FAILED`,
and exit 0 or 1. For test commands it may write JUnit XML files `TEST-*.xml` into `M/results/<basename(scratch)>/`.

## roles.json shape: {"roles": {name: role}}
Every role: workspace (abs), archive_paths (repo-relative list copied into the workspace), tools (non-empty), read_roots, write_roots, deny, deny_write (absolute paths), bash_forms ([]).
ck-test additionally: hidden_reads [<ws>/app/src/test], new_file_roots [<ws>/app/src/test/java/com/example/agent], modify_manifest (= $SEP_MANIFESTS/ck-test.json).
Under hidden_reads the agent may read only files listed in "modifying" or lying under new_file_roots; `deny` paths are never readable.
A ck-test workspace write root is app/src/test; ck-code app/src/main; ck-mutant mutants/MUTANTS.json.
Fixture repo files needed: build.gradle.kts, settings.gradle.kts, gradle.properties, gradlew, app/build.gradle.kts, plus sources you choose under app/src/main and app/src/test.
A build revision must not already contain files under app/src/test/java/com/example/agent/.

## Intended behaviour to test (item H8: hidden tests must not take part in ck-test's build)
1. For ck-test, a test source file (.kt/.java/.kts) under app/src/test is in the build tree only if the role may read it, or it is one of the agent's accepted new files.
2. Listed ("modifying") files are present, with the agent's accepted changes; files the agent added under the agent folder are present.
3. A listed file that is also in deny_write is present with its ORIGINAL content even if the workspace copy was altered. A path in `deny` is absent even if listed.
4. Non-source test resources under app/src/test stay. The other test source set app/src/androidTest is absent. A variant source folder directly under app/src other than main, test and androidTest (for example app/src/testDebug) makes the run REFUSED (O1 T9: exit 3, a line starting `RUNNER REFUSED:`, stub never started, no scratch folder left); it is no longer silently dropped. Production sources and build files are unchanged.
5. ck-code and ck-mutant behave as before: no test folder at all in their trees; production present.
6. Fail closed: with a missing or unreadable modify manifest, a ck-test run is refused (nonzero exit) and the stub is never started.
7. Nothing the agent places in its workspace (for example a symlink) may keep a hidden file in the tree or bring its content in.
8. As far as the runner controls it, the report for `test <HiddenClassName>` equals the report for a class name that does not exist (compare after removing timestamps, run ids and the class name).

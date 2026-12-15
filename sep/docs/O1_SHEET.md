# O1 test sheet, revision 6 (the sheet the blind suite `sep/test_o1_blind.py` was written from; IMPLEMENTED). For a test writer who has not seen the implementation.

Write black-box tests from this file only. Python 3 standard library. No sudo, no Gradle, no network, no real build disk; work
only in a temporary folder. Locate the programs through `SEP_UNDER_TEST` (the `sep` folder). Do not open their source.
(Historical instruction to the writer: do not run anything until the owner says the machine is free. The coordinator ran the finished suite offline against the real runner and two scratch implementations.)

## Part A. The runner's `ck-test` tree

**O1 SHEET, revision 6 (2026-12-15: T6 is review only; roles file for revisions without app/src/test approved by the owner 2026-12-15; T10 added in revision 5). Implemented (see `O1_SPEC.md`, "Implementation status"); the suite is `sep/test_o1_blind.py`, 217 cases.** Note: the review items of 2026-12-15 (all offending entries named, exact escapes) are NOT in this sheet and not in the blind suite; they are covered by `sep/test_o1_followup.py`.

### Programs
- Build a workspace: `python3 -B $SEP_UNDER_TEST/sb_ws.py build <role> --rev <sha> [--modify <path>]...`
- Run the runner: `python3 -I -B $SEP_UNDER_TEST/runner/ck_run.py <args>` where args are one of
  `ck-test compile` | `ck-test test <ClassName>` | `ck-test test-all` | `ck-code compile` | `ck-mutant compile <Id>`.

### Environment (remove inherited `SEP_*`, `CK_*`, `SB_*`, `GIT_*` first)
`HOME`=temp folder, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `PYTHONDONTWRITEBYTECODE=1`,
`SEP_ROLES`=roles file, `SEP_GIT_DIR`=`<fixture repo>/.git`, `SEP_MANIFESTS`, `SEP_COLLECTED`, `SEP_WS_ANY_DEST=1`,
`CK_RUN_M`=stand-in build disk folder, `CK_RUN_RUNS`, `SB_LOCK_DIR`, `CK_RUN_STUB`=your executable stub. Create the folders first.

### Roles file (JSON)
`{"roles": {"<name>": {...}}}` for `ck-test`, `ck-code`, `ck-mutant`. Each has: `workspace` (absolute), `tools` `["Read","Write"]`,
`read_roots` `[ws]`, `deny` `[<repo>/.git]`, `deny_write` `[<repo>/.git]`, `bash_forms` `[]`, `archive_paths`, `write_roots`.
- `ck-test` also: `archive_paths` `["app/src/test"]`, `write_roots` `[ws/app/src/test]`, `hidden_reads` `[ws/app/src/test]`,
  `new_file_roots` `[ws/app/src/test/java/com/example/agent]`, `modify_manifest` `<SEP_MANIFESTS>/ck-test.json`.
  **Revisions without `app/src/test` (R1 of T3, the sparse revision and the no-keep revision of T2):** `sb_ws.py build` refuses a role none of whose `archive_paths` exist at the revision (exit 2, "none of the archive paths exist"), so for THESE revisions `ck-test`'s `archive_paths` is `["app/src/test", "build.gradle.kts", "README.md"]` (each entry that is absent is skipped; at least one must exist). Reasons: `build.gradle.kts` is one of production's own `ck-test` archive paths; `README.md` is NOT on the keep list and is what makes the "no keep-list entry" refusal of T2 reachable (without a non-keep archive path the workspace build refuses first). Do not add a folder that holds a tracked link (the T8 revisions keep `["app/src/test"]` as above): `sb_ws.py build` refuses links under its archive paths. T7 says the runner's tree does not depend on `archive_paths`, so this changes the workspace only, not what the runner builds.
- `ck-code`, `ck-mutant`: `archive_paths` `["app/src/main", <build files>]`; `write_roots` `[ws/app/src/main]` and
  `[ws/mutants/MUTANTS.json]` respectively.
- Mutant file: a non-empty JSON list; each item has exactly `id`, `description`, `expected_effect` (non-empty strings) and
  `edits`, a non-empty list of objects with exactly `file` (under `app/src/main/`), `old` (occurs exactly once), `new`
  (differs from `old`). `id` matches `[A-Za-z0-9_]{1,60}`. Write it to `<ck-mutant ws>/mutants/MUTANTS.json`.

### Stub
Called as `<stub> <role> <cmd> <class or -> <scratch> <M>`. Record what exists under `<scratch>` during the call (it is deleted
afterwards). Then write `<M>/compile-<basename of scratch>.log` (for `compile`) or `<M>/build-<basename>.log` (tests)
containing the line `BUILD SUCCESSFUL`, and exit 0. For `ck-code`/`ck-mutant` write the compile log. Result XML, if wanted:
`<M>/results/<basename>/TEST-<fqcn>.xml`.

### Setup the existing suites do first (copy their pattern)
Every role needs its workspace and manifest built before the runner can run it: `python3 -B $SEP_UNDER_TEST/sb_ws.py build ck-test --rev <40-hex sha> [--modify <path>]...`, and the same `build` for `ck-code` and `ck-mutant` (needed for T5 and T9(d); `ck-mutant` also needs its MUTANTS.json, below).
`ck-test` needs a manifest before it can run: build the workspace first with `sb_ws.py build ck-test --rev <40-hex sha> [--modify ...]`; the runner asserts a full 40-hex revision. Fixture commits need `git -c user.name=... -c user.email=...` because `GIT_CONFIG_GLOBAL=/dev/null`. For `test` and `test-all` the stub should also write a trivial result XML so the report is not the 'unreadable results' status (the exit status is not affected).

### Fixture
A git repository with invented files, each carrying a unique marker. Make one MAIN fixture revision (`R0`) and separate small revisions for the cases that need them.
`R0` MUST contain (all of these are KEPT; the keep list is below): `.env.example`, `build.gradle.kts`, `settings.gradle.kts`, `gradle.properties`, `gradle/wrapper/x.properties`, `gradlew` (mode 0755), `gradlew.bat`, `app/build.gradle.kts`, `app/proguard-rules.pro`;
files under `app/src/main/` (including a nested unknown folder `app/src/main/res/x.txt` and `app/src/main/debug/X.kt`: a folder NAMED like a variant but NOT directly under `app/src/`, so it is kept and does not trigger T9); under `app/src/test/`: listed test sources (`--modify`), unlisted test sources, and a non-source resource (all kept apart from the H8 pruning of unlisted sources).
`R0` MUST also contain, as things that must be ABSENT from the ck-test tree (all are outside the keep list): `README.md`, `docs/a.md`, `public/x/spec.md`, `scripts/x.py`, `.github/w.yml`, `.gitignore`, `metadata.json`, a dot file at the top, an unknown top folder with a nested file (`extra/y.txt`), `app/.gitignore`, `app/extra/x.txt`,
`app/src/androidTest/java/com/example/I.kt` (allowed by T9, never extracted);
and these PREFIX TRAPS, which share a string prefix with a kept entry but are different path components (a `startswith` or loose glob would keep them): `gradle-extra/a.txt`, `gradlew.sh`, `.env.example.bak`, `app/build.gradle.kts.bak`, `app/proguard-rules.pro.bak`, `settings.gradle.kts.bak`, `gradle.properties.orig`.
`R0` must NOT contain any variant folder directly under `app/src/` (T9 refuses such a revision): those appear only in the T9 revisions below.

### Expected behaviour
Keep list: `.env.example`, `build.gradle.kts`, `settings.gradle.kts`, `gradle.properties`, `gradle/**`, `gradlew`, `gradlew.bat`,
`app/build.gradle.kts`, `app/proguard-rules.pro`, `app/src/main/**`, `app/src/test/**`.

- T1 For all three `ck-test` commands, no file or folder from the revision outside the keep list exists in the tree.
  (Under `app/src/test`, unlisted source files are already removed; non-source files stay. The prefix traps of the fixture are absent; `app/src/main/debug/X.kt` and `app/src/main/res/x.txt` are present.)
- T2 Every kept file is present with the revision's bytes.
- T3 A new file the agent wrote under `com/example/agent/`, and a change to a listed test, are present with the agent's bytes.
- T4 The stub records directories as well as files (as the existing suite's stub does). Folders exist only for kept files; if `app/src/test` has no file left after the H8 prune the folder itself may remain; no other empty folder.
- T2 (second half) A keep-list entry the fixture revision does not contain (for example no `gradlew.bat`) is absent and the run still proceeds. If NO keep-list entry exists in the fixture revision the run exits 3 with a line starting `RUNNER REFUSED:` (not 2) and leaves no scratch folder.
- T6 **REVIEW ONLY (owner, 2026-12-15): no test case is written for T6.** The runner's failure handling for the reduction (any failure refuses with exit 3, a `RUNNER REFUSED:` line on stdout, no scratch folder left, no traceback) is checked by the owner by reading the code against `O1_SPEC.md` T6 and its refusal contract. Reason: from outside the runner the only way to make the extraction fail on purpose is to patch `sb_ws.archive_into`, which also changes other callers and ties the test to how the runner is built. The part of T6 that can be seen from outside is covered by T8 (a tracked link inside a kept folder makes the extraction fail for real: exit 3, `RUNNER REFUSED:`, no scratch folder) and by the T2 "no keep-list entry" refusal.
- T8 A tracked symlink inside a kept folder: the run is refused, and the exit status is now 3 with a line starting `RUNNER REFUSED:` (it was 2 through `die`), no scratch folder remains. A tracked symlink OUTSIDE the list (for example `docs/link`): the run no longer fails because of it and the link is absent from the tree.
- T9 Variant source folders (use a fresh fixture revision per case; every case has a control):
  (a) a revision with tracked files under `app/src/debug/` (for example `AndroidManifest.xml`): for all three `ck-test` commands the run exits 3, the output has a line starting `RUNNER REFUSED:` that names `debug` (assert the prefix, exit 3 and that the folder name appears), the stub is never called, no scratch folder remains;
  (b) **This case also stands in for the H8 case "another test source set is not in ck-test's tree: testDebug", which was removed from `test_h8_blind.py` and `test_ck_run.py` (H8 sheet statement 4 now says a variant folder is REFUSED).** The `testDebug` revision must hold a hidden-looking test source `app/src/testDebug/java/com/example/DebugOnlyTest.kt` and a resource `app/src/testDebug/resources/debug.txt`; neither may ever reach the stub. The same for `app/src/release/`, `app/src/ciDebug/`, `app/src/testDebug/`, `app/src/sharedTest/` (any name other than `main`, `test`, `androidTest`), each in its own revision;
  (c) CONTROL: a revision whose `app/src/` holds only `main` and `test` runs normally; a revision with `main`, `test` and `androidTest` runs normally and `app/src/androidTest` is absent from the tree (T1);
  (d) `ck-code compile` and `ck-mutant compile <Id>` on the revision of (a) are NOT refused and their trees are unchanged (T5);
  (e) EXACTLY ONE entry directly under `app/src/` is enough: a single file inside `app/src/debug/` refuses; **a tracked plain file directly under `app/src/` (for example `app/src/.gitignore` or `app/src/notes.txt`) ALSO refuses** (the rule is "any tracked entry directly under `app/src/` other than `main`, `test`, `androidTest`"); while a dot-file or a nested folder INSIDE `main/` or `test/` (for example `app/src/main/.gitkeep`, `app/src/main/debug/X.kt`, `app/src/test/release/Y.kt`) does NOT refuse and is kept (it is below `main/` or `test/`).
- T10 Folder NAMES never remove kept files (fresh fixture revision; every case has a control). Revision `R10` is `R0`-like but ALSO tracks, with unique markers: `app/src/main/kotlin/com/example/src/testutil/P.kt`, `app/src/main/kotlin/com/example/src/test/Q.kt`, `app/src/main/java/com/example/src/testdata/data.txt`, `gradle/src/testdata/G.txt`, and `app/src/test/src/testsupport/R.txt` (a non-source resource). Run all three `ck-test` commands: every one of these files is PRESENT with the revision's bytes (T2). CONTROL (what is still removed): an unlisted test SOURCE file under `app/src/test/` (for example `app/src/test/java/com/example/Hidden10Test.kt`, not listed in `--modify`) is absent, exactly as before; and `app/src/androidTest/` is absent (T1). Also `R10` must not contain a variant folder directly under `app/src/` (T9). This statement is NEW (2026-12-14; owner approved subject to the advisor, who approved it the same day): today's runner deletes the first four of these files.
- T7 (a guard; it passes before and after the change) Changing another role's `archive_paths` in the roles file does not change the `ck-test` tree.
- T5 `ck-code` and `ck-mutant` trees still contain the top-level and `app/` extras (documents included) and no `app/src/test`.
- A kept `gradlew` keeps its executable bit. The scratch root's mode, as the stub sees it during the call (`stat.S_IMODE(os.stat(<scratch>).st_mode)`), is exactly `0o2770` (setgid, rwx for owner and group, nothing for others): unchanged from today.
- T3 (empty overlay parent) Use a revision `R1` that has NO `app/src/test/` at all (it keeps `app/src/main/` and the build files). The agent adds a file under `app/src/test/java/com/example/agent/` (an accepted new file; build the workspace for it as the existing suites do). The run proceeds and the stub sees exactly that file, with the agent's bytes, under `app/src/test/java/com/example/agent/` and nothing else below `app/src/test/`.
- Also: the fixture repository and the workspaces are unchanged by a run.

A refused run exits 3 and its output starts a line with `RUNNER REFUSED:`.


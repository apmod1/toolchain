# H10 signature sheet (for a test writer who does not see the implementation)

Use this with SPEC.md (revision 2). Do not open the program files under `sep/`. All names below are synthetic.
Interfaces in sections "Programs" to "Report format" were taken from reading the current programs; they were not re-run for
this revision.

## Programs

In the folder named by env var `SEP_UNDER_TEST` (your test must read that variable).

    python3 -I $SEP_UNDER_TEST/sb_ws.py build <role> --rev <full sha> [--modify <app/src/test/...>]... [--force]
    python3 -I $SEP_UNDER_TEST/runner/ck_run.py ck-test compile
    python3 -I $SEP_UNDER_TEST/runner/ck_run.py ck-test test <ClassName>      # <ClassName>: [A-Za-z0-9]{1,80}
    python3 -I $SEP_UNDER_TEST/runner/ck_run.py ck-test test-all

`build` creates the role workspace (roles.json "workspace") from the revision and writes `$SEP_MANIFESTS/<role>.json`.

Runner exit status: 0 build successful, 1 build failed, 2 usage error, 3 refused. The report is on stdout.

## Environment (set all of them to temporary places)

`SEP_ROLES` (roles.json path), `SEP_GIT_DIR` (fixture `.git`), `SEP_MANIFESTS`, `SEP_COLLECTED`, `SEP_WS_ANY_DEST=1`,
`CK_RUN_M` (scratch area; create it), `CK_RUN_RUNS`, `SB_LOCK_DIR`, `CK_RUN_STUB` (executable that replaces Gradle),
`PYTHONDONTWRITEBYTECODE=1`. Also `HOME` = a temporary folder, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`.
Remove inherited `SEP_*`, `CK_*`, `SB_*` and `GIT_*` variables first.

Set EVERY variable above for every `build` and runner call. A missing one falls back to the real thing: roles file, repository,
manifests, collected folder, agent workspace, run folder, build area, build lock or Gradle build. Make the roles.json
workspaces temporary folders too.

## Stub contract (you write the stub)

- argv: `role cmd class-or-"-" scratch_dir M` (M equals `CK_RUN_M`). `cmd` is `compile`, `test` or `test-all`.
- Write a log containing `BUILD SUCCESSFUL` or `BUILD FAILED`: `M/compile-<basename(scratch_dir)>.log` for `compile`, else
  `M/build-<basename(scratch_dir)>.log`. Exit 0 or 1 to match.
- For test commands, write result files into `M/results/<basename(scratch_dir)>/`.
- A result file name must match `TEST-[A-Za-z0-9_.$-]{1,200}\.xml`. It must be a plain file (no link), at most 5 MiB;
  at most 500 files and 50 MiB in all. A file that breaks these rules is ignored without failing the run.
- The scratch tree is deleted after the call. If you need to know what was in it, record it from the stub.

Result XML shape:

    <testsuite name="com.example.agent.Probe" tests="1" failures="1">
      <testcase name="TEST NAME" classname="com.example.agent.Probe">
        <failure message="MESSAGE">java.lang.AssertionError: MESSAGE
          at com.example.agent.Probe.works(Probe.kt:5)
        </failure>
      </testcase>
    </testsuite>

A `<testcase>` with `<error>` also counts as failed; one with `<skipped/>` counts as skipped. Write XML with a proper escaper.
Characters inside attributes must be written as character references to survive parsing: line feed `&#10;`, carriage
return `&#13;`, tab `&#9;`.

Characters a well-formed XML 1.0 file can carry and that SPEC statement 14 covers: `&#9;`, `&#10;`, `&#13;`, U+007F, U+0080 to
U+009F (U+0085 included), U+2028, U+2029. Other C0 controls (for example `&#7;`) make the file malformed: use that to build an
unreadable result file for SPEC 17. Truncated XML (cut in the middle of a tag) is another malformed case.

## roles.json shape: `{"roles": {name: role}}`

Every role: `workspace` (absolute), `archive_paths` (repo-relative list), `tools` (non-empty), `read_roots`, `write_roots`,
`deny`, `deny_write` (lists of absolute paths), `bash_forms` (`[]`).

ck-test also needs: `hidden_reads: [<ws>/app/src/test]`, `new_file_roots: [<ws>/app/src/test/java/com/example/agent]`,
`modify_manifest: $SEP_MANIFESTS/ck-test.json` (the real path). Its write root is `<ws>/app/src/test`. The workspace must be
the one `build` created. A wrong value here makes the run refuse (exit 3).

ck-test may read, under `app/src/test`, only files listed with `--modify` and files under the agent folder; `deny` paths never.

## Fixture repository

- Files: `build.gradle.kts`, `settings.gradle.kts`, `gradle.properties`, `gradlew`, `app/build.gradle.kts`, sources under
  `app/src/main/java/com/example/` and `app/src/test/java/com/example/`.
- The build revision must not contain files under `app/src/test/java/com/example/agent/`. Create the agent's files in the
  workspace after `build`, for example `<ws>/app/src/test/java/com/example/agent/Probe.kt`.
- Put at least one test file at the revision that is NOT listed with `--modify` (a hidden test). It stays in the workspace but
  is not readable by the role. Give it names that occur nowhere else (for SPEC 12).
- Redaction lists (used for messages, not for names) are built from the production Kotlin at the manifest revision. They are
  only available when it is large enough: at least 20 public and at least 20 private functions in a class, for example

      package com.example.fx
      class VaultFacade {
          fun publicOp00(x: Int): Int = x          // ... publicOp21: sheet names
          private fun hiddenStep00(x: Int): Int = x   // ... hiddenStep23: denied names
      }

  With a smaller fixture the lists are unavailable. SPEC 10 says names must behave the same either way: test both.

## Report format

    RUNNER ck-test test Probe @ <12 hex>: applied N accepted change(s) to a fresh copy of the revision; N rejected change(s) ignored; N deletion(s) ignored
      rejected: <path> (<reason>)
    BUILD FAILED (exit 1)
      error app/src/test/...:L:C <message>
      (redaction lists unavailable: <ErrorType>; messages withheld)
      (N diagnostic(s) in files you cannot see were omitted)
    TESTS: run N, failed N, skipped N
      FAIL <class part> > <test part>: <message>
          at <TestFile.kt>:<line>
          Caused by: <text>
      (N stack frame(s) in files you cannot see were omitted)

- Only some of these lines appear in a given run. `TESTS:` appears for `test` and `test-all` only (and not at all in the
  SPEC 17 case).
- FAIL lines start with 2 spaces; `at` and `Caused by:` lines with 6.
- Withheld name part: `‹withheld›`; withheld suffix: `[‹withheld›]`; unreadable results: `RESULTS UNREADABLE (this run does not
  count)`. These texts are proposals: keep each in one constant in your test.
- Placeholder for a hidden token in a message: `‹internal›` (U+2039, `internal`, U+203A).
- Withheld message: `message withheld (ref <runid>#<n>)`, n = number of the failing test in this run; or
  `message withheld (redaction lists unavailable)`.
- Messages are at most 400 characters; `Caused by` text at most 300.
- At most 120 lines of FAIL, `at` and `Caused by:` are printed, and at most 160 lines in all.
- Run id: `ck-test-YYYYMMDDTHHMMSSZ`, or `ck-test-YYYYMMDDTHHMMSSZ-<n>` (n = 2, 3, ...) when another run started in the same
  second. Each run has its own folder `<CK_RUN_RUNS>/<run id>/`; the unfiltered XML is in its `results/` subfolder. When you
  normalise run ids for a comparison, include the optional `-<n>`.

## Rules for trustworthy cases

An "X does not appear" assertion also passes when nothing was reported. In the same run, always check:

1. A `TESTS:` line with the expected counts, and the expected number of `FAIL` lines.
2. A positive control that is shown unchanged: class `Probe` with test `works`, both written literally in the agent's own
   test file (for example `class Probe { @Test fun works() {} }` in `agent/Probe.kt`). Put the control and the case under test
   in the same run (two `<testcase>` elements).
3. For line cases: compare `len(stdout.splitlines())` with the same run using harmless text, and check each line of
   `stdout.split("\n")` for the characters listed in SPEC "Terms" and tab (the line feeds that end lines are not counted).
   For the line cap (SPEC 13), make many rejected changes (for example 200 agent files that each break a file rule) and check
   that the `TESTS:` line is still there.
4. For SPEC 12: in the same run, a readable file declares the control name, and a hidden file in the workspace declares the
   name under test. Check also that the hidden name does appear in the unfiltered XML in the run folder (proof the case ran).

Make the text that must be absent distinctive: the XML `classname` and `name` under test should differ from the class given to
`test <ClassName>` (the header echoes it) and from any stack frame file name. Check the name positions of the FAIL line; search
the whole report only for text that has no other legitimate way in. Check stderr for tracebacks.

## Existing cases whose expectations change

Some existing cases in `sep/test_ck_run.py` expect a test name that their fixture never writes into a readable file (the
`breaks` cases and the H8 `revealingMethodName` control). Under SPEC 6 they would show `‹withheld›`. Do not edit an existing
case to make it pass: list each one, propose the fixture change (write the name into the readable file) and wait for the
owner's approval.

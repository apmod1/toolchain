# NOTES H10 REAL (writer G): real Gradle run for the H10 renderer

Nothing committed or pushed. THE WORKFLOW JOB HAS NEVER RUN ON GITHUB. Everything about GitHub Actions below is UNVERIFIED unless it says what I ran.
Scratch (outside the repo): /tmp/h10w (jars copied read-only from the owner's Gradle cache; my private Gradle homes are deleted).

## What I wrote (all in /home/vboxuser/ck-h10-ci/c3)
- `scripts/ci/h10real/project/`: Gradle project (Groovy DSL, `java` plugin, JUnit 4.13.2 through `gradle/libs.versions.toml`, copied from c4). Package `example.h10real`.
  - `src/main/.../Engine.java`: production file (its frames are "other files": they count as omitted).
  - `BasicTest` (compare failure, assertTrue, null message, NPE, failure inside Engine, suppressed + cause, one pass, one skip),
    `CapsTest` (14-deep recursion in the test file; test + Engine mixed frames; 5 causes; cause message of 460 chars; top message of 1000 chars),
    `MsgShapeTest` (18 tests: forged and harmless twin, for shapes Top / Copy / Nested, for LF / CR / CRLF),
    `LifecycleTest` (failing @After: two failure elements), `ClassLevelTest` (@BeforeClass: `classMethod`), `ZqHiddenNamesTest` (names used by check H).
  - Shapes: Top = forged text is the exception message; Copy = forged text is the message of a cause and `new RuntimeException(cause)` copies it verbatim into the top message (item 17);
    Nested = forged text in a cause, top message `outer message` (not a verbatim copy). Twin = same helper, same number of lines, same line-end characters, tabs in the same places,
    text "harmless ...". The fake frame lines carry `MsgShapeTest.java:9999` / `:9998` (the file is under 60 lines, so a real frame cannot carry them).
  - NOT kept from c4: the risky source set (cause cycle, throwing getMessage/toString, System.exit/halt). They test the listener, not H10 rules, and the cycle hangs the test JVM. The 10 minute `timeout` on every Test task is kept.
- `scripts/ci/h10real/accept_h10.py` (stdlib only). `select_java.sh` copied from c4 as it stands now (it already has the verifier's fix: Java version read from `java.specification.version`, so `JAVA_TOOL_OPTIONS` noise cannot fool it).
- `scripts/ci/h10real/setup_gradle.sh`: download of gradle-9.3.1-bin.zip, sha256 hard-coded (`b266d5ff...beaff06`, as given in the brief; I could not check it against Gradle, no network), mismatch exits 1.
- `scripts/ci/h10real/run_project.sh`: copies the project, fresh GRADLE_USER_HOME, `--no-daemon --console=plain --continue --no-build-cache --no-configuration-cache test`, 20 minute `timeout`, copies XML to `<out>/results`,
  records the Gradle exit code, exits 1 (with the last 60 lines of the log) when no `TEST-*.xml` exists.
- `.github/workflows/mutation-h10c.yml`: ONE new job `realgradle` appended at the end (needs verify, ubuntu-latest, contents read, timeout 45 min, no secrets, no CipherKey1 checkout). Steps: checkout (same pin as the file),
  download + verify Gradle, run the project, run accept_h10.py (exit code kept; Markdown appended to `$GITHUB_STEP_SUMMARY`, cut at 900000 bytes; exit with accept_h10's code), upload `h10real-out/` with `if: always()`, `overwrite: true`
  (same upload-artifact pin as the file, v7.0.2). No other third-party action. `git diff` shows only added lines; the other four jobs are unchanged. All values reaching the shell are runner paths (`$RUNNER_TEMP`) or file names I wrote.

## Checks of accept_h10.py and what each proves
Loading: as c4's accept.py (stubs sb_ws, role_hook, redact, handoff; renderer copied to `<scratch>/runner/ck_run.py`; `filter_results(resdir, ws, guard, ref, prod_names, rule)` returns 4 values, no `paths`).
CHOICE NOT IN THE BRIEF: the workspace holds the project's REAL test sources, not empty files, because `allowed_names` reads the words of the sources; with empty files every name would be `withheld`.
- S sanity: renderer failed/run counts = XML counts; every test meant to fail is in the XML; passes/skips are not failures; `splitlines()` of the rebuilt report = number of lines produced.
- P probes (a check must not pass vacuously): >10 visible frames, >3 causes, a cause over 300, a top message over 400 really exist in the XML; each forged test's RAW bytes hold the fake text followed by exactly its LF / CR / CRLF (char references count as the character).
- A every failure = FAIL + `at: ` + `causes: ` + `omitted frames: N`, in that order, nothing else, block count = failed testcases.
- R rows of 14 ordinary failures equal a MODEL computed from the same XML (frame shape from AMENDMENTS clarification, causes = column-0 `Caused by:` with dotted type). Numbers are computed, not constants.
- C caps spelled out: exactly 10 frames and the exact `(+N more)`; exactly 3 causes of 5; the long cause entry is exactly 300; FAIL-line message <= 400; no failure anywhere lists >10 frames or >3 causes.
- B-lines (all 9 pairs): forged and twin blocks have 4 `splitlines()` lines each (SPEC 15 / amendment 10).
- B-rows (Top and Copy, LF/CR/CRLF): signature (frame files, `(+N more)`, cause count and types, omitted) equals the twin's; none of `ForgedCause`, `MsgShapeTest.java:9999/9998` is in a row; the real test frame is listed (amendments 13, 17, 14).
  The signature leaves out frame line numbers and cause text on purpose: forged and twin methods sit on different lines and carry different words.
- B-nested (Nested, 3 eols): INFO with both rows, "fake text SHOWS in a row" or not; never FAIL (accepted limit, LIMITATIONS.md item 1). Line counts are still checked in B-lines.
- H names withheld: second render with `ZqHiddenNamesTest.java` removed from the workspace: its FAIL line has `‹withheld› > ‹withheld›`, `at: -`, omitted = old omitted + old listed frames; every other block unchanged.
- E (information): raw message attribute, type, first trace lines of the first 5 failures plus three forged ones (with raw file bytes), and the per-file table of literal CR / `&#13;` / `&#xD;` / `&#10;` / LF counts.
- Outputs `accept_h10.json` and `accept_h10.md`; exit 0 / 1 (a check failed) / 2 (setup: renderer will not load, no XML, no sources, unparsable XML).

## What I ran (local, one machine, Java 21 / Gradle 9.3.1, offline)
1. REAL Gradle 9.3.1 (`/opt/cktools/gradle/gradle-9.3.1`, JAVA_HOME=/opt/cktools/jdk, private GRADLE_USER_HOME in /tmp, `--offline --no-daemon`), JUnit 4.13.2 + hamcrest 1.3 jars copied from the owner's cache into /tmp and
   referenced by `files()` in a copy of build.gradle (the only change). 34 tests, 32 failed, 1 skipped, about 50 s. Six XML files. Never pointed at the owner's home. Done twice (once by hand, once through `run_project.sh` with a test-only wrapper that swaps the dependency line).
2. accept_h10.py with the candidate renderer (`sep/runner/ck_run.py` at 04c58c9 plus whatever is in the tree now) on both runs: S, A, P, R, C, B-lines, B-rows, H all PASS; B-nested INFO x3: fake text shows in the cause row and the `at:` row in all three eols; exit 0.
3. Real Gradle facts seen (local, UNVERIFIED on CI): the message ATTRIBUTE keeps `&#13;`, `&#10;`, `&#9;` as character references (so the XML reader gives real CR / CRLF / LF back inside the attribute); the trace BODY has LITERAL CR bytes (48 in MsgShapeTest.xml) which the XML parser turns into LF, so CR, CRLF and LF variants reach the renderer as LF in the body and as three different line ends in the attribute;
   message attribute = class name + ": " + getMessage (bare class name for `new AssertionError()`); the cause-line text for a wrapper (`new RuntimeException(cause)`) is `java.lang.RuntimeException: java.lang.IllegalStateException: ...`. Top-copy and nested-copy skips matched in all 3 eols x Top/Copy on this real data.
4. Mutants of the renderer, in /tmp/h10w/mut copies (each anchor matched exactly once), run through accept_h10.py: every one gives exit 1:
   cause cap 4 (R and C fail), frames cap 11 (R and C fail), top-copy skip off (B-rows fails), line ends compared literally (B-rows fails: the Cr/Crlf Top cases show the fake text), rows not always printed (A, C, B-lines, H fail),
   plus an extra one: nested-copy skip off (B-rows fails). None was equivalent.
5. `py_compile` on accept_h10.py, `bash -n` on the three scripts, `yaml.safe_load` of the workflow (5 jobs, new one has 5 steps), `git diff` of the workflow: 52 added lines, none removed.
6. The accept step's bash text, extracted from the YAML, run locally with RUNNER_TEMP and GITHUB_STEP_SUMMARY set: exit 0 on the real results, 1 with a mutant renderer, 2 on an empty results folder; the summary file received the Markdown.

## What I could not check
- The workflow has never run: not YAML semantics on GitHub, not `overwrite: true` or the path with `${{ runner.temp }}` for upload-artifact v7.0.2, not the 1 MiB step-summary limit (I cut at 900000 bytes), not that the job's `needs: verify` is satisfied (FROZEN.txt is the coordinator's).
- The Gradle download and its sha256 (no network); mavenCentral resolution of junit 4.13.2 / hamcrest 1.3 (UNVERIFIED: the real job needs it; the local run used jars); Java on ubuntu-latest (`JAVA_HOME_21_X64` / `_17_X64` exist: UNVERIFIED, select_java.sh falls back to the java on PATH if >= 17, else exit 2).
- shellcheck and actionlint are not installed (not run). Gradle's XML shape on another Java version (stack traces differ; nothing is hard-coded, but the frame counts and the 42 "omitted" will differ).
- The no-summary branch of the accept step (accept_h10 crashing before writing the Markdown) was not exercised.
- The brief's "failures in classes whose names are not in any readable source": done as check H (a missing file in the workspace), not as a separate Java class that Gradle compiles from a hidden source.

## Gaps and things to know
- A FAIL in B-rows or C on CI is a real finding about the renderer or about Gradle's XML on that runner, not necessarily a project bug: P says whether the probes held.
- R compares only ordinary single-line-message failures; ComparisonFailure message forms with `<[...]>` are fine, multi-line messages are only exercised in MsgShapeTest.
- The Nested INFO rows show the accepted limit with real data: fake `com.fake.ForgedCause: boom` is shown in `causes:` and two fake frames in `at:` (omitted is unchanged at 42).
- `run_project.sh` copies `build/test-results/test` including its `binary` folder; harmless, only larger artifact.

## Files created or changed
.github/workflows/mutation-h10c.yml (job `realgradle` appended)
scripts/ci/h10real/{accept_h10.py,select_java.sh,setup_gradle.sh,run_project.sh}
scripts/ci/h10real/project/{settings.gradle,build.gradle,gradle/libs.versions.toml}
scripts/ci/h10real/project/src/main/java/example/h10real/Engine.java
scripts/ci/h10real/project/src/test/java/example/h10real/{BasicTest,CapsTest,MsgShapeTest,LifecycleTest,ClassLevelTest,ZqHiddenNamesTest}.java
/home/vboxuser/ck-h10-round3/NOTES_H10_REAL.md

## Round 2 (verifier G fix list)
Changes: new check F (FAIL line == `FAIL cls > test: ` + flattened message attribute cut at 400, for every failure); new Java class `TraceShapeTest` (real traces with `setStackTrace`: one visible frame and omitted 0; an empty trace giving `at: -` and omitted 0;
a cause whose `toString()` is `NoDotType: hello`, a real trace line `Caused by: NoDotType: hello` with no package, which must be ignored; model expectations computed from the XML, plus probes that these shapes are really in the XML);
Markdown section "What this run does and does not exercise"; accept_h10.py catch-all (an uncaught exception gives exit 2 and a Markdown/JSON with the traceback; tested with the verifier's x_raise renderer: rc 2); table headers no longer contain entity text;
workflow job `realgradle`: step timeouts (Gradle step 25 min, accept step 10 min) and one sentence about the fifth job in the header comment (this replaced one existing comment line, no job line changed).
Note: /tmp/h10vg/acc_patched.py did not exist; F was written from the description.
Ran: py_compile, bash -n (3 scripts), yaml parse; a fresh real offline Gradle 9.3.1 run via run_project.sh (37 tests, 35 failed, 1 skipped; private home deleted afterwards); accept_h10.py with the candidate: S, A, P, R, C, F, B-lines, B-rows, H PASS, B-nested INFO x3, exit 0.
Verifier's 32 mutants (mk.py + mk2.py) on those real results: 27 killed, 5 survived (judged by the status in accept_h10.json, not by grep). Killed by: cause caps (R, C), frame caps and `(+N more)` (R, C), top/nested copy skips and tail fallback (B-rows), rows not always printed and omitted off by one (A/R/B-lines/H), FAIL line cuts and multiline/first-line (F, C), 300 cut (R, C), names (H), production frames (R, H), no-dot type (R).
Survivors, with reasons:
- m07 (eol join LF only) and m08 (nested-copy first-line-only rule off): equivalent ON REAL XML. m07 keeps the tolerant split of the message but joins the pieces with LF only; the body the XML parser returns has only LF (Gradle writes literal CR in the body and the parser normalises it), so LF-joined patterns match exactly as before. m08 only matters when the copy spans lines and the body holds the break; with the body normalised the same argument applies to the CR/CRLF forms. The attribute keeps CR/CRLF as character references and is split tolerantly in both versions. Plainly: a green run does NOT prove the CR/CRLF rules on the body; the stub-XML suites do. This is also written into the Markdown summary.
- m11 (one_line skipped on cause lines) and m21 (cause entry unflattened): masked by `main()`'s final `one_line` flatten, which this script does not run (it calls `filter_results` only). Not catchable at this level; the stub suites test it through main.
- n28 (`causes[-3:]`): provably equivalent: `causes` never holds more than 3 entries (the cap is applied when appending), so the last 3 are all.
Not exercised (also in the Markdown): main()'s own caps (30 blocks, 160 lines).

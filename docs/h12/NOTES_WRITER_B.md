# Writer B notes (CI verification of H12)

Nothing committed or pushed. Nothing outside this checkout was touched except scratch files in /tmp/h12w (new folder). No sudo.
THE WORKFLOW HAS NEVER RUN. Everything about GitHub Actions below is UNVERIFIED unless it says what I ran.

## What I wrote
- `scripts/ci/structured/project/`: Gradle project (Groovy DSL, `java` plugin, JUnit 4.13.2 from `gradle/libs.versions.toml`, same version as refs app-libs).
  `src/main` has `Engine.java` (production file name for frames/omitted counts). `src/test` has the failing classes (one per theme, package `example.h12`),
  `src/risky` has the classes that may kill or hang a JVM, each with its own Gradle task (`testCycle`, `testBrokenMessage`, `testBrokenToString`,
  `testExit`, `testHalt`) so a crash cannot swallow the plain `test` task's results. The list of cases and expectations is in `scripts/ci/structured/README.md`.
- `scripts/ci/structured/accept.py`: loads the real `filter_results` with stub modules, renders each results folder with the JSON and with it removed, checks, writes
  `accept.json` and `accept.md`. Exit 0 / 1 (a real check failed) / 2 (setup problem: renderer will not load, nothing to render).
- `scripts/ci/structured/{setup_gradle.sh,select_java.sh,run_project.sh,run_suites.sh}`: the workflow's logic lives in scripts (so `bash -n` can check it).
- `.github/workflows/structured-h12.yml`.
- `scripts/ci/structured/README.md`.

## What each check means (accept.py)
- S: the renderer interface behaves: one `paths` entry per FAIL group; with the JSON removed every path is "text"; both renderings have the same number of failures.
- A: path EXPECTATION per case (TABLE). Information only, never a failure. Marked as a guess in the report and in the README.
- B1: forged-nested, with data: the cause row has no `ForgedCause`, the `at:` row has no `ForgedNestedTest.java:98/99`. FAIL if shown. B1 also FAILS when a ForgedNestedTest
  test has no FAIL group although the class is in the folder, or when no folder contains the class at all (otherwise the check would pass for nothing). Added after the local runs; tested only on the draft fixtures (which lack forgedCrlf, so it fires) and on a folder without the class.
- B2: forged-nested, text path: the fake cause or frame IS shown (proves the probe sees the problem). Strict for LF; CR and CRLF are NOTE if not visible.
- B3: forged-nested, with data: the real cause (`IllegalStateException`) still shows.
- C: every other case: FAIL line, `at`, `causes`, `omitted frames` equal between the paths, except the rows DESIGN section 5 allows for that case (`allow` in TABLE).
  The three hostile-exception classes (cycle, throwing getMessage, throwing toString) are compared but only reported (INFO).
- P: PassingAndSkippedTest has no FAIL group.
- E (with `--plain`): the failed testcases (class, test, tag, type, message) are equal between the run with and without the init script.
- M (information): a test the table expects to fail has no FAIL group.
- D (information): raw XML `type`/`message`, raw JSON `dtype`/`dmsg`/`top.type`/`top.message`/`top.str` for the first 8 failures; a table of which JSON field the XML message equals for
  every failure; line-end bytes found in each raw XML file.

## What I ran, and the results
1. javac (JDK 21 in /opt/cktools/jdk, JUnit 4.13.2 + hamcrest 1.3 jars read from /media/temp_storage/gradle-home-owner/caches/modules-2, read only, output in /tmp): all Java files compile.
2. py_compile on accept.py, `bash -n` on the four scripts, yaml.safe_load of the workflow: all fine. shellcheck is not installed (not run). actionlint is not installed (not run).
3. accept.py against the draft's fixtures (renamed to my class names, draft renderer with a test-only `paths` shim in /tmp): all checks pass; with the ORIGINAL renderer B1 fails (so
   the check bites); a missing results folder exits 2; `--plain` check E passes.
4. A REAL Gradle 9.3.1 run, offline, in /tmp: `/opt/cktools/gradle/gradle-9.3.1` with its OWN new GRADLE_USER_HOME (/tmp/h12w/gh), not the owner's Gradle home; the only change to the project
   copy was `libs.junit` -> `files(<the two jars>)` because there is no network. With Writer A's listener as it stood at that time and Writer A's ck_run.py as it stood at that time, with and
   without `-I`. What this showed (these are LOCAL observations, one machine, Java 21, not CI):
   - the listener fires; `ck-failures.json` is next to the XML of every task that ran (also for `testExit` and `testHalt`, with an empty record list);
   - the XML `message` attribute is `<type>: <getMessage()>` (for example `java.lang.AssertionError: body failed first`), not the bare message; JSON `dmsg` is the bare message. Raw XML `message` equals `top.type + ": " + top.message` for the plain cases;
     for a custom `toString()` the renderer reported "matched on toString" / "matched on type: message" depending on the exception;
   - a test and its `@After` both failing gives TWO `<failure>` elements in one testcase; `@BeforeClass` arrives as test `classMethod`, a bad class as `initializationError`, and Writer A's code took the structured path for both;
   - literal CR bytes are written in the XML (6 in ForgedNestedTest.xml, no `&#13;`), so a CR variant reaches the XML reader as a plain line end;
   - JVM kill: `System.exit` and `Runtime.halt` tests are listed in the XML as SKIPPED, no failure row; the Gradle task fails with "Process 'Gradle Test Executor N' finished with non-zero exit value";
   - the cause-cycle test HANGS the test JVM (100% CPU for 2+ minutes until I killed it; Gradle's task `timeout` of 2 minutes ended it cleanly in a second run). I added `timeout` to every Test task for that reason;
   - first real bug caught by that run: `dependencies { riskyImplementation ... }` before the `sourceSets { risky }` block fails ("Could not find method riskyImplementation()"); fixed by moving the block.
   - `gradle tasks --all` on the unmodified project (version catalog included) configures fine offline; dependency download from mavenCentral was NOT tested.
5. accept.py on that real output (renderer = Writer A's ck_run.py at that time; 2 FAIL before I exempted the hostile classes, 1 FAIL after: see the section on post-hoc changes): B1 3/3 PASS, B2 3/3 PASS (also CR, CRLF), B3 3/3 PASS, E PASS in all six task folders, S PASS.
   The remaining C FAIL is a real finding, and the FIRST CI RUN IS EXPECTED TO GO RED BECAUSE OF IT (accept.py exits 1, the job fails): `CustomToStringTest.customFormAsCause`: with data the cause row shows `example.h12.CustomToStringTest$OddForms: message-form` (getMessage), the text path shows `-` (the old
   parser reads `toString()` = `ToStringForm<custom>` and ignores a type without a package). Not in DESIGN section 5. Left as FAIL on purpose; the owner may decide it is acceptable and add it to `allow`.
   Information from the same run: `BeforeClassFailureTest.classMethod` and `InitializationErrorTest.initializationError` took the structured path (my table expected "text"); `CustomToStringTest.nullMessageCustomString` and
   `BrokenMessageTest` took the text path ("message mismatch"). The table has NOT been changed to match, on purpose (see below); the Parameterized names are 0-based (`checkValue[1]`, `[2]` fail), which I did correct.
6. run_project.sh and the bash flow of the workflow steps with a fake `gradle` script (JAVA_HOME_21_X64 set to the local JDK): the XML/JSON presence logic works, and the "no JSON" case exits 1.
7. run_suites.sh, twice, with HOME=/tmp/h12w/home (so the `~/toolchain` symlink was made there, not in the real home): once in my normal shell, once under `env -i HOME=... PATH=/usr/bin:/bin SEP_GIT_DIR=/nonexistent/none/.git`
   (so nothing leaks in from my shell and the default CipherKey1 git dir cannot be used silently; the folder /home/vboxuser/CipherKey1 DOES exist on this machine and I could not hide it, so this is an approximation of CI).
   Both times: test_ck_structured.py, test_ck_run.py, test_ck_names.py, test_h10_round3.py, test_h10_blind.py all exit 0. test_frames.py not run (needs CipherKey1). The suites ran on Writer A's tree as it stood at that time.
8. After the last edit of accept.py and the notes: py_compile, `bash -n` of all four scripts and yaml.safe_load of the workflow again OK; accept.py re-run on the real local output (exit 1 from the customFormAsCause check, as described).

## Changes I made AFTER seeing real results (so they are not pre-registered)
- `cmp="info"` for CauseCycleTest, BrokenMessageTest, BrokenToStringTest (rows are reported, not compared strictly). Added after BrokenToStringTest failed check C. This is a post-hoc choice.
  The difference itself is an observation for the owner: for `BrokenToStringTest.toStringThrows` the text path shows `at: BrokenToStringTest.java:13` (the line INSIDE the throwing `toString()`), cause
  `java.lang.IllegalStateException: toString exploded`, omitted 56; with data it shows `at: BrokenToStringTest.java:19` (the line that threw the test's exception), causes `-`, omitted 42. So on the text path an
  exception thrown by `toString()` while Gradle wrote the trace is reported instead of the thrown one; the structured path reports the thrown one. (Reading of the rows only; I did not read the XML trace by hand.)
- Parameterized names: the table said `[2]`, `[3]`; the real names are 0-based, `[1]` and `[2]` fail. Corrected.
- Check D first printed `json top.str : null` because it read the draft's key `str`. The real JSON (schema `"v": 2`) keeps the toString form in the failure-level key `ts` (with `ts_len`, `ts_sha`), and `dmsg_len`, `dmsg_sha`,
  `message_len`, `message_sha`. D now reads every string field of the failure and top node by name, prints the key lists, and says which field the XML message equals. On the local run the XML message equals `failure.ts`
  (and `type + ": " + message`), i.e. `Throwable.toString()` of the exception, except where `toString()` is custom or throws. Writer A may rename keys again: D prints the keys it found, so a rename shows in the report.
- B1 got the "vacuous" failure described above.
- Everything else in TABLE (the path expectations) was NOT changed after seeing results, although two of them were wrong locally (class-level failures took the structured path; custom-toString and throwing-getMessage cases took the text path).

## Cases that are NOT covered by the local run
- Cause cycle: the test JVM hangs, so Gradle's 2 minute task timeout ended it; the XML lists the test as SKIPPED, there is no failure, and the listener's cycle guard was never exercised. The same hang happened WITHOUT the init script
  (`run-plain.log`: "Requesting stop of task ':testCycle' as it has exceeded its configured timeout of 2m", "Timeout has been exceeded"), so it comes from JUnit/Gradle (the spinning process was the test worker JVM), not from the listener.
  On CI this case will show only a 2 minute wait and a SKIPPED test. To exercise the cycle guard another way of building the cycle is needed (for example a cycle only through `getCause()` overrides without `initCause`).
- JVM kill (`System.exit`, `Runtime.halt`): only the "listed as skipped, no failure row" outcome was seen; nothing structured exists for it.

## What I could not check
- The workflow was never run: not the YAML semantics on GitHub (only that it parses), not the action pins (reused from `04c58c9:.github/workflows/mutation-h10c.yml`: checkout `d23441a4...` v6, upload-artifact `cf430e03...` v7.0.2),
  not `include-hidden-files: true` on upload-artifact v7.0.2 (an input I know from v4.4+; UNVERIFIED for this pin), not `$GITHUB_STEP_SUMMARY` size handling (I cut accept.md at 700000 bytes; the limit is 1 MiB per step, UNVERIFIED).
- The Gradle download and its sha256: TOOLCHAIN.md has the checksum (`b266d5ff6b90eada6dc3b20cb090e3731302e553a27c5d3e4df1f0d76beaff06`, "published by the vendor"); the script reads it from TOOLCHAIN.md at run time. I had no network and did not verify it against services.gradle.org.
- Java on ubuntu-latest: UNVERIFIED that `JAVA_HOME_21_X64` / `JAVA_HOME_17_X64` exist (from memory of the runner-images docs). `select_java.sh` tries 21, then 17, then the `java` on PATH if it is 17 or newer, otherwise fails. The Java version used is printed in the log.
- mavenCentral resolution of junit 4.13.2 and hamcrest-core 1.3 in the runner (only ever resolved here from jars).
- Whether the suites pass on the CI machine (Python version, no CipherKey1): only approximated, see item 7.
- `test_frames.py` is NOT run (needs the CipherKey1 revision 747ed8f via a secret). `test_h10_deep.py` is not in the list (it needs SEP_BASELINE; not requested).
- Android/AGP behaviour; the real redaction, role hook, handoff (stubbed in accept.py).
- Timing: the full local Gradle run takes about 3 minutes per run with the 2 minute cycle timeout; CI time unknown (job limit 90 minutes, steps 30/30/60).

## Choices not covered by DECISIONS_H12.md
- Risky classes in a separate source set with one Gradle task each; `test` stays plain. Reason: a hang or crash must not cost the main results (it does happen: see above).
- Added two extra cases beyond the list: EmptyCauseMessageTest (DESIGN 5a) and InitializationErrorTest (class-level failure besides @BeforeClass).
- Separate BrokenMessage and BrokenToString classes and a per-task Gradle `timeout` (10 minutes for all, 2 for risky).
- Path expectations are written down BEFORE reading any real result and left as guesses, so the first CI report shows which guesses were wrong. I did not tune them to my local run.
- Real test sources are copied into the renderer's workspace (not empty files) so class and test names are allowed names and appear in the rows; the project's `src/main` file names are `prod_names`.
- The workflow does not fail on a failing Gradle run but fails when no XML/JSON exists; accept.py and the suites run with `continue-on-error`, and the last step fails the job if any of the four main steps did not succeed (a skipped step counts as not succeeded).
- The python suites are not compared to a baseline (no second checkout), unlike the round-3 workflow; they must simply pass. A suite file that does not exist is recorded as ABSENT and is not a failure.
- The Gradle run is done on a copy of the project in `$RUNNER_TEMP`, so the checkout stays clean; Gradle user home is a fresh folder in `$RUNNER_TEMP`.
- accept.py's exit code 1 also covers check C on cases outside DESIGN section 5 (as asked); the first real run may therefore exit 1.

## Gaps and things to know
- No FROZEN.txt exists in this branch, so the workflow only prints the sha256 of the listener, renderer and accept.py (job summary "Inputs") instead of comparing them with a pinned list.
- `run_suites.sh` replaces `$HOME/toolchain` with a symlink to the checkout (as the round-3 workflow did). Never run it locally with a real HOME.
- accept.py parses lines of the form `FAIL <class> > <test>: ...` plus the three rows with the exact prefixes `at: `, `causes: `, `omitted frames: `; a change of those texts in the renderer shows up as S/C failures or empty rows.

## Files created
.github/workflows/structured-h12.yml
NOTES_WRITER_B.md
scripts/ci/structured/README.md
scripts/ci/structured/accept.py
scripts/ci/structured/setup_gradle.sh
scripts/ci/structured/select_java.sh
scripts/ci/structured/run_project.sh
scripts/ci/structured/run_suites.sh
scripts/ci/structured/project/{settings.gradle,build.gradle,gradle/libs.versions.toml}
scripts/ci/structured/project/src/main/java/example/h12/Engine.java
scripts/ci/structured/project/src/test/java/example/h12/{AfterBothFailTest,ArrayAssertTest,BeforeClassFailureTest,CustomExceptionTest,CustomToStringTest,DeepStackTest,EmptyCauseMessageTest,FixtureProblem,ForgedNestedTest,HugeMessageTest,InitializationErrorTest,ParameterizedFailTest,PassingAndSkippedTest,PlainAssertEqualsTest,SuppressedTest,WrapperCauseTest}.java
scripts/ci/structured/project/src/risky/java/example/h12/risky/{BrokenMessageTest,BrokenToStringTest,CauseCycleTest,ExitKillTest,HaltKillTest}.java
(scratch only, outside the repo: /tmp/h12w)

## Round 2: verifier fixes (report /tmp/h12v2/REPORT.md); each point was reproduced or read before changing
1. accept.py can no longer pass vacuously: constant `OBSERVED_STRUCTURED` (cases seen structured in two independent real runs, mine and the verifier's; comment says so). With the JSON present each must be structured, else check A is a FAIL.
   New check `A-min`: at least `MIN_STRUCTURED` = 28 of the failures of the `test` task structured (real: 32 of 33 now). A renderer without a `paths` parameter is now an A FAIL. Unlisted cases stay INFO.
2. `ALLOW` is per test and per row: `EmptyCauseMessageTest.emptyMessage` causes, and `CustomToStringTest.customFormAsCause` causes (difference (d)). Allowed differences are INFO with both values, never PASS. README lists (d).
3. No class-level `allow` any more. WrapperCauseTest and DeepStackTest are compared strictly. DeepStackTest is a FAIL today on purpose (real run, current renderer/listener: deepInProductionCode `at: -` vs `DeepStackTest.java:14`, omitted 444 vs 443;
   deepInTestCode omitted 94 vs 42; deepCause loses the second `at` frame).
4. run_project.sh prints `tail -n 60` of the Gradle log when no XML exists. 5. Workflow accept step: `rc=0` first and `python3 ... || rc=$?`, so diagnostics print under `bash -e`.
6. TABLE/README path notes corrected (class-level cases structured; nullMessageCustomString and BrokenMessageTest text, "message mismatch" a known limitation; XML message = class name + ": " + getMessage(); JSON key `ts`).
7. run_suites.sh: exits 2 unless GITHUB_ACTIONS=true, exits 2 if $HOME/toolchain exists or is a link.
8. Nits: `overwrite: true`; step renamed (nothing is frozen, it prints hashes); suites per-suite timeout 11 min (5 x 11 < 60 step); select_java.sh reads `java.specification.version` from `-XshowSettings:properties` (not fooled by JAVA_TOOL_OPTIONS); the
   raw-XML table headers no longer contain entity text; B1 says "JSON ABSENT (text path only)" when it is.
9. New INFO row J for the exit, halt and cycle tasks: the listener wrote complete:true with no records (listener not touched).

What I ran for this round (all local, one machine):
- py_compile, bash -n (four scripts), yaml.safe_load: OK. select_java.sh with JAVA_TOOL_OPTIONS set: accepted Java 21 (before: first line was "Picked up"). 
- run_suites.sh: refused without GITHUB_ACTIONS (rc 2); refused with an existing HOME/toolchain (rc 2); with GITHUB_ACTIONS=true and a fresh empty HOME it created the link and started test_ck_structured.py (stopped by my 25 s timeout). The full suite run was not repeated after this edit
  (earlier results unchanged; the edit only adds guards and a shorter per-suite timeout). The guard test used throw-away HOMEs under /tmp/h12w; the real ~/toolchain was never given to the script.
- Fresh real offline Gradle run (init and plain, private GRADLE_USER_HOME under /tmp), then accept.py with --plain: 3 FAIL, all DeepStackTest (known finding); customFormAsCause now INFO; A-min PASS 32 of 33; B1/B2/B3 and E pass; J rows for testCycle/testExit/testHalt.
- Verifier mutants on accept.py: a (cause cap 2) now noticed (4 FAIL vs 3); b noticed (6 FAIL); f (structured only for Forged*) noticed (30 FAIL; before: exit 0). e (cut frames not added to omitted): its values differ (omitted 342/0/300 vs 363/42/443) but the FAIL count equals the
  current one because DeepStackTest already fails; it will only become distinguishable by count when Writer A fixes the omitted count. Honest status: e is "visible in the values", not independently caught today.
Not checked: anything on GitHub (the workflow still never ran); that the runner has no $HOME/toolchain (assumed, UNVERIFIED); the vendor sha256; mavenCentral resolution.

## Round 3 (verifier 2, second report /tmp/h12v2/REPORT2.md)
Changed (accept.py, project, README, run_project.sh only):
1. Golden checks G-at / G-omit / G-cover, computed from the XML trace of each failure (not from the other path, not Java-version dependent), on both renderings: `at:` has min(10, visible) entries and ends with `(+N more)`, N = visible - 10, only when more than
   10 are visible; the omitted count = frame lines of the trace not in a visible file (visible = project test sources minus production files). Forged cases skipped (fake frame lines in the message); hostile classes INFO. G-cover needs at least 3 failures with more than 10 visible frames.
   New class `HugeTraceTest`: StackOverflowError (1024 frames, structured), four chained causes using two different recursive methods so Java prints all of them (2448 frames in the XML, structured), a hand-made 1500-frame trace (over the listener cap: text, "record is partial").
   Compiled with javac; real offline Gradle run: all three fail as intended and all golden checks pass. My first version of the wrapped case printed only 645 frames (causes shared their tails, Java elides them): fixed by the second method.
2. B0: accept.py asserts the forged tokens occur in ForgedNestedTest.java (tested with a changed token: B0 FAIL, exit 1). The J row prints `no_records_for_failed_task`.
3. run_project.sh passes `--no-configuration-cache`. If ck-failures.json is absent for the `test` task, ONE failure (A-json) with the likely cause is reported; per-case A, B1, B3, A-min are SKIPPED then (tested by deleting the JSON: 1 FAIL instead of ~36).
4. Stale text fixed: OBSERVED_TEXT is only BrokenMessageTest ("record is partial"); nullMessageCustomString has no expectation (text with listener 1, structured with listener 2); DeepStackTest "FAILS on purpose" removed (rows are equal now); README updated.
Ran: py_compile, bash -n, yaml parse OK. Fresh real offline Gradle runs (init and plain, private GRADLE_USER_HOME in /tmp, jars from the owner's cache read only; now with --no-configuration-cache): accept.py exit 0, 0 FAIL, 226 PASS (before adding the second dive method), 0 FAIL, 208 PASS on the final `test` task rerun.
Mutants of the current renderer, each through accept.py (exit 1 = caught): cause cap 2 caught (2 FAIL); `at` cap 9 caught (8); cap 5 caught (8); omitted +2 per unseen frame caught (62); `paths` not filled caught (39); structured only for ForgedNestedTest caught (30).
NOT caught, provably equivalent today: "cut frames not added to omitted" (two variants: `dropped = 0` and `cut = 0` in sf_frames). Reason: the listener marks every node it cut as `partial`, and the renderer sends a partial record to the text path, so sf_frames never sees a cut node.
The hand-made 1500-frame case confirms this (text path, record is partial). The cut arithmetic is dead code under the current listener; if partial records are ever used, the golden checks will catch it (omitted from the XML).
Not checked: GitHub itself; the Gradle checksum (the coordinator does it); Maven Central; the Python suites were not re-run this round (no sep/ change and my edits do not touch them).

## Round 4 (verifier 1, listener guards on real Gradle)
Added (scripts/ci/structured and .github only; no sep/ file touched):
- Source set `budget` with tasks `testChains` (ChainTest: chain25 = 25 causes, about 22570 frame lines in the XML, over MAX_FAILURE_FRAMES 20000; chain3 = 3 causes, 2748), `testBudget` (BudgetTest: five failures of 20 causes, 18065 XML frame lines each, cumulative 90325, over MAX_TASK_FRAMES 60000)
  and `testPass` (PassOnlyTest, everything passes). Own tasks so that the per-task budget of one case cannot turn the others partial. `NullMessageTest` and `MixedTest` are in the plain `test` task. run_project.sh runs the three new tasks.
- accept.py `--listener FILE` (the workflow passes the repo's listener): MAX_FRAMES, MAX_FAILURE_FRAMES, MAX_TASK_FRAMES are READ from that file (named constants; exit 2 if one cannot be read). BG: chain25 must be partial/text; chain3 structured; BudgetTest failures whose cumulative XML frame lines exceed
  MAX_TASK_FRAMES must be partial/text (the listener charges full node traces, the XML omits shared frames, so structured is demanded only inside a 10 % margin, no expectation in between); BG-setup fails if a case does not exercise its budget. Expectations come from the XML and the constants, never from the other path.
- X / X-null: `xm` = dtype + ": " + dmsg (the bare type when the message is null), equal to the XML message attribute (by length and hash when long); NullMessageTest.nullMessageTop: XML message = bare type, xm = bare type, no ": null".
  F: `no_records_for_failed_task` present (True, no records) exactly for testExit/testHalt/testCycle, ABSENT everywhere else (testPass, test, tasks whose failures all produced records). M-mode: ck-failures.json is 644 (SKIP if the file system shows 777). T: no `.ck-failures*.tmp` left.
- J row prints the renderer source's mention of the flag (line numbers; a reason in failure_paths is not visible for tasks without failure rows, I print only what the source mentions: UNVERIFIED how Writer A's final record looks).
Ran: syntax checks OK; fresh real offline Gradle run (init and plain, private GRADLE_USER_HOME, jars read-only copies) of all 9 tasks (about 3 min each): accept.py exit 0, 0 FAIL, 322 PASS with --plain. JSON sizes: test 854 KB, testChains 1.7 MB, testBudget 4.4 MB (renderer limit SF_MAX_BYTES 8 MB).
Real observation: budget1-3 structured (cumulative XML 18065, 36130, 54195), budget4-5 and chain25 partial -> text ("record is partial"), chain3 structured; flag present only for exit, halt, cycle.
Listener mutants (copy of the listener per mutant, one real Gradle run each of test, testChains, testBudget, testPass, then accept.py with the REAL listener's constants): ALL killed (exit 1), none equivalent:
R03 MAX_FRAMES 300 (7 FAIL), R04 long trace not partial (3), R05 failure budget 2e9 (1), R06 task budget 2e9 (2), R22 task budget never charged (2), R09 xm without the space (86), R10 xm `type: null` (7), R11 flag also for a passing task (1), plus Rmode (mode rw-------) (4).
Not checked: GitHub; Maven Central; the workflow's total run time with three more tasks (locally the Gradle run is about 3 minutes); the suites were not re-run.

# H12 structured-failure check (throw-away branch `ci/structured-h12`)

Run by `.github/workflows/structured-h12.yml` (push to that branch, or `workflow_dispatch`). No secret, no other repository.

## What a green run proves
With a real Gradle 9.3.1 and real failing JUnit 4 tests (`project/`), on the Java of the ubuntu-latest image:
- the listener `sep/ckrunner/ck-structured-failures.init.gradle` fires and writes `ck-failures.json` next to the `TEST-*.xml` of the plain `test` task;
- the real `filter_results` of `sep/runner/ck_run.py`, fed with those real files, takes the path (structured or text) that `accept.py` reports for every failure;
- the forged-nested cases (fake `Caused by:` and `at ...java:99` inside a cause message, LF, CR, CRLF) show NO fake cause and NO fake frame
  with the JSON present, and DO show them with the JSON removed (so the probe can see the problem);
- every other case renders the same rows on both paths, except the differences DESIGN.md section 5 lists;
- the init script does not change the XML (run with and without it are compared);
- the repo's python suites that need no secret pass (`test_ck_structured.py` if present, `test_ck_run.py`, `test_ck_names.py`,
  `test_h10_round3.py`, `test_h10_blind.py`).

The report (`accept.md`, also in the job's step summary and in the artifact `structured-h12`) additionally shows, as information, which message form
Gradle puts in the XML `message` attribute (it prints the raw XML attributes and the raw JSON `dmsg`/`str`, and which JSON field the XML equals),
whether class-level failures (`@BeforeClass`, `initializationError`) arrive, and which path each failure took.

## What it cannot prove
- Anything about the real project (Android, AGP `testDebugUnitTest`, Kotlin): this is a plain Java project.
- The real redaction, role hook, workspace rules and `handoff.copy_results`: `accept.py` replaces `sb_ws`, `role_hook`, `redact`, `handoff` by stubs
  (nothing is redacted, every test file is readable). The rows are the renderer's own, the redaction is not exercised.
- A hostile test (DESIGN.md section 2/4): the exception object is built by test code. The forged cases here are message TEXT only.
- The build user / ckrunner separation, the root-owned install, the Gradle script cache, the survivor check.
- `test_frames.py` (it needs the CipherKey1 checkout and so a secret) is not run.
- The path expectations in `accept.py` (TABLE) are guesses written before any real run. A differing path is printed as information and never fails
  the run; the first real report is what corrects the table.
- The workflow itself was never run when it was written (no GitHub login). Every statement about GitHub or Gradle behaviour in these files that
  is not marked checked is UNVERIFIED.

## Cases (`project/`, package `example.h12`; `risky/` has one Gradle task per class so a crash cannot swallow the others)
Path expectation = what `accept.py` expects of the renderer when the JSON is present (EXPECTATION, to be corrected by the first real run).

| class (tests) | what it throws | expected path |
|---|---|---|
| PlainAssertEqualsTest (withMessage, withoutMessage, multiLineMessage) | `assertEquals`, `fail` with a two-line message | structured |
| ArrayAssertTest (intArraysDiffer, lengthsDiffer) | `assertArrayEquals` (ArrayComparisonFailure) | structured |
| ForgedNestedTest (forgedLf, forgedCr, forgedCrlf) | cause message with fake `Caused by: com.fake.ForgedCause` and fake `ForgedNestedTest.java:99` frames | structured, fake text NOT in rows (check B1); text path shows it (B2, strict for LF) |
| WrapperCauseTest (3) | `RuntimeException(cause)`, 3 and 5 levels | structured; rows equal (compared strictly) |
| EmptyCauseMessageTest (2) | cause with empty / null message (extra case) | structured; `causes` of `emptyMessage` only may differ (DESIGN 5a, reported as INFO) |
| CustomExceptionTest (3) | exception classes defined in the test sources: nested, nested as cause, top level | structured |
| CustomToStringTest (4) | `getMessage()` differs from `toString()`; null message; two-line `toString()` | structured. `nullMessageCustomString` has no expectation (text with the first listener, "message mismatch"; structured with the second). `customFormAsCause`: accepted difference (d) below |
| SuppressedTest (2) | suppressed exceptions, one with its own cause; suppressed plus cause | structured |
| DeepStackTest (3) | more than 300 frames: in production code, in test code, as a cause | structured; rows equal on both paths (compared strictly), plus the golden checks G-at / G-omit |
| HugeTraceTest (3) | StackOverflowError (1024 frames); four chained causes (more than 1024 frames in all); a hand-made 1500-frame trace | no path expectation (the 1500-frame node is over the listener cap: partial, text expected); G-at / G-omit apply |
| HugeMessageTest (3) | messages over 8000 characters (top, cause, multi-line) | structured (D3: length and hash) |
| BeforeClassFailureTest (classMethod) | `@BeforeClass` throws | structured (two real local runs: arrives as testcase `classMethod`) |
| InitializationErrorTest (initializationError) | JUnit rejects the class (non-public test method) (extra case) | structured (two real local runs) |
| AfterBothFailTest (bodyFails) | test body and `@After` both fail | no expectation (two failures on one test) |
| ParameterizedFailTest (checkValue[1], [2]; Parameterized names are 0-based) | `Parameterized` runner, 2 of 3 fail | structured |
| NullMessageTest (2) | exception with a NULL message (top level; as wrapper of a cause) | XML message = bare class name; listener `xm` = bare type, no `: null` (check X-null) |
| MixedTest (failsNext) | a failing test next to a passing one in the same class and task | no expectation |
| budget: ChainTest (chain25, chain3) | 25 causes x ~930 frames (over MAX_FAILURE_FRAMES = 20000); 3 causes of the same shape | chain25 partial, text path; chain3 structured (check BG, from the XML frame lines and the listener's constants) |
| budget: BudgetTest (budget1..5) | five failures of 20 causes (~18000 frames each, inside the per-failure budget) in one task | those whose cumulative XML frames exceed MAX_TASK_FRAMES = 60000 must be partial (text); those inside it (10 % margin) structured (BG) |
| budget: PassOnlyTest | every test passes (task `testPass`) | no `no_records_for_failed_task` key |
| PassingAndSkippedTest | one pass, one `@Ignore`, one failed assumption | no FAIL row (check P) |
| risky: CauseCycleTest, BrokenMessageTest, BrokenToStringTest | cause cycle; `getMessage()` throws; `toString()` throws | no expectation (may break the result serialisation) |
| risky: ExitKillTest, HaltKillTest | `System.exit(3)`; `Runtime.halt(4)` | no failure row and no JSON expected (JVM dies before the root suite ends) |

## Files
`project/` (Gradle project), `accept.py` (acceptance, stdlib only), `setup_gradle.sh` (download and sha256 check against TOOLCHAIN.md), `select_java.sh`,
`run_project.sh` (one Gradle run, with or without the init script), `run_suites.sh` (python suites).
Local use of `accept.py`: `python3 -I accept.py --project project --renderer ../../../sep/runner/ck_run.py --out /tmp/x RESULTS_DIR...`
(RESULTS_DIR = a folder with `TEST-*.xml` and `ck-failures.json`, or a parent of such folders).

## Message forms and accepted differences
- The XML `message` attribute is the exception's class name plus `": "` plus `getMessage()` (Gradle's own form). It equals `toString()` only for a default `toString()`. In the JSON, `dmsg` is the bare message and the
  `toString()` form is the key `ts` (not `str`); accept.py prints every string field it finds and which one the XML equals.
- Difference (d) of the design (beyond DESIGN.md section 5 a to c), accepted: `CustomToStringTest.customFormAsCause`. A cause whose `toString()` is custom shows as `type: message` with data and as `-` on the text path (the old
  regex needs `pkg.Type: msg`). accept.py allows exactly that row for that test, reports it as INFO with both values, and any other difference is a FAIL.
- Observed-structured cases (OBSERVED_STRUCTURED in accept.py, taken from two independent real runs) must take the structured path with the JSON present, and at least MIN_STRUCTURED failures of the `test` task must; otherwise the run is red.
  New or unlisted cases stay information.
- The listener writes `complete: true` with an empty record list for a task whose test JVM was killed or hung (exit, halt, cycle); accept.py prints an INFO row for it.
- Golden checks (G-at, G-omit, G-cover), computed from the XML trace of each failure and independent of the Java version and of the other path: the `at:` row has min(10, visible) entries and ends with `(+N more)`,
  N = visible - 10, when more than 10 frames are visible; the omitted count equals the number of frame lines of the trace that are not in a visible file. Visible = a file of the project's test sources that is not a production file.
  The forged cases are skipped (their message holds fake frame lines).
- If `ck-failures.json` is missing next to the XML of the `test` task, accept.py reports ONE failure (A-json) with the likely cause (the listener steps aside when the configuration cache is requested; `run_project.sh` passes `--no-configuration-cache`), not one per case.
- accept.py asserts that the tokens it looks for (`ForgedCause`, `ForgedNestedTest.java:98/99`) occur in `ForgedNestedTest.java` (check B0).
- Listener assertions on the fresh run (not on committed fixtures): `xm` equals `type + ": " + message` (the bare type for a null message) and the XML message attribute (X, X-null); `no_records_for_failed_task` is present exactly for
  the exit, halt and cycle tasks and ABSENT for every task that finished, passing or not (F); `ck-failures.json` has mode 644 (M-mode); no `.ck-failures*.tmp` is left in a task folder (T); budget behaviour (BG, BG-setup). The listener constants are
  read from the listener file given with `--listener`. The renderer's own handling of the flag is shown in the J row (what the renderer source says about it).

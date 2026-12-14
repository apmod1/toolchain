# DESIGN (DRAFT): structured exception capture for the ck-test report

Nothing here is applied or installed. Source tags: [OWNER] = decided by the owner in refs/BRIEF.md or AMENDMENTS_R3.md; everything
else is my proposal for the coordinator. UNVERIFIED = not checked, written from memory or inference.

## 0. What I ran (and what failed)
- `javap` on the Gradle 9.3.1 jars in `/opt/cktools/gradle/gradle-9.3.1/lib` and `lib/plugins`. The wrapper in refs/ (`app-gradle-wrapper.properties`)
  names 9.3.1 with the same sha256 as TOOLCHAIN.md, so the jars I read are the version that matters.
- `gradle --offline --no-daemon -I ck-structured-failures.init.gradle test` on an empty `java` project (scratch home inside /work/draft, now
  deleted): the script compiles and applies. There were no tests, so the listener never fired.
- A throwaway copy of the script with a `probe` task that called the script's `record` closure with a synthetic `AssertionError` that has a
  nested cause whose message contains `Caused by:` / `at` lines, a suppressed exception and a cycle. The JSON came out as intended: the
  forged text stayed inside the cause's `message` string, the cycle became a `<cut>` node. That used real in-JVM Throwables, not Gradle's
  placeholders (see 1, last bullet).
- `tools/check_render.py`: loads the original and the patched `ck_run.py` with stub `sb_ws`/`role_hook`/`redact`/`handoff` (the real ones
  are not in refs/) and renders every fixture with both. Result: 5 of 6 cases identical; `forged-nested` differs as intended (below).
- Failed or not possible: no JUnit jar anywhere in /opt/cktools, so no real failing test and no real Gradle test run; my first probe
  attempt (registering a task from inside `configureEach`) was refused by Gradle, which is why the probe is built differently. That probe is test scaffolding and is not in the draft.

## 1. Verified API facts (Gradle 9.3.1, `javap` on the jars)
- `org.gradle.api.tasks.testing.AbstractTestTask.addTestListener(TestListener)` exists; no `Deprecated` attribute seen in `javap -v`.
- `TestListener`: `beforeSuite`, `afterSuite(TestDescriptor, TestResult)`, `beforeTest`, `afterTest(TestDescriptor, TestResult)`.
- `TestResult`: `getResultType()`, `getException()`, `getExceptions()`, `getFailures(): List<TestFailure>`, `getAssumptionFailure()`.
- `TestFailure` (abstract class): `getRawFailure(): Throwable`, `getCauses(): List<TestFailure>`, `getDetails(): TestFailureDetails`.
- `TestFailureDetails`: `getMessage()`, `getClassName()`, `getStacktrace(): String` (flat text), assertion/comparison flags.
- `TestDescriptor`: `getName()`, `getClassName()`, `getParent()`, `isComposite()`.
- `DefaultTestResult.getExceptions()` maps `failures` (so `getFailures()` is the primary data).
- Exceptions cross the test JVM -> Gradle JVM as `org.gradle.internal.serialize.ExceptionPlaceholder` (fields: type, message, toString,
  `causes`, `suppressed`, `stackTrace` list; constructor takes a `Throwable`). On the Gradle side a class that is not on its class path becomes
  a `PlaceholderException` with `getExceptionClassName()` (interface `PlaceholderExceptionSupport`). The script reads that name by reflection (internal API).
- UNVERIFIED: that the placeholder is built inside the test JVM (class layout says so: `ExceptionPlaceholder(Throwable,...)` and
  `TestEventSerializer` sit in `gradle-testing-base-infrastructure`, the worker-side jar; I did not trace the bytecode call path).
  UNVERIFIED: that the root `afterSuite` fires after a failed run, that class-level failures (`@BeforeClass`, `initializationError`,
  `classMethod`) arrive as a test or a suite, that several failures of one test all appear in `getFailures()`, which of `details.message` or the raw
  message the XML `message` attribute uses, how the XML escapes line ends, and that `PlaceholderException` returns the original frames and suppressed list at run time.

## 2. The idea, tested
A listener in an init script (`ck-structured-failures.init.gradle`) runs in the Gradle JVM, takes `TestResult.getFailures()` and writes, per failed
test, `{class, test, failures:[{dtype, dmsg, top:{type, message, frames[{c,m,f,l}], cause, suppressed[]}}]}` to `ck-failures.json` in the JUnit XML
output folder (`reports.junitXml.outputLocation`), once, at the root `afterSuite`, via temp file + rename. Caps: 25 levels, 300 frames per node, 20 suppressed,
300 nodes per failure, 8000 chars per message, 2000 records. The JSON is a sibling of `TEST-*.xml`, so it travels the same way as the XML.

What this fixes: a message is a JSON string field. It can never become a frame or a cause, because `ck_run.py` (see `render.patch`) takes
frames only from `frames`, causes only from the `cause` chain, and never parses the trace text for a failure that has a consistent record.
It also makes the top-copy and nested-copy skip rules (AMENDMENTS 13, 17) unnecessary for those failures.

What it does not fix: the exception object itself is built by test code (see 3). A test that throws an exception whose class name, `getMessage`,
`getStackTrace` or `getCause` it controls, or that calls `setStackTrace`, still fills the fields with chosen values. Deleting the JSON gives the
text path back (required by the brief: "keeps today's behaviour when the data file is missing"), so a hostile test can always downgrade to today.
So this closes the ACCIDENTAL and message-text case (the LIMITATIONS item 1 shape); it does not close a test that tries on purpose.
[OWNER 2026-12-08, item 7: forged-looking lines are not out of scope] -- the coordinator should tell the owner exactly that boundary.

## 3. Gradle listener versus a JUnit `RunListener`
| | Gradle listener (init script) | `RunListener` in the test JVM |
|---|---|---|
| Runs in | Gradle JVM, a different process from the test | the test JVM, same process and class loader family as test code |
| Exception it sees | Gradle's copy, made from what the test's Throwable returned | the live object |
| Output written by | the Gradle process | the test process |
| Test code can | shape what its own Throwable returns; delete/overwrite files as the build user | all of that, plus remove or bypass the listener (reflection on `RunNotifier`, static state, `System.exit`, `Runtime.halt`), catch the exception before it is reported |
| Needs | init script (root-owned install) | a dependency or runner config in `app/build.gradle.kts` or the test classpath (a file in the git tree, not root-owned) -- UNVERIFIED how JUnit 4 would pick it up without code in the tests |
| Sees crashes | yes: a test JVM that dies is reported by Gradle | no |
Verdict: the Gradle listener is harder to forge or break (the code that records and writes is outside the process test code controls, and
it needs no change in the project tree). Neither is safe against a hostile test, because the test JVM and the Gradle JVM run as the same user.

## 4. Places test code (build user) can still tamper, and what is unprotected
1. The Throwable fields (type name, message, frames, cause, suppressed): chosen by test code. Unprotected. Fake frames can only name test files
   (the renderer keeps frames only for files the role can see), but a fake `CartTest.kt:99` is possible via `setStackTrace`.
2. `ck-failures.json` and the XML are written by the Gradle JVM as the build user into a folder the test JVM can write. A test can delete, replace or
   pre-create them (a directory or link at that name makes the rename fail -> text path). Timing: Gradle writes after the test JVM has finished, but a
   process that test code leaves behind can rewrite the file before the runner copies it. The runner's after-build survivor check
   (`runner_clear` / `refuse_survivors`) is the existing defence; I did not check how tight it is. Unprotected otherwise. The renderer's
   consistency check (XML message/type must equal the record's; counts per test must match) catches stale or mixed-up files, not a careful forger who edits both files.
3. Downgrade: delete the JSON -> today's text parsing -> today's forgery. Unprotected unless the owner chooses fail-closed (OPEN.md D1).
4. Same-user attack on the Gradle JVM itself (environment, `/proc`, the JVM attach mechanism, signals). UNVERIFIED on the real host: this machine shows
   `ptrace_scope=1`, which says nothing about the target. A `-XX:+DisableAttachMechanism` in the Gradle JVM args is an idea, not tested.
5. Gradle's script cache under `GRADLE_USER_HOME` (`strongbox-build/gradle-home` is `root:ckbuild` 3775 per TOOLCHAIN.md, so the build user can write in it).
   If compiled init-script classes are cached there, an earlier test run could replace the cached copy of this listener (or of `redirect-build.init.gradle`
   today). UNVERIFIED: I could not look at the cache layout (no run here). Root-owned init script protects the source file, not necessarily its compiled cache.
6. The new channel carries raw messages, class names and ALL frames (including production ones) into the results folder. It stays in the run folder
   that roles cannot read, and the renderer filters exactly as for the XML, but `handoff.copy_results` must copy the new file (see OPEN.md).
7. Resource and size: the caps above bound it; a test that throws a huge or deeply nested exception gets truncated nodes, which lowers the omitted-frame count versus text.

## 5. Renderer (`render.patch`), applied to `refs/ck_run.py`
Adds `load_structured`, `sf_pick`, `sf_frames`, `sf_rows` and three guarded edits in `filter_results`. If the file is missing, a link, over 8 MB, not
UTF-8 JSON, wrong shape (any bad node), `v != 1` or `complete != true`, the whole run uses today's code path unchanged (the original loop is only
guarded by `top is None`). A record is used for one failure only if the number of failed XML cases with that (classname, name) equals the number of
records and the XML `message`/`type` match the record; otherwise that failure uses the text path. If the XML is unreadable nothing changes (SPEC 17 still comes first).

Frames: the printStackTrace order (own frames minus those shared with the enclosing trace, then suppressed, then cause), so the omitted count keeps
today's arithmetic. Causes: the `cause` chain only, package-qualified types only, first line of the message only, at most 3, `clean()` then 300 chars.

| Case | What it does |
|---|---|
| AMEND 1 (indented `Caused by:` not shown) | suppressed exceptions' own causes are not in the chain; same result |
| AMEND 2 (type without package ignored) | `SF_TYPE_RE` requires a dot; entry skipped, chain continues |
| AMEND 3 (non-frame-shaped `at` not counted) | moot: frames are real elements. A frame with no file/line, native, or in an unreadable file counts as omitted, as today |
| AMEND 4, 5 (names), SPEC 4-12 | not touched |
| AMEND 6 (compile reports) | not touched |
| AMEND 7, 8, 14 (forged lines not out of scope, M22, "no fake cause text from the message") | closed for message text of a failure with a consistent record; NOT closed for a hostile Throwable (section 2) or when the data is missing |
| AMEND 9, 11, 12, 15 (always three rows, exact texts, block never split, 160 cap) | unchanged code; rows still built as before |
| AMEND 10 (SPEC 15 line count) | cause entries are first line only and pass `one_line`; the final `one_line` pass in `main` is unchanged |
| AMEND 13 (top-copy skip), 17 and DECISIONS 3, 4 (nested-copy rules) | not needed with data; the cause line always stays, first line only. With data missing the old rules run as before |
| SPEC 13, 14, 16, 17 | unchanged; SPEC 14: structured text goes through `one_line` and `clean` like the old text |
| SPEC 20 (frames only from test files, causes redacted) | same membership test on file names and the same `clean()` |
Differences you will see when data is present (all small; owner should know): (a) a cause with an EMPTY message or a message whose first line is empty shows as `type`,
where the old code showed no cause (its regex needs `: ` before the line end, and `rstrip` removes it); (b) a trace deeper than 300 frames per node is
cut, so the omitted count is lower; (c) the top message copy never costs a cause slot.

## 6. Fixtures
`fixtures/<case>/TEST-com.example.demo.CartTest.xml` plus `ck-failures.json` (invented names only). `ws/` is a one-file workspace.
`forged-nested`: nested message contains fake `Caused by:` and `at CartTest.kt:99`; old rows show them, new rows do not.
`no-json`, `bad-json`, `incomplete`, `mismatch`: each falls back to the old rows. `suppressed-chain`: suppressed + 3-level cause chain + shared frames; old and new rows are equal.
To run: `cp refs/ck_run.py /tmp/o.py; patch -o /tmp/n.py /tmp/o.py render.patch; python3 -I tools/check_render.py /tmp/o.py /tmp/n.py fixtures`.

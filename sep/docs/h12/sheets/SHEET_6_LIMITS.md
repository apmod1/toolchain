# H12 sheet 6: behaviour at the limits, fault isolation, report cases through `main()`, a missing `dtype` key and the runner's time limit (revision 2, APPROVED by the owner 2026-12-28)

For a test writer who has NOT seen the listener, `ck_run.py` or `handoff.py`. You need no other sheet: every rule that a statement uses is written here, in the interface note, in the data contract or in the H10 documents. Basis: `sep/docs/h12/H12_SPEC.md` revision 5, sections 3, 4, 5, 11 (E1 to E3, "When it prints", Placement, OD7), 12 and 13; the approved sheets 1, 2 and 4 (sheet 1 L10d and sheet 4 C7 and C8 as amended on 2026-12-28); the O1 sheet; the H12 interface note and data contract; `sep/docs/h10/` (`SPEC.md`, `SHEET.md`, `AMENDMENTS_R3.md`).

## Status of this sheet (read first)
- **Text complete, revision 2.** On the owner's order of 2026-12-28, revision 2 writes into this sheet the rules that revision 1 borrowed from other approved sheets, and it widens G58. Revision 1 was checked by someone other than its drafter, and the findings were applied. Revision 2 was also checked by someone other than its drafter, and the findings were applied.
- **APPROVED by the owner on 2026-12-28**, including the points under "Changes to approved text". No writer has been launched, and no suite has been written or run from it.
- **Author:** a drafting agent working for the coordinator (model output).
- **Ids.** Statements are G1 to G61, F1 and F2; suite rules are H1 to H8; questions are S6-Q1 to S6-Q18. G55 to G59 are new in revision 1; each stands in the section it belongs to, so the numbers are not in order. L, R and C numbers are statements of sheets 1, 2 and 4; "spec R#" is a row of spec section 12, which is a different list. These citations, and "sheet N", "O1 sheet" and "spec N", only show where a rule was approved. You do not need the cited text.
- **Questions.** S6-Q1 to S6-Q18 are all answered (section 6). No statement waits for an answer.
- **Changes to approved text.** L9 stands unchanged. L10d (sheet 1), C7 and C8 (sheet 4) and spec section 5, departure (e), are already amended; G47, G56 and G57 follow them. The points below add to approved wording, narrow it or fix how it is read. The owner approved them with this sheet:
  - G1: a "link" in L9 is read as one exception.
  - G2: suppressed links count toward the depth limit (L9 speaks only of a cause chain).
  - G3: exactly 300 exceptions are whole (L9 says only that more than 300 are cut; the number is that of spec section 3).
  - G4: a shared exception object without a cycle is cut (L9 names only a chain that loops back).
  - G9 to G13, G17, G28, G29: "exception" and "throwing getter" include `java.lang.Error` (L10c and L13 do not say it).
  - G14, G15: a null stack element and a failing class-name lookup do not cost the record (L13 says only that they must not escape).
  - G17: the isolation also covers a throwing `addTestListener` (L13 lists callback bodies only).
  - G19: a failure whose `getRawFailure` returns null is recorded with a cut node as its `top` and is not dropped (the data contract has no such node; asked for by the owner on 2026-12-28).
  - G20: a reading that L5's plain words do not give.
  - G23: no write by the task hook after a FAILED first write (L7b speaks only of a root `afterSuite` that never fired).
  - G26: "at most 10 levels" in L8 (and in the interface note) is read as the class itself plus 10 superclasses.
  - G30: how the document is counted against B (L14 leaves it open).
  - G31: any failure entry of a record may match (spec 5 does not say which).
  - G35: a stored text without `_len` and `_sha` is the whole text (the data contract always writes them together).
  - G40: `record.json` holds `unknown` for a bad `task_stop` (the interface note says "the validated value, or absent").
  - G48: blanks around the timeout number (not covered by spec section 3 or L3).
  - G50: one kind of refusal has one reason text, whether the copy or the reader refused the file (C19 asks only that the kinds differ).
  - G51: the name `copy_rejected`, which the interface note does not list.
  - G52: the exact position of the sentence, which sheet 2 ("Not required here") leaves open.
  - G53 (d): how "a failure block's room" in spec 11, Placement, is read.
  - G54: when a build counts as successful (no approved text read for this sheet says it).
  - G55: how deep a file the reader must accept (no approved text says it).
  - G58: a log line, at warn level, that no approved text asks for. It covers a property value that sets no default (L3) and a failing call that sets it (L3b). It is one and the same line for both.
  - G60, G61: a throwing `logger.warn` is contained, and a bad value is logged also when the task has its own timeout (no approved text covers either; asked for by the owner on 2026-12-28).
  - G59: a missing output folder is not created (L13b only names it as a way to make the write fail).
  - F2: its stub overruns the time limit on purpose. Sheet 2 asks its own suite to use a stub that exits with status 124 at once.
  - Section 1.3: the Gradle API jars are in `lib/plugins/` as well as `lib/` (sheet 1 names only `lib/`), and an entry of `GROOVY_JARS` may be a folder. Sheet 1 does not say where Java is; this sheet gives the places.
  - Section 1.4: what the arguments of the direct calls mean (the interface note gives only their names).
  - Section 1.5: the `BUILD` and `TESTS:` lines come before the FAIL blocks (the last lines of the data contract can be read the other way).

  Everything else in the approved sheets stands.
- **Ordered by the owner on 2026-12-25:** F1 (a failure entry without `dtype`) and F2 (a stub build that passes the runner's time limit).

## 1. How to run
### 1.1 What you are given
This sheet, the interface note, the data contract, and `SPEC.md`, `SHEET.md` and `AMENDMENTS_R3.md` of `sep/docs/h10/` (called "H10" here; where the amendments differ from the other two, the amendments win). Nothing else: you do not get the other sheets or `H12_SPEC.md`. No helper file is given: write your own fixture helpers. (If a helper file is added later, helpers may be copied from it, cases may not.) Where the interface note points to "the O1 sheet", read section 1.5 instead.

### 1.2 General
- `SEP_UNDER_TEST` is the `sep` folder of the tree under test. Every program is found through it.
- Python 3 standard library. Java and Groovy only as section 1.3 says. No Gradle build, no network, no sudo, temporary folders only. Invented class names only.
- Read and write every document and fixture as UTF-8, explicitly. H10 texts contain the characters U+2039 and U+203A.
- **The suite** is `sep/test_h12_limits.py`. (The cases for the two additions of 2026-12-31, the task hook's **Check:** and the fractional bound of G43, go into the new suite `sep/test_h12_hook_and_bound.py`.)

### 1.3 Listener cases: the harness (sheet 1)
The harness evaluates the SHIPPED listener file, unchanged, with Gradle's bundled Groovy and stub objects, and calls its callbacks with exceptions that you make. Never write the listener's behaviour yourself in place of the file.
- **File:** `$SEP_UNDER_TEST/ckrunner/ck-structured-failures.init.gradle`. It is one `allprojects { ... }` block without `import` lines.
- **Java and jars:** the JDK is in `/opt/cktools/jdk`. If that folder does not exist, use the one that `JAVA_HOME` names, then `java` from the `PATH`; if there is none, each listener case is a FAIL (H5). The jars are in `/opt/cktools/gradle/gradle-9.3.1/lib/` and its subfolder `plugins/`; put all jars of both folders on the class path. They hold `groovy-4.0.29.jar`, `org.gradle.api.tasks.testing.{Test, TestListener, TestDescriptor, TestResult}` and, for G16, `org.gradle.internal.serialize.PlaceholderException`. When the environment variable `GROOVY_JARS` is set, it replaces this default: a list separated like a Java class path, in which each entry is a jar or a `lib` folder (then use its jars and those of its `plugins/` subfolder).
- **Stubs that you write** (in your own folder):
  - `allprojects(Closure)` runs the closure once for each stub project.
  - `gradle.startParameter.configurationCacheRequested` can be read. It is false unless a case says otherwise; a case can also make the getter throw. When it is true, or cannot be read, the listener does nothing at all: no listener, no default timeout, no file (L1).
  - `tasks.withType(Class).configureEach(Closure)` hands each stub test task to the closure. This is the "configuration action" of the statements.
  - A stub test task has `path` (use `:app:testDebugUnitTest`); `timeout`, a property with `convention(Duration)` and a value that you can observe; `addTestListener(listener)`, which keeps the listener; `reports.junitXml.outputLocation.get().asFile`, a temporary folder ("the results folder" or "the XML output folder"); and `logger`, which accepts `info` and `warn` in every usual form (a text alone, a text with one or more arguments, a text with a throwable) and records each call.
  - `gradle.taskGraph.afterTask(Closure)` keeps the closure ("the task hook"). The case calls it with `(task, state)`, where `state.failure` is a Throwable or null. "The test task fails" means: call the task hook with that stub task and a failure.
  - A `TestDescriptor` has `getName`, `getClassName` and `getParent`; the root suite has no parent. A `TestResult` has `getResultType` and `getFailures`. Each failure has `getRawFailure` (the exception) and `getDetails` (with `getClassName` and `getMessage`).
- The system property `ck.testTimeoutSeconds` is set, or cleared, for each case.
- The XML output folder exists before the callbacks run, except in G59.
- Read the written `ck-failures.json` with Python. Its shape is in the data contract.

### 1.4 Renderer and copy cases by direct call
- **Load** `$SEP_UNDER_TEST/runner/ck_run.py` as the interface note says: `exec` its source up to the first line that starts with `def main`, in a namespace whose `__file__` is the path of that file. If there is no such line, the cases that need it are FAIL. Import `handoff` from `$SEP_UNDER_TEST/runner/`. Do both in a process with the cleaned environment of H7.
- Only `load_structured`, `filter_results` and `handoff.copy_results` may be called, with the parameter names of the interface note.
- **`filter_results(resdir, ws, guard, ref, prod_names, rule=None, paths=None, stop=None, expected_task=None)`:**
  - `resdir`: the folder with the `TEST-*.xml` files and, when a case has one, `ck-failures.json`.
  - `ws`: a workspace folder that you make. With `rule=None`, each file under `<ws>/app/src/test/` is a test file that the role can see. A frame is shown only when its file name is the name of such a file (`.kt` or `.java`); every other frame counts as omitted (G47 has the one exception). So a case that reads an `at:` row first creates, for example, `<ws>/app/src/test/java/com/example/agent/Probe.kt`.
  - `guard`: pass `None`. This means "no redaction lists": each message and each cause text is then printed as `message withheld (redaction lists unavailable)`. A cause still takes its place in the `causes:` row; the row is `-` only when there is no cause to show.
  - `ref`: any short text, for example `"ref"`. `prod_names`: a set of production file names, whose frames are never shown; pass `set()`.
  - It returns `(lines, run, failed, skipped)`. `lines` holds four lines for each failure: the FAIL line, then the rows `at:`, `causes:` and `omitted frames:`. Compare lines after stripping leading spaces. With `rule=None` the names in the FAIL line are withheld (`‹withheld›`), whatever the files in `ws` contain; only the fixed names `classMethod` and `initializationError` are shown. So never look for a failure by its name in `lines`: the groups of four lines stand in the same order as the entries that the call adds to `paths`, and those hold the full class and test names.
- **`copy_results(root, rel, dst, ...)`** copies the results folder `<root>/<rel>` into the new folder `dst`.
- **"Feed the file to the renderer"** means: write a JUnit XML for the same failures as Gradle would (`type` and `message` attributes as in section 1.6; body = the exception's own `printStackTrace` text, or a short fixed body where that call itself throws), call `filter_results(..., paths=[], stop={})` on the folder, and read the rows and `paths`.

### 1.5 Cases through `main()` (the stub build)
- **Command:** `python3 -I -B $SEP_UNDER_TEST/runner/ck_run.py ck-test test <Class>`, with `<Class>` matching `[A-Za-z0-9]{1,80}`. F2 also uses `ck-test compile` and `ck-code compile`.
- **Environment.** First remove every inherited `SEP_*`, `CK_*`, `SB_*` and `GIT_*` variable. Then set all of these, for each call:
  - `HOME` = a temporary folder, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `PYTHONDONTWRITEBYTECODE=1`;
  - `SEP_ROLES` (the roles file), `SEP_GIT_DIR` (`<fixture repository>/.git`), `SEP_MANIFESTS`, `SEP_COLLECTED`, `SEP_WS_ANY_DEST=1`;
  - `CK_RUN_M` (the stand-in build disk, called `<M>` below), `CK_RUN_RUNS`, `SB_LOCK_DIR`, `CK_RUN_STUB` (your executable stub), `CK_RUN_TIMEOUT` (the runner's time limit for the build, in whole seconds: 3 in F2, far above the length of the case elsewhere).

  Create the folders first.
- **Fixture repository, roles file, redaction lists:** as H10 `SHEET.md` says. Additions: every role has `tools` = `["Read","Write"]`, `read_roots` = `[<its workspace>]`, `deny` and `deny_write` = `[<fixture repository>/.git]` and `bash_forms` = `[]`; `ck-test` has `archive_paths` = `["app/src/test"]` and `write_roots` = `[<its workspace>/app/src/test]`; directly under `app/src/` the revision has nothing but `main`, `test` and `androidTest` (the runner refuses any other entry, exit 3); fixture commits need `git -c user.name=... -c user.email=...`; and F2 also needs the role `ck-code`: `archive_paths` = `["app/src/main", <build files>]`, `write_roots` = `[<its workspace>/app/src/main]`, no `hidden_reads`, `new_file_roots` or `modify_manifest`.
- **Workspace.** Build it before the first run, for each role that the case uses: `python3 -B $SEP_UNDER_TEST/sb_ws.py build <role> --rev <40-hex sha> [--modify <path>]...`.
- **Stub.** It is called as `<stub> <role> <cmd> <class or -> <scratch> <M>`. With `<name>` = the base name of `<scratch>`, it
  - writes the build log, `<M>/build-<name>.log` for a test command or `<M>/compile-<name>.log` for `compile`, with the line `BUILD SUCCESSFUL` or `BUILD FAILED`;
  - writes the `TEST-*.xml` files and `ck-failures.json` into `<M>/results/<name>/` (the results folder), with `task` equal to `:app:testDebugUnitTest` unless the case needs another value;
  - exits with the status that the case needs. A build that hits the runner's time limit is reported as status 124. Every case except F2 gets this status from a stub that exits with 124 at once.
- **What to read.** The report on stdout; stderr (no traceback); the exit status (0 build successful, 1 build failed, 2 usage error, 3 refused, with a line that starts with `RUNNER REFUSED:`); and the run folder `<CK_RUN_RUNS>/<run id>/` with `record.json` and `results/` (the copied files).
- **Order of the report:** the `RUNNER` line, the `rejected:` lines, the `BUILD` line, diagnostic lines, the `TESTS:` line, then the FAIL blocks. A FAIL block (or failure block) is the FAIL line and its three rows (H10 `AMENDMENTS_R3.md`, item 11). G52 says where a `TEST DID NOT FINISH` sentence stands.
- **`record.json`:** this sheet uses the keys `failure_paths` and `task_stop` (interface note) and `copy_rejected`: the list of file names in the results folder that the copy refused, empty when it refused none, and absent when no results were copied (for example after the runner's time limit).

### 1.6 XML failure elements
- **Every XML failure element carries a `type` attribute.** This holds for each `<failure>` and `<error>` element of every JUnit XML in this suite: fed to the renderer, written by hand, or written by the stub build. `type` is the exception's class name as Gradle reports it: the class name that the stub's `getDetails` returns or, for a record written by hand, its `dtype` (the type of `top` when `dtype` is null or absent). Unless a statement gives another XML message, `message` is that class name, `": "` and the message that `getDetails` returns (for a record written by hand: its `dmsg`); the class name alone when that message is null. The XML shape shown in H10 `SHEET.md` has no `type`: add it. A record matches only when the XML type equals its `dtype` or the type of its top node (spec 5), so without the attribute every failure takes the text path. Only G36 leaves it out.
- In an attribute a line feed is written `&#10;`. Keep every XML file well-formed: a file that cannot be parsed gives a report without counts, rows or sentence.

## 2. Rules for the suite
- **H1 (a crash is a failed case).** Each case runs under its own guard. Anything raised in a case, by the code under test or by the case itself (an exception, a missing key or index, a `SystemExit`, a subprocess that ends in a traceback), makes THAT case a FAIL that names the exception type. The suite then goes on with the next case and still prints its total.
- **H2 (time limits).** Each case has its own time limit. A case that passes it is a FAIL ("time limit"), its processes are stopped, and the suite goes on. This matters for FIFOs, latches and F2.
- **H3 (Groovy driver).** The driver wraps every callback call and reports `returned` or `raised <class>`. Errors it injects are instances of its own marker class (a subclass of `java.lang.AssertionError`), so that an injected error is never confused with a failed check of the driver. If the driver process dies, each case it carried is a FAIL.
- **H4 (output).** One line per case at column 0: `PASS <name>` or `FAIL <name> -- <detail>`. Further lines of a detail are indented. The last line is `TOTAL passed <X> / <Y>`, where Y is the number of all planned cases. Exit 0 only when X equals Y.
- **H5 (never skip).** A case whose set-up fails is a FAIL. No case is skipped.
- **H6 (behaviour only).** No case searches the source text of the listener, the runner or the copy module, and the suite does not run another suite.
- **H7 (trustworthy cases).**
  - an injected fault is counted by the stub, and the case asserts that it really fired;
  - a "not printed" case first asserts that a full report was produced (its `TESTS:` line, and its `BUILD` line where the diagnostic lines are few);
  - every process gets a cleaned environment (no inherited `SEP_*`, `CK_*`, `SB_*`, `GIT_*`);
  - run ids (also inside `ref <run id>#<n>`) are replaced by a placeholder before two reports are compared;
  - FAIL lines of the report are looked for after stripping leading spaces;
  - a case about shown message text makes the redaction lists available.
- **H8 (self-check of the guard).** The suite proves H1 and H2 on itself before the real cases: one private dummy case that raises, one that calls `sys.exit(0)` and one that passes its time limit are each recorded as failed by the guard. The result is ONE reported case.

## 3. Statements
Each statement gives what must hold, what to observe, and the control that shows the case can tell the difference. "Whole" means: every node has `partial == false` and none has type `<cut>`. "Structured" and "text" are the values of `path` in `paths`; a text entry always has a non-empty `why`.

**Limits and numbers.** Where this sheet states a limit as a number (exceptions in a chain, exceptions per failure, frames per exception, suppressed exceptions, characters, records, bytes), a case may test that number. The two frame budgets, per failure and per task, are different (L10d as amended): G56 and G57 assert their exact numbers, one case each, and no other case does. Every other case uses the contract's figures for these two budgets only to build inputs that are clearly too big, and never compares a result with them. Where the data contract says "never assert the numbers" for the other limits, or for G56 and G57, this sheet wins.

### Background rules
These rules, and the paragraphs marked **Rules** in the groups below, are already approved, or are readings listed under "Changes to approved text". The statements build on them. They need no case of their own. Exception: the **Check:** in the task hook's Rules paragraph needs a case.

**Limits of the listener (spec 3, L9 to L12, L14).**

| Limit | What is written when it is passed |
|---|---|
| 25 exceptions on one path (the test's exception and the `cause` or `suppressed` links below it) | the next exception becomes a cut node: type `<cut>`, `partial == true` |
| 300 exceptions per failure | each further exception that is reached becomes a cut node; what hangs below a cut node is not written |
| each exception object once per failure (so a chain that loops back ends) | the repeated object is a cut node |
| 1,024 frames per exception | 1,024 are kept, `frames_total` is the real count, the node is `partial` |
| 20 suppressed exceptions per exception | 20 are kept, `suppressed_total` is the real count, the node that holds them is `partial` |
| a frame budget per failure and one per task (G6 to G8, G56, G57) | fewer frames are kept, `frames_total` is the real count, the node is `partial`; the failure is not dropped |
| 8,000 characters per stored text | a prefix of at most 8,000 characters is stored, with `_len` and `_sha` of the whole text. This does not make the node `partial`, and the text can still match |
| 2,000 records per task | a further record is DROPPED |
| 6,000,000 bytes of JSON per task (total capture budget B, G30) | the failure that would pass it is DROPPED, and no later failure is recorded |

**Records, `complete` and the flag (L4, L5, L6, L11, L13b).**
- A failed test (result type FAILURE), reported through `afterTest`, gives one record of kind `test` with the descriptor's class and name and one failure entry for each element of `getFailures`. A failing suite below the root gives a record of kind `suite`, and only when that suite has failures.
- The root suite's `afterSuite` writes `ck-failures.json` into the results folder. The file is written under a temporary name `.ck-failures-*.tmp` first; no such file is left behind. A second root `afterSuite` replaces the whole file.
- "Dropped" means one of these: a record or failure is lost to one of the two DROPPED limits above; a record or a callback body is lost to an error that the listener caught (for the task hook see group E: the first file stays as it was, and nothing is counted); the write of the file at a root `afterSuite` fails. A getter that costs only its own field (group C, **Rules**) is not a loss. After a loss `complete` is false in the next file that a root `afterSuite` writes, `no_records_for_failed_task` is absent there, the earlier records are unchanged, and the next callback still works. Without a loss `complete` is true. The second write (group E) keeps the `complete` and the flag of the first.
- `no_records_for_failed_task` ("the flag") is true exactly when the root result is FAILURE, no record exists and nothing was dropped. Otherwise the key is absent.

**Which path a failure takes (spec 5, C2 to C5, C13, C14).**
- Each failed XML case takes exactly one path, reported in `paths`: `structured` (the rows come from the record) or `text` (the rows come from the XML body, as in H10). The FAIL line, the `TESTS:` line and the exit status come from the XML and the build on both paths.
- **The whole file is refused**, and every failure of the run takes the text path, when there is no file; when it is a link, a folder or a FIFO, larger than 8,388,608 bytes, or older than the run start (compared in whole seconds, see group J); when it is not JSON, not valid UTF-8 or not an object; when `v` is not 2, `complete` is not true or `records` is not a list; when any record, failure entry or node has a wrong shape (one field of a wrong type is enough, and so is a missing `dtype` key, F1); or when its `task` is not the expected one. The report is then the same as without the file, and nothing in the file is used. A null file name `f` in a frame is a valid value.
- The reason in `paths` is `no file` when there is no file and `incomplete` when `complete` is not true. Other reasons have no fixed wording, except that in G19 the reason begins with `record is partial`.
- **In a file that is accepted**, a failure is structured when all of these hold; otherwise it alone takes the text path, and the others keep theirs:
  1. The key (class, test) has exactly one record of kind `test` and exactly one failed XML case. So give every failure of a run its own test name, unless a statement says otherwise.
  2. The XML `type` equals the entry's `dtype` or the type of its `top` node.
  3. The XML `message` equals one of these texts of the same entry: `xm`; `ts`; `dmsg`; the `message` of `top`; or the type of `top`, `": "` and that message. CR and CRLF count as LF. A text with `_len` and `_sha` is compared as a whole, by length and hash. Texts that are stored whole also match when they differ only in white space, so a case that needs a mismatch uses an XML message that differs by a letter from all of these texts.
  4. No node of the failure is `partial`.

**Rows on the two paths (C7, C8, C11).** For the same failure both paths print the same three rows, by the H10 rules, with five recorded exceptions. Keep (a) to (d) out of every fixture whose rows are compared between the two paths. G10 uses (c) and reads only the record and the path; G47 is about (e). Also keep lines that look like a frame or a `Caused by:` line out of every message: the text path can take them for real ones.
- (a) A cause whose `toString` does not start with its type name is not shown on the text path; the record path shows its type and the first line of its message.
- (b) A cause with an empty message, or an empty first line, is not shown on the text path; the record path shows its type.
- (c) An exception whose `toString` throws has a different trace text, so all three rows can differ.
- (d) A frame with line number 0 or below is shown on the text path and not on the record path.
- (e) A frame whose file name contains a `)` that no later `(` follows is shown on neither path; the text path does not count it in `omitted frames:`, the record path does.

A frame of a file that the role cannot see is not shown, and both paths count it in `omitted frames:`.

### A. Exception graphs at the limits (listener; spec 3, L9)
- **G1 (L9; one link is one exception).** A cause chain of 25 exceptions (the test's exception plus 24 `getCause` steps) is written whole. A chain of 26 is not: at least one node is `partial`.
  *Observe:* the nodes in the file; feed the file to the renderer: structured for 25, text for 26.
  *Control:* the two inputs differ by one exception; the shorter one shows that the harness builds chains correctly.
- **G2.** Depth counts suppressed links like cause links. A top exception with suppressed exceptions nested 24 links deep (25 exceptions) is written whole. Nested 25 links deep (26 exceptions), at least one node is `partial`.
  *Observe and control:* as G1.
- **G3 (300 nodes per FAILURE).** (a) A failure with exactly 300 exceptions, within the limits on depth and on suppressed exceptions per node, is written whole; one with 301 is `partial`. (b) The cause's tree uses the same 300 as the top exception's suppressed tree: a top exception with 220 suppressed descendants and a cause whose tree has 121 exceptions gives a `partial` failure.
  *Observe:* nodes in the file; path (structured for 300, text for 301 and for (b)).
  *Control for (b):* the same two trees as the failures of two separate tests are both whole.
- **G4.** One exception OBJECT is both the cause and a suppressed exception of the same failure, without any cycle. It is written once: one of the two places holds it in full, and the other is a cut node with `partial == true`, so the failure takes the text path. Which place is the full one is not asserted. A second, ordinary failure of the run is structured.
  *Observe:* both places in the file; the two paths.
  *Control:* two separate exceptions with equal class, message and trace in the same two places are both whole, and the path is structured.
- **G5.** Sameness is object identity. Two different suppressed exceptions of a class whose `equals` always returns true and whose `hashCode` is constant are both written in full.
  *Observe:* two suppressed nodes, both whole; path structured.
  *Control:* `a.equals(b)` is true in the driver.

### B. Frame budgets (listener; spec 3, L10d as amended)
**Common to G6 to G8.** Give each exception at most 1,024 frames, and use frames that are not shared with the enclosing trace. Stay within the limits on depth, on exceptions per failure and on suppressed exceptions per node. Use short class, method and file names, and check that `complete` is true, so that the total capture budget plays no part. K, defined in G6, is measured in each run. The suite never compares K with a number and never prints an expected value for it. In every failure of this group, some node is `partial` if and only if some node has fewer entries in `frames` than its `frames_total`; and `frames_total` is always the real count.
- **G6 (a failure that just fits is whole).** Record one failure whose cause chain holds clearly more frames than the contract's approximate limit per failure. At least one node must be `partial`, and no node may be `<cut>`. K is the number of entries in `frames`, added up over all nodes. Then record, each in a fresh run, a failure with exactly K frames and one with K + 1 frames.
  *Observe:* the failure with K frames is whole and structured. The failure with K + 1 frames obeys the common rule above.
  *Control:* the oversized failure takes the text path. If nothing was cut in it, the case is a FAIL.
- **G7 (all exceptions of a failure share one budget).** Record a failure with more than K frames in total, placed (a) on the top exception and its suppressed exceptions only, (b) half in the cause chain and half in suppressed exceptions. No single exception holds more than 1,024 frames. Both failures are `partial` and take the text path.
  *Observe:* the nodes in the file; the paths.
  *Control:* the same two shapes with exactly K frames in total are whole and structured.
- **G8 (each failure starts afresh; the task pays only for what was used).** (a) Two failed tests in one task, each with three quarters of K frames, are both whole. (b) Ten failed tests with a few frames each, followed by one with three quarters of K, are all whole. (c) After one task has used up its budget (a later failure in it is `partial`), a failure with three quarters of K in a second task is whole.
  *Observe:* the nodes; for (a) and (b) also the path, which is structured for every failure.
  *Control:* the failure with three quarters of K, alone in a run, is whole.
- **G56 (the exact budget per failure; one case).** Spec section 3 allows 20,000 frames per failure. A failure with exactly 20,000 frames (the top exception and 19 suppressed ones, 1,000 each) is whole. With 20,001 frames (one exception has 1,001) at least one node is `partial`. The set-up rules of the common paragraph apply, and `frames_total` is the real count in every node.
  *Observe:* the file, with `complete` true in both runs; path structured, then text.
  *Control:* the two inputs, each in a fresh run, differ by one frame.
- **G57 (the exact budget per task; one case).** Spec section 3 allows 60,000 frames per task. In one task, four failed tests with 15,000 frames each (15 exceptions of 1,000 frames) are all whole, and a fifth failed test with one frame is `partial`, with `frames_total == 1`. The set-up rules of the common paragraph apply; keep the class, method and file name of a frame together at 30 characters or fewer, so that the document stays below the total capture budget.
  *Observe:* the file, with `complete` true; path structured for the first four failures, text for the fifth.
  *Control:* in a fresh run the fourth test has 14,999 frames, and all five failures are whole and structured.

### C. Getters and collaborators that throw or return null (listener; spec R10, L10b, L10c, L13, L13b)
In G9 to G13, G17, G28 and G29 the thrown object is a `java.lang.Error` (the marker class of H3). In every case the callback returns normally to its caller.

**Rules (L10c, L13).** When `getMessage`, `getStackTrace`, `getCause` or `getSuppressed` of an exception throws, this costs only that field: the node is `partial`, and its other fields and the other failures are still written. A throwing `toString` gives a null `ts` and does not make the node `partial`. A throwing `getClassName` or `getMessage` of the details gives a null `dtype` or `dmsg`, and the record is still written. Nothing that is thrown inside a callback body reaches the caller, and the next callback still works.

- **G9.** `getMessage`, `getStackTrace`, `getCause` or `getSuppressed` of a test exception throws an Error (one case each). The record is kept, that node has `partial == true`, a second ordinary failure of the run is whole, and `complete` is true.
  *Observe:* the file; paths: text for the first failure, structured for the second.
  *Control:* the same case with a `RuntimeException` gives the same path and the same `complete`. (`getSuppressed` is final in Java: override it through Groovy's metaclass, and assert that the override fired.)
- **G10.** `toString` of the top exception throws an Error: `ts` is null, the node is not `partial`, the record is kept, `complete` is true and the path is structured.
  *Control:* the same exception with a working `toString` has a non-null `ts`.
- **G11.** `getFailures` of a failed test's result throws an Error in `afterTest`; the root suite then ends with FAILURE. The file has `complete == false` and no `no_records_for_failed_task`.
  *Control:* the same run without the throw has `complete == true` and one record.
- **G12.** The same as G11 for `getFailures` of a failing suite BELOW the root (`afterSuite` of a descriptor that has a parent).
  *Control:* the same suite without the throw has `complete == true` and one record of kind `suite`.
- **G13.** `getParent` of a descriptor throws an Error in `afterSuite`; a later, normal root `afterSuite` writes a file with `complete == false`, and a record made earlier is unchanged.
  *Control:* without the throw, `complete` is true.
- **G14.** A stack trace array `[frame, null]` (the null is not the first element): the record is kept, the null is left out of `frames`, the node is `partial`, `complete` is true.
  *Observe:* the file; paths: text for this failure, structured for a second ordinary failure of the run.
  *Control:* the array `[frame]` is whole and structured.
- **G15.** Gradle's stand-in exceptions report the original class name through `getExceptionClassName()` (spec 13 item 2). When that method of a test exception returns an object whose `toString` throws an Error, the record is kept, `complete` is true and the node's `type` is the exception's own Java class name. `partial` is not asserted.
  *Control:* the method returns the string `com.example.agent.Named`, and `type` is that string.
- **G16.** For Gradle's own `PlaceholderException` standing for a class, `type` is the ORIGINAL class name. A cause that stands for a class without a package (`MyCheckError`) has `type == "MyCheckError"`, and the record path prints `causes: -`, the same row as the text path of the same XML (H10 `AMENDMENTS_R3.md`, item 2: a cause whose type has no package is ignored).
  *Control:* a stand-in for `com.example.agent.MyCheckError` has that `type`, and a cause is shown on both paths (the `causes:` row is not `-`). (Build the object by reflection on Gradle's constructor. If that fails the case is a FAIL, H5.)
- **G17.** `addTestListener` of one stub task throws an Error (and, in a second case, an `IllegalStateException`): the configuration action returns normally, and another stub task still gets exactly one listener.
  *Control:* the throwing stub counts one call.
- **G18.** The first write fails (the results folder cannot be written) AND `logger.info`, with which a failed write is logged (spec 3), throws: the root `afterSuite` returns normally.
  *Observe:* `returned`; no `ck-failures.json` and no `.ck-failures-*.tmp`.
  *Control:* the logger's counter is at least 1.

### D. `complete` and records that are not made (listener; L5, L6, L11, L13b, L15)
- **G19.** A failure without an exception object (`getRawFailure` returns null) is not dropped. Its entry keeps `dtype`, `dmsg` and `xm`; `ts` is null; `top` is a cut node (type `<cut>`, `partial` true, message null, no frames, `frames_total` 0, cause null). Only that failure takes the text path.
  *Observe:* (a) next to an ordinary failed test: two records, `complete` is true, the flag is absent; the null failure takes the text path with a reason that begins with `record is partial`, its three rows equal those of the text path for the same XML, and the ordinary failure is structured. (b) As the only failed test: one record, `complete` is true, the flag is absent. (c) One test with two failures of the same type and message, the null one first: two entries in that order, and the test takes the text path.
  *Control:* the same test with an exception object gives `partial` false and is structured. With a `getRawFailure` that throws, `complete` is false (L13b).
- **G20.** A failed test whose result has an EMPTY failures list gives no record and does not count as dropped: when it is the only failed test, `records` is empty, `complete` is true and `no_records_for_failed_task` is true.
  *Control:* the same test with one failure gives one record and no flag.
- **G21.** After 2,000 failed tests have been recorded, a class-level suite that ends with FAILURE and an empty failures list changes nothing: `complete` stays true and there are 2,000 records (L5: a suite record exists only when the suite has failures).
  *Control:* the same suite with one failure gives `complete == false`.
- **G22 (two threads; L15 (i)).** Thread A is held inside the recording of a failed test (its `getFailures` waits on a latch). Thread B calls the root `afterSuite`. A is released only after B was seen blocked or waiting, or had not returned for one second.
  (a) A's failure is ordinary: the file B writes holds that record, `complete` is true and the flag is absent.
  (b) A's failure has a `getRawFailure` that throws (L13b): the file B writes has `complete == false`.
  *Control:* the same calls one after the other on one thread give the same two files. All state of the listener is behind one lock (interface note), so B waits for A. Judge only the end state and use generous latch limits: the case may pass wrongly on a slow machine, but it must never fail on a correct listener.

### E. The second write (listener; E1, E2, L7, L7b)
**Rules.** The root `afterSuite` comes before the task hook. The first write, at the root `afterSuite`, never has the key `task_stop`. When the task hook is then called for the listener's own test task with a failure, a second write adds the top-level key `task_stop` (group F gives its value) and keeps the records, `complete` and the flag. The second write is built from memory, never from the file on disk. When the root `afterSuite` never fired, the hook writes nothing. When `state.failure` is null, the file is not rewritten. When group F leaves the key out, the file has no `task_stop`. When the hook's body or its write fails, the first file stays as it was, except that a failure of the final replacement step can leave no file (the reader then takes the text path). A hook error is logged and is not counted as a dropped record: `complete` describes failure records only, and a later write by the root `afterSuite` is not affected by it. Check: after a hook error that was provably injected before the replacement step, something is logged, the file is byte-identical with no `task_stop`, and a further root `afterSuite` call (a probe of the counter, not a supported sequence) writes `complete: true`; as a control, a record lost in `afterTest` gives `complete: false`. Nothing escapes to the caller.

- **G23.** The task hook adds a value to a file that was written (E1); it does not make up for a failed first write. The first write fails (the stub's output location throws once, at the root `afterSuite`); the test task then fails. No `ck-failures.json` appears, and nothing escapes.
  *Control:* the same calls without the throw give a file with `task_stop`.
- **G59 (a missing output folder is not created).** One failed test is recorded, and the XML output folder does not exist when the root `afterSuite` fires. The callback returns normally, the folder still does not exist, and no `ck-failures.json` and no `.ck-failures-*.tmp` is left under its parent. A missing folder is a failed write (L13b): when the case then creates the folder and calls the root `afterSuite` again, the file has `complete == false`, the earlier record unchanged and no `no_records_for_failed_task`.
  *Observe:* `returned`; the parent folder's listing after the first call; the file after the second.
  *Control:* the same two calls with the folder there from the start give the same record and `complete == true`.
- **G24.** After the test task's file was written, `afterTask` is called for a DIFFERENT task whose failure is the timeout chain. The file keeps its bytes and has no `task_stop`.
  *Control:* the same failure reported for the test task itself gives `task_stop == "timeout"`.
- **G25.** Order of calls: failed test T0, root `afterSuite`, failed test T1 (late), `afterTask` with a task failure. The rewritten file has the records of the first write (T0 only) plus `task_stop`.
  *Observe:* the records before and after are equal; feed the file to the renderer with an XML that holds both failures: T0 structured, T1 text.
  *Control:* T1 reported before the root `afterSuite` is in the file.

### F. Stop reason (listener; E3, L8, interface note)
Each case is a normal first write, followed by `afterTask` for the test task with the failure described.

**Rules.** The listener follows `getCause` from the task's failure: the failure and at most 10 `getCause` steps, so 11 links; a chain that loops ends. It compares class NAMES as text, for the class of each link and its superclasses (G26), so a stub class with the listed name, in a package of that name, is enough. It does not follow `getCauses()`. The first line that applies decides:

| Order | Some link examined | `task_stop` |
|---|---|---|
| 1 | is a `org.gradle.api.GradleException` whose message starts with `Timeout has been exceeded` | `timeout` |
| 2 | is a `org.gradle.api.internal.tasks.testing.TestWorkerFailureException`, or a `org.gradle.process.ProcessExecutionException` whose message contains `non-zero exit value` | `process_exit` |
| 3 | is a `org.gradle.api.internal.exceptions.MarkedVerificationException`, or has a message that starts with `There were failing tests` | the key is left out |
| 4 | none of these | `other` |

The value is never null. When `getMessage` or `getCause` of a link throws, the walk ends at that link and no later link is examined. A getter that returns null has not thrown.

- **G26 (L8).** The superclass walk examines the class itself and 10 superclasses; a step is one `getSuperclass()` call. A failure whose class is 10 `getSuperclass()` steps below `org.gradle.api.GradleException` and whose message starts with `Timeout has been exceeded` gives `timeout`; 11 steps below gives `other`.
  *Control:* the pair differs by one class.
- **G27.** A failure with a null message, caused by a `GradleException` with the timeout message, gives `timeout` (a null is not a throw, so the walk goes on).
  *Control:* the same head with an ordinary cause gives `other`.
- **G28.** The failure's `getMessage` throws an Error, or (second case) its `getCause` throws an Error, and its class is none of the listed ones: the second write still happens and gives `other`.
  *Control:* a counter shows that the getter was called; in a third case the timeout exception sits behind the throwing link and the value is still `other` (the walk ends at that link).
- **G29.** The failure's class is a subclass of `org.gradle.api.internal.exceptions.MarkedVerificationException` and its `getMessage` throws an Error: `task_stop` is left out. The link itself is still classified by its class names; only later links are not (interface note).
  *Control:* the same class with a working `getMessage` also leaves the key out, and G28 shows that a throwing getter alone gives `other`.

### G. Total capture budget at the edge (listener; L14)
**Rules.** B counts the bytes of the document as it is written to the file: one control character can take six bytes, and other characters may be escaped too. The budget is per task and is checked as each failure is added. The second write happens as usual after the budget is used up.

- **G30.** The limit B = 6,000,000 bytes applies to the LONGEST form the document can still take: with `complete` false (one byte longer than true) and with the longest `task_stop` value. A failure is kept exactly when that form, with the failure in it, is at most B.
  (a) A run whose longest form is exactly 6,000,000 bytes keeps its last failure: `complete` is true and all records are there. The file after a second write with `task_stop == "process_exit"` is then 5,999,999 bytes.
  (b) With one more ASCII letter in the varied message (see *Method*), so that the longest form is 6,000,001 bytes, that failure is not recorded: `complete` is false, the earlier records are unchanged and the flag is absent.
  *Observe:* file sizes on disk after the second write; feed both files to the renderer: all structured for (a), all text for (b).
  *Method:* use many failures of ordinary size, so that only the last one is near the limit and what stands between the records is counted too. Find the edge by MEASURING files the listener wrote for smaller inputs, never from assumptions about its JSON format. Give the last failure a cause, and vary only the message of that cause: it is stored in one place, while the message of the failure itself is stored in several. Check by measuring that one more ASCII letter there adds exactly one byte; choose lengths at which the number of digits of the stored length does not change. Keep that message below 8,000 characters and the number of failures below 2,000.
  *Control:* (a) and (b) differ by one byte of the document; if the size in (a) is not exact the case is a FAIL of its own set-up (H5).

### H. Matching a record to the XML failure (renderer by direct call; spec 5, D3, C13, C14)
The rules are in "Which path a failure takes", above.

- **G31.** Any failure entry of a record may match, not only the first. A record with two failure entries, where the XML failure's type and message are those of the SECOND: structured, and `at:` shows the second entry's frame.
  *Control:* an XML message that is neither entry's gives text.
- **G32 (non-ASCII).** Lengths are UTF-8 bytes. A record whose node message is `héllo` with its `_len` and `_sha`, and whose `xm`, `dmsg` and `ts` all differ from the XML, matches an XML message of the form `<type>: héllo`: structured. A second case has a non-ASCII `xm` with `_len` and `_sha` equal to the XML message.
  *Control:* the same files with one different letter in the XML message give text.
- **G33 (a cut never breaks a match, D3).** The LISTENER records an exception whose message is longer than 8,000 characters. In a row of cases one emoji (two UTF-16 units) starts at each position from 7,995 to 8,001 of the text `<type>: <message>`, and in a second row at the same positions of the message alone. Fed to the renderer, every case is structured.
  *Observe:* the path only; nothing is asserted about how the stored prefix ends (L12).
  *Control:* the same length with an ASCII letter there is structured, and an XML message that differs in its last character is text.
- **G34.** A failed case reported with `<error>` counts as a failed XML case (H10 `SHEET.md`), so its one matching record is used: structured, with the rows of the same case reported with `<failure>`.
  *Control:* that `<failure>` run.
- **G35.** A stored text WITHOUT `_len` and `_sha` is the whole text: when the XML message only begins with it, the failure takes the text path. All other text fields of the record differ from the XML too.
  *Control:* the XML message equal to the stored text gives structured.
- **G36 (an XML failure without `type`).** An XML failure element without a `type` attribute matches no record, because the XML type must equal the record's `dtype` or the type of its top node (spec 5). The failure takes the text path, even when its message equals the record's `xm`. Second case: the same with `"dtype": null` in the record. In both cases an ordinary failure of the same run, with `type`, is structured.
  *Observe:* the paths; the rows of the failure equal those of the same XML without JSON.
  *Control:* the same XML with the `type` attribute is structured in both cases.

### I. File shape, `task_stop` and task name (renderer; spec 5, 11, C3, C5, C15, sheet 2 R8 to R10)
**Rules.** A record of kind `suite` is never used for a failure, but its shape counts (in every record, also of this kind, `class` and `test` are texts). `task_stop` in a file is accepted only when it is the text `timeout`, `process_exit` or `other`. Any other value (another text, a number, a list, null) is `unknown`. It never makes the file unusable, never changes a path, and is never printed. `expected_task` is the full task path; when it is given, a file with another `task`, or with a missing, null or non-text one, is refused. The runner's `main()` always passes `:app:testDebugUnitTest`; a direct call without it skips the check.

- **G37.** A malformed record of kind `suite` (its `failures` is not a list; second case: a node field of a wrong type inside it) makes the whole file unusable: every failure takes the text path.
  *Control:* the same file with a well-formed suite record: the test's failure is structured.
- **G38.** The same holds for a wrong type inside a SUPPRESSED node (a number as `message`), directly under the top node and under a cause, also when the bad node belongs to another test.
  *Control:* the well-formed file is structured.
- **G39 (what the listener writes, the reader accepts).** The LISTENER records one failure with a chain of 28 exceptions and one ordinary failure. Fed to the renderer, the file is not refused: the long chain takes the text path and the ordinary failure is structured.
  *Control:* the file on disk has `complete == true` and a `partial` node.
- **G55 (the reader's floor).** The reader accepts a path one node longer than the listener can write. The listener's longest path is 25 exceptions and one cut node (26 nodes), so a file with a path of 27 nodes is not refused. Write the file by hand, with 27 whole nodes on one path: (a) all linked by `cause`, (b) all linked by `suppressed`. The file also holds a second, ordinary failure of another test.
  *Observe:* both failures are structured in (a) and in (b). No upper limit is asserted.
  *Control:* the same files with a number as `message` in the 27th node: both failures take the text path (C3).
- **G40.** A valid file with `"task_stop": null`: `flags["task_stop"]` and `stop["task_stop"]` are `unknown`, and the file is used (structured).
  *Observe:* also through `main()`: `record.json` has `task_stop` equal to `unknown`, and the report has no `TEST DID NOT FINISH` line when a test failed.
  *Control:* the same file without the key: no such key in `flags`, `stop` or `record.json`.
- **G41.** The task name is compared as a whole. With `:app:testDebugUnitTest` expected, files with the task `testDebugUnitTest`, `x:app:testDebugUnitTest` and `:app:testDebugUnitTest2` are each refused: every failure takes the text path.
  *Control:* the exact name is structured.
- **G42.** A file refused for its task gives no stop value: with `task_stop == "timeout"` and `no_records_for_failed_task == true` in it, `flags` and `stop` hold neither key.
  *Observe:* also through `main()` with a failed build: no `TEST DID NOT FINISH` line.
  *Control:* the same file with the expected task gives the timeout sentence.

### J. Freshness, copying and rows (spec 4, C2, C7, C8, C17, C19, C20)
**Rules.** `copy_results` returns the number of `TEST-*.xml` files copied and the list of names it refused. It copies `ck-failures.json` only when it is a plain file, at most 8,388,608 bytes, and not older than `json_newer_than` (`newer_than` when that is not given); the modification time is kept. This file counts toward the limit on the total size, but neither in the returned number nor against the limit on the number of files. A file that is there but is refused is in the list of refused names; a missing file is not, and it is no error. No link is followed. The age is compared in whole seconds: a file from the same second as the bound is accepted. The fractional part of the bound is discarded before the comparison, so a file written earlier within the same second also passes; this is a known limit. Through `main()` the bound for `ck-failures.json` is the start of the run. The reason for a text path goes only into `record.json`, never into the report.

- **G43.** A `ck-failures.json` whose modification time EQUALS the bound is accepted: by `load_structured(min_mtime=T)` and by `copy_results(json_newer_than=T)`, T a whole second. With a fractional bound T + 0.75, files with modification times T + 0.25 and T are accepted and T − 0.25 is refused, by both.
  *Control:* one second older is refused by both.
- **G44.** The runner sets no age bound for XML files: an XML result with modification time 0 (the epoch) is copied by `copy_results(newer_than=0)`, and through `main()` it is counted in `TESTS:` with its FAIL line.
  *Control:* the same file with the current time gives the same report.
- **G45.** The results folder holds one good XML file, a FOLDER named `TEST-dir.xml` and a FIFO named `TEST-fifo.xml` (H10 `SHEET.md`: an entry that breaks the file rules is ignored without failing the run). `copy_results` returns normally within the time limit, and only the good file is copied.
  *Observe:* also through `main()`: a full report whose counts are those of the good file, and no traceback.
  *Control:* the folder with only the good file gives the same report.
- **G46.** Through `main()`: two failed tests, one with a matching record and one without. `failure_paths` in `record.json` has exactly two entries, one structured and one text with a reason.
  *Control:* the number of entries equals the `failed` count of the `TESTS:` line.
- **G47 (recorded departure (e); spec 5, C8).** A frame whose file name contains a `)` that no later `(` follows (such as `Foo(1).kt`) is shown on neither path; the text path does not count it in `omitted frames:`, the record path does, so that number differs. Use one such frame, with the file name `Foo(1).kt`, a file the role can see, next to an ordinary visible frame.
  *Observe:* the `at:` and `causes:` rows of the failure are equal with and without the JSON, and the number in `omitted frames:` is higher by one with it (path structured).
  *Control:* the same case with `Foo1.kt` is structured, shows the frame on both paths and omits nothing.

### K. Listener set-up and shared frames (listener; L3, L10)
**Rules (L3, L3b).** A test task without a timeout of its own gets a default (a "convention") of 1,200 seconds. The system property `ck.testTimeoutSeconds` changes it to a whole number of seconds from 1 to 86,400 (G48 covers blanks around the number). Any other value (`"0"`, `"-5"`, `"86401"`, `"abc"`, `""`) sets no default. A timeout that the task already has is not replaced. An exception from the call that sets the convention does not escape.

- **G48.** Spaces, tabs and line ends around the number are ignored. The approved spec does not cover this case. This is input tolerance, not a security control. With `ck.testTimeoutSeconds` = `" 600 "`, and with a tab before and a line end after `600`, the convention is 600 seconds.
  *Observe:* the stub task's timeout convention.
  *Control:* `"600"` gives 600, and `"6 00"` gives none.
- **G58 (a missing default is logged).** The listener logs one fixed line at warn level (`logger.warn`) when no default timeout is set because (a) the value of `ck.testTimeoutSeconds` sets none (L3), or (b) the call that sets the convention throws (L3b). The line repeats neither the value nor any text of the exception. With the configuration cache requested the listener does nothing (section 1.3), so it logs nothing.
  *Observe:* the stub task and its project give out one logger that records every call at every level, with the message and all arguments. Each run is fresh and has one stub task.
  (a) For each of `"0"`, `"-5"`, `"86401"`, `"abc"`, `""`, `"6 00"` and `"BUILD SUCCESSFUL zq7"`, the configuration action makes exactly one logger call, and it is a `warn`. The line is the same for all seven values, and it contains neither `BUILD SUCCESSFUL` nor `zq7`.
  (b) The stub's `convention` throws, once with the property unset and once with `"600"`. The two exceptions differ in class and in message (`BUILD SUCCESSFUL zq8` and `zq9`). The action returns normally and makes exactly one logger call, a `warn` with the same line as in (a). Neither the message text nor any argument contains the exception, its class name or its message.
  *Control:* with a `convention` that works, the property unset and `"600"` give no logger call. In (b) a counter shows that the stub threw. With the configuration cache requested and the value `"abc"` there is no logger call, no convention and no listener.
- **G60 (a logger that throws).** A failing `logger.warn` changes nothing but the lost line: the configuration action returns normally, the task still gets its listener, and another stub task is set up as usual.
  *Observe:* `logger.warn` records its call and then throws the marker class of H3 (second case: an `IllegalStateException`). One run with the value `"abc"` (no convention) and one with the property unset and a `convention` that throws. In each there are two stub tasks: both actions return normally and each task has exactly one listener.
  *Control:* a counter shows that `warn` was called once for each task.
- **G61 (a bad value and a task with its own timeout).** A task whose project already set a timeout keeps it (L3). With a value that sets no default, the listener sets no convention and still logs the fixed line of G58 once: the line reports the bad value.
  *Observe:* a stub task with its own timeout of 30 seconds and the value `"abc"`: the timeout is still 30 seconds, no convention is set, and there is exactly one `warn`, the same line as in G58.
  *Control:* the same task with `"600"`: the timeout is still 30 seconds and there is no logger call.
- **G49.** For a suppressed exception, the enclosing trace is that of the exception that holds it (`in_common`, data contract). With the top trace `[a, x]` and the suppressed trace `[b, x]`, the suppressed node has `in_common == 1`.
  *Observe:* the file; the `at:` row on the record path equals the row of the text path (x is shown once).
  *Control:* the suppressed trace `[b, y]` gives `in_common == 0`, and y is shown.

### L. The report through `main()` (stub build)
**The four sentences (sheet 2; exact text, one line each).**
- timeout: `TEST DID NOT FINISH: the tests were stopped at the time limit (20 minutes unless the project sets its own); later results are missing.`
- process_exit: `TEST DID NOT FINISH: the process running the tests ended early (for example System.exit or Runtime.halt); later results are missing.`
- generic: `TEST DID NOT FINISH: the test run stopped before it ended normally; later results are missing.`
- runner timeout (the "fourth sentence"): `TEST DID NOT FINISH: the build was stopped at the runner's time limit; no test results were collected.`

**When each is printed (sheet 2, R1 to R8, R11, R14, R15).** At most one sentence is printed. The first line of this table that applies decides. "Valid file" means: `ck-failures.json` was accepted.

| Order | Situation | Printed |
|---|---|---|
| 1 | the build has exit status 124, the role is `ck-test`, and the command is `test <Class>` or `test-all` (no valid file is needed; one that the build left is not read) | runner timeout |
| 2 | any other command (`compile`), any other role | nothing |
| 3 | the build was successful, or there is no valid file, or an XML file cannot be read | nothing |
| 4 | `task_stop` is `timeout`, whatever the number of failed tests | timeout |
| 5 | `task_stop` is `process_exit`, whatever the number of failed tests | process_exit |
| 6 | the flag `no_records_for_failed_task` is true and no test failed (`task_stop` is absent, `other` or unknown) | generic |
| 7 | everything else, for example a plain failing test, or `other` with a failed test | nothing |

A printed sentence is exactly one of the four texts, with nothing added. After exit status 124 no result file is copied, so the report has `TESTS: run 0, failed 0, skipped 0`.

**Reasons (C19).** The reason in `failure_paths` tells apart: no file, a stale file, a file that is too large, an unsafe type (link, folder, FIFO), an incomplete file, a wrong shape and a wrong task. A refusal at copy time does not become the reason for no file.

- **G50 (spec R3, C17 to C19).** One failed test; the stub leaves, in separate runs, a `ck-failures.json` that is (i) a link to a valid file, (ii) a folder, (iii) a FIFO, (iv) a valid document padded to 8,388,609 bytes, (v) a valid file one hour old, (vi) absent. The report is the same in all six. In `failure_paths` the path is text, and the reason of (i) to (v) is never the reason of (vi). Take three groups: the unsafe types (i, ii, iii), the oversize file (iv) and the stale file (v). No reason of one group equals a reason of another group; whether (i), (ii) and (iii) share a reason is not asserted. Each reason equals the one `load_structured` gives for the same kind of file in a folder it reads directly (for (v), called with `min_mtime` set to the current time).
  *Control:* a valid fresh file is structured.
- **G51.** The stale file of G50 (v) is not copied: `results/` in the run folder holds the XML but no `ck-failures.json`, and `copy_rejected` in `record.json` contains `ck-failures.json`.
  *Observe:* the run folder and `record.json`.
  *Control:* a valid fresh file is in `results/` with its modification time kept, and `copy_rejected` is an empty list.
- **G52.** When a sentence is due, it is the very next line after the `TESTS:` line, before the first FAIL line (spec 11, Placement: right after the status). One case for each of the four sentences. For the runner-timeout sentence the stub exits with status 124.
  *Observe:* the report's lines.
  *Control:* the same run without what makes the sentence due has exactly one `TESTS:` line and no sentence. For the timeout and process_exit sentences: the file has no `task_stop` and no `no_records_for_failed_task`. For the generic sentence: the file has neither key. For the fourth sentence: the stub exits with status 1 and the file has neither key.
- **G53 (the sentence and the line limits; sheet 2 R12, H10 `SHEET.md`, spec 11 Placement).** The sentence is protected like the `TESTS:` line: the line limits never remove it, and it never cuts a failure block in two. Run a failed build with 40 failed tests and N `rejected:` lines (create N extra files in the agent folder of the workspace after `build`, for example `Rej001.kt`, each holding bytes that are not valid UTF-8; each gives one `rejected:` line; the case checks this for N = 36), once with `task_stop == "timeout"` and once without the key. N takes 0, every value from 36 to 52, every value from 140 to 160, and 200. With the sentence, for every N:
  (a) the sentence is printed exactly once, and so is the `TESTS:` line;
  (b) the report has at most 160 lines;
  (c) every FAIL line is followed by its three rows, up to the end of the report;
  (d) at least one whole failure block is printed, with and without the sentence (`AMENDMENTS_R3.md` item 15: failure blocks are never fully crowded out). Where the run WITHOUT the sentence prints fewer than N `rejected:` lines, both runs print the same number of failure blocks. For every other N the sentence may cost one block, and the two numbers are not compared.
  *Control:* the runs without the sentence meet (b) and (c); at least one N in 36 to 52 and one in 140 to 160 prints fewer than 30 blocks, and at least one N reaches the condition in the second sentence of (d). Otherwise the sweep missed the limits and the case is a FAIL.
- **G54.** A build is successful only with exit status 0 AND `BUILD SUCCESSFUL` in the log. The stub exits 0 but its log does not contain `BUILD SUCCESSFUL`; one test failed and a valid file has `task_stop == "timeout"`. The report says `BUILD FAILED`, prints the timeout sentence, and the exit status is 1.
  *Control:* the same files with `BUILD SUCCESSFUL` in the log and exit 0: no sentence.

### M. A missing `dtype` key, and the runner's time limit (ordered by the owner on 2026-12-25)
- **F1 (a failure entry without the key `dtype`).** A file that is valid except that one failure entry has no key `dtype` never stops the report. The missing key is a wrong shape: every failure of the run takes the text path with a reason that is not the reason for a missing file, and the rows are those of the same run without JSON.
  *Observe:* (a) by direct call: `filter_results` returns, and `paths` has one text entry per failed test; (b) through `main()`: a full report equal to the run without JSON, no traceback on stdout or stderr, the same exit status, and the reason in `record.json`.
  *Control:* the same entry with `"dtype": null` is valid and structured when the top node's type and `xm` match the XML.
  *Also:* remove each key of the contract in turn (document, record, failure entry and node; one file per key). `filter_results` returns normally every time, each failed test has exactly one entry in `paths`, and each text entry has a reason. For keys other than `dtype`, which path is taken is not asserted.
- **F2 (a stub build that passes the runner's time limit is reported like a real timeout).** The stub writes a build log without `BUILD SUCCESSFUL`, a failing `TEST-*.xml`, a valid `ck-failures.json` with `task_stop == "timeout"`, and its process id; then the SAME process sleeps 60 s (no child process). `CK_RUN_TIMEOUT` is 3. Only F2 uses a stub that overruns the limit.
  *Observe:* the runner returns well before 60 s; no traceback; the report has `BUILD FAILED (exit 124)`, `TESTS: run 0, failed 0, skipped 0` and the runner-timeout sentence once, and no other sentence; no result file is in the run folder's `results/`; `record.json` has no `task_stop`. The stub process is gone when the runner has returned.
  *Control 1:* a stub that writes the same files and exits 124 at once: the two reports and exit statuses are equal.
  *Control 2:* a stub that sleeps 1 s and exits 1 gives `BUILD FAILED (exit 1)`, the counts of the XML and no runner-timeout sentence.
  *Also:* `ck-test compile` and `ck-code compile` with the sleeping stub give a report with `BUILD FAILED (exit 124)`, no traceback and no `TEST DID NOT FINISH` line (sheet 2, R15).

## 4. What cannot be observed from outside (review items, not for the writer)
- **V1.** That ONE lock covers all shared state of the listener (L15 (i)). G22 shows its effect for two orders of calls only.
- **V2.** Which sentence would be chosen for combinations that `main()` never produces: the runner's time limit together with a successful build, or with a stop value (after a time limit no file is read).
- **V3.** State carried from one run to the next inside one process. The runner handles one run per process.
- **V4.** That real Gradle hands a test exception with throwing getters to the listener in the form used in G9, G10 and G15. The stub harness shows the listener's side only.
- **V5.** That a hung test is really stopped by the default timeout. This needs a real run (OD9).
- **V6.** That the real build script's time limit behaves as F2. The suite can only drive the stub build.
- **V7.** What happens to child processes of a stub or build that passes the limit. Sheet 2 R16 covers processes that survive.
- **V8.** An `OutOfMemoryError` or another failure of the JVM itself inside a callback (spec R11: it cannot be caught afterwards).
- **V9.** Where the reason for a refused `ck-failures.json` is kept when no test failed: `failure_paths` has one entry per failed test, so it has none then (owner, 2026-12-28: a review item).

## 5. Not required here
The exact wording of reasons other than `no file`, `incomplete` and, in G19, the beginning `record is partial`; counts that belong to one JVM or Gradle version; the order of `failure_paths`; how the listener formats its JSON; the wording of the log line of G58; frame file names with parentheses other than the one in G47; Android; the background rules and the **Rules** paragraphs beyond what a statement asks (the **Check:** of the task hook's Rules paragraph is required).

## 6. Questions for the owner: all answered on 2026-12-28
- **S6-Q1 (F1).** ANSWERED: one missing key makes the whole file unusable, so the whole run takes the text path (the coordinator's reading of the owner's agreement that one missing key rejects the whole file).
- **S6-Q2 (F2).** ANSWERED: yes, the overrunning stub process must be gone when the runner returns.
- **S6-Q3 (G1, G2, G26).** ANSWERED: L9 stands; in the coordinator's reading, on which the ordered depth limit rests, a link is one exception, so 25 exceptions are kept and the 26th is cut, for cause and suppressed links alike. The superclass walk of G26 is the class itself plus 10 superclasses. A separate ruling of the same day: the reader accepts a path one node longer than the listener can write (G55).
- **S6-Q4 (G6 to G8, G56, G57).** ANSWERED: G6 to G8 use no fixed number for the two frame budgets. One case per budget asserts the exact number of spec section 3 (G56, G57); sheet 1 L10d is amended for these two cases.
- **S6-Q5 (G30).** ANSWERED: the worst case, that is the longest form the document can still take.
- **S6-Q6 (G4, G5).** ANSWERED: the second place of a shared exception object is cut.
- **S6-Q7 (G14, G15).** ANSWERED: the record is kept.
- **S6-Q8 (G20).** ANSWERED: an empty failures list gives no record and does not count as dropped.
- **S6-Q9 (section C, G28, G29).** ANSWERED: yes, `java.lang.Error` is included, and the isolation also covers a throwing `addTestListener`.
- **S6-Q10 (G23).** ANSWERED: no, after a failed first write the task hook does not write the file.
- **S6-Q11 (G31, G36).** ANSWERED: (a) any failure entry of a record may match; (b) an XML failure without `type` matches no record.
- **S6-Q12 (G52, G53 d).** ANSWERED: (a) yes, the sentence comes directly after the `TESTS:` line; (b) "room" means the H10 minimum of one failure block. The stricter second part of G53 (d), the equal number of blocks, stays (owner, 2026-12-28).
- **S6-Q13 (G54).** ANSWERED: yes, a build is successful only with exit 0 and `BUILD SUCCESSFUL` in the log.
- **S6-Q14 (G50, G51).** ANSWERED: (a) yes, one kind of refusal has one reason text, whether the copy or the reader refused the file; (b) the key is `copy_rejected`.
- **S6-Q15 (G48, G58, G59).** ANSWERED: (a) blanks around the number are ignored, with the reason given in G48, and a missing default is logged (G58; widened by the owner on 2026-12-28 to a failing convention call, at warn level, and not for the configuration cache); (b) no, the listener does not create a missing folder unless L13b requires it, and L13b does not (G59); (c) no statement on a fractional age bound (superseded 2026-12-31: G43 states it).
- **S6-Q16.** ANSWERED: the suite is `sep/test_h12_limits.py`; helpers may be copied, cases may not. No helper file is given with this sheet (section 1.1).
- **S6-Q17.** ANSWERED: handled outside this sheet, as a separate listed change. Nothing in it is for this writer.
- **S6-Q18 (G47).** ANSWERED: the difference is recorded departure (e) of spec section 5; sheet 4 C7 and C8 include it.

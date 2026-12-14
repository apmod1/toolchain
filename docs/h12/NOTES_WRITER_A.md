# NOTES_WRITER_A (H12, structured failure capture), branch ci/structured-h12

Nothing committed or pushed. Scratch work was under /tmp only (/tmp/ck_sf_probe, /tmp/ck_mut, /tmp/ck_run_extra); no sudo, no network.

## What I wrote
1. `sep/ckrunner/ck-structured-failures.init.gradle`: the fixed listener (JSON version 2). One `allprojects { }` block, no `import`, fully qualified names.
2. `sep/runner/ck_run.py`: renderer change. `filter_results(resdir, ws, guard, ref, prod_names, rule=None, paths=None)` still returns the same 4 values.
   `main()` writes `"failure_paths"` into `record.json`. `collect_outputs` has a new optional argument `since`.
3. `sep/runner/handoff.py`: `copy_results` also copies `ck-failures.json`.
4. `sep/test_handoff.py`: 16 added cases (50 total, was 34); no existing case touched.
5. `sep/test_ck_structured.py`: new suite, 122 cases.
6. `sep/fixtures_structured/`: `listener-output.json` (REAL output of the listener, invented exceptions), `probe-build.gradle`, `make_listener_output.sh` (regenerates it; needs /opt/cktools).

## Review items from REVIEWER_NOTES.md, and where each is tested
| Item | Where it is done | Where it is tested (test_ck_structured.py unless said) |
|---|---|---|
| Compare against a guarded `toString()` of the top exception (`ts`), older forms as fallbacks | listener (`ts`), `sf_pick` (order: toString, Gradle detail message, plain message, `type: message`, white-space folded) | "match:" cases (LF/CR/CRLF, plus against the real listener record `multiline`), "match fallback:" cases (one per form, tag checked), mismatch cases (message, type) |
| CR / CRLF / LF normalised | `sf_norm` in the reader, `norm` in the listener (before length and hash) | match cases above; contract case: listener `ts_len`/`ts_sha` equal the Python digest |
| `frames_total` per node, cut frames added to omitted | listener writes `frames_total` and `in_common`; `sf_frames` returns the cut count; `sf_rows` adds it | "frames_total" cases: real fixture (320 frames, 300 kept, omitted 20), 400 frames in unseen files = 400 same as text path, `sf_frames` unit cases |
| Long message: prefix + length + hash | listener `putText` (prefix 8000 chars, `_len` = UTF-8 bytes, `_sha` = SHA-256 of the CR/CRLF-normalised text); `sf_same` | "long message" cases: 9000 chars match, same length and prefix but other last char does NOT match, real listener output |
| Synchronized list | `Collections.synchronizedList`, snapshot under `synchronized` | listener static case; not exercised with real concurrency |
| Class-level failures | listener comment `CLASS-LEVEL FAILURES`; `suite` records are never used by the reader | "class-level failures" cases (testcases `classMethod`/`initializationError` with only a suite record: text path, why `no record for this test`; a `classMethod` testcase WITH a test record: structured) |
| Stale `ck-failures.json` | handoff: `newer_than`/`json_newer_than`, mtime kept on the copy; reader: `SF_MIN_MTIME` (set in `main()` to the run start) | "a file older than the run is stale", "freshness is off ... SF_MIN_MTIME 0", handoff cases (stale, independent bounds), `main:` case with an old JSON, chain case (copy keeps mtime so the reader still refuses it) |
| handoff must copy the file | `copy_results` | test_handoff.py cases "ck-failures.json: ..." (copied, mtime kept, mode, absent, symlink, FIFO, folder, size cap, stale, bounds, total cap, not counted as XML, CLI used by sb_build.sh, missing folder) |
| Record which path each failure took, coordinator-only | `paths` argument; `main()` -> `record.json` `failure_paths` | "interface:" cases, every fallback case (exact dict compared), `main:` cases |
| Nothing about the path in the agent report | nothing is added to `lines` | "visible rows" cases (word search, structured rows == text rows), `main:` stdout case |
| Forged nested text (LF, CR, CRLF) | rows come from fields | "forged nested" cases (real listener JSON): no `Forged`/`CartTest.kt:99` in rows; CONTROL case shows the text path does show it |

Fallbacks tested one by one (each also checks the rows equal today's text rows and the recorded reason): no file, bad JSON, bad UTF-8, JSON not an object, wrong version (1 and missing), incomplete (false and non-boolean), missing/invalid fields, unknown record kind, no record for the test, suite-kind record, two records for one XML case, partial node, message mismatch, type mismatch, symlink, FIFO, folder, over the size cap, stale.

## What I ran (all in the hidden helper; for the three suites that need env vars I used a COPY of the helper with `--setenv` lines, /tmp/ck_run_extra/run_env.sh, same bwrap options)
| Suite | Result |
|---|---|
| test_ck_structured.py | 122 / 122 |
| test_handoff.py | 50 / 50 |
| test_ck_run.py | 290 / 290 |
| test_ck_names.py | 85 / 85 |
| test_frames.py | 4 / 4 |
| test_sb_ws.py | 166 / 166 |
| test_ck_diag.py | 15 / 15 |
| test_h10_round3.py (SEP_UNDER_TEST = c4/sep) | 155 / 155 |
| test_h10_blind.py (SEP_UNDER_TEST = c4/sep) | 266 / 266 |
| test_h10_deep.py (SEP_UNDER_TEST = c4/sep, SEP_BASELINE = `git archive HEAD sep` = the branch start) | 450 / 451. The one FAIL is the control "ck-test test differs between baseline and program under test" (baseline does not copy the name). It fails identically when I set BOTH variables to the unmodified HEAD, so it is not caused by my change: that control needs an older baseline than HEAD. Not mine to fix. |
Real Gradle 9.3.1 (from /opt/cktools, `--offline --no-daemon`, GRADLE_USER_HOME under /tmp): the listener compiles and applies, and its real callbacks (`afterTest`, `afterSuite`) ran inside Gradle's JVM when I called them from a task with invented, real `Throwable`s wrapped by `TestFailure.fromTestFrameworkFailure` (javap shows that method exists). The JSON in `listener-output.json` comes from that run and is read by the Python tests. This also verified: the closure-in-anonymous-class capture works, the cycle guard gives a `partial` node, a throwing `getMessage` gives `partial`, `ts` is null when `toString` throws, `in_common`/`frames_total` are right, atomic rename works.
Sanity mutations (copies in /tmp/ck_mut, not in the repo): I changed ck_run.py and handoff.py in 13 places (no sf_norm on the XML text, no cut count, no stale check, no toString attempt, no hash compare, no partial check, whole message instead of first line, no count check, wrong record key name, no link check, no utime, no json bound, no total cap on json). Each made at least one test fail. One survived the first version of the suite (skipping `sf_norm` was hidden by the "folded" fallback, because I only asserted `path == structured`); I then made the line-end cases assert the tag `matched on toString` and added cases against the real record; the mutant is now caught (4 FAIL).

## What I could NOT check (UNVERIFIED)
- No real failing JUnit test through Gradle's test executor. No JUnit jar is allowed to me: one exists in the owner's cache (`/media/temp_storage/gradle-home-owner/caches/modules-2/files-2.1/junit/junit/4.13.2/.../junit-4.13.2.jar`), but the brief said not to touch other folders, so I did not copy it. With it, a synthetic project could run real failing tests through the listener (that is the one run REVIEWER_NOTES asks for).
- Therefore unverified: that `afterTest`/root `afterSuite` fire as assumed in a real run (including after test-JVM kill), whether a class-level failure arrives as a `classMethod` test or a suite failure, that Gradle's copy of the exception (`PlaceholderException`) returns the original frames/suppressed/toString, that the XML `message` attribute equals `toString()` of the top exception (the reader tries four forms, so it should survive either, but the path record is the only evidence), the XML escaping of line ends (the tests use `&#13;`/`&#10;`), several failures of one test, multiple Test tasks writing the same folder (a later task overwrites `ck-failures.json`; the reader's count check then sends mismatches to the text path), parallel forks.
- Android `testDebugUnitTest`: not run. Sandbox path (`/opt/ck-sandbox/init.gradle`, `ck-sandbox-run`) and `redirect-build.init.gradle` paste: not done (root). `ck-run-gradle` accepts one `-I` path; use the paste route (D4).
- Gradle's compiled-script cache writability (A3/H3) is untouched.
- `getExceptionClassName` is internal API, read by reflection and guarded.

## Choices NOT in DECISIONS_H12.md
1. JSON version is 2 (new fields); the reader accepts only 2. v1 files fall back (`wrong version`).
2. Field set: `ts` (+`_len`,`_sha`), `dmsg`/node `message` with `_len`/`_sha`, `frames_total`, `in_common` (frames shared with the enclosing trace, computed in the listener from the full stacks so the cap cannot corrupt it), `suppressed_total`, `partial`.
3. A failure whose tree has any `partial` node (getter threw, depth/node/suppressed cap, cycle) uses the TEXT path, so cuts are never silent (D3). `complete` is false when records were dropped by the 2000-record cap.
4. Match order and one extra fallback: white-space-folded comparison (from the draft). The type check (`xml type in (dtype, top.type)`) stays from the draft; a wrong guess here would show as `type mismatch` in the record.
5. The XML and the records are paired per (classname, name) key; if the number of failed XML cases differs from the number of records for that key, that key uses the text path; otherwise records are consumed in order, once each.
6. `kind: "suite"` records are written by the listener but never used.
7. Freshness: two layers. `copy_results(..., json_newer_than=None)` applies `newer_than` to the JSON (own bound possible) and keeps the source mtime on the copy; `ck_run.py` sets `SF_MIN_MTIME` (module global, run start) in `main()` and refuses an older file. A module global was chosen because the `filter_results` signature was fixed. `collect_outputs` passes the run start; the XML rule is unchanged (still no bound in the main path; the wrapper deletes old results before a test run).
8. handoff: the JSON has its own cap (8 MiB), counts in the total size cap but not in the file count; a present but refused file is listed in the rejected names, an absent one is not. If setting its mtime fails the copy is removed (listed as rejected).
9. `paths` entries use the XML `classname`/`name`; `why` strings are short fixed phrases ("matched on toString", "no file", "stale", "message mismatch", ...); none contains test output. `record.json` always gets `failure_paths` (empty list if none) for ck-test runs; the mutant record is unchanged.
10. The listener writes the file inside the JUnit XML folder with `logger.info` on failure (not a warning, so it does not reach agent-visible logs).
11. Listener `ts` only for the top node; nested nodes have message only.

## Files changed
- M `sep/runner/ck_run.py`
- M `sep/runner/handoff.py`
- M `sep/test_handoff.py` (additions only)
- A `sep/ckrunner/ck-structured-failures.init.gradle`
- A `sep/test_ck_structured.py`
- A `sep/fixtures_structured/listener-output.json`, `probe-build.gradle`, `make_listener_output.sh`
- A `NOTES_WRITER_A.md` (this file)
(`NOTES_WRITER_B.md`, `.github/`, `scripts/` in the same checkout are not mine.)

---

# Round 2 (fixes after two verifiers' real Gradle runs)

## Item by item (each verified by me before changing)
1. **Configuration cache (confirmed).** Reproduced the failure with the old listener's design (verifier log /tmp/h12v1/e2k_cc.out). Fix: the listener returns at once when `gradle.startParameter.isConfigurationCacheRequested()` (javap-checked in 9.3.1; read as `configurationCacheRequested`, and if reading throws it also does nothing). The runner already uses `--no-configuration-cache`, so the paste route never loses data there; with the cache on, no file is written and the renderer takes the text path (`no file`).
   Proven with real offline Gradle 9.3.1 on a real JUnit 4.13.2 project (private GRADLE_USER_HOME under /tmp, jars copied from the verifier's /tmp copy): (a) `-I listener test` without cache: ck-failures.json written; (b) `--configuration-cache -I listener test`: no build failure from the listener (exit 1 only from the 30+ failing tests, same as without the init script), "Configuration cache entry stored", no JSON; (c) `org.gradle.configuration-cache=true` in gradle.properties, run twice: "entry stored" then "entry reused", no failure, no JSON.
2. **Frames cap (confirmed, fixed).** Per-node cap is now 1024 (the JVM's own default). A trace longer than 1024 marks the node `partial` (text path), and there is a frame budget of 20000 per failure and 60000 per task; running out marks the node partial. So nothing is cut silently. Result with B's project, real run (/tmp/ck_h12r2, `scripts/ci/structured/accept.py` unchanged): **0 FAIL, 82 PASS, 11 INFO/NOTE**; DeepStackTest.deepCause, deepInTestCode and deepInProductionCode: path structured, "rows equal" (deepCause: `at: DeepStackTest.java:27, DeepStackTest.java:25`, omitted 363 on both paths); A-min 33 of 33 failures structured; E (XML equal with and without the init script) PASS for all tasks. The test of the old 300 cap "frames_total (real listener output)" no longer holds by design: it now asserts 320 frames all kept (omitted 0), and I added the real 1024-frame case (rows equal to the text path). The renderer's cut accounting (frames_total > kept) is still covered by the synthetic 400-frame cases.
3. **mutate_handoff.py (confirmed).** The anchor now reads `...os.path.join(rundir, "results"), json_newer_than=since)`. Run: 24 mutants, no "NOT APPLIED", `killed 23 / 24`, the one survivor is "no per-file cap" (documented as expected in the script). See the final run below for the number after the last edits.
4. **Survivors.** One new test for each, and each fails when the fault is put back (copies in /tmp/ck_mut2): M33 ("fallback guard: a stored prefix ..."), N01 (in_common larger than frames_total, and a negative one), N09 (two "type check" cases), N11 (test_handoff.py: patched `os.utime` raising), N14 (constant asserted AND an 8,000,001-byte file is "too big", 8,000,000 is read), N20 ("retries"). Also the item 5 and xm mutants are caught.
5. **Numerics.** `v` must be an int (2.0 and true refused, `wrong version`); `frames_total` is bounded (100,000), `in_common` in 0..frames_total; a 4000-digit number gives `bad shape`.
6. **toString claim (confirmed by the real XML).** The XML message is `type + ": " + details.message` (bare type when the detail message is null; `type: ` when it is empty). The listener now records `xm` = exactly that (plus `_len`/`_sha`), the reader tries it first (and builds it from dtype/dmsg when `xm` is absent); label `matched on type: detail message`. `toString` stays as a fallback only (label `toString`), and the comments/wording in the listener and this file are corrected: the Round 1 text above that says "the XML message attribute looks like toString" and "matched on toString" is superseded. The `ts` field is kept as a fallback only.
7. **Listener nits.** Unique temp file via `Files.createTempFile` in the output folder (then set to rw-r--r--, because createTempFile makes it owner-only and the runner's owner must read it; checked on a real run: mode -rw-r--r--, no temp file left), then the move. `no_records_for_failed_task: true` is written when the root suite failed and zero records were collected (real run: testExit, testHalt, testCycle have it; `complete` stays true). `make_listener_output.sh` now runs the SHIPPED file with `-I` on a real JUnit project (`fixtures_structured/gen/`), needs `JUNIT_JARS=<folder with junit-4.13.2.jar, hamcrest-core-1.3.jar>` (not in the repository). `probe-build.gradle` (which called the listener directly through a rewritten copy) is deleted. `listener-output.json` is now the real file from that run, and `listener-output-xml/` holds the real XML of the same run; a new test renders the real XML with the real JSON.
8. **SF_MIN_MTIME default 0 (not changed).** Known property: `main()` always sets it to the run start before `filter_results` is used; the default 0 (no freshness check) is for direct callers and unit tests, and the existing test that asserts it is kept. Documented in a comment at the constant.

## Things I found along the way
- A class-level failure (`@BeforeClass`) arrives as kind `test`, name `classMethod` (real run, also my own `SetupTest` fixture): it matches like any test. The synthetic `suite` record in the tests is now added by the test code (the shipped listener never produced one in any real run); the old suite-record cases are kept.
- `ts` for an exception without message is the bare type, with an empty message `type: `; both equal the XML, via `xm`.
- A custom `toString()` or a throwing `getMessage` (partial node, text path) both behave as described in the verifiers' runs.

## Tests changed (not weakened)
Wording and expected labels only, because item 2 and 6 change the facts they asserted: "matched on toString" became "matched on type: detail message" (9 cases); the 320-frame real case now asserts 320 kept / omitted 0 (the 300-cut behaviour was removed on purpose); the static listener case for ".ck-failures.json.tmp" now asserts `createTempFile`. The helper `failure()` now also writes `xm`. Nothing deleted. New cases: 154 in test_ck_structured.py (was 122), 51 in test_handoff.py (was 50).

## Results (hidden helper, no network; round3/blind with the /tmp helper copy that sets SEP_UNDER_TEST)
test_ck_structured 154/154; test_handoff 51/51; test_ck_run 290/290; test_ck_names 85/85; test_frames 4/4; test_sb_ws 166/166; test_ck_diag 15/15; test_h10_round3 155/155; test_h10_blind: see the line added at the end of this file.
Real Gradle: B's project (5 risky tasks + test) with the shipped listener and accept.py: 0 FAIL (above).

## What I could not check
- A real killed JVM keeps no root afterSuite in some cases: testExit/testHalt wrote a file with `no_records_for_failed_task`, so the callback did fire there; a task killed from outside (timeout) was not tried.
- The Android build and the sandbox/`redirect-build.init.gradle` paste (root) are still untested; with the paste, the configuration-cache guard is the first thing a pasted block does, but `return` inside `allprojects {}` was checked only for the stand-alone `-I` file.
- Frame budgets (20000 per failure, 60000 per task) are my numbers, not measured on a huge run; a file over 8,000,000 bytes is refused by the reader ("too big", text path).
- test_h10_deep.py was not rerun in round 2 (the Round 1 result stands: its only FAIL is a control that needs an older baseline).

## Files changed in round 2
M sep/ckrunner/ck-structured-failures.init.gradle, sep/runner/ck_run.py, sep/test_ck_structured.py, sep/test_handoff.py, sep/mutate_handoff.py (one anchor), sep/fixtures_structured/listener-output.json, sep/fixtures_structured/make_listener_output.sh, NOTES_WRITER_A.md
A sep/fixtures_structured/gen/ (build.gradle, settings.gradle, CartTest.java, SetupTest.java), sep/fixtures_structured/listener-output-xml/ (two real XML files)
D sep/fixtures_structured/probe-build.gradle
(scripts/ci/structured and .github untouched.)

Final round 2 results after the last edit: test_h10_round3 155/155, test_h10_blind 266/266, `sep/mutate_handoff.py` killed 23 / 24 (24 mutants all applied, none "NOT APPLIED"; the survivor is the documented "no per-file cap"; the "old copytree back" mutant is applied and killed again).

---

# Round 3 (verifier 1's second report)

## What changed, item by item (each checked before changing)
1. **N1 (confirmed: the flag was written but never read).** `ck_run.py`: `load_structured(resdir, min_mtime=0, flags=None)` fills `flags["no_records"]` when a VALID file (right version, complete, good shape) says `no_records_for_failed_task: true` (only the boolean `true`; `"yes"`, 1, false, null are ignored). `filter_results` then gives a failed XML test that has no record the reason `SF_NO_RECORDS_WHY` = "task failed and the listener recorded nothing (test JVM killed or hung?)" instead of "no record for this test". A test that does have a matching record still goes structured; a refused file keeps its own reason (the flag is not read). The reason goes only into `failure_paths` of record.json; the printed report is unchanged (tested through `main()`, and the words "killed/hung/listener/recorded" are asserted absent from the report). `accept.py` untouched.
2. **N4 (confirmed).** Frame line numbers are bounded: `-10_000_000 <= l <= 10_000_000` (`SF_MAX_LINE`), otherwise `bad shape`. Tests: 10**30, limit+1, -limit-1 refused; limit, -2, -1, 0 accepted; a huge number never reaches the report.
3. **Survivors, unit level (all in test_ck_structured.py).** R17 (`frames_total` 100001: bad shape), R24 (exactly 100000 accepted, with the arithmetic of the omitted count), R18 (`xm` of type int, list, bool and `xm_len` of type str: bad shape), R23 (a record with only `xm` whose white space differs: matched on `folded`), R15 (decision below), R02 (static assertion on the exact text of the fail-closed default; plus real runs), R21 (real run), R09/R10 (real runs on a FRESH listener run), R11 (real run, passing task).
   - **R15 decision:** when a record has an `xm`, that `xm` wins. The built form (dtype + ": " + dmsg) is used only when `xm` is absent. A record whose `xm` differs from the XML message while dtype + detail message equals it is treated as inconsistent: text path, "message mismatch". Reason: `xm` is what the listener computed from the same details; a disagreement means a mixed or tampered file. The same record without `xm` matches (also tested).
4. **Budgets.** (a) Static assertions on the exact constants line (`MAX_DEPTH = 25, MAX_FRAMES = 1024, ... MAX_FAILURE_FRAMES = 20000, MAX_TASK_FRAMES = 60000`) and on the budget arithmetic lines. (b) Real fixtures from the shipped file: `gen/` now has three Test tasks (`test`, `testBudgetFailure`, `testBudgetTask`, because the budget is per task). Results of the real run: a 26-node chain of 930 frames = exactly 20000 frames kept, node 21 on partial (text path); a 4-node chain = 3720 frames, whole (structured, rows equal to the text rows); six failures of 15 x 930 = 13950: kept 13950 x 4, then 4200, then 0; the task total is exactly 60000, the 5th and 6th are partial. The nodes share 925 of their 930 frames with the enclosing trace, so the real XML stays small. These two outputs are large, so they are committed gzipped under `fixtures_structured/budget/{failure,task}/` (about 500 KB together); the tests unpack them into a temp folder. I also added a real 1100-frame case (`overCap`: 1024 kept, frames_total 1100, partial) so that the `keep < st.length` line is killed by a real run, not only by a static check; it changed two expectations of the real-XML test (15 records, `overCap` text).
5. **make_listener_output.sh** now also regenerates the budget fixtures (JUNIT_JARS as before; jars copied read-only from the owner's cache into /tmp/ck_h12r3/jars as instructed).

## New suite: `sep/test_ck_structured_real.py` (23 cases)
Real Gradle 9.3.1, offline, private GRADLE_USER_HOME, four runs one after another (about 4 minutes). Not run by the hidden helper (there is no /opt there): without the toolchain or the jars it prints SKIP and `TOTAL passed 0 / 0`. Run it as `python3 sep/test_ck_structured_real.py` (JUNIT_JARS defaults to /tmp/ck_h12r3/jars). It checks on FRESH runs of the shipped listener: xm for a null message (bare class name), an empty message (`type: `), a message (`type: message`), a custom toString, a multi-line message (length and hash); that the committed fixtures equal a fresh run; the exact budgets; R11 (a passing task: file with no records, complete, NO flag); N1 (a task whose test JVM calls System.exit: no records AND the flag, complete true); R21 (a test plants a non-empty folder named ck-failures.json in its results folder so the rename fails: no `.ck-failures-*.tmp` is left, the build is not failed); the file mode rw-r--r--; R02 (a copy of the listener whose flag read throws does nothing and does not break the build; the control with the shipped file writes the file; with `--configuration-cache` no break and no file).

## Results
- test_ck_structured 206/206 (was 154), test_ck_structured_real 23/23, plus the nine suites and deep and mutate_handoff: see the line appended below.
- Unit mutants (copies in /tmp/ck_mut3), each fails when the fault is put back: frames_total bound removed / `<` / `+ 1`; xm text check removed (the suite CRASHES with a TypeError rather than printing FAIL: killed, but not cleanly); `xm` dropped from the folded list; built form always used (R15); flag not read / read as truthy; line bound removed / one-sided; no-records reason removed.
- Listener mutants (copies): static suite kills every one of 8 (default `ccRequested = false`, task budget 60001, failure budget 20001, no `finally`, no-records without the FAILED check, xm without the null case, no partial on `keep < st.length`, no partial on a short budget). Real suite on a copy with six mutants at once: killed R02, R21, R11, R09, R07/R08 and the two fixture-equality cases; the `keep < st.length` mutant was not killed by that real run (no over-cap case existed), which is why `overCap` was added; I did not rerun that mutant afterwards (4 minutes), so its real-run kill is expected but not demonstrated; the static check kills it.

## Survivors I could not kill, and what I could not check
- Nothing known survives in the unit mutants above. A fault in the real behaviour that only shows in an Android build or with the owner's real configuration cannot be reached here.
- Budget constants are asserted exactly, but whether 20000/60000 frames are the right numbers for the real project is a judgement, not tested against a huge real run.
- The `no_records_for_failed_task` reason names a killed or hung JVM, but nothing proves WHICH of the two it was; an XML file for such a task may be absent (the reason then never appears because there is no failed testcase to attach it to). A task killed from outside by a timeout was not tried.
- The real suite is not part of the hidden-helper run, so it is not run in a network-free CI sandbox unless /opt/cktools and the jars are there.

## Files changed in round 3
M sep/runner/ck_run.py, sep/test_ck_structured.py, sep/fixtures_structured/make_listener_output.sh, sep/fixtures_structured/listener-output.json, sep/fixtures_structured/listener-output-xml/*, sep/fixtures_structured/gen/build.gradle, sep/fixtures_structured/gen/src/test/java/com/example/demo/CartTest.java, NOTES_WRITER_A.md
A sep/test_ck_structured_real.py, sep/fixtures_structured/budget/{failure,task}/*.gz, sep/fixtures_structured/gen/src/test/java/com/example/demo/{Chains,BudgetFailureTest,BudgetTaskTest}.java
(The listener itself did not change in round 3. scripts/ci/structured, .github and accept.py untouched.)

## Final round 3 results (after the last edit; hidden helper, round3/blind/deep with run_hidden_env.sh and baseline 89e7887)
test_ck_structured 206/206; test_handoff 51/51; test_ck_run 290/290; test_ck_names 85/85; test_frames 4/4; test_sb_ws 166/166; test_ck_diag 15/15; test_h10_round3 155/155; test_h10_blind 266/266; **test_h10_deep 451/451** (with the pre-H10 baseline the Round 1 control failure is gone, which confirms it was a baseline problem); test_ck_structured_real 23/23 (run directly, not through the hidden helper); `sep/mutate_handoff.py`: 24 mutants all applied, killed 23 / 24 (the survivor is the documented "no per-file cap").

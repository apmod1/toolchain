# H12: structured failure capture (spec, DRAFT revision 1, 2026-12-19)

## Status of this document
- **DRAFT by the coordinator. NOT approved. Nothing is built, merged or installed for H12.** This is gate G0 of `sep/docs/H12_O2_PLAN.md` section 4.3 (Phase 0): the coordinator drafts, the advisor reviews, the owner approves and answers the open decisions in section 8. It assembles facts from the H12 branch `ci/structured-h12` (commit `1d9f19f`, local checkout `~/ck-h10-ci/c4`, also on origin), its notes (`docs/h12/DESIGN.md`, `DECISIONS_H12.md`, `OPEN.md`, `REVIEWER_NOTES.md` on that branch), the plan and the handoff. Facts marked [read] I read in the files on 2026-12-19; [record] come from a document or an earlier result and were not re-run today; [inferred] are my reasoning.
- **What the owner has decided so far:** D1 to D5 (section 2, 2026-12-14) and the default test timeout of 1200 s (confirmed 2026-12-14). Everything in section 8 marked "recommendation" is NOT decided.
- **Q12 catch (do not forget):** installing the H12 listener changes the root-owned init script, which is on the J18 list, so Q12 (`O3_SPEC.md` row 12) REOPENS at install and the J18 live probe must be rerun. Since `H11_DECISIONS.md` decision 52 the same applies to the O2 sandbox init file. Q12 is not changed here; closing it again is done only after asking the owner.

## 1. What H12 is for
H10 limits what the `ck-test` report shows from a failing test (a `FAIL` line, then three rows `at:`, `causes:`, `omitted frames:`). Today those rows are built by PARSING the stack-trace TEXT in the JUnit XML. A message that is not a verbatim copy of itself can still put fake `at ...` or `Caused by:` text into a row: the accepted H10 limit, "until H12". H12 captures the exception chain as DATA instead: a Gradle listener writes the chain (type, message, frames, cause, suppressed) as JSON next to the XML, and the renderer builds `at:` and `causes:` from fields. A message is then a JSON string and can never become a frame or a cause.
**What it closes:** forged-looking text inside a failure's message, for a failure that has a consistent record (owner D2: the model is accidental leakage; a test hostile on purpose is out of scope). **What it does not close:** a Throwable whose type, `getMessage`, `getStackTrace` or `getCause` the test controls; deleting the JSON (the runner then falls back to the text path, D1); a process left behind that rewrites the file. [record: `docs/h12/DESIGN.md` sections 2 and 4]

## 2. Owner decisions on record
Owner, 2026-12-14, after reading the advisor's review (`REVIEWER_NOTES.md`): "Okay, I agree with the advisor. Do a separate throwaway branch. Fix the draft. Then do as much on CI as possible. Ask general purpose agents (not our ck agents) to write as much shit as possible and then verify what it wrote. Commit and push onto new branch." [record: `DECISIONS_H12.md`]
- **D1** a missing or non-matching data file falls back to today's text parsing for that failure; which path each failure took is recorded coordinator-only (never in agent-visible output).
- **D2** the goal is the accidental-leakage model.
- **D3** no silent cuts: record `frames_total` per node and add cut frames to the omitted count; never truncate a message so that it fails to match (store length and hash).
- **D4** install route: the listener is one self-contained `allprojects { ... }` block with no `import` lines, pasteable into `redirect-build.init.gradle` AND usable as a stand-alone file; the sandbox init file needs it before the A3/H3 cut-over.
- **D5** the `FAIL` line message keeps coming from the XML.
- **Timeout:** a default test timeout of 1200 s as a convention (project timeouts win), confirmed by the owner 2026-12-14. [record: handoff section 14]
- The owner asked for the branch to be pushed (2026-12-16); it is on origin at `1d9f19f`, never to be merged as it is. [record: handoff]

## 3. The listener (`sep/ckrunner/ck-structured-failures.init.gradle`, 183 lines on the branch) [read]
- One top-level `allprojects { ... }` block; for every `Test` task it registers a `TestListener`. If the configuration cache is requested (or the flag cannot be read) it does NOTHING and writes no file (a listener cannot be stored in the configuration cache; the runner runs with `--no-configuration-cache`).
- Per failed test (`afterTest`) it records `{kind, class, test, failures:[{dtype, dmsg, xm, ts, top: NODE}]}`; a failure of a class suite is recorded as kind `suite` but the reader never uses those. At the root `afterSuite` it writes `ck-failures.json` ONCE into the JUnit XML output folder via a unique temp name in the same folder and a rename (mode `rw-r--r--`); it never fails the build (an error is logged at info level and no file results).
- **JSON version 2:** `{v:2, task, complete, no_records_for_failed_task?, records:[...]}`. `NODE = {type, message(+_len,_sha), frames:[{c,m,f,l}], frames_total, in_common, suppressed_total, partial, cause:NODE|null, suppressed:[NODE]}`. Long texts (`message`, `dmsg`, `xm`, `ts`) are stored as a prefix of at most 8000 characters plus the UTF-8 byte length and SHA-256 of the whole text after CR/CRLF were turned into LF. `xm` is what the XML message attribute is expected to be: class name plus `": "` plus the message (class name alone when the message is null). `partial` is true when anything of a node was lost (a getter threw, a cap or budget was hit); `complete` is false when a record was dropped.
- **Caps:** depth 25, 1024 frames per node (the JVM's own default trace cap), 20 suppressed, 300 nodes per failure, 8000 characters per text, 2000 records, 20000 frames per failure, 60000 frames per task.
- **Default timeout:** a test task that sets none gets `1200 s` (`-Dck.testTimeoutSeconds=N` changes it; 0 or a bad value sets none); any project timeout wins. A task stopped by it fails with "Timeout has been exceeded" and the report shows no failure block for it.
- **Real-Gradle facts** [record: header of the listener and `DESIGN.md`/`OPEN.md`, two verifiers on Gradle 9.3.1 with JUnit 4.13.2, plain Java project, one machine, no Android]: `afterTest` and the root `afterSuite` fire; a class-level failure (`@BeforeClass`, `@AfterClass`) arrives as a test named `classMethod`; the XML `message` attribute is the exception TYPE + `": "` + `details.message`, not `toString()`. NOT verified: a killed test JVM (the root `afterSuite` may not fire: then no file), the Android unit-test task, a cause cycle on a real run (the cycle probe showed the spin inside Gradle's own failure mapper, with or without the listener).

## 4. The copy-over (`sep/runner/handoff.py`, +29 lines on the branch) [read]
`copy_results` copies `ck-failures.json` when it is there: a plain file (no link, FIFO or folder), at most 8 MB, not older than the same freshness rule as the XML, counted in the total size but not in the file count, with its modification time kept so the reader can check freshness again; a missing file is no error; a refused present file is listed among the rejected names. (Before this change `handoff.copy_results` copied only `TEST-*.xml`.)

## 5. The renderer (`sep/runner/ck_run.py`, +211 lines on the branch) [read, not re-run today]
`load_structured` accepts the file only if it is a plain, fresh (newer than the run start), at most 8,000,000-byte file, valid JSON, `v == 2`, `complete == true` and of the right shape (any bad node makes the whole file unusable). `sf_pick` matches a failure of the XML to a record by (class, test), by the count of failed XML cases equalling the count of records, and by the XML message and type equalling the record's `xm` (compared by length and hash for long texts). `sf_rows` builds `at:` (frames in `printStackTrace` order, from fields; frames only from files the role can see) and `causes:` (the `cause` chain only; package-qualified types only; first line of the message; at most 3; cleaned, 300 characters) and the omitted count. The `FAIL` line still comes from the XML (D5).

| Situation | What the renderer does |
|---|---|
| No file, link, not plain, too big, stale, not JSON, wrong version, not `complete`, bad shape | whole run uses today's text path; the reason is in the coordinator-only `record.json` (`failure_paths`) |
| A failure has no matching record, or its record's node is `partial` | that failure uses the text path (D1; "nothing is cut silently") |
| `no_records_for_failed_task` | text path; coordinator-only reason "task failed and the listener recorded nothing (test JVM killed or hung?)" |
| Unreadable XML | no `TESTS:` line and no rows (SPEC 17 still comes first) |

**Row differences you will see when data is present (open decision OD3, section 8):** (a) a cause with a custom `toString` or `getMessage` shows what the exception returns, not the text-path text; (b) a cause with an EMPTY message shows as its type; (c) a throwing `toString` is handled by the listener (guarded); (d) [inferred, tiny] a frame with line 0 is shown on the text path but dropped on the record path.

## 6. Evidence so far [record; none of it re-run for this draft]
- Branch `ci/structured-h12` at `1d9f19f`: `test_ck_structured.py` 208 cases (local), `test_handoff.py` 51, the real-Gradle CI check: 0 FAIL, 322 PASS, 25 INFO; the structured path was taken for 38 of 39 real failures; forged nested text is shown on the text path and NOT on the structured path; the listener changes no outcome; budgets behave. The cause-cycle test hit the project's own two-minute task timeout with and without the listener. `BrokenToStringTest` differs, the structured side is the accurate one (not recorded as owner-accepted).
- Not verified: the Android build, the listener in `redirect-build.init.gradle`, the full local regression net after the merge.

## 7. What landing it takes (plan 4.3, summary; each phase ends at an owner gate)
1. **Port** the branch into `~/toolchain`: byte copies of `handoff.py`, `test_handoff.py`, `mutate_handoff.py`; a three-way merge of `ck_run.py` (main changed it through O1: 99 changed lines since the H10 round-3 commit the branch was based on, per `git diff --stat 6e5df1d..HEAD`); fix the anchor of `mutate_h8.py` (the H12 `ck_run.py` no longer contains `production_basenames(man["rev"]), rule)` once; it aborts) and the three H10 mutants whose anchors occur twice on the H12 renderer (`causes_four`, `cause_len_400`, `omitted_not_counted`): H-1.
2. **Init-script placement:** append the listener as a SECOND top-level `allprojects` block after O3's block in `redirect-build.init.gradle` (inside O3's block an early `return` for the configuration-cache flag would silently skip the launcher and the J18 check). The owner approves the candidate file before any root step.
3. **Tests:** the whole local net with the owner's word that the machine is free; a new compat suite `test_h12_h10_compat.py` (H-3) proving every H10 rule on the text, record and mixed paths; the H10 round-3 mutants re-run on the merged tree plus matching mutants for the record path (boxed designer, kill bar to be given); the real-Gradle `h10real` job with the listener (B-nested INFO becomes PASS: H-2).
4. **Root steps, one command per line, run by the owner:** back up the installed init script to `/opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12`, install, verify with `cmp` and `stat`; rollback is `sudo install` from that backup (the renderer can stay: with no JSON every failure takes the text path). Then the live checks L1 (the J18 probe rerun: probe 26/26, 517 run with the six hygiene failures; Q12 reopens) and L2 (a throwaway `H12LiveProbeTest` through the real `ck_run.sh`: no fake text in the report). One gate commit on the owner's word, no trailers; push only when told.
5. **Done means:** all gates passed, the H10 rules proved on all three paths, the round-3 mutants valid again and killed, the H12 mutants at the bar, L1 and L2 passed, and the owner closes H12. H10 can then be put to the owner for closure; after O2's cut-over L2 is repeated through the sandbox.

## 8. Decisions (OPEN unless marked) with the plan's recommendation
| Id | Question | Recommendation | Status |
|---|---|---|---|
| OD1 | Is this spec the way to start (the coordinator drafts, the owner approves)? | yes | this document |
| OD2 | A record with `partial` nodes or an over-budget file: use the text path for that failure (today's branch) or show the record anyway, counting cut frames as omitted? | show the record, counting cut frames as omitted; text path only when no record matches | OPEN (the branch does the former; D3 "no silent cuts" was satisfied by it) |
| OD3 | Approve the row differences (a) to (d) of section 5 as departures from H10's text-path rows | approve; record each as a departure | OPEN |
| OD4 | Default test timeout | 1200 s | ANSWERED 2026-12-14 (the wrapper allows no `-D`, so it is fixed; it bounds the whole task, not each test, against the 600 s Bash limit) |
| OD5 | A "TEST DID NOT FINISH" block for a killed or hung JVM (today the agent sees only `BUILD FAILED` and `run 1, failed 0, skipped 1`) | its own item, not H12 | OPEN |
| OD6 | The `mutate_h8.py` anchor | fix in the CODE (lesson 15.6), not the script | OPEN |
| OD7 | Agents and the kill bar: owner reviews the listener; boxed mutation designer on CI; the bar | a bar for the owner to give | OPEN |
| OD8 | Placement | a second `allprojects` block appended, plus an amendment to `O3_SPEC.md` J16 and answer 14; Q12 reopens at install | OPEN (D4 settles "pasteable and stand-alone") |
| OD9 | Live checks | probe 26/26 and the 491 count; no E12 trace; no live hang run; disk at least 1.5 GB free first | OPEN |
| OD11 | What goes into git | code, tests, fixtures, `sep/docs/h12/`; not `.github` or `scripts/ci`; one gate commit | OPEN |
| H-1 | The three invalid H10 mutant anchors | respell `sf_rows` so the text-path anchors are unique again (lesson 15.6); alternative: owner-approved anchor edits in the frozen list | OPEN |
| H-2 | `h10real` B-nested from INFO to PASS | approve as an expectation change | OPEN |
| H-3 | New suite `test_h12_h10_compat.py` and invariant I-1 (the FAIL and TESTS lines are byte-identical with and without the JSON) | yes | OPEN |

## 9. Not in this item
Hostile tests (D2), LIMITATIONS 16 (a lone CR nested; left unasserted by owner decision), the "TEST DID NOT FINISH" block (OD5), the O2 sandbox cut-over (the plan's track S; H12's listener must be in the sandbox init file before it), any change to Q12's wording without asking.

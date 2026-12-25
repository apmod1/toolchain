# Advisor agent: report-level vs driver-level mutants and options A, B, C (2026-12-25)

Owner ruling made after reading this report (2026-12-25, the owner's words): "Okay let's lets go with A with B applied per mutant to survivors the designer argues are unobservable. Reject C. Yes, triage fixes 3, 4, 5." The owner's own wording of options A, B and C is in the follow-up message below (pasted by the owner and relayed verbatim). The agent recommended A with the owner's per-mutant B and rejecting C; the ruling follows that.

Provenance: extracted by script from the agent's own transcript (session of 2026-12-25); nothing reworded. Harness boilerplate (system reminders) was removed. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so.

## 1. What the agent was asked (verbatim)

### Message 1 (the task)

You are an independent READ-ONLY advisor (high effort). Do NOT edit, create, delete, commit, push, or run any test suite, build, Gradle or mutation script (the machine is busy with two compile checks; reading files, grep, git show/log, wc, and python3 -I one-liners that only read are fine). Cap yourself at about 35 tool calls. Write plain precise prose, no profanity. Label every claim [read] (you saw it in a file), [inferred] (your reasoning) or [not checked]. Do not take anything in this prompt on faith; verify against the files.

BACKGROUND. The owner of ~/toolchain (SHA-256 git repo) runs the "H12" programme: a Gradle init-script listener (`sep/ckrunner/ck-structured-failures.init.gradle`, Groovy) writes `ck-failures.json`; the renderer `sep/runner/ck_run.py` and the copy step `sep/runner/handoff.py` use it to print test-failure reports. A blind designer agent produced 305 mutants in `~/ck-h12-box/mut-work/out/MUTANTS.json` (notes: `~/ck-h12-box/mut-work/out/NOTES.md`; the brief it got: `~/ck-h12-box/briefs/ROUND2_MUT.md`). Each mutant has `area`, `level` (`report` | `files` | `driver`), `edits` (file, old, new), `expected_effect`. The designer's level reading, which the owner confirmed: the OUTERMOST level at which the difference can be made to show: `report` = the text `main()` prints plus the coordinator-only `failure_paths` and `record.json` (for a renderer mutant the inputs may be planted result files; for a LISTENER mutant the designer ASSUMED the listener's file is fed through the copy step and `main()`); `files` = only the bytes of the written/copied `ck-failures.json` differ; `driver` = needs stub Gradle objects, injected failures, a second thread, a crafted failure chain or a direct call. Count by edited file and level: listener file: 79 report, 68 driver, 8 files (total 155 edits-files, some mutants edit one file each); `ck_run.py`: 121 report, 12 driver; `handoff.py`: 12 report, 2 driver, 3 files.

The mutation CI that will judge these is a decision tree: `sep/acceptance/mutation/h12_ci.py` (runner; read its docstring, the suite list it runs, `triage`, and the projections) and `sep/acceptance/mutation/mutation-h12.yml` (workflow template, not yet pushed). Rules from the approved spec `sep/docs/h12/H12_SPEC.md` section 8 OD7 and `sep/docs/H12_O2_PLAN.md`: a mutant is KILLED only if a suite fails on it while the same run's baseline passes; string-search kills do not count; kill bar = 100 percent of NON-EQUIVALENT mutants in the 13 critical areas, at least 90 percent elsewhere; equivalence needs a written designer argument plus an owner spot-check; `unclear` counts as survived and never fails the run. The triage job projects the bar under the owner's options: A (as is), B (survivors at level `driver` are proven equivalent: an upper bound), C (driver-level mutants move to the 90 percent group; needs a spec edit). The owner decides A, B or C; nothing automatic does. The owner also said earlier: w1 (`sep/test_h12_listener_harness.py`) is a fake-object harness for the init script, and the checks observe `failure_paths`, the JSON contents and `main()`.

THE OWNER'S QUESTION (answer these):
Q1. THE REPORT-LEVEL ISSUE. 79 of the 86-ish listener mutants are labelled `report`. Which suites in the mutation workflow's suite list can actually observe a listener mutation, and at which level? Specifically: is there ANY suite in that list that runs the real listener under real Gradle, or otherwise passes the listener's actual output through `handoff.copy_results` and `ck_run.main()`? (Look at `test_h12_listener_harness.py`, `test_ck_structured.py` (note: it has cases described as using "real listener output"; check how it obtains it: a real Gradle run, a recorded file, or a Groovy stub), `test_h12_h10_compat.py`, `test_h12_report_line.py`, and the workflow/driver suite list. Real-Gradle acceptance (`sep/acceptance/structured/accept.py`, `h10real`) ran only in the separate merged-tree CI workflow `ci/merged-h12`, not in `mutation-h12.yml`: verify.) Then SAMPLE at least 20 listener mutants labelled `report` (stratify across areas: matching, stop_classification, complete_dropped, total_budget, partial_sites, two_write_task_stop, callback_isolation, other) and for each say whether a suite in the list could plausibly kill it, and at which real level. Report your estimate of how many of the 79 are really only `driver` (or `files`) in the CI as built, with the evidence for the sampled ones.
Q2. IS THE LEVEL FIELD STILL FIT FOR THE A/B/C PROJECTION if the report-label assumption is partly wrong? Explain what option B and option C would do to the numbers if 30, 50 or all of the 79 were really driver-level, using the runner's actual projection code. Is there a risk that mislabelled `report` mutants make A look worse than it is, or B/C look better than they are?
Q3. WHAT SHOULD THE OWNER DO? Compare, with cost and risk: (a) push as is and read the triage; (b) ask the blind designer for a short round 3 only to re-level the listener mutants (note the owner's standing rule: the coordinator does not classify mutants, the blind designer does); (c) add a real-Gradle job (listener run -> JSON -> renderer, as `ci/merged-h12`'s `structured` job does) to the mutation workflow so `report` becomes true for listener mutants (the plan's Phase 2 wanted real Gradle on the mutation branch; say what it costs in runtime and flakiness, and whether the 90-minute-class shard limits matter); (d) add a pipeline check that feeds the w1 harness's fake-listener JSON into `copy_results` and `main()` without Gradle; (e) anything better. Give ONE recommendation and the reason.
Q4. DRIVER-LEVEL MUTANTS. Are there driver-level mutants that no suite in the list can kill by construction (for example ones that need a second thread, a stub Groovy metaclass override of a final Java method such as `getSuppressed`, or a state the harness cannot create)? Sample 10 and say which suite would kill each, or that none can. Also check the designer's NOTES.md 'Assumptions not settled from the text' list and say which of those five are testable now from the repo.
Q5. Anything in the level taxonomy, the OD7 bar math, or the triage projections that you think is wrong, ambiguous or likely to mislead the owner when the CI result arrives. Be specific (file and line).

OUTPUT FORMAT: one section per question, evidence first, then your answer. End with a single line: your one-sentence recommendation to the owner.

### Message 2 (sent to the agent while it worked)

Addition to your task: the owner also wants your recommendation on which of options A, B or C he should rule, as a sixth question (Q6), answered in a separate section after Q5.

Definitions, verify them in `sep/acceptance/mutation/h12_ci.py` (the triage projections) and in `sep/docs/h12/H12_SPEC.md` section 8 OD7:
- A: the bar as written. 100 percent of the non-equivalent mutants in the 13 critical areas must be killed, and at least 90 percent in the rest. Driver-level survivors count as survivors.
- B: survivors at level `driver` are treated as proven equivalent (an upper bound on the kill rate). Say whether that is defensible given that equivalence needs a written designer argument plus an owner spot-check under OD7.8, and what B would silently permit.
- C: driver-level mutants move from the critical areas into the 90 percent group. This needs a spec edit, and the owner's standing rule is that the spec is edited only where it marks something pending.

For Q6, please say:
1. Which of A, B, C you would recommend, or a different option, and why.
2. How the answer depends on your Q1 finding (how many `report`-labelled listener mutants are really driver-level in the CI as built). If the answer changes with that count, give the thresholds.
3. What evidence the triage output will give the owner so he can rule after the run (it is a ruling made per mutant after seeing the survivors), and whether anything is missing from it.
4. Whether any of the three options conflicts with an earlier owner ruling: the owner said 'unclear' counts as survived and never fails the run; OD7 says string-search kills do not count; critical areas need 100 percent of non-equivalent mutants.

Keep your Q1 to Q5 answers as planned, then add Q6. The final line of your report should still be one sentence for the owner, and should now include the A, B or C recommendation.

Address this before completing your current task.

### Message 3 (sent to the agent while it worked)

The owner's own wording of options A, B and C, for your Q6. It is pasted verbatim and replaces my definitions where they differ.

--- owner's text ---
## Options on the table (the owner decides; none is decided)

A. Keep all of them in the critical areas at 100% and rely on the fake-object harness to kill them.

B. Classify the ones no level can show as "unobservable/equivalent" with a written argument per mutant, spot-checked by the owner.

C. Move the pure-Gradle-object guards out of the critical areas into the 90% group (a ruling that changes OD7's wording).
--- end of owner's text ---

Differences from the definitions in my earlier message. Please check them against the runner:
- B as written here classifies only the mutants that NO level can show, and needs a written argument per mutant plus the owner's spot-check. My earlier B was a blanket rule: every driver-level survivor counts as proven equivalent. The triage projection in `h12_ci.py` follows my blanket version. Say whether that projection is a fair upper bound for the owner's B, or whether it overstates what B permits, and what the triage would have to print to support the owner's per-mutant B.
- C as written here moves only the pure-Gradle-object guards (the mutants whose only observable form is a stub or fake Gradle object). My earlier C moved all driver-level mutants. Say which mutants would fall under the owner's wording, how that set differs from the runner's driver-level set, and who would decide membership of the set. The owner's rule is that the blind designer classifies, not the coordinator.
- A as written here says "rely on the fake-object harness to kill them". Say which driver-level mutants the harness (`sep/test_h12_listener_harness.py` and the other suites in the runner's list) can really kill, using your Q4 sample.

Please answer Q6 against these three definitions. If you also think a different option is better, say so as a fourth option.

Address this before completing your current task.

## 2. The agent's final report (verbatim)

ADVISOR REPORT: H12 mutation levels, the observability gap, and options A, B and C (read-only; nothing edited or run except file reads, greps and read-only python3 -I one-liners)

Note on counts: there are 305 mutants and each one edits exactly one file [read]. The listener has 79 `report`, 68 `driver` and 8 `files` mutants. `ck_run.py` has 121 report and 12 driver. `handoff.py` has 12 report, 2 driver and 3 files. These match the brief [read].

== Q1. Which suites can observe a listener mutation, and at which level ==

Evidence
- Real Gradle is not in the mutation workflow [read]. Each job in `sep/acceptance/mutation/mutation-h12.yml` downloads Gradle 9.3.1 only to get its jars (`GROOVY_JARS`). The header says so at lines 8-9: "Real Gradle's jars are only the Groovy runtime of the listener harness". No step runs `accept.py`, `run_project.sh` or `h10real`.
  - Those steps exist only in `origin/ci/merged-h12:.github/workflows/merged-h12.yml`: the `structured` job runs the listener project and then `accept.py --expect-listener`, and the `h10real` job does the same for H10 [read].
  - This departs from `sep/docs/H12_O2_PLAN.md` line 294. Its Phase 2 says the mutation branch "carries the real-Gradle acceptance, the `h10real` job ... and an independent designer's H12 mutants" [read].
- The runner's lists (`h12_ci.py` lines 43-49) [read]:
  - Stage 1 for listener mutants runs `test_h12_listener_harness` and `test_ck_structured`.
  - Stage 2 runs every suite in `FULL`, but only for mutants that survived stage 1.
  - The suites get `SEP_UNDER_TEST=<checkout>/sep` (line 126), so they do test the mutated tree [read].
- `test_h12_listener_harness.py` (w1) evaluates the shipped init script under Groovy with stub tasks, descriptors, results and Throwables, then checks the JSON the listener wrote [read, header lines 1-7]. It never calls `copy_results`, `ck_run`, `main()` or `failure_paths`: a grep finds none of them [read]. What it observes is the listener's JSON contents and side effects: exceptions that escape, the timeout property, file mode and temporary files. All of that comes from stub Gradle objects. By the designer's own definition ("needs stub Gradle objects"), that is the `driver` mechanism.
- `test_ck_structured.py` uses "real listener output" only as a recorded file [read]:
  - It loads `fixtures_structured/listener-output.json` (line 92) and its XML siblings (lines 410-411).
  - Those files were produced once, offline, by `fixtures_structured/make_listener_output.sh` using real Gradle at `/opt/cktools`. No suite runs that script.
  - So a listener mutant cannot change them. The suite's only contact with the live listener file is the `listener ...` text cases (lines 569-663), which `STRING_SEARCH` excludes (line 56) and which do not count.
- `test_h12_report_line.py` reads the listener only in R18, a text pin that is also excluded [read, lines 8 and 685]. `test_h12_h10_compat.py`, `test_handoff.py`, `test_ck_run.py` and the H10 suites never mention the listener [read, grep count 0].

Answer
- No suite in the list runs the real listener under real Gradle, and none passes the listener's output through `copy_results` or `main()` [read]. In this CI the only way to observe a listener mutant is the w1 stub harness, which checks the contents of the written JSON.
- So every listener mutant is observable in this CI only at the `driver` mechanism. That covers all 155, not just "some of the 79" [inferred from the above]. The count of 79 is a structural fact, not a sampling estimate.
- The label is not wrong as a statement about the mutant: real Gradle feeding `main()` could show the difference. It is wrong as a statement about what this CI observes.

Sample of 28 listener mutants labelled `report`: can the harness kill them? Every kill would come through stubs and JSON. Case names are quoted from the harness.

Probably killed [inferred from the case text]
- partial_get_message_lost: L10c "throwing getMessage: node partial".
- partial_stack_throw_lost: L10c "throwing getStackTrace".
- partial_null_frame_lost: the `nullFrame` scenario (line 717) in FAULT_TEST_CAUSES. Partial is checked [inferred, not checked exactly].
- frames_node_cap_one_less: L10 "exactly 1024 frames: all kept, not partial".
- frames_node_cap_constant: L10 "1025 frames ... 1024 kept, node partial".
- listener_frames_total_kept_only: L10 1025, frames_total 1025.
- complete_always_true: L11 ">2000 ... complete false".
- complete_record_cap_not_counted: L11 / L15.
- complete_record_cap_off_by_one: L11 control "exactly 2000 ... complete stays true", L15 "2005 calls give exactly 2000".
- match_xm_null_message: L12 "xm is the class name alone when the details message is null".
- match_cr_not_normalised: L12 (short1 contains a lone `\r`, line 686 area).
- stop_doc_not_held: L7 "after afterTask with a failure the file gets task_stop".
- stop_written_on_success: L7b "state.failure null: nothing added and the file is not rewritten".
- stop_null_written: L7c "task_stop is never null"; "key is left out (not null)".
- classify_other_is_omitted: L7c.
- classify_exit_first_link_only: L7c chains with the TWF link in the middle (`order_timeout_then_pe`, line 555).
- classify_timeout_no_message: the chain `timeout_notprefix` (GE with "Task failed: Timeout...", line 544) expects a result other than timeout, so it kills this mutant without any assumption about MarkedVerificationException.
- budget_constant_large: L14 "just over B".
- budget_drop_not_counted: L14 "just over B: complete false".
- task_listener_writes_name: L5 "task equal to the stub task path"; the stub path is ':app:testDebugUnitTest' (line 280).
- listener_in_common_off_by_one: L10 in_common.
- listener_cause_no_enclosing: L10 in_common.
- isolate_tostring_unguarded: L10c "throwing toString of the top exception: ts null and the node is NOT partial".

Probably survive the harness [inferred]
- guard_no_cycle_check: the cycle cases (lines 1534-1545) assert only that some node on the path is partial. Without the seen set, the depth or node cap still cuts the cycle and marks a node partial.
- guard_depth_off_by_one (`>` becomes `>=`): the chains are 5, 30 and 40 links, and the checks are `len(path) < 30` and "a partial node exists" (lines 1548-1569). Nothing sits at the boundary, although OD7.1 asks for "depth 26".
- match_surrogate_split: the only surrogate pair in `long1` is near the start (line 686). Position 8000 is an 'x'.
- budget_boundary: L14 calibrates to within 2000 bytes of the target (line 1985). No input is exactly B.
- guard_equals_instead_of_identity: no stub overrides equals (grep).
- listener_placeholder_type_lost and listener_dtype_from_raw: no placeholder stub found (grep "placeholder" finds nothing) [read grep; inferred survive].

Estimate: all 79 report-labelled listener mutants, and all 8 files-labelled ones, are observable only at driver or stub level in the CI as built [inferred, structural]. In the sample, about 7 of 28 (25 percent) look unkilled by the current harness scenarios [inferred]. Extrapolating gives roughly 15 to 25 listener `report` survivors, mostly in critical areas [inferred, rough].

== Q2. Is the level field still fit for the A, B and C projection ==

Evidence (`h12_ci.py` lines 493-512) [read]
- A has no level filter at all.
- B removes from each area, and from "elsewhere", only the mutants with `level == driver` and `verdict == survived` (lines 499 and 503).
- C removes every driver mutant from its critical area, killed or not, and adds them to the elsewhere pool (lines 498 and 502). An area that B or C empties counts as vacuously met (comment at line 505; `met = True if not ar`, line 501).
- Pool sizes as labelled [read, computed]: the C elsewhere pool is 166 (103 `other` plus 63 critical driver mutants). Relabelling all 79 adds 74, because 5 of the 79 are already `other`, giving 240.
- Critical-area mutants left under C (total / as labelled / if all 79 listener `report` mutants became driver) [computed]:

| area | total | C as labelled | C after full relabel |
|---|---|---|---|
| cycle_depth_node_guard | 13 | 13 | 2 |
| partial_sites | 16 | 15 | 0 |
| frame_budgets | 12 | 12 | 1 |
| complete_dropped | 19 | 10 | 4 |
| two_write_task_stop | 12 | 7 | 0 |
| stop_classification | 27 | 3 | 0 |
| callback_isolation | 17 | 1 | 0 |
| total_budget | 14 | 14 | 3 |
| matching | 34 | 34 | 26 |

  The renderer and hand-off areas (renderer_partial_gate, freshness, size_caps, task_run_association) barely move.

Answer
- A is unaffected by the labels.
- As labelled, B and C are more conservative than they would be after a relabel. Report-labelled listener survivors stay in the 100 percent critical bar under both [inferred from the code]. So the mislabel does not make A look worse, and it does not make B or C look better. If anything, it makes B and C look worse than their own definitions intend.
- The danger is the opposite move: relabelling to match what the CI observes.
  - If 30 were relabelled: under B, each of the 30 that survived leaves the denominator. Under C, all 30 leave their critical area whatever their verdict, and killed ones raise the elsewhere share.
  - If 50 were relabelled: the same, and the small areas start to empty.
  - If all 79 were relabelled: blanket B exempts every listener survivor. C empties partial_sites, two_write_task_stop, stop_classification and callback_isolation, which then count as MET with zero mutants. cycle_depth_node_guard (2), frame_budgets (1), total_budget (3) and complete_dropped (4) rest on a handful of mutants.
- I cannot give totals for 30 or 50 because which ones move matters and no verdicts exist yet. The mechanism is what matters: relabelling turns untested listener behaviour into vacuous passes. The level field is fit as the designer's statement about the mutant. It is not fit as an "observable in this CI" flag, and it should not be bent into one.

== Q3. What the owner should do ==

- (a) Push as is and read the triage.
  - Cost: a run. Risk: low, because A does not depend on levels.
  - The triage shows listener survivors under "T5 survived, level report or files". The owner must read those as "the harness has no scenario", not as "the renderer pipeline missed it".
- (b) Ask the blind designer for a short round 3 to re-level.
  - Cost: designer time and a delay.
  - Benefit: none for A. It feeds only the B and C projections, and Q2 shows that relabelling makes those projections less honest.
  - The designer cannot settle "observable in this CI" while blind to the tests: he is not allowed to see section 6 or the tests (OD7.7, spec line 139 [read]). Not worth it.
- (c) Add real Gradle per listener mutant (listener run, then JSON, then `accept.py`).
  - The acceptance project has many relevant tests [read]: `getMessageThrows`, `toStringThrows`, `twoExceptionsAreEachOthersCause`, `suppressedAndCause`, `chain25`, `hugeTopMessage`, `nullMessageTop`, `recurseForever`, `callsSystemExit`, `callsRuntimeHalt`. So it could make some listener `report` labels true, for example the cycle and depth-25 cases [inferred].
  - Cost: one Gradle project run per listener mutant, 155 runs. The merged-h12 job allows 30 minutes for one run, plus a 6-minute cause-cycle probe for a test that spins (lines 70, 76 and 84) [read]. Actual durations [not checked].
  - Per-mutant cost is probably several minutes [inferred]. That adds hours of compute spread across 16 shards whose step limit is already 330 minutes (job limit 350) [read]. The GitHub-hosted 6-hour ceiling becomes a real risk [inferred].
  - Flakiness: real JVM kills, halts and a spinning test produce timeouts, which become `unclear` and count as survived [inferred].
  - It also changes frozen files and needs the advisor review again.
- (d) Feed w1's stub JSON into `copy_results` and `main()`.
  - This is a new test, so it goes through the blind sheet process. It would catch JSON differences that the harness does not assert but the renderer refuses, such as in_common greater than frames_total. It is still stub-driven, so it is not real `report` evidence.
  - Moderate value; not before this run.
- (e) Push as is. After the run, take the listener survivors and:
  1. have the designer classify them per mutant (OD7.8);
  2. optionally run real Gradle plus `accept.py` only on those survivors, as a CK_ONLY_IDS-style informational subset (the runner already supports subset runs, which it marks as not judged, lines 81 and 441 [read]);
  3. add the missing harness scenarios through the sheet process: depth 25 and 26, cycle shape and node count, exactly B, a surrogate pair at 8000, a placeholder stub, an Error from getSuppressed, and a root afterSuite on a second thread while afterTest is blocked.

ONE recommendation: (a) now, followed by (e). A run with today's labels costs nothing in honesty because A ignores levels, and real Gradle then goes only where a survivor makes it worth the cost.

== Q4. Driver-level mutants ==

Sample of 10 (plus related ones)
- complete_lock_record_removed: probably killed by L15 "latch: a second thread does not finish while the first is blocked inside the recording". With the record lock replaced by `new Object()`, thread B finishes [inferred; scenario at lines 840-857 read].
- complete_lock_root_read_removed: probably survives. In the latch scenario, `rootEnd` runs only after both threads have joined (line 856), and no case calls the root afterSuite on a second thread while afterTest is blocked [read and inferred].
- complete_dropped_read_before_lock: probably survives, for the same reason [inferred].
- partial_get_suppressed_lost: probably killed by L10b "a throwing getSuppressed gives partial". The harness makes `getSuppressed` throw by setting the throwable's suppressed-list field through reflection to a list whose toArray throws (lines 131-135) [read].
- isolate_suppressed_exception_only (`catch (Throwable)` becomes `catch (Exception)`): probably survives. The stub throws `IllegalStateException`, which is an Exception, and I found no Error variant [read line 135; inferred].
- listener_timeout_set_not_convention: probably killed by L3 "a timeout the task already holds explicitly is not replaced". `StubProp.set` overwrites `explicit` (lines 70-78; `preExplicit`, line 282; expectation explicit == 77, line 1191) [read and inferred].
- complete_root_write_drop_not_counted: probably killed by L13b "root write fails (unwritable folder) with a record present ... complete false" [inferred].
- complete_null_top_not_counted: plausibly killed through the "rawFailure" fault scenario (FAULT_TEST_CAUSES, line 1836) [not checked in detail].
- complete_live_records_list (a failed afterTest delivered after the root afterSuite): I found no such scenario [not checked]. Probably survives.
- Python driver mutants (fresh_renderer_*, size_renderer_*, copy_freshness_no_int, copy_utime_failure_keeps_file, load_link_followed, etc.): the Python suites call these functions directly; for example `test_ck_structured` calls `copy_results(..., json_newer_than=...)` at lines 348-354. Plausibly killed [inferred, not checked per mutant].
- Nothing I sampled is unkillable by construction. The harness already does threads, reflection on a final JDK method, and throwing getters. The survivors are scenario gaps, not limits of the harness [inferred].

The designer's "Assumptions not settled from the text" (NOTES.md lines 85-91; there are six bullets, not five)
1. Gradle calls listeners one at a time, root afterSuite before afterTask.
   - Not testable locally without Gradle. Evidence so far is inference from class files (spec risk item 4).
   - A real-Gradle run (merged-h12 `structured` and `h10real`) would show the order through task_stop appearing in the second write [not checked].
2. getSuppressed is final, so a metaclass stub is needed. Settled now: the harness uses field reflection, not the metaclass, and L10b exists [read].
3. MarkedVerificationException is a subclass of GradleException.
   - Testable now with javap on the Gradle 9.3.1 jars [not run].
   - It does not affect the CI kill of classify_timeout_no_message (see Q1).
4. Real Gradle hands the listener a placeholder for test-only classes.
   - Testable now by reading `fixtures_structured/listener-output.json` for `type` versus `dtype` on the invented test classes [not checked], or in the acceptance project (`CustomExceptionTest`, `nestedClassAsTop`).
5. guard_equals needs distinct exceptions that compare equal. Not in the harness; it could be added with a stub that overrides equals [read grep].
6. line_runner_timeout_code needs a fake toolchain folder. Whether a Python suite drives the real-subprocess TimeoutExpired path [not checked]; `test_ck_run.py`, `test_handoff.py`, `test_h12_report_line.py` and `test_h10_round3.py` do mention 124.

== Q5. What in the taxonomy, bar math or projections could mislead ==

1. `h12_ci.py` line 475: triage calls `mode_summarize(d, outdir, None)`, so no projection (A, B or C) ever reflects an equivalence classification. A in the triage is "nothing is equivalent", a lower bound. B is labelled "an upper bound" (lines 474 and 528), but it is an upper bound only with respect to driver survivors. The real bar comes from a separate `summarize --classification` run (lines 14 and 387-399) [read].
2. Lines 499 and 503: B exempts `survived` driver mutants but not `unclear` or `string_only` driver mutants. That is inconsistent with "unclear counts as survived", although it errs in the conservative direction [read].
3. Line 502: C moves killed driver mutants into the elsewhere pool as well. That inflates the 90 percent share with easy kills [read and inferred].
4. Lines 501 and 505: an area that the B or C filter empties counts as MET. Under C as labelled, callback_isolation rests on 1 mutant and stop_classification on 3 (see the Q2 table). The triage table prints `-`, which is easy to misread as "nothing to worry about" [read and inferred].
5. Lines 442 and 446: the not-killed table has no column for the edited file. The owner cannot tell listener survivors, which only stubs can see, from renderer survivors without opening MUTANTS.json. The level header reads "the level at which the designer says the difference first shows". "First" is ambiguous; the designer and the owner mean the outermost level (NOTES.md line 7) [read].
6. The taxonomy does not separate two things: where a difference could show in reality, and where this CI observes it. The `report` label means the former. For listener mutants the CI has no report-level observer (Q1). "T5 survived, level report or files" will mix renderer pipeline gaps with harness scenario gaps [read and inferred].
7. Spec section 8, row OD7 (`H12_SPEC.md` line 74), still says "The listener is covered only by string search in the unit suite (section 6)". That is stale now that w1 exists [read].
8. Spec line 135: five of the 13 critical areas were added under R19 and are "NOT part of the 'OD7 yes' confirmation" [read]. These are two_write_task_stop, stop_classification, callback_isolation, total_budget and task_run_association. Three of them hold most of the listener driver mutants. This is a fact the owner should have in view when ruling; it is not an argument for C.
9. MUTANTS.json and FROZEN.txt are not yet in `sep/acceptance/mutation/`; the directory holds only `fetch_artifacts.sh`, `h12_ci.py`, `h12_freeze.py` and `mutation-h12.yml` [read]. The runner loads `HERE/MUTANTS.json` (line 77), and the workflow verifies FROZEN.txt (line 46). Presumably `h12_freeze.py` produces them; confirm before pushing [not checked].

== Q6. Which option to rule (against the owner's own wording) ==

1. Recommendation: A as the bar, with the owner's B applied per mutant. Reject C.
   - Owner's A ("rely on the fake-object harness to kill them") is achievable. From Q4, the harness already kills most sampled driver mutants. Its misses are specific missing scenarios, not impossibilities: the root-read lock on a second thread, an Error from getSuppressed, late afterTest, depth boundary, cycle shape, exactly B, a surrogate at 8000, a placeholder stub [inferred]. Each miss becomes a harness case through the sheet process.
   - Owner's B is OD7.8 itself: a written per-mutant argument plus an owner spot-check (spec line 140) [read]. It needs no spec edit.
     - Note: by the owner's wording, B covers only mutants that "no level can show". A mutant labelled `driver` is by definition showable at driver level. So owner's B covers no driver-labelled mutant unless the designer re-argues it as unobservable.
     - Its realistic members are the "not strictly equivalent" kind in NOTES.md lines 61-80, for example cap+1 bytes, or a race only between two increments.
   - The runner's B projection (every driver survivor counts as equivalent, lines 474, 499 and 503) therefore overstates what the owner's B permits. It is not a fair upper bound for it.
     - To support the owner's per-mutant B, the triage must be followed by `summarize --classification <designer file>`. The output should show, per survivor: edited file, level, the designer's argument and the owner's spot-check (columns already exist at line 446).
     - The blanket B column should be relabelled or dropped so it is not read as the owner's B.
   - Owner's C ("pure-Gradle-object guards") is a different set from the runner's driver set.
     - The runner's driver set (82 mutants) includes 14 Python mutants that are not Gradle-object guards: 6 freshness, 2 size_caps, and the rest `other` or `matching`-adjacent renderer and hand-off code [read, computed list].
     - It also excludes listener mutants that are, in this CI, observable only through stub Gradle objects. That is all 79 `report` and 8 `files` listener mutants (Q1).
     - Membership of the owner's set would have to be decided by the blind designer, per the owner's rule. The designer can judge "only a stub can produce this input" from the code, but not "only a stub can observe it in our tests", since he may not see the tests.
     - Whichever reading wins, C removes most of stop_classification (24 of 27) and callback_isolation (16 of 17) from the 100 percent group. Under a broad reading it empties four critical areas, which then count as vacuously MET (Q2). It also needs an edit to OD7, which is ANSWERED and CONFIRMED, not marked pending (spec lines 74 and 132), so it conflicts with the owner's rule of editing the spec only where it marks something pending.
   - A possible fourth option (D), if A proves too costly after the run: keep A's bar, and for each listener survivor the designer marks as needing a real-Gradle input, run real Gradle plus `accept.py` on that survivor only, as a subset, before any equivalence ruling. It costs far less than option (c) and needs no spec edit.

2. Dependence on the Q1 count: none for A, and none for the owner's per-mutant B. The Q1 finding is structural: every listener mutant is stub-only in this CI, so there is no threshold to set. Only the runner's blanket B and C projections depend on labels, and Q2 shows that relabelling makes them less honest. Read them as information, not as rulings.

3. What the triage will give the owner: T0 to T6 groups, per-area A/B/C tables, a not-killed table (id, area, level, verdict, retry kind, description, expected effect, argument, spot-check) and a kills table with failing case names [read, lines 442-457 and 516-532]. Missing:
   - (i) the edited file per survivor;
   - (ii) projections that use the classification file, since the triage runs without it;
   - (iii) a marker that B and C are the runner's blanket versions, not the owner's;
   - (iv) a count of how many mutants each B or C filter moved per area, so that vacuous MET results are visible.

4. Conflicts with earlier rulings:
   - "Unclear counts as survived and never fails the run": no option changes that. The runner's B leaves unclear driver mutants as not killed, which is consistent in effect but asymmetric with survived ones (Q5.2).
   - "String-search kills do not count": none of A, B or C touches it. `STRING_SEARCH` (lines 55-59) excludes the `listener` text cases, R18 and L16.
   - "Critical areas need 100 percent of non-equivalent mutants": A and the owner's B keep that. The runner's blanket B conflicts with OD7.8 because it grants equivalence without a written argument. C conflicts with the 100 percent rule for the moved mutants, and with the rule about editing only pending parts of the spec.

Recommendation: push the mutation run as is, rule A (with OD7.8's per-mutant equivalence, which is the owner's B, applied only to survivors the blind designer argues are unobservable), reject C, and close the listener survivors by adding the missing harness scenarios or by targeted real-Gradle re-runs, not by relabelling.

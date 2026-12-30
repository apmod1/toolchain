# Agent report: REVIEW_list_v2

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-30T07:40:40.765Z)

# Blind review of H12 mutant list v2

**Verdict: not ready as it stands. There is one Required item, covering two re-anchored entries.** The 46 new mutants, the other 8 re-anchored entries, the 2 text refreshes and the 2 retirements are sound. The Recommended items concern bar classification, coverage gaps and two incorrect arguments in NOTES.md.

## How it was checked
- **v1 code:** I rebuilt it by reversing PRODUCTION.diff. All 305 v1 mutants anchor on it, and all 349 v2 mutants anchor on the new code.
- **Compilation:** all 349 mutated files compile (190 Groovy, 159 Python). This was my own loop; I did not repeat the 20-minute `anchor_check.py` run.
- **Record:** `compare_lists.py` reproduces `compare.out` byte for byte. Both hashes and the per-area and per-level counts in NOTES.md are correct. No two mutants produce the same mutated file.
- **Ran:** every new, re-anchored and refreshed mutant. Listener mutants ran in my own stub driver on the Gradle 9.3.1 jars. `ck_run.py` mutants ran through `filter_results` and `run_build` with stand-ins for `sb_ws`, `role_hook` and `redact`. I did not run `main()`, so claims at level `report` are run only up to those functions.
- **Read:** the description, effect and edit of all the unchanged v1 entries. I ran only a few of them.

## Required

**R1. `complete_lock_root_read_removed` and `complete_dropped_read_before_lock` (re-anchored, area `complete_dropped`): the expected effect is false on the new code.**

Cause (read): the root `afterSuite` now takes `ckLock` for its parent read, before it reaches the mutated block. While `afterTest` is blocked holding the lock, the mutated root waits exactly as the real code does. NOTES.md does not list this for either entry.

- **`complete_lock_root_read_removed`** (ran)
  - With `getFailures` blocked, the root still waits and the file is the same as from the unmutated code. On the v1 code the same id did return early and wrote the file without the record.
  - The edit now removes the lock from the result-type read, the first write and the read together. What shows is that a second-thread `afterTest` no longer waits while the root write, or the root's `getResultType`, is blocked.
  - The write half is the fault of `complete_first_write_outside_lock`. The id therefore now shows a different fault from v1, and a kill would be credited to the wrong one. NOTES.md mentions only the overlap, not that the described effect is gone.
- **`complete_dropped_read_before_lock`** (ran)
  - It showed no difference in any scenario.
  - Only a race remains: another thread would have to take the lock between the root's two locked blocks, and no stub is called there. In 300 forced-contention rounds the root saw the loss 22 times on the real code and 17 times on the mutant, which does not separate them.
  - By the designer's own standard this is "a race, cannot be forced". It would be a survivor in an area where every non-equivalent mutant must be killed.

The designer or owner needs to decide how both ids are classified and what their text says. Their entries in the NOTES.md coverage table also need correcting.

## Recommended

1. **Area of `warn_logger_error_escapes`, `warn_logger_throw_escapes`, `listener_convention_error_escapes`** (read). They are in `other` (90 percent bar). The v1 entries for the same kind of fault, `isolate_listener_registration`, `isolate_hook_registration` and `isolate_logger_throw`, are in `callback_isolation` (every one must be killed), and the first two are also configuration code. New entries can still be moved; the effects themselves are correct (ran).
2. **Area of `null_raw_detail_class_lost`, `null_raw_detail_message_lost`, `null_raw_ts_text`** (read). They change `dtype`, `dmsg`, `xm` or `ts` but are in `other`. Comparable v1 entries (`match_xm_null_message`, `listener_dtype_from_raw`) are in `matching`. `other` is defensible, because such an entry is always partial and takes the text path anyway. The owner should choose knowingly.
3. **NOTES.md: "Removing the lock around `new LinkedHashMap(doc)`" is not equivalent** (ran a probe). The file bytes are the same. However, with a callback blocked under the lock, the real hook waits and the changed hook returns. This is the same kind of evidence used for `complete_log_under_lock`. BEHAVIOUR.md item 4 names this copy as covered by the lock, and no mutant covers it.
4. **NOTES.md: "no stub is called between the release and the count" does not hold for every form of the root-write fault** (ran a probe). If the loss is counted after the log call, the logger stub sits in between. A second root `afterSuite` then writes `complete: true`, where the real code writes false. Item 23 requires the count before the release, and no mutant isolates that. The argument does hold for `afterTest`, the suite branch and the parent read.
5. **Warn line, first cause** (read). `warn_exception_argument`, `warn_exception_class_in_text` and `warn_exception_message_in_text` carry only the exception of the convention call. No mutant leaks the exception from parsing the property value, although item 21 covers both causes and that exception's message contains the value. `warn_repeats_value` covers only the value.
6. **Lower bound of the override** (read). No mutant rejects the value 1, although item 21 states the range 1 to 86,400. The upper end, zero and negative values are covered.
7. **`warn_not_with_own_timeout`** (ran). It works when the stub offers `getOrNull`. If the stub lacks it, or `timeout` is null, the added condition throws outside any guard and the task gets no listener. That kill would be for the wrong reason. NOTES.md states the assumption but not this consequence.
8. **`runner_stub_no_time_limit`** (ran). It is correct with a stub that ends by itself. A stub that never ends would hang the run, which counts as a survivor. NOTES.md says this; it must reach whoever judges the run.
9. **`match_type_ignored`** (ran). The re-anchoring is right, but the edit now also accepts a failure without a `type`, so it overlaps `match_missing_xml_type_accepted`. The designer noted this without refreshing the text.

## Other questions in the brief

- **One fault per entry:** the other 8 re-anchored entries make the same single change as in v1. The two further "differs" marks in `compare.out` are indentation (`stop_doc_held_before_write`) and the rewritten condition (`match_type_ignored`).
- **New mutants:** all 46 showed their described effect. None breaks loading, and none hangs apart from the condition in item 8.
- **Text refreshes:** `guard_depth_constant_large` (26 to 31) and `shape_reader_depth_small` (22 to 25) are correct. The reader boundaries were run; the listener was run at 24 to 27, 31 and 32.
- **Levels:** I found none wrong.
- **Id reuse:** no id was formally reused. R1 is the one case where an id has come to show a different fault.
- **Retirements:** `listener_no_mkdirs` and `match_missing_xml_type` are both justified, since each fault is now the decided behaviour (items 22 and 25). Both replacements work (ran). `match_missing_type_matches_null_dtype` reuses a retired edit's text under a new id for a different fault, which is acceptable.
- **Kept entries whose fault is gone:** the three listed are right.
  - `complete_null_top_not_counted` and `complete_lock_record_removed` are equivalent (read, and no difference in any scenario).
  - `shape_reader_depth_boundary` is not equivalent: it still refuses a 27-node path (ran). Its description and effect text are now false.
  - Apart from R1, I found no other v1 entry that should have been listed.
- **Changes in PRODUCTION.diff without a mutant:** every changed behaviour has at least one, except the points in items 3 to 6.
- **Duplicates:** none beyond the overlaps above and those NOTES.md declares.
- **Other equivalence arguments:** I agree with the rest. The `noteDropped` lock is redundant because all four callers already hold `ckLock` (read). `JsonOutput` escapes all non-ASCII characters (ran).

## Limits
- I made no model calls, as the brief requires, so I did not use the advisor tool. No tool call was denied, and I changed nothing outside the scratch folder.
- Two of my probes were hand-made variants of the listener. They exist only to test the arguments in items 3 and 4 and are not proposed list entries.
- Scripts and raw results are in `/tmp/claude-1000/s/641660863178/scratchpad/review-list-v2`. The main driver is `drv.groovy`, the later probes are `drv2.groovy` and `drv3.groovy`, the Python checks are `py.py`, and the main differences are in `cmp.out`.


## Report 2 (2026-12-30T08:16:08.887Z)

Nothing here changes my report: 349 mutants with 0 bad and the same per-area counts match my own anchor and compile check. I am going by the output as you quoted it; I have not opened the two output files.
Both checks cover only format, anchors and compilation, not whether a mutant shows its described effect, so R1 (`complete_lock_root_read_removed`, `complete_dropped_read_before_lock`) and the verdict "not ready as it stands" remain.

## Report 3 (2026-12-30T18:29:32.256Z)

# Follow-up review of the corrected list v2 (mut4)

**Verdict: ready for the owner. There are no Required items and one Recommended point, which needs no change to the list.**

## How it was checked
- **Anchors and compilation:** all 355 mutants anchor on the code. All 355 mutated files compile in my own loop (196 Groovy, 159 Python); I did not repeat `anchor_check.py`. No two mutated files are identical.
- **Record:** `compare_lists.py` ends with "every difference is recorded". The counts per area, level and record kind in NOTES.md are correct.
- **Runs:** the two R1 ids, the six new mutants and `warn_not_with_own_timeout` ran in my stub driver against the unmutated code. `main()` was not run.

## R1: fixed (ran)
Both ids now show the effect their unchanged v1 text describes.
- **`complete_lock_root_read_removed`:** with `getFailures` blocked in `afterTest`, the root on a second thread returns early. It writes a file without the record and with `complete: true`. The real code waits and includes the record.
- **`complete_dropped_read_before_lock`:** when the blocked callback then loses its record, the file says `complete: true`; the real code writes false. This held with the block in `getFailures`, `getResultType`, the suite branch and the parent read. In 300 forced-contention rounds the root saw the loss 0 times, against 6 on the real code.

## The six new mutants: all sound (ran)
Each makes one fault, shows its described effect and still loads. Area and level are right.

| id | what showed |
|---|---|
| `stop_lock_copy_removed` | With a callback blocked under the lock, the hook returns instead of waiting. The file is the same, as its text implies. |
| `complete_root_write_drop_counted_after_log` | A second root `afterSuite` during the blocked log call writes `complete: true` instead of false. |
| `warn_value_exception_argument` | An unparsable value passes the `NumberFormatException` to the warn call. |
| `warn_value_exception_class_in_text` | The exception's class name is in the line. |
| `warn_value_exception_message_in_text` | The exception's message, including the value, is in the line. |
| `listener_timeout_min_excluded` | The value 1 sets no timeout and the warn line is logged. |

## The other changes
- **`warn_not_with_own_timeout`:** fixed (ran). It still suppresses the line for a task with its own timeout. With a null `timeout`, or one without `getOrNull`, the task now keeps its listener and behaves like the real code.
- **Area moves:** correct (read). `warn_logger_error_escapes`, `warn_logger_throw_escapes` and `listener_convention_error_escapes` are now in `callback_isolation`. The three `null_raw_*` field mutants are now in `matching`, and the reason given is right: `sf_pick` runs before the partial check. All six were new in round 3, so the move is allowed. Both areas require every non-equivalent mutant to be killed, so the bar is stricter for these six.
- **`match_type_ignored`:** the refreshed text is true, and it matches what I ran in the first review.
- **Nothing else changed:** I compared the two lists field by field. Exactly 10 entries changed and 6 were added; none was removed, and the order is kept. This matches the "Differences from round 3" table exactly. In the change record, only the reasons and entries that NOTES.md names differ, plus the hash.
- **Withdrawn arguments:** both incorrect equivalence arguments in NOTES.md are corrected.

## Recommended
1. **How to read a kill of `complete_lock_root_read_removed`** (ran). To make its described fault, the edit now removes the root's lock in two places. It therefore also shows when only the first write is blocked, and its first edit is the whole edit of `complete_lock_parent_read_removed`. A kill alone does not prove that the described fault, the missing record, was noticed. NOTES.md discloses the overlap, and I see no fault in the entry. Whoever judges the run should check which observation killed it.

## For the owner
- The two retirements still stand as recorded, and no new one is proposed.
- `complete_null_top_not_counted` and `complete_lock_record_removed` remain in the list and are equivalent on the new code. Expect both to survive in `complete_dropped`, where every non-equivalent mutant must be killed. NOTES.md already suggests excluding them.

## Limits
- No model calls, so I did not use the advisor tool. No tool call was denied.
- Results are in `/tmp/claude-1000/s/641660863178/scratchpad/review-list-v2/res4`, and `cmp4.py` in the folder above it prints the differences.


# Agent report: REVIEW_mut_boxes

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-30T06:11:16.865Z)

# Review of the prepared designer box `mut3` (read-only). NEVER give this report to the designer: it names mutants.

## Verdict
**Safe to launch.** There are no Required items. I recommend two small text fixes (R1, R2) before the owner approves the hash. They change the tree sha256, so `mut3` would have to be prepared and probed again. The production code would not change, so the 19-minute anchor output stays valid.

- **Tree sha256:** recomputed with my own code, it still equals `04ee533359a723da557f64b4a005cc8d2f60099b156c0090911c7317a14cca01`. `out/` and `homes/mut3` are empty.
- **Coverage:** I read the texts, diff, notes, tools and all three code files in full. In `v1/MUTANTS.json` I read all 305 ids, descriptions and effects. I checked its edits by script only.

## Main question: leaks
Nothing in the box reveals a test, sheet text, spec section 6, a run result, a survivor, a classification or an expected change.

| Item | Finding |
|---|---|
| `v1/ANCHOR_CHECK.txt` | Shows 12 broken anchors. This is raw tool output that the designer can reproduce, and it says nothing about tests or results. The accepted advisory report (REPORT.md:107) lists it as an input. `ROUND3.md:25-27` warns against inferring a count from it. Acceptable. |
| `ROUND2.md` | Unchanged from round 2. Its "read-only review" had no tests. It describes what the checks can observe, which the owner approved on 2026-12-25. Acceptable. |
| `v1/NOTES.md` | The designer's own notes. They state that no mutant was run. Acceptable. |
| "(sheet 1 L9)" at listener:111 and `PRODUCTION.diff:58` | Shows only that a sheet has an item on depth. `BEHAVIOUR.md:29` already gives the rule itself. Acceptable; tell the owner. |
| `BEHAVIOUR.md` items 19 to 27 | Rulings stated as behaviour. Items 20 to 23 closely follow the texts given to `code6`. No case ids, node counts or test steps. Item 24 follows the owner's wording (`REVIEW_AND_STATUS.md:852`). |
| `PRODUCTION.diff` | Regenerated from the pinned files and identical. Apart from the sheet citation, nothing about tests. |
| `tools/compare_lists.py` | Identical to main. No names or results. |
| `FORMAT.md:23` | See R3. |
| `SPEC.md`, `ref/h10/` | A word-level comparison with main shows cuts only. The remaining references to spec sections 11 and 12 are bare citations. |

## Required
None.

## Recommended
- **R1. `BEHAVIOUR.md:33` (item 23) is not true for one callback.**
  - It says that when "a callback body is lost to a caught error" the loss is counted. Lines 6 and `INTERFACE.md:17` read the same way.
  - The `afterTask` hook (listener:307) only logs the error; it calls no `noteDropped`. `BEHAVIOUR.md:3` also says items 19 to 27 win over earlier ones, including item 6, which describes the hook correctly.
  - Suggested addition to item 23: "[code] An error in the `afterTask` hook is only logged; it is not counted (item 6)."
  - Effect if left: a wrong `expected_effect` or a poor mutant, not a leak. Verified by reading.
- **R2. `ROUND3.md:44-51` asks for no list of the row 4 cases** (`ROUND3.md:16`: the edit applies but no longer makes the described fault; keep the old entry and add a new one).
  - An unchanged old entry appears in neither the change record nor the `compare_lists.py` output, so the owner would not see it. It could later survive in a critical area.
  - `FORMAT.md:25` ("wasted") and `BRIEF.md:7` ("avoid faults that cannot change behaviour") may also push the designer to retire such an entry.
  - Suggested NOTES item: "each v1 entry kept although its edit no longer makes the described fault, why, and the id of the new mutant; such an entry is kept, not retired."
  - Two real cases, by reading (never tell the designer):
    - `complete_lock_record_removed`: the callers now already hold the lock.
    - `complete_null_top_not_counted`: `one.top` can no longer be null.
- **R3. Tell the owner about `FORMAT.md:23`.** The sentence that a stub logger can record calls and can throw is new. PREP_REPORT section 4 shows it was checked against `test_h12_limits.py`. It is general and the same kind of statement as the approved levels, and without it warn-line mutants would look unobservable. I would keep it.
- **R4. After the run, recompute the tree sha256.** `/work` is mounted writable as a whole (`iso.py:377`), so only the brief protects the inputs. This was already so for every role.
- **R5. Just before the run, check that `homes/mut3` is still empty.** Only `prepare` checks it (`iso.py:309`); `run` does not.

## Truth of the texts, and the tools
- **BEHAVIOUR, INTERFACE, CONTRACT, FORMAT:** they agree with the code except for R1. `SPEC.md` is out of date in places (8,000,000 bytes, "no total byte budget", discarded rejection list). The box says so, and the newer files win.
- **Reader floor:** the listener's longest path is 26 nodes, the floor is therefore 27, and the reader accepts 31 (`SF_MAX_DEPTH = 30`, counted from 0).
- **Anchors:** my own count over all 305 mutants gives the same 12 ids. I did not repeat the compile step.
- **Change record:** a synthetic v2 built as ROUND3 and FORMAT describe, with all four kinds, passes `compare_lists.py` and `record_problem` from `h12_ci.py`. `build_branch.sh` applies the same rules (read only). Loading v1 and writing it with `json.dumps(..., indent=1)` reproduces its exact bytes.
- **`iso.py`:**
  - `iso.diff` matches the real difference from the backup.
  - Old and new versions give identical inputs for w1, w2, w4, w6, code6, code and mut. `mutcls` refuses in both with the same message.
  - The box, proxy, probe, run and hash functions are unchanged. `mut3` mounts only its own folder and home, plus the shared read-only tools.
  - I read `PROBE.txt` and did not rerun the probe. It shows all walls blocked and two expected VISIBLE lines.

## Judgement calls (PREP_REPORT section 6)
1. Anchor output included: agree.
2. `compare_lists.py` added: agree; the designer needs it to check its record.
3. `sample/` left out: agree.
4. `dtype` item added: correct. It matches `ck_run.py:499` and commit `7d13f07`. Allowing null was the advisor's answer under the owner's delegation.
5. Reader floor "one node longer": correct. It is the recorded ruling; the preparer's brief had a weaker paraphrase.
6. INTERFACE and CONTRACT sources: agree; the test-writing instructions are gone.
7. Outermost level: agree; the owner confirmed it, and `FORMAT.md:20` settles the conflict with ROUND2.
8. Separate brief: agree; the old one suggested faults.
9. Further H10 cuts: agree.
10. Retirement by record, decided by the owner afterwards: faithful to the accepted principle. The owner must rule on each retired id before the list is frozen.
11. "New or kept" coverage: reasonable, because duplicates are forbidden, and the required table shows gaps. It is weaker than the task's wording, so tell the owner.
12. `afterTask` ambiguity left in: I disagree mildly. Item 23 is new text and makes it worse. See R1.

## Unsettled points (PREP_REPORT section 7)
1. Wrong area or level cannot be corrected: acceptable for this round; doubts go to NOTES.
2. Thinner change record: acceptable. The coordinator can add the object ids, author and approval, because both tools ignore extra keys.
3. Model fixed as `claude-sonnet-5-6` (`iso.py:415`): unchanged by this work, and the records name it for boxed agents. State it when asking for approval.
4. Sheet citation: accept it. Removing it needs a commit to main, new pins and a new anchor run, for almost no gain.

## Limits
- I did not run `prepare`, `probe`, `run`, a full anchor check or any mutant.
- I did not use the `advisor` tool, because the brief forbids model calls.
- No tool call was denied. I changed nothing outside `/tmp/claude-1000/s/641660863178/scratchpad/review-mut3`.


## Report 2 (2026-12-30T08:05:42.889Z)

# Review of the box `mut4` (designer round 4), read-only. Never give this report to the designer.

## Verdict
**Safe to launch.** There are no Required items. Before asking the owner, confirm that he really approved the two retirements that `ROUND4.md:16` states as approved (S1).

- **Tree sha256:** recomputed with my own code, it equals `e96cc4564fbabae7b46e608b571cad22852f16ab39da9b45a1dbfe0170564444`. `out/` and `homes/mut4` are empty.
- **mut3 inputs:** a full comparison of the two trees shows only `BRIEF.md` and `INPUTS.txt` changed; the other 18 files are byte-identical. `BRIEF.md` is mut3's text plus one paragraph.
- **mut3 tree:** it still hashes to `7a10bc7d...`, the value in `prepare-mut3.txt`, so the round 3 run did not alter its inputs.
- **`round3/`:** the three files are byte-identical to `mut3-work/out/`.

## Leaks
None found in the new files.

- **`FINDINGS.md`, `ROUND4.md` and the new brief paragraph:** no test, sheet, result, survivor or bar information. The findings come from a reviewer whose brief barred tests and results, and `FINDINGS.md:3` says so.
- **`round3/`:** the designer's own output. Its one mention of the bar (`round3/NOTES.md:52`) is the designer's own sentence. The bar rule itself has been in `FORMAT.md` since round 2.
- **Left out by the preparer:** race counts and the reviewer's words on kills, survivors and bars. I looked for them in the new files and they are absent.

## Findings against the code
I checked these by reading the listener and the mutant edits; I ran no mutant.

| Finding | True? | Note |
|---|---|---|
| F1 | Yes | The root takes `ckLock` for the parent read (listener:262-264), so it waits before the block that both mutants change. The remaining effects are stated correctly. |
| F2, F3 | Yes | Areas and comparable entries are as stated. The choice stays with the designer. |
| F4 | Yes, except one clause | See R1. |
| F5 | Yes | A failed root write could be counted after the log call, where a stub logger can block. No mutant covers this by itself. |
| F6 | Yes | `ckWhy` is set only in the convention catch. The number-format message contains the value. |
| F7 | Yes | No edit excludes the value 1. |
| F8 | Yes | The added condition at listener:77 stands outside any `try`. |
| F9 | Yes | The edit is `pass`, so a failure without `type` is also accepted. |

**F4 to F7 do not prescribe faults.** They name behaviours or gaps in the designer's own arguments, and `ROUND4.md:10` leaves the fault to the designer. F5 comes closest, because naming the log call points to one form of the fault. I find that acceptable: it is needed to show why the designer's argument fails.

## `iso.py` and the instructions
- `iso.diff` matches the real difference from the backup.
- Old and new versions give identical inputs for w1, w2, w4, w6, code6, code, mut and mut3. `mutcls` refuses in both with the same message.
- The box, proxy, probe, run and prepare functions are unchanged.
- `mut4` pins mut3's input tree, its three outputs and the three production files on main. It requires a new empty home.
- `PROBE.txt` differs from mut3's only in the work-file list. I did not rerun the probe.
- The cumulative record rules in `ROUND4.md` section 4 agree with `compare_lists.py`. The round 3 list and record pass that tool now. Loading and rewriting the round 3 list reproduces its exact bytes.

## Required
None.

## Settle before asking the owner
- **S1. `ROUND4.md:16` says the owner approved retiring `listener_no_mkdirs` and `match_missing_xml_type`.** I found no record of this in `REVIEW_AND_STATUS.md` or in `~/ck-h12/mut3-2026-12-30/`; I did not search elsewhere. The background copied to me holds two "Yes retire it" answers without the ids. If those are the two, record them; if not, correct the line. Both retirements are right on the code.

## Recommended
- **R1. `FINDINGS.md:24` (F4): "no mutant covers it" is not strictly true.** The edit of `stop_second_from_disk` replaces the whole locked statement, so it also removes this lock. Better: "no mutant covers it by itself". It is minor, since the designer is told to check each finding. Changing it means a new prepare, probe and hash, so do it only if you rebuild anyway.
- **R2. That same v1 entry makes two faults** (reads from disk, and drops the lock). It is older than this round and not in the findings, and `ROUND4.md:11` tells the designer to change nothing else. Note it for the owner or the later classification.
- **R3. After the run, recompute the tree sha256**, because `/work` is writable as a whole. Just before the run, check that `homes/mut4` is still empty.
- **R4. The brief's title still says "round 3 (role: mut3)".** The last paragraph corrects this clearly, so no change is needed.

## Limits
- I did not run `prepare`, `probe`, `run`, the anchor check or any mutant. In `round3/MUTANTS.json` I read the texts of all new entries and of the entries the findings name. I read the edits only where a finding or a listener fault needed it.
- I did not use the `advisor` tool, because the rules bar model calls. No tool call was denied.
- I wrote only in `/tmp/claude-1000/s/641660863178/scratchpad/review-mut3`.


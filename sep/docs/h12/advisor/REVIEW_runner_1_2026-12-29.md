# Agent report: REVIEW_runner_1 (2026-12-29 to 12-30)

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-29T04:28:58.202Z)

Review of the H12 runner change (changes.diff). Nothing under /home/vboxuser was edited, committed or pushed, and no project suite was run. Paths are relative to /tmp/claude-1000/s/159854571867/scratchpad/h12ci. "h12_ci.py", "build_branch.sh", "compare_lists.py" and "yml" (mutation-h12.yml) are in sep/acceptance/mutation/.

**REQUIRED before the commit**

R1. h12_ci.py:38 (used at 162-170 and 189, judged at 303). The 1500 s suite timeout was not raised for test_h12_limits.
- run_suites.sh:30 gives the same suite 40 minutes, and says one of its cases alone is allowed 1500 s.
- The only timed full run I found is the author's: 3508 s, 95/96 passed (work/limits.time, limits.log), on a 2-CPU VM that may have been shared. I found no log behind the "about 19 minutes" in run_suites.sh:30.
- If the unmutated suite passes 1500 s on GitHub, the baseline is a HANG and the whole run is void.
- A slow mutant can also lose a kill. Stage 1 always runs every suite, and kind_of tests HANG first. So a mutant already killed by the listener harness becomes "unclear" if the limits suite then times out. This is a verdict change caused by item 1.
- Fix: a larger limit for this suite, or CK_SUITE_TIMEOUT in the baseline, shard and wave2 steps, set from a measured time. S1 below also removes the lost-kill case.

R2. h12_ci.py:475-486 and 504. The list hash the run recorded is never compared with the list being summarized (by reading).
- Rows, areas and the bar come from the MUTANTS.json beside the runner. `inputs["MUTANTS.json"]` is compared only with the classification file.
- With another list beside the runner, a matching classification is accepted, and records whose ids are not in that list are dropped silently.
- The CI jobs are safe (one commit). The later manual `triage --classification` is not, now that two lists exist.
- Fix: when `inputs` is present and `inputs["MUTANTS.json"] != LIST_SHA`, print one line and return 2. Old runs without hashes keep working. The production files should still not be compared with the checkout.

R3. h12_ci.py:96-99 and 531, build_branch.sh:60-68. A wrong change record is accepted.
- Shown by running: a record with v1_sha256 "x", five real ids plus "typo_id", and no changes gave "change record ok: 6 v1 ids". The runner loaded it and the branch was committed.
- By reading, the second bar would then cover five mutants and name the typo as retired.
- compare_lists.py would catch this, but nothing makes anyone run it.
- Fix without v1: every list id is in v1_ids or has a "new" entry; every v1_ids entry missing from the list has a "retired" entry; no duplicates. Or let build_branch.sh take the v1 file and run compare_lists.py.

**REQUIRED before ci/mutation-h12b is built (needs a decision)**

R4. h12_ci.py:175 and 303-308. A timeout or setup failure inside a case counts as a kill.
- limits.log has, on the unmutated tree, "FAIL G58a ... -- CheckFailed: subprocess did not end within 120 s". run_suite drops the text after " -- " and keeps a named, non-string-search case, so on a mutant this would be "killed".
- The same holds for "time limit of N s passed" and "SetupFailed" (test_h12_limits.py keeps a setup error and fails every listener case with it).
- H12_SPEC.md:137 (OD7.5) says timeouts and setup failures are "unclear".
- The mechanism is older than this diff and other suites share it. Adding a suite that starts many JVMs to every mutant's stage 1 makes it likely.
- Possible fix: record such a case as "(unnamed case)". The existing rules then give "unclear" when nothing else failed, and other real kills stand.
- Minimum: after the run, search the logs of every mutant killed only by this suite for those texts.

**SHARD PROPOSAL**

16 shards do not fit, as the author says. 24 do not fit either at the author's own 19 minutes. T is the suite's run time on the runner. Each shard pays T once per mutant plus once for its baseline; the step limit is 19,800 s. Other times come from the old run's records.

| Setup | Calculation | Time | Fits when |
|---|---|---|---|
| 16 shards, shard 0 (19 mutants), T=1140 | 5949 + 487 + 20 x 1140 | about 487 min | T <= about 668 s |
| 24 shards, 14 mutants (shards 19-23 of plan24.txt), T=1140 | about 3255 + 450 to 530 + 15 x 1140 | about 347 min | T <= about 1070 s, or 990 s for a survivor-heavy shard |

- List v2 may add mutants. At T=1140 a shard can hold about 12, so roughly 28 to 32 shards. I did not simulate those plans.
- An overrun is not fatal: finished records are uploaded, the rest are "missing", and wave 2 supplies their result.

S1 (recommended instead). Keep test_h12_limits in FULL but out of the three stage-1 lists.
- Stage 2 runs exactly when stage 1 finished without a real kill (h12_ci.py:287-289), so no kill is lost. In the old run 78 of 305 mutants reached stage 2.
- Shard 0 becomes 5949 + 487 + 9 x 1140 s, about 278 min, so 16 shards hold.
- This departs from item 1 of the work list, so it needs approval.
- Either way, take T from the merged-tree CI, which comes first and runs this suite through run_suites.sh. Its 90-minute suite step (merged-h12.yml:109 on ci/merged-h12) looks sufficient.

Lines that change with the count: yml:145 (matrix), 173 (step name), 178 (argument), 5 (comment), and build_branch.sh:98 (`plan 16`). yml:143 (`max-parallel: 16`) must rise too, or the extra shards queue. The account's concurrent-job limit was not checked.

Not dependent on the count:
- The 350-minute job limit is per shard.
- Artifact names use the matrix index.
- fetch_artifacts.sh reads up to 100 artifacts; 24 shards plus at most 16 retries stay well below that.
- The retry wave has its own count (h12_ci.py:667, about 10 mutants per leg, at most 16 legs). A 10-mutant leg takes about 270 min at T=1140. More than 160 retries would make legs longer.

**RECOMMENDED**

- compare_lists.py:470-476. The exit code still demands a "reanchored" entry, but the printout can hide a change from the reader. The header shows only v2's file name. The "differs" marker looks only at the changed tokens, so the same `>` to `>=` moved to another file or statement shows identical hunks and no marker. Print both file names, and the `old` text when it differs.
- compare_lists.py:502. Changed descriptions and expected effects need an entry but are not printed. Print old and new.
- build_branch.sh:49-68. Without --change-record a v2 list builds with no warning, and the second bar is simply absent. Print a line saying so.
- h12_ci.py:533. Add v1_sha256 to `bar_v1`, so the summary names the list it refers to.

**NO ACTION**

- Verdicts: in the author's before and after summaries of the old run, only four verdicts differ, all killed to string_only: frames_budget_exact_fit_partial, frames_task_set_to_leftover, complete_lock_root_read_removed, complete_dropped_read_before_lock. Totals are 225 killed, 4 string_only, 74 survived, 2 unclear. By reading, judge, kind_of, retry selection and GITHUB_OUTPUT are untouched, and bar_of is the old code moved.
- R24: the pattern matches only that case, and test_ck_structured is in stage 1 for all three production files.
- test_h12_limits: I found no case that only reads production source text, so no STRING_SEARCH entry is needed. Its FAIL and TOTAL lines parse, and it falls back to JAVA_HOME and GROOVY_JARS.
- Classification: a missing or different `_run_inputs`, disagreeing baselines, or a run without hashes all stop with code 2. Disagreeing baselines make the run invalid.
- build_branch.sh and FROZEN.txt: I ran the script in a scratch clone, with and without a record. The workflow's own verify loop then passed on fresh clones of both branches (32 and 31 entries). The GitHub-only steps were not run.
- Baseline job: two runs of about 497 s + T fit the 50-minute steps and the 120-minute job at T=1140.

**Denied calls**
1. The first branch-build script, because it contained an `rm -rf`. I ran it without any removal.
2. A test script for R2, R3, R4, compare_lists.py and the shard plans, with no reason given. I did not retry it. R2, R4, the second-bar effect in R3 and the compare_lists.py findings are therefore by reading, and the shard figures are hand arithmetic.

Scratch copies remain in /tmp/claude-1000/s/159854571867/scratchpad/review.

**NOT SAFE TO COMMIT. Conditions: fix R1, R2 and R3; settle R4 and the choice between S1 and a larger shard count, using a measured T, before ci/mutation-h12b is built.**

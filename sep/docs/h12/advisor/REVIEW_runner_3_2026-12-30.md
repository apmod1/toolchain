# Agent report: REVIEW_runner_3

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-30T03:54:14.084Z)

# Section 1. Review of the runner (r4a: faad8cf plus change.diff, sha256 13a13d47...)

**Verdict: not safe to commit yet.** One small Required fix (one table row). One further point does not block the commit, but the owner should decide it before the run.

"Ran" means executed on my own copies in scratchpad/review-r4a. "Read" means source only. "Inferred" means neither. Line numbers are h12_ci.py unless stated.

## Required before commit

**R1. One expired wait in test_h12_limits still counts as a kill (NOT_A_KILL, lines 103-150).**
- Cases G22a and G22b wait 60 s for each of two threads (test_h12_limits.py:2205 and 2220). If a wait expires, the suite prints `CheckFailed: run 'race': callbacks did not return: [{'op': 'thread B', 'status': 'did not return'}]`.
- Ran: that line gets no class and gives `killed`. The same event in the listener suite ("the threads did not finish") gives `timeout` and `unclear`. OD7.5 says timeouts are unclear.
- The prefix alone must not be matched, because `raised X` under the same prefix is a real failure. This pattern matched only when every listed status is `did not return` (ran on four variants):
  `CheckFailed: run '\w+': callbacks did not return: \[(?:\{'op': '[^']*', 'status': 'did not return'\}(?:, )?)+\]`, class `timeout`.
- Inferred: this should be rare, since only one of the two threads may hang. If both hang, the 120 s process limit probably fires first, and that is already classified. I have no real mutant that shows it.

## Owner decision before the run (does not block the commit)

**D1. An overrun or a red closing baseline now loses a shard's finished kills permanently.**
- Ran end to end: real `baseline`, `shard`, `triage` and fetch_artifacts.sh, with stub suites and a stubbed curl.
  - A shard was killed as by the step limit. Its finished kill (m02) stayed `unclear`, although the retry killed it again.
  - Its two mutants with no record (m06, m10) became `killed` through the retry.
- Cause: a missing closing record makes the kills unclear (lines 636-648), and a retry never changes an unclear verdict (line 710). This follows the owner's two rulings, but REVIEW_runner_2 line 57 ("An overrun is recoverable") is no longer true.
- One flaky case in a closing run has the same effect on 12 to 14 mutants.
- Possible fix: a deadline in `mode_shard`, so that it starts no new mutant unless there is time for one worst-case mutant plus the closing run. Mutants not started would be `missing` and retried. `closing_problem()` already accepts a closing record that lists more mutants than were run.
- Without a deadline, the shard count must leave a real margin (section 2).

## Recommended

1. **"thread A never reached getFailures"** (test_h12_limits G22; test_h12_listener_harness.py:2063 and 2077) counts as a kill (ran). It can mean a listener that never calls getFailures, or an expired wait of 30 or 60 s. The dated OD7.5 sentence says an untellable cause is unclear, so the owner should rule.
2. **Damaged records can crash triage.** A cut last line in a .jsonl, or a wrongly shaped `failing` or `mutants` field in a closing record, ends in a traceback (ran). It never reads as green, but one such file stops the summary for all shards.
3. **Workflow header** (mutation-h12.yml:3-14) does not mention the closing baseline or what an overrun costs.
4. **REVIEW_AND_STATUS.md** (last section) still calls the amendment "NOT built" and the closing baseline open for the owner.

## The five points of the brief

**1. Edits of faad8cf that had no review: correct.**
- 40 minute limit: applied to test_h12_limits only (lines 57, 440), the same as run_suites.sh:31 (read).
- Change-record rules: 23 records through the runner and through the check code taken from build_branch.sh. Both agreed on all 23 (ran). Neither catches an unrecorded text change or a missing reason; only compare_lists.py does.
- Retry comments match what `judge()` does (read).

**2. The four fixes after REVIEW_r4: correct.**
- synth.py: 153 lines, 0 wrong (ran).
- With every listener scenario timed out, all 172 FAIL lines were classified, so no other case has the L5 problem (ran).

**3. Amendment: works as described.**
- new.py: 59 ok, 0 BAD. It covers the seven messages, the mark, stage 2 and the closing cases (ran).
- check.py: 56 ok. My first run showed one BAD because my copy lacked the old run's data.
- Leftover processes: a child in its own session with a cleaned environment and an outside folder is missed (ran). I found no suite, nor ck_run.py, that starts one (read).
- All suites in FULL except test_h12_limits and test_frames pass unmutated through the new `run_suite`: 21 of 21, no leftover processes (ran).

**4. Closing baseline across jobs: works.**
- Upload takes the whole results folder (yml:208, 311), and the fetch filter takes the shard and retry artifacts. Triage and final both recompute from the files.
- Old run with green closing records added, in the real artifact layout: 225 killed, 4 string_only, 74 survived, 2 unclear (ran). With no closing records: 0 killed.
- Missing, cut, red, non-UTF-8 or other-run closing records **never read as green** in any test (ran; the other-run case is in new.py).

**5. Run time at 24 shards** (simulation over list v1, 774 s for test_h12_limits):
- Worst shard 270 min without the closing run, 291 with it. The closing run adds 20 to 22 min.
- One 2400 s hang fits; two do not.
- The step limit is reached when test_h12_limits takes about 919 s.
- The 350 min job limit leaves 20 min for setup and upload (read).

**Not run:** test_h12_limits, test_frames, build_branch.sh as a whole (it commits), and anything on GitHub.

# Section 2. Shard count (r4b, 24 to 21)

**Verdict: the edit is correct, but I would not accept 21. I recommend 32, and 28 as the minimum.**

**1. Grouping logic: nothing is broken.**
- The only rule is load balancing: longest estimated cost first, onto the least loaded shard, then list order inside the shard (`cost`, `shard_plan`, lines 504-513). `stage1_for` only feeds the cost.
- I found no rule in the runner, advisor reports or status document that certain mutants must share a shard.
- The H10 driver used the same method and also ran mutants marked "May hang:" last. The H12 runner had already dropped that before this change.
- The retry wave uses the same function. h12_ci.py is identical in r4a and r4b.

**2. Completeness: correct.** Every v1 mutant is in exactly one of the 21 shards, and the plan is repeatable (ran). Matrix, step name, argument, header comment and `plan 21` in build_branch.sh are updated, and the YAML parses.

**3. Timing: the arithmetic holds, but the 3 minute margin is not real.**
- My own simulation gives a similar 295 min, or 322 with one hang, on a median machine.
- sim.py leaves out machine speed. The old opening baselines ranged from 364 to 532 s, so the slowest machine was 1.17 times the median.
- sim.py itself gives 292 min at 24 shards and 278 at 23. That scatter is larger than the margin.
- The 774 s is one CI run, and the log times confirm it. The other suites of that run took roughly 470 s, close to the old median of 456 s, so that machine looks typical. I found no CI evidence for the "about 19 minutes" in run_suites.sh.

Worst shard in minutes (limit 330). The last column is the estimated chance that at least one shard overruns with no hangs. It is inferred from 16 old machine timings and one CI figure.

| Shards | Median machine | Slowest machine | Slowest, one hang | Chance of an overrun |
|---|---|---|---|---|
| 21 | 295 | 345 | 369 | 94% |
| 24 | 286 | 334 | 359 | 22% |
| 26 | 262 | 305 | 330 | about 0 |
| 28 | 242 | 282 | 307 | about 0 |
| 32 | 221 | 258 | 283 | about 0 |

- **24 is also too few** now that an overrun voids a shard (D1).
- **28 is the smallest count I would accept** for 305 mutants. At 355 mutants, the slowest machine with one hang takes 349 min.
- **32 still fits at 355 mutants (324 min).** It is also the smallest count that passes the agent's own hardest case.
- With `max-parallel: 24`, shards above 24 queue, which adds waiting time only. Artifacts stay well under the 100 that the fetch script reads.
- Rerun the simulation when list v2 exists. If the count changes, the matrix, step name, argument, header comment and `plan N` must change together.

**4. Retry wave (line 1027: about 10 mutants per leg, at most 16 legs).**
- Up to 160 retries a leg takes about 209 min. Above that the cap makes legs longer: 200 retries give 260 min, 305 give 378 min, over the limit.
- Five hangs in a leg of ten reach 345 min, and the retry list is where hanging mutants collect.
- A leg that overruns has no closing record. Mutants missing in wave 1 whose only result is in that leg then become unclear.
- Recommended: about 5 mutants per leg and a cap of 32. With 32 shards that is at most 66 artifacts.

# Notes

- No tool call was denied. No commit or push, and I wrote nothing under /home/vboxuser.
- One slip: my first copy of synth.py still pointed at r4a-out/after and rewrote its generated files there (such as `synth_root`). change.diff is unchanged. I then reran it in my own folder.
- I consulted the built-in advisor tool twice; I started no agents.
- My scripts are in /tmp/claude-1000/s/641660863178/scratchpad/review-r4a, in `w/`, `e2e/run.sh` and `rerun/`.


## Report 2 (2026-12-30T04:31:16.616Z)

# Recheck of r4c (change.diff, sha256 fd613312...)

**Verdict: not safe to commit yet.** One small Required fix, in new code of this diff. Everything else I asked for, and today's three owner rulings, are built correctly.

"Ran" means executed on my own copies in scratchpad/review-r4a/c. Line references are to sep/acceptance/mutation/h12_ci.py in r4c, by function name.

## Required

**R1. A retry can turn an "unclear" verdict into a kill when the first record is lost (`read_records`, used in `mode_summarize`).**
- Ran: a mutant hung in wave 1 and was killed in the retry.

| State of the wave 1 record | Final verdict |
|---|---|
| Intact | `unclear` (correct) |
| Its .jsonl line cut | **`killed`** |
| Its whole line lost, closing record still names it | **`killed`**, and summary.md reports no damage |

- The code treats the mutant as never having run, so the retry becomes its result. The owner's rule is that a retry never changes an unclear verdict. Here the mutant did run, and its first verdict cannot be known.
- This is very unlikely: it needs a kill or a full disk during one short write. I still call it Required because the diff introduces it (r4a crashed loudly instead), it errs towards a kill, and the fix is small.
- **Fix:** a mutant that ran but has no readable record is `unclear`. Two sources name such mutants:
  - the `mutants` list of the closing record;
  - the `{"id": "..."` at the start of a cut line.
- I tried this in my own copy (`fx/v1run/h12_ci.py`, function `lost_records`). Both cases then stay `unclear`, and deferred mutants still go to the retry.
- **Two points for the real fix:** the added record needs the run's stamps even when no other line of the file is readable, or the whole run is declared invalid. summary.md should also name the lost record.
- If the owner prefers that a lost record counts as "no record", the current code already does that for a cut line. The wholly lost line should still be reported.

## Recommended

1. **A cut baseline.json or shard-baseline.json still crashes triage** (ran: JSONDecodeError).
   - It never reads as green, but no summary is written and the retry wave does not start, so one bad file costs the whole automatic result.
   - A cut shard-baseline.json should void that shard's kills, with the reason in summary.md. A cut baseline.json should count as a red baseline.
   - Not Required: the failure is loud, and it is older than this diff.
2. **A missing shard-baseline.json is not noticed**; that shard's kills still count (ran). The runner always writes it before the first mutant, so this is low priority. The change in item 1 can cover it.
3. **wave2 has no `max-parallel`.** Up to 32 legs can start at once, where shards are held to 24. This affects neither results nor time limits, because extra jobs only queue. Add `max-parallel: 24` if the owner's limit is meant for the whole run.

## What you asked me to check

**Deadline arithmetic: sound.**
- The reserve is two opening runs plus 2430 s. That covers the closing run and one mutant with a single 2400 s suite, and it counts the normal time of test_h12_limits once too often, as margin.
- Ran: 20,000 random shards in which half of all mutants were worst case. None passed 330 minutes; the longest took 321.
- **When the estimate is wrong:** I made 1 mutant in 20 run test_h12_limits twice at 2300 s each. About 2 percent of shards overran. An overrun leaves no closing record, so that shard's kills become unclear. It never adds a kill.
- **Job limit of 350:** setup and upload have 20 minutes if the step uses its full 330. In my estimates below, no step took more than 314 minutes. I have no measured setup time, so that part is inferred.

**Deferred mutants: never counted as killed without a green closing record.** Ran, for mutants deferred in wave 1 and killed in the retry leg:

| Closing record of the retry leg | Verdict |
|---|---|
| Green | killed |
| Red | unclear |
| Missing | unclear |

A mutant deferred again stays `missing`, stays in the bar and is not counted as killed (agent's test, rerun).

**Deferrals at 28 shards.** My own estimate draws a random machine for each shard from the 16 old timings. Counts are per run, out of 305 mutants, with no hangs:

| test_h12_limits | Deferred, median | Deferred, 95% of runs below | Retry legs at the median |
|---|---|---|---|
| 774 s | 0 | 0 | 1 |
| 900 s | 5 | 9 | 1 |
| 1010 s | 18 | 25 | 4 |
| 1140 s | 37 | 49 | 8 |
| 1500 s | 97 | 108 | 20 |

- With 2 percent of mutants hanging, each median rises by 1 to 3.
- No step overran, and nothing was still missing after the retry wave in any of these cases. So 1140 s would cost time, not results.
- The code agent's figures at 1140 s are 30 deferred if every machine is a median one and 83 if every machine is the slowest. They reproduce exactly and are consistent with mine.

**Other items, confirmed:**
- **The two new timeout patterns:** the G22 line is a timeout only when every listed status is "did not return". "thread A never reached getFailures" is unclear in both suites. The look-alikes stay kills (ran).
- **28 shards:** every v1 mutant is in exactly one shard, the grouping code is unchanged from faad8cf, and all count references are updated (ran).
- **Retry legs:** 305 retries give 32 legs of at most 10. The largest run makes 62 artifacts, below the 100 that the fetch script reads (agent's end-to-end output, read).
- **Damaged closing records:** every shape tried gives unclear, with the reason in summary.md (ran).
- **Workflow header:** it describes the closing baseline, the deadline and the cost of an overrun correctly (read).

**Reruns:**
- t_new.py, new.py and check.py: 0 BAD.
- synth.py: 1 BAD, and it is expected. My copy still held the old expectation that "thread A never reached getFailures" is a kill.
- Old run with green closing records: 225 killed, 4 string_only, 74 survived, 2 unclear.
- test_repo_hygiene: 22 of 22.

**Not run:** test_h12_limits, the other suites on r4c (`run_suite` is unchanged since they passed 21 of 21 on r4a), build_branch.sh as a whole, and anything on GitHub.

No tool call was denied. I made no commit or push and wrote nothing under /home/vboxuser. The r4c clone and its diff are unchanged.


## Report 3 (2026-12-30T04:49:12.811Z)

# Last recheck of r4c (change.diff, sha256 80612e45...)

**Verdict: safe to commit.** No Required items are left. R1 and Recommended 1 to 3 are built correctly, and I accept both departures and the remaining limit.

"Ran" means executed on my own copies in scratchpad/review-r4a/e. The code is sep/acceptance/mutation/h12_ci.py and mutation-h12.yml.

## The four items (all ran, except max-parallel, which I read in the parsed YAML)

| Item | Result |
|---|---|
| R1, line cut | The hung mutant stays `unclear` after the retry kills it. The shard's kills are voided, and the lost record is named in summary.md. |
| R1, whole line lost | The hung mutant stays `unclear`, and the lost record is named. The shard's other kills stand. |
| R1, whole .jsonl missing, closing record present | All four mutants of that shard are `unclear`. |
| Rec. 1, shard-baseline.json cut | No crash. That shard's kills are voided, with the reason in summary.md. |
| Rec. 1, baseline.json cut | No crash. It counts as a red baseline, so no kill counts. |
| Rec. 2, shard-baseline.json missing | That shard's kills are voided. |
| Rec. 3, wave2 | `max-parallel: 24` is set, and the header says so. |

**Random damage test (ran).** 900 simulated two-wave runs, each with 1 to 3 result files removed, cut, emptied or filled with garbage.
- No crash.
- Damage to a single file never turned an unclear mutant into a kill.
- It happened in 11 runs. In each of them both the .jsonl and the closing record of the same shard were damaged.

## The code agent's departures

1. **A lost record carries no run stamps and is left out of the stamp comparison: correct.**
   - A lost record is always `unclear`, so it can never add a kill.
   - Results from another run are still caught, because every readable record is still compared. Ran: a lost line plus a closing record from another run gives RUN INVALID.
2. **A cut line voids the shard, while a wholly lost line affects only its own mutant: acceptable.**
   - A cut line shows that the file was damaged while being written, so not trusting the rest is the cautious choice. It is also what the brief asked for.
   - With a wholly lost line, every other record is complete and covered by a green closing run, so voiding them would lose good results without making anything safer.

## The remaining limit: acceptable, not a reason to hold the commit

- A lost line with no readable closing record cannot name its mutant, so a retry could still kill it. That needs two faults in one shard, and each record is forced to disk before the next mutant starts.
- **A related case is more likely.** If a step is stopped in the middle of a mutant, that mutant has no record, so its retry becomes its result. My end-to-end run shows it: m06 was running when the step was killed, and it ended as `killed`.
- That follows the owner's existing rule for a mutant with no record, and the deadline makes such a stop unlikely. But the interrupted mutant may be the very one that hung.
- **Optional, for the owner:** if he wants such a mutant to be `unclear`, the runner could write a "started" line before each mutant. I would not hold the commit for it.

## Reruns

- t_new.py: 126 ok, 0 BAD. new.py: 59 ok, 0 BAD. check.py: 56 ok, 0 BAD.
- **synth.py** (the older script) shows 2 BAD and then stops. Both come from the script, not the runner:
  - It still expects "thread A never reached getFailures" to be a kill, which the owner has since ruled out.
  - Its test folder has no shard-baseline.json, which is now required. After I added that file, only the first BAD remained.
- Old run with green closing records: 225 killed, 4 string_only, 74 survived, 2 unclear.
- 305 mutants, each in exactly one of 28 shards. test_repo_hygiene: 22 of 22.
- End to end with stub suites (baseline, shards, triage, retry, final): verdicts as expected, final exit 0.

**Not run:** test_h12_limits, the other suites on this state (`run_suite` is unchanged since they passed on r4a), build_branch.sh as a whole, and anything on GitHub.

No tool call was denied. I made no commit or push and wrote nothing under /home/vboxuser. The r4c clone and its diff are unchanged.


## Report 4 (2026-12-30T05:18:35.705Z)

# Recheck of the "started" line in r4c (change.diff, sha256 775064b0...)

**Verdict: safe to commit.** No Required items.

"Ran" means executed on my own copies in scratchpad/review-r4a/g. The code is sep/acceptance/mutation/h12_ci.py (`append_line`, `read_records`, `mode_shard`, `mode_summarize`).

## What I checked

- **A mutant that was running when the step was stopped is now `unclear` (ran, end to end with stub suites).**
  - m06, which ended as `killed` in my last recheck, now stays `unclear` even though the retry kills it. summary.md names it as started and not finished.
  - m10, which had not started, still takes its retry as its result.
- **Stopping at any point (ran).** I cut one shard's result file at every one of its 1,425 bytes, removed its closing record and let a retry kill all its mutants.
  - Every mutant whose started line had reached the file up to the end of its id was `unclear`.
  - Every mutant that had not begun was `killed` by the retry. There were 0 wrong verdicts.
- **Random damage (ran).** 500 two-wave runs, no crash. An unclear mutant became a kill in 3 runs. In each, both the result file and the closing record of the same shard were damaged, with the result file emptied. That is the limit I accepted last time, and it is now narrower.
- **Order of writing (read).** The started line is forced to disk before the mutant is applied. Deferred mutants get no started line, so they stay `missing` and are retried.
- **Normal runs are unaffected.** The agent's test shows the same summary.json, summary.md and kill_reasons.json with and without started lines, and I reran it.
- **Comments** in the runner and the workflow header describe the new behaviour correctly (read).

## Reruns

- t_new.py: 150 ok. new.py: 59 ok. check.py: 56 ok. None has a BAD.
- synth.py, with the missing shard-baseline.json added: 44 ok and 1 BAD. That is the outdated expectation that "thread A never reached getFailures" is a kill.
- Old run with green closing records: still 225 killed, 4 string_only, 74 survived, 2 unclear.
- 305 mutants, each in exactly one of 28 shards. test_repo_hygiene: 22 of 22.

## Two things to know (no action needed for the commit)

1. **An innocent mutant can be caught.** If GitHub loses a machine, the mutant that was running becomes `unclear` for good, whatever the cause. That is at most one per stopped shard, and it follows from the rule the owner approved.
2. **The .jsonl files now hold two kinds of lines.** Any separate analysis script that expects an `id` on every line must skip the `{"started": ...}` lines. In sep/acceptance/mutation, only h12_ci.py reads these files.

**Not run:** test_h12_limits, the other suites on this state (`run_suite` is unchanged since they passed on r4a), build_branch.sh as a whole, and anything on GitHub.

No tool call was denied. I made no commit or push and wrote nothing under /home/vboxuser. The r4c clone and its diff are unchanged.


# Agent report: REVIEW_runner_2 (2026-12-29 to 12-30)

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-29T06:21:32.425Z)

Second review of the uncommitted tree in /home/vboxuser/toolchain, including the test_frames change you announced mid-review.

Files reviewed (first 16 hex digits of sha256): h12_ci.py bb04b1ddef7e29f9, mutation-h12.yml ef6cf8752b7fde82, build_branch.sh b5951a7307999226, compare_lists.py 30abade60a67c56c, h12_freeze.py 622f9e16b0f7017f. If any of these differ at commit time, this verdict does not cover them. All paths below are under /home/vboxuser/toolchain/sep/acceptance/mutation/.

**REQUIRED**

None.

**RECOMMENDED (none blocks the commit)**

1. **h12_ci.py:327 with :39 (1500 s suite limit): a timeout in test_h12_limits can erase a real kill.**
   - If that suite passes 1500 s, the mutant becomes `unclear`, even when an earlier stage-1 suite already failed a named real case. I confirmed this with `kind_of`. It is the reverse of R4, not R4.
   - The suite normally takes 774 s, so about six cases that each run into the 120 s Groovy timeout would be enough. run_suites.sh already gives this suite 40 minutes.
   - Suggested fix: a longer limit for this suite only. The cost is up to 15 more minutes per hung mutant.

2. **h12_ci.py:52 and :56, test_frames: a crash there can also erase a real kill.**
   - sep/test_frames.py does not catch exceptions per case. A mutant that raises there gives no TOTAL line, so the result is `INVALID_INFRA` and then `unclear`, and earlier kills are lost. S6-Q17 fixed the same weakness in two other suites.
   - It is latent today. I ran a scratch probe of the same three inputs, with a fixed set of production names instead of git. None of the 131 ck_run.py mutants of list v1 that still apply raised.
   - Two v1 ck_run.py mutants no longer match their anchors and were not probed. Re-check those and any new mutants once v2 exists.

3. **h12_ci.py:90-104 (`record_problem`) and its copy in build_branch.sh:66-79: self-contradictory change records are still accepted.**
   - Accepted cases: an id marked `new` that is also in `v1_ids`, an id marked `retired` that is still in the list, an unknown kind, and an entry for an id in neither list.
   - The first case would count a new mutant in the v1 bar.
   - compare_lists.py rejects all of them, but build_branch.sh does not run it. Either add the checks or make compare_lists.py a mandatory step.

4. **h12_ci.py:693: wave 2 is still capped at 16 legs, and its comment "about 10 mutants per leg, as in wave 1" is out of date.** At average cost it overruns 330 minutes only above about 288 retries.

**NO ACTION: first-review findings**

- **R2 is fixed (h12_ci.py:495-501).** A run that recorded another list exits 2 and writes no summary. Baselines that disagree make the run invalid. A classification file with missing or different hashes is refused.
- **R3 is fixed for the cases in the fix record** (/home/vboxuser/ck-h12/runner-fixes-2026-12-29/check.py). I re-ran most of them on the runner, and one on build_branch.sh, which stopped before creating anything. I did not see the first review's own text. Item 3 above is what remains.
- **The recommended items are done.**
  - compare_lists.py prints file names, the old text when it differs, and old and new description and expected_effect.
  - build_branch.sh says when no change record is given.
  - `bar_v1` carries `v1_sha256` (h12_ci.py:559).
- **Verdicts on the old run:** 225 killed, 4 string_only, 74 survived, 2 unclear. Only the four expected R24 mutants moved, and the test_frames edit changed nothing in that summary.

**NO ACTION: 24 shards**

- The change is complete: matrix 0 to 23, max-parallel, step name, argument, header comment, and `plan 24` in build_branch.sh. fetch_artifacts.sh asks for 100 artifacts per page; the run makes at most 42.
- **Worst shard for 305 mutants: about 270 minutes against 330.** This uses the runner's own shard plan, the old run's per-mutant times, and 774 s added per mutant and per shard baseline.
- **The margin depends on the 774 s figure:**

| test_h12_limits time | Worst shard |
|---|---|
| 774 s | 270 min |
| 900 s | 301 min |
| 1010 s | 329 min |
| 1130 s | 359 min |

- Old shard baselines ranged from 364 to 532 s, so a slow machine could use up the margin. An overrun is recoverable: finished records are kept and uploaded, and unrun mutants go to wave 2.
- **Capacity of 24 shards: 336 mutants** if every one costs as much as the slowest old record. About 360 is realistic from simulation. 432 is only the average-based figure, and the worst shard overran at that size.

**NO ACTION: test_frames**

- **Baseline:** it should still pass. Run logs you already have show test_frames at 4 of 4, with the same ck_run.py and test_frames.py hashes as now, the same app revision and the same move out of the workspace. Without CK_APP_GIT the suite gives `INVALID_INFRA`, so a local baseline needs that variable.
- **FROZEN.txt:** it now includes `blob sep/test_frames.py`. build_branch.sh assembled a branch in a scratch clone with 33 entries verified and a clean secrets scan.
- **Clean-tree checks:** by reading, they hold. The app checkout moves to RUNNER_TEMP before any suite, as the pre-h10 checkout does.
- **Token:** I found no path into the artifacts. It is passed only to the checkout step, `persist-credentials` is false, and the earlier log shows the credentials file removed before the suite started.
- **App checkout:** only mutant-results/ is uploaded, so the checkout is not. The remaining path is suite output in the logs: a mutant that raised with an app file name in its message would put that name in an uploaded log. None of the v1 ck_run.py mutants that still apply edits the git-reading code.

**NOT VERIFIED**

- The 774 s figure itself (gh is not logged in here).
- Any real GitHub run of this workflow.
- The real v2 list and its change record; I found neither, so I used made-up ones.
- No project suite was run.

I changed nothing under /home/vboxuser; scratch work is in /tmp/claude-1000/s/159854571867/scratchpad/review2. I went a few calls over the 25-call cap because of the added scope.

SAFE TO COMMIT

# Agent report: CODE_shards

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-30T03:41:47.179Z)

**Result:** I set the workflow to **N = 21**, the smallest shard count that fits with one 2400 s hang. `max-parallel: 24` is unchanged, so all 21 run in one wave. The worst shard is estimated at 299 min with no hang, 327 min with one and 354 min with two (two hangs does not fit). Nothing was committed or pushed, and this is a simulation, not a CI run. All work is in `/tmp/claude-1000/s/641660863178/scratchpad/r4b`.

**Read this before accepting 21**
- The margin with one hang is 3 minutes. It fits only while `test_h12_limits` stays at or under 787 s, and the figure used is 774 s.
- 774 s is one GitHub CI run (`ci/merged-h12b`), taken from log file times 05:21:44 to 05:34:38 (`~/ck-h12/records-2026-12-30/REPORT.md:31`). That run predates `a1f8719`.
- The "about 19 minutes" (1140 s) in the writer's notes, repeated in `run_suites.sh:31`, was a local run on 2 CPUs against fakes. At 1140 s, 21 would fail even with no hang.
- Old opening baselines ran from a median of 439 s to a maximum of 532 s, about 21% slower. Runner speed is not modelled.
- An overrun is expensive. A shard killed at 330 min writes no closing record, so none of its kills count (14 or 15 mutants). The retry does not change an unclear verdict, though a mutant with no record at all takes its retry result.

**Grouping logic (unchanged)**
- There is no affinity rule. `shard_plan` (`sep/acceptance/mutation/h12_ci.py:508-513`) places mutants highest cost first onto the least-loaded shard; ties go by list order, then lowest shard. Each shard then runs in list order.
- `cost` (`:504-505`) is 5 + 3 x the number of stage-1 suites, so it depends only on which files the mutant edits (`stage1_for`, `STAGE1`).
- The retry wave uses the same function over `CK_ONLY_IDS` (`:308-311`): missing mutants first, then unclear ones.
- The H10 driver also ran hang mutants last with a lower limit and weighted flaky and part-B mutants. H12 has none of that, and I did not add it back.
- `cost`, `shard_plan` and `stage1_for` are identical at `62fbdf7`, `faad8cf` and the working tree. The suite lists grew at `faad8cf`.

**What changed (my hunks only, in `shards-only.diff`)**
- `mutation-h12.yml`: matrix 0 to 20, step name "of 21", command argument 21, header comment.
- `build_branch.sh:120`: `plan 24` to `plan 21`.
- `h12_ci.py` is byte-identical to before my work (sha256 `2387affb...`), and the earlier R4 changes are intact. No timeout changed.

**Checks**
- The parsed YAML matrix equals `range(21)` and matches `n` in the run command.
- All 305 v1 mutants are in exactly one shard (sizes 14 or 15), and two processes give the same plan.
- `sep/test_repo_hygiene.py`: 22 / 22. `test_h12_limits` was not run.
- The earlier simulation reproduces at N=24: 288 to 291 min.

**Worst shard in minutes (774 s; * means 330 or more)**

| N | 0 hangs | 1 hang | 2 hangs |
|---|---|---|---|
| 21 | 299 | 327 | 354* |
| 22 | 299 | 326 | 353* |
| 23 | 278 | 306 | 333* |
| 24 | 292 | 319 | 346* |
| 25 | 272 | 299 | 326 |
| 32 | 219 | 246 | 273 |

The full table for N = 16 to 48, including the pessimistic columns, is in `sim.out`.

**Smallest N that fits (0 / 1 / 2 hangs)**

| `test_h12_limits` | stage 2 as observed | every mutant runs stage 2 (494 s) |
|---|---|---|
| 774 s | 20 / **21** / 25 | 26 / 28 / 32 |
| 900 s | 23 / 25 / 28 | 30 / 32 / 35 |
| 1010 s | 26 / 28 / 32 | 33 / 35 / 35 |
| 1140 s | 28 / 32 / 35 | 35 / 40 / 40 |

- With stage 2 at its mean (325 s) for every mutant, at 774 s: 25 / 26 / 28.
- **Choices for the owner (not applied):** N=23 gives 306 min with one hang, still in one wave. N=25 is the first that fits two hangs, but needs a second wave under `max-parallel: 24`.
- The greedy plan is not monotonic: in some pessimistic cases 28 fits and 29 does not.

**Time limit and compute**

| N | `test_h12_limits` time that reaches 330 min (0 / 1 hang) | total compute in the shard step |
|---|---|---|
| 21 | 889 / 788 s | 6037 min |
| 24 | 918 / 819 s | 6167 min |
| 32 | 1329 / 1231 s | 6516 min |

Compute excludes job setup and the separate baseline job.

**Retry wave (rule unchanged: ceil(k/10) legs, at most 16)**
- It still makes sense for ordinary retries of about 10 mutants per leg.
- A leg holds at most about 17 average mutants with no hang (13 if they are the slowest ones), and 15 (12) with one hang.
- Two baselines take 2614 s, so a leg can absorb at most about 7 hanging mutants. A leg of 10 that all hang would overrun, and retried mutants are the likeliest to hang.
- A near-total retry (305) gives about 20 mutants per leg, which does not fit.

**Method and sources**
- Per-mutant seconds, including observed stage 2, come from the old 16-shard run (`~/ck-h12/mutextract-0lqkN6/data`).
- Each mutant and each baseline then gets 774 s for `test_h12_limits`, plus 1 s for `test_frames` (about 0.15 s in the `ci/frames-h12` log).
- Opening and closing baselines are each 532 + 774 + 1 s.
- A hang is `test_h12_limits` taking 2400 s (`SUITE_LIMITS`) instead of 774 s, with no stage 2 for that mutant, placed where it costs most.
- Not modelled: infrastructure reruns, runner speed, mutants that change how long `test_h12_limits` takes, a changed stage-2 rate under the new suite lists (the pessimistic columns bound this), and job setup outside the step (the job limit is 350 min).

`fetch_artifacts.sh` reads one page of 100 artifacts. That is enough for 1 + 21 + at most 16.

**Files** in `/tmp/claude-1000/s/641660863178/scratchpad/r4b-out/`
- `/tmp/claude-1000/s/641660863178/scratchpad/r4b-out/change.diff` (full `git diff`, R4 plus mine)
- `/tmp/claude-1000/s/641660863178/scratchpad/r4b-out/shards-only.diff` (mine only)
- `/tmp/claude-1000/s/641660863178/scratchpad/r4b-out/sim.py` and `sim.out`
- `/tmp/claude-1000/s/641660863178/scratchpad/r4b-out/table.py` and `table.out`
- `/tmp/claude-1000/s/641660863178/scratchpad/r4b-out/verify.py`

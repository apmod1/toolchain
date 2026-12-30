# Agent report: CODE_runner_fixes (2026-12-29 to 12-30)

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-29T04:22:41.814Z)

## Decision needed before any push
**The shard timeouts in mutation-h12.yml do not hold with the new suite.** I did not change them, because raising them cannot fix it: GitHub-hosted jobs stop at 360 min.

- Full `test_h12_limits` run here: **3508 s, 95/96**, measured on 2 cores at load about 2 to 4, with the other agent's suites and injector running.
- CI estimate about **725 s**: `test_h12_listener_harness` + `test_ck_structured` took 126 s here against a CI median of 26 s (same case totals, 172 and 209). The 20 to 33 s CI range gives about 560 to 920 s. This is an estimate.
- Worst of 16 shards, before setup (step limit 330 min, job 350 min): T=560 gives 294 min; T=725 gives **349 min**; T=920 gives 417 min.
- Proposed: **24 shards** (12 to 14 mutants each): worst 216 / 257 / 306 min for the same T. That touches the matrix, the step name, the `shard ... 16` argument, the workflow comments and `plan 16` in `build_branch.sh`. `max-parallel: 16` can stay, but the shards then run in two waves.
- These use v1 counts and old timings. Each extra mutant in a shard adds its own time plus T. The estimate probably runs high, since mutants the new suite kills in stage 1 skip stage 2.

## Per item
1. **Done.** `test_h12_limits` is in `FULL`, in all three stage-1 lists and in the `run_suites.sh` loop.
   - It exercises all three files: listener cases run the Groovy listener, renderer cases call `ck_run.py`, and the G44/G45 copy cases and `main()` runs reach `handoff.py`. This comes from the static call graph and `ck_run.py`'s import and use of `handoff`, not from per-file fault injection.
   - **No case only reads source text**, so nothing was added to `STRING_SEARCH`. The listener is evaluated, and `ck_run.py` is executed up to `def main`. H8 tests only the suite's own guard, so a flaky H8 would count as a real kill.
   - FAIL and TOTAL lines match `run_suite`'s patterns (by reading; the real TOTAL was `95 / 96`).
   - Java and jars come from `JAVA_HOME` and `GROOVY_JARS` when `/opt/cktools` is absent. `merged-h12.yml` never mentions Java, so there it takes whatever the runner provides (unverified).
   - **Addition:** `run_suites.sh` gives this suite 40m and the others 15m. 40m holds on the CI estimate; my loaded local run would have exceeded it. That `run_suites` step is limited to 90 min in `merged-h12.yml`.
2. **Done.** `^R24:` of `test_h12_report_line` is string-search. `test_ck_structured` is in every stage-1 list, so it always runs directly. `C21` was left alone.
3. **Done.** Baselines record `run_inputs`. Baselines that disagree, or only partly have it, make the run invalid. `--classification` needs a matching `_run_inputs`, else one line and exit 2; `summary.json` carries the value to copy. Old runs still summarize without a classification file, but are refused with one.
4. **Done.** `CHANGE_RECORD.json` gives the second bar; a wrong `v2_sha256` stops the runner. `h12_freeze.py` hashes it and `build_branch.sh --change-record` takes it.
5. **Done.** New `compare_lists.py`. It also refuses changes to `area`, `level` or id order (no kind covers them) and record entries that match no difference.
6. **Done.** Branch name is `ci/mutation-h12b`; no old name is left in `sep/acceptance/mutation`.
7. **Measured, timeouts unchanged** (above).
   - Baseline steps (50 min) hold, at about 20 to 24 min.
   - `CK_SUITE_TIMEOUT` stays 1500 s. It holds on the CI estimate, and raising it makes every hang cost a shard more. The local 3508 s would exceed it.

## Verification
**Run**
- Re-summarize of the old run with v1, before and after:
  - before: 229 killed, 74 survived, 2 unclear;
  - after: **225 killed, 4 string_only, 74 survived, 2 unclear**.
  - The four are the A1 mutants. `frame_budgets` goes 11 to 9 killed and `complete_dropped` 16 to 14.
  - 68 other rows differ only in `real_failing`, which loses the R24 entry. Verdicts are unchanged there.
- `check.py`, all ok: hash recording through stubbed `mode_baseline`/`mode_shard`, the classification refusals, the second bar with retired ids, bad records, and the `compare_lists` refusal cases.
- `h12_freeze.py` in the clone with temporary files, since removed: it includes the record only when present, and includes the new suite's blob.
- `test_repo_hygiene` 22/22, `bash -n` on both scripts, YAML parse.

**Not run**
- `build_branch.sh` end to end (it commits). Only its record check was run by itself.
- Anything on CI, and `h12_ci.py check`.

**G58a (the 1 of 96)**
- It failed twice, in the full run and alone, on the suite's 120 s driver limit at load about 3.
- It passed in a scratch copy with longer limits, then passed unmodified at load about 2.
- That last run took 120 s including harness compilation, so the margin here is thin. A slow CI runner could make it a red baseline or a false kill. No suite was edited.

## Also for the coordinator
- **12 v1 mutants no longer anchor at the clone HEAD**, so `check` would abort on v1: `guard_equals_instead_of_identity`, `partial_cut_node_not_partial`, `complete_after_test_swallow`, `match_type_ignored`, `stop_doc_held_before_write`, `isolate_after_test_exception_only`, `isolate_root_write_io_only`, `complete_lock_root_read_removed`, `complete_dropped_read_before_lock`, `complete_root_write_drop_not_counted`, `listener_no_mkdirs`, `match_missing_xml_type`.
- **Default worktree:** `build_branch.sh` will stop because `/home/vboxuser/ck-h10-ci/c7` already exists. Pass `--worktree`.
- **Owner risk, `kind_of` unchanged:**
  - A case over its own time limit is a named FAIL, so a slow or looping run can count as a kill.
  - A looping mutant can instead push the suite past 1500 s, which is `unclear` even if another suite killed it.
  - A Java `OutOfMemoryError` matches the `MemoryError` pattern and also gives `unclear`.
- **Two processes seen:** the suite forks a child per case, so one run shows two. My first timing run was stopped before the second started.

## Files
Nothing was committed or pushed. The clone and scratch files are on tmpfs, so a reboot loses them.
- Clone: `/tmp/claude-1000/s/159854571867/scratchpad/h12ci`
- Originals: `/tmp/claude-1000/s/159854571867/scratchpad/work/orig`
- Diff, including the untracked file: `/tmp/claude-1000/s/159854571867/scratchpad/work/changes.diff`
- Check script: `/tmp/claude-1000/s/159854571867/scratchpad/work/check.py`
- Timing log: `/tmp/claude-1000/s/159854571867/scratchpad/work/limits.log`

`git diff --stat` (`sep/acceptance/mutation/compare_lists.py` is new and untracked, so not listed):
```
 sep/acceptance/mutation/build_branch.sh  |  24 ++++--
 sep/acceptance/mutation/h12_ci.py        | 141 +++++++++++++++++++++++--------
 sep/acceptance/mutation/h12_freeze.py    |   7 +-
 sep/acceptance/mutation/mutation-h12.yml |   4 +-
 sep/acceptance/structured/run_suites.sh  |   6 +-
 5 files changed, 136 insertions(+), 46 deletions(-)
```

## Report 2 (2026-12-29T04:30:15.079Z)

All review items are applied in the scratch clone; nothing committed or pushed. No timeout, shard count, suite list or timed-out-case judging was changed, and `test_h12_limits` was not run.

- **R2 done.** If the run recorded `run_inputs` and its `MUTANTS.json` hash differs from the list being summarized, `h12_ci.py` prints one line and returns 2. Old runs without hashes still work. Production files are not compared with the checkout. If the baselines disagree among themselves, the run is still marked invalid, as before.
- **R3 done, same rules in the runner and `build_branch.sh`.** Refused: a list id that is neither in `v1_ids` nor has a `new` entry; a `v1_ids` entry missing from the list without a `retired` entry; duplicates in `v1_ids`, list ids or change `(id, kind)`.
  - I also refuse a `v1_sha256` that is not 64 hex characters, and a `changes` value that is not a list of `{id, kind}` objects.
  - Without v1, a well-formed but wrong `v1_sha256` still passes; only `compare_lists.py` catches that.
- **Recommended items, all applied.**
  - `compare_lists.py` prints both file names, the old text of each when it differs, and old and new `description`/`expected_effect`.
  - `build_branch.sh` prints a line when `--change-record` is not given, and says so if a committed record would be used instead.
  - `bar_v1` carries `v1_sha256`.

**Verification (run)**
- `check.py`: 56 ok, none failing, including each new refusal against both the runner and `build_branch.sh`'s check run by itself.
- Old-run re-summary: **225 killed / 4 string_only / 74 survived / 2 unclear**, the same four mutants, 68 rows differing only in `real_failing`.
- `bash -n` on `build_branch.sh`. It was still not run end to end.

Refreshed diff (includes `compare_lists.py`): `/tmp/claude-1000/s/159854571867/scratchpad/work/changes.diff`
Check output: `/tmp/claude-1000/s/159854571867/scratchpad/work/check.out`

`git diff --stat`: 5 files, 175 insertions, 46 deletions, plus the untracked `sep/acceptance/mutation/compare_lists.py`.

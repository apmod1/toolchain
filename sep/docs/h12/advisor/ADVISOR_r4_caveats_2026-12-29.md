# Agent report: ADVISOR_r4_caveats (2026-12-29 to 12-30)

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-30T01:00:07.729Z)

VERDICT: A, as a stated variant ("A, narrow and marked"). Exactly seven messages become kills. Deaths whose cause cannot be told stay unclear. The new kills carry a visible mark for the auditor. Neither caveat changes the owner's choice of A, but caveat 1 adds two conditions that must be met before the run.

I changed nothing in the repository. My only files are small experiments in /tmp/claude-1000/s/159854571867/scratchpad/caveats.

## Caveat 1: gate or audit?

**It is a gate first, with audit rules built into what counts.**
- **Gate (read):**
  - OD7.3 sets the bar: 100 percent in the critical areas, at least 90 percent elsewhere.
  - Spec line 190 puts "the agreed mutation runs" in landing-gate item 4, before any root install.
  - The plan's "H12 done" list says "The H12 mutants meet the bar".
  - Runbook item LG-9 needs the owner's ruling that the bar is met.
- **Audit (read):** OD7.4 excludes string-search kills, OD7.8 requires examined equivalence arguments, and `kill_reasons` is written for a separate auditor.

**The owner's belief is right as a general convention, but the spec does not say it.**
- OD7.5 reads: "timeouts, setup failures and infrastructure failures are 'unclear'". It makes no exception for a setup that the mutant broke.
- OD7.3 then counts unclear as survived. So B (for G30 and calibration) and C do what the owner's caveat says not to do: they reclassify these mutants as survivors.
- **A against OD7.3:** consistent.
- **A against OD7.5:** consistent only if "setup failure" is ruled to mean an environment fault. That narrows the text, so it needs a dated owner ruling in spec section 8 before the run. "It is a release gate" does not settle it alone, because this project already departs from the convention by not counting timeouts.
- **Why the narrowing is defensible (inferred):** the shard's own unmutated baseline passed on the same machine, a named check failed, and the text can only appear after mutated code ran.
- **What A gives up (inferred):** such a kill shows that the mutant was noticed, not that a specified behaviour was checked. An equivalent mutant that only changes a record's size could be "killed" this way. By the owner's rule a killed mutant is never examined for equivalence. That is why the mark matters.

**Would the auditor see these kills under A? They would be listed but not marked (read).**
- `write_kill_reasons` would print the text with class "-" and decides "yes", like any normal kill.
- It sorts kills with one or two deciding cases first. A calibration failure hits all seven L14 cases, so it would sort to the back.
- The existing "set-up:" kills are already unmarked today, under B too.

**Exact change to `h12_ci.py`:**
1. Limits row, line 41 of the diff: `(?:CheckFailed: )?SetupFailed: (?!one more letter in the cause message |could not place the last failure |too many failures for the record cap: |\(a\) file size is )`. I ran this on sample lines. The four G30 texts drop out; git, sb_ws, Java and harness-compile failures stay setup. An unknown future `SetupFailed` also stays unclear.
2. Delete the listener row `... failed in the harness: calibration`.
3. Add a list `MUTANT_SETUP` and a NEW key on each entry, for example `"setup_by_mutant": true`. Do not reuse `class`: any class removes the case from `deciding()`. The list covers:
   - the seven messages below
   - the limits texts starting `CheckFailed: set-up: `
   - `calibration drifted: `
   - `fixture: fewer than 200 rejected changes` in `test_h10_blind`
4. In `write_kill_reasons`, add a column for the mark and a per-mutant `setup_only` (every deciding case is marked). Sort those first. Put only their count in `summary.md`.
5. In `attempt()`, let stage 2 run when stage 1 has only marked deciding cases. Otherwise the full set is skipped and the auditor never learns whether an ordinary check also catches the mutant. A stage-2 hang would then make that mutant unclear, which is conservative.

"Inspect separately" then means: the auditor reads each `setup_only` mutant and says whether a real check is missing. The verdict stays a kill.

## Which messages change class under A

**From unclear to kill, seven in total (current classes ran, reachability read):**

| Suite | Message |
|---|---|
| `test_h12_limits`, G30 | `one more letter in the cause message does not add exactly one byte` |
| same | `could not place the last failure at the edge` |
| same | `too many failures for the record cap` |
| same | `(a) file size is N, not 5,999,999` |
| `test_h12_listener_harness`, L14 | `calibration run produced no file` |
| same | `calibration: record size too small` |
| same | `calibration: would need N records` |

**Already kills, no change (ran for the first four):** the three kinds of "set-up:" text (shape cannot be built, first task did not use up its budget, injected fault did not fire), `calibration drifted`, and the blind suite's "fewer than 200".

**Stay unclear, environment:** git, `sb_ws.py` build, Java, jars, harness compile, `SEP_UNDER_TEST`, "cannot inject a write failure". `sb_ws.py` imports only `redact` and `spec_gate`, never a mutated file (read).

**Stay unclear, cause unknown:** `produced no result`, `rc -9`, `the case process died without a result`, `case did not report`. A mutant can cause these, but so can the machine. This follows the owner's ruling of 2026-12-25 to stay conservative.

**Trap in `test_o1_blind`:** a mutant can also cause `control failed`, `control failed or not run` and `baseline run missing`.
- Do not turn these into kills. They also follow from a control run that timed out, so timeout kills would come back.
- Leaving them alone should cost nothing: when a control breaks for a real reason, its own named case fails and decides (inferred from the code).

**Size of the effect:** in the old 305-mutant logs (1,653 FAIL lines) no calibration or o1-control message appears (ran). `test_h12_limits` was not in that run, so there is no evidence on how often G30 will matter.

## Caveat 2: can a mutant poison later ones?

I found no practical path to a false kill through leftover state. There are two real process paths, and both cost results rather than create kills.

**Sound (read):**
- `attempt()` restores in `finally` and checks the hash of every mutated file type.
- `git_dirty()` runs after each mutant and stops the shard.
- Each suite gets its own TMPDIR, deleted afterwards.
- Suites that take the build lock use a private folder; `test_ck_structured` stubs the lock.
- In the old run no mutant left a dirty tree and no suite hung (ran).

**Real paths:**
1. **Leftover processes.** `run_suite` kills only the suite's process group. `test_h10_*` and `test_h12_limits` start programs in their own sessions, and such a child survives both a killed suite and a normal end (ran, toy copy). An endless loop could use CPU for the rest of the shard. Later mutants would then time out, which is now unclear, not a kill. The one leak is the gap already documented for `test_ck_names`.
2. **Stalled shard.** After the kill, the second `pr.communicate()` has no timeout. A leftover that holds the output pipe blocks it (ran: blocked until the child exited). The remaining mutants would then have no record. That is visible as "missing".

**Not a practical path:** programs run with `-I` ignore `PYTHONDONTWRITEBYTECODE`, so mutated bytecode can be written to `sep/runner/__pycache__`, which `git_dirty()` ignores. Python reuses it only if size and modification second both match (ran). Attempts that run suites take much longer than that.

**Not detected if it happened:** gitignored paths (`sep/runs/`, `*.pyc`, `build/`), HOME, `/tmp` outside TMPDIR, and the pre-H10 and app checkouts. I found no code that writes harmful state there, but nothing checks. Also, the listener swallows write errors, so a full disk could look like "no file" and count as a kill. That exposure exists today for every "no ck-failures.json" check.

**Smallest fixes, in `h12_ci.py`:**
- **Detector:** run the unmutated suites once more at the end of each shard. If red, that shard's kills do not count. Old baselines took 6 to 9 minutes without `test_h12_limits` (ran), so expect more now.
- **Processes:** after each suite, kill leftovers identified by that suite's unique TMPDIR in their environment or working folder, and give the second `communicate()` a timeout that returns HANG. Programs started with a cleaned environment may not carry TMPDIR, so test this.
- **Optional:** delete `sep/**/__pycache__` after restoring, and return INVALID_INFRA when free disk space is low.
- **Do not use `git clean -x`:** in the owner's own checkout it would delete the ignored `android/`, `jdk/` and `gradle/` folders.

As the owner says, any poisoning found should be treated as a test-isolation bug, not a reason to change a verdict.

## Conditions for A

**Required before the run:**
1. The owner's dated ruling in spec section 8, for example: "In OD7.5 'setup failure' means a fault of the environment. A named check that fails because the mutant broke the case's own setup counts as a kill and is listed separately for the auditor. If the cause cannot be told, it is unclear."
2. The mark, the `setup_only` list and the stage-2 change above, with synthetic cases for the seven messages and for an o1 control that timed out.

**Recommended before the run, not a condition of A:** the closing baseline, the leftover-process kill and the bounded `communicate()`.

**Effect on the owner's choice:** caveat 1 confirms A but shows it needs a ruling, because OD7.5 as written says otherwise. Caveat 2 does not affect the choice: its fixes are needed equally under A, B or C.


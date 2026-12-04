# Mutation round 4: tooling drafts

## Layout (mirrors the checkout)
- scripts/ci/mutation/sb14_mutants.py, sb15_mutants.py, sb16_mutants.py: copied unchanged (sha256 equal to the originals).
- scripts/ci/mutation/sb17_mutants_norm.py: 62 mutants as (id, part, description, [(file_key, old, new)]); keys H, S, R.
  Part A = m01..m34 (H), part B = P06, D04, F02 (from sb14) + M19 (written out as an (old, new) pair), part C = S01..S12, R01..R12.
  It loads three mutant files; sb13_mutate.py is not copied.
- scripts/ci/mutation/sb17_ci.py: driver (stdlib only). Modes: list, plan n, check, baseline, shard i n [--dry], summarize [dir].
- scripts/ci/mutation/FROZEN.txt: every hash and blob id is the literal FILL_ME_IN (the check fails until the coordinator fills them).
- .github/workflows/mutation-round4.yml: verify -> baseline (twice) -> 10 shards -> summary.

## How it works
- One attempt = apply the edits of a mutant to its target file(s), build, restore the files, check sha256 of all three files, check
  `git status --short` (results directory excluded) is empty. A non-empty status stops that shard after writing the record.
- Part A and C: targeted classes first; if they pass, the full suite. Part B: full suite only.
- Hang group m15, m17, m18, m27 runs last in a shard, in that order. Its targeted run has a 900 s limit (min of CK_BUILD_TIMEOUT and 900);
  its full re-run uses the normal CK_BUILD_TIMEOUT. Flaky ids m08, m09, m10 run twice (records run 1 and run 2).
- Group of a kill: 1 if a NEW test (TearDownKeyStateTest, PendingAdoptionLeakProbeTest, GapTestOneThenProbeSuite,
  PendingAdoptionFlagSurvivesProviderResetTest) is among the failing tests, else 2 if the targeted run killed it, else 3 (full suite only);
  4 = survived the full suite. Part B has no targeted run: group 2 does not exist there (always empty, stated in the summary).
- Outside the groups: timeout (a build hit its limit; its full re-run, if any, is shown), flaky_unresolved (outcome kinds differ between the
  two runs, e.g. killed in only one). `summarize` prints and asserts per part
  `group1 + group2 + group3 + group4 + timeout + flaky_unresolved = mutants of the part`. Invalid builds and missing/incomplete results
  would be added as a visible extra term so that the assertion still holds and nothing is hidden.
- "failed in teardown" is a label on a kill whose failure message or stack contains `tearDownKeyState`; the mutant stays in its group.
- summary.json lists, per mutant, id, group, label, all killing tests (not truncated), the new tests among them, and whether the full suite was re-run.

## Tested
- `list` (34 A, 4 B, 24 C), `plan 10` (6 to 7 mutants per shard, 81 to 94 estimated minutes).
- `check` with CK_ROOT=/home/vboxuser/CipherKey1-sb-tests8: 62 of 62 anchors match once and change their file. An earlier run on sb-mutcheck failed
  for m01, m02, m04 because another process had m01 applied at that moment (coordinator's note).
- `shard 0/1/9 of 10 --dry`: all anchors apply.
- `summarize` on synthetic results (synthetic/make_synth.py writes them; all 62 mutants): new-test kill, other-targeted kill, full-suite-only kill,
  survivor, failed-in-teardown kill, two timeouts (one with a full re-run), a flaky mutant killed in one of two runs, a flaky id killed in both runs,
  a flaky id that survived twice, and part B kills in groups 1 and 3. Equations held: A 1+3+1+26+2+1=34, B 1+0+1+2+0+0=4, C 0+0+0+24+0+0=24.
- `git_dirty()` exclude-pathspec in a scratch repo: shows untracked files outside the results directory, empty when only results exist.
- The verify loop logic of the workflow on a scratch FROZEN-style file; the workflow file parses as YAML.

## Not tested
- Any gradle build: baseline, shard (non-dry), the timeout kill, the restore-after-build path, XML parsing of real results.
- Whether the test class names exist and whether `--tests com.example.GapTestOneThenProbeSuite` matches. The baseline job will show it.
- Real `classname` values of the custom-runner holder: NEW-test matching is a substring match on the last component of the class name.
- The workflow on GitHub.

## Risks
- Timing-sensitive concurrency tests on shared runners can fail without a real kill; the round-3 timing rerun is not carried over. Only
  m08, m09, m10 get two runs, so other kills by KeyInspectionConcurrencyTest and similar classes could be timing noise.
- A hang group targeted run that passes within 900 s falls through to a full re-run; a targeted timeout gets no full re-run.
- Part B uses the full suite directly, so it cannot tell group 2 from group 3.
- Gradle output of every build is kept in logs/ inside each shard artifact (sizeable).

## Changes after review (round 2 of the drafts)
- A build is PASSED only with exit code 0, the test task executed and XML present. A non-zero exit without a failed testcase, or a failed
  or unrunnable build whose log contains one of `Could not download`, `Could not resolve`, `HTTP 429`, `OutOfMemoryError`,
  `UnknownHostException`, `Connection reset`, is INVALID_INFRA and is re-run once; if it stays invalid the mutant is `invalid`
  (outside the four groups, listed by id, a term in the equation). Re-runs are listed in the summary.
- Baseline asserts every class of the targeted list appears as a testcase classname (GapTestOneThenProbeSuite is exempt: as a holder it reports
  the testcases of the classes it runs), runs one extra build with only GapTestOneThenProbeSuite and asserts it produced exactly one
  PendingAdoptionLeakProbeTest test and the one KeyInspectionGapTest test `same process - discard keeps the key ...`. Durations are stored in
  baseline.json; a targeted build over 600 s prints a WARNING.
- Hang group targeted limit is 900 s; the full re-run and everything else use CK_BUILD_TIMEOUT.
- An anchor error in a shard writes an `invalid` record with the message and the shard continues. The verify job runs `check`.
- FROZEN.txt also freezes `app/src`, `gradle` (tree ids) and app/build.gradle.kts, build.gradle.kts, settings.gradle.kts (all exist in the tests8 tree).
- `summarize <results-dir> [--out dir]` can write into a different directory.

## Known limitations
- A kill of the Gap test inside the suite is reported under KeyInspectionGapTest (group 2) and cannot be told from a normal-run kill.
- Part B cannot separate groups 2 and 3 (no targeted run).
- Only m08, m09 and m10 run twice; other kills by timing-sensitive classes cannot be checked for flakiness.
- The `failed in teardown` label is approximate (stack mentions tearDownKeyState and not the test's own name).
- The check of the holder test names in the baseline assumes the XML test name equals the method name (a trailing `()` is ignored).

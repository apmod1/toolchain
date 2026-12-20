# Design B experiment plan (NOT RUN; kept for later)

**Status (2026-12-20):** owner decision for OD5: implement designs A and C now. Design B (a heuristic from the XML and exit status, no JSON) is
DEFERRED. This file keeps the experiment plan, so that it can be run if B is ever wanted. Nothing in this file has been run.
Source: a read-only Opus plan agent (high effort), launched by the coordinator on 2026-12-20; the text below is the agent's plan, condensed.
File:line references are the agent's and were NOT re-checked by the coordinator.

## Why B is deferred

- A (runner prints one fixed sentence when the listener flag `no_records_for_failed_task` is set, `failed == 0` and the build failed) and
  C (listener adds an enum `task_stop`) cover what the listener sees.
- The coordinator's probe `experiments/c-verify/` (real Gradle 9.3.1 offline, probe init script) showed that a SIGKILL of the TEST WORKER still
  gives an XML with `skipped=1` and a fired root `afterSuite` (failure "finished with non-zero exit value 137"). So a kill of the worker is
  covered by A and C. What A and C do not cover is the Gradle build process itself being killed (OOM killer, cgroup, a whole-run timeout kill).
  Not tested; the agent infers that no XML exists then, so B could not fire either.
- The agent's main finding: B may add nothing over A. The experiment below settles that first.

## Rules measured on the same runs (fixed before the first run)

| Rule | Fires when |
|---|---|
| A | `flags["no_records"]` (ck_run.py:445), `failed == 0`, build not OK |
| B | build not OK (no "BUILD SUCCESSFUL" or rc != 0, ck_run.py:796), status from `filter_results` (not `UNREADABLE_RESULTS`), `failed == 0`, `skipped >= 1` (any testcase with a `<skipped>` child, :572-573), and no error-level compile diagnostics in the raw log (`DIAG_RE` :49, level "e"; warnings never block) |
| Bf | B and not A (what B adds) |
| B' | B, at least one TEST-*.xml present, and `load_structured` returns "no file" (:432) |
| Bn | B' and no "* What went wrong:" block in the log (inferred: a kill from outside stops Gradle before it prints one) |

B applies only for role ck-test and a non-compile command (:790). rc 124 (runner timeout) copies no results, so B cannot fire there (a
pre-labelled false negative, argued from the code). `DIAG_RE` matches Kotlin-format lines only: compile cells need Kotlin or a fixture.

## Harness

One module `app`, one Test task; production flags (sb_build.sh:21: no `--continue`, `--no-daemon`, `--console=plain`, `--no-build-cache`,
`--offline`, plus `-I` with the listener; note the c-narrowing driver uses `--continue`, production does not). Evaluate only that task's results
dir, copied through `handoff.copy_results` with `json_newer_than` (:124); first check that the JSON survives that copy. Load the runner as the
c-narrowing driver does, with `SF_MIN_MTIME` set to the run start. Run one at a time (the killers find targets with `pgrep`).

## Ground truth (before any run)

`labels.json` (id, label, reach, mechanism), its sha256 printed before the first Gradle run. POS: at least one started test method was cut off
without a JUnit result. NEG: every started test ended as pass, fail or JUnit skip. AMBIG: reported, kept out of the rates. Every run also gets a
manipulation check that does not use the rule (the killer's log, a marker file written before the kill, the failing task's own message). A
failed check makes the run INVALID: rerun once, never relabel. A changed rule is a NEW rule, measured on a fresh set.

## Matrix (about 70 runs)

- **POS, 12 constructions (about 20 runs):** `System.exit`; `Runtime.halt`; SIGSEGV via Unsafe; `-XX:+CrashOnOutOfMemoryError` with a tiny heap;
  a spin stopped by a 20 s project timeout; a watcher `kill -9` of the worker at 3 timings; a test that kills its own JVM; a kill mid-class (5 tests,
  the third) and in the second of 3 classes; SIGKILL of the Gradle build process; SIGKILL of the whole process group (setsid); a cgroup memory kill
  (`systemd-run --user -p MemoryMax`, optional).
- **NEG-R (reachable by the agent, which writes only under `app/src/test/`, sb_ws.py:222), about 10 constructions, each with @Ignore and with
  Assume (about 20 runs):** a shutdown hook calling `halt(1)` after all tests; `@AfterClass System.exit(0)`; a class whose static init throws; a
  `@BeforeClass` failure (control: failed >= 1); a filter matching no test; a filter matching only an all-@Ignore class; a Kotlin compile error
  plus @Ignore; only a Kotlin warning plus a skip; huge stdout; a test resource that breaks the worker start (inferred).
- **NEG-S (needs build-file changes the agent cannot make), 12 constructions:** `doLast` throws on the Test task; `finalizedBy` a failing task; a
  failing `dependsOn`; an unresolvable dependency; a configuration error; a bad CLI flag; a second Test task fails but its XML is not collected;
  bad jvmArgs; a missing javaagent jar (redirect-build.init.gradle:27); an O3 `doFirst` throw (:28-31); `--continue` with a lint task after the
  test; multi-module (sb_build.sh:25 collects no other module's XML).
- **AMBIG:** a daemon thread calls exit after its test returned.
- **Controls:** plain pass, pass with @Ignore, plain fail, compile error must NOT trigger. Positive controls: a fixture built from a copy of the
  testHalt XML with rc 1 and no BUILD SUCCESSFUL (no Gradle), and a real halt run.

## Metrics

Raw table first (one row per run: id, label, reach, rc, ok, run/failed/skipped, skip kinds, sf_why, flag, E, A/B/Bf/B'/Bn, check result). Then a
2x2 table per rule at construction level (a construction triggers if any of its runs does); FP rate on NEG and FN rate on POS with Wilson 95
percent intervals, separately for R and S; a per-clause ablation. Repeated runs add no n (deterministic). With 0 hits the Wilson upper bound is
about 3.84/(n+3.84): 20 reachable constructions give about 16 percent; 10 percent needs about 35.

## Recommended threshold (the agent's; the owner's call)

Any false positive in a reachable (R) construction rules out a hard "DID NOT FINISH" wording. A soft wording ("may not have finished") is
acceptable if R has 0 false positives and S false positives come only from build files. Ship B only if Bf fires in at least one POS
construction where A is silent.

## Limits

The agent's real tests are hidden, so the matrix is a lower bound (only the mechanisms we thought of; no real-world frequency). Android,
Robolectric, the Landlock launcher and the sandbox wrapper's kill are not reproduced.

## Cost and order

About 70 runs at 45 s plus kill and timeout waits: roughly 75 to 90 minutes, one at a time. Scratchpad is tmpfs (2.7 GB free); shared
GRADLE_USER_HOME about 200 to 400 MB (estimate); keep only log, XML and JSON per run; peak under 600 MB. Order: fixture, controls, the two
critical POS cells (worker kill mid-class, build-process kill), NEG-R, NEG-S, the rest.

**Recommended first six (the cheap decisive subset, about 10 minutes):** (1) the testHalt XML fixture as positive control; (2) pass with
@Ignore (rc 0); (3) real halt; (4) watcher `kill -9` of the worker mid-class; (5) SIGKILL of the Gradle build process; (6) shutdown-hook
`halt(1)` after all tests, with @Ignore. Cells 4 and 5 decide whether B can fire where A cannot.

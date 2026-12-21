# C verification probe (2026-12-20)

Not part of the product. Real Gradle 9.3.1 offline (`/opt/cktools/gradle/gradle-9.3.1`, JDK 21), real JUnit 4.13.2, invented class names, scratch
project (in the session scratchpad; this folder holds the probe, driver, tests and the raw output `out.txt`). `probe.init.gradle` is a PROBE, not
the shipped listener: it logs what `afterSuite` (root), `gradle.taskGraph.afterTask` and a `TaskExecutionListener` see. Run once per scenario.

| Scenario | rc | XML | root afterSuite | taskGraph.afterTask cause chain |
|---|---|---|---|---|
| plain failure | 1 | failures=1 | fires, failed=1, no `r.failures` | `TaskExecutionException` <- `MarkedVerificationException: There were failing tests` |
| `System.exit(3)` | 1 | skipped=1, failures=0 | fires, failed=0, started=1 finished=1 | `TaskExecutionException` <- `TestWorkerFailureException` <- `ProcessExecutionException: ... finished with non-zero exit value 3` |
| `Runtime.halt(4)` | 1 | skipped=1 | fires | same, value 4 |
| test sends `kill -9` to its own JVM | 1 | skipped=1 | fires | same, value 137 (message says SIGKILL) |
| spin, `-Dck.t=25` timeout | 1 | skipped=1 | fires, `r.failures` "Could not stop all services." | `TaskExecutionException` <- `GradleException: Timeout has been exceeded` |

Findings: `gradle.taskGraph.afterTask` and `TaskExecutionListener` both register in 9.3.1 and see `state.failure`; the chains separate a worker-process
failure (exit code 137 means SIGKILL), a timeout (message `Timeout has been exceeded`) and a failing test. `beforeTest` and `afterTest` both fired
in every killed case (started=1 finished=1), so counting unfinished tests (design E) would show nothing. A SIGKILL of the TEST WORKER still
gives an XML and a fired root `afterSuite`.

## Probe 2 (2026-12-20, later): hook registered inside `configureEach`, and "failed tests, then the JVM died" (`probe2/`)

`probe2.init.gradle` registers `gradle.taskGraph.afterTask` INSIDE `tasks.withType(Test).configureEach` (acting only when `task.is(testTask)`), as the real listener would, and counts failed `afterTest` events. Drivers `drive2.py` to `drive4.py`, tests in the same folder; raw outputs `out2.txt` to `out5.txt`.

- **Registration inside `configureEach` works** (all four runs: "registered inside configureEach OK"); the hook saw the same cause chain as in probe 1 (`TestWorkerFailureException` -> `ProcessExecutionException ... non-zero exit value N`).
- **ORDER (all runs, and all five of probe 1): the root `afterSuite` fires BEFORE `afterTask`** (`suiteSeenBefore=true`). The shipped listener writes `ck-failures.json` in `afterSuite`, so a value known only in `afterTask` is too late for that write: the file must be rewritten from memory in `afterTask` (see spec section 11).
- **Failed tests before the JVM died (run 5, `out5.txt`): REACHABLE.** A class `FailClass` that fails, then (in the same JUnit suite) `ExitClass` that sleeps 5 s and calls `System.exit(6)`: `afterSuite` saw `failedRecords=1`, the XML shows the failure (`FailClass`: failures=1) and `ExitClass` as skipped=1, and `afterTask` saw the exit chain (value 6). With records present, `no_records_for_failed_task` is NOT set, so design A alone would print nothing here.
- **BUT (runs 2 to 4, `out2.txt` to `out4.txt`): failures can be LOST when the JVM dies quickly.** With the exit immediately after the failing test (same class; or a failing class followed at once by an exiting one), `failedRecords=0` and the XML shows the failing test as SKIPPED (not failed): Gradle did not report the earlier result. Cause not established (inferred: result events not flushed when the worker dies); the 5 s gap in run 5 made the difference between the two outcomes. Consequence: the report can show `failed 0, skipped N` for a run in which a test really failed before the exit; the sentence for a JVM death is therefore needed whether or not records exist.
- One run was recorded as invalid (run 3, `out3.txt`): the note said `ExitTest` ran before `AFailFirstTest`, so the failing test never ran. **Corrected 2026-12-21:** the archived `out3.txt` does not show that (there is no execution-order line and no `ExitTest` XML). It has the same form as runs 2 and 4: `failedRecords=0`, `TEST-demo.AFailFirstTest.xml` with `tests="1" skipped="1" failures="0"`, a testcase time of 0.39 s, and the build ended with exit value 3. It may be a third lost-failure case; the run was not repeated. **Archive gaps:** there is no `drive5.py` for `out5.txt`; `ExitClass.java` here is run 5's version (with `Thread.sleep(5000)`), so run 4 cannot be reproduced from this folder; `drive2.py` to `drive4.py` read the test sources from a `tests/` folder, but the sources of this probe are kept flat in `probe2/`.

NOT tested: the shipped listener; the configuration cache (the shipped listener does nothing under it); the O3 launcher; a kill of the Gradle
build process itself; the early `return` at init.gradle:44-46 (it also skips the default timeout; not tested); classification stability across
Gradle versions (the timeout class is identified by its message text, the process failure by an internal class name).

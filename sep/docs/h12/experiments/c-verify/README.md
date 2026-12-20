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

NOT tested: the shipped listener; the configuration cache (the shipped listener does nothing under it); the O3 launcher; a kill of the Gradle
build process itself; the early `return` at init.gradle:44-46 (it also skips the default timeout; not tested); classification stability across
Gradle versions (the timeout class is identified by its message text, the process failure by an internal class name).

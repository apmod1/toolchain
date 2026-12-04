# Round 4 mutation results

Parts reported: A. Groups 1 to 4 are always reported together. Timeouts, flaky mutants, invalid builds and missing results are counted separately and are in none of the four groups.

The label `failed in teardown` is approximate: it is set when the failure text mentions tearDownKeyState and does not contain the failing test's own name.

## Part A: helper mutants (ConcurrencyTestKit.kt)

group1 + group2 + group3 + group4 + timeout + flaky_unresolved = mutants of the part: **25 + 0 + 0 + 9 + 0 + 0 = 34**

| group | count | ids |
|---|---|---|
| 1 killed by at least one NEW test | 25 | m01 m02 m03 m04 m05 m06 m09 m10 m12 m13 m14 m15 m16 m17 m18 m20 m22 m23 m24 m25 m27 m28 m29 m30 m31 |
| 2 killed only by other targeted classes | 0 |  |
| 3 killed only by the full suite | 0 |  |
| 4 survived the full suite | 9 | m07 m08 m11 m19 m21 m26 m32 m33 m34 |
| timeout (killed by timeout; counted outside the groups) | 0 |  |
| flaky_unresolved (kill in only one of two runs) | 0 |  |
| label only, already in a group: kill failed in teardown | 1 | m03 |
| invalid (build or infrastructure problem, or anchor error; counted outside the groups) | 0 |  |
| incomplete or missing | 0 |  |

| id | group | label | re-run on full suite | killing tests (all) | change |
|---|---|---|---|---|---|
| m01 | 1 | - | no | TearDownKeyStateGuaranteesTest > G1 - the helper opens every gate it is given and both workers parked on them have finished when it returns; TearDownKeyStateGuaranteesTest > G3 - a worker released by a gate that needs 200 ms to finish is waited for and the helper does not throw | gates are never opened |
| m02 | 1 | - | no | TearDownKeyStateGuaranteesTest > G1 - the helper opens every gate it is given and both workers parked on them have finished when it returns | only the first gate is opened |
| m03 | 1 | failed in teardown | no | KeyFailureReportingTest > deleteRateLimitBucketKeys with a failing first delete still deletes the other key and reports the failure; KeyFailureReportingTest > retireOlderRateLimitKeys reports a failed delete of an older generation and still removes the other older ones; ProtectionStatusCommitFailureTest > a removal that fails does not mask the commit failure and leaves the key in the KeyStore unrecorded and without the unadopted marker - no preferences view; TearDownKeyStateTest > an exception from the openOthers step is rethrown and the provider is reinstalled | openOthers() is never called |
| m04 | 1 | - | no | TearDownKeyStateGuaranteesTest > G1 - the helper opens every gate it is given and both workers parked on them have finished when it returns; TearDownKeyStateGuaranteesTest > G3 - a worker released by a gate that needs 200 ms to finish is waited for and the helper does not throw | gates and openOthers run only after the join (too late, gates stay closed while joining) |
| m05 | 1 | - | no | TearDownKeyStateGuaranteesTest > G2 - the helper interrupts every worker, so two workers in interruptible waits are both interrupted and finished; TearDownKeyStateGuaranteesTest > G3 - a worker released by an interrupt that needs 200 ms to finish is waited for and the helper does not throw | workers are never interrupted |
| m06 | 1 | - | no | TearDownKeyStateGuaranteesTest > G2 - the helper interrupts every worker, so two workers in interruptible waits are both interrupted and finished | only the first worker is interrupted |
| m07 | 4 | - | yes | - | interrupt uses thread.interrupt() unconditionally (candidate equivalent) |
| m08 | 4 | - | yes | - | interrupt and join merged into one loop (each worker interrupted then joined before the next is interrupted) |
| m09 | 1 | - | no | TearDownKeyStateGuaranteesTest > G1 - the helper opens every gate it is given and both workers parked on them have finished when it returns; TearDownKeyStateGuaranteesTest > G2 - the helper interrupts every worker, so two workers in interruptible waits are both interrupted and finished; TearDownKeyStateGuaranteesTest > G3 - a worker released by a gate that needs 200 ms to finish is waited for and the helper does not throw; TearDownKeyStateGuaranteesTest > G3 - a worker released by an interrupt that needs 200 ms to finish is waited for and the helper does not throw | workers are never joined |
| m10 | 1 | - | no | TearDownKeyStateGuaranteesTest > G1 - the helper opens every gate it is given and both workers parked on them have finished when it returns; TearDownKeyStateGuaranteesTest > G3 - a worker released by a gate that needs 200 ms to finish is waited for and the helper does not throw; TearDownKeyStateGuaranteesTest > G3 - a worker released by an interrupt that needs 200 ms to finish is waited for and the helper does not throw | JOIN_MILLIS bound shortened to 1 ms |
| m11 | 4 | - | yes | - | join uses Worker.join (which re-interrupts) instead of Thread.join (candidate near-equivalent) |
| m12 | 1 | - | no | TearDownKeyStateGuaranteesTest > G5 - a worker blocked inside a wrapping-key generation makes the helper throw an AssertionError naming it and not hang; TearDownKeyStateTest > a worker blocked on a held monitor makes the helper throw an AssertionError naming it and the provider is reinstalled | a single worker still alive is tolerated (threshold > 1) |
| m13 | 1 | - | no | TearDownKeyStateGuaranteesTest > G4 - a worker that was never started does not make the helper throw | alive test uses !finished instead of isAlive |
| m14 | 1 | - | no | TearDownKeyStateGuaranteesTest > G5 - a worker blocked inside a wrapping-key generation makes the helper throw an AssertionError naming it and not hang; TearDownKeyStateTest > a worker blocked on a held monitor makes the helper throw an AssertionError naming it and the provider is reinstalled | failure message no longer names the worker |
| m15 | 1 | - | no | TearDownKeyStateGuaranteesTest > G5 - a worker blocked inside a wrapping-key generation makes the helper throw an AssertionError naming it and not hang | alive worker is only recorded as the failure, the delete still runs |
| m16 | 1 | - | no | PendingAdoptionFlagSurvivesProviderResetTest > a failed adoption commit followed by tearDownKeyState leaves the next seal under a planted adopted key without a commit; PendingAdoptionLeakProbeTest > a seal under a planted key with adopted status preferences makes no commit; TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled | wrapping key delete is dropped |
| m17 | 1 | - | no | TearDownKeyStateGuaranteesTest > G5 - a worker blocked inside a wrapping-key generation makes the helper throw an AssertionError naming it and not hang | delete runs before the workers are interrupted and joined |
| m18 | 1 | - | no | TearDownKeyStateGuaranteesTest > G5 - a worker blocked inside a wrapping-key generation makes the helper throw an AssertionError naming it and not hang | delete runs before the alive check |
| m19 | 4 | - | yes | - | reinstall moved out of finally, after the try (candidate equivalent: inner catch takes every Throwable) |
| m20 | 1 | - | no | TearDownKeyStateTest > a worker blocked on a held monitor makes the helper throw an AssertionError naming it and the provider is reinstalled | reinstall moved out of finally AND inner catch narrowed to Exception (reinstall skipped when an Error is thrown) |
| m21 | 4 | - | yes | - | inner catch narrowed to Exception, finally kept (candidate equivalent) |
| m22 | 1 | - | no | TearDownKeyStateGuaranteesTest > G5 - a worker blocked inside a wrapping-key generation makes the helper throw an AssertionError naming it and not hang; TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled; TearDownKeyStateTest > a worker blocked on a held monitor makes the helper throw an AssertionError naming it and the provider is reinstalled; TearDownKeyStateTest > an exception from the openOthers step is rethrown and the provider is reinstalled | earlier failure is never rethrown |
| m23 | 1 | - | no | TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled; TearDownKeyStateTest > a worker blocked on a held monitor makes the helper throw an AssertionError naming it and the provider is reinstalled; TearDownKeyStateTest > an exception from the openOthers step is rethrown and the provider is reinstalled | failure is rethrown inside finally BEFORE the reinstall |
| m24 | 1 | - | no | TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled; TearDownKeyStateTest > a worker blocked on a held monitor makes the helper throw an AssertionError naming it and the provider is reinstalled; TearDownKeyStateTest > an exception from the openOthers step is rethrown and the provider is reinstalled | reinstall is skipped when a failure was recorded |
| m25 | 1 | - | no | TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled | a failure of the delete call itself is swallowed (try/catch around only that call) |
| m26 | 4 | - | yes | - | delete failure caught separately and recorded into failure (candidate equivalent) |
| m27 | 1 | - | no | TearDownKeyStateGuaranteesTest > G5 - a worker blocked inside a wrapping-key generation makes the helper throw an AssertionError naming it and not hang; TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled | delete moved out of the guarded block to after the finally (runs after the reinstall, runs even when a worker is alive, its failure is thrown directly) |
| m28 | 1 | - | no | TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled | reinstall moved to the very start (finally left empty) |
| m29 | 1 | - | no | TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled; TearDownKeyStateTest > an exception from the openOthers step is rethrown and the provider is reinstalled | reinstall moved to just before the join (finally left empty) |
| m30 | 1 | - | no | TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled; TearDownKeyStateTest > a worker blocked on a held monitor makes the helper throw an AssertionError naming it and the provider is reinstalled; TearDownKeyStateTest > an exception from the openOthers step is rethrown and the provider is reinstalled | reinstall moved to just before the delete (finally left empty; skipped when an earlier step throws) |
| m31 | 1 | - | no | TearDownKeyStateGuaranteesTest > G6 - a failure of the teardown's own key deletion is rethrown and the provider is reinstalled | extra reinstall before the delete, finally reinstall kept |
| m32 | 4 | - | yes | - | delete called with a non-empty first set |
| m33 | 4 | - | yes | - | delete called with a non-empty second set |
| m34 | 4 | - | yes | - | delete called with the same non-empty set in both positions |

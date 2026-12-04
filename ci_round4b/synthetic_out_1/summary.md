# Round 4 mutation results

Parts reported: A. Groups 1 to 4 are always reported together. Timeouts, flaky mutants, invalid builds and missing results are counted separately and are in none of the four groups.

The label `failed in teardown` is approximate: it is set when the failure text mentions tearDownKeyState and does not contain the failing test's own name.

## Part A: helper mutants (ConcurrencyTestKit.kt)

group1 + group2 + group3 + group4 + timeout + flaky_unresolved = mutants of the part: **1 + 3 + 1 + 25 + 2 + 1 + 1 invalid = 34**

| group | count | ids |
|---|---|---|
| 1 killed by at least one NEW test | 1 | m01 |
| 2 killed only by other targeted classes | 3 | m02 m05 m09 |
| 3 killed only by the full suite | 1 | m03 |
| 4 survived the full suite | 25 | m04 m07 m10 m11 m12 m13 m14 m16 m18 m19 m20 m21 m22 m23 m24 m25 m26 m27 m28 m29 m30 m31 m32 m33 m34 |
| timeout (killed by timeout; counted outside the groups) | 2 | m15 m17 |
| flaky_unresolved (kill in only one of two runs) | 1 | m08 |
| label only, already in a group: kill failed in teardown | 1 | m05 |
| invalid (build or infrastructure problem, or anchor error; counted outside the groups) | 1 | m06 |
| incomplete or missing | 0 |  |

Mutants whose build was re-run after an infrastructure failure (count of re-runs): m06 1

Full-suite re-runs of timeout mutants (status per run, empty = none): m15 [None]; m17 ['FAILED']

| id | group | label | re-run on full suite | killing tests (all) | change |
|---|---|---|---|---|---|
| m01 | 1 | - | no | KeyLockScopeTest > x; TearDownKeyStateTest > gates open | gates are never opened |
| m02 | 2 | - | no | KeyLockScopeTest > x | only the first gate is opened |
| m03 | 3 | - | yes | SomeOtherSuite > y | openOthers() is never called |
| m04 | 4 | - | yes | - | gates and openOthers run only after the join (too late, gates stay closed while joining) |
| m05 | 2 | failed in teardown | no | KeyInspectionGapTest > z | workers are never interrupted |
| m06 | - | invalid | no | - | only the first worker is interrupted |
| m07 | 4 | - | yes | - | interrupt uses thread.interrupt() unconditionally (candidate equivalent) |
| m08 | - | flaky_unresolved | yes | - | interrupt and join merged into one loop (each worker interrupted then joined before the next is interrupted) |
| m09 | 2 | - | no | KeyLockScopeTest > x; KeyOutputGapTest > q | workers are never joined |
| m10 | 4 | - | yes | - | JOIN_MILLIS bound shortened to 1 ms |
| m11 | 4 | - | yes | - | join uses Worker.join (which re-interrupts) instead of Thread.join (candidate near-equivalent) |
| m12 | 4 | - | yes | - | a single worker still alive is tolerated (threshold > 1) |
| m13 | 4 | - | yes | - | alive test uses !finished instead of isAlive |
| m14 | 4 | - | yes | - | failure message no longer names the worker |
| m15 | - | timeout | no | - | alive worker is only recorded as the failure, the delete still runs |
| m16 | 4 | - | yes | - | wrapping key delete is dropped |
| m17 | - | timeout | yes | - | delete runs before the workers are interrupted and joined |
| m18 | 4 | - | yes | - | delete runs before the alive check |
| m19 | 4 | - | yes | - | reinstall moved out of finally, after the try (candidate equivalent: inner catch takes every Throwable) |
| m20 | 4 | - | yes | - | reinstall moved out of finally AND inner catch narrowed to Exception (reinstall skipped when an Error is thrown) |
| m21 | 4 | - | yes | - | inner catch narrowed to Exception, finally kept (candidate equivalent) |
| m22 | 4 | - | yes | - | earlier failure is never rethrown |
| m23 | 4 | - | yes | - | failure is rethrown inside finally BEFORE the reinstall |
| m24 | 4 | - | yes | - | reinstall is skipped when a failure was recorded |
| m25 | 4 | - | yes | - | a failure of the delete call itself is swallowed (try/catch around only that call) |
| m26 | 4 | - | yes | - | delete failure caught separately and recorded into failure (candidate equivalent) |
| m27 | 4 | - | yes | - | delete moved out of the guarded block to after the finally (runs after the reinstall, runs even when a worker is alive, its failure is thrown directly) |
| m28 | 4 | - | yes | - | reinstall moved to the very start (finally left empty) |
| m29 | 4 | - | yes | - | reinstall moved to just before the join (finally left empty) |
| m30 | 4 | - | yes | - | reinstall moved to just before the delete (finally left empty; skipped when an earlier step throws) |
| m31 | 4 | - | yes | - | extra reinstall before the delete, finally reinstall kept |
| m32 | 4 | - | yes | - | delete called with a non-empty first set |
| m33 | 4 | - | yes | - | delete called with a non-empty second set |
| m34 | 4 | - | yes | - | delete called with the same non-empty set in both positions |

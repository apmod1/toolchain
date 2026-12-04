# Round 4 mutation results

Parts reported: ABC. Groups 1 to 4 are always reported together. Timeouts, flaky mutants, invalid builds and missing results are counted separately and are in none of the four groups.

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

## Part B: StrongBoxKeyStoreManager.kt, full suite directly

group1 + group2 + group3 + group4 + timeout + flaky_unresolved = mutants of the part: **1 + 0 + 1 + 2 + 0 + 0 = 4**

| group | count | ids |
|---|---|---|
| 1 killed by at least one NEW test | 1 | P06_pending_kept_for_new_key |
| 2 (does not exist in part B: there is no targeted run) | n/a | - |
| 3 killed only by the full suite | 1 | D04_discard_pending_kept |
| 4 survived the full suite | 2 | F02_generation_failure_sets_pending M19 |
| timeout (killed by timeout; counted outside the groups) | 0 |  |
| flaky_unresolved (kill in only one of two runs) | 0 |  |
| label only, already in a group: kill failed in teardown | 0 |  |
| invalid (build or infrastructure problem, or anchor error; counted outside the groups) | 0 |  |
| incomplete or missing | 0 |  |

| id | group | label | re-run on full suite | killing tests (all) | change |
|---|---|---|---|---|---|
| P06_pending_kept_for_new_key | 1 | - | full suite only | PendingAdoptionLeakProbeTest > p | a newly generated wrapping key no longer resets the pending adoption flag |
| D04_discard_pending_kept | 3 | - | full suite only | OtherTest > p | discard does not reset the pending adoption flag |
| F02_generation_failure_sets_pending | 4 | - | full suite only | - | a total generation failure sets the pending adoption flag |
| M19 | 4 | - | full suite only | - | deleteKeysExcept does not clear pendingAdoption |

## Part C: sealer and repository mutants

group1 + group2 + group3 + group4 + timeout + flaky_unresolved = mutants of the part: **0 + 0 + 0 + 23 + 0 + 0 + 1 invalid = 24**

| group | count | ids |
|---|---|---|
| 1 killed by at least one NEW test | 0 |  |
| 2 killed only by other targeted classes | 0 |  |
| 3 killed only by the full suite | 0 |  |
| 4 survived the full suite | 23 | S02_level_getter_prepares S03_unlocked_getter_prepares S04_warning_getter_prepares S05_absent_reads_unverifiable S06_inspect_deletes_legacy S07_inspect_adopts S08_inspect_discards_unadopted S09_wipe_keeps_wrapping_key S10_wipe_recreates_key S11_no_absent_guard_in_status S12_discard_ignores_marker R01_status_prepares_key R02_status_prepares_when_unconfigured R03_configured_requires_key R04_level_unknown_when_unconfigured R05_wipe_skips_key_deletion R06_wipe_prepares_key_after R07_wipe_deletes_keys_first R08_init_warms_key R09_init_sweeps_keys_on_empty_store R10_public_level_prepares R11_creation_discards_checked_key R12_status_drops_stale_key_when_unconfigured |
| timeout (killed by timeout; counted outside the groups) | 0 |  |
| flaky_unresolved (kill in only one of two runs) | 0 |  |
| label only, already in a group: kill failed in teardown | 0 |  |
| invalid (build or infrastructure problem, or anchor error; counted outside the groups) | 1 | S01_inspect_creates_key |
| incomplete or missing | 0 |  |

Mutants whose build was re-run after an infrastructure failure (count of re-runs): S01_inspect_creates_key 1

| id | group | label | re-run on full suite | killing tests (all) | change |
|---|---|---|---|---|---|
| S01_inspect_creates_key | - | invalid | no | - | inspectWrappingKey reads the key with getOrCreateKeyLocked(): every getter creates an absent key |
| S02_level_getter_prepares | 4 | - | yes | - | getHardwareBackingLevel() calls prepareWrappingKey() (creates the key) |
| S03_unlocked_getter_prepares | 4 | - | yes | - | isUnlockedDeviceRequired() calls prepareWrappingKey() first |
| S04_warning_getter_prepares | 4 | - | yes | - | getKeyProtectionWarning() calls prepareWrappingKey() before inspecting |
| S05_absent_reads_unverifiable | 4 | - | yes | - | an absent key reports UNVERIFIABLE instead of UNKNOWN |
| S06_inspect_deletes_legacy | 4 | - | yes | - | inspectWrappingKey removes the legacy v1 key (as the creation path does) |
| S07_inspect_adopts | 4 | - | yes | - | inspectWrappingKey commits the adoption marker (a read writes the metadata preferences) |
| S08_inspect_discards_unadopted | 4 | - | yes | - | inspectWrappingKey discards an unadopted key first (read-time cleanup) |
| S09_wipe_keeps_wrapping_key | 4 | - | yes | - | deleteKeysExcept no longer collects KEY_ALIAS for deletion (only the legacy alias) |
| S10_wipe_recreates_key | 4 | - | yes | - | deleteKeysExcept generates a fresh wrapping key right after the old one is gone |
| S11_no_absent_guard_in_status | 4 | - | yes | - | readProtectionStatusLocked drops the absent-key guard: stale metadata or the fallback warning is reported for no key |
| S12_discard_ignores_marker | 4 | - | yes | - | discardUnadoptedWrappingKey no longer checks the unadopted marker (also deletes an adopted key) |
| R01_status_prepares_key | 4 | - | yes | - | the status snapshot obtains the level with prepareWrappingKey() (creates the key on every status read) |
| R02_status_prepares_when_unconfigured | 4 | - | yes | - | the status snapshot prepares the key only while the vault is not configured |
| R03_configured_requires_key | 4 | - | yes | - | isConfigured additionally requires the wrapping key to be present (level != UNKNOWN) |
| R04_level_unknown_when_unconfigured | 4 | - | yes | - | the status reports level UNKNOWN whenever the vault is not configured, without asking the sealer |
| R05_wipe_skips_key_deletion | 4 | - | yes | - | performUnconditionalClearLocked no longer calls deleteKeysExcept |
| R06_wipe_prepares_key_after | 4 | - | yes | - | performUnconditionalClearLocked calls prepareWrappingKey() right after deleteKeysExcept |
| R07_wipe_deletes_keys_first | 4 | - | yes | - | deleteKeysExcept is moved to run before the DataStore edit (wipe step order) |
| R08_init_warms_key | 4 | - | yes | - | the repository init block prepares the wrapping key at start-up (restart creates the key) |
| R09_init_sweeps_keys_on_empty_store | 4 | - | yes | - | at start-up, an empty DataStore triggers deleteKeysExcept(empty, empty) as an orphan sweep |
| R10_public_level_prepares | 4 | - | yes | - | the repository's public getHardwareBackingLevel() calls prepareWrappingKey() |
| R11_creation_discards_checked_key | 4 | - | yes | - | vault creation discards the just-checked key on every path, not only on refusal |
| R12_status_drops_stale_key_when_unconfigured | 4 | - | yes | - | the status snapshot of a not-configured vault deletes all keys (deleteKeysExcept(empty, empty)) as stale-key cleanup |

# Mutation results (worktree CipherKey1-sb-mut, driver ~/toolchain/sb13_mutate.py)
Runs: 12 classes (the 11 listed + StatusCommitFailureViewsTest), 135 tests each, via sb_build.sh --tests. All 23 runs VALID (no compile error, no "immutable workspace", no "No space left").
Baseline (unmutated, targeted classes): 135 run, 133 pass, 2 fail (known, excluded from kill decisions):
- KeyProtectionTruthfulnessTest :: a key that cannot be created is reported as unverifiable, not as software
- ProtectionStatusCommitFailureTest :: a failed commit leaves no unpersisted claim in memory

| id | change | killed by (first tests) | status | notes |
|---|---|---|---|---|
| M1a | getHardwareBackingLevel calls prepareWrappingKey when key absent | ReadOnlyKeyInspectionTest A1 (x2), A2 (x2), A4; KeyInspectionConcurrencyTest B4, B5 (no wrapping key) ; 10 total | KILLED | |
| M1b | isUnlockedDeviceRequired same | ReadOnly A1, A2, A4; Concurrency B4; 9 total | KILLED | |
| M1c | getKeyProtectionWarning same | ReadOnly A1, A2, A4, A5(restart); 8 total | KILLED | |
| M2 | inspectWrappingKey deletes legacy v1 key (all getters) | ReadOnly A4 (both: key absent, key present); 2 total | KILLED | |
| M3 | absent-key guard removed (stored metadata returned for absent key) | ReadOnly A1 x2, A2 x2, A5 restart; Concurrency B4; 8 total | KILLED | |
| M4 | wrapping monitor per instance | Concurrency B1, B2 x3, B3 (seal/discard); 5 total | KILLED | no T-twomanagers test failed |
| M5 | one shared monitor for wrapping and rate-limit | Concurrency B5 x3; 3 total | KILLED | |
| M6 | deleteKeysExcept takes rate-limit monitor before wrapping monitor | none | SURVIVED | see finding F1 |
| M7 | synchronized removed from inspectWrappingKey | Concurrency B2 x3; 3 total | KILLED | B4 did not catch it |
| M8 | synchronized removed from seal's lookup-and-adopt block | Concurrency B3 (discard between lookup and adoption commit); 1 total | KILLED | |
| M9 | pendingAdoption per instance | AdoptionAfterFailedCommitTest G1b; 1 total | KILLED | |
| M10 | pendingAdoption never set | Adoption G1, G1b, G3 (restart); 3 total | KILLED | |
| M11 | retry rule without metaPrefs.contains(marker) | Adoption T-stale-flag 1; 1 total | KILLED | T-stale-flag 2 did not fail |
| M12 | flag not cleared after successful adoption commit | none | SURVIVED | F2 |
| M13 | discard also acts when pendingAdoption is set | none | SURVIVED | F3 |
| M14 | fallback warning frozen on first read (per-instance field) | ReadOnly T-fallback; 1 total | KILLED | |
| M15 | recordTelemetry guard removed at last step of generateKeyForAlias | RateLimitLastStepGuardTest T-step4 (first of the two); 1 total | KILLED | only 1 of the 2 T-step4 tests fails |
| M16 | inspectWrappingKey outer catch returns UNKNOWN instead of UNVERIFIABLE | none | SURVIVED | F4 (no expected killer existed) |
| M17 | prepareWrappingKey returns UNKNOWN on failure | none among passing tests | SURVIVED | F5: only the known baseline-red test targets it |
| M18 | no level note for UNVERIFIABLE in the warning | KeyProtectionTruthfulnessTest x4, ReadOnly A3 (KeyInfo unreadable); 5 total | KILLED | |
| M19 | deleteKeysExcept does not clear pendingAdoption | none | SURVIVED | F6, probably equivalent |
| M20 | adoption commit result ignored | Adoption G1, G1b, G2, G3 x2, T-stale-flag 1, +1; 7 total | KILLED | |

Findings (survivors), labels: by-reading unless stated
- F1 (M6): no code path takes the wrapping monitor while holding the rate-limit monitor except the mutant itself, and nothing else takes wrapping then rate-limit, so no deadlock is reachable; the T-order tests assert only "never deadlocks", so they cannot see a violated documented lock order. The mutant's visible effect is that deleteKeysExcept holds the rate-limit monitor while waiting for the wrapping monitor, stalling rate-limit operations behind a wrapping-key generation. Not equivalent to the documented design; a test asserting a rate-limit op is not blocked while deleteKeysExcept waits for a parked wrapping generation would kill it.
- F2 (M12): the stale flag only causes an extra (harmless) adoption commit on every later seal while the marker entry exists; no test counts commits after a successful adoption. A test: fail adoption, succeed adoption, seal again, assert no commit.
- F3 (M13): reachable: fail an adoption commit (flag set), clear the preferences externally so the marker entry is absent, then call discard: the mutant deletes a key that sealed something. T-stale-flag tests do not call discard. Safety-relevant gap.
- F4 (M16): the outer catch only fires if the preferences or KeyguardManager throw; no test makes them throw.
- F5 (M17): killed only by the baseline-red test (excluded by the rule).
- F6 (M19): argued equivalent by reading: the flag is only consulted together with the marker entry (cleared by the same step), and generating a new key clears the flag in getOrCreateKeyLocked, so it cannot be observed. Not forced.

Final full run of the unmutated tree: 429 tests, 427 pass, 2 fail (the same two known baseline failures). No invalid markers. `git status --short` of the worktree is empty.

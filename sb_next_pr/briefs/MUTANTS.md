# MUTANT agent brief
Worktree: /home/vboxuser/CipherKey1-sb-mut (a copy of the branch at the commit to be mutated). You write ONLY mutation drivers in ~/toolchain/sb13_*.py (template: ~/toolchain/sb12_mutate.py; read it first; W comes from env, default the mutant worktree) and a results table ~/toolchain/sb_next_pr/work/mutants_results.md. You may read app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt (the target). You must NOT read test bodies: you get test CLASS and TEST NAMES only (work/new_test_names.txt, plus names in the list below). You never edit tests or production files in the committed tree except the one mutation applied by your driver, which you restore after each run (verify with git diff being empty).
Rules: apply ONE mutant at a time to the production file; run only the targeted test classes through `~/toolchain/sb_build.sh <worktree> --tests com.example.<Class> ...` (serialized, background, one at a time); a mutant is KILLED if at least one test fails (name it), SURVIVED if all pass (a finding about the tests), EQUIVALENT only with a written argument (reported, not forced). A run is INVALID (rerun, do not count) if the log shows "immutable workspace modified", "No space left", or a compile error that is not the intended one (a mutant that does not compile is rejected and rewritten). Run the unmutated baseline for the targeted classes first and report it. Do not run tests outside the targeted classes except one final full run of the unmutated tree.
Targeted classes: ReadOnlyKeyInspectionTest, AdoptionAfterFailedCommitTest, KeyInspectionConcurrencyTest, DiscardNeverForConfiguredVaultTest, RateLimitLastStepGuardTest, UnadoptedWrappingKeyTest, ProtectionMetadataOnDeleteTest, ProtectionStatusCommitFailureTest, KeyProtectionTruthfulnessTest, VaultCreationKeyPolicyTest, HardwareVaultSealerContractTest.
Mutant list (id: change; the test expected to kill it, by area):
M1: a getter (each of the three, three mutants) calls the creating path again when the key is absent; A1 tests in ReadOnlyKeyInspectionTest.
M2: a getter deletes the legacy v1 key; A4 tests.
M3: the absent-key guard removed (the stored metadata is returned for an absent key); A1/A2/A5 tests.
M4: wrapping monitor made per-instance instead of companion-level; the two-manager concurrency tests (B1, T-twomanagers).
M5: one shared monitor object for wrapping and rate-limit (B5 tests: a getter must not wait behind a rate-limit key generation).
M6: deleteKeysExcept takes the rate-limit monitor before the wrapping monitor (T-order tests).
M7: synchronized removed from a getter (inspectWrappingKey); B2/B4 tests.
M8: synchronized removed from seal's lookup-and-adopt block; B3 tests.
M9: pending-adoption flag made per instance (a non-companion field); G1b.
M10: the flag never set; G1.
M11: the `metaPrefs.contains(PREF_KEY_PROVISIONAL)` condition removed from the retry rule; T-stale-flag tests.
M12: the flag not cleared after a successful adoption commit; a test that seals twice without a failure expecting no commit (find by names; report if none kills it).
M13: discard also commits/acts when the flag is set (discard honours the flag); G-tests around discard.
M14: the fallback warning frozen on first read (cached in a field once); T-fallback.
M15: the rate-limit-path `if (recordTelemetry)` guard removed at the last step of generateKeyForAlias; T-step4 tests (RateLimitLastStepGuardTest).
M16: inspectWrappingKey's outer catch returns (UNKNOWN, false, null) instead of (UNVERIFIABLE, false, null); expected killer unknown (report).
M17: prepareWrappingKey returns UNKNOWN when the creation fails instead of UNVERIFIABLE; contract/creation-failure tests.
M18: getKeyProtectionWarning no longer adds the level note for UNVERIFIABLE.
M19: deleteKeysExcept does not clear pendingAdoption when the key is gone.
M20: adoption commit result ignored (a failed adoption commit does not throw).
Report: table id | change | killed by | survived/equivalent | notes. Do not commit.

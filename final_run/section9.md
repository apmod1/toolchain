Environment: Temurin JDK 21, Gradle 9.3.1, Android platform 36, Robolectric with a fake AndroidKeyStore provider. Every run below used `cleanTestDebugUnitTest testDebugUnitTest --no-build-cache`, one Gradle invocation at a time, on a tree whose `app/src` was byte-identical to commit `2a6f338` (`git diff` clean before and after every run, no `MUTATION` marker left behind).

### 9.1 The unmutated tree

Full suite, uncached: **257 tests, 0 failures, 0 errors, 0 skipped** in 3m 8s; the test task executed (no `FROM-CACHE` or `UP-TO-DATE` marker: none found). Verified by test run. Per class: CipherKeyImeServiceTest 14, ClearAuthorizationRaceTest 2, ClearVaultAtomicityTest 6, ExampleRobolectricTest 3, ExampleUnitTest 1, ForeignThrottleAcrossWipeTest 9, HardwareVaultSealerContractTest 6, InFlightInvalidationTest 11, KeyOriginPlumbingTest 13, KeyProtectionTruthfulnessTest 13, PerTokenForeignCounterTest 21, PlaygroundClipboardTest 8, ProductionSourceHygieneTest 6, PromptCloseSequenceTest 9, ResultPublicationWindowTest 3, SecurityAuditRegressionTest 39, SensitiveStateGapTest 2, SessionMaterialLeaseRaceTest 7, StalePromptKeyCommitTest 16, TemporaryLeaseScrubTest 31, UltraSecureDecryptionTest 17, VaultCreationKeyPolicyTest 17, AuthLockDecisionTest 3.

Before the mutants, each of the 24 distinct class sets that the mutants are run against was run once on the unmutated tree: 24 of 24 green.

### 9.2 Mutation run

The mutants come from the drivers in `~/toolchain` and `~/llm-bench/ck-qwen2/mutate_c2.py`. Each was applied to a copy of the committed source, written over the tree one mutant at a time, run against the test classes it was designed to be caught by (the driver's own repeat count for the concurrency mutants), and restored with `git checkout`. Mutants with identical mutated bytes in two drivers were merged and run once with the union of their classes. A kill counts only when a test failed and no environment signature (libsodium load error, no space left) appeared; a compile error is never a kill. **136 unique mutants, 152 runs executed so far.** Result per mutant: KILLED 127, SURVIVED 9, mixed or other 0, not run 0. Verified by mutation (each row of the appendix).

**Survivors of their designated classes** (each re-run against the full suite; the full-suite verdict is in the appendix): p21:N1b, p21:N1g, p21:N1u, p21:N2b, p23c:Q5b, r3:M7 (also r4:M7), r3:M8 (also r4:M8), r4:N1, c2:M7_epoch_dropped.

### 9.3 Mutants that no longer apply (30)

Their pattern does not match the current code, so they could not be applied; they are NOT counted as killed. Most target code that was refactored or reworded since the mutant was written. Porting them means writing new mutants.

| Mutant | Why it does not apply |
| --- | --- |
| `p23c:Q6c` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:S1` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:V1` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:L1` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:S2` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:V2` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:L2` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:S3` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:V3` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p25:L3` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p27:W1` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p27:W2` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p28:W3` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `p28:W1` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `r5:F6a` | driver failed: AssertionError: ('F6a', '} else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {', 0) |
| `r5:F6b` | driver failed: AssertionError: ('F6b', 'if (!current.isPassphrasePromptActive) {', 0) |
| `r5:F6c` | driver failed: AssertionError: ('F6c', '} else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {', 0) |
| `r5:F9a` | driver failed: AssertionError: ('F9a', 'return if (level == HardwareBackingLevel.SOFTWARE) {', 0) |
| `r6:F6a` | driver failed: AssertionError: ('F6a', '} else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {', 0) |
| `r6:F6d` | driver failed: AssertionError: ('F6d', '        var limitReached = false\n        val jobsToCancel = vaultRepos', 0) |
| `r6:F6e` | driver failed: AssertionError: ('F6e', '        var limitReached = false\n        val jobsToCancel = vaultRepos', 0) |
| `r6:F10b` | driver failed: AssertionError: ('F10b', '        registerTemporaryByteLease(subkeyCopy)\n', 0) |
| `r6:F10d` | driver failed: AssertionError: ('F10d', '            unregisterAndWipeTemporaryByteLease(subkeyCopy)\n', 0) |
| `c2:M4_returns_success_false` | pattern no longer matches exactly once: '(\'return Result.failure(\\n                                IllegalStateException("Vault session was explicit |
| `c2:M5_message_changed` | pattern no longer matches exactly once: '(\'return Result.failure(\\n                                IllegalStateException("Vault session was explicit |
| `c2:M6_records_failure` | pattern no longer matches exactly once: '(\'return Result.failure(\\n                                IllegalStateException("Vault session was explicit |
| `c2:U1_lock_overtaken_success_false` | pattern no longer matches exactly once: '(\'AuthLockDecision.LOCK_OVERTAKEN -> return Result.failure(IllegalStateException("Vault session was explicit |
| `clear:A` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `clear:B` | pattern matches 0 times in HEAD SecureVaultRepository.kt |
| `clear:D` | pattern matches 0 times in HEAD SecureVaultRepository.kt |


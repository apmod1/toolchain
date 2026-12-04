# CipherKey security review record: findings B1-B6

Status date: 2026-11-20
Specification: `public/assets/aistudio/Paste_November_18__2026_-_5_33PM_b17796a9` (sections 0-10)
Base commit: `de7bbdb` (`feat: implement synchronous vault security gate`). This record covers the commits on branch `test/b1-b6-coverage-and-security-review`.

This version supersedes the one pushed in commit `2337a95`. That version described a recovery after an interrupted wipe ("a retry finishes the wipe once the lockout elapses") that no longer exists: `clearVault()` now refuses to run when no vault is configured (section 3, B1).

## 1. How to read this document

This record was produced by reading the source and running the JVM unit tests (Robolectric). Every claim is labelled by how it was established:

- **Verified by test run**: a test executed and passed in this environment.
- **Verified by mutation**: the guarded code was deliberately broken and the named test failed, then the code was restored byte-identical.
- **Verified by reading**: confirmed in source; no test run proves the runtime behavior.
- **Inferred**: concluded from test names or comments without re-reading each assertion.
- **Not verified**: not checked, or cannot be checked in this environment (section 10).

Do not treat anything labelled "inferred" or "not verified" as a passed release gate.

## 2. Summary of finding status

| Finding | Status | Basis |
| --- | --- | --- |
| B1 unauthorized wipe | Implemented. Authorization is atomic with invalidation, storage steps are ordered, and a wipe with no vault configured is rejected. | Verified by reading, test run and mutation |
| B2 lockout timer lifecycle | Implemented | Verified by reading; covered by a named test |
| B3 sealer contract | Implemented. All 11 designated methods are abstract. Two other methods keep permissive defaults; a decision is pending (section 8, item 1). | Verified by reading and test run |
| B4 verified onboarding milestones | Implemented | Verified by reading; covered by named tests |
| B5 keyboard layout reset | Implemented, including service-level wiring tests | Verified by reading, test run and mutation |
| B6 lock/decrypt races | Implemented | Verified by reading; covered by named tests including a multithreaded race |

Also fixed on this branch: the Playground clipboard could receive plaintext (S9), and a test-only property lived in production code (S8). Both are in section 3. Open items and decisions are in section 8; what cannot be verified here is in section 10.

## 3. Evidence by finding

### B1 - Authorized wipe only
- `forceClearVaultForTest` does not exist in `src/main`. A source scan test (`ProductionSourceHygieneTest`) fails the build if any `forceClear` identifier appears there.
- `SecureVaultRepository.clearVault()` runs under `authMutex`. Its steps, in order: reject if no vault is configured (a read-only look at DataStore, before anything is flushed, healed or deleted); reject an active local lockout; then authorize and invalidate as one gate transition (`authorizeAndInvalidateForClearInGate`). That transition runs the unlocked-and-unexpired session check, the clear-epoch bump, the lock-sequence bump and the wipe of every registered secret lease inside a single `synchronized(sessionLock)` block, so a concurrent `lockVault()` or expiry cannot fall between "the session was unlocked" and "the wipe began". Only then does the storage phase run. Verified by reading. The race itself has no test; the atomicity is structural.
- The lockout check sits outside the gate, which is sound because every writer of local rate-limit state holds `authMutex`, including the two public lockout getters. Verified by reading.
- A foreign-token lockout does not block an authorized local wipe (named test, T03).
- `MainViewModel` takes the repository by constructor with a production secondary constructor. Verified by reading.

**Wipe with no vault configured is rejected.** Before this change, `clearVault()` on an unconfigured vault succeeded with no credential and reset the foreign-token failure counter and lockout (a probe showed counter 3 and a 5 s lockout going to 0). It now throws `IllegalStateException("No vault is configured ...")` and changes nothing. The Wipe button in `VaultScreen` is shown only when the vault is unlocked (verified by reading), so the problem was reachable through the API, not the screen. Verified by test run and mutation.

**Recovery after an interrupted wipe.** A wipe that fails after the vault is gone leaves an unconfigured device with leftover key-store keys. A fresh repository then fails closed with a 900,000 ms lockout (existing A6 tamper checks). A retry of the wipe is refused (no vault, nothing to authorize). The device recovers by configuring a new vault: this succeeds immediately, even during that lockout, the new vault starts with lockout 0, and it unlocks. The leftover keys stay inert until that vault's next authorized wipe, which removes them. Failures made on an unconfigured device (counter and lockout) survive configuring a vault, so configuring is not a throttle reset either. Verified by test run (and by a probe).

#### clearVault failure behavior (storage phase)

Order: (1) one DataStore edit, (2) rate-limit anchors and journals, (3) key-store keys, (4) only then the in-memory anti-replay maps (`highestSequenceByVault`, `pendingUnpersistedByBucket`, cached install id) and the rate-limit flows. The IDs for steps 2-3 come from a snapshot taken before step 1.

Why this order: the DataStore edit is the only atomic step, so if it fails nothing has been destroyed. Deleting the key-store keys last avoids a vault that looks configured but can never be unlocked, and a configured vault can only be wiped from an unlocked session. Before this change the anchors were removed first and the in-memory maps were cleared before any persistent step; a probe showed that a plain DataStore write failure then locked out an intact vault for 15 minutes, and that a failed wipe had already dropped the process's anti-replay high-water marks.

Why there is no "wipe pending" marker that is rolled forward on startup: anyone able to write DataStore could forge it and make the app delete the key-store rate-limit keys and install markers. That would be an unauthenticated wipe and would erase the tamper evidence the A6 design relies on.

| Situation | Observed result | Basis |
| --- | --- | --- |
| DataStore write fails | Throws `IOException`; vault still configured; keys and anchors untouched; session locked and clear epoch bumped. The correct password unlocks immediately (lockout 0) and a retry of the wipe succeeds. | Verified by test run and mutation |
| `deleteKey()` fails after DataStore and anchors were cleared | Throws `IOException`; in-process foreign failure count and anti-replay high-water marks are kept. A fresh repository fails closed with a 900,000 ms lockout. A retry of the wipe is refused ("No vault is configured"), during the lockout and after it, and leaves the leftovers untouched. Recovery is configuring a new vault; its next authorized wipe removes the leftovers. | Verified by test run and mutation |
| No vault configured | Rejected; foreign lockout and counter, key-store buckets, install markers and clear epoch unchanged. | Verified by test run and mutation |
| Session expired by the clock, expiry job not yet run | Rejected with the "locked" error; vault data, keys and clear epoch unchanged. | Verified by test run |
| Anchor clear fails | Not tested directly. Same state class as the `deleteKey()` case. | Inferred |
| Process crash between steps | Not provided: there is no crash atomicity across DataStore, SharedPreferences and the key store. Leftovers are caught by the existing A6 tamper checks and fail closed. The crash point "DataStore cleared, anchors and keys still present" corresponds to the existing test `Finding A6 - local vault material erasure with a valid zero-failure anchor is fail closed exactly once`. | Inferred from that test's name |

### B2 - Collector-scoped countdown
- `vaultStatusFlow` is `combine(dataStore, session, rateLimit, foreignRateLimit)` then `transformLatest` then `distinctUntilChanged`. The loop recomputes status and delays `min(1000, maxRemaining)`. Verified by reading.
- The repository-owned ticker job, tick flow, scheduler function and stationary-clock early exit are absent from `src/main` (guarded by `ProductionSourceHygieneTest`).
- Enforcement of a lockout is computed from persisted state on each guarded operation, not from the UI countdown. Verified by reading.

### B3 - Sealer contract
The 11 designated operations on `HardwareVaultSealer`, all abstract without default bodies (verified by reading and by an existing reflection test):

1. `prepareRateLimitKey`
2. `sealRateLimit`
3. `unsealRateLimit`
4. `retireOlderRateLimitKeys`
5. `deleteRateLimitBucketKeys`
6. `getMaxRateLimitKeyGen`
7. `getRateLimitKeyGenerations`
8. `listRateLimitBuckets`
9. `ensureForeignInstallMarker`
10. `getRegisteredForeignInstallIds`
11. `deleteForeignInstallMarker`

`HardwareVaultSealerContractTest` runs one behavioral contract against both `StrongBoxKeyStoreManager` and the new `StrictFakeHardwareVaultSealer`. It covers: idempotent prepare, fresh IV per seal, tampered AAD, flipped ciphertext, flipped tag, flipped IV, truncation, generation isolation, bucket isolation, retirement (including a no-op retirement), restart persistence, marker idempotence and deletion, empty-id handling, and bucket deletion. Verified by test run.

**What the plan says about permissive defaults.** B3 is scoped to the 11 designated methods: "Make all 11 existing rate-limit key-management and foreign-install-marker methods on `HardwareVaultSealer` abstract, with no permissive/no-op default implementations" (section 3 of the plan). `isUnlockedDeviceRequired()` and `getKeyProtectionWarning()` are not named anywhere in the plan, so it does not require changing them. The nearest requirement is general: "Do not silently downgrade hardware/security guarantees" (execution rule 4). A default that reports "no device lock required, no warning" is the permissive direction, so an implementation that forgot to override them would silently claim weaker protection. They are unchanged; see section 8, item 1.

**StrongBox and TEE fallback policy** (the plan asks for this to be documented; audited by reading `StrongBoxKeyStoreManager.generateKeyForAlias`, not verified on hardware). Key creation tries four specs in order: StrongBox with unlocked-device binding; TEE with unlocked-device binding; StrongBox without the binding; then a final fallback to whatever the AndroidKeyStore provides, without StrongBox and without the binding. So a TEE-backed key is accepted, and the feature is not blocked when StrongBox is absent. The final fallback can also produce a software-backed key and does not refuse. The wrapping key's real level is read back from `KeyInfo` (`securityLevel` on API 31 and later, `isInsideSecureHardware` before that) by `getHardwareBackingLevel()`, which returns `SOFTWARE` on any exception. A downgrade of the unlocked-device binding is surfaced through `getKeyProtectionWarning()` for the wrapping key only; rate-limit keys use the same chain with no recorded downgrade. Whether a software-backed key should be allowed at all is a product decision (section 8, item 3).

### B4 - Verified milestones
- The recorders `recordImeEncryptCompleted` and `recordImeDecryptPeekCompleted` take a required `expectedClearEpoch` (no default), re-check it under `authMutex`, and re-check it inside the DataStore edit. `clearVault` takes the same mutex. Verified by reading.
- Encrypt milestone: the IME records it only for `HostReplacementOutcome.VERIFIED_IN_PLACE`, after revalidating lock sequence, clear epoch, session and editor identity, and it passes the epoch captured at request start. Verified by reading.
- Decrypt milestone: recorded after atomic publication to the peek panel, using the request-start epoch. Verified by reading.
- Setup Step 4 reads the two persisted flags (`KeyboardSetupScreen`, lines 104-105). Verified by reading.
- The milestone-versus-clear race is covered by two forced interleavings (T05, section 9).

### B5 - Keyboard layout reset
- `EphemeralPeekUiState` carries a monotonic `promptCloseSequence`. All writes to the controller's state go through one holder (`PeekStateHolder`) that carries the counter forward and advances it exactly once on every transition of `isPassphrasePromptActive` from true to false. No call site can forget it or reset it by building a fresh state object. Verified by reading and by test run.
- The counter lives in the controller rather than the service because a StateFlow can conflate a close followed by a reopen into one emission, and a counter survives that where a transition check does not.
- `CipherKeyImePanel` keys `symbolsMode`, `accentsMode` and `symbolPage` on the counter (`remember(promptCloseSequence)`), so the reset arrives in the same composition that renders the closed prompt, with no frame in symbols or accents mode. Opening a prompt or an unrelated status change does not reset the layout. `shiftMode` is deliberately untouched.
- The Cancel, Submit and Enter click handlers still reset immediately, and the `LaunchedEffect(isPassphrasePromptActive)` is kept as a secondary safeguard for states that did not come through the controller.
- Tests: `PromptCloseSequenceTest` (9) covers each close path on the controller and two Compose tests. Two more tests in `CipherKeyImeServiceTest` run the real service and the real input view: a lock arriving at the service, and the host moving the selection, each with symbols page 2 open; both assert the counter reaches the service UI state and the panel renders QWERTY. Verified by test run and mutation.

### B6 - Lock and decrypt races
- `lockVault()` runs `performSecurityGateLockInvalidationLocked` under `sessionLock`: it wipes the session subkey and salt, advances the lock sequence (even when already locked), and calls every registered participant to wipe its buffers before returning. Verified by reading.
- `EphemeralPeekController.onSynchronousSecurityGateInvalidationLocked` wipes the passphrase buffer, unicode-hex buffer, pending salt, pending submission and the open peek buffer, and bumps the request generation. Verified by reading.
- Request validation and publication share the gate: `publishDecryptionResultAtomically` and `openPassphrasePromptAtomically` check generation, lock sequence, clear epoch and (for local data) session state inside `withSecurityGate`. Verified by reading.
- The IME status collector scrubs only on a real unlocked-to-locked transition (`wasVaultUnlocked`), so a countdown tick does not close a foreign peek. Verified by reading.
- Session expiry runs `lockVault()` and so goes through the same gate; publication boundaries also pass `enforceSessionExpiry`. Verified by reading.

### S8 and S9 items fixed on this branch
- **Test-only state removed from production.** `EphemeralPeekController.lastSubmissionForTest` was an `internal` property that held a reference to the last pending passphrase submission indefinitely, even after the controller had cleared it (the holder was zeroed, but the reference was kept). It is removed. Tests reach the live submission by reflection (`pendingSubmissionSnapshot()` in the test support file). `ProductionSourceHygieneTest` now rejects any identifier containing `ForTest` in `src/main`, which also rejects `@VisibleForTesting`.
- **Playground clipboard.** The copy button used to copy the whole sandbox field, which can hold plaintext. It now copies only the `CK2:`/`CK1:` envelopes found in the field, one per line, and nothing when there are none (the button is disabled). A match counts only if the real envelope parser accepts it: the prefix-and-characters check alone is not enough, because plaintext such as `CK2:hunter2` has that shape, and an early version of this change copied it. The screen takes the parser as a parameter whose default accepts nothing, so a caller that forgets to wire it copies nothing; a parser exception is treated as "not valid"; the result is computed once per change of the field. `MainViewModel.isValidEnvelope` supplies the parser and `MainActivity` passes it in; that wiring is verified by reading only. Note the claim is "parses as a structurally valid envelope", not "is authenticated ciphertext": the forged CK2 token used in the tests also passes the parser. Verified by test run and mutation.

## 4. Lock hierarchy

Documented order, outermost first:

1. `authMutex` (suspending): authentication, rate-limit ratcheting, milestone writes, `clearVault`.
2. `sessionLock` (non-suspending monitor, the sensitive-state gate): lock and clear transitions, session key access, sequences, lease registration, request validation plus publication.
3. `EphemeralPeekController.secretLock`: peek buffers and prompt state. Always taken inside the gate callback or inside a `withSecurityGate` block, never the reverse.

Review of every `secretLock` site (static analysis, not a runtime check): there are 20 `synchronized(secretLock)` blocks in `EphemeralPeekController`. A brace-aware scan found no direct call to `vaultRepository` inside any of them. A transitive check computed every controller function that reaches the repository (directly or through other controller functions) and found no `secretLock` block that calls one. So `secretLock` is never held while `sessionLock` is requested, and no order inversion exists in this file. Three blocks call `job.cancel()` while holding the lock. The service scope uses `Dispatchers.Main.immediate`, so a cancelled coroutine's handlers may run inline under the lock. Those handlers only wipe the submission and call `clearPendingSubmission`, which re-enters `secretLock` (reentrant on the same thread) and never touches the repository; the submission's own lock is private and leaf-only (array operations, no callbacks). No change was needed.

## 5. Sensitive buffer owners and wipe paths

| Buffer | Owner | Wiped by |
| --- | --- | --- |
| Session encryption subkey and vault salt | `SecureVaultRepository` | `performSecurityGateLockInvalidationLocked` (lock, expiry, authorized clear) |
| Open peek plaintext | `EphemeralPeekController` | gate callback, `scrubAndClose`, peek timeout |
| Passphrase and unicode-hex buffers | `EphemeralPeekController` | gate callback, submit, cancel |
| Pending salt and pending submission | `EphemeralPeekController` | gate callback |
| Plaintext chars during IME encrypt | `CipherKeyImeService` | `fill` in a `finally` after `encryptText` |

JVM limit: zeroing a mutable array is best-effort. Immutable strings, rendering copies and already-drawn pixels are outside what this design can erase.

## 6. Local and foreign lockout

Local and foreign rate limits are separate states and separate key-store buckets. A foreign-token failure never locks or counts against the local vault, and a local lockout does not govern foreign attempts. `clearVault` consults only the local lockout, and only after confirming a vault exists. Verified by reading and by named tests (Section C1, T03, and the unconfigured-wipe tests).

## 7. Clock and reboot limits

- Lockout timing uses `SystemClock.elapsedRealtime()` (monotonic). Wall-clock time is used only for an `updatedAt` field. Changing the system clock therefore does not shorten a lockout. Verified by reading.
- Reboot handling is a heuristic: if the current uptime is lower than the stored lockout start, the repository assumes a reboot and enforces `duration - uptime`. By reasoning (not by test), this can lengthen a lockout after a reboot but cannot shorten it below its configured duration. Exact remaining time across a reboot is not guaranteed. Treat this as a documented limitation.

## 8. Open gaps and decisions

Open:

1. **Permissive interface defaults. Decision pending.** `HardwareVaultSealer.isUnlockedDeviceRequired()` and `getKeyProtectionWarning()` have default bodies (`false` and `null`). The plan does not require changing them (section 3, B3). Making them abstract would force every implementation, including the test wrappers, to state its protection explicitly.
2. **Cross-store crash atomicity is not provided** (section 3, failure table). Recovery is a fail-closed 15-minute lockout, after which a new vault can be configured. This is allowed by section 5.1 of the specification and is documented rather than solved.
3. **Software-backed keys are allowed.** The key-creation fallback chain ends in a key with no StrongBox and no unlocked-device binding, which may be software-backed, and creation does not fail (section 3, B3). Whether to block that is a product decision; no behavior was changed.
4. **`deleteKey()` scope.** `StrongBoxKeyStoreManager.deleteKey()` also deletes all rate-limit and install-marker keys. This is consistent with a full wipe but is broader than the method name suggests.

Resolved on this branch: B5 immediate reset; `clearVault` atomicity and ordering; wipe with no vault configured; test-only property in production; Playground clipboard; `secretLock` review; T05 and T14 coverage (with the scope noted in the matrix).

## 9. Test evidence

Environment: Temurin JDK 21.0.13, Gradle 9.3.1, Android platform 36.1, Robolectric with a fake AndroidKeyStore provider. Command: `gradle testDebugUnitTest --no-daemon`. The full suite takes about 3 to 4 minutes here.

| Run | Result |
| --- | --- |
| Baseline, before any change | 68 tests, 0 failures |
| After the first test additions | 77 tests, 0 failures |
| After the B5 change | 86 tests, 0 failures |
| After the first `clearVault` change | 90 tests, 0 failures |
| After the unconfigured-wipe rejection, hook removal, clipboard change and new tests | 113 tests, 0 failures, 0 errors, 0 skipped |

Per-class counts for the last row: CipherKeyImeServiceTest 11, ClearVaultAtomicityTest 6, ExampleRobolectricTest 3, ExampleUnitTest 1, HardwareVaultSealerContractTest 3, InFlightInvalidationTest 11, PlaygroundClipboardTest 8, ProductionSourceHygieneTest 4, PromptCloseSequenceTest 9, SecurityAuditRegressionTest 38, SensitiveStateGapTest 2, UltraSecureDecryptionTest 17.

### Mutation checks

Each mutation broke one piece of production code, ran the relevant test class, and was then reverted. After the round, all four touched production files were compared with saved copies with `diff` and searched for residue.

| ID | Production code deliberately broken | Test class run | Result |
| --- | --- | --- | --- |
| M1 | `clearVault`: the early "no vault configured" check deleted | `ClearVaultAtomicityTest` | Caught by 2 tests (unconfigured-wipe rejection; refused retry after a failed wipe) |
| M2 | Playground clipboard filter reverted to the format-only `isEncryptedToken` | `PlaygroundClipboardTest` | Caught by 5 tests, including the original truncated-envelope test and the look-alike plaintext tests |
| M3 | `lastSubmissionForTest` re-added to production | `ProductionSourceHygieneTest` | Caught by 1 test |
| M4 | `authMutex` dropped from `recordImeEncryptCompleted` | `InFlightInvalidationTest` | Caught by T05 (milestone in flight while `clearVault` starts) |
| M5 | Gate callback stops wiping the pending submission | `InFlightInvalidationTest` | Caught by the 3 in-flight-submit tests |
| M6 | Service zeroes `promptCloseSequence` when copying peek state | `CipherKeyImeServiceTest` | Caught by both wiring tests |
| M7 | Session check removed at the publication boundary (one layer) | `InFlightInvalidationTest` | Survived (see below) |
| M8 | `enforceSessionExpiry` forced false at publication (the other layer) | `InFlightInvalidationTest` | Survived (see below) |
| M9 | Epoch checks removed from `recordImeEncryptCompleted` | `InFlightInvalidationTest` | Caught by T05 (stale-epoch milestone mid-wipe) and by one T14 test |
| M10 | Both M7 and M8 together | `InFlightInvalidationTest` | Caught by the "expiry between a successful decrypt and publication" test: `AssertionError: No peek may be published` |

Publication rejects a stale local result through two independent layers: with `enforceSessionExpiry` on, the gate call itself locks an expired session, which bumps the lock sequence and the controller's generation; and a separate explicit session condition also rejects it. Either layer alone is sufficient, so removing one changes nothing observable (M7, M8). This is defense in depth, and no test isolates a single layer. Removing both (M10) is caught.

Two problems found in this round are recorded here because they affect how far the evidence can be trusted:

- **The T14 expiry tests were flawed and are fixed.** They called `isVaultSessionCurrentlyUnlocked()` before checking that nothing was published. That method enforces expiry, which locks the vault, and a lock scrubs any published peek, so the check erased the evidence it was meant to inspect and the tests could not fail. The survivors M7, M8 and a first M10 run exposed it. The order was changed so state is observed first; no assertion was removed or weakened. With the fix, M10 is caught.
- **One M10 run was invalid and was discarded.** Every test failed with `Disk quota exceeded` while loading the native libsodium library, because earlier test runs had left 539 extracted copies (about 2.8 GB) in `/tmp`. Those directories were deleted, the run was repeated, and later runs clear them. Results M1 to M9 ran before that limit was reached and failed on assertions, not on library loading.

Earlier rounds (reverted and diffed each time): B5 with the counter bump removed (six close-path tests failed) and with the panel's keys removed (only the Compose conflation test failed); `clearVault` with the storage order reverted (the DataStore-failure test failed), with the in-memory clears moved up (the `deleteKey()`-failure test failed), and with the session check dropped (the expired-session test failed); T26 with a canary leaked into anchor prefs; the strict fake sealer with retirement disabled.

### Changes to existing tests

- `SecurityAuditRegressionTest.kt` (not written in this work): two lines changed, `controller.lastSubmissionForTest` to `controller.pendingSubmissionSnapshot()`, because the property no longer exists. Same object, same assertions.
- `CipherKeyImeServiceTest.kt` (not written in this work): additions only, no line removed.
- `ClearVaultAtomicityTest.kt` (written in this work, first pushed in `2337a95`): the `deleteKey()`-failure test was rewritten after the behavior decision that a wipe with no vault must be rejected. The old assertion (a retry completes the wipe on an unconfigured vault) asserted the behavior now judged a defect. The replacement asserts the refusal, that leftovers are untouched, recovery by configuring a new vault, and the later sweep.
- `ProductionSourceHygieneTest.kt` (written in this work): made stricter.
- `InFlightInvalidationTest.kt` (written in this work): the two session-expiry tests had their assertions reordered after mutation testing showed they could not fail (see section 9). No assertion was removed or weakened.
- Some tests added in this work pin behavior that was first observed in a probe (for example the 900,000 ms tamper lockout). They record what the code does; they are not independent proof that it is the right behavior. The mutation checks above are the evidence that the new tests detect breakage.

No pre-existing test failed or was loosened by any production change on this branch.

Test files added: `StrictFakeHardwareVaultSealer.kt`, `HardwareVaultSealerContractTest.kt` (B3 contract, T19, T20), `SensitiveStateGapTest.kt` (T11, T26), `ProductionSourceHygieneTest.kt` (T25 source level, S8, S9), `PromptCloseSequenceTest.kt` (B5, T23, T24), `ClearVaultAtomicityTest.kt`, `InFlightInvalidationTest.kt` (T05, T14), `PlaygroundClipboardTest.kt`.

Production files changed on this branch: `SecureVaultRepository.kt`, `EphemeralPeekController.kt`, `ImeKeyboardUi.kt`, `PlaygroundScreen.kt`, `MainViewModel.kt`, `MainActivity.kt`.

### Acceptance matrix T01-T26

Coverage below is from test names, comments and (for new tests) their assertions. Entries marked "inferred" were not confirmed by re-reading each assertion.

| ID | Coverage | Basis |
| --- | --- | --- |
| T01 | Covered | B4 named test: direct encrypt leaves the milestone false |
| T02 | Covered | IME test: rejected host write and unverified read-back award nothing |
| T03 | Covered | B4 named test plus IME test: both flags set after verified flow |
| T04 | Covered | B4 named test: stale-epoch write rejected after clear |
| T05 | Covered (new) | `InFlightInvalidationTest`: a milestone write parked inside its DataStore edit while `clearVault` starts (the wipe waits, then erases the flag), and a stale-epoch milestone arriving while the wipe is mid-edit (rejected at once). Forced with a one-shot parking DataStore, not thread timing. |
| T06 | Covered (inferred) | Foreign peek survives status emissions |
| T07 | Covered | B6 named test: foreign peek wiped before `lockVault()` returns |
| T08 | Covered | B6 named test: lock during suspended `decryptSelection` |
| T09 | Covered | B6 named test: lock during suspended `submitPassphrase` |
| T10 | Covered | Multithreaded publish-versus-lock test present |
| T11 | Covered (new) | `SensitiveStateGapTest` |
| T12 | Covered (inferred) | Paused-dispatcher lock tests; collector-never-started case not separately confirmed |
| T13 | Covered | Fresh foreign request after a lock proceeds |
| T14 | Covered (new), with the expiry caveat below | `InFlightInvalidationTest`: selection change, editor switch and service teardown during an in-flight local decrypt, and during an in-flight passphrase submit (the pending passphrase is zeroed before the event returns), each publish nothing. Session expiry: one test where the session is already expired when the request runs (this does not exercise the publication check, because the decrypt itself fails), and one where expiry lands between a successful decrypt and publication. The latter fails only when both publication-boundary expiry layers are removed (M10 in section 9); it does not isolate either layer alone. Existing service tests cover selection and focus changes during encryption. |
| T15-T18 | Covered (inferred) | B2 named test covers dual lockouts, cancellation and backgroundScope teardown |
| T19 | Covered | Existing B3 test plus the new contract |
| T20 | Covered | New contract (markers); hardware-failure paths covered by fault-injection tests |
| T21 | Covered | B1 named test |
| T22 | Covered (inferred) | Clear with an in-flight decrypt (T04/T05 test) |
| T23 | Covered (new) | `PromptCloseSequenceTest`: Cancel and successful submit advance the counter; Compose test shows the counter resets symbols, accents and page |
| T24 | Covered (new) | `PromptCloseSequenceTest` (lock, expiry, teardown) and the two real-service wiring tests in `CipherKeyImeServiceTest` |
| T25 | Source level only | Scan tests for `forceClear`, the removed ticker, any `ForTest` identifier and logging calls in `src/main`. **No release or debug artifact scan was run** (section 10). |
| T26 | Covered (new) | `SensitiveStateGapTest`; the host-editor surface is not scanned here |

## 10. Not verified, and release blockers

The following could not be run in this environment. Each is **not verified**, not passed.

| Item | Why it was not done |
| --- | --- |
| T25 at artifact level: scanning a built APK or dex for `forceClear`, test hooks and logging | No build was assembled. Free disk was about 1.5 GB, a release build needs signing configuration, and only the unit-test path was set up. The source-level scan is not a substitute for inspecting the shipped artifact. |
| Real host `InputConnection` behavior and Gate 4 read-back on a device or emulator | The VM has no CPU virtualization (no `vmx`/`svm`), so no emulator can run, and no device is attached. The only instrumented-test file in the repo is the template `ExampleInstrumentedTest`, and it was not run. |
| StrongBox and TEE properties on real hardware, and the key-creation fallback chain on devices without StrongBox or a lock screen | Unit tests use a fake AndroidKeyStore provider. The fallback policy in section 3 was read, not exercised. |
| Lint and static analysis | No lint run or configuration was set up. |
| Dependency vulnerability checks and secret scanning | No tooling was set up or run. |
| Independent security review | Not done. This record was written by the implementing agent, with a second-model consultation on design. It is not an independent review. |
| `MainActivity` passing `viewModel::isValidEnvelope` into the Playground | Verified by reading only; no test drives `MainActivity`. |
| Lock-order absence of inversion | Static analysis only (section 4); there is no runtime lock-order checker. |
| Wall-clock and reboot behavior of lockouts | Reasoned, not tested (section 7). |

Plan gate D, item by item: all of T01-T26 passing on unit and Robolectric targets: yes for the covered rows, with the "inferred" rows not re-read; at least one device or emulator integration pass: **not done**; static analysis, dependency checks, secret scanning, release artifact inspection and independent review: **not done**; no unresolved TODO or test-only workaround in `src/main`: no `TODO`, `FIXME`, `XXX` or `HACK` found by search, and test-only state removed.

Per section 9 of the specification, the following block release sign-off: the not-verified items above (in particular the device `InputConnection` pass, hardware key checks and the release-artifact scan), the open decisions in section 8, and the "inferred" rows in the matrix. This document does not declare release readiness.

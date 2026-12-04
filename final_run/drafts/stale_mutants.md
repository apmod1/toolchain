# Draft C: the 30 stale mutants and where their target code lives now

ROUGH DRAFT for the owner to decide what to port. No mutant is ported here and nothing is run.

Method: the manifest (/home/vboxuser/toolchain/final_run/manifest.json, `stale` list, 30 entries, head `2a6f33882546ee53a353c803e748efd32d1f6d74`)
gives the id and a reason. I read the driver scripts under /home/vboxuser/toolchain/ (and /home/vboxuser/llm-bench/ck-qwen2/mutate_c2.py
for c2) read-only to see the old pattern, then read SNAP to find where the corresponding code is now. Labels: [manifest],
[driver] = read in a driver script, [read] = read in SNAP, [inferred] = my reasoning, not checked.
SNAP = /tmp/claude-1000/-home-vboxuser-CipherKey1/86eb5a98-3a46-40db-9a0c-627086bb8f85/scratchpad/headsrc (app/src/main/java/com/example/...).
Short names: SVR = crypto/SecureVaultRepository.kt, EPC = ime/EphemeralPeekController.kt, SBK = crypto/StrongBoxKeyStoreManager.kt.

Count check: p23c 1 + p25 9 + p27 2 + p28 2 + r5 4 + r6 5 + c2 4 + clear 3 = 30 [manifest].

The two reason texts in the manifest: "pattern matches 0 times in HEAD SecureVaultRepository.kt" (p23c, p25, p27, p28, clear),
"driver failed: AssertionError ... 0" (r5, r6: an `assert` on the pattern count failed), "pattern no longer matches exactly once" (c2).
In all cases the old text was changed or moved; none of these is a timeout or a compile problem.

Where several old mutants map to one place now, I say so: porting one new mutant per behaviour may be enough.

---

## p25 (9 mutants: S1 V1 L1 S2 V2 L2 S3 V3 L3) - the "false failed authentication" fix at three sites

Meant to break [driver p25_mutate.py header]: at each of three sites (1 = `verifyStoredPasswordBytesLocked`, 2 = local CK2 decrypt,
3 = local CK1 decrypt) the rule "a verified password overtaken by a lock is not a failed authentication":
- Sk: the whole suppression is removed (condition forced to false); a correct-password test should fail.
- Vk: the verifier condition is dropped; a WRONG-password control should fail.
- Lk: the lock-sequence condition is dropped; a tamper control should fail.
Old pattern: three inline conditions of the form `verifierMatches && !subkeyMatches && currentLockEventSequence() != lockSeqAtRequestStart`.

Where it is now [read]:
- The rule is one pure function: `decideAuthLock` in crypto/AuthLockDecision.kt line 30-42. Its three arms are the three old conditions:
  `verifierMatches && subkeyMatches -> MATCHED`, `verifierMatches && lockSeqNow != lockSeqAtRequestStart -> LOCK_OVERTAKEN`, `else -> AUTH_FAILED`.
- Site 1 calls it at SVR line 1037 (`verifyStoredPasswordBytesLocked`).
- Sites 2 and 3 both go through `completeLocalPassphraseDecrypt` (SVR line 3256; call sites at lines 1399 and 1529, which are
  the CK2 and CK1 local branches of `decryptWithPassphrase`, line 1298). That function calls `decideAuthLock` at line 3265.
- Unit test for the rule alone: app/src/test/java/com/example/crypto/AuthLockDecisionTest.kt (exists in SNAP; I did not read it).
Consequence [inferred]: the three S/V/L triples collapse to one place for the rule, so a port is three mutants on `decideAuthLock`
(S: LOCK_OVERTAKEN arm unreachable; V: drop `verifierMatches &&` in that arm; L: drop the `lockSeqNow != ...` test in that arm), not nine.
What the nine old ones also covered, and a port of the three would not, is the WIRING per site (that each of the three sites
passes the right lock sequence and uses the decision). A wiring mutant would change an argument at line 1037 or at line 3265 /
the two call sites. The later c2 and r6 mutants cover parts of the site-1 wiring only (see c2 below).
Test class used by the old driver: TemporaryLeaseScrubTest [driver].

## p23c (1 mutant: Q6c) - the two refusal messages must differ

Meant to break [driver p23c_mutate.py line 44, comment "both messages the same (SOFTWARE and UNVERIFIABLE no longer distinct)"]:
the `UNVERIFIABLE` message branch made unreachable (`if (level == HardwareBackingLevel.UNVERIFIABLE && false)`), so a
could-not-verify refusal reads as the software refusal.
Where it is now [read]: `keyProtectionRefusal` in SVR line 662-671 is now a `when (level)`: `UNVERIFIABLE -> KeyProtectionUnavailableException(level, "The Android KeyStore did not report StrongBox or TEE for a key this vault requires, ...")`
(line 664) and `SOFTWARE -> ...` (line 666). A port is "make the UNVERIFIABLE arm return the SOFTWARE text" (or the reverse).
The test class of the old run: VaultCreationKeyPolicyTest, KeyProtectionTruthfulnessTest, HardwareVaultSealerContractTest. Other Q6 mutants
(Q6, Q6b) did match and were KILLED [runs.jsonl m075, m076].

## p27 (W1, W2) and p28 (W3, W1) - refusal wording restored to older strings

Meant to break [driver p27_mutate.py, p28_mutate.py docstrings]: the exact refusal wording. p27: W1 = the old short "could not be verified ... Try again"
text for the unverifiable refusal, W2 = the old "can only protect the vault key in software" text for the software refusal.
p28: W3 = the unverifiable message in its earlier long form, W1 = the old short text again. These replace multi-line string
literals that existed at the time. Each should be killed by VaultCreationKeyPolicyTest, which asserts the exact text.
Where it is now [read]: the strings were shortened and moved into single-line arms of `keyProtectionRefusal` (SVR lines 664 and
666). The old multi-line concatenations no longer exist, so every pattern fails. A port is to replace the text of each arm
with a plausible wrong text (for example the old W1 / W2 sentences); the pair p27:W1 and p28:W1 are the same mutation idea on
two different generations of the unverifiable text, so one port covers both. The software wording is p27:W2 (one port);
p28:W3 (a text with an old suffix on the unverifiable message) maps to the same arm.
Note: a second place carries wording about levels: `getKeyProtectionWarning` in SBK line 367 (`levelNote` for SOFTWARE and UNVERIFIABLE).
Those strings were not in the p27/p28 patterns.

## clear (3 mutants: A, B, D) - clearVault ordering and authorization (ClearVaultAtomicityTest)

Meant to break [driver clear_mutate.sh]:
- A: storage order reverted: the DataStore clear skipped (`if (false) dataStore.edit {...}`) and a plain `dataStore.edit { it.clear() }` placed after the anchor work and just before `vaultSealer.deleteKey()`.
- B: `highestSequenceByVault.clear()` (in-memory anti-replay) moved to right after reading the install id, before the persistent steps.
- D: session authorization dropped (`authorizeAndInvalidateForClearInGate(requireUnlockedSession = sessionRequired)` replaced by `requireUnlockedSession = false`).
Where it is now [read]:
- `clearVault` (SVR line 1574) does the checks, then `authorizeAndInvalidateForClearInGate()` (called at line 1606, defined at 1138; it no longer takes a
  `requireUnlockedSession` parameter, it always requires an unlocked, unexpired session) and then `performUnconditionalClearLocked(prefs, foreignToCarry)` (line 1656).
- The storage order is now phase 1 (stage the carried foreign bucket), phase 2 (one `dataStore.edit` that clears and writes the carried record, about lines 1679-1684),
  phase 3 (`promoteAnchorAndClearJournalChecked`), phase 4 (remove anchors and journals, then `vaultSealer.deleteKeysExcept(...)`, line 1718), then the in-memory resets
  (`highestSequenceByVault.clear()` at line 1723).
- A port of A: skip or reorder the phase-2 `dataStore.edit` against the phase-4 anchor and key removal. A port of B: move `highestSequenceByVault.clear()` (line 1723) above
  phase 2. A port of D: the parameter is gone, so the mutant becomes "make the `if (!authorizeAndInvalidateForClearInGate())` check at line 1606 never fail" (note the function also does the invalidation, so a
  cleaner mutant would keep the invalidation and drop only the unlocked check inside it, line 1138-1150).
[inferred] The current-state doc's B1 section says the wipe also carries the foreign throttle; a port of A should keep that new phase 1 in mind, because "DataStore edit first" is now also the point where the carried record lands.

## r5 (F6a, F6b, F6c, F9a) and r6 (F6a, F6d, F6e, F10b, F10d)

r5:F6a/F6b/F6c [driver r5_mutate.py]: inside `onKeyCommit(text, onBufferLimitExceeded, ...)`: F6a replaces the stale-prompt validation
`} else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {` by `else if (false)`; F6b replaces `if (!current.isPassphrasePromptActive) {`
(the branch that sends the key to the host when no prompt is active) by `if (false)`; F6c does both. r6:F6a is the same F6a again [driver].
r6:F6d moves the "is a prompt active" read outside the gate (`val promptWasActive = ...` before `withSecurityGate`) and uses it inside; F6e is F6d plus F6a.
Where it is now [read]: EPC `onKeyCommit(text, origin, onBufferLimitExceeded, fallbackCommitToHost)` at line 489. The decision "passphrase or host" no longer
reads `isPassphrasePromptActive` inside the gate. It reads the key's origin: `origin is KeyOrigin.Host -> shouldFallbackToHost = true`; a key from a prompt that is gone
or replaced is dropped (`!isOriginPromptCurrentLocked(origin as KeyOrigin.Passphrase, current)`, line 505, helper at 479); then the gate validation
`!isPromptGateValidLocked(...)` (line 508, helper at 466). The origin is captured when the key is pressed (`keyOriginOf(_state.value)` at line 553, in the
three-argument overload). The same validation appears in the other prompt handlers at lines 569, 600, 667, 728 (for example `toggleUnicodeHexMode`).
- F6a (both drivers): port = `else if (false)` on line 508. Plausibly one mutant for the first function, plus optional ones for lines 569, 600, 667, 728.
- F6b: the old "no prompt active, send to host" branch is now two things: `origin is KeyOrigin.Host` (line 502) and `!isOriginPromptCurrentLocked` (line 505). Ports: force the Host branch for a Passphrase origin (then a prompt key reaches the host editor) and force `isOriginPromptCurrentLocked` true.
- F6d/F6e: the "decided before the gate, used inside" error is now structural (origin is fixed at press time, by design); a port is "decide the origin after the gate from current state" which means re-introducing code that was removed, so I would not port it unless the owner wants the check that the key-origin tests catch it.
- r5:F9a: the software-backed warning. [driver] old pattern `return if (level == HardwareBackingLevel.SOFTWARE) {` in `getKeyProtectionWarning`. Now SBK line 367
  computes `levelNote = when (level) { SOFTWARE -> "Android KeyStore reported a software-backed key, not StrongBox or TEE"; UNVERIFIABLE -> ...; else -> null }`; port = make the SOFTWARE arm `null`.
- r6:F10b ("encryptText no longer registers its session-key copy as a lease") and r6:F10d ("decryptText leaves its session-key copy behind when it finishes"): the registration and release
  are now in the `SessionMaterialLease` helpers. Registration is `activeTemporaryByteLeases.add(keyCopy)` / `.add(saltCopy)` inside `acquireAndRegisterSessionMaterial` (SVR line 3358, adds at lines 3372-3373), used by
  `encryptText` (line 1214) and `decryptText` (line 1248). Release is `releaseSessionMaterial` (line 3394), called in the `finally` of both (lines 1239 and 1291). Ports: skip the `add` of the key copy; make `releaseSessionMaterial` a no-op for the key copy.
  Note that a lease now holds both a key copy and a salt copy, so there are four small variants (key or salt, register or release) instead of two.

## c2 (4 mutants: M4_returns_success_false, M5_message_changed, M6_records_failure, U1_lock_overtaken_success_false)

Meant to break [mutate_c2.py]: the failure that `verifyStoredPasswordBytesLocked` returns when a lock intervened: M4 returns `Result.success(false)` instead of the failure,
M5 changes the message (drops the final period), M6 records an auth failure before returning, U1 returns `Result.success(false)` on `LOCK_OVERTAKEN`.
Why stale [driver + read]: the driver's pattern contains the old message "Vault session was explicitly locked before authentication completed." The message is now
"Vault session was locked or expired before authentication completed." (SVR lines 1057 and 1062; there is no "explicitly locked" left anywhere under SNAP/app/src). That is the effect of commit ba9aa85 (the last-but-one local commit).
Where it is now [read]: SVR `verifyStoredPasswordBytesLocked` (line 990): the failure inside `if (unlockOnSuccess || lockIntervened)` at lines 1055-1059, and
`AuthLockDecision.LOCK_OVERTAKEN -> return Result.failure(...)` at line 1062. A port needs only the new message text in the pattern; the mutation ideas still apply unchanged.
The other c2 mutants (M1, M2, M3, M7, M8) did match and ran (runs.jsonl m130-m134; M7 survived, see survivors.md).

---

## Short table

| driver | count | what they test | where now |
|---|---|---|---|
| p23c Q6c | 1 | SOFTWARE and UNVERIFIABLE refusals read differently | SVR keyProtectionRefusal arms, lines 664 and 666 |
| p25 S/V/L x 3 | 9 | verified password overtaken by a lock is not a failed authentication | AuthLockDecision.kt decideAuthLock; SVR 1037, 3265 |
| p27 W1 W2, p28 W3 W1 | 4 | exact refusal wording | SVR keyProtectionRefusal arms |
| clear A B D | 3 | wipe storage order, in-memory clear order, session authorization | SVR clearVault 1574, performUnconditionalClearLocked 1656 |
| r5 F6a F6b F6c F9a | 4 | stale-prompt validation, prompt-vs-host decision, software warning | EPC onKeyCommit 489-508; SBK getKeyProtectionWarning 367 |
| r6 F6a F6d F6e F10b F10d | 5 | same F6 family; session-key copy register and release | EPC 508; SVR acquireAndRegisterSessionMaterial 3358, releaseSessionMaterial 3394 |
| c2 M4 M5 M6 U1 | 4 | what the lock-intervened failure returns | SVR 1057, 1062 (message text changed) |

## Not checked
- I did not read the test classes the old drivers used, so I do not say which would kill a ported mutant.
- Line numbers are for SNAP (2a6f338); they move if code is edited before porting.
- I did not look at which of the 30 had a result in an earlier round (the f1/f2/f3 and p-series result directories under /home/vboxuser/toolchain): the manifest only says they cannot be re-applied now.

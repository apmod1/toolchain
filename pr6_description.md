## Summary

Follow-up to PR #5 (the P1 findings, per-token foreign counters, the P2 items and the survivor tests). Seven commits before the review round: code fixes with tests and mutation runs (`803a796`, `1ff9091`, `3cb5d3b`, `4ebc896` and the code part of `3987c26`) and documentation (`60a9181`, `a3760ab` and the docs part of `3987c26`). Claude (the assistant) co-wrote them. The review round (the comments on PR #6) adds three further commits, `93b52e4` (code and tests), `e08427d` (docs) and `ccdcb5e` (a docs follow-up found by re-reading the final diff: the spec and the record no longer describe the old UNVERIFIABLE refusal text), described under "Review follow-up (PR #6)" at the end. The fixes are: a correct password no longer counted as a failed authentication when a lock intervenes; security levels the platform cannot name now read as unverifiable; and the vault-refusal messages say what was actually found. Three further items are recorded as decided and are each left for their own PR (see below). This is not a statement of release readiness.

## What changed

**1. A correct password overtaken by a lock is not a failed authentication (`803a796`).** A lock landing after the derived keys are registered as leases and before the key comparison zeroed those keys, and the attempt was counted as a failure (backoff, cooldown) for a correct password. At the three local-vault sites (unlock, local CK2 decrypt, local CK1 decrypt) no failure is recorded when the KDF verifier matched, the unsealed key did not, and the lock sequence changed since the request started.
- Safety argument: the verifier is a separate KDF-derived array that is not a registered lease and is not zeroed by a lock, so a wrong password never matches it. By reading: only `masterKey`, `encryptionSubkey` and `vaultWrapSubkey` are registered. Pinned by a test: after the lock the captured derived verifier still holds bytes. The rule "do not count whenever a lock intervened" would be unsafe and is NOT what this does.
- Tests: 10 new in `TemporaryLeaseScrubTest` (6 to 16). On the unfixed code 4 of the 10 failed; the 6 controls (wrong password still counted, tampered unseal still counted) passed. Mutation: 11 mutants (S1-S3, V1-V3, L1-L3, R1, R3) all killed. Suite 226.

**2. Unnameable security levels read UNVERIFIABLE (`1ff9091`).** `SECURITY_LEVEL_UNKNOWN` used to read SOFTWARE, and `SECURITY_LEVEL_UNKNOWN_SECURE` was accepted as a trusted environment. Now these and any unrecognised value read UNVERIFIABLE; StrongBox, TEE and an explicit SOFTWARE keep their levels. The UNVERIFIABLE detail text was corrected to "The Android KeyStore did not report a verified security level". 6 new tests (5 failed first); mutants M1 to M4 killed; suite 232.

**3. Refusal messages (`3cb5d3b`, finished in `3987c26`).** The old UNVERIFIABLE text advised "Try again", which never helps on a platform that always reports an unspecified level. The old SOFTWARE text claimed what the device is capable of ("can only protect the vault key in software"), which is not known; the key-creation fallback can end in a software-backed key on capable hardware. Now the messages state what the KeyStore reported, name StrongBox and TEE as the accepted levels, and the UNVERIFIABLE text says that a failed inspection or a key that could not be created may succeed on a retry while a platform that always reports an unspecified or unrecognised level will keep refusing. Tests: 3 added in total (suite 234, then 235); mutants W1 to W3 killed.

**4. Documentation (`60a9181`, `a3760ab`, `3987c26`).** Review record 12.8 and the new 12.9 (the history of T10(b)), spec amendments A10, A11 and A12 (spec sections 0 to 10 unchanged), README.

## Behaviour changes to be aware of

- Unlock site: a correct password overtaken by a lock now returns `Result.failure("Vault session was explicitly locked before authentication completed.")`; it used to count a failure and return `success(false)`. The decrypt sites keep their existing "Decryption aborted - vault was locked while verifying passphrase" failure, not an authentication failure.
- A NEW vault is refused on a device that reports an unspecified or unrecognised level. A user there who wipes or reinstalls can never create a vault again.
- An existing vault keeps working but, by reading, shows the "could not be verified" warning (IME tint changes). Untested for a pre-existing install.
- New refusal texts (above).

## Evidence

Full uncached suites, 0 failures, 0 errors, 0 skipped: 216 (main after PR #5), 226, 232, 234, 235, 237 (before the review round), 251 (final, after it). Mutation tables are in the bodies of `803a796`, `1ff9091`, `3cb5d3b` and `3987c26`. Tests were written first and failed for the intended reasons.

## Not in this PR (each decided to be its own PR)

- **Restoring T10(b)**, the real-thread publish-versus-lock stress test retired in `b8a701b`. A proposal, reviewed twice by the advisor, is in review record 12.9; nothing is implemented. It matters because the original spec asks for "a real multi-threaded race for T10" (section 8), and the original issue text (`issue1.md`, not in the repository) asks that "existing adversarial tests remain effective".
- **Mutation survivors N1b, N1g, N1u and N2b** (redundant gate compares; record 12.7).
- **The foreign-token branch of `decryptWithPassphrase`**: same false-failure bug class, but it has no verifier, so the rule of `803a796` cannot be applied (record 12.8). By reading, untested.

## Known limits and open items

Not verified: real StrongBox/TEE hardware and the values real devices report; a real device; the existing-install warning and IME tint; a release-APK scan; lint; dependency and secret scanning; independent review.

Process notes: the body of the already-merged `9719e8f` says the P16 mutant made the legacy migration "failed open"; that was an overstatement, corrected in record 12.4 ("Closing run"). The P2 plan's "no production seam" constraint was not an explicit owner decision (record 12.9).

## Review notes

Read in commit order: `803a796`, `1ff9091`, `3cb5d3b`, `3987c26` (code and tests), then the docs. Open review record sections 12.8 and 12.9, spec amendments A10 to A12, and the README test-count line. The commits were also reviewed by a separate read-only reviewer agent before they were pushed; its findings were fixed in the commits.

---

**OPTIONAL: If the SOFTWARE-warning commit is also pushed**

One more commit changes both the SOFTWARE-level warning and the `HardwareBackingLevel.SOFTWARE` detail to "Android KeyStore reported a software-backed key, not StrongBox or TEE", adds 2 tests to `KeyProtectionTruthfulnessTest` (written first; both failed on the old text), is covered by mutants S1 and S2 (each killed by its own test), takes the suite from 235 to 237 tests (0 failures, uncached), and resolves the open item above.

## Review follow-up (PR #6)
- Follow-up to the PR #6 review (2026-11-23):
  - `keyProtectionRefusal` is an exhaustive `when` that returns a `Throwable` and never throws: SOFTWARE and UNVERIFIABLE give `KeyProtectionUnavailableException`; STRONGBOX, TRUSTED_ENVIRONMENT and UNKNOWN give `IllegalArgumentException` (an internal error; only a fake sealer can return UNKNOWN). The UNVERIFIABLE text no longer promises that a retry may help. Tests: `VaultCreationKeyPolicyTest` (UNKNOWN at both refusal points; exact texts).
  - OPEN, own PR: after a refusal the weak `KEY_ALIAS` key stays in the KeyStore, and `getOrCreateKey()` returns an existing key without checking its level, so a retry on the same device reuses the weak key. Only `KEY_ALIAS` is left behind; the second refusal point deletes the two bucket keys it prepared.
  - The local CK2 and CK1 branches of `decryptWithPassphrase` re-read the lock sequence and clear epoch in one gate read after the provider returns (`finishLocalDecryptIfCurrent`), and discard any outcome (wiping a `Success`) if either moved. Scope: the only production caller (`EphemeralPeekController`) already re-checked both stamps and wiped a `Success`, so this closes an API gap, not a demonstrated production leak. The foreign branch still reads the two stamps separately (own PR).
  - The three AUTH-LOCK decisions go through `decideAuthLock` (`AuthLockDecision.kt`); the rule's comment is there once. Scope: only the lock-race decision is shared. Local CK2 and local CK1 still duplicate about 70 lines of authentication, cooldown, activation and decrypt code (OPEN, for the later split of `SecureVaultRepository.kt`).
  - Tests: thread-join timeouts are asserted; `unsealSubkeyBefore` is covered for UNLOCK and DECRYPT_CK1; a `MainViewModel` test pins that a lock overtaking `unlockVault()` shows the lock message. Mutants M1 to M6 (M5 run as a and b, 7 runs): 7/7 killed. Suite: 251 tests, 0 failures, run uncached.

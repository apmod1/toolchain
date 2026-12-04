# CipherKey crypto subsystem: DRAFT specification

**DRAFT, derived only from git history, not checked against the code.**
It is not a verification, an audit result or a release statement. Where the history is silent, this file says so.

Citation form: (`hash`) plus a basis label. [message] = stated in a commit message. [diff] = visible in a diff or in a file blob that a commit added (including docs and tests). [inferred] = my inference from the named commits.
Note on [diff] for docs: README, the review record and the spec are the project's own statements about its code. Where a claim rests only on those texts, the label says "doc".

---

## 1. Scope and sources

- Source: the bare history clone only (`git log/show/cat-file`). Nothing under the live repository was read.
- HEAD of the clone: `2a6f338` (2026-11-24, branch `fix/post-p2-followups`). This is NOT the tip of branch `main`: `main` is `c14ca1c` (merge of PR #5, 2026-11-23); HEAD is 22 commits ahead of it (merge-base `d0eeec5`). "Latest on the main line" in this file therefore means HEAD `2a6f338`. [inferred from branch listing]
- Size: 96 commits over all refs, 75 reachable from HEAD. I read all 96 subject lines, the full messages of about 35 crypto-related commits, selected diffs/greps of the first implementation commit (`6fa0816`), and the README, the review record `docs/SECURITY_REVIEW_B1-B6.md` and the spec `public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md` as they stand at HEAD.
- I did NOT read the source files of later commits line by line. Anything that is only in README/spec/review record is marked "doc".
- Commits about CI, Dependabot, Gradle wrapper and fonts were skimmed by subject only and are not used here.
- Test counts quoted in messages (77 at `dbba42e` up to 257 at `ba9aa85`) are self-reported by the commits. I make no claim that they are reproduced. [message]

## 2. Key hierarchy and derivation

2.1 Password stretching (tier 1). 16-byte CSPRNG salt; `crypto_pwhash` Argon2id13 with the INTERACTIVE ops and mem limits; output a 32-byte `masterKey`. Introduced in the first implementation commit (`6fa0816`) [diff, pickaxe on `ARGON2ID_OPSLIMIT_INTERACTIVE`] and described identically at HEAD (`4d57f2b`, `ba9aa85`) [doc]. Numeric limit values are not shown by what I read.

2.2 Subkey separation (tier 2). `crypto_kdf_derive_from_key`, fixed 8-byte context `"CIPHERKY"`, three 32-byte subkeys (`6fa0816`) [diff, pickaxe on `SUBKEY_ID_VERIFIER`; doc):
- id 1 `encryptionSubkey`: XChaCha20-Poly1305 payload key for tokens.
- id 2 `vaultWrapSubkey`: wraps `encryptionSubkey` inside the vault envelope.
- id 3 `keyVerifier`: stored in the sealed envelope, compared in constant time.
Also an 8-byte BLAKE2b fingerprint of `encryptionSubkey`, shown as uppercase hex (`6fa0816`, doc).

2.3 Double wrap. `encryptionSubkey` is wrapped by `vaultWrapSubkey` with XChaCha20-Poly1305, fresh 24-byte nonce, fixed AAD `CIPHERKEY_VAULT_WRAP_V2`, packed `[24 nonce || 32 wrapped || 16 tag]` = 72 bytes (`6fa0816`, doc).

2.4 Vault envelope. Version-3 `SealedKeyEnvelope` {version=3, 16-byte-hex `vaultId`, `salt`, `keyVerifier`, `wrappedEncryptionSubkey`}, sealed with the hardware AES-GCM key and AAD `cipherkey_vault_envelope_v3:<vaultId>`, stored as Base64 IV/ciphertext plus `vaultId` and fingerprint in the `cipherkey_vault` DataStore (`c907bee`, which added support for AAD in hardware sealing [message] and the v3 AAD string [diff]; layout doc at HEAD). No plaintext password and no raw `masterKey` is stored (doc, `4d57f2b`).

2.5 Verification. Under `authMutex`: unseal envelope, re-run Argon2id + KDF, constant-time compare of `keyVerifier`, unwrap `wrappedEncryptionSubkey`, constant-time compare with the derived `encryptionSubkey` (`c907bee` introduced `authMutex` [diff]; sequence in `803a796` [message], `93b52e4` [message]).

2.6 Plaintext limits. Encryption rejects plaintext over 49,093 UTF-8 bytes before processing, tied to IME input and token size limits (`d033250` [message]). `MAX_TOKEN_CHARS = 65,536` (`6fa0816` [diff]).

2.7 Salt policy. A local vault has one salt (in the envelope). `CK2:` tokens carry their own salt, so a foreign token derives its key from the token's salt and the passphrase (`6fa0816` doc/diff comment "derives key directly from the token's embedded AAD-bound 16B salt").

```mermaid
flowchart TD
    PW["Passphrase"] --> KDF["Argon2id INTERACTIVE with 16 byte salt"]
    SALT["16 byte salt"] --> KDF
    KDF --> MK["masterKey 32 bytes"]
    MK --> CKDF["crypto_kdf context CIPHERKY"]
    CKDF --> ENC["encryptionSubkey id 1"]
    CKDF --> WRAP["vaultWrapSubkey id 2"]
    CKDF --> VER["keyVerifier id 3"]
    ENC --> TOK["Token AEAD CK2 and CK1"]
    ENC --> FP["Fingerprint BLAKE2b 8 bytes"]
    WRAP --> WENC["wrappedEncryptionSubkey 72 bytes AAD CIPHERKEY_VAULT_WRAP_V2"]
    ENC --> WENC
    SALT --> ENV["SealedKeyEnvelope v3"]
    VER --> ENV
    WENC --> ENV
    ENV --> SEAL["AES-256-GCM KeyStore key AAD cipherkey_vault_envelope_v3 plus vaultId"]
    SEAL --> DS["DataStore cipherkey_vault"]
    HW["Hardware key KEY_ALIAS cipherkey_strongbox_wrap_v2"] --> SEAL
```
Drawn from: `6fa0816`, `c907bee`, `4d57f2b` (README at HEAD).

## 3. Sealing and hardware key protection

3.1 Keys. 256-bit AES-GCM AndroidKeyStore keys: a vault wrapping key (`KEY_ALIAS = cipherkey_strongbox_wrap_v2`, legacy v1 cleaned up; a legacy delete that fails or leaves the alias throws, so no wrapping key is returned or created while it remains, `c5341c1` [message]) and per-bucket, per-generation rate-limit keys (alias base `cipherkey_ratelimit_wrap_v1`, first seen with the foreign bucket in `6c271a9`) (`6fa0816`, `6c271a9` [diff]; doc).

3.2 Creation fallback chain (API 28+; `6fa0816` [diff on `setIsStrongBoxBacked`, `setUnlockedDeviceRequired`]; list at HEAD, doc):
1. StrongBox + unlocked-device-required; 2. TEE + unlocked-device-required; 3. StrongBox without that flag (warning); 4. TEE/software without that flag (warning).
The chain can end in a software-backed key even on capable hardware if creation in StrongBox/TEE fails (`3cb5d3b`, `4ebc896` [message]).
Steps 1 to 3 catch only `ProviderException` (includes `StrongBoxUnavailableException`) and `InvalidAlgorithmParameterException` and try the next spec; any other failure escapes and step 4 is uncaught. The protection status is recorded after generation, outside the try, and the cache is written only after the commit; a key whose status cannot be persisted is removed and the failure rethrown (`6177e8b`, `cbb0c55`, `737c558` [message]).

3.3 Level reporting at HEAD. Levels STRONGBOX, TRUSTED_ENVIRONMENT, SOFTWARE, UNVERIFIABLE, UNKNOWN ("not checked yet"):
- `97d8de5` [message] added UNVERIFIABLE for a failed inspection or a key that cannot be created (earlier reported as SOFTWARE).
- `1ff9091` [message] (later, wins): STRONGBOX, TEE and an explicit `SECURITY_LEVEL_SOFTWARE` keep their level; every other value (UNKNOWN, UNKNOWN_SECURE, unrecognised) is UNVERIFIABLE. Supersedes the earlier mapping "everything else is SOFTWARE and UNKNOWN_SECURE counts as TEE", which is what the code did before `1ff9091` (described in the `1ff9091` message).
- Pre-API-31 path (`isInsideSecureHardware`) unchanged (`1ff9091` [message]).
- The SOFTWARE text says what the KeyStore reported, not what the device lacks (`4ebc896` [message]).
- The "Hardware Key Storage" checklist is true only for a verified StrongBox/TEE level that is also unlock-bound; one allowlist predicate `isVerifiedHardware` is shared (`97d8de5`, `636c83e` [message]).

3.4 Use-time policy: report-only. An existing vault is never refused because of its key level, and inspection failures at use time are not refusals (`97d8de5` [message], `636c83e` [message]).

3.5 Refusal policy ("policy A", owner decision 2026-11-23). When a NEW vault is created (no vault configured), `configurePassword` refuses SOFTWARE and UNVERIFIABLE with a typed `KeyProtectionUnavailableException` (`636c83e` [message]):
- Check 1: the wrapping key's level, before Argon2 and before anything is written.
- Check 2: the new local and foreign rate-limit bucket keys (`getRateLimitKeyBackingLevel(bucketId, keyGen)`), after they were prepared and before any journal or DataStore write; on refusal only those two buckets are deleted, the password is zeroed, no failure is recorded.
- Rotation of an existing vault is never refused for key level.
- After a refusal at check 1 the wrapping key is discarded if the sealer can prove nothing was sealed under it (an "unadopted" marker written with the status and cleared by `seal()` before it encrypts), so the retry generates a fresh key (`737c558`, `cb26d85` [message]). Not called at check 2: the key has already sealed the new envelope there and is adopted.
- `keyProtectionRefusal` is an exhaustive `when` that returns a Throwable; SOFTWARE and UNVERIFIABLE give the typed exception; STRONGBOX, TEE and UNKNOWN give an `IllegalArgumentException` internal error (`93b52e4` [message]).
- Wording: first "Try again" advice, then `3cb5d3b` / `3987c26` ("may succeed on a retry; a platform that always reports an unspecified level will keep refusing"), then `93b52e4`: "The UNVERIFIABLE text no longer promises that a retry may help". The latest (`93b52e4`) wins; `3cb5d3b` and `3987c26` wording is superseded. [message]
- Consequence recorded by the project: a user on a device reporting an unspecified level who wipes or reinstalls can never create a new vault there (`1ff9091` [message]).

3.6 Sealer contract. `HardwareVaultSealer` has no permissive default bodies (`isUnlockedDeviceRequired`, `getKeyProtectionWarning` abstract) and `deleteKey()` is removed; wipe uses `deleteKeysExcept` (`9c9dcfa` [message]; `deleteKeysExcept` first appears in `d5688ca` [diff]).
Rate-limit operations take explicit `(bucketId, keyGen)` arguments instead of parsing the key alias from AAD (`e56ebb6` [message]).
All KeyStore alias deletions verify post-deletion absence and propagate failures (`80b6c6d` [message]; `!keyStore.containsAlias` per README doc).
`discardUnadoptedWrappingKey()` is a further abstract member (`737c558` [message]). `unseal` and `unsealRateLimit` refuse an IV that is not 12 bytes before any key access (`1a11657`); a bucket id ending in `_g<digits>` and an install id that is not 32 lowercase hex (create only) are refused (`c97a9f8`, `2fe554a`); `deleteKeysExcept` clears the protection metadata only when the wrapping key is gone (`0f88877`); `SealedBlob` is a plain class with content equality, a length-only `toString` and no `copy()` (`de3f329`) [messages].

3.7 Test evidence limit: key-protection tests used a test KeyStore provider, not real StrongBox/TEE (`9ce7fd4`, `636c83e` [message]; README at HEAD, doc).

## 4. Envelope and token formats

| Format | Layout | AEAD / AAD | Notes |
| --- | --- | --- | --- |
| `CK2:` (default encrypt, portable) | `[16 salt || 24 nonce || ciphertext || 16 tag]` | XChaCha20-Poly1305; AAD `"CIPHERKEY_IME_V2" || salt` | unpadded URL-safe Base64 after prefix `CK2:`; works across devices with the passphrase |
| `CK1:` (legacy, decrypt only) | `[24 nonce || ciphertext || 16 tag]` | AAD `"CIPHERKEY_IME_V1"` | no embedded salt, so it uses the local vault key |

Basis: `6fa0816` [diff, pickaxe of the three AAD strings]; layout and encoding text at HEAD (doc).
- Base64 decoding accepts URL-safe or standard, checks padding, and rejects non-canonical trailing bits (`6fa0816`, doc).
- `inspectEnvelope` yields metadata; `envelopeDigestHex` is 16 bytes of SHA-256 over the whole decoded envelope: not the salt (a caller can reuse a target's salt) and not the token string (two Base64 spellings are one token) (`100aeab` [message]).
- Vault blob schema 3 holds the envelope (2.4). Rate-limit state is sealed under AAD `cipherkey_rate_limit_v4:<bucketId>:g<keyGen>` (DataStore) and `cipherkey_rate_limit_anchor_v4:<bucketId>:g<keyGen>` (anchor SharedPreferences) (`e56ebb6` [diff]). The state schema is "3" and gained a trailing per-token block without a version bump (`100aeab` [message]). I did not trace how the schema moved from 1 (in `6fa0816`) to 3; the history I read does not show the intermediate steps.
- Playground copy button copies only `CK2:`/`CK1:` envelopes accepted by the real parser; "valid" means structurally valid, not authenticated (`b55873f` [message]).
- Portable vs local: a `CK2:` token whose salt matches the unlocked local vault decrypts with the session key; a `CK2:` token with another salt, or any decrypt while locked, asks for the passphrase in the IME and counts against the FOREIGN bucket (`6c271a9` [message]; README at HEAD, doc).

## 5. Session, lock and the sensitive-state gate

5.1 Session. Unlock holds `encryptionSubkey` and `activeVaultSalt` in memory under `sessionLock`; timeout 5 minutes (`DEFAULT_SESSION_TIMEOUT_MILLIS`, `6fa0816` [diff]) on the monotonic clock; refreshed on active session-key acquisition (README at HEAD, doc). Local authentication failures immediately lock an active session; foreign failures do not lock an unrelated unlocked vault (README, doc).

5.2 Gate. `sessionLock` is the single non-suspending monitor, "sensitive-state gate", shared with `EphemeralPeekController` through `SensitiveStateGateParticipant` (`de7bbdb` [message]). `lockVault()` synchronously advances `lockEventSequence` (even when already locked), wipes the session key and salt, wipes registered temporary leases, and calls every participant to wipe buffers before returning (`de7bbdb`, `be514ec` [message/diff]; review record B6, doc). Invariants S1 to S10 are defined in the spec (doc, `4622afd`, `e5ab957`).

5.3 Lock hierarchy (documented order, outermost first): `authMutex` then `sessionLock` then `EphemeralPeekController.secretLock`. The static no-inversion analysis was done on the pre-merge file; the review record says it was NOT repeated on the merged file (`fba08e0`, `bf4f43e`; review record sections 4 and 10, doc).

5.4 Clear epoch. `clearEpochSequence` and `lockEventSequence` are both captured at request start; `clearVault` bumps both inside the gate (`2337a95` [message]). Spec invariant S7: an operation or milestone scheduled before a clear cannot restore onboarding flags, publish pre-wipe plaintext, or re-create a prompt (spec section 0, doc).

5.5 Leases (follow-up Finding 1, `c777e2f` [message]). `acquireAndRegisterSessionMaterial` copies the key and salt, registers both as temporary leases and takes the `(lockSeq, clearEpoch)` stamp in one `sessionLock` section. `encryptText` and `decryptText` re-check the stamp after the provider returns and replace a stale result with a failure (plaintext wiped). Before this fix a lock mid-operation could leave a live key or produce a token under an all-zero key (`c777e2f` [message]; 12.1, doc).

5.6 Expiry. Session expiry goes through the same invalidation as `lockVault()`; `isSessionUnlocked()` itself expires a stale session and bumps the lock sequence (`fa1c9b8`, `ba9aa85` [message]). Publication boundaries also enforce expiry (review record B6, doc).

5.7 Lock-overtaken rule (AUTH-LOCK). A pure function `decideAuthLock(verifierMatches, subkeyMatches, lockSeqAtStart, lockSeqNow)` returns MATCHED, LOCK_OVERTAKEN (`verifierMatches` and lock sequence moved, subkey comparison failed) or AUTH_FAILED (everything else, including a wrong password with or without a lock) (`93b52e4` [diff, AuthLockDecision.kt]; origin of the rule `803a796` [message]). The KDF verifier is not a registered lease and is not zeroed by a lock, so a wrong password never matches it: a lock cannot buy a free guess (`803a796` [message]).
- Outcome of LOCK_OVERTAKEN at the unlock site: `Result.failure`, nothing counted. At the decrypt sites: failure with `isAuthFailure = false`, `isLockedOut = false`, reason "Decryption aborted - vault was locked while verifying passphrase" (`803a796`, `5651dbd` [message]).
- `fa1c9b8` [message]: with `unlockOnSuccess == false` (`verifyPasswordDiagnostic`) a lock after the key comparison used to give `success(true)`; now, when activation did not happen, one gate read compares lock sequence and clear epoch with the request-start values and returns the same failure if either moved (always for an unlock). A diagnostic never unlocks. The clear-epoch term is defence in depth (mutant M7 survives on purpose).
- Failure text: "Vault session was explicitly locked before authentication completed." (`803a796`, `fa1c9b8`) is superseded by "Vault session was locked or expired before authentication completed." (`ba9aa85` [message], later wins), because expiry during a diagnostic is also a lock transition.
- The local decrypt branches re-read both stamps in ONE gate read after the provider returns (`finishLocalDecryptIfCurrent`) and discard any outcome if either moved (`93b52e4` [message]). The shared tail of the local CK2 and CK1 branches is `completeLocalPassphraseDecrypt` (`a279a13` [message]).
- Decrypt result publication: request validation and publication share the gate (`publishDecryptionResultAtomically`, `de7bbdb` [diff]); generation, lock sequence, clear epoch and (for local data) session state are checked inside the gate (review record B6, doc).

```mermaid
sequenceDiagram
    participant UI as UI or IME
    participant R as Repository
    participant G as Gate sessionLock
    participant H as Hardware sealer
    UI->>R: unlockVault with password
    R->>R: take authMutex
    R->>G: read lockSeq and clearEpoch at request start
    R->>R: Argon2id and KDF then register derived keys as leases
    R->>H: unseal envelope
    R->>R: compare verifier and unwrapped subkey in constant time
    R->>G: read lockSeq now
    alt verifier and subkey match
        R->>R: reset failures and ratchet rate limit state
        R->>G: tryActivateSessionIfRequestValid with expected stamps
        alt activation accepted
            G-->>R: session opened
            R-->>UI: success
        else lock or clear moved or session expired
            R-->>UI: failure locked or expired, nothing counted
        end
    else verifier matches but lockSeq moved
        R-->>UI: failure LOCK_OVERTAKEN, nothing counted
    else anything else
        R->>R: record failed attempt and backoff
        R-->>UI: failure or wrong password
    end
```
Drawn from: `803a796`, `fa1c9b8`, `ba9aa85`, `93b52e4`, `a279a13`, `c907bee` (tryActivate in `80b6c6d`).

```mermaid
stateDiagram-v2
    [*] --> Unconfigured
    Unconfigured --> Unlocked: configurePassword leaves an unlocked session
    Locked --> Unlocked: unlock success activation accepted
    Unlocked --> Locked: lockVault
    Unlocked --> Locked: session timeout 5 min
    Unlocked --> Locked: local authentication failure
    Locked --> Locked: lockVault again bumps lockSeq
    Unlocked --> Unconfigured: authorized clearVault
    Locked --> Locked: unlock overtaken by lock no failure counted
```
Drawn from: `de7bbdb`, `2337a95`, `231b53b`, `d5688ca` (configure leaves an unlocked session), `fa1c9b8`, `ba9aa85`, README at HEAD (timeout, failure locks session; doc). Unlocked to Unconfigured: `clearVault` also requires the session to be unlocked and unexpired (`2337a95`).

## 6. Authentication, rate limiting and lockout

6.1 Backoff. `FREE_AUTH_ATTEMPTS = 2`; from the 3rd failure the lockout is `min(900 s, 5 s * 2^(n-3))`, i.e. 5, 10, 20 ... capped at 15 minutes (`6fa0816` [diff: constants]; formula in README at HEAD, doc). Time is the monotonic clock; wall time is used only for an `updatedAt` field (review record section 7, doc).

6.2 Boot id. Lockout state is bound to the kernel `boot_id` (fallback boot count). If the boot id differs, or uptime is lower than the stored lockout start, the repository enforces `duration - uptime of the new boot`; time served before the reboot is ignored, so the exact remaining time across a reboot is not guaranteed (`80b6c6d` [message/diff]; review record section 7, doc). Tested only with injected boot ids and a fake clock, not a real reboot (review record, doc).

6.3 Two buckets, separate state and separate KeyStore keys (`6c271a9` [message]):
- LOCAL (vault) bucket.
- FOREIGN `CK2:` bucket: `foreign_ck2_bucket_<vaultId>` when a vault exists, else `foreign_ck2_bucket_unconfigured_<128-bit install id>` kept in DataStore, anchor SharedPreferences and a KeyStore marker (`6c271a9` [diff for the name]; install id and marker detail doc, A5).
A foreign failure never locks or counts against the local vault and a local lockout does not govern foreign attempts (review record section 6, doc).

6.4 Ratchet and journal (A6, `e56ebb6` [message/diff]). Each transition seals `(bucketId, prevSequence, prevKeyGen, sequence, keyGen, failedAttempts, lockout fields, and for the foreign bucket the per-token failures)` under generation-specific AES-GCM keys, DataStore record plus an anchor record, with a journal. An update stages the next KeyStore generation, seals both records, commits and reads back the journal, updates DataStore, commits and reads back the promoted anchor, then retires older generations; the next key is never deleted just because a SharedPreferences commit is uncertain (README at HEAD, doc).
- Recovery: valid staged journals roll forward after a crash at a post-journal boundary without a new penalty. Replayed snapshots, mismatched predecessors, missing or corrupted store records, and erasure of both filesystem stores while KeyStore generations survive give a 900,000 ms fail-closed cooldown. A crash after `prepareRateLimitKey(g+1)` but before its journal is indistinguishable from a stripped-journal rollback and also triggers the cooldown (README, doc).
- In-process gate: `pendingUnpersistedByBucket` blocks further attempts until the pending update is durable; it cannot survive process death before any new KeyStore generation exists (README, doc; name from `e56ebb6` [diff]).

6.5 Foreign per-token counters (`100aeab` [message], supersedes the shared counter of `6c271a9`).
- Old behaviour (`6c271a9`): a success on any foreign token reset the shared foreign counter, so an attacker could spend the 2 free guesses on a target, decrypt a token of their own, and restart. Superseded by `100aeab` ("follow-up finding 4").
- `RateLimitState.foreignFailures`: digest to count, plus an overflow entry `"*"` that no success clears; at most 8 digest entries, no eviction. `failedAttempts` remains the total and drives escalation. A failure goes to its token's entry, or to overflow when the map is full. A success removes only its own entry and zeroes the lockout timing; a token with no entry, an empty digest and the overflow entry change nothing.
- Persistence: schema 3 unchanged; an always-written trailing block follows `lockoutBootId`. A blob without it (all existing users, schema 2) reads as all-overflow. A present block is parsed strictly; a bad one makes the bucket heal fail closed. Sealing enforces `sum == failedAttempts` for a foreign bucket and no entries for a local one. The map is carried by configure, authorized wipe, heal (into overflow), legacy migration, and compared between DataStore and anchor.
- Heal and migration put a stripped record in overflow: 900 s cooldown, count 10 (`9719e8f` [message]).
- Known accepted limitation: failures clear only on a success on exactly that token; failures on never-decrypted tokens, garbled pastes, tamper heals and legacy counts persist until a wipe (which carries them), so later typos can reach the 15-minute cap (`100aeab` [message]; README, doc).
- On success, whether `failedAttempts` is reduced by that entry's count is not spelled out; the sum invariant implies it. [inferred from `100aeab`]

```mermaid
flowchart TD
    A["Foreign CK2 decrypt attempt"] --> B["Compute envelopeDigestHex 16 bytes of SHA-256"]
    B --> C{"Foreign bucket in cooldown"}
    C -->|"yes"| R["Refuse with remaining time"]
    C -->|"no"| D["Derive key from token salt and passphrase then AEAD"]
    D --> E{"Decrypt ok"}
    E -->|"yes"| S["Remove only this digest entry and zero lockout timing"]
    E -->|"no"| F{"Digest entry exists"}
    F -->|"yes"| G["Increment that entry"]
    F -->|"no"| H{"Fewer than 8 entries"}
    H -->|"yes"| I["Create entry with count 1"]
    H -->|"no"| J["Increment overflow entry star"]
    G --> K["failedAttempts equals total of entries"]
    I --> K
    J --> K
    K --> L{"total above 2"}
    L -->|"yes"| M["Cooldown min 900 s of 5 s times 2 to n minus 3"]
    L -->|"no"| N["Free attempt"]
```
Drawn from: `100aeab`, `9719e8f`, `6c271a9`, `6fa0816` (constants).

6.6 Local vs foreign at the lock-overtaken edge. The local CK2/CK1 branches and the unlock site have the LOCK_OVERTAKEN rule (5.7). The FOREIGN-token branch does not: a lock after key registration zeroes the derived key, the AEAD fails and a foreign failure is recorded; only the success path checks the lock sequence. Recorded as OPEN, by reading, untested, decided to get its own PR (`803a796` [message]; review record 12.8, spec A6, doc). The foreign branch also still reads the two stamps separately (`93b52e4` [message/doc]).

## 7. Wipe (clearVault) semantics

7.1 Authorization (`2337a95` [message]). `clearVault()` runs under `authMutex`. Session-unlocked-and-unexpired check, clear-epoch bump, lock-sequence bump and wipe of registered leases happen in ONE `synchronized(sessionLock)` block (`authorizeAndInvalidateForClearInGate`). The active local lockout blocks a wipe; a foreign lockout does not (review record B1, doc).
7.2 No vault configured: `clearVault()` throws `IllegalStateException` before anything is flushed, healed or deleted (`231b53b` [message]). This supersedes the recovery in `2337a95` ("the wipe completes on retry once the lockout has elapsed"): after an interrupted wipe a retry is refused and recovery is configuring a new vault, which works immediately even during the tamper lockout (`231b53b` [message]).
7.3 Storage order, current form (`d5688ca` [message] with README at HEAD, doc; this supersedes the earlier order of `2337a95`, "DataStore edit first, then anchors and journals, then key-store keys last", and its decision T03 that a wipe erases every rate-limit record):
1. Read and verify the foreign state BEFORE authorizing; if unreadable, refuse with nothing changed.
2. Stage the carried foreign state in a fresh unconfigured bucket (new install id, key, marker, journal).
3. One DataStore edit: clear the vault and write the carried record (the only atomic step; failure destroys nothing).
4. Promote the carried anchor, clear its journal.
5. Remove old anchors and journals.
6. Delete KeyStore keys last via `deleteKeysExcept`, sparing the carried bucket and its marker; a deletion failure is reported as a failed wipe.
7. Reset in-memory anti-replay state and local flows only after every persistent step succeeded.
7.4 What is carried over: the foreign failure counter, cooldown, boot id and per-token map (spec S10, `d5688ca`, `100aeab` [message]). Local state (vault, local lockout, milestones) is destroyed.
7.5 No wipe-pending marker is rolled forward on startup, because anyone able to write DataStore could forge it; cross-store crash atomicity is not provided and leftovers fail closed through the A6 checks (`2337a95` [message]; README, doc).
7.6 Why carry: configuring a vault needs no credential and leaves an unlocked session, so create-then-wipe could previously reset the foreign throttle (`d5688ca` [message]). Failures made on an unconfigured device survive configuring (`231b53b` [message]).

```mermaid
flowchart TD
    W["clearVault"] --> V{"Vault configured"}
    V -->|"no"| X["Throw IllegalStateException nothing changed"]
    V -->|"yes"| L{"Local lockout active"}
    L -->|"yes"| X2["Refuse"]
    L -->|"no"| F["Read and verify foreign throttle"]
    F -->|"unreadable"| X3["Refuse nothing changed"]
    F -->|"ok"| GATE["Gate: session unlocked and unexpired then bump clearEpoch and lockSeq then wipe leases"]
    GATE -->|"session not valid"| X4["Reject nothing wiped"]
    GATE --> ST["Stage carried foreign state in new unconfigured bucket"]
    ST --> DS["One DataStore edit: clear vault and write carried record"]
    DS --> AN["Promote carried anchor and clear its journal"]
    AN --> OLD["Remove old anchors and journals"]
    OLD --> KS["deleteKeysExcept sparing carried bucket and marker"]
    KS --> MEM["Reset in memory state after all persistent steps"]
    MEM --> DONE["Unconfigured device with carried foreign throttle"]
```
Drawn from: `2337a95`, `231b53b`, `d5688ca`, `9c9dcfa`.

## 8. Result publication, milestones and keyboard-side secret handling

8.1 Ephemeral peek (`6fa0816` [diff: `PEEK_TIMEOUT_MILLIS`, `isPasswordEditorField`]; behaviours doc at HEAD): decrypted text is never written to the host editor; it is shown in the keyboard window from a mutable `CharArray`, masked until Hold to Reveal, and wiped after 15 s, on Scrub Now, on finishing input, when the selection leaves the token, on vault lock, and on destroy. Password fields disable selection reading, encryption and decryption.
8.2 Memory scrubbing: `PendingPassphraseSubmission` for deterministic zeroing, injected monotonic clock for the peek timeout (`4f415f8` [message]). Strengthened UTF-8 zeroing (`c907bee` [message]). Zero-String rendering via `drawText(char[], ...)` (README, doc). The review record states that zeroing is best-effort on the JVM (review record section 5, doc).
8.3 Publication. A decrypt result or passphrase prompt is published only if generation, lock sequence, clear epoch and (for local data) session state still match inside the gate (`de7bbdb` [message], review record B6, doc). The 'publication window' and 'activation window' tests reach these windows through the injected clock and a parking sealer, with no production hook (`ef1e0f4`, `b8a701b` [message]). Two production test hooks were removed (`b8a701b` [message]); the real-thread stress test T10(b) was retired with them (see 9).
8.4 Key origin (`d98e813` [message]). Every key, Backspace and Enter carries `KeyOrigin`: `Host` or `Passphrase(promptCloseSequence)`; passphrase-origin input is applied only if that prompt is still current, otherwise discarded and never forwarded to the host editor. Held presses are cancelled across prompt transitions (`aee61b5` [message/doc]).
8.5 Layout reset. `promptCloseSequence` advances once on every true-to-false change of the prompt-active flag so symbols and accents modes reset in the same composition that closes the prompt (`8dc4620` [message]).
8.6 Milestones. Encrypt milestone only after verified in-place replacement with read-back; decrypt milestone only after authenticated plaintext reaches the peek panel; both revalidate lock sequence, clear epoch, session and editor identity; recorders take a required `expectedClearEpoch` and re-check it under `authMutex` and inside the DataStore edit (`be514ec`, `80b6c6d` [message]; spec S5 to S7, review record B4, doc). Superseded: the decrypt milestone was first recorded at publication; after the merge with `80b6c6d` (merge `fba08e0`) it is recorded when the panel confirms display (`onPeekPanelDisplayed`) (review record B4, doc).
8.7 Clipboard. Spec S9: no secrets in DataStore, disk, logs, analytics, clipboard or host editor during peek (spec, doc). Playground copy puts only parser-validated envelopes on the clipboard and is disabled when there are none (`b55873f` [message]); sandbox copy is flagged `EXTRA_IS_SENSITIVE` (`6fa0816` [diff, pickaxe]).
8.8 Platform hardening: `FLAG_SECURE` on activity and IME window, no backup of datastore/shared prefs, no INTERNET permission (`6fa0816` [diff, pickaxe on `FLAG_SECURE`, `allowBackup`]; README, doc).

## 9. Known limits, open items and decisions recorded in history

Open at HEAD (`2a6f338`, per review record 12.8 and commit messages):
1. Foreign-token decrypt branch has no lock-overtaken handling (6.6) (`803a796`, `93b52e4`).
2. CLOSED 2026-11-27 (after `2a6f338`; `737c558`, `cb26d85` [message]): the weak `KEY_ALIAS` wrapping key that stayed in the KeyStore after a first-check refusal and that `getOrCreateKey()` returned without checking its level. It is now discarded at the refusal when unadopted; keys left by refusals before `737c558` carry no marker and stay.
3. T10(b) real-thread race test retired; revival "under consideration", no code (`b8a701b`, `a3760ab`).
4. Mutation survivors on purpose: N1b, N1g, N1u, N2b (`b8a701b`), M7 (`fa1c9b8`); "own PR" (`3987c26`).
5. Cross-store crash atomicity not provided (`2337a95`).
6. Remaining ~20 duplicated lines between local CK2 and CK1 branches after `a279a13` (doc `e6edb89`).
7. Legacy-blob parsing before the boot-id field existed: not verified (review record section 10, doc).
8. Not verified by anyone per the project's own record: real StrongBox/TEE, a real device or emulator `InputConnection`, release-APK scan, lint, dependency and secret scanning, independent review (`dbba42e`, `93b52e4` [message]; README at HEAD).

Superseded statements:
- Foreign counter reset on any success (`6c271a9`) superseded by `100aeab`.
- "A wipe erases every rate-limit record" (T03; `2337a95` era) superseded by `d5688ca`.
- Wipe retry completes on an unconfigured vault (`2337a95`) superseded by `231b53b`.
- Key level mapping (`97d8de5` era) superseded by `1ff9091`; refusal and SOFTWARE texts superseded by `3cb5d3b` -> `3987c26` -> `93b52e4` and `4ebc896`.
- Message "explicitly locked" superseded by "locked or expired" (`ba9aa85`).
- Decrypt milestone at publication superseded by display confirmation (`80b6c6d`, `fba08e0`).
- The lock-order analysis was marked outdated by the merge and not rerun (`fba08e0`).

Authorship notes stated in messages: Claude co-wrote most branch commits; `aee61b5` was co-written by other models; `fa1c9b8` production code was produced by a local model from a spec (`fa1c9b8` [message]). These are statements, not a quality claim.

## 10. Evolution timeline (decisive commits)

| Date | Commit | What it did |
| --- | --- | --- |
| 2026-11-17 | `6fa0816` | first implementation: Argon2id, KDF subkeys, CK1/CK2, AES-GCM KeyStore key, 5 min session, 2 free attempts and 15 min cap |
| 2026-11-17 | `c907bee`, `6c271a9` | AAD in hardware sealing, v3 envelope AAD; foreign bucket (multi-bucket rate limit) |
| 2026-11-17/18 | `d033250`, `4f415f8`, `e56ebb6` | 49,093 byte plaintext limit; memory scrubbing; explicit (bucketId, keyGen) and v4 AAD |
| 2026-11-18 | `be514ec`, `de7bbdb` | completion flags; synchronous sensitive-state gate and sequences |
| 2026-11-19/20 | `dbba42e`, `8dc4620`, `2337a95`, `231b53b`, `80b6c6d`, `b55873f` | B1 to B6 review; atomic wipe; wipe rejected with no vault; boot id and verified deletes; clipboard filter |
| 2026-11-22 | `c777e2f`, `d98e813`, `d5688ca`, `100aeab` | lease registration; key origin; foreign throttle carried across wipe; per-token counters |
| 2026-11-23 | `9c9dcfa`, `b8a701b`, `97d8de5`, `636c83e`, `1ff9091`, `803a796` | sealer contract; hooks removed; truthful levels; refusal policy A; UNVERIFIABLE mapping; lock-overtaken rule |
| 2026-11-24 | `93b52e4`, `a279a13`, `fa1c9b8`, `ba9aa85` | PR #6 review answers; shared helper; lock fails diagnostic too; expiry text |
| 2026-11-24 | `2a6f338` | HEAD: test cleanup only (assertions that cannot fail removed) |

## Not shown by the history

- Exact Argon2id numeric limits and measured cost; whether the INTERACTIVE profile is a deliberate choice (no rationale in messages read).
- Rate-limit schema steps between 1 (`6fa0816`) and 3, and the exact on-disk byte layout of sealed state.
- The number of KeyStore generations kept, the journal byte format, and any key rotation of the vault wrapping key.
- Behaviour on real hardware: StrongBox/TEE results, boot id source on real devices, deep-sleep expiry timing (`ba9aa85` states it is not verified).
- Exact content of the foreign-branch fix, and any decision on a forgiveness (decay) rule for per-token counters ("can be added later without a format change", `100aeab`).
- Whether CI (`ed55106` and later) runs the crypto tests; not read.

## 11. Amendments (2026-12-01, strongbox inspection and lock change)

This section describes the production code of branch `hardening/strongbox-inspection-lock` (tip `e160d5a`), file `app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt` and one call in `SecureVaultRepository.kt`. Every statement is marked "by reading": Claude (the assistant) read the code, and no spec test pins this prose. Nothing here was verified on real StrongBox or TEE hardware. Sections 1 to 10 are left as they were; the list at the end of this section names the statements they contain that this section makes stale or incomplete.

11.1 `prepareWrappingKey()` (by reading).
- It is an abstract member of `HardwareVaultSealer` (no default body) and returns a `HardwareBackingLevel`.
- Besides `seal()`, it is the only place that creates the vault wrapping key: the private `getOrCreateKeyLocked()` has exactly these two callers.
- Under the wrapping monitor it removes the legacy v1 key (`deleteAliasVerified` on `LEGACY_KEY_ALIAS`), returns the existing key if there is one (never regenerates it), otherwise generates a key through the creation chain of 3.2, and returns the level of that key from `inspectKeyBackingLevel`.
- It never throws: any failure (including a failed legacy delete or a failed commit of the status) is caught and reported as `UNVERIFIABLE`. The result is never `UNKNOWN`, because the level comes from `inspectKeyBackingLevel` (which returns STRONGBOX, TRUSTED_ENVIRONMENT, SOFTWARE or UNVERIFIABLE) or is `UNVERIFIABLE`.
- A newly generated key is marked unadopted in the same commit as its protection status: `recordProtectionStatus` puts `PREF_UNLOCKED_DEVICE_REQUIRED`, `PREF_PROTECTION_WARNING` and `PREF_KEY_PROVISIONAL = true` in one `commit()`. If that commit returns false, the key is removed (`recordProtectionStatusOrRemoveKey`) and the failure is rethrown, which `prepareWrappingKey()` turns into `UNVERIFIABLE`.
- `prepareWrappingKey()` does not adopt the key; adoption happens in `seal()` (11.5).

11.2 The three status getters (by reading). `getHardwareBackingLevel()`, `isUnlockedDeviceRequired()` and `getKeyProtectionWarning()` are read-only inspections, all built on the private `inspectWrappingKey()`, which reads key presence, stored status and KeyInfo in one critical section of the wrapping monitor.
- With no wrapping key they return `UNKNOWN`, `false` and `null`. In this state `UNKNOWN` means that no wrapping key exists; it no longer means "not checked yet" (3.3). With a key that cannot be read, or whose KeyInfo cannot be read, the level is `UNVERIFIABLE`.
- They never create a key, never replace or delete one, and never commit the metadata preferences. The legacy v1 key is left alone by them (only `prepareWrappingKey()` and `seal()` remove it).
- The two cache fields of the earlier code are gone from the class. For a key that exists but has no stored status, the fallback warning ("Key protection state unknown; re-seal recommended" with a secure lock screen, "No secure lock screen; unlocked-device key binding disabled" without) is computed again on every call from `isDeviceSecure()`. `getKeyProtectionWarning()` appends a note for the levels SOFTWARE and UNVERIFIABLE to the stored or fallback warning.
- If the inspection itself throws, the result is level `UNVERIFIABLE`, binding `false`, warning `null`.

11.3 Repository (by reading). In `SecureVaultRepository.kt` the new-vault check (the `!isConfiguredBefore` branch, check 1 of 3.5) calls `vaultSealer.prepareWrappingKey()` and, for a level that is not verified hardware, calls `discardUnadoptedWrappingKey()` inside `runCatching`. The status flow (`vaultSealer.getHardwareBackingLevel()`, `isUnlockedDeviceRequired()`, `getKeyProtectionWarning()`) and the repository's own `getHardwareBackingLevel()` still call the getters, which only inspect.

11.4 Two process-wide monitors (by reading). Both are private objects in the companion of `StrongBoxKeyStoreManager`, so they are shared by every instance in the process.
- `WrappingMonitor`: the wrapping key and everything that describes it: `prepareWrappingKey()`, the lookup/creation and adoption step of `seal()`, `discardUnadoptedWrappingKey()`, `inspectWrappingKey()` (the three getters), the pending adoption flag and every access to the metadata preferences.
- `RateLimitMonitor`: the rate-limit keys and the foreign install markers (preparation, lookup, listing, retirement and deletion, `getRateLimitKeyBackingLevel`).
- `deleteKeysExcept` takes `WrappingMonitor` first and then `RateLimitMonitor`. No code reads as taking the wrapping monitor while holding the rate-limit monitor.
- `unseal` and `unsealRateLimit` take no monitor. In `seal` and `sealRateLimit`, only the key lookup (and adoption, for `seal`) is inside a monitor; `Cipher.getInstance`, `init`, `updateAAD` and `doFinal` run outside both.

11.5 The pending adoption flag (by reading). `pendingAdoption` is a companion-level `private var`, guarded by the wrapping monitor.
- `adoptWrappingKeyLocked()` (called by `seal()` before it encrypts) commits `PREF_KEY_PROVISIONAL = false` when the marker reads unadopted, or when `pendingAdoption` is true and the preferences still contain the marker entry. It makes no commit when the marker reads adopted or is absent and no failed adoption is pending.
- If that commit returns false, `pendingAdoption` is set to true and the call throws, so no blob is produced by that attempt. The reason in the code comment: Android has already applied the edit to the in-memory preferences, so without the flag a retry would read the marker as adopted and skip the commit.
- While the flag is set and the marker entry exists, the next `seal()` commits again. The flag is cleared by: a successful adoption commit; the creation of a new wrapping key (`getOrCreateKeyLocked()` sets it to false just before it generates a key); `discardUnadoptedWrappingKey()` after the key was deleted; and `deleteKeysExcept` when the wrapping key is gone. `discardUnadoptedWrappingKey()` itself decides only by the marker and does not read the flag.

11.6 What this section does not claim.
- That `seal()` does the lookup and the adoption in ONE critical section is by reading only. Mutant P13 (adoption in a second critical section after the lookup) survives the full suite, and the only test that can catch it fails only sometimes; this stays open as P13 in the review record (docs/SECURITY_REVIEW_B1-B6.md, sections 9.5, 10 and 11).
- No statement in this section was verified on real StrongBox or TEE hardware.
- Real-thread behaviour (the lock order, no deadlock) is by reading; the draft's own note (section 9) that the earlier lock-order analysis was not rerun is not replaced by anything here.

### Statements of the draft that this amendment makes stale or incomplete

- Line 64 (3.1): "legacy v1 cleaned up" and the legacy-delete rule remain true only for `prepareWrappingKey()` and `seal()`; the getters no longer do any cleanup (11.1, 11.2).
- Line 69 (3.2): "the cache is written only after the commit" is stale; the cache fields no longer exist (11.2).
- Line 71 (3.3): UNKNOWN described as "not checked yet"; it now means that no wrapping key exists (11.2).
- Line 81 (3.5, check 1): "the wrapping key's level" is now obtained through `prepareWrappingKey()` (11.3).
- Line 89 (3.6): lists `isUnlockedDeviceRequired` and `getKeyProtectionWarning` as abstract, which stays true; incomplete: `getHardwareBackingLevel` is abstract too, `prepareWrappingKey` is a new abstract member, and the three getters are read-only (11.1, 11.2).
- Line 84 (3.5, refusal policy bullet: "an unadopted marker ... cleared by `seal()`"): incomplete: the marker is written with the status by key creation, adoption by `seal()` has the pending flag retry (11.5).
- Lines 92 and 274 (3.6 and 9, item 2): the name `getOrCreateKey()` is the old name; the code now has the private `getOrCreateKeyLocked()`, reached from `prepareWrappingKey()` and `seal()` (11.1). Line 92 also says nothing about the pending adoption flag (11.5).
- Line 289 (9, superseded statements): the lock-order note says nothing about the two monitors of 11.4.
- Section 3 as a whole: no description of the two monitors, `prepareWrappingKey()` or the pending adoption flag (11.1, 11.4, 11.5).

### Discrepancies found

None. Each statement requested for this section matches the code read. Two points of precision recorded here: `prepareWrappingKey()` is "never UNKNOWN" because it returns a level from `inspectKeyBackingLevel` or UNVERIFIABLE, and the "cleared by creating a new key" clearing happens just before generation, not after a successful one.

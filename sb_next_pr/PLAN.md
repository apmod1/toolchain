# Next PR: read-only key inspection, an explicit "prepare" step, one lock, and a test double that stops lying

UPDATE 2026-12-01: the first PR (#29) is MERGED; `origin/main` = `3b6c43c` (merge commit, tree identical to `a535b30`), and this branch was fast-forwarded to it, so this PR is based directly on `main`, not stacked. (Earlier text: base was `hardening/strongbox-keystore-manager` at `a535b30`, first PR not opened.) Work happens in the worktree `/home/vboxuser/CipherKey1-sb-next` on the new local branch `hardening/strongbox-inspection-lock` (created from `a535b30` on 2026-12-01; the old worktree `/home/vboxuser/CipherKey1-strongbox` was removed). Agent worktrees for the code, tests and mutants packages are created from THIS branch's tip, not from the old one. That rebase is already done (fast-forward).
Not public. Written 2026-12-01. Tags: [R] read from code, [I] inferred, [S] read from AOSP source by an agent.

Owner answers so far: the adoption gap and the faithful-fake mode are IN this PR. DECIDED 2026-12-01 (section 7 has the reasons): D1 companion-level lock; D2 TWO monitors (the status flow has no flowOn, so the getters run on Main, and the tech-debt plan has no item that moves them; re-check the whole plan file before the lock map is final); D3 accepted (getters never delete the v1 key); D4 accept and document ("Checking..." stays, no UI change); CACHE: option 1 (drop the two cache fields, read metaPrefs inside the lock; no metaVersion counter).

---

## 0. What this PR does, in four lines

1. `getHardwareBackingLevel()`, `isUnlockedDeviceRequired()`, `getKeyProtectionWarning()` become read-only. They never create, delete or commit anything. They are rewritten AND locked in ONE pass; the old getOrCreateKey()-based versions are never locked.
2. New abstract `HardwareVaultSealer.prepareWrappingKey(): HardwareBackingLevel` creates the key. `configurePassword` (SecureVaultRepository.kt line ~723) calls it instead of the getter. That is the only line this PR changes in that file.
3. One lock inside `StrongBoxKeyStoreManager` around key creation, adoption, metadata commits, deletion, the three getters, and the rate-limit and marker operations. Cipher work stays outside it.
4. The test double for failed `SharedPreferences.commit()` is made faithful (memory first, then return false), the tests get named for the view they check, and the adoption gap is fixed and pinned.

Acceptance criteria this closes: status getters never create `KEY_ALIAS`; concurrent create/inspect/delete cannot overwrite `KEY_ALIAS` or corrupt `metaPrefs`; regression tests for read-only getters and concurrent `getOrCreateKey()`.

---

## 1. Verified facts [R unless tagged]

- `getHardwareBackingLevel()` calls `getOrCreateKey()` then inspects; the other two call it through `runCatching` when the cache is empty; `getKeyProtectionWarning()` also nests a call to `getHardwareBackingLevel()` (StrongBoxKeyStoreManager.kt ~455-476).
- `configurePassword` creates `KEY_ALIAS` only through the getter: `val level = vaultSealer.getHardwareBackingLevel()` then `if (!level.isVerifiedHardware)` (SecureVaultRepository.kt ~723-724). A read-only getter returns UNKNOWN there and every new vault is refused. `keyProtectionRefusal(UNKNOWN)` does not throw: it returns an `IllegalArgumentException` that `configurePassword` wraps in `Result.failure` ("Internal error: key protection level UNKNOWN is not a refusal level").
- The status flow creates the key today: `buildVaultStatusSnapshot` calls all three getters (~580-582) and the result of `configurePassword` calls them again (~892-894).
- The getters already run on the main thread: `vaultStatusFlow` has no `flowOn`, and is collected in `MainViewModel`'s viewModelScope and in the IME's `serviceScope` (Main.immediate). After this PR they never generate; they can only wait behind a thread holding the lock. A StrongBox generation can take seconds, so the wait is real but small. A `.flowOn(io)` would fix the root cause but touches SecureVaultRepository.kt: separate follow-up.
- `unseal()` and `unsealRateLimit()` load their key straight from the KeyStore and never call `getOrCreateKey()`: they stay lock-free.
- The legacy v1 key is deleted only inside `getOrCreateKey()` (line ~213), so today every status read of an existing vault does it. See decision D3.
- `UNKNOWN` means "not checked yet" (README, CryptoModels.kt:23); `isVerifiedHardware` is an allowlist, so UNKNOWN is false; `getKeyProtectionWarning` adds a level note only for SOFTWARE and UNVERIFIABLE, so a null warning for an absent key is consistent. `getRateLimitKeyBackingLevel` returns UNVERIFIABLE for a missing key; that asymmetry is intended and the KDoc must say so.
- Implementers of the interface: `StrongBoxKeyStoreManager`, `StrictFakeHardwareVaultSealer`. The `by delegate` wrappers (ClearVaultAtomicityTest.FaultSealer, TemporaryLeaseScrubTest.ParkingSealer, ForeignThrottleAcrossWipeTest.FaultSealer, three anonymous objects in SecurityAuditRegressionTest) compile unchanged. Only `VaultCreationKeyPolicyTest.LevelOverrideSealer` overrides `getHardwareBackingLevel` and must override `prepareWrappingKey`. `HardwareVaultSealerContractTest` needs the new method abstract with no default body.
- No cached backing-level field exists; only `cachedUnlockedDeviceRequired` and `cachedWarning`.
- [S] Android `SharedPreferences.commit()` applies the edit to the in-memory map before the disk write and never rolls it back (see section 3).

---

## 2. Design

### Signature sheet (the only thing all three agents share)

```kotlin
interface HardwareVaultSealer {
    /** Creates the vault wrapping key if absent (first removing the legacy v1 key), marks a NEW key unadopted
     *  (wrapping_key_provisional_v2=true, same commit as the status), returns the key's level. An existing key is
     *  reused, never regenerated. Never throws; any failure -> UNVERIFIABLE. Never returns UNKNOWN. Abstract. */
    fun prepareWrappingKey(): HardwareBackingLevel
    fun getHardwareBackingLevel(): HardwareBackingLevel   // inspection only
    fun isUnlockedDeviceRequired(): Boolean                // inspection only
    fun getKeyProtectionWarning(): String?                 // inspection only
}
// StrongBoxKeyStoreManager: one private monitor (decision D1 decides where it lives)
```

### Getter contract (observable statements; this is all the test agent gets)

| State | getHardwareBackingLevel | isUnlockedDeviceRequired | getKeyProtectionWarning |
|---|---|---|---|
| `KEY_ALIAS` absent (fresh, after clearVault, after discard), whatever the metadata holds, stale metadata included | UNKNOWN | false | null |
| `KEY_ALIAS` present | the KeyInfo level (STRONGBOX, TRUSTED_ENVIRONMENT, SOFTWARE) or UNVERIFIABLE if key or KeyInfo cannot be read | the stored boolean; false for a key without metadata | the stored warning, or today's fallback texts for a key without metadata, plus the level note for SOFTWARE and UNVERIFIABLE |

Every getter, in every state: never generates a key (`generateKeyCalls` unchanged), never deletes anything (the legacy v1 key included, see D3), never commits `metaPrefs`; reads the key, the metadata and the KeyInfo inside one locked block; `getKeyProtectionWarning` uses one private helper, not a nested public call.

Cache contract (DECIDED 2026-12-01, option 1; supersedes the earlier "keep the cache fields"): there are NO cache fields. `cachedUnlockedDeviceRequired` and `cachedWarning` are removed. Every getter reads `metaPrefs` inside the lock (SharedPreferences is already an in-memory map after first load, and is shared by every manager on the same Context, so there is no cross-instance staleness). One private helper `readProtectionStatusLocked(keyExists)`: key absent -> (false, null) without reading metaPrefs; key present and `metaPrefs.contains(PREF_UNLOCKED_DEVICE_REQUIRED)` -> the stored boolean and warning; key present without that entry -> false plus the fallback text chosen by `isDeviceSecure()`, recomputed on every call (before: computed once per manager instance and frozen; this is a deliberate behaviour change, truthful when the lock screen changes; document it). `recordProtectionStatus` only commits; `deleteKeysExcept` and `discardUnadoptedWrappingKey` have no cache to reset. `ProtectionMetadataOnDeleteTest` (3 same-instance tests, commit `4efb97d`, the one at line ~142 writes metaPrefs directly) and the three existing cache-reset pins keep their meaning because the getters read through; they must still pass unchanged (if one needs a change, that is a finding, report it). VERIFY before the test agent starts: no test expects a live manager to ignore a direct metaPrefs write (UnadoptedWrappingKeyTest lines ~156/176 write markers directly; read them).

Companion-level state (D1), all guarded by the wrapping-key monitor: the monitor itself, and `adoptionPending`. `adoptionPending` must be companion-level too, otherwise manager B (same preferences) reads the marker false from memory after manager A's failed adoption commit and skips the commit. Use the guard `needsAdoption = marker reads true || (adoptionPending && metaPrefs.contains(PREF_KEY_PROVISIONAL))`: on AOSP after a failed putBoolean(false).commit() the key is present with false, so the retry commits; after a test (or a wipe) removes the entry, a stale static flag cannot leak into another test. Clear the flag on successful adoption, in discard, in deleteKeysExcept, and when a key is generated. Add a two-manager variant of G1 (G1b) and a mutant "flag per instance".

### Lock map (REWRITTEN 2026-12-01 for D1 companion + D2 two monitors; the older single-lock text below is superseded where it conflicts)

Two companion-level monitors. WRAPPING monitor W: `prepareWrappingKey`; the lookup-or-create-AND-adopt section of `seal` as ONE block (Cipher work after it, outside); `discardUnadoptedWrappingKey`; the three getters; `adoptionPending`; every `metaPrefs` access. RATE-LIMIT monitor R: `prepareRateLimitKey` / `getOrCreateRateLimitKey`, the key lookup in `sealRateLimit`, `retireOlderRateLimitKeys`, `deleteRateLimitBucketKeys`, `getMaxRateLimitKeyGen`, `getRateLimitKeyGenerations`, `listRateLimitBuckets`, `ensureForeignInstallMarker`, `getRegisteredForeignInstallIds`, `deleteForeignInstallMarker`, `getRateLimitKeyBackingLevel`. `deleteKeysExcept` takes W then R (fixed order, always W first). RULE: never take W while holding R. Call graph checked by reading (2026-12-01): `getOrCreateKey()` is called only from prepareWrappingKey, the three getters and seal; no rate-limit method reaches it or `metaPrefs`; `generateKeyForAlias(alias, recordTelemetry = false)` never records status (four guards, lines 262/274/292/303 in the S commit's file). `unseal`/`unsealRateLimit` lock-free. The test fake KeyStore uses a ConcurrentHashMap (RobolectricSecurityTestSupport.kt:154), so concurrent alias writes and enumeration are safe in tests. discard rule for the pending flag: `discardUnadoptedWrappingKey` returns without deleting when the marker entry is absent; when the marker reads true it deletes; discard IGNORES the pending flag and decides on the marker alone, as today (so after a failed adoption commit the in-memory marker reads false and discard keeps the key; that is the safe direction, a key that may guard a vault is never deleted). A seal cannot have succeeded while the flag is set (a failed adoption commit throws), and a successful adoption clears the flag.

Old single-lock text (superseded): hold the lock in: `prepareWrappingKey`; the lookup-or-create-AND-adopt section of `seal` as ONE block; `discardUnadoptedWrappingKey`; `deleteKeysExcept` (cache reset, deletes, metadata clear); the three getters; `getOrCreateRateLimitKey` (via `prepareRateLimitKey`, the lookup in `sealRateLimit`, `ensureForeignInstallMarker`); `retireOlderRateLimitKeys`, `deleteRateLimitBucketKeys`, `deleteForeignInstallMarker`; `getRateLimitKeyGenerations`, `getMaxRateLimitKeyGen`, `listRateLimitBuckets`, `getRegisteredForeignInstallIds`; `getRateLimitKeyBackingLevel`.

Do NOT hold it in: `unseal`, `unsealRateLimit`, the Cipher section of `seal` and `sealRateLimit`, and the private helpers (they assume the caller holds it; name them `...Locked`). `synchronized` is re-entrant; nested calls today: seal -> getOrCreateKey -> generateKeyForAlias -> recordProtectionStatusOrRemoveKey; seal -> adoptWrappingKey; getKeyProtectionWarning -> getHardwareBackingLevel; prepareRateLimitKey -> getOrCreateRateLimitKey -> generateKeyForAlias; discard -> deleteAliasVerified.

The sealer is a synchronous leaf with no callbacks into the repository, and `authMutex` is taken outside it, never inside, so there is no lock inversion.

---

## 3. THE PROBLEM WITH THE TESTS: they have been playing make-believe

Say it straight. Every test that injects "the metadata commit failed" does it through `FailingCommitPrefs`, and `FailingCommitPrefs` is a liar.

When its `commit()` fails, the double throws the edit away completely. Not applied to disk, not applied to memory, gone, like it never happened. That is a clean, polite, well-behaved world where a failed commit changes nothing.

Android does not live in that world. [S] AOSP `SharedPreferencesImpl` (read at android-8.0.0_r1, android-14.0.0_r1 and main): `commit()` calls `commitToMemory()` FIRST, which edits the in-memory map under `mLock`, and only then writes the file. If the write fails, `writeToFile` sets a false result and walks away. There is no rollback. No reload. The map keeps the new values. A failed `clear().commit()` leaves the map cleared while the disk still holds the old file (restored from the backup at the next load). The Javadoc says nothing about any of this.

So the process that made the failed commit keeps reading the new values, and a restart brings the old ones back only if no later commit has written the map to disk in the meantime. Our tests can only see the restart. They have been proving "a restarted process would see nothing" and we have been reading that as "a failed commit leaves nothing behind". Those are not the same sentence, and the difference is where the bugs live.

What this broke, concretely:

- `a failed commit leaves no unpersisted claim in memory` passes because the double is polite. In THAT test the removal succeeds, so the claim belongs to no key and no getter loads it as key properties; the test is not wrong about its scenario, it just cannot see the process view. The claim only matters in the DOUBLE failure (commit fails, removal fails): then the key survives, and on real Android the status sits in the preferences map and the next getter with an empty cache loads it into the cache fields. The two cache fields were protected (`cbb0c55`); the thing they reload from was not.
- The double failure (commit fails, then key removal fails): on disk the key has no status and no marker, and a restart reads it that way UNLESS a later commit to the same preferences succeeded first. A commit writes the WHOLE in-memory map. Example: the same process calls `seal()`, `adoptWrappingKey` reads the marker as true from memory and commits false, that commit succeeds, and the failed commit's status and the marker (now false) reach the disk. After a restart the key is recorded and adopted, the opposite of "nothing is stored". In the same process, before any such commit, the key reads as recorded and unadopted and `discardUnadoptedWrappingKey()` would delete it. The first KDoc said "left for the next attempt", then said half the truth. Both are corrected (commits on the branch, 2026-12-01).
- Every future test for the absent-key guard that simulates a failed `clear().commit()` ("stale metadata after a failed clear", test A5) would have modelled the restart view and called it the process view.

Nothing here is a vulnerability anyone can reach today (nobody uses the app, the trigger is a rare double failure, no device was involved). But this is a security app, and the test double is the evidence. Evidence that only tells you the polite half of the story is not evidence, it is a bedtime story.

Unknown, not assumed: whether Robolectric's preferences behave like AOSP for a failed commit. The double wraps whatever Robolectric provides, so T2 must check it.

---

## 4. THE ADOPTION GAP, IN FULL (in this PR)

Status: found by reading code plus the AOSP behavior above. Not executed. Not covered by any test. Latent, not reachable through any current call site I found.

### The mechanism

- A newly generated wrapping key is stored with `wrapping_key_provisional_v2 = true` (the "unadopted" marker), in the same commit as its status.
- `seal()` first calls `adoptWrappingKey()`. If the marker reads true it commits `marker = false`. If that commit returns false it throws, and that attempt produces no blob. By design.
- On Android the in-memory map now says `marker = false`. The disk still says `true`.
- The user retries. `seal()` calls `adoptWrappingKey()` again. `metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)` reads the in-memory map: false. It returns at once, with no commit. Encryption proceeds. A vault is sealed under a key whose stored marker says "never used".
- The disk is repaired only when SOME later commit to the same preferences succeeds (a commit writes the whole map). Until then, or if the process dies first, the marker on disk is stale.
- After a restart: a key that sealed something, and a marker that says it did not.

### Why that matters

`discardUnadoptedWrappingKey()` trusts that marker as its only proof that nothing is sealed under the key. A stale `true` means it would delete a key that guards a vault. The interface KDoc used to promise "no vault may lose its key through this call". That promise was bigger than the code could keep alone.

### Why nothing reaches it today [R]

The repository calls discard only in the refusal branch of `configurePassword` for a vault that is not yet configured (`!isConfiguredBefore`), before `seal()` runs. A configured vault never enters that branch. Rotation never calls it. So a vault that really exists is never in a position to be discarded. That is a fact about the current call sites. The sealer does not enforce it. The KDoc now says so (callers must call it only when no vault exists).

### The same mechanism, other direction

A failed `clear().commit()` inside `discardUnadoptedWrappingKey()` (after the key is deleted): memory cleared, disk still holds the old marker and status. A stale marker for a key that no longer exists. The next key's `recordProtectionStatus` rewrites status and marker in one commit, so it heals itself, but the absent-key guard must not let a getter report that stale data as the properties of a key that is gone.

### The fix to put in this PR

Keep the in-memory truth from outrunning the disk with a PENDING flag, not an "adopted" flag. Set `adoptionPending = true` when an adoption commit fails; clear it when an adoption commit succeeds or when a key is generated or discarded. `adoptWrappingKey()` commits marker = false whenever the marker reads true OR `adoptionPending` is set. The design with an "adopted" flag that starts unset and commits until it is set is WRONG: after every restart the first `seal` on a key that is already adopted, or that predates the marker, would commit, which breaks the pin "sealing under a key without the marker makes no commit, so failing commits cannot stop it" and lets a failing preferences commit stop an existing vault from sealing. All under the lock, in the same critical section as the key lookup, so `discard` cannot interleave between lookup and adoption.

Alternative the owner can pick instead: leave the code, pin the invariant with a test only ("discard is never reached for a configured vault"), and write the limit into the docs. Recommendation: do the fix. The block is being locked anyway, the change is small, and the test exists once the faithful double exists.

### Tests for it (need the faithful double, section 5)

1. G1 `adoption commit fails, retry in the same process: the second seal still commits the marker` (memory-first double: edit applied to memory, commit returns false once). Fails on the current code (the retry makes no commit), passes with the flag.
2. G2 `after a failed adoption commit and a restart (a fresh manager over the stored view), the marker is still true and discard may remove an unsealed key` (restart view: documents that the disk really said true).
3. G3 `a key that sealed something is never discarded, in the same process and after a restart` (the one that matters: seal succeeds after a failed adoption, then a fresh manager, then discard must not delete the key; fails on the current code).
4. G4 `discard is not reachable for a configured vault`: a repository-level test that counts `discardUnadoptedWrappingKey` calls across unlock, rotate, failed unlock and `configurePassword` on a configured vault (a counting delegating sealer).
5. G5 `failed clear in discard: the getters report absent-key defaults, not the stale status` (this is A5, rewritten with the faithful double, with the same-process and the restart variant).

---

## 5. THE FAITHFUL-FAKE MODE: one line per test for the view it checks

New mode in the test support (T2): `FailingCommitPrefs(mode = MEMORY_FIRST)`. It must do three things, not one: (1) on a FAILED commit, apply the edit to the in-memory map, return false, and leave a separate "disk" copy untouched; (2) on a SUCCESSFUL commit, copy the WHOLE in-memory map to the disk copy, exactly like AOSP, because otherwise the double gets the later-commit healing wrong (the case where a successful `seal()` adoption writes the failed commit's status and marker to disk); (3) a restart factory that builds a fresh preferences object from the disk copy, which G2, G3 and every restart-view test need. Two read helpers: `processView()` (the preferences object) and `diskView()` (what a fresh process would load). The old mode stays, and is named `DISK_ONLY`, so the old tests keep passing and say what they check. Before building on any of this, T2 must first CHECK what Robolectric's own preferences do for a failed commit (unknown today), so the double is calibrated against something real.

| Test | View it checks |
|---|---|
| `a failed commit leaves no unpersisted claim in memory` | rename: disk view (restart). Add the sibling below |
| NEW `after a failed status commit the same process still reads the status from the preferences` | process view (memory-first double) |
| NEW `after a failed status commit and a failed removal the key reads as recorded and unadopted in this process` | process view |
| NEW `after a failed status commit and a failed removal a fresh manager sees no status and no marker` | restart view, no later commit |
| NEW `after a failed status commit and a failed removal, a successful seal in the same process writes status and marker to disk` | process view then restart view (the whole-map write) |
| `a removal that fails ... leaves the key in the KeyStore unrecorded and without the unadopted marker` | restart view; add the process-view assertions in a sibling |
| NEW `discard in the same process removes a key whose status commit failed (marker readable from memory)` | process view |
| NEW `a failed clear in discard leaves memory cleared and disk with the old marker` | both views, asserted separately |
| G1-G3 (adoption gap) | G1 process view, G2 restart view, G3 both |
| A5 `stale metadata after a failed clear is not reported as key properties` | both views, one test each |
| `ProtectionMetadataOnDeleteTest` (7 + 3 tests) | unchanged: failures there come from the KeyStore delete, not from a prefs commit; see section 8 |

Naming rule for every commit-failure test from now on: the name states the view ("same process" or "after a restart").

---

## 6. Work packages for three agents (each gets only what it needs)

Worktrees `-code`, `-tests`, `-mut`, all off one base. Builds go through `~/toolchain/sb_build.sh <worktree> --tests ...` (flock-serialized, copies results to `<disk>/strongbox-build/results/<worktree>/` before releasing the lock; the output directory is wiped by the next run). Mutant drivers go in `~/toolchain/sb13_*.py`, never in /tmp or the scratchpad (the scratchpad was wiped by a crash once). The mount path under `/run/media/...` can change; the script reads `M`.

**S (stub) is written by the COORDINATOR, not the code agent**, because it crosses all three roles: the interface method, the manager's `prepareWrappingKey` with the OLD body (getOrCreateKey + inspect, wrapped to return UNVERIFIABLE on failure), the `configurePassword` line, the fake's `prepareWrappingKey` (return the same value the fake's getter returns today and whatever tests configure; check before writing). One commit on the branch tip. Every old test except `LevelOverrideSealer` still passes on S.

| Agent | Reads | Writes | Must NOT see |
|---|---|---|---|
| CODE | signature sheet, getter contract, cache contract, lock map, hold-time rules, adoption flag design | `StrongBoxKeyStoreManager.kt` only | any test file, docs, other worktrees, the main checkout |
| TESTS | signature sheet, getter contract (observable statements), section 5, section 4 tests | `app/src/test/...` incl. the two support files | `StrongBoxKeyStoreManager.kt`, `SecureVaultRepository.kt`, any `src/main` |
| MUTANTS | the signature sheet, the mutant list, the production file (it is the target), test class and test NAMES only | `~/toolchain/sb13_*.py`, a results table | test bodies |

TESTS proves failing-first on S + T1 + T2 (the old getters still create the key, so T3 tests compile and fail on assertions), and again after the code lands. Survivors from MUTANTS go back to TESTS through the coordinator; MUTANTS never edits tests.

Concurrency tests must be deterministic: poll `Thread.getState() == BLOCKED` on the waiting thread, fail if it finishes first; open every race window with the gate hooks (`beforeGenerate`, `onKeyStored`, commit hooks), never with sleeps. A timing-only negative gives a false pass on a loaded machine.

### Commit order (each green, one logical change each)

1. S + T1: explicit `prepareWrappingKey`, migrated old tests (they pass on the old getters).
2. T2: test-support hooks (`onKeyStored`, `beforeGenerate`, `generateKeyCalls` as AtomicInteger, the memory-first `FailingCommitPrefs` mode).
3. C3 + T3a: read-only getters + the lock on wrapping-key lifecycle, adoption flag, tests (A, G, wrapping-key concurrency). Run T3a on commits 1+2 first and record each failure.
4. C4 + T3b: lock on rate-limit and marker operations, tests B6/B7.
5. Docs: README Policy A (the text names `getHardwareBackingLevel()` as the creating call), SECURITY_REVIEW, diary entry, mutation table, plus the HANDOFF note for the refactor session (line ~723 now calls `prepareWrappingKey()`, the interface gained an abstract method, `LevelOverrideSealer`-style overrides must move), written into the strongbox entry with the marker method.

Full uncached suite after each assembled commit (expect 378 + new tests).

---

## 7. THE FOUR DECISIONS (owner) - ANSWERED 2026-12-01

ANSWERS: D1 = (b) companion-level lock. D2 = (b) two monitors (wrapping-key monitor + rate-limit monitor, fixed order, wrapping first), because `vaultStatusFlow` has no `flowOn` (SecureVaultRepository.kt ~605-630) and runs the getters on the collector's context (Main in MainViewModel; Main.immediate in the IME), and TECH_DEBT_PLAN.md has no item that moves them (the owner's rule: getters already on IO or planned for IO -> one monitor; stay on Main -> two). Extra for two monitors: `discardUnadoptedWrappingKey`'s `clear()` touches only wrapping-key entries (verified: the file holds only PREF_UNLOCKED_DEVICE_REQUIRED, PREF_PROTECTION_WARNING, PREF_KEY_PROVISIONAL; META_PREFS is used only in StrongBoxKeyStoreManager.kt), and the rate-limit path calls `generateKeyForAlias(alias, recordTelemetry = false)` and all four `recordProtectionStatusOrRemoveKey` calls sit behind `if (recordTelemetry)` (lines 262/274/292/303), so it touches no wrapping-key state; the lock-order test and a "wrong order" mutant are added. ProtectionStatusCommitFailureTest pins the guard for Steps 1-3 only; add a Step 4 case. D3 = (a) accepted; pin test: the getters leave a planted v1 key in place (reverses 12.10.1 in one respect; the diary says so). D4 = (a) accept and document: first-run and post-wipe screens show "Checking..." until a password is set; no UI change; the docs commit says so. CACHE = option 1 (section 2).

D2 VERIFIED BY READING (2026-12-01): TECH_DEBT_PLAN.md read in full (155 lines): its phases 0-5 are about evaluateBucketState, readAndUnsealJournal, decryptWithPassphrase, configurePassword and an optional file split; nothing moves vaultStatusFlow or the status getters to IO. A grep for flowOn, vaultStatusFlow, buildVaultStatusSnapshot, Dispatchers.IO and "main thread" over ~/toolchain/svr_refactor/drafts, the refactor HANDOFF.md, issue1.md and the svr-refactor memory note found nothing. Not read: ~/toolchain/svr_refactor/logs (no match by grep -rl). Result: getters stay on Main, so TWO monitors. If the refactor session ever adds flowOn(io), revisit (one monitor would then be enough).

ADDED TO THE TEST LIST (2026-12-01): (T-fallback) on a key with no metadata, the warning of the SAME manager changes when the lock screen changes (isDeviceSecure() recomputed per call); mutant "freeze the fallback on first read". (T-D3) the three getters leave a planted legacy v1 key in place. (T-step4) ProtectionStatusCommitFailureTest-style guard case for generateKeyForAlias step 4 on the rate-limit path (no status commit, no metaPrefs touch). (G1b) two managers over the same preferences: A's adoption commit fails, B's seal still commits the marker. (T-order) opposite-order deadlock check for the two monitors; mutant "wrong order". (T-stale-flag) a stale companion adoptionPending with the marker entry absent does not cause a commit.

(Original text of the decisions follows.)

## 7 (original). THE FOUR OPEN DECISIONS (owner)

### D1. Where does the lock live?
- (a) Per instance: `private val keyStoreLock = Any()` as first proposed. Same as (b) in production, because `SecureVaultRepository.getInstance` is a singleton and the app has one process.
- (b) Companion-level `private val KEY_STORE_LOCK = Any()` (recommended). The AndroidKeyStore and `cipherkey_keystore_meta` are process-wide, and tests build several managers over one fake KeyStore. A per-instance lock protects nothing across two managers.
- Changes: mutant M18 (per-instance instead of companion) is killed only by the two-manager test B7 under (b); under (a) B7 is dropped and the docs say "one manager per process is assumed".

### D2. One monitor, or two?
- (a) One monitor for everything (the original request). Simple. Downside: a StrongBox rate-limit key generation (seconds) blocks the three getters, which run on the main thread / IME through the status flow, during a lockout ticker.
- (b) Two: a wrapping-key monitor (`KEY_ALIAS`, metadata, getters, discard, `seal` lookup+adopt) and a rate-limit monitor (rate-limit keys, markers, enumerations). `deleteKeysExcept` takes both in a fixed order, wrapping first. The getters never wait behind rate-limit generation.
- Changes: one more mutant (wrong order) and one more test (opposite-order deadlock check); a short lock-order paragraph in the docs. Recommendation: (b) if D1 is (b), otherwise (a).

### D3. The legacy v1 key and the 12.10.1 decision
- Today every status read of an existing vault removes a lingering v1 key. A read-only getter must not delete anything.
- (a) Accept: the v1 key is removed only in `prepareWrappingKey` and `seal` (and by a wipe). This REVERSES the 12.10.1 owner decision "fails everywhere" in one respect: a vault whose legacy key cannot be deleted keeps reporting its real level through the getters, while `seal` and rotation still fail. `unseal` was never affected. Pin it with a test (the getters do not delete a planted v1 key).
- (b) Keep the delete inside the getters: contradicts the read-only contract and makes the getters mutate; the absent-key guard and the lock get uglier. Not recommended.
- (c) A separate explicit `cleanupLegacyWrappingKey()` called from somewhere neutral: more surface, more tests, for a key nobody has (nobody uses the app). Not recommended now.
- Recommendation (a). It needs an explicit "yes, this reverses 12.10.1".

### D4. The "Checking..." label
- After the change, on the first-run screen and after a wipe, `VaultScreen.kt` (~176, ~388) shows "Checking..." with "Inspecting Android KeyStore security level" indefinitely, because nothing creates the key until the user sets a password. Today it shows the real level, because the status read created a key.
- (a) Accept it for this PR and note it in the docs.
- (b) A small text change in the UI files (not SecureVaultRepository.kt, not the refactor) in its own commit: for UNKNOWN show a neutral text such as "Not created yet" and no spinner wording.
- (c) Make the status flow call `prepareWrappingKey()`: rejected, it puts creation back into inspection.
- Recommendation (b), as a separate commit, so the PR is honest to the user. The owner decides because it is user-visible text.

### Not blocking, left out of this PR
- (i) Rate-limit keys and `setUnlockedDeviceRequired(true)`: they already use the same `generateKeyForAlias` chain and therefore already inherit it. The concern is `sealRateLimit` throwing `UserNotAuthenticatedException`/`KeyStoreException` while the screen is locked, during failure accounting. A policy change, unrelated to inspection versus creation. Separate PR.
- (ii) Policy A trusting an unauthenticated SharedPreferences boolean for `isUnlockedDeviceRequired`: a real fix reads the binding from the key itself (needs checking what `KeyInfo` exposes). Separate design. Note: test 3 in `ProtectionMetadataOnDeleteTest` is the test that changes if this ever moves to KeyInfo.

---

## 8. Does any of this touch the item-2 tests in `ProtectionMetadataOnDeleteTest`?

Behavior: no. Wording: yes, a little, and it is already fixed.

- All three same-instance tests (and the 7 older ones) create their failure by making the KeyStore DELETE fail (`config.failDeleteEntryPredicate`), not a preferences commit. They read and write the real Robolectric preferences returned by `context.getSharedPreferences`, the same object the manager uses. The metadata commits in these tests succeed, so the failed-commit behavior of Android does not enter them.
- `deleteKeysExcept` clears the metadata only when the wrapping key is gone; in these tests the key survives, so the `clear().commit()` path is not even executed.
- What the third test pins (the manager re-reads what the preferences hold after `deleteKeysExcept` reset the caches) is exactly the contract the code agent must keep. It stays valid under the read-only getters (the getters read through to the preferences when the cache fields are null).
- The loose word: the test said "persisted", but a running process reads the in-memory map, not the disk. Renamed to "what the preferences hold" and its comment and message corrected (see the diary entry 12.10.12). The commit message of `4efb97d` keeps the old word; commit messages are not rewritten.
- One real dependency to remember for the next PR: this test reads through `getOrCreateKey()` today. Once the getters are read-only and the absent-key guard exists, the contract is the same (key present => read through), but the code agent must be told the cache contract in section 2 because it never sees the tests.

---

## 9. PROGRESS LOG (2026-12-01)

- S committed: `fd8aff1` (interface method, manager body = old getter body, configurePassword line, fake, LevelOverrideSealer). Full uncached suite on S before the commit: 378 tests, 0 failures, 0 errors (verified by test). Checked by reading: the old getter already caught every Throwable, so configurePassword's Result is unchanged.
- T1 discovery run (verified by test): a throwaway worktree at fd8aff1 whose three getters return UNKNOWN/false/null when KEY_ALIAS is absent (otherwise old behaviour): 378 run, 19 fail. The list is in ~/toolchain/sb_next_pr/T1_candidates.txt (UnadoptedWrappingKeyTest 6, VaultCreationKeyPolicyTest 7, LegacyKeyCleanupTest 1, KeyGenInvalidParamsFallbackTest 1, KeyProtectionTruthfulnessTest 1, ProtectionStatusCommitFailureTest 3). Migration rule: a test may only replace the creating call with prepareWrappingKey(); anything else a test needs is a finding to report, not a silent edit. Some of the 19 may need more than that (e.g. LegacyKeyCleanupTest "a failed legacy cleanup reads as UNVERIFIABLE": under the new contract the getter reports UNKNOWN for an absent key; the test must say which call it checks).

- 2026-12-01 later: commits on the branch: fd8aff1 (S, authorized), 6ec5140 (test support: MEMORY_FIRST/DISK_ONLY double, hooks, calibration; suite 380/0 verified), 2e25e55 (read-only getters, two monitors, pending-adoption flag, tests; merged suite 424/0 verified). 6ec5140 and 2e25e55 were committed WITHOUT the owner's per-commit word; disclosed; the owner chose "keep both". Failing-first evidence: on fd8aff1 + T1 + T2 the new tests gave 22 failures on assertions (G1, G1b, G3-after-restart, A1-A5, T-fallback, T-twomanagers, B1, B2 x3, B3, B4, B5-no-key), all 378 old tests green (verified by test, test agent's run4).
- Code agent deviations (all by reading): (1) deleteKeysExcept clears the pending flag only when the wrapping key is confirmed gone; (2) the flag is cleared just before generating a new key; (3) getKey throwing = key present but unreadable (UNVERIFIABLE + stored status), getKey null = absent; (4) inspectWrappingKey outer catch returns (UNVERIFIABLE,false,null); getKeyProtectionWarning then adds the "could not be verified" note (checked by reading). The code agent ran HardwareVaultSealerContractTest (6/0) under the old brief; later code agents compile only (sb_compile.sh).
- My test edits after the agents: inserted prepareWrappingKey() in 4 refusal tests of VaultCreationKeyPolicyTest and in two UnadoptedWrappingKeyTest tests; corrected two comments in VaultCreationKeyPolicyTest; flipped assertNotNull->assertNull in KeyProtectionTruthfulnessTest (and used prepareWrappingKey/UNKNOWN there) and ProtectionStatusCommitFailureTest because the contract says no key means no warning. OWNER ANSWER: revert those two flips and discuss (not yet done, files in use by the flakiness runs).
- Owner answers: rename "cached" tests/messages (names and messages only); HANDOFF.md edit allowed at the docs step (strongbox block only, marker method).

## 10. DOCS TODO: every change that came out of the mutation rounds (owner: document M7b AND the others)
Evidence base. Round 1 (mutants M1a..M20 specified by the coordinator, run on 24d1d4c, 22 mutants, 16 killed, 6 survived), round 2 (coordinator-specified reruns on 51dfd12: M6, M12, M13, M16, M17, M19, M7b, M15-1..3), round 2b (coordinator-specified reruns at de57fc1: BASE, M7b, M11 after the one-unit tests and the stale-flag rewrite; results in work/mut2b), round 3 (mutants designed by a new mutant agent, advisor-reviewed before the run; not yet done). The owner decided the current evidence is enough and a round 3 would be additional.
Changes caused by survivors or by tests that did not kill their expected mutant:
- M6 (lock order reversed in deleteKeysExcept) survived round 1: the T-order tests only checked "never deadlocks" and no code path takes the wrapping monitor while holding the rate-limit one. FIX: gap test "rate-limit operation completes while deleteKeysExcept waits behind a parked wrapping-key generation" (19f5e47). Round 2: killed.
- M12 (pending flag not cleared after a successful adoption) survived: no test counted commits after adoption. FIX: gap tests "later seals after a successful adoption make no commit" and "... after a failed adoption and a successful retry make no commit" (19f5e47). Killed in round 2.
- M13 (discard also acts on the pending flag) survived: reachable and safety-relevant; the stale-flag tests never called discard. FIX: gap tests "discard keeps the key after a failed adoption when the status preferences were cleared" and "... after a failed adoption followed by a successful retry seal" (19f5e47). Killed.
- M16 (outer catch of the inspection returns UNKNOWN) survived: nothing made the preferences throw. FIX: gap tests with unreadable status preferences (key present: UNVERIFIABLE, false, "could not be verified" warning; no key: absent defaults) (19f5e47). Killed.
- M17 (prepareWrappingKey returns UNKNOWN on failure) survived: the only test that targeted it was the red one. FIX: gap tests that prepareWrappingKey returns UNVERIFIABLE on a generation failure (no key left, the getters read as absent) and on an unreadable KeyInfo (19f5e47). Killed.
- M19 (pending flag not cleared by deleteKeysExcept when the key is gone) survived and is reported as EQUIVALENT by reading, not forced: after the key is gone the next seal or prepare has to generate a new key, generation resets the flag, a new key is written with the marker set in the same commit as its status, so its first seal commits whatever the flag says; only adoption reads the flag, and discard and the getters never do. Not falsified: it survived round 2 as well, with the new tests.
- M7 / M7b (getter locking): M7 (synchronized removed from a getter) was killed by B2 only; B4 (named "never a mix") did not kill it because it pauses only the deleter. M7b (key read inside the monitor, status-preferences and KeyInfo reads outside it) survived rounds 1 and 2: NO test pinned that a getter reads key, metadata and KeyInfo as one unit. FIX: KeyInspectionOneUnitTest (06ac4da): a getter is parked once at its first preferences read, or inside its KeyInfo lookup, while deleteKeysExcept starts; the deleter must be BLOCKED and the getter must return the planted answer; three getters x two park points = six tests (needs a monitor-based lock: a j.u.c lock would show WAITING). Added the hook beforeKeyInfoLookup to the fake KeyStore config. Round 2b: result in work/mut2b.
- B4 renamed (0e71e54) because its old name overclaimed (it cannot see a missing lock around a getter's read). Old: "B4 - a getter racing deleteKeysExcept returns the full key-present answer or the absent defaults, never a mix". New: "B4 - a getter racing deleteKeysExcept returns one of the two valid answers, present or absent". Body unchanged.
- T-stale-flag (M11 round 1: killed only by test 1; test 2 passed for the wrong reason): test 2 generated a new key first, which resets the flag, so it never held the stale state; test 1 left the flag set for later classes. FIX (69cd7ed): @After deletes the keys through the public API; test 2 rewritten to make the failed adoption itself, swap in empty status preferences keeping the key, seal with a new manager with no generate call between, and assert 0 commits, 0 applies, one key generated, blob unseals; @FixMethodOrder removed. Old name "T-stale-flag 2 - same process - right after that, a new manager sealing under a key with no marker still makes no commit". Round 2b: result in work/mut2b.
- T-step4 test 2 renamed (de57fc1; M15 round 1 killed by test 1 only): test 2 sets failAllSpecsWithInvalidParams so generation throws at the last step's init(), before the code the guard protects; it checks the failure path, not the guard. Old: "...a rate-limit key whose last step is rejected fails without touching the status preferences". New: "...a total generation failure writes nothing to the status preferences and surfaces the failure". STILL INACCURATE (reported, not changed, names only were approved): both T-step4 tests keep the prefix "same process and after a restart", but neither builds a fresh manager over a disk view. The owner also asked a mutant agent to look for a total-failure-path mutant: part of the round 3 guidelines (not yet run).
- M15-1..3 (step 1 to 3 `if (recordTelemetry)` guards): previously pinned by reading only; killed in round 2 by the three "rate-limit keys never touch the metadata at step N" tests (and VaultCreationKeyPolicyTest for step 2).
- T-twomanagers did not kill M4: single-threaded; it checks that managers over one Context share the preferences, not the lock (B1 to B3 pin the lock); leave it, say so in the diary.
- Also in the diary: the two tests whose assertions changed (KeyProtectionTruthfulnessTest, ProtectionStatusCommitFailureTest, commit 51dfd12, owner chose the update); 15 test names corrected (6a7e468) and the cached-wording renames (70c40b4); commits 6ec5140 and 2e25e55 were made without the owner's word and kept at the owner's choice; the mutation evidence for rounds 1 and 2 comes from coordinator-specified mutants; the test agent's commit history of the new tests.
- Known limits for the docs: the three getters are three separate inspections (a status snapshot can briefly mix key states during a wipe; not tested); a failed prepareWrappingKey leaves the status screen on "Checking..." (by reading, not tested); first-run and post-wipe screens show "Checking..." until a password is set (D4, accepted).

## 11. GitHub Actions round 3 (owner approvals 2026-12-01)
- Owner chose to run round 3 on GitHub Actions and APPROVED THE PUSH PLAN: a push of the throwaway branch `ci/mutation-round3` ONLY (this branch contents: the hardening branch commits up to 9daac71 plus one CI commit with the workflow and CI driver). Not approved: pushing the hardening branch, main, opening a PR, deleting the remote branch afterwards (ask separately). I will state the branch name and exact SHA before pushing.
- Design (advisor): trigger on push to ci/mutation-round3 (workflow_dispatch workflows are not runnable from a non-default branch); android.yml only triggers on main and PRs to main, so no PR must be opened; pinned action SHAs copied from g-identity.yml; permissions contents read; persist-credentials false; baseline job first (twice), shards `needs: baseline`; per-mutant clean test-results, cleanTestDebugUnitTest + --no-build-cache; no-XML is INVALID not a kill; thread-test-only kills rerun once; `timeout` per mutant and timeout-minutes per job; upload artifacts with if: always(); survivor full-suite runs inside the same shard job; record runner, tested commit, CI commit and mutants-file sha256 in the docs; the round 3 agent ports its own driver to CI mode; I write the YAML; advisor reviews workflow + CI driver together.
- Open: whether the repo is public or private is unknown to me (a push publishes unreleased security code if public); the owner approved anyway.
- 2026-12-01 later: round 3 = 107 mutants designed by the agent (ad67a3c3903c1f67e), advisor-reviewed twice; ~20 overlap rounds 1/2 and are KEPT as independent confirmation (owner). Production file blob at tip 9daac71 = 3b6379ab60d762a6a4c57275e4b36c4e96c7480d (identical at de57fc1). sb-mut2 at 9daac71. Frozen after the agent's check: sha256 of ~/toolchain/sb14_mutants.py (to be recorded in the agent's CI report). Owner re-confirmed GitHub Actions at the new cost (about 600-750 runner minutes; unknown public/private) and chose: fix real survivor gaps IN THIS PR (test agent -> advisor review -> targeted rerun -> separate commit); equivalent mutants get a written argument. Push still needs the final word with the branch name and exact SHA. No actions/download-artifact in the workflow (its pinned SHA is not available here): shards upload artifacts, the summary is made locally from the downloaded files (sb14_ci.py summarize).

## 12. Round 3 RESULTS (CI, 2026-12-01) and owner decisions
- CI run on ci/mutation-round3 (tip 684f58b53e071cf2c9a374b34cf77200b120a97f; hardening tip 9daac71; production blob 3b6379ab60d762a6a4c57275e4b36c4e96c7480d; mutants file sha256 2bb8dc4b...; CI driver sha256 83412d5b...). Baseline green twice on the runner: targeted 198 tests, full 444 tests, 0 failures (about 100 s per run). 107 mutants: 71 killed, 30 survived the full suite, 5 equivalent candidates (P06, D04, X04, F02, V01; survived the full suite, consistent with the family-A argument), 1 timing-suspect (P13); 0 hangs, 0 invalid, 0 missing. Results extracted in ~/toolchain/sb_next_pr/work/ci_results (_all/summary.md, summary.json). The ~20 overlapping mutants agreed with rounds 1 and 2 (no disagreement; D02 killed, so not equivalent).
- 30 survivors by kind: lock scope 16 (R06-R14, X03, P17, C01-C05), failure reporting 7 (D05, X06, V04, V05, V07, R03, R05), plain behaviour 7 (G09, G14, G15, R15, R19, R21, R22). G09 and G14 survived although T-fallback and the A3 warning tests exist: those existing tests are weaker than their names (diary finding; bodies not edited without the owner's word). R22 matters most: nothing pinned that a wipe removes the legacy v1 key.
- P13: full-suite kill by B3 failed to repeat (B3 passed on the rerun): no test opens that window deterministically. SAFETY-relevant by reading (if discard won the window the blob would be sealed under a deleted key) though discard is only called for a vault that is not yet configured and the repository serializes the calls. OWNER: OPEN DECISION (seam vs known limit); do not change code or docs claims for it yet.
- C01/C02 (cipher work inside the monitor for seal and sealRateLimit): test agent attempts a getEncoded()-parking design; if not deterministic: OPEN DECISION (known limit vs seam).
- V05/V07: owner chose to WRITE a lying-double test (a double whose clear().commit() returns true but leaves entries): pins the defensive check; names must say the double lies.
- Test agent briefed (classes KeyLockScopeTest, KeyFailureReportingTest, KeyOutputGapTest) on A (rate-limit monitor exclusion pattern), B (unseal/unsealRateLimit lock-free), C (cipher outside locks, may stop), D (failure reporting + lying double), E (output gaps G09, G14, G15, R15, R19, R21, R22).
- Reruns of the fixed mutants: ON ACTIONS under a NEW throwaway branch ci/mutation-round3b (no force push). Needs: the new tests committed (each class separately, advisor review first), the CI driver class list extended with the new classes (otherwise the mutants survive for the wrong reason), then a new CI commit and the owner's SEPARATE push word.
- Docs to add: CI baseline numbers, counts above, overlap agreement, the open P13 and C01/C02 decisions (downgrade "cipher work stays outside the locks" and the lock-scope claims to by-reading wherever not pinned).

## 13. Owner instructions 2026-12-01 (later)
- Rename the three weak existing tests ONLY because they exercise getters changed by this PR (done as names only: T-fallback, "A3 - a software key ...", "A3 - a key without stored metadata ..."; new names state what the body checks). Everything else of that kind is NOT done in this PR: it goes into the HANDOFF.md note as a TO-DO for later.
- HANDOFF.md TO-DO list to write at the docs step (strongbox block only): (1) the entire READ-ONLY AUDIT of every new test's name and comments against its assertions (about 95 new tests, never audited; six overclaims were found only because mutants survived: B4, the two T-step4 tests, T-stale-flag 2, the 15 commit-failure suffixes, the "cached" names, plus the three weak tests renamed now); (2) the open decisions P13 (seam or known limit) and C01/C02 (now covered by deterministic cipher-pause tests, to be confirmed by the CI rerun); (3) the remaining weaker-than-name claims, if the audit finds more.
- CI rerun: START step 1: new local branch ci/mutation-round3b from the final hardening tip + the two CI commits cherry-picked + one commit with the driver and workflow changes (class list +3 classes, timing sets +KeyLockScopeTest, id subset = 30 survivors + P13 + 5 equivalent candidates = 36 mutants in 6 shards, workflow trigger and artifact names, new expected sha256 of sb14_ci.py). Never touch ci/mutation-round3; no force push; advisor reviews the diff; owner's separate push word with branch name and exact SHA.

## 14. Round 3b RESULTS (CI, 2026-12-01)
- Branch ci/mutation-round3b tip 270099f028f5670caded59eb1450d2422376cf0e (hardening tip 8491ff1; production blob 3b6379ab60d762a6a4c57275e4b36c4e96c7480d unchanged; sb14_mutants.py sha256 2bb8dc4b... unchanged; sb14_ci.py sha256 b717936c8f5f0718453bb08fbbcc8a09843b0492b89eefe9434cdc2c9b22c1eb; ids-3b.txt sha256 7b394bed9183e8c8f3d10d2792800013c40a8dd20095bcb1cd9e91b96d7bdbe7). Coordinator-chosen subset rerun (36 of the agent-designed mutants). Results in ~/toolchain/sb_next_pr/work/ci_results_3b (_all/summary.md).
- Baseline green twice on the runner: targeted 223 tests, full 469 tests, 0 failures (about 140 s per run). 36 mutants: 30 killed, 5 equivalent candidates still survive the full suite (P06, D04, X04, F02, V01; none falsified), 1 survived (P13); 0 hang, 0 invalid, 0 missing, 0 timing_suspect. Every KeyLockScopeTest kill repeated on the timing rerun (deterministic).
- All 30 earlier survivors now killed: lock scope 16 (R06-R14, X03, P17, C01-C05, all by KeyLockScopeTest), failure reporting 7 (D05, V04, X06, R03, R05 by KeyFailureReportingTest; V05, V07 by the lying-double tests), plain behaviour 7 (G09, G14, G15, R15, R19, R21, R22 by KeyOutputGapTest).
- FINAL tally of the 107 round-3 mutants: 101 killed (71 + 30), 5 equivalent candidates, 1 survivor (P13). Open decision: P13 (seam vs known limit). C01/C02: now killed deterministically (cipher-pause tests), the decision can close.
- Next: owner decision on P13 and C01/C02; docs commits (README, SECURITY_REVIEW, diary 12.11 with M7b section and all mutation-driven changes); HANDOFF note with the to-dos (audit of ~95 new test names, anything else); final clean-checkout full suite; advisor review; PR text. Remote branches ci/mutation-round3 and ci/mutation-round3b stay until the owner says delete (separate yes).

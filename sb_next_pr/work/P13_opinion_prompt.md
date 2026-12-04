# Task: give an informed engineering opinion on a surviving mutant ("P13") in a hardware-key sealer

You have never seen this repository. Everything you need is in this prompt (verbatim code excerpts, the mutant, the tests, the facts and the unknowns). Do not assume anything that is not stated here; where you rely on general knowledge (for example how the Android KeyStore behaves), say so and say how sure you are.

## 1. The project in one paragraph

CipherKey is an Android password vault (Kotlin). The vault's secrets are encrypted under keys derived from the user's master password. A small packed envelope (vault id, salt, key verifier, wrapped encryption subkey) is then *sealed* under a hardware-backed AES key that lives in the Android KeyStore (StrongBox if available, otherwise TEE), so the stored blob cannot be opened off the device. That hardware key is called the **wrapping key** (alias `cipherkey_strongbox_wrap_v2`). It is a `javax.crypto.SecretKey` (AES-GCM) held in the Android KeyStore; Java code only holds a handle to it. If the key is deleted, a blob sealed under it can never be unsealed again, so the vault becomes unreadable. This is a security-first project: failing closed is preferred, and the owner has said a lost key should stay visible and must not be silently replaced. Nobody uses the app yet.

## 2. The class under discussion

`StrongBoxKeyStoreManager` implements an interface `HardwareVaultSealer` (methods relevant here: `prepareWrappingKey()`, `seal(plaintext, aad)`, `unseal(blob, aad)`, `discardUnadoptedWrappingKey()`). Its locking design, as documented in its own KDoc:

> Two monitors are shared by every instance in the process (they are companion-level, because the KeyStore and the metadata preferences are shared by every manager over the same Context):
> - the WRAPPING monitor (`WrappingMonitor`, a Kotlin `object` used with `synchronized`) guards the vault wrapping key and everything that describes it: `prepareWrappingKey`, the key lookup/creation and adoption step of `seal`, `discardUnadoptedWrappingKey`, the three inspection getters, the pending adoption flag and every access to the metadata preferences;
> - the RATE-LIMIT monitor guards the rate-limit keys and the foreign install markers.
> `unseal` takes no monitor, and the Cipher work of `seal` runs outside both.

### The concept of "adoption"

When a new wrapping key is generated, the manager commits to the metadata SharedPreferences, in ONE commit, the key's protection status together with a marker `PREF_KEY_PROVISIONAL = true` meaning "this key exists but has not been used yet" (unadopted). Before anything is encrypted under the key, `seal` must *adopt* it: commit `PREF_KEY_PROVISIONAL = false` ("in use"). The point: a key that has sealed something must never again be treated as unused, and an unused key may be thrown away and regenerated.

### Production code (verbatim; `app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt`)

```kotlin
override fun seal(plaintext: ByteArray, associatedData: ByteArray): SealedBlob {
    val key = synchronized(WrappingMonitor) {
        val wrappingKey = getOrCreateKeyLocked()
        adoptWrappingKeyLocked()
        wrappingKey
    }
    val cipher = Cipher.getInstance(TRANSFORMATION)
    cipher.init(Cipher.ENCRYPT_MODE, key)
    cipher.updateAAD(associatedData)
    val encrypted = cipher.doFinal(plaintext)
    return SealedBlob(iv = cipher.iv, ciphertext = encrypted)
}

private fun getOrCreateKeyLocked(): SecretKey {
    val keyStore = loadKeyStore()
    deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)      // removes an old v1 key; throws if it cannot
    val existing = keyStore.getKey(KEY_ALIAS, null) as? SecretKey
    if (existing != null) {
        return existing
    }
    pendingAdoption = false
    return generateKeyForAlias(KEY_ALIAS, recordTelemetry = true)
}
// generateKeyForAlias(...) generates the key (StrongBox, else TEE, with fallbacks) and, for the wrapping key, calls
// recordProtectionStatusOrRemoveKey(...) which does:
private fun recordProtectionStatus(unlockedRequired: Boolean, warning: String?) {
    val committed = metaPrefs.edit()
        .putBoolean(PREF_UNLOCKED_DEVICE_REQUIRED, unlockedRequired)
        .putString(PREF_PROTECTION_WARNING, warning)
        .putBoolean(PREF_KEY_PROVISIONAL, true)          // "unadopted"
        .commit()
    if (!committed) throw IllegalStateException("Failed to persist KeyStore protection telemetry")
}
// (if recording throws, recordProtectionStatusOrRemoveKey deletes the just-generated key and rethrows)

private fun adoptWrappingKeyLocked() {
    val markerUnadopted = metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)
    val retryFailedCommit = pendingAdoption && metaPrefs.contains(PREF_KEY_PROVISIONAL)
    if (!markerUnadopted && !retryFailedCommit) return
    val committed = metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, false).commit()
    if (!committed) {
        pendingAdoption = true     // Android already flipped the in-memory value; remember the disk still says unadopted
        throw IllegalStateException("Failed to record that the wrapping key is in use")
    }
    pendingAdoption = false
}

override fun discardUnadoptedWrappingKey() {
    synchronized(WrappingMonitor) {
        // Only a key this sealer generated and has not yet used. Anything else cannot be proven unused: leave it
        // alone. The marker alone decides; a pending adoption commit is not consulted.
        if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)) return
        // The key goes first: if removing it fails this throws with the marker intact, and a later call tries again.
        deleteAliasVerified(loadKeyStore(), KEY_ALIAS)
        pendingAdoption = false
        val cleared = metaPrefs.edit().clear().commit()
        if (!cleared || metaPrefs.all.isNotEmpty()) {
            throw IllegalStateException("Failed to clear KeyStore protection metadata preferences")
        }
    }
}
```

`pendingAdoption` is a process-wide (companion-level) `private var` guarded by `WrappingMonitor`. `prepareWrappingKey()` is `synchronized(WrappingMonitor) { inspectKeyBackingLevel(getOrCreateKeyLocked()) }` wrapped in a try/catch that returns UNVERIFIABLE on any failure; it creates the key (marker = unadopted) but does not adopt it.

### How the repository uses it (`SecureVaultRepository.kt`)

The only production caller of `discardUnadoptedWrappingKey()` and of `seal(...)` for the vault is the repository function that sets or rotates the master password. Inside one `authMutex.withLock { ... }` block (a `kotlinx.coroutines.sync.Mutex`, the repository's outermost lock serializing its auth operations), in this order:

```kotlin
val isConfiguredBefore = hasConfiguredVaultMaterial(currentPrefs)
...
if (!isConfiguredBefore) {                       // a NEW vault needs a verified hardware key level
    val level = vaultSealer.prepareWrappingKey()
    if (!level.isVerifiedHardware) {
        // The key that was just checked has sealed nothing (no vault exists), so remove it ...
        runCatching { vaultSealer.discardUnadoptedWrappingKey() }
        ...return Result.failure(keyProtectionRefusal(level))
    }
}
... derive keys from the password, build packedPlain (the envelope) ...
val sealed = vaultSealer.seal(packedPlain, envelopeAad(newVaultId))
```

So, by reading, within the repository `discard` and `seal` are called from the same mutex-guarded block and are not concurrent with each other. The manager's own monitor exists so that the manager is safe on its own, independent of that caller discipline; other code could construct managers over the same Context (the monitors are process-wide).

## 3. The mutant "P13"

Mutation testing in this project means: a tool changes the production source in one small way (a "mutant"), then runs the test suite; if no test fails the mutant "survived", which is read as a gap in the tests (or the mutant is semantically equivalent to the original). Mutants are run on the compiled tests under Robolectric with a fake AndroidKeyStore provider (a JVM stand-in; nothing is verified on real hardware).

P13, "seal adopts the key in a second critical section after the lookup section has ended", is this exact edit of `seal`:

```kotlin
// ORIGINAL
val key = synchronized(WrappingMonitor) {
    val wrappingKey = getOrCreateKeyLocked()
    adoptWrappingKeyLocked()
    wrappingKey
}
// P13
val key = synchronized(WrappingMonitor) {
    val wrappingKey = getOrCreateKeyLocked()
    wrappingKey
}
synchronized(WrappingMonitor) { adoptWrappingKeyLocked() }
```

Everything else is identical. After P13, between the two `synchronized` blocks the monitor is free, while the key exists, its status is recorded and the marker still says "unadopted".

Interleaving of interest (by reading): thread S runs `seal` and leaves the first block holding a handle `key`; thread D runs `discardUnadoptedWrappingKey()` in the gap: it sees marker `true`, deletes the alias, clears all metadata preferences, resets `pendingAdoption = false`; thread S then enters the second block: `adoptWrappingKeyLocked()` finds the marker absent (`getBoolean(..., false)` = false) and `pendingAdoption == false`, so it returns without committing and without throwing; S proceeds with `cipher.init(ENCRYPT_MODE, key)` on a handle to a key that no longer exists in the KeyStore.

What happens at that last step is NOT verified. On a real Android KeyStore, using a handle to a deleted key very likely throws (so the seal fails and the caller sees an error); with the fake provider used in tests it may succeed and produce a blob under a key that is gone. This is the reasoning behind "a blob sealed under a deleted key".

## 4. The tests that exist for this area (`KeyInspectionConcurrencyTest.kt`)

Test infrastructure: worker threads, a "gate" that parks a thread at a chosen point, `awaitParkedOrDone(thread, setOf(Thread.State.BLOCKED))` which waits until the thread is in one of the given states or has finished and returns the state it observed. `FailingCommitPrefs` is a SharedPreferences double. `config.onKeyStored` is a test hook inside the fake KeyStore provider that fires when a key has just been stored.

Test B3-a (parks `seal` at its adoption commit):

```kotlin
fun `B3 - discard cannot run between seal's key lookup and its adoption commit`() {
    val prefs = FailingCommitPrefs.memoryFirst()
    val owner = StrongBoxKeyStoreManager(MetaPrefsContext(context, prefs))
    owner.prepareWrappingKey() // recorded as unadopted
    val gate = newGate()
    val sealer = worker("b3-seal") { owner.seal(payload, aad) }
    val armed = AtomicBoolean(false)
    prefs.beforeCommit = { if (Thread.currentThread() === sealer.thread && armed.compareAndSet(false, true)) gate.pass() }
    sealer.start()
    assertTrue("seal must reach its adoption commit", gate.awaitReached())

    val discarder = worker("b3-discard") { StrongBoxKeyStoreManager(MetaPrefsContext(context, prefs)).discardUnadoptedWrappingKey() }.start()
    val state = awaitParkedOrDone(discarder.thread, setOf(Thread.State.BLOCKED))
    assertNotEquals("the discard ran to completion while seal was between lookup and adoption", Thread.State.TERMINATED, state)

    gate.open()
    val blob = sealer.finishedValue("seal")
    discarder.finishedValue("discard")

    assertTrue("the key that sealed something is still there", hasWrappingKey())
    assertArrayEquals(payload, owner.unseal(blob, aad))
    assertEquals("adopted", false, prefs.diskView()[markerKey])
}
```

Test B3-b (parks `seal` right after the new key is stored, before its status is recorded; the hook fires inside key generation, i.e. inside the first synchronized block). It was recently changed: a captured `state` and one `assertEquals(... BLOCKED ...)` line were added; before, the value returned by `awaitParkedOrDone` was discarded.

```kotlin
fun `B3 - a discard issued while seal has stored a new key and not yet recorded it leaves the key present and adopted`() {
    val prefs = FailingCommitPrefs.memoryFirst()
    val owner = StrongBoxKeyStoreManager(MetaPrefsContext(context, prefs))
    val gate = newGate()
    val sealer = worker("b3b-seal") { owner.seal(payload, aad) }
    val armed = AtomicBoolean(false)
    config.onKeyStored = { alias ->
        if (alias == wrappingAlias && Thread.currentThread() === sealer.thread && armed.compareAndSet(false, true)) gate.pass()
    }
    sealer.start()
    assertTrue("seal must have stored the new key", gate.awaitReached())

    val discarder = worker("b3b-discard") { StrongBoxKeyStoreManager(MetaPrefsContext(context, prefs)).discardUnadoptedWrappingKey() }.start()
    val state = awaitParkedOrDone(discarder.thread, setOf(Thread.State.BLOCKED))
    assertEquals("discard must block while seal has stored a new key", Thread.State.BLOCKED, state)   // <- added

    gate.open()
    val blob = sealer.finishedValue("seal")
    discarder.finishedValue("discard")

    assertTrue(hasWrappingKey())
    assertArrayEquals(payload, owner.unseal(blob, aad))
    assertEquals("the key's status was recorded", true, prefs.diskView()[unlockedKey])
    assertEquals("and it is adopted", false, prefs.diskView()[markerKey])
}
```

The stated reason for the added assertion (from the commit message, by reading): without the monitor, `discard` would see the marker still `false` at that moment (status not yet recorded), return as a no-op, and every outcome assertion would pass even with no lock at all.

## 5. What has been observed about P13 (facts, with their labels)

- Mutation round 3 (107 mutants, CI): P13 survived the targeted test classes; in the full suite it was killed once and then not again on a re-run (the only test that could catch it, B3-b's predecessor, is timing-dependent). Round 3b (after 25 more tests): P13 survived the full suite. It is the only open survivor of those rounds. (Observed, from CI result files.)
- P13 has NOT been re-run since the `BLOCKED` assertion was added to B3-b. (Fact.)
- Nobody has shown which, if any, existing test can fail under P13 deterministically. The project's review document states that no test can open that window deterministically and that a deterministic test needs a production hook between the two sections. Separately, by reading the code above (not stated in the review), the gap under P13 contains no KeyStore provider call and no preferences commit that a test could intercept; it is only the end of one `synchronized` block and the start of the next.
- The production code is unchanged by the test commit mentioned above.
- Not verified anywhere: behaviour on real StrongBox/TEE hardware, behaviour of `Cipher.init` with a deleted key's handle on a real KeyStore, any device.

## 6. Constraints and process facts that bound the options

- The project's rule set: production code is written by a "code agent" that only compiles; tests are written by a separate "test agent" that is never shown production code, only behaviour descriptions; mutants are designed by a separate agent and reviewed before running; any production change to security-sensitive code is reviewed by an independent reviewer before it is made. Mutation runs happen on GitHub Actions. These affect cost, not what is correct.
- A previous production change in this area was comment-only (a KDoc change). Whether the project has accepted production test hooks elsewhere is not stated here.
- `pendingAdoption` being process-wide and leaking between tests was an earlier topic: a shared test teardown now clears it, and tests that plant keys directly in the fake KeyStore can make a stale flag matter (equivalent for production by reading, because a manager-generated key is written with its status and marker in one commit).
- The repository serializes calls through `authMutex`; discard is only called for a vault that is not yet configured (by reading).

## 7. The decision

The owner has to decide what to do about P13. Candidate directions that have been mentioned (listed for you to evaluate, not ranked):

1. **Change production so that safety does not depend on `seal` holding one lock across lookup and adoption** (for example by marking "a seal is in progress" under the monitor before leaving the first section and having `discardUnadoptedWrappingKey` refuse while it is set, or another mechanism of your choosing), and then test the outcome (key survives, blob unseals) over many interleavings.
2. **Add a production hook that does nothing by default between the two critical sections** so a test can park the thread there deterministically.
3. **Record P13 as an accepted limit** in the project's review document with the by-reading argument above, optionally adding a comment in the production source that lookup and adoption must stay in one critical section.
4. **Test-only strengthening** that does not touch production (for example asserting who owns the lock the discarder is blocked on instead of only `Thread.State.BLOCKED`).

You may reject any of these, combine them, or propose others.

## 8. What I want from you

Answer as a senior engineer who has not seen the repository. Be explicit about what you are inferring versus what is stated above.

1. In your own words, restate the exact interleaving P13 enables and what each thread observes. Say whether anything in the code excerpts contradicts or complicates the sequence I gave in section 3 (for example what `adoptWrappingKeyLocked()` and `pendingAdoption` do in that interleaving).
2. Does the recently added `BLOCKED` assertion in test B3-b fail under P13? Does B3-a? Explain from the code, and say what you would need to see to be sure.
3. How serious is P13, given the repository's use (section 2) and the unverified KeyStore behaviour? Distinguish loss of availability/data from loss of confidentiality, and say which, if either, applies.
4. Is the claim "no test-only change can kill P13 deterministically" correct? If you disagree, describe the test.
5. Evaluate each option in section 7: what it guarantees, what it does not, what it could break (consider the process-wide `pendingAdoption` flag, retry-after-failed-commit semantics, the lock order, and the extra test surface on a security path). Add any option you think is missing.
6. State your recommendation and the concrete condition under which you would change it. List the questions you would want answered by running something (for example a mutation run of P13 alone, or a probe of KeyStore behaviour) before committing to it.

Keep the answer structured with numbered headings matching the list above.

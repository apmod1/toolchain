# Common rules (every agent)
- Project: CipherKey1, Android password-vault app, Kotlin, Robolectric unit tests. Nobody uses the app yet.
- Work ONLY in your own git worktree (named in your task). Never touch /home/vboxuser/CipherKey1, /home/vboxuser/CipherKey1-tests, /home/vboxuser/CipherKey1-sb-next, or any other worktree. Never push, never commit, never create branches: leave your changes uncommitted in your worktree; the coordinator commits.
- Build ONLY through: `~/toolchain/sb_build.sh <your worktree> [--tests com.example.SomeClass ...]` (serialized with a lock across agents, so it may wait; a full uncached run takes ~6 min). Run it in the background and wait for the notification; never run gradle directly, never two at once. Results land in /run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build/results/<worktree name>/ (JUnit XML) and the log in .../strongbox-build/build-<worktree name>.log. A run is VALID only if the test task executed, there is no compile error and no "No space left"; "immutable workspace modified" in the log means INVALID (report it, do not retry blindly). The root disk has ~450 MB free: write nothing big, no copies of the Gradle home, no files in /tmp (use your worktree or ~/toolchain/sb_next_pr/work/<your name>/).
- Keep output small: pipe through head/tail/grep; use Read with offset/limit.
- Never change a test to fit the code. Label every claim: verified-by-test / by-reading / inferred / not verified.
- Code comments and KDoc: plain, accurate English, no profanity, no talk about plans, owners or conversations. If a statement is not exactly true, it must not be written.
- Final report (short): files changed, what you did, what you ran with results (counts, names of failing tests), anything that did not fit the brief (findings), and anything you could not verify.

# Signature sheet (shared by all agents)
```kotlin
interface HardwareVaultSealer {
    /** Creates the vault wrapping key if absent (first removing the legacy v1 key), marks a NEW key unadopted
     *  (wrapping_key_provisional_v2=true, same commit as the status), returns the key's level. An existing key is
     *  reused, never regenerated. Never throws; any failure -> UNVERIFIABLE. Never returns UNKNOWN. Abstract. */
    fun prepareWrappingKey(): HardwareBackingLevel   // ALREADY in the tree (commit fd8aff1)
    fun getHardwareBackingLevel(): HardwareBackingLevel   // inspection only
    fun isUnlockedDeviceRequired(): Boolean                // inspection only
    fun getKeyProtectionWarning(): String?                 // inspection only
}
```
# Getter contract (observable)
| State | getHardwareBackingLevel | isUnlockedDeviceRequired | getKeyProtectionWarning |
|---|---|---|---|
| wrapping key (alias KEY_ALIAS) absent (fresh, after clearVault/deleteKeysExcept, after discard), whatever the metadata preferences hold, stale metadata included | UNKNOWN | false | null |
| key present | the KeyInfo level (STRONGBOX, TRUSTED_ENVIRONMENT, SOFTWARE), or UNVERIFIABLE if the key or its KeyInfo cannot be read | the stored boolean; false for a key without stored metadata | the stored warning; for a key without stored metadata a fallback text that depends on whether the device has a secure lock screen, recomputed on every call (not frozen per manager); plus the level note for SOFTWARE and UNVERIFIABLE |
Every getter, in every state: never generates a key, never deletes anything (the legacy v1 key included), never commits the metadata preferences; reads key, metadata and KeyInfo as one consistent unit. The status preferences are shared by every manager over the same Context, so two managers must agree. There are NO per-instance cache fields.

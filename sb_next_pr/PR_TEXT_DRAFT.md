# PR text (draft for the owner; not opened by me). Updated 2026-12-01 for tip 07d79fc.

**Title:** Make the key status getters read-only, add one lock per key family, and fix adoption after a failed commit

**Base:** `main` (`3b6c43c`). **Branch:** `hardening/strongbox-inspection-lock` (pushed, tip `07d79fc`). **Size:** 29 commits, 28 files, +3654 / -327. Only two production files change: `StrongBoxKeyStoreManager.kt` (+311 / -198) and one line of `SecureVaultRepository.kt` (line ~723). The mutation drivers and workflows are NOT in this PR: they live only on the throw-away branches `ci/mutation-round3` and `ci/mutation-round3b`, which are not meant to be merged and will be deleted after this PR.

## What changes

- `getHardwareBackingLevel()`, `isUnlockedDeviceRequired()` and `getKeyProtectionWarning()` never create, delete or commit anything. With no wrapping key they return `UNKNOWN`, `false`, `null`, whatever the status preferences hold. With a key they read the key, its stored metadata and its `KeyInfo` inside one locked block. The two cache fields are removed. The fallback warning of a key without stored metadata is recomputed on every call (it used to be fixed at a manager's first read).
- New abstract `HardwareVaultSealer.prepareWrappingKey()` creates the key (first removing a legacy v1 key); it never throws and never returns `UNKNOWN`. `SecureVaultRepository.configurePassword` calls it instead of `getHardwareBackingLevel()` for the check of a new vault: the only change to that file.
- Two process-wide monitors in `StrongBoxKeyStoreManager` (wrapping key; rate limit). `deleteKeysExcept` takes the wrapping-key monitor first. `unseal`, `unsealRateLimit` and the cipher work of `seal` and `sealRateLimit` run outside both. Two monitors, because the status flow (`vaultStatusFlow`, no `flowOn`) runs the getters on the main thread and must not wait behind a rate-limit key generation.
- Adoption after a failed commit: when the commit that marks a new wrapping key as in use fails, Android has already put the new value into the preferences' in-memory map, so a retry (same process, or another manager) used to read "adopted", commit nothing, and seal under a key whose stored marker still said unused. A process-wide pending flag makes the next `seal()` commit again.
- Behaviour change to review: the status getters no longer remove a lingering legacy v1 key (`prepareWrappingKey()`, `seal()` and a wipe do). This reverses, in one respect, the earlier decision "fails everywhere" (diary 12.10.1): a vault whose legacy key cannot be deleted keeps reporting its real level through the getters, while `seal()` and rotation still fail.

## Suggested review order (29 commits)

1. **Production code (3):** `fd8aff1` (`prepareWrappingKey()` and the one-line call); `2e25e55` (read-only getters, cache removal, the two monitors, the pending flag: the main change); `74b7901` (KDoc only: comments of `discardUnadoptedWrappingKey`, shown by `git diff -w`; it changes the file's blob, so the mutation evidence below is for the version just before it).
2. **Test support and tests (16):** `6ec5140` (failing-commit double with a memory-first mode, hooks, a concurrency kit); getters and adoption: `24d1d4c`, `19f5e47`, `06ac4da`, `69cd7ed`, `78b7983`; locks: `9aa0bbc`; failure reporting: `6e6a902`; corrections of existing tests and names: `528c663`, `70c40b4`, `6a7e468`, `51dfd12`, `0e71e54`, `de57fc1`, `9daac71`, `8491ff1` (each commit message gives old and new names and why).
3. **Docs (10):** `README.md`, `docs/SECURITY_REVIEW_B1-B6.md` (section 3 B3, section 4, new 9.5, sections 10 and 11, Appendix A.2 with one row per mutant), and the diary `docs/SECURITY_REVIEW_HISTORY_B1-B6.md` entry 12.11 with dated corrections: `892f448`, `b720cd7`, `cf7e316`, `1b80b46`, `4cd97e2`, `265dc40`, `76665a7`, `398ad74`, `0a22983`, `07d79fc`.

## Known limits (also in `docs/SECURITY_REVIEW_B1-B6.md` sections 10 and 11)

- Because nothing creates the key until a password is set, the first-run screen and the screen after a wipe show the label of `UNKNOWN` ("Checking..."), and, by reading and not tested, so does the screen after a failed key creation. No UI change in this PR.
- The three getters are read one after another by the status flow; each is consistent with the key it read, but one status snapshot can briefly mix key states if a wipe runs between the calls. Not tested.
- P13: that `seal()` looks the key up and adopts it in one critical section is by reading. A mutant that adopts in a second critical section survives, because no test can open that window deterministically (the one test that can catch it did so only sometimes on CI). A deterministic test needs a small production hook between the two sections. Open decision, recorded in `HANDOFF.md`.
- The names and comments of the 91 added tests were not audited against their bodies (six overclaiming names were found only because mutants survived, and were fixed). Open, recorded in `HANDOFF.md`.

## Evidence (each claim labelled)

- **Verified by test run:** the full uncached suite at `74b7901` (code and tests unchanged since) is 469 tests, 0 failures (378 at the base, so 91 added; no test deleted). On a GitHub-hosted runner the unmutated tree passed twice (223 targeted tests, then the full 469).
- **Verified by mutation:** four rounds, labelled by who designed the mutants. Rounds 1 to 2b (22 mutants, 4 more added in round 2, and reruns) were specified by the coordinating assistant. Round 3 (107 mutants) was designed by a separate mutant agent given only the contract and general guidelines (after its first report it was also told which areas the advisor found thinly covered, without any mutant being named), reviewed twice by the advisor model before it ran, and run on GitHub-hosted runners: 101 killed (71 in the first run, 30 more after 25 new tests in round 3b), 5 equivalent candidates (by reading: a stale pending flag has no observable effect; a swallowed delete failure is caught by the later presence check), 1 survivor (P13). About 20 of the 107 match a coordinator mutant (matched by reading the descriptions) and agreed with it. One row per mutant is in `docs/SECURITY_REVIEW_B1-B6.md` Appendix A.2; the story, hashes and tested commits are in section 9.5 and in the diary entry 12.11 (including every correction made along the way).
- **By reading only:** the lock order (no code takes the wrapping-key monitor while holding the rate-limit one), that the sealer never calls back into the repository, that the status flow runs the getters on the main thread.
- **Tests that need a monitor-based lock:** the thread tests check the `BLOCKED` state. `KeyLockScopeTest` pauses a thread inside `Cipher` through a key whose `getEncoded()` parks only when called from a `javax.crypto.Cipher` frame; if a JDK did not call it there, those tests fail, not pass.
- **Not verified:** real StrongBox or TEE hardware and how real devices report levels, lint, the release build, any run on a device. The failing-commit double was checked against the framework's `SharedPreferencesImpl` under Robolectric, not on a real device.

## Test support worth a look

- `FailingCommitPrefs` has two modes: `DISK_ONLY` throws a failed edit away; `MEMORY_FIRST` applies it to memory, returns false, copies the whole map to a separate disk copy on every successful commit, and can build a fresh preferences object from that copy (a restart). `KeyFailureReportingTest` has two tests with a deliberately lying preferences double (a clear that reports success and leaves entries); they pin a defensive check that real Android cannot trigger, and say so.
- Two existing tests changed their assertions because the contract changed (a key that was never created has no warning): `KeyProtectionTruthfulnessTest` "a key that cannot be created is reported as unverifiable, not as software" and `ProtectionStatusCommitFailureTest` "a failed commit leaves no unpersisted claim in memory". Commit `51dfd12` says what changed.

## Process notes

- Commit messages follow the repository convention (what and why; the authorship line; "Co-Authored by Claude").
- Two commits (`6ec5140`, `2e25e55`) were made before the per-commit instruction existed; later commits were made under standing instructions. The diary entry 12.11 states this.
- The commits up to `8491ff1` are also public on `ci/mutation-round3` and `ci/mutation-round3b` (no PR was opened from them).

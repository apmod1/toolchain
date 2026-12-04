# SecureVaultRepository.kt tech-debt assessment (2026-11-26)

Branch `refactor/secure-vault-repository` at `5262f1b` (= origin/main). Nothing edited, nothing committed.
File: `app/src/main/java/com/example/crypto/SecureVaultRepository.kt`, 3502 lines, sha256 `72715be34f6e...`.
Lizard (measured on main): NLOC 2877, 109 functions, 4 over CCN 15:
decryptWithPassphrase CCN 30 / 259 lines; configurePassword CCN 19 / 250; evaluateBucketState CCN 55 / 134;
readAndUnsealJournal CCN 22 / 62.

## The opencode copy (~/opencodetest/SecureVaultRepository.kt)
- Base = main exactly (`.bak` sha256 = main's file = `ba9aa85`'s blob, measured).
- Lizard (measured): NLOC 2877 -> 3160, functions 109 -> 121, max CCN 55 -> 25 (evaluateBucketState).
  Complexity moved into new helpers; the file got 500 lines longer.
- Use-after-wipe (by reading): `prepareVaultEnvelopeAndWriteJournals` (opencode ~3576-3706) wipes
  `derived.encryptionSubkey` in an unconditional `finally`; `configurePassword` then activates the session with
  `prepared.derived.encryptionSubkey` (~line 1027): session activated with a zeroed key.
- Does not compile (by reading): `ValidJournalEntry` used, never declared, no typealias; line 3218
  `private fun ValidJournalEntry.state: RateLimitState = ...` is not valid Kotlin.
- Verdict (revised 2026-11-26 after the owner's question): not salvageable as a whole (every hunk would need
  line-by-line checking; it grew each function, e.g. readAndUnsealJournal -49/+272 in its commit 77270ce).
  Its journal part goes into the phase-1 bake-off; the rest is a source of seams and of mistakes to test for.

## What is worth keeping from the opencode copy (and how to use it)
Background for a new reader: `~/opencodetest/SecureVaultRepository.kt` (HEAD `ea848a9`) is an attempt by a local
AI model (via the opencode tool) to break up the four most complex functions of this file. It started from
main's exact file, but it does not compile and it contains one security bug, so its CODE is not taken as a whole.
Three things in it are still useful. Line numbers below are in the opencode file, not in main's.

1. Its plan for splitting the journal reader (the only part that is tested as code, in the phase-1 bake-off).
   What the function does: `readAndUnsealJournal` reads the crash-recovery journal for one rate-limit bucket. The
   journal is one stored string with 8 fields; two of them are encrypted copies of the bucket state (one for the
   DataStore, one for the "anchor" SharedPreferences). The function decides: Absent (no journal), Corrupted
   (anything malformed or not authentic: the caller then fails closed) or Valid.
   The opencode version splits it into stages: parse the string (`parseAndValidateJournal` ~390), check the
   header numbers are in range (`validateHeaderRanges` ~435), decrypt both halves, check authenticity
   (`verifyAuthenticity` ~520, e.g. the decrypted vault id must equal the bucket id), then build the result
   (`readAndUnsealJournal` ~3389). The external review (`~/opencodetest/refinements.txt`) agrees this split
   is sound; the fresh version in the bake-off uses the same stages.

2. Its names for the decisions inside `evaluateBucketState` (an idea for phase 2; not its code).
   What the function does: after a crash or tampering, it compares the DataStore copy, the anchor copy, the
   journal and the KeyStore key generation, and picks one of 8 outcomes (clean, roll a half-finished write
   forward, or fail closed with a lockout). Today this is one 134-line function with complexity 55.
   Useful names from the opencode copy for those questions: "clean idle" (nothing ever stored), "dual-file
   erasure" (both stores wiped while keys remain: an attack sign), "predecessor match" (the journal follows the
   stored state by exactly one step), "stores match" (DataStore and anchor agree), "pre-journal crash" (the
   KeyStore moved ahead but no journal was written). Its holder types (`SnapshotHolder` ~2972,
   `JournalStateInfo` ~2987, `JournalPredecessorInfo` ~2997) and extension functions (~3143-3218) are NOT
   reused: they add indirection, and part of them does not compile.

3. Its mistakes, as a checklist of what phases 2-4 must test or check for (each checked by reading the opencode
   file at `ea848a9` on 2026-11-26; NOT compiled or run):
   - Use-after-wipe: `prepareVaultEnvelopeAndWriteJournals` (~3576) wipes the derived keys in its `finally`,
     then `configurePassword` (~1027) unlocks the session with the wiped (all-zero) key. Rule: a helper must not
     both hand back secret arrays and wipe them; the caller that uses them last wipes them.
   - Order change: in the foreign-salt decrypt path the caller (~1752) now calls
     `loadOrHealForeignRateLimitStateLocked()` BEFORE `handlePortableV2ForeignSalt` (~1579) does the local
     tamper-lockout check; in main the check comes first (main ~1410, load ~1422). The load can write (heal)
     storage, so a locked-out request now has side effects it did not have. Rule: keep checks
     before anything with side effects, in main's order.
   - Helpers using variables they cannot see (compile errors): the decrypt helpers `handleCk1LocalSalt` (~1448)
     and `handlePortableV2LocalSalt` (~1512) use `derived`, `unwrappedSubkey` and `ciphertextToken`, and
     `handlePortableV2ForeignSalt` (~1579) uses `derived`, `ciphertextToken` and `meta`; none of them declares or
     receives these (they are locals of `decryptWithPassphrase`). The configure helper uses
     `lockSeqAtRequestStart` and `clearEpochAtRequestStart` without receiving them. Rule: pass everything in explicitly, and never "fix" this by turning secrets into
     fields of the repository (shared across requests).
   - Undeclared types (`ValidJournalEntry`) and invalid syntax (~3218): rule: compile after every extraction.
   - Size: each function got longer (e.g. the journal reader -49/+272 lines in its commit `77270ce`). Rule:
     measure NLOC and CCN with lizard after each step; a split that adds more than it removes needs a reason.

## Coupling facts (read)
- Hygiene test walks all of src/main/java: moved code stays scanned.
- Tests reflect on repo fields `highestSequenceByVault` (ClearVaultAtomicityTest:269) and
  `activeTemporaryByteLeases` (SessionMaterialLeaseRaceTest:159): keep both in the class.
- SessionMaterialLeaseRaceTest:312 matches a stack frame `*SecureVaultRepository` + method `acquire*`: keep
  `acquireAndRegisterSessionMaterial` in the class.
- 76 of 136 mutants in ~/toolchain/final_run/manifest.json pattern this file (30 already stale).
- Docs cite it by line number once (history diary; not edited).
- Build inputs changed since the last 257-test baseline (2a6f338): a fresh uncached baseline is needed.

## Scored list (Priority = (Impact + Risk) x (6 - Effort); size = rough working sessions, not a time promise)
| # | Item | Type | I | R | E | P | Size | Why it matters |
|---|------|------|---|---|---|---|------|----------------|
| 1 | Mutation baseline for the hotspots: of 136 stored mutants, only 1 lands in evaluateBucketState, 0 in readAndUnsealJournal, 2 in decryptWithPassphrase (by mutation-file diff vs main) | test | 4 | 5 | 2 | 36 | 1 | Without it, "all tests green" after a refactor says almost nothing about the recovery state machine or the journal parser. |
| 2 | evaluateBucketState: 8-case state machine, CCN 55 | code | 4 | 4 | 3 | 24 | 1-2 | Decides fail-closed vs roll-forward vs heal after crashes/tampering; unreadable today, so reviews and fixes are slow and risky. |
| 3 | Mutation drivers tied to one file path (76 of 136 mutants on this file; 30 already stale) | test/infra | 4 | 4 | 3 | 24 | 1 | Every extraction silently retires evidence unless the drivers are re-pointed and re-run. |
| 4 | readAndUnsealJournal CCN 22: own parse-outcome type, bucketId passed in | code | 2 | 3 | 2 | 20 | <1 | Small, self-contained; a cheap first pass through the whole tests-first/mutants/suite pipeline. |
| 5 | decryptWithPassphrase CCN 30 + CK1/CK2 duplication (HANDOFF open item 5) | code | 4 | 5 | 4 | 18 | 2 | Security-critical path with ~20 duplicated lines; a fix applied to one branch can miss the other. |
| 6 | configurePassword CCN 19: secret allocation crosses any extraction | code | 3 | 5 | 4 | 16 | 1-2 | The exact place the opencode attempt broke (zeroed session key); only touch with an explicit owner of the secrets. |
| 7 | Pin: configure -> encrypt -> lock/other device -> decrypt (zeroed activation key) | test | 3 | 5 | 1 | 8* | <1 | *Probably already covered (UltraSecureDecryptionTest:141, read through to assertArrayEquals): pending one mutant; write a pin only if it survives. |
| 8 | Rate-limit payload codec (~170 lines, pure) in the companion | code | 2 | 1 | 1 | 15 | <1 | Deferred (owner: hotspots first). |
| 9 | ~1470 lines of rate-limit/journal/foreign-throttle persistence in the same class as the session gate | architecture | 5 | 3 | 5 | 8 | 3+ | Deferred (owner: hotspots first). The main reason the file is 3502 lines. |
Blocker, not scored: root disk 97 MB free, 5.4 GB RAM; owner chose read-only for now.

## Phases (one function per commit; tests first; mutants per change; full uncached suite; ask before each commit)
0. Baseline (needs builds): fresh uncached suite on the branch; a mutation round on UNMODIFIED main aimed at
   readAndUnsealJournal and evaluateBucketState (each Absent/Corrupted rule, each case, isHealTransition,
   needsDataStoreWrite, storesMatch fields, inMemoryMinSeq) plus the zeroed-activation-key mutant; every survivor
   gets a characterization test first (passes on main, labelled so).
1. readAndUnsealJournal: BAKE-OFF (owner chose this 2026-11-26), opencode version vs a fresh version.
   Runs only after phase 0 exists, because phase 0's mutants are the judge.
   - Source O (salvaged): ONLY the journal part of the opencode file, pinned at ~/opencodetest HEAD `ea848a9`,
     file sha256 `d816087ecd8fc2a9...`: `readAndUnsealJournal` (~3389), `parseAndValidateJournal` (~390),
     `verifyAuthenticity` (~520), `JournalParseResult` (~364) and anything else they need. Pasted onto main's file;
     nothing else from that file. First check: the review says parse returns `JournalReadResult.Valid` carrying the
     wrong payload type; `parseAndValidateJournal` still returns `JournalReadResult` (read), so expect that fix.
     Fixes are MINIMAL (compile and behaviour only, no restyling), and each one is listed with its reason:
     the number of fixes needed is part of the result.
   - Source F (fresh): written from main's function, same stage split (parse, header ranges, unseal DS half,
     unseal anchor half, authenticity, build Valid), without looking at O's code while writing it.
   - Both on the branch as separate local states (stash or patch files in ~/toolchain/svr_refactor/bakeoff/),
     never both in the tree at once; only the winner is offered for a commit.
   - Criteria, fixed IN ADVANCE, in this order:
     (a) gates, both must pass or that side is out: compiles; full uncached suite green; (REVISED after phase 0,
         where 11 of the 13 journal mutants survived on main) the same mutants, re-expressed on each version for the
         SAME rule, are killed at least as often as on main once the characterization tests exist; AND a
         line-by-line checklist shows every guard term of main present in the version (this covers the
         documented-redundant checks, e.g. `vaultId == bucketId`, which no test can catch); the rules being (Absent vs Corrupted for:
         empty bucketId, missing pref, field count != 8, bad numeric header, bad ranges, failed DS unseal, failed
         anchor unseal, failed authenticity incl. `vaultId == bucketId`, each continuity check); secret handling
         and storage order unchanged by reading the diff against main.
     (b) if both pass: lower NLOC of the function plus its new helpers; then max CCN; then the smaller,
         easier-to-review diff against main.
     (c) a tie goes to F (simpler origin, no fixes to explain).
   - Record: lizard numbers, line counts, the fix list for O, mutant tables per version, the verdict, in
     ~/toolchain/svr_refactor/bakeoff/RESULT.md. The lesson sets the approach for phases 2-4 (if O wins clearly,
     consider the same bake-off for evaluateBucketState; if F wins, the opencode copy is used for ideas only).
2. evaluateBucketState (count which of the 8 cases are pinned; add the missing ones first).
3. decryptWithPassphrase (secret allocation stays in the orchestrator; extract only lockout checks and outcome
   construction; keep the foreign-salt lockout check BEFORE the load/heal).
4. configurePassword last (one explicit resource owner, or no extraction across allocation points).
5. Optional, owner's choice: file split (codec, then the persistence store).
Out of scope (behaviour changes): the foreign-token false failure, the N-group, CK1/CK2 semantics.

## Owner's answers (2026-11-26)
- Scope: hotspots first (phases 0-4); the file split is decided afterwards.
- Build: READ-ONLY for now. No Gradle runs until the owner says so (root disk 97 MB free).
- Phase 1: bake-off of the opencode journal code vs a fresh version (the "middle option").

## Read-only coverage findings (by reading test names and bodies; NOT confirmed by mutants)
- Item 1 is probably already covered: UltraSecureDecryptionTest:141 (configure A, encrypt, decryptWithPassphrase
  on B derives from the password, asserts the exact plaintext) and (A1 at ~345 decrypts after unlock, but its assertion on
  the result was NOT read). A zeroed activation key would fail UltraSecureDecryptionTest:141. Confirm with a mutant
  when builds are allowed; write a pin only if it survives.
- evaluateBucketState cases, by test name (all in SecurityAuditRegressionTest):
  Case 3/4/5 roll-forward: ~1919 ("post-journal crashes roll forward across all phase boundaries");
  Case 6 pre-journal crash / stripped journal: ~1760; Case 7 dual-file erasure: ~1631;
  replayed journal after KeyStore advance (Case 8 path): ~1538; true commit with absent journal: ~1501;
  Case 1 and Case 2/5b: only implicitly (every fresh or restarted repository).
  NOT found by name: a malformed journal string (wrong field count, bad numeric header, out-of-range header ->
  Corrupted), the journal-vs-bucket vaultId mismatch, and the tamper-heal roll-forward
  (corrupted DS/ANC blob + isHealTransition). These are the first characterization tests to write for
  phases 1 and 2 (tests first; they should pass on main: characterization, labelled as such).

## Owner decisions (later, 2026-11-26)
- ALL characterization tests are written before any refactoring; they go in their own PR first (branch `test/rate-limit-recovery-characterization`, worktree `~/CipherKey1-tests`). Progress: PHASE0_RESULTS.md "Progress".

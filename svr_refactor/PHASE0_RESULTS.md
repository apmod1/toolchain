# Phase 0 mutation results (2026-11-26)

Tree: unmodified `5262f1b` (SecureVaultRepository.kt sha256 72715be34f6e...). Each mutant against the FULL suite
(257 tests), uncached, --no-daemon. Baseline 257/0/0/0 (logs/baseline_full.log). All 38 runs valid: no cache,
no environment signature, no compile error, no timeout. Tree restored and verified equal to HEAD afterwards.

**Killed 7 of 38; survived 31.** Survivors are test findings until each is explained.

| Mutant | Verdict | Function: change | Failing tests (class::test, truncated) |
|---|---|---|---|
| J01 | SURVIVED | readAndUnsealJournal: empty-bucket guard removed |  |
| J02 | SURVIVED | readAndUnsealJournal: wrong field count read as Absent |  |
| J03 | SURVIVED | readAndUnsealJournal: bad numeric header read as Absent |  |
| J04 | SURVIVED | readAndUnsealJournal: header range check removed |  |
| J05 | SURVIVED | readAndUnsealJournal: DS-half unseal failure read as Absent |  |
| J06 | SURVIVED | readAndUnsealJournal: anchor-half unseal failure read as Absent |  |
| J07 | SURVIVED | readAndUnsealJournal: DS/anchor halves equality dropped |  |
| J08 | SURVIVED | readAndUnsealJournal: vaultId == bucketId dropped |  |
| J09 | KILLED | readAndUnsealJournal: header predecessor comparison dropped | SecurityAuditRegressionTest::Finding A6 Checklist 5 and Refinement 2 - post-journal crashes roll forward acros |
| J10 | SURVIVED | readAndUnsealJournal: header successor comparison dropped |  |
| J11 | SURVIVED | readAndUnsealJournal: one-step continuity dropped |  |
| J12 | SURVIVED | readAndUnsealJournal: failed authenticity read as Absent |  |
| J13 | KILLED | readAndUnsealJournal: entry carries the anchor blob as the DS blob | SecurityAuditRegressionTest::Finding A5 and Checklist 5 - multi-record legacy identity-hash foreign buckets mi<br>SecurityAuditRegressionTest::Finding A6 - replaying DataStore anchor and a formerly valid staged journal fails<br>SecurityAuditRegressionTest::Finding A6 Checklist 2 - uncertain SharedPreferences commit returning false after<br>SecurityAuditRegressionTest::Finding A6 Checklist 5 and Refinement 2 - post-journal crashes roll forward acros |
| E01 | SURVIVED | evaluateBucketState: corrupted journal no longer fails closed |  |
| E02 | SURVIVED | evaluateBucketState: explicit keyGen vs IV mismatch ignored |  |
| E03 | SURVIVED | evaluateBucketState: Case 1 ignores KeyStore keys |  |
| E04 | SURVIVED | evaluateBucketState: Case 1 ignores requireNonEmpty |  |
| E05 | SURVIVED | evaluateBucketState: Case 1 ignores in-memory sequence |  |
| E06 | SURVIVED | evaluateBucketState: Case 7 dual erasure accepted as clean |  |
| E07 | SURVIVED | evaluateBucketState: journal vs in-memory sequence dropped |  |
| E08 | SURVIVED | evaluateBucketState: journal gen may lag the KeyStore |  |
| E09 | SURVIVED | evaluateBucketState: heal transition never recognised |  |
| E10 | SURVIVED | evaluateBucketState: heal transition ignores lockout duration |  |
| E11 | SURVIVED | evaluateBucketState: Subcase 5 writes DataStore |  |
| E12 | SURVIVED | evaluateBucketState: Subcase 4 writes DataStore |  |
| E13 | KILLED | evaluateBucketState: Subcase 3 skips the DataStore write | SecurityAuditRegressionTest::Finding A6 - replaying DataStore anchor and a formerly valid staged journal fails<br>SecurityAuditRegressionTest::Finding A6 Checklist 2 - uncertain SharedPreferences commit returning false after<br>SecurityAuditRegressionTest::Finding A6 Checklist 5 and Refinement 2 - post-journal crashes roll forward acros |
| E14 | SURVIVED | evaluateBucketState: anchor-absent first-step clause dropped |  |
| E15 | SURVIVED | evaluateBucketState: DS predecessor ignores keyGen |  |
| E16 | SURVIVED | evaluateBucketState: Subcase 3 ignores the anchor |  |
| E17 | SURVIVED | evaluateBucketState: grafted journal rolled forward |  |
| E18 | SURVIVED | evaluateBucketState: storesMatch ignores failedAttempts |  |
| E19 | KILLED | evaluateBucketState: storesMatch ignores foreignFailures | PerTokenForeignCounterTest::TAMPER - a DataStore copy and an anchor copy that differ only in the failures map  |
| E20 | SURVIVED | evaluateBucketState: storesMatch ignores in-memory sequence |  |
| E21 | SURVIVED | evaluateBucketState: storesMatch ignores vaultId |  |
| E22 | SURVIVED | evaluateBucketState: storesMatch ignores predecessor fields |  |
| E23 | KILLED | evaluateBucketState: Case 6 pre-journal crash accepted | SecurityAuditRegressionTest::Finding A6 Checklist 3 and Refinement 4 - pre-journal crash or stripped journal w |
| E24 | KILLED | evaluateBucketState: older keys never retired | SecurityAuditRegressionTest::Finding A6 Checklist 5 and Refinement 2 - post-journal crashes roll forward acros |
| Z01 | KILLED | configurePassword: session activated with an all-zero key | CipherKeyImeServiceTest::Section C Input 7 and B1 - CipherKeyImeService cancels passphrase prompt on selection<br>CipherKeyImeServiceTest::b4B2B6_imeMilestonesAndForeignPeekSurvivesLockedStatusEmissionsAndScrubsOnExternalLoc<br>ExampleRobolectricTest::real LibsodiumEngine and StrongBoxKeyStoreManager enforce 12 char password, hardware s<br>SecurityAuditRegressionTest::Audit Findings 1 to 10 - KeyStore delete verification, in-flight auth vs lock, pr (+18 more) |

## Survivors grouped by cause (by READING HEAD 5262f1b unless marked; nothing here is a test result)
Rule: a mutant reachable only with a FORGED sealed blob (needs the KeyStore key) is redundant under the threat
model: document it, keep the check. A mutant reachable with a malformed string, a replay or mix of AUTHENTIC
snapshots, or a store swap under a live repository is a real gap: it gets a test.

| Group | Mutants | Why it survives | Action |
|---|---|---|---|
| A. Decode invariant | J08, E21, J11, J04, E22 | `decodeRateLimitPayload` (~177-246) `require`s vaultId == bucketId, payload keyGen == unseal keyGen, seq/keyGen >= 1, prev >= 0, seq == prev+1 and keyGen == prev+1 for every unsealed state. J04 and J11 also cover each other (a header gen 0 forces the legacy decode, whose state fails the +1 check). E22: equal seq and keyGen imply equal predecessors under that rule | Document; keep every term (refactor checklist) |
| B. Malformed or unsealable journal read as "no journal" | J02, J03, J05, J06, J12, E01 | No test plants a bad journal next to an in-sync state; with the KeyStore ahead, Case 6 heals anyway and hides it | ~6 tests: in-sync control + one per form (drafts/phase0_test_design.md) |
| C. Tampered plaintext header | J10 | Only the successor pair is unchecked by tests (J09, the predecessor pair, is killed); nextGen is redundant (it is the unseal gen), nextSeq is live | 1 test: captured real journal, nextSeq altered -> 900_000, unaltered control -> 0 |
| D. Live-repository rollback (in-memory sequence) | E05, E07, E20 | `highestSequenceByVault` only matters when stores are swapped under a running repository; no test does that | ~3 tests: restore an older authentic snapshot under a live repo -> heal |
| E. Journal-branch decisions | E08, E09, E10, E14, E16, E17 | Need replayed or mixed authentic journals and stores (E09/E10 also an unreadable store next to a heal-transition journal) | ~5 tests, the hardest group |
| F. Case 1 / Case 7 conditions | E03, E04, E06 | Only the foreign caller passes requireNonEmpty=false; local callers mask Case 7 (no-material path turns a non-heal Clean into a heal, ~2652); foreign path has the identity.isTampered precheck first | Analyse each path separately, then tests where reachable |
| G. Two authentic states at the same (bucket, seq, keyGen) | J07, E18, E15 | Needs two different sealed states with equal seq/gen (e.g. a failed ratchet retried); unknown whether production can produce them. E19 (the failures map) IS killed by a test that builds such a pair | Analyse; test with the TAMPER technique if reachable |
| H. Probably no effect | E11, E12, J01 | E11/E12: the DataStore already holds jState, so the extra write is the same state (completeRollForwardLocked NOT read yet). J01: callers never pass an empty bucket id (local uses a fallback id, the no-material loop filters empties) | Document after reading completeRollForwardLocked |

Rough test count: about 17-19 new tests (B 6, C 1, D 3, E 5, F 0-2, G 0-2). Documented-redundant: about 8.
Consequence for the bake-off gate (plan): "every journal mutant killed" cannot be met on main (11 of 13 survive).

## Progress
- 2026-11-26: group B written (`MalformedJournalFailsClosedTest`, 7 tests, worktree `~/CipherKey1-tests`, branch `test/rate-limit-recovery-characterization`, uncommitted). 7/7 pass on main. Kill check for J02 J03 J05 J06 J10 J12 E01 NOT yet run (command in HANDOFF.md).

# Review of docs commits 540b761 and 822a067 (read-only)

Method: my own python3 -I scripts over the JSON/XML evidence, git show on test sources at 822a067, CI artifacts. The final-tree XML (results/CipherKey1-sb-tests8) was not read.

## WRONG
- Item (10), m11: described as "candidate near-equivalent". The commit message, item (9), the review's 4b note and the pre-run prediction in SESSION_HANDOFF all class m11 as TIMING-ONLY (seven equivalent = m07 m19 m21 m26 m32 m33 m34; timing = m08 m11). Internal inconsistency. The JSON description of m11 does say "(candidate near-equivalent)".
- 822a067: "the G labels of AdoptionAfterFailedCommitTest and DiscardNeverForConfiguredVaultTest in Appendix A.2". A.2 has 16 AdoptionAfterFailedCommitTest::G rows but no DiscardNeverForConfiguredVaultTest G4 row (grep "G4" in the review = 0; the class is mentioned only in 9.5 text).
- Item (6): "109 added fun lines minus 18 renames, 12 classes = 91 tests". git diff 3b6c43c e160d5a (test dir): 118 added fun lines, 18 removed, 17 files, 100 added @Test. Neither 109 nor 12 reproduces (91 = 82+3+3+2+1 is only internally consistent).
- Item (5): "of the 16 classes without the teardown": I get 8 of the 23 classes of the final-tree order run without a tearDownKeyState( call (Adoption, DiscardNever, InstallId, KeyGenInvalidParams, LegacyKeyCleanup, ProtectionMetadataOnDelete, UnadoptedWrappingKey, VaultCreationKeyPolicy); 37 of 53 test-source files. 16 is the number of classes that USE it (16 *Test.kt call it). Looks like the number is inverted/misattributed.

## CANNOT VERIFY
- 491 executions / 489 distinct / 55 files / 0 failures (XML not read). Supported by work/rename_full.out and docs_numbers.out (both say 55, 491, 489, 0/0/0). Arithmetic checked: @Test count at 822a067 = 489 (per-class: TearDownKeyStateTest 3, Guarantees 7, Probe 1; rest 478 by CI); 478+3+1+7 = 489; +2 = 491 matches 4b baseline "cases" 491 (both baselines) and round-4 baseline 484 = 482+2 (491-7 = 484). The "2 re-runs = Gap test and probe" is plausible, not shown.
- Item (6) audit counts (82/3/3/2/1; "three comment-only items"): doc itself says no result file stored. a2c1129 shows 7 renames and comment edits in >=2 comment-only files; exact "three" not countable.
- Item (9): 24 repository-level mutants "change StrongBoxKeyStoreManager.kt and SecureVaultRepository.kt" and the sb15/sb16 prefixes: mutant sources are outside the allowed folders (sb15 ids exist in work/ only in drafts).
- 7653c8a failed after 23 s / ba68656 took 28 min 28 s / "first run, no earlier failure" of 4b: only SESSION_HANDOFF (owner's word); the doc already says "not verified". Commits 7653c8a, ba68656, 51a0cfd exist in git.
- CI artifact folder to commit mapping (reports_2026-12-02 = 03387ef): no sha inside artifacts; only consistent by timestamps (XML 19:52 after commit 19:41; e160d5a 23:49 after 23:44).
- "m08, m09, m10 ran twice by design": runs=2 in JSON (37 records) verified; "by design" not shown.
- Item (3) "the G1 change may have been made by an agent": hedged in doc, no evidence either way. G1 diff file is indeed missing.
- "Overstatement of 'by script'": no script file in work/ for (a) the 32-occurrence count in 540b761, (b) "three tests named G4 counted by script". verify_8commits.py (14-line check) exists but is dated 06:01, after the 05:54 docs commit. (My recount agrees with all three numbers: 32, three G4, 14.)
- Item (9) "the 24 are all accounted for"/"timeouts 0" etc. fine; "Part B n/a": docs never say n/a; only round4_summary_run1.md has "n/a" for group 2 in Part B (JSON has 0). No docs text affected.

## Notes (not wrong)
- "14 lines" = 14 insertions and 14 deletions in c6ac189 (one file, names/comments only; 28 changed lines in total). Wording ambiguous but true.
- "one setup line" (bb6189e) is 2 insertions (a comment and the install call).

## VERIFIED count
About 78 individual claims VERIFIED, including: Part A 10/0/0/24, Part B 1/0/0/3, Part C regrouped 18/4/2/0 and driver 0/22/2/0, 4b 25/0/0/9 with all id lists in item (10) (check_docs_ids logic recomputed from JSON), the 15 real-gap ids and the G1..G6 mapping (kill sets from 4b JSON), m03 label, 37 records, baselines 133/484/2 and 134/491/2 (both runs), CI 471/49 and 478/50, 0/0/0, position 23 of 49 and 23 of 50, 2m18/1m50 and lint 0/61, order runs 187 x4 (PRE_reverse 0, CUR_reverse 1 failure, AndroidKeyStore not found), alone 13 tests 1 failure on unmodified tree, final tree alone 13/0, forward and reverse 200 tests x23 classes 0 failures, reverse puts the class 5th, rename mapping (exactly seven, a2c1129), quoted old and new names, 14 changed lines, 32 occurrences (22+2+2+6 in items 3, 8, 9, 10), Adoption G1/G1b/G2/G3/G3/G5 and three DiscardNever G4, lowercase worker names, evidence_helper_gaps failure counts 1/2/4/1/1/1, six green runs 7/7, sha256 equal before/after, G1 console 04:04:33 vs first diff 04:04:43, plan_A failure messages, key-absence T1/T2/T5/T6a old-code failures, TearDownKeyStateTest test 1 failure only, app/src/main diff e160d5a..822a067 empty, 4b built on b5629e4 with identical test file (old names), M13/D02 truncated-name ambiguity and the killer, B3 test content and the two B3 tests, M19 cell (R4 Part B killed by the two named classes, P06 D04 F02 survive), production writes status+marker in one commit, C04/P13 rename pointers, section 9.5/A.2 pointers.

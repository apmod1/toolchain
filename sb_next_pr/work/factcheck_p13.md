# Fact check P13 (read-only; git objects, artifacts and work-dir scripts)

Topology (git): hardening/p13-accepted-limit = 4 commits on origin/main 747ed8f: ae2a684, 5399ed6, f34bafa, 50ecad8 (tip, result paragraph). ci/mutation-p13 = f34bafa + af6321e + defcf4e; its merge-base with the hardening branch is f34bafa, so it is NOT on top of the four and does not contain 50ecad8 (5 commits origin/main..ci/mutation-p13).

## WRONG / CANNOT VERIFY / overstatements
| Item | Evidence |
|---|---|
| 1. "ci/mutation-p13 has 2 more commits on top of those four" | WRONG: it branches at f34bafa (merge-base); the 4th hardening commit 50ecad8 (result) is not in it. `git log hardening..ci` lists 2 commits only because of that. The run was on defcf4e, which lacks 50ecad8, which is expected. |
| 2. 50ecad8 result paragraph: "commit defcf4e as reported by the owner" , "summary command had not been run with part B alone before; it ran without error" | CANNOT VERIFY (owner / Actions page; the paragraph itself labels the first as not verified by logs). Numbers in the paragraph all match artifacts (see VERIFIED). |
| 3. f34bafa and 50ecad8 "Earlier text is unchanged" | 4 earlier lines are edited in place: B1-B6.md old lines 339 (item 6), 502 (M8), 551 (P13), 576 (D06). Only item 6 keeps the old line as a strict prefix. For 502/551/576 the old line ends with `|` (cell/row close) so old is NOT a strict string prefix; the old cell text is a prefix of the new cell text (M8 and D06: empty cell filled; P13: text appended after "(see 9.5)" with "; 2026-12-03: ..."). No other deletion in either doc (history file: pure insert). 50ecad8 deletes 1 line (P13 row, old cell text is a prefix of the new cell text; old line not a strict prefix because of the closing "|") and adds 2 lines to the history (blank + paragraph). Overstatement only by strict reading. |
| 4. 12.13 "checked by script" (a) and (b) | Scripts exist (work/p13_change_checks.py, .out) but they read the working tree of /home/vboxuser/CipherKey1-sb-docs (not a commit) and the mutants file ~/toolchain/sb14_mutants.py (not scripts/ci/mutation/sb14_mutants.py). I re-did it from git objects (anchor in both branch tips = 1 match, only 4 added `//` lines, test diff 1 line pair): result agrees. So true, but about a working tree, not the committed state. |
| 5. af6321e "The frozen file list follows in the next commit" | af6321e already contains FROZEN.txt (17 lines, round 4 header and old round-4 hashes/blob ids); defcf4e only rewrites 6 lines (header, 2 sha, 3 blob). Minor wording. |
| 6. Workflow "triggers only on ci/mutation-p13" | push trigger is only that branch, but `workflow_dispatch:` is also present (same as round 4b). Header comment is stale: still says "helper mutants, sealer mutants, repository mutants" and "10 shards". |
| 7. "489 distinct tests" (12.13 prediction) | baseline.json files give tests_run 491 / cases 491 only; "executions 491 distinct 489" exists only in work/final_full.out and rename_full.out (a local run on another tree). CANNOT VERIFY from the CI artifacts. |
| 8. "this test killed P13 once in a full-suite run" (12.13) | Appendix row says "R3 survived targeted classes; full-suite kill did not repeat (timing)" but names no killing test in the committed docs; killing test identity CANNOT VERIFY from the 6 commits (artifacts of round 3 not read). |
| 9. Actions page / owner decision, outside review, "run on GitHub" | CANNOT VERIFY (rest on owner or Actions page). Local artifacts do support the run (below). |
| 10. Unlisted change in af6321e | M19 was also removed from part B (sb17_mutants_norm.py); message says "single mutant P13", consistent but not named. |

## Recomputed results (VERIFIED)
- baseline-1 and baseline-2: targeted, full, holder all PASSED exit 0; tests_run 491/491/2 each.
- shard-0.jsonl: P13 run 1 PASSED exit 0 tests_run 491; run 2 FAILED exit 1 tests_run 491; failing = ["KeyInspectionConcurrencyTest > B3 - a discard issued while seal has stored a new key and not yet recorded it leaves the key present and adopted"]; r2 log: AssertionError at KeyInspectionConcurrencyTest.kt:210, "491 tests completed, 1 failed".
- Line 210 at ci/mutation-p13 = `assertTrue(hasWrappingKey())` (an outcome assertion after gate.open()); the BLOCKED assertEquals is line 204 and did not fail. Matches 12.13 outcome (2).
- summary.json: groups 1-4 empty, flaky_unresolved [P13], kinds survived+killed, equation "0 + 0 + 0 + 0 + 0 + 1 = 1", full_rerun_status [PASSED, FAILED].

## VERIFIED (how)
- All 6 commits (incl. 50ecad8: 2 files, 3+/1-, blank line, authorship sentence, final line, no Co-Authored-By/Claude-Session; message claims line 210, BLOCKED not the failing assertion, groups 0 / n/a / 0 / 0, flaky_unresolved, P13 row note: all match): author Apurva Mody; blank line after subject; authorship sentence; last line `Co-Authored by Claude`; no Co-Authored-By / Claude-Session (raw cat-file). aee61b5 exists, is ancestor of main, message "OpenAI models Sol and Astra".
- ae2a684: 1 file, 1+/1-, only the fun-name line; old and new names equal the quoted ones; assertion message "between lookup and adoption" still present.
- 5399ed6: 1 file, 4 insertions, all `//` lines above the synchronized block in seal(); difflib shows a pure insert; code lines unchanged.
- f34bafa: 2 docs files, 10+/4-... (22 ins/4 del total), content as listed; no code.
- P13 anchor in sb14_mutants.py matches exactly once in StrongBoxKeyStoreManager.kt at both branch tips; P13 edit = second `synchronized(WrappingMonitor) { adoptWrappingKeyLocked() }` immediately after the first block, so nothing (no provider call, no commit) lies between the blocks.
- Code claims: seal/getOrCreateKeyLocked/adoptWrappingKeyLocked/discardUnadoptedWrappingKey (marker alone; pendingAdoption reset; clear all prefs)/deleteAliasVerified (containsAlias, deleteEntry, containsAlias) as described; after a discard in the gap adoption sees marker false and pendingAdoption false and returns silently. Marker true is committed with the protection status in recordProtectionStatus (one commit). Only callers of prepareWrappingKey/discard/seal in main: SecureVaultRepository lines 723, 728, 762, all inside the authMutex.withLock that opens at 684 (configurePassword).
- Fake provider: engineGenerateKey returns SecretKeySpec; onKeyStored fires inside engineGenerateKey after entries[...] is set (inside key generation, inside getOrCreateKeyLocked = first block); engineDeleteEntry removes the entry. First B3 test parks the sealer thread in prefs.beforeCommit (its first commit = adoption, second block under P13), second parks at onKeyStored (first block). BLOCKED assertion at line 204 of the second test; cf9ce43 authored as "Antigravity" co-writer (matches "another AI session").
- minSdk = 26 (app/build.gradle.kts). 9.5, item 6, M8/D06/P13 row and 12.13 text match code and tests as above.
- Tooling: sb14/sb15/sb16 identical to round 4b; sb17_mutants_norm PART_B_IDS = [P13] (M19 removed); sb17_ci FLAKY adds P13; workflow vs round 4b: name, branch, CK_PARTS "B", matrix shard [0], max-parallel 1, "shard 0 1".
- FROZEN.txt: 13 entries (5 sha256 + 8 blob) plus 4 comment lines; all 13 match the tree at ci/mutation-p13 tip and at af6321e (sha256 of the 5 script files, git rev-parse for blobs/trees); defcf4e diff = 6 lines.

Result paragraph (50ecad8) numbers checked: baselines 491/491/2 twice, run 1 pass, run 2 fail, test name, line 210, line 204 = BLOCKED, group table incl. group 2 n/a, equation, timeout/invalid/missing 0, targeted baseline ran 491 because BASELINE_CLASSES is empty for CK_PARTS=B: VERIFIED.

Count of VERIFIED claims: about 45 (WRONG: 1; CANNOT VERIFY: 4; overstatements: 4).

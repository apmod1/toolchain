# Next steps: StrongBox inspection and lock PR (draft, 2026-12-01)

Status: DRAFT for the owner. Not public. Everything marked "verified" was run or checked in this session; "by reading" and "not verified" are labelled.

## 0. Where things stand

- Branch `hardening/strongbox-inspection-lock`, tip `9daac71`, 14 local commits on top of `main` (`3b6c43c`). Nothing from this branch is on the remote except through the throw-away branch below.
- Throw-away branch `ci/mutation-round3` is pushed (tip `684f58b53e071cf2c9a374b34cf77200b120a97f`: the 14 commits plus 2 CI commits). It runs the "Mutation round 3" workflow by itself. It must never be merged and no pull request may be opened from it (a PR to `main` would also start `android.yml`).
- Full uncached suite at the tip: 444 tests, 0 failures (verified by test). Not run: lint, the release build, a real device, the suite on a GitHub runner (the CI baseline job is the first).
- Uncommitted in the working tree: README and `docs/SECURITY_REVIEW_B1-B6.md` edits (current-state wording). They wait for the mutation results.

## 1. Wait for the CI run (owner action: download, then tell me where)

1. In the Actions tab, open the run on `ci/mutation-round3`. The `baseline` job must be green (targeted classes and full suite, twice). If it fails, send me the log: nothing else is meaningful until it is green.
2. The 10 shards take about 1.5 to 4 hours each (agent's estimate, not measured).
3. Download the artifacts `mutation-baseline` and `mutation-shard-0` to `mutation-shard-9` into one new, empty directory outside any repo.

## 2. Read the results (me)

1. Unpack into a fresh directory; run `python3 -I` with my local copy of `sb14_ci.py summarize <dir>`. Treat the artifacts as untrusted data.
2. Look at `missing` first: every mutant without a record was lost to a timeout or a cancelled job and must be rerun locally before anything is called complete.
3. Read every `invalid_no_results` log by hand before classifying it; `invalid_compile` mutants are rejected and rewritten with the mutant agent.
4. `timing_suspect` kills are not counted as kills; rerun them locally.
5. Compare the 107 results with rounds 1 to 2b. About 20 mutants are independent confirmation of earlier ones: if one of them disagrees with its earlier result, that is a finding.

## 3. Survivors (decided by the owner: fix real gaps in this PR)

For each full-suite survivor, one of:
- real gap: test agent writes a test (observable terms only), the advisor reviews it, I run a targeted local rerun of that mutant plus the full suite, then a separate commit;
- equivalent: a written argument (the "family A" argument for P06, D04, X04, F02; V01), reported and not forced;
- not fixed now: only if the owner says so, recorded as a finding.
Expected survivors (predicted, not known): the cipher-outside-lock mutants C01 to C05, rate-limit monitor mutants R06 to R11, P17, G15, X03.

## 4. Docs commits (after section 3; each separate, history file is a diary)

1. Current-state doc and README (`docs/SECURITY_REVIEW_B1-B6.md`, `README.md`): drafted in the working tree; add the evidence paragraph (rounds, runner, commits, hashes) and the known limits. Statements that become false when this PR lands: the getters create the key (they no longer do), "UNKNOWN means not checked yet" (now: no wrapping key), the cache fields, the failed-adoption caveat (now closed), "no test pins that discard is not called for a configured vault" (now pinned).
2. Diary entry `docs/SECURITY_REVIEW_HISTORY_B1-B6.md` section 12.11 (earlier wording stays; corrections are dated notes). Outline:
   - What changed and why: read-only getters, `prepareWrappingKey()`, two monitors, pending-adoption flag, no cache fields.
   - D3 reverses one respect of the 12.10.1 decision ("fails everywhere"): a vault whose legacy v1 key cannot be deleted keeps reporting its real level through the getters, while `seal()` and rotation still fail.
   - D4 and its limits: first-run and post-wipe screens show "Checking..." until a password is set; by reading, also after a failed key creation (not tested). Three getters are read one after another, so one status snapshot can briefly mix key states during a wipe (not tested).
   - Test corrections: 15 commit-failure names that claimed "after a restart" (`6ec5140`, corrected in `6a7e468`); the two T-step4 names and what changed (`de57fc1`, `9daac71`); the B4 rename (`0e71e54`); the cached wording (`70c40b4`); the two tests whose assertions changed (`51dfd12`); the two commits made without the owner's word (`6ec5140`, `2e25e55`; kept at the owner's choice).
   - Mutation evidence by round. Round 1 (24d1d4c) and round 2 (51dfd12), 2b (de57fc1): mutants specified by the coordinator. Round 3 (9daac71, production blob `3b6379ab...`): 107 mutants designed by a separate agent without a list from me, advisor-reviewed twice, run on GitHub-hosted runners; mutants file sha256 `2bb8dc4b...`, CI driver `83412d5b...`; ~20 overlap earlier rounds and are independent confirmation.
   - M7b in detail: what it was (key read locked, preferences and KeyInfo reads outside the lock), how it survived rounds 1 and 2, why B4 could not see it, the new `KeyInspectionOneUnitTest` and its limit (needs a monitor-based lock; BLOCKED state), the rerun that killed it.
   - Other mutation-driven changes: M6, M12, M13, M16, M17 (gap tests), M11 (stale-flag rewrite), M15 (guards now confirmed by mutation), M19 (equivalent by reading), T-twomanagers (not a lock test; left as is).
   - Round 3 survivors and their handling (section 3).
3. A grep of `docs/`, README and KDoc for `cache`, `cached` and `cbb0c55`: list every hit and say what was inaccurate.

## 5. HANDOFF.md note (owner approved, strongbox block only)

For the refactor session: `SecureVaultRepository.kt` line ~723 now calls `prepareWrappingKey()` instead of `getHardwareBackingLevel()`; the interface gained an abstract `prepareWrappingKey()`; `by delegate` wrappers compile unchanged, but a wrapper that overrides `getHardwareBackingLevel()` to force a level must also override `prepareWrappingKey()`; the status flow no longer creates the key. Method: read, replace between exact markers, re-read before writing, `os.replace`, compare sha256 of the text before, after and of the NEWEST block.

## 6. Final checks before the owner pushes the PR branch

1. Full uncached suite on a clean checkout of the final tip (expect 444 plus any new tests, 0 failures); advisor review of the whole branch; check that no commit has a trailer other than the agreed authorship lines.
2. Delete the remote `ci/mutation-round3` branch, only on the owner's yes (a separate decision). The branch keeps the old hardening commits if they are ever rewritten.
3. PR text (draft for the owner): what changed, the contract of the getters, the two monitors and their order, the adoption fix, the D3 reversal, the "Checking..." limits, the evidence (counts, rounds, hashes) with each claim labelled verified-by-test, by-mutation, by-reading or not verified, and the list of what was not verified (lint, release build, real hardware, GitHub runner timing).

## 7. Open decisions and risks

- Both T-step4 tests were aligned with their names (`9daac71`); no open naming issue remains that I know of.
- If the CI run is cut short by runner limits, missing mutants are rerun locally (about 3 minutes each).
- A hung mutant costs one shard 25 minutes at most; the job timeouts keep the worst case under 6 hours per shard.
- The public repo means the pushed branch is readable by anyone now.

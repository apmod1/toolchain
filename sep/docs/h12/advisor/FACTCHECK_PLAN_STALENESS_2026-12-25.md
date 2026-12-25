# Fact-check agent: staleness claims about the H12_O2 plan (2026-12-25)

Requested by the owner ("you need to go verify with a fact check agent to verify you are right about staleness"). The coordinator's summary of the verdicts, and three corrections to the coordinator, are recorded in the status doc of the same date.

Provenance: extracted by script from the agent's own transcript (session of 2026-12-25); nothing reworded. Harness boilerplate (system reminders) was removed. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so.

## 1. What the agent was asked (verbatim)

### Message 1 (the task)

You are an independent, READ-ONLY fact checker. Do NOT edit, create (outside your reply), delete, move, commit, push, or run any test suite, build, Gradle, or mutation script (the machine is busy and the owner has not said it is free). Allowed: Read, grep/ls/cat/git log/git show/git diff (read-only), wc, sha256sum, python3 -I one-liners that only read files. Cap yourself at about 30 tool calls. Casual chat style is NOT wanted; write plain precise prose, no profanity.

CONTEXT: The owner of ~/toolchain (SHA-256 git repo; H12 = structured failure capture for the CipherKey1 agent-separation toolchain) asked a coordinator to read the plan `~/toolchain/sep/docs/H12_O2_PLAN.md` (identical copy at ~/H12_O2_PLAN.md) and say what in it is STALE. The coordinator made the claims below. Your job: for each claim say TRUE / FALSE / PARTLY / CANNOT CHECK, with the evidence (file path and line or git commit) and a one-line correction where the claim is wrong. Do not take any claim, number or quote on faith, including from the plan, the status doc, or this prompt. Where a number can only be known by running a suite, say so and instead report what the recorded sources say and whether they agree with each other (label which is which).

Authoritative sources to read: `sep/docs/h12/H12_SPEC.md` (revision 5 as corrected; sections 7 landing, 8 decision table, 11 owner rulings, 12 second-review rows R1..R25 and the landing gate, 13 design points), `sep/docs/H12_O2_PLAN.md` (section 4.3 phases at about lines 266-335, section 4.4 decision rows), `sep/docs/REVIEW_AND_STATUS.md` (the last four sections, from "Session of 2026-12-20 to 12-21" to the end), `sep/docs/h12/R24_PINS.md`, `sep/docs/h12/sheets/`, `sep/docs/h12/port-check/`, `~/SESSION_HANDOFF_AGENT_BUILDING.md` item 41, git history of `~/toolchain` (`git -C ~/toolchain log --oneline`), and the files under `~/toolchain/sep/`.

CLAIMS TO CHECK
A. Plan Phase 4 (gate G4, plan lines ~296-320) lists only the preflight/backup/install/rollback commands plus L1 (probe3, E10 491 count) and L2 (H12LiveProbeTest via ck_run.sh). Check that statement is accurate about the plan text.
B. The spec (sections 8, 11, 12, 13) requires MORE than that for landing, specifically: (i) TWO OD9 live runs (a hang ended by the 1200 s timeout, and a worker death) [claimed R20]; (ii) a rollback with cmp/stat, a post-rollback real build, and J18 checked in both directions, with Q12 not closed automatically [claimed R23]; (iii) L2 must attempt pre-creation, deletion and rename, modification and modification by a surviving process of the result file [claimed R24]; (iv) a six-item landing gate with items 1-4 and R22 before the root install and items 5 and 6 after it; (v) the J18 probe rerun 26/26, the 491 count, and the Android and O3 run. For each sub-claim, give the spec section/row where it is actually written, or say it is not there, and note any wrong R-number in my labels.
C. Plan Phase 1 step 5 table (plan lines ~276-291) is out of date against the current tree. Claimed current numbers: `test_handoff` 52 (plan says 51), old suite `test_ck_structured` 209 (plan says "208 or the approved new number"), new suites test_h12_listener_harness (w1) 172, test_h12_report_line (w2) 92, test_h12_h10_compat (w4) 126 (plan says "new"). Also claimed: `test_ck_structured_real` is listed in the plan table but is not in the repo. Check each against the repo (does the file exist; for counts report recorded sources: commit messages, status doc, R24_PINS.md, any saved suite logs under ~/ck-h12-box/ or the scratchpad `suitelogs/` at /tmp/claude-1000/s/027947060348/scratchpad/suitelogs/ if readable). Also tell me about ANY OTHER row of that table that is wrong or stale (for example expected counts for test_ck_run, test_ck_names, test_sb_ws, round-3 suites, test_o1_*, test_h8_blind, test_h7_ab, test_sandbox, test_repo_hygiene, mutate_* scores) by checking what the status doc and handoff say the last verified numbers were.
D. Plan Phase 2 (line ~294) wants ONE throwaway branch `ci/mutation-h12` carrying real-Gradle acceptance, the h10real job, the H10 round-3 mutants and the H12 mutants; the actual work split these over `ci/merged-h12`, `ci/mutation-h10-merged` and (not yet existing) `ci/mutation-h12`, and the H12 mutation workflow template `sep/acceptance/mutation/mutation-h12.yml` has no real-Gradle or h10real job. Verify with `git branch -r`/`git ls-remote origin` (read-only) and by reading the workflow file.
E. The plan's section 4.3 Phase 1 step 1 (three-way merge with git merge-file) and Phase 5's archive step 0 exist as described, and the plan's repo copy and ~/H12_O2_PLAN.md are now byte-identical (sha256 db6c6a80a14f327a6ab5a10f193e9e7ed392d09e07bd30166717c4abd0f37ea7). Check.
F. Anything ELSE in plan sections 4.1 to 4.3 that you find to be stale or contradicted by the spec, status doc or code (for example the claim in 4.1 that the three H10 anchors become invalid, the "1200 s limits the whole test task" line, the 8,000,000-byte limit sentence versus the later 8 MiB ruling, the Phase 3/G3 wording, the "H12 done" list). List each with evidence. Do not list things merely because they are old; list only what is actually contradicted.

OUTPUT: a table of claims A-E with verdict and evidence, then a numbered list for F, then a short list of anything in YOUR OWN verification you could not do and why. End with one line: the single most important correction to the coordinator's claims, or "none".

## 2. The agent's final report (verbatim)

## Fact check of the coordinator's staleness claims about `~/toolchain/sep/docs/H12_O2_PLAN.md`

This was a read-only check. I ran no suites, builds, Gradle or mutation scripts, and I edited nothing. I used about 18 tool calls.

### Claims A to E

| Claim | Verdict | Evidence and correction |
|---|---|---|
| **A.** Phase 4 has only the preflight, backup, install and rollback commands, plus L1 and L2 | **TRUE** | Plan lines 296-320. L1 (line 312) has probe3 (517 run, 6 hygiene failures, probe 26/26), E10 491, and an offline render of the six hygiene failures with and without the JSON. L2 (lines 313-320) checks only that *creating* `ck-failures.json` is refused (line 317). Phase 4 leaves out four things the spec requires: that Q12 reopens (spec §7 step 4; §11 OD8, line 143), the three `O3_SPEC.md` amendments (line 143), the compiled-script-cache note for the rollback text (line 143), and any check after the rollback. |
| **B(i).** Two OD9 live runs, R20 | **TRUE** | Spec R20 at line 181, also the §8 OD9 row (line 76) and §11 OD9 (line 145): a hang ended by the 1200 s timeout (about 21 minutes) and a worker death. The label is correct. |
| **B(ii).** Rollback verification, R23 | **TRUE** | Spec R23, line 184: `cmp` and `stat` after the restore, a real build showing O3 active and the listener gone, J18 rerun in both directions, Q12 not closed automatically, and no reliance on the script cache without an observed rollback build. **The coordinator left one part out:** the production and sandbox listener blocks must come from one source, checked byte-equal. |
| **B(iii).** L2 must attempt more than creation, R24 | **TRUE** | Spec R24 at line 185 and §7 step 4 (line 56): pre-creation, deletion and rename, modification of an existing file, and modification by a surviving process. The words "of the result file" are the coordinator's paraphrase, not spec text. |
| **B(iv).** Six-item landing gate | **TRUE** | Spec §12, line 190. Items 1-4 plus R22 come before the root install; items 5 and 6 come after it and before closure. Item 4 also puts the agreed mutation runs before the install. |
| **B(v).** J18 26/26, the 491 count, the Android/O3 run | **PARTLY** | These are in the spec (§7 step 4; OD9 at lines 76 and 145; R21 at line 182; gate item 5). But they are **not "more than the plan"**: plan L1 (line 312) already has 26/26 and 491, and R21 says the 491 run *is* the Android/O3 run. The real addition is gate item 5: that run must cover both the timeout and the worker death (R20 together with R21). No R label is wrong. |
| **C.** Phase 1 step 5 table is out of date | **PARTLY** | Details below. |
| **D.** Phase 2 split over three branches; template has no real-Gradle or h10real job | **TRUE** | Details below. |
| **E.** Merge-file step and archive step 0 exist; the two plan copies are identical | **TRUE** | Phase 1 step 1 is at line 270 (three-way merge with `git merge-file`). Phase 5 archive step 0 is at line 321. `sha256sum` gives `db6c6a80a14f327a6ab5a10f193e9e7ed392d09e07bd30166717c4abd0f37ea7` for both copies. Separately, status doc line 761 records that the merge-file step was **not** done at the port; it was recreated afterwards in `sep/docs/h12/port-check/`. |

**C in detail:**
- **`test_handoff`: plan 51, now 52.** This holds only on local `main`. Pin 9 is commit `b531777`, which is not on `origin/main` (`b3a0434`). Sources: `R24_PINS.md` line 21 ("52 of 52 (was 51)") and status doc line 757. I found no surviving log of that run.
- **`test_ck_structured`: 209.** The plan's "208 or the approved new number" is a placeholder that 209 satisfies (R24 option A), so this row is PARTLY stale, not wrong. Sources that agree: commit `6442c6e` says 209, status line 757 says 209/209, and the scratchpad log `suitelogs/r24new.log` ends "TOTAL passed 209 / 209". The logs `w2c` and `w2d` show the old suite at 208 cases before the rewrite.
- **New suites.** w1 = 172, w2 = 92, w4 = 126. Sources that agree: commit `6442c6e`, status line 757, and scratchpad logs `w1d.log` 172/172, `w2f.log` 92/92, `w4f.log` 126/126. These were run on the scratchpad overlay of the round-3 code before the port commit. **Correction to the claim:** the table has only one H12 row, `test_h12_h10_compat` = "new". There are **no rows** for `test_h12_listener_harness` or `test_h12_report_line`, so "plan says new" holds for only one of the three.
- **`test_ck_structured_real`.** It is not in `main`'s tree, but it **is in the git repo** on `origin/ci/structured-h12` (`78b9a1d`), as `sep/test_ck_structured_real.py`. `sep/acceptance/structured/run_suites.sh:40` records it as "NOT RUN". Status line 757 makes the same "not in the repo" slip.
- **Other numeric rows.** These are recorded but not re-verified, and nothing contradicts them:
  - `test_ck_run` 289, `test_ck_names` 85, `test_ck_diag` 15, round 3 / gaps / blind / deep 155/68/266/451, `test_o1_*` 217/16, `test_h8_blind` 67, `test_h7_ab` 20, `test_sandbox` 46, `test_repo_hygiene` 22 all match status line 570 (final tree, 2026-12-15).
  - `test_frames` 4 matches status line 223. `test_sb_ws` 166 matches status line 445 and handoff line 164.
  - None of these suite files has a commit since the plan was added (`aba4216`).
  - After the port, the only records are "all 26 suites match HEAD where HEAD has them" (`6442c6e`), with explicit numbers only for hygiene 22, sandbox 46 and `test_role_hook_offline` 229.
  - The `mutate_*` scores (13/13, 8/8, 23/24, 21/21) match `6442c6e` and status line 757.
  - The exact current counts can only be known by running the suites.
- **Absent from the table.** `test_role_hook_offline` 229 is in Phase 5 step 0 but not in the Phase 1 table. `test_mutantrole`, `test_lint_cases.sh`, `mutate_ck_edit` and `sigsheet` are missing too; status error (5) records that they were left out of a "whole net". The stray-`flock` count (plan line 293) was not done (status line 757).

**D in detail:**
- `git ls-remote origin` lists `ci/merged-h12` (`641fe9f`), `ci/mutation-h10-merged` (`53f886e`) and older `ci/*` branches. There is no `ci/mutation-h12` on the remote or locally.
- The template `sep/acceptance/mutation/mutation-h12.yml` has the jobs verify, baseline, shard, triage, wave2 and final. None runs `accept`, `h10real` or `run_project`; its Gradle download is used only for the jars.
- The real-Gradle acceptance and h10real ran on `ci/merged-h12`, whose `.github/workflows/merged-h12.yml` has the jobs `structured` and `h10real`.
- Status doc line 783, item (1), already records this deviation.

### F: other things in plan sections 4.1 to 4.3 that the sources contradict

1. **Plan 4.1, lines 220-224 ("mutate_h8 aborts", "3 of 37 H10 mutants invalid", "cannot be re-run on the merged tree").** These are superseded by OD6 and H-1. On the port the anchors are H10 37/37 and `mutate_h8` 13/13 (status lines 761 and 777), and `mutate_h8` ran 13/13 (status line 757, commit `6442c6e`). They are true only of the old branch.
2. **Plan 4.1, line 225 ("copy them byte for byte; only `ck_run.py` needs a three-way merge").** This is partly contradicted:
   - `test_handoff.py` is no longer a byte copy, because pin 9 was added in `b531777`.
   - The port did no three-way merge; it used whole files from the code agent (status line 761, error 1).
   - `handoff.py` *is* byte-identical to the branch (status line 761). So on that point it is the spec's R2 row ("not a pure byte copy") that is wrong, which is an open point in status line 783, item (4).
3. **Plan 4.1, line 229 ("against a 600 s Bash limit").** This is stale. The Bash ceiling is now 2,100,000 ms (spec line 188; plan OD4 row, line 344). The "1200 s limits the whole test task, not each test" half is **not** contradicted: spec §8 OD4 (line 71) says the same.
4. **Plan 4.1, line 230 ("over 8,000,000 bytes is refused (no total byte budget)").** Both halves are contradicted.
   - The owner ruled 8 MiB = 8,388,608 in both the copy and the renderer (Q6b; spec §13 item 3, line 198; `R24_PINS.md` pin 4, `SF_MAX_BYTES` changed to 8,388,608).
   - R11 (spec line 172) adds a total capture budget, and exhausting it makes the whole file `complete: false`.
   - The 6,000,000-byte figure is the handoff's record of sheet answer Q2, not spec text.
5. **Plan 4.1, line 231 ("E4 tests creating a file") and Phase 4 L2, line 317.** These cover creation only. R24 and spec §7 step 4 require pre-creation, delete and rename, modify, and modification by a surviving process.
6. **Plan Phase 1 step 4 (line 273) and Phase 3 (line 295).** Both give only an owner-approved *static* test of the candidate file. R22 (spec line 183) and the landing gate (line 190) require a real build of the exact combined candidate before any root step, including a run with the configuration cache requested, showing O3 is not skipped. Status line 779 says a partial real run was done (`help` and a cache reuse; the build exits 1 because of the problems report) and that no static test exists. The G3 wording itself does not conflict with the spec.
7. **Plan Phase 4 as a whole (lines 296-320).** It lacks:
   - the two OD9 live runs (R20);
   - the post-rollback checks (R23);
   - the R24 L2 cases;
   - Q12 reopening and the `O3_SPEC.md` amendments at three places (spec line 143);
   - the two install-time checks the coordinator added (eager realization and the timeout convention; spec line 143, not ruled on);
   - the gate ordering (items 1-4 and R22 before the install).
8. **Plan Phase 5 step 0 (line 321) says `test_handoff` 51.** This is stale inside the plan. It was written in `44da594`, before pin 9 in `b531777`; the number is now 52.
9. **Plan "H12 done" (lines 323-329).** It omits landing-gate items 5 and 6: the Android/O3 run covering both the timeout and the worker death, and a verified rollback with J18 and the R3 diagnostics. Spec §12 line 190 says these must happen "before H12 is closed". The spec's own §7 step 5 "Done means" (line 57) has the same omission, so this is an inconsistency inside the spec as well as in the plan.
10. **Plan 4.1 line 232 (`main:` cases insulated from O1, "confirm by running").** This is not contradicted; it is effectively confirmed by the 209/209 run.
11. **Background.** Handoff item 39 (line 565) says plan "sections 4.3 and later are NOT updated" (plan hash then `05c44cd4…`). Since then only the archive step was added (`44da594`). This supports items 5 to 9 above.

### What I could not verify
- Current suite counts on HEAD. Running suites was not allowed, so every count above is a recorded number. The labels say which source each comes from.
- Whether the scratchpad `suitelogs/` runs used exactly the tree that was committed in `6442c6e`. The logs predate the commit and ran on an overlay.
- The GitHub Actions run (`gh` is not logged in here) and the state of the designer's round 2.
- That the 37/37 and 13/13 anchors still match after the later doc-only commits. Those commits did not touch code, but I did not run `check`.

**Most important correction:** `test_ck_structured_real.py` is not missing from the repo; it is on `origin/ci/structured-h12` (`78b9a1d`), and status doc line 757 makes the same slip. Close behind it: the plan table has no rows at all for the w1 and w2 suites, rather than marking them "new".

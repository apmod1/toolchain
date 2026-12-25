# Re-verifier agent (Opus, high effort): runbook v2 (2026-12-25)

Verdict: the five major findings of the first verification are fixed for the first install; two blockers (section 9 and the re-install path A-3) were brought back by the correction round; 13 should-fix items; v2 is safe to give to the owner only after the listed corrections, which the drafter applies as v3.

Provenance: extracted by script from the agent's own transcript; harness boilerplate removed; MODEL OUTPUT, not an owner ruling.

## 1. The task (verbatim)

You are an independent, READ-ONLY re-verifier (high effort). Do NOT edit, create (outside your reply), delete, commit, push, or run any test suite, Gradle, sudo or install. Allowed: Read, grep, ls, stat, cmp, sha256sum, wc, df, `git -C ~/toolchain log/show/diff/ls-tree`, `bash -n` on copied snippets, python3 -I read-only one-liners. Cap yourself at about 50 tool calls. Plain precise prose, no profanity. Label verdicts TRUE / FALSE / PARTLY / UNSUPPORTED / UNSAFE / CANNOT CHECK with evidence. Do not take any value, path, flag, count or quote on faith.

CONTEXT. `/home/vboxuser/ck-h12/RUNBOOK_DRAFT.v1.md` (658 lines) was a draft landing runbook for H12 (the owner runs the root steps; nothing is installed by the coordinator). An Opus verifier checked it and found it must not be run as written; its full report is `/home/vboxuser/toolchain/sep/docs/h12/advisor/RUNBOOK_VERIFICATION_2026-12-25.md` (read it: section (B) missing/misordered requirements, (C) unsafe commands with fixes, (D) answers, (E) 30 numbered corrections). A drafter then produced `/home/vboxuser/ck-h12/RUNBOOK_DRAFT_v2.md` (854 lines), plus `RUNBOOK_v1_to_v2.diff` and `RUNBOOK_v2_CHANGELOG.md` in the same folder. Your job is to verify v2, focusing on what CHANGED, and to catch anything the correction round broke or newly introduced.

CHECK, with evidence:
1. THE FIVE MAJOR FINDINGS are really fixed in v2: (i) the `out/app` hidden-test-output cleanup now sits at the END of section 5 (steps V-7b and C-0 to C-5 per the drafter) BEFORE any `ck_run.sh` in sections 6 and 7, with the evidence copies first, `cd /tmp` as its own line, and the rule 'no ck_run.sh until the cleanup' stated once at the top of section 5 (read `~/ck-o3-iso/phaseC/PHASE_C_INSTALL.md` lines about 70 to 130 and 300 to 330 yourself to confirm the cleanup commands are copied correctly, including which folders are deleted and with which owner); (ii) V-5's evidence (count.py listing, diff against probe3.tests, message count, copy of results/o3-full) is taken BEFORE V-6 and again before the cleanup, because `copy_results` deletes `results/o3-full` before each copy (`sep/runner/handoff.py` lines about 50 to 51) and the wrapper deletes `out/app/test-results` before each test run (`sep/ckrunner/ck-run-gradle` line 46); (iii) the `.pre-h12` backup cannot be overwritten (the B-0 precheck exists and is correct) and the candidate's sha256 is checked just before and after the install (I-0, I-1b); (iv) the rollback line is the single `git -C ~/toolchain show f6b6279:redirect-build.init.gradle > ~/toolchain/redirect-build.init.gradle` with a sha256 check (verify f6b6279 is the last commit that changed that file: `git -C ~/toolchain log --oneline -- redirect-build.init.gradle`, and that the blob hashes to the same sha256 as `/media/temp_storage/strongbox-build/redirect-build.init.gradle`, starting 2f785639); (v) the `com/example/agent` workspace folder is created (`mkdir`) before the first `cp` and removed (`rmdir`) after the last removal, and `~/agent-ws/ck-test/app/src/test/java/com/example/agent` is really the right path (check `/home/vboxuser/toolchain/sep/roles.json` `new_file_roots` and the workspace layout).
2. EVERY NEW OR CHANGED COMMAND: list each command line that is in v2 but not in v1 (use the diff). For each: is it correct, is its path real (use ls/stat), is it one command per line, is its `sudo` target exact, does it have an expected output and a Stop condition, and is its tag ([OWNER, root], [OWNER], [COORDINATOR, read-only]) right (anything with sudo must be [OWNER, root])? Pay special attention to the drafter's own additions that no source has: the R-6 check `ls .../results/o3-full/ck-failures.json` expecting 'No such file or directory'; the R-8 proposal to reuse H12LiveProbeTest as the failing test; `mkdir -m 700 ~/ck-h12/live`; the split V-5c lines; the `count.py` invocations (read `~/ck-o3-iso/phaseC/exp/count.py` to confirm its usage and what it prints); the three commands of the V-5h evidence step; the R-6 and R-8 and O-C1 commands. Mark any that could damage the live runner, delete evidence without a prior copy, or restore the wrong file.
3. ORDER AND GATES: the landing-gate order must match `/home/vboxuser/toolchain/sep/docs/h12/H12_SPEC.md` line about 190 exactly (items 1 to 4 and R22 before the install, 5 and 6 after, before closure). Check the LG-1 to LG-13 rename is complete (grep for any leftover bare `G1` to `G13` that refers to the old runbook gates; the plan's own G0 to G5 names may legitimately remain in quotes), cross references resolve (every step id mentioned exists; every 'section N' reference is right after the move), and the six owner-approval boundaries exist and are repeated where claimed.
4. ANY NEW PROBLEM: contradictions between sections, a step that now depends on a step that comes later, a Stop condition that leaves the runner half-installed without a rollback pointer, text that says a thing is verified when v2 itself marks it UNKNOWN, wrong counts in the sources-and-gaps tables (the UNKNOWN list in 11.2 versus how many UNKNOWN items the body cites; the changelog's claim '29 of E1 to E30 applied, E28 partly, B1 to B13 all applied, C1 to C16 14 applied and 2 no change': verify each against the diff, listing any correction that is claimed as applied but is not in the diff).
5. THE DRAFTER'S DISAGREEMENT: it kept the quote 'Row 12 leave as is' (found at `H11_DECISIONS.md` decision 52 and `REVIEW_AND_STATUS.md` line about 674 and in the handoff item 37), against the first verifier. Verify the quote text, who said it and when.
6. SECTION 12 (owner rulings needed): is it complete against the verifier's list (R22 observable; the three throwaway tests need a sheet; R24 case (e); the reading of gate item 5 and R23 'J18 in both directions'; J18 throw path; mode of live/; row 12 provenance; the wrapper rm -rf of out/app/test-results; the spec 'Done means' inconsistency)? Anything else that a reasonable owner would need to rule before approving? Does v2 anywhere decide one of these itself?
7. Owner standing rules: Q12 is never changed or closed by the coordinator; nothing is installed by the coordinator; hidden-test output stays in `~/ck-h12/live/` outside git; deletions are announced and preceded by a copy; no push without the owner's word.

OUTPUT: numbered findings by check (1 to 7), each blocker / should-fix / nit with evidence; a table of the new or changed commands with verdicts; the exact corrections (old text, new text) for every blocker and should-fix; and a final line: 'v2 is safe to give to the owner for review after the listed corrections' or 'v2 needs more rework: <sections>'.

## 2. The agent's final report (verbatim)

I re-verified `/home/vboxuser/ck-h12/RUNBOOK_DRAFT_v2.md` read-only, in about 30 tool calls. I edited, ran and installed nothing.

`RUNBOOK_v1_to_v2.diff` is the `diff -u` of v1 against v2 (checked: identical from line 3 on). The v1 sha256 `080845bf…0ddf5` is TRUE.

**Verdict: the five major findings are fixed for the first install. The correction round brought two blockers back in the rollback and re-install paths (section 9 and A-3).** Both have local fixes, given below.

## 1. The five major findings

**(i) `out/app` cleanup before any `ck_run.sh`: TRUE for section 5, FALSE for section 9 (blocker 1).**
- V-7b, then C-0 to C-5, sit at the end of section 5, before boundary 2 and L2-3 (v2 lines 421 to 467).
- The evidence copies come first (V-7b), and `cd /tmp` is its own line (C-0).
- C-1 to C-4 match the source: `PHASE_C_INSTALL.md` lines 287 to 290 (5f) and 431 to 436.
  - `out/app` and `o3-full` are deleted as `sudo -u ckrunner`; the latter with `-user ckrunner`.
  - `ck-run/o3-full`, `results/o3-full` and `build-o3-full.log` are removed by the owner with `rm -rf`.
- The rule is stated at the top of section 5 (line 203). It is restated, harmlessly, at V-5a, in section 4 and in R-6.
- **Blocker 1:** R-6 repeats the rule ("no `ck_run.sh` until the cleanup C-0 to C-4 has been repeated after these runs"). No cleanup step follows R-6b, and R-8 then runs L2-3, which is a `ck_run.sh` run. R-12 puts the cleanup after R-8.
- Should-fix S1: A-2 says "repeat C-0 to C-4". `ck-run/o3-full` is already gone (section 5 C-3), so C-2's `find` prints "No such file or directory", which is that step's own Stop.

**(ii) V-5 evidence before V-6 and before the cleanup: TRUE for the first install.**
- The order is V-5h (count, diff, message count), then the V-5i copies, then V-6, then the V-6 counts, then the V-7b copies, then the cleanup.
- The reasons are verified:
  - `handoff.py` lines 50 and 51 remove `dst` before the copy.
  - `ck-run-gradle` line 46 is `rm -rf -- "$BUILD/out/app/test-results"`.
  - `count.py` globs the live `out/app/.../TEST-*.xml`.
- **Blocker 2, FALSE for the rollback and re-install paths:**
  - R-6a repeats V-5g with "same commands". V-5g writes `tee ~/ck-h12/live/probe-h12.log`, so the install's probe log is overwritten. R-6a renames the copies and the `.tests` file but not this log.
  - A-3's re-install repeats section 5 with every file name unchanged. That overwrites `probe-h12.log/.tests`, `e10-h12.log/.tests` and `build-probe/e10.log`.
  - `cp -r … ~/ck-h12/live/results-probe` into an existing folder nests a copy at `results-probe/o3-full`.
  - This breaks the owner rule that a copy comes before any deletion.

**(iii) `.pre-h12` cannot be overwritten; candidate hash checked: TRUE.**
- B-0 `ls -l …pre-h12` with Expect "No such file or directory" is correct. The backup folder is `root:root 755`, so the owner can read it, and the file is absent today.
- I-0 checks the candidate (`ba81e339…`, TRUE today) and I-1b checks the installed file.
- Wording nit: A-3's "sections 4 and 5, with B-1 skipped" should say section 3 is not repeated at all, since B-0 would Stop on the existing backup.

**(iv) Rollback line: TRUE.**
- `git log --oneline -- redirect-build.init.gradle` and the same with `--all` both list `f6b6279` first.
- `git show f6b6279:redirect-build.init.gradle | sha256sum` gives `2f7856391ebe…90f1`. That equals the installed file, the toolchain copy and `drafts/base-…`.
- A failed `git show` would truncate the file, but the `sha256sum` that follows catches it.

**(v) Workspace folder: TRUE.**
- `roles.json` lines 73 and 74 give `new_file_roots` = `/home/vboxuser/agent-ws/ck-test/app/src/test/java/com/example/agent`.
- The parent `…/com/example` exists (`775`, the owner's user) and `agent/` does not, so `mkdir` without `-p` is right.
- L2-2a comes before L2-2b, and the 7.2 `cp` comes after it. The `rmdir` is in O-C1 and has a "Directory not empty" Stop.
- Gaps (S6):
  - Run A's placement is prose only ("copy line as L2-2b with this file name").
  - The 7.2 `cp` of ExitProbeTest has no id, tag, Expect or Stop. This was inherited from v1 line 417.

## 2. Command table (v2 code lines not in v1; the C-lines moved from v1's A-2 are included)

| v2 line | Command (short) | Verdict |
|---|---|---|
| 108 | `mkdir -m 700 ~/ck-h12/live` [OWNER] | PARTLY. `live/` is absent today. If it already exists, "File exists" passes without checking the mode (S13). |
| 126 | `ls -l …/backup/…pre-h12` [OWNER] | TRUE. Correct; read-only. |
| 172 | `sha256sum ~/ck-h12/drafts/redirect-build.init.gradle` [OWNER] | TRUE (`ba81e339…`) |
| 264 | `sha256sum ~/ck-o3-iso/phaseC/ReachProbeTest.kt` | TRUE (`d4983209…66a6`, matches `PHASE_C` line 111) |
| 294, 298 | split `sudo -u ckrunner mkdir -p …/out/app/reports` and `sh -c "echo canary > …"` | TRUE. `out/app` is `ckrunner 755`; correctly under the [OWNER, root] tag of V-5c. |
| 338 | `python3 -I …/count.py ~/ck-h12/live/probe-h12.tests` | TRUE usage (`count.py <listing file>`). It writes the listing and prints the totals and the failed rows. The printed counts are not saved, so the coordinator cannot read them from a file (S8). |
| 344 | `diff …/probe3.tests ~/ck-h12/live/probe-h12.tests` | TRUE (`probe3.tests` exists; `probe3.counts` is 517/517/6/0) |
| 350 | `grep -c 'message=' …/TEST-com.example.agent.ReachProbeTest.xml` | TRUE (`PHASE_C` line 275). It reads the live file before V-6 deletes it. |
| 358, 362 | `cp -r results/o3-full …/results-probe`; `cp build-o3-full.log …` | TRUE the first time (`sb_build.sh` lines 17 and 27 give these paths). UNSAFE on a rerun (blocker 2). Wrongly sit under a [COORDINATOR, read-only] tag (S6). |
| 408, 414 | `count.py` and `diff` for E10 | TRUE (`e10.tests` exists) |
| 424, 428 | V-7b copies | TRUE; they come before C-3 |
| 438 | `cd /tmp` (C-0) | TRUE |
| 444, 450, 456, 462 | C-1 to C-4 | TRUE in section 5; owners match the source. Repeated in A-2: C-2 errors (S1). |
| 491 | `mkdir ~/agent-ws/.../com/example/agent` | TRUE |
| 583, 587 | `rm …/H12HangProbeTest.kt`, `rm …/ExitProbeTest.kt` | PARTLY. The paths are right, but both sit under "After each run": after Run A, the second `rm` fails (S6). |
| 603 | `rmdir …/agent` | TRUE |
| 641, 645 | `git show f6b6279:… >` plus `sha256sum` | TRUE |
| 685, 689 | `until W=$(pgrep …)…`; `grep NoNewPrivs /proc/$W/status` | TRUE copies of `PHASE_C` lines 173 and 174. They must run in a THIRD terminal and in the same shell, because the second terminal holds the V-5d listener during R-6a (S2). |
| 695 | `ls …/results/o3-full/ck-failures.json`, Expect "No such file" | PARTLY / weak. It also passes when the folder is missing (after a cleanup) or when `copy_results` rejected the JSON. There is no positive control, and it is not placed relative to R-6a or R-6b (S3). |

No new command restores the wrong file, and every `sudo` target is exact. One exception on tags: O-A1 and O-B1 are tagged [OWNER] but their Stop text contains `sudo -u ckrunner … --reap` (new in v2). R-6, R-7 and R-8 carry no tag.

## 3. Order and gates
- **Spec order: TRUE.** Spec line 190: items (1) to (4) and R22 come before the install (LG-4 to LG-8 in section 1); items (5) and (6) come after, with the rollback ready (sections 8 and 9).
- **LG rename: complete.** The only bare G-names left are the plan's own: lines 6, 23, 27, 29 and D-14. Nit: D-14 mentions a quoted "G4" that no longer appears anywhere.
- **The six boundaries exist and are repeated** at lines 119, 473, 530, 626 and 722 (5 and 6). Cross references resolve: section 12 (a) to (i), 11.2 and 11.3, F-1, F-4, A-2, 7.3, P-6.
- **Missing boundary (S4):** the re-install after the drill is a root install with no approval boundary, because boundary 1 sits in section 3 and section 3 is skipped.
- **Dependency on a later step (S9):** P-10 in section 2 requires "the backup of section 3 exists and is verified (B-2 to B-4)".

## 4. New problems
- **Section 4 Stop path never lifts the `ck_run.sh` ban (S5).** It sends the owner only to R-1 to R-5. A Stop after V-5g leaves hidden-test output in `out/app`, the canaries in place and the listener running. There is no cleanup pointer and no point where `ck_run.sh` is allowed again.
- **R-6a repeats V-5i (S3).** V-5i says an absent `ck-failures.json` is "a finding … stop". After the rollback, absence is the expected result, so the rule must be inverted for R-6a.
- **R-8 Expect "nothing in the agent-visible report changes" (S10).** That phrase is R3's (spec line 164) and is about the copy outcome. After the rollback the forged nested cause WILL show its fake text, the text path, as in the L2-4 offline control.
- **P-7 still says "seven builds" (S7).** R-8 adds an eighth, and the re-install adds two more.
- **11.2 lists U-12 and U-16 as "Resolved" (S12),** while section 12 (d) and (f) still ask the owner about them. U-22 is never cited in the body (nit).
- **V-5g note (nit).**
  - The normal `rm: cannot remove …/tmp/worker/resource-loader…` lines come from `sb_build.sh` lines 11 and 26 (the owner's `rm -rf $M/tmp`; 470 of them in `probe3.log`), not from the wrapper (lines 45 to 58).
  - The wrapper's `refused:` goes to `build-o3-full.log`, not the terminal. The `exit=` Stop still catches it.
- **Other nits.**
  - Line 11 says "sections 3 and 4 before the root install", but section 4 is the install.
  - V-5k's `cd /tmp` is not its own line.
  - L2-3's text says the plan runs it in the background, but the command runs in the foreground.
  - The L2 and R-1 Stops do not say to remove the throwaway file or where the recovery copies are.
- **Changelog: TRUE overall.** All of E1 to E27, E29 and E30 are in v2. E28 is partly applied, as declared. B1 to B13 are present. C: 14 applied, plus C10 and C16 with no change. C12 is PARTLY: R-8 names steps by reference, not explicit lines. No correction is claimed as applied but missing. E13's "A-2 kept as a repeat" is what causes S1.

## 5. "Row 12 leave as is": the drafter is right; the first verifier was FALSE
- **The quote exists in three places:**
  - `H11_DECISIONS.md` line 167, decision 52: "Owner, 2026-12-18, on the final wording: "J18 amendment approved. Row 12 leave as is.""
  - `REVIEW_AND_STATUS.md` line 674.
  - The handoff, line 595 (the item that line 621 calls item 37).
- **Provenance:** it entered git in commit `c1fedcd` on 2026-12-18. It is the coordinator's record of the owner's words, not a raw transcript.
- **Scope (nit):** it approved the decision-52 wording and left row 12 unchanged. It is not a ruling on Q12 after H12, and F-1 should not read as one. Section 12 (g)(1) can state that it is verified rather than ask the owner to confirm it.

## 6. Section 12
- **All nine requested items are present:** (a) to (i).
- **Missing items an owner needs (S11):**
  - the five port-check points: LG-12 points to section 12, but section 12 lacks them;
  - the `REVIEW_AND_STATUS.md` line 805 rulings behind LG-9: the format of `examined_by`, whether a `missing` mutant may ever leave the bar, owner or agent examination, the stale OD7 row;
  - approval of the LG-3 test text;
  - the LG-10 order;
  - whether the LG-11 checks are required;
  - the U-5 render script;
  - the landing-tree commit (P-9);
  - the log location for the LG-5 run;
  - the R-8 failing-test choice;
  - whether L2 and OD9 are rerun after a re-install.
- **v2 decides two things itself (both new in v2):**
  - D-2 and section 6 make the spec's own target (line 56, the parent `out/app/test-results`) "optional".
  - V-7 replaces plan line 312's offline render with "reading the six records against the XML".
- Inherited from v1: F-1's "What the coordinator may write without asking". Recommend the owner confirms this.

## 7. Owner standing rules
- **Q12: TRUE.** F-1, V-8 and R-11 never close or reword it.
- **Nothing installed by the coordinator: TRUE.** Every `sudo` is an owner step.
- **Hidden-test output stays in `live/`: TRUE.** `count.py` prints only the six hygiene failures to the terminal.
- **Push: TRUE.** Boundary 6, F-2 and F-4.
- **Deletions preceded by a copy: PARTLY.** Blocker 2 overwrites evidence with no copy.

## Corrections (old text → new text)
1. **Blocker 1.**
   - After the R-6b bullet, insert: "- **R-6c [OWNER, root]** After the listener-gone checks below and before R-7/R-8: the evidence copies, then the cleanup C-0 to C-4 (`ck-run/o3-full` exists again here, so all four apply), then C-5 with the rollback file names. No `ck_run.sh` (R-8) before R-6c."
   - In R-12, old: "removed as in O-C1 and C-0 to C-4" → new: "removed as in O-C1 and R-6c".
2. **Blocker 2.**
   - R-6a, old: "V-5f and V-5g (same commands), with the evidence copies named" → new: "V-5f and V-5g (same commands, except that V-5g writes `~/ck-h12/live/rollback-probe.log`, not `probe-h12.log`), with the evidence copies named".
   - A-3, old: "After the drill, the install is repeated (sections 4 and 5, with B-1 skipped):" → new: "After the drill, and only after approval boundary 4b, the install is repeated (sections 4 and 5; section 3 is NOT repeated: B-0 would Stop on the existing `.pre-h12`, and B-1 never runs again). Every file written in section 5 gets the suffix `-reinstall` (for example `probe-h12-reinstall.log`, `results-probe-reinstall`), so no first-install evidence is overwritten and no `cp -r` lands inside an existing folder:".
   - Section 1 list, after item 4, add: "4b. before the re-install after a drill (sections 4 and 5 again);".
3. **S1.** Old: "**A-2 [OWNER, root] Repeat the cleanup** C-0 to C-4 of section 5" → new: "**A-2 [OWNER, root] Repeat the cleanup** C-0, C-1 and C-4 of section 5 (not C-2 and C-3: `ck-run/o3-full` was removed at C-3, and `find` on the missing folder prints an error, which is a Stop)".
4. **S2.** Old: "during R-6a, in the second terminal while the build runs" → new: "during R-6a, in a THIRD terminal (the second still holds the V-5d listener) while the build runs; both lines below in that same shell (the second uses `$W`)".
5. **S3.** Old: "The listener is gone:" + the `ls …/results/o3-full/ck-failures.json` block + "Expect: `No such file or directory`. Stop: the file is there." → new: "The listener is gone. For R-6a, V-5i's rule is inverted: an absent `ck-failures.json` is expected. Right after R-6a's V-5h, before its copies: `ls /media/temp_storage/strongbox-build/out/app/test-results/testDebugUnitTest/ck-failures.json` (Expect `No such file or directory`); then `grep -c 'handoff: rejected' ~/ck-h12/live/rollback-probe.log` (Expect `0`); after the copies, `ls ~/ck-h12/live/results-rollback-probe` (Expect `TEST-*.xml` files and no `ck-failures.json`). Stop: the JSON in either place, a `handoff: rejected` line, or no XML (an empty or missing folder proves nothing)."
6. **S5.** Old: "On any Stop from I-1 to the end of section 5: run no build; the rollback R-1 to R-5 is done on the owner's word." → new: "On any Stop from I-1 to the end of section 5: run no build and no `ck_run.sh`. On the owner's word: V-5j (stop the listener, reap), V-5k (canaries), the evidence copies of the last run (V-5i or V-7b), the cleanup C-0 to C-5 (C-2 and C-3 only if `ck-run/o3-full` exists), then the rollback R-1 to R-5. `ck_run.sh` stays forbidden until the owner says otherwise."
7. **S6, tags and placement.**
   - "**V-5i [COORDINATOR, read-only] The listener's file, and the evidence copies.**" → split; the two `cp` lines become "**V-5i2 [OWNER]** Evidence copies (V-6 would delete them)."
   - 7.1, old: "placed by the owner (copy line as L2-2b with this file name); removed afterwards." → new: "placed by the owner with O-A0; removed in O-C1a." Add: "**O-A0 [OWNER]** `cp ~/ck-h12/live/H12HangProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12HangProbeTest.kt`. Expect: no output. Stop: any error."
   - Give the 7.2 `cp` the id "**O-B0 [OWNER]**" with "Expect: no output. Stop: any error."
   - Split O-C1 into "**O-C1a [OWNER, root]** after Run A: the hang-file `rm`, `cd /tmp`, reap, `pgrep` = 0" and "**O-C1b [OWNER, root]** after Run B: the ExitProbeTest `rm`, reap, `pgrep` = 0, `rmdir`".
   - Retag O-A1 and O-B1 as "[OWNER; Stop path OWNER, root]", R-6 as "[OWNER, root]", and R-8 as "[OWNER] / [COORDINATOR, read-only]".
8. **S7.** Old: "Repeat the `df` before each of the seven builds (V-5g, V-6, L2-3, O-A1, O-B1, and the two R-6 runs)." → new: "Repeat the `df` before every build (V-5g, V-6, L2-3, O-A1, O-B1, R-6a, R-6b, R-8, and V-5g and V-6 again on a re-install)."
9. **S8.** Old: `python3 -I ~/ck-o3-iso/phaseC/exp/count.py ~/ck-h12/live/probe-h12.tests` → new: `python3 -I ~/ck-o3-iso/phaseC/exp/count.py ~/ck-h12/live/probe-h12.tests | tee ~/ck-h12/live/probe-h12.counts` (the `PHASE_C` form). Do the same in V-6 with `e10-h12.counts`, and add both files to the C-5 list.
10. **S9.** Move P-10 out of section 2. Old: "**P-10 [OWNER] Before the install: the rollback must be ready.**" → new, at the start of section 4: "**I-pre [OWNER] (after B-4, before I-0) The rollback is ready.**"
11. **S10.** In R-8, old: "nothing in the agent-visible report changes." → new: "the report takes the text path for every failure (the forged nested cause shows its fake text, as in the L2-4 offline control); R3's 'Nothing in the agent-visible report changes' is about the copy outcome kept in `record.json`."
12. **S11, section 12 additions.**
    - (j) the five port-check points (REVIEW line 801);
    - (k) the REVIEW line 805 rulings behind LG-9;
    - (l) the approval of the LG-3 text;
    - (m) the U-5 render script, and whether V-7's manual reading may stand in for plan line 312;
    - (n) D-2;
    - (o) the LG-10 order and whether the LG-11 checks are required;
    - (p) the landing-tree commit (P-9) and the LG-5 log location;
    - (q) the R-8 test choice, and whether L2 and OD9 are rerun after a re-install.
    - In section 6, old: "test the subfolder; the parent is optional (section 11.3, D-2)." → new: "test the subfolder (plan line 317) and the parent (spec line 56); dropping either is an owner ruling (section 12 (n))."
    - In V-7, old: "Until then this step is done by reading the six records against the XML." → new: "Until a script is approved, reading the six records against the XML is this runbook's proposal, not the plan's check (section 12 (m))."
13. **S12.** In 11.2, move "U-12 (…)" and "U-16 (…)" out of "Resolved since v1" into a new line: "Moved to section 12, still open: U-12 (12 (d)), U-16 (12 (f))."
14. **S13.** After P-8's `mkdir`, add `stat -c '%U:%G %a' ~/ck-h12/live`, Expect the owner's user and `700`, Stop anything else.
15. **Section 12 (g)(1).** Old: "but the verifier did not find it by grep; the owner confirms it." → new: "verified at three places (also handoff line 595) and in commit `c1fedcd` of 2026-12-18; it approved decision 52's wording and is not a ruling on Q12 after H12."

v2 is safe to give to the owner for review after the listed corrections.

# Verifier agent (Opus, high effort, short pass): runbook v3 (2026-12-25)

Verdict: v3 needs corrections C1 to C9 (two blockers: a second pass through the rollback section and the re-install path overwrite or read first-install evidence; SC can delete uncopied evidence on the rc 124, RUNNER REFUSED and L2 paths). The drafter applies them as v4.

Provenance: extracted by script from the agent's own transcript; harness boilerplate removed; MODEL OUTPUT, not an owner ruling.

## 1. The task (verbatim)

You are an independent, READ-ONLY verifier (high effort), doing a SHORT focused pass. Do NOT edit, create (outside your reply), delete, commit, push, or run any suite, Gradle, sudo or install. Allowed: Read, grep, ls, stat, cmp, sha256sum, wc, `git -C ~/toolchain log/show`, python3 -I read-only one-liners. Cap yourself at about 30 tool calls. Plain precise prose, no profanity. Label verdicts TRUE / FALSE / PARTLY / UNSUPPORTED / UNSAFE / CANNOT CHECK with evidence. Do not take any value, path, flag or quote on faith.

OBJECT: `/home/vboxuser/ck-h12/RUNBOOK_DRAFT_v3.md` (938 lines), a DRAFT landing runbook for H12 that the OWNER will run (root steps by the owner with sudo; nothing is installed by the coordinator). It is version 3. Your pass covers ONLY what changed since the frozen v2: the diff is `/home/vboxuser/ck-h12/RUNBOOK_v2_to_v3.diff` (412 lines; v2 is `/home/vboxuser/ck-h12/RUNBOOK_DRAFT.v2.frozen.md`), the changelog is `/home/vboxuser/ck-h12/RUNBOOK_v3_CHANGELOG.md`. The previous verifier's reports (read the second one first, its last section lists the 15 corrections this round applied): `/home/vboxuser/toolchain/sep/docs/h12/advisor/RUNBOOK_VERIFICATION_2026-12-25.md` and `.../RUNBOOK_REVERIFICATION_v2_2026-12-25.md`. Source for the live commands: `/home/vboxuser/ck-o3-iso/phaseC/PHASE_C_INSTALL.md`, `/home/vboxuser/toolchain/sep/runner/ck_run.py`, `/home/vboxuser/toolchain/sep/runner/handoff.py`, `/home/vboxuser/toolchain/sep/ckrunner/ck-run-gradle`, `/home/vboxuser/toolchain/sb_build.sh`, `/home/vboxuser/toolchain/sep/docs/h12/H12_SPEC.md`.

CHECK:
1. The two BLOCKERS of the last round are really fixed: (a) after R-6b there is a cleanup step R-6c with the evidence copies first and the cleanup commands matching section 5's C-0 to C-4/C-5; no `ck_run.sh` (R-8) runs before it; (b) the rollback evidence files are named `rollback-probe.*`, and the re-install path (A-3, section 5 again) writes every file with the `-reinstall` suffix, so no first-install file is overwritten and no `cp -r` lands inside an existing folder. Walk the WHOLE runbook in order and list every build or `ck_run.sh` run, and for each say what evidence it deletes, whether the evidence was copied before, and whether a cleanup precedes the next run.
2. The new step SC (short cleanup after each `ck_run.sh` run in sections 6, 7 and 9): defined as C-0, C-1 and C-4 only. Check against `PHASE_C_INSTALL.md` and `ck_run.py`/`handoff.py` that this is enough (what does a `ck_run.sh` run leave behind in `out/app`, the scratch folder under `ck-run/`, `results/`, and the run folder `~/toolchain/sep/runs/<id>/`? does `ck_run.sh` itself clean its scratch tree?), and that the evidence it relies on (the run folder under `~/toolchain/sep/runs/` with `results/` and `record.json`) really is written there by the code (cite `ck_run.py` lines). If SC can delete evidence that was not copied, mark UNSAFE.
3. Every command that is NEW in v3 (take them from the diff): correct, real path, one command per line, exact sudo target, right tag ([OWNER, root] for anything with sudo), expected output and a Stop condition. Special attention: the three R-6a listener-gone checks; the `stat -c '%U:%G %a' ~/ck-h12/live`; the `| tee …` forms (a `tee` hides the exit status: is the Stop read from the `exit=` line?); O-A0/O-B0 placement `cp` lines (the hang-test file `H12HangProbeTest.kt` still does not exist: is that stated as a precondition with a Stop?); the I-pre step moved into section 4; the re-install boundary 4b.
4. Cross-reference integrity after the changes: every step id cited exists once; section references; the LG-1 to LG-13 list; the numbers quoted in section 0 (v2 sha256, line counts), in the 11.1 step table and in 11.2 (15 UNKNOWN items, U-26 new): do the table rows cover every step id in the body (list any step with no row)? Any 'seven builds' style count still stale?
5. Section 12 (a) to (q): verify the quotes of the new items (j) to (q) against the files they cite; check nothing in the body decides one of these rulings itself.
6. Anything that could leave the runner half-installed without a stop path, delete evidence without a copy, restore the wrong file (never `/opt/ck-testjvm/backup/redirect-build.init.gradle` or `redirect-build.init.gradle.2026-12-17`), run before a gate/approval boundary, or change/close Q12.

OUTPUT: numbered findings by check, each blocker / should-fix / nit with evidence; the table from check 1 (each build run: evidence deleted, copied before, cleanup before next); the exact corrections (old text, new text) for every blocker and should-fix; and a final line: 'v3 is safe to give to the owner for review' or 'v3 needs: <list>'.

## 2. The agent's final report (verbatim)

Verification of `/home/vboxuser/ck-h12/RUNBOOK_DRAFT_v3.md` (938 lines; sha256 6104cfef...0b730), limited to what changed since v2. The pass was read-only: 19 tool calls, nothing edited, run or installed.

## Check 1. Do the two blockers of last round hold?

**(a) R-6c: TRUE.**
- R-6c (line 763) follows R-6a and R-6b.
- It requires the four rollback copies first, then C-0 to C-4, then C-5 with the rollback names.
- The only `ck_run.sh` in section 9 is R-8, which starts "After R-6c" (line 767).
- `ck-run/o3-full` really is recreated by V-5b inside R-6a, so C-2 and C-3 apply.

**(b) Rollback names and `-reinstall`: PARTLY.**
- The `rollback-probe.*`, `results-rollback-probe`, `e10-rollback.*` and `results-rollback-e10` names are TRUE (lines 730 and 731).
- A-3 (line 671) states the `-reinstall` rule, but only in prose and only for files that are *written*. See findings 1.2 and 1.3.

**Table of every build and `ck_run.sh` run, in runbook order**

| # | Run | What it deletes | Copied before? | Cleanup before the next run? |
|---|---|---|---|---|
| 1 | V-5g (`sb_build.sh` on o3-full) | `out/app/test-results` (`ck-run-gradle` line 46); `build-o3-full.log` (`sb_build.sh` line 17, `rm -f "$log"`); `results/o3-full` (`handoff.py` copy_results); `$M/tmp`. None of it is runbook evidence. | n/a | n/a. V-6 reuses the tree. |
| 2 | V-6 (`sb_build.sh` on o3-full) | The V-5g XML in `out/app`, `results/o3-full` and `build-o3-full.log` | Yes: V-5h `.tests`/`.counts`, and V-5i2 `results-probe` and `build-probe.log` | Yes: V-7b copies, then C-0 to C-5 |
| 3 | L2-3 (`ck_run.sh`, scratch tree `ck-run/ckrun-test-*`) | `out/app/test-results` (line 46). `ck_run.py`'s finally block (lines 928 to 935) deletes `$M/results/<scratch>`, `build-` and `compile-<scratch>.log`, and the scratch tree. | Run folder (`runs/<id>/results`, line 152; `record.json`, lines 921 to 923) and `l2-report.txt`. NOT copied: anything in `out/app` that copy_results does not take (findings 2.1 and 2.2). | L2-6 (SC) |
| 4 | O-A1 (`ck_run.sh`, hang) | Same as 3 | Same as 3. On rc 124, no results reach the run folder (line 881). | O-A3 (O-C1a, then SC) |
| 5 | O-B1 (`ck_run.sh`, exit) | Same as 3 | Same as 3 | O-C1b, then SC; A-2 repeats SC |
| 6 | R-6a (`sb_build.sh` on o3-full) | Nothing of earlier evidence: `out/app` was cleared at A-2; `results/o3-full` and the log were removed at C-3 | n/a | n/a. R-6b reuses the tree. |
| 7 | R-6b (`sb_build.sh`) | The R-6a XML, `results/o3-full` and the log | Yes: `rollback-probe.*`, `results-rollback-probe`, `build-rollback-probe.log` | Yes: R-6c |
| 8 | R-8 (`ck_run.sh`) | As 3 | As 3, with log `rollback-report.txt` | SC (via L2-6) |
| 9 | Re-install V-5g | Nothing (R-8's SC and R-6c ran) | n/a | n/a |
| 10 | Re-install V-6 | As 2 | Only if the owner renames by hand (findings 1.2 and 1.3) | V-7b, then C-0 to C-5 |
| 11 | A rollback chosen at A-4 after a re-install: R-6a, R-6b, R-8 again | Overwrites the drill's evidence | NO (finding 1.1) | R-6c |

**1.1 BLOCKER. A second pass through section 9 repeats last round's blocker 2.**
- A-4 (line 673) offers "rollback without re-install (section 9...)" after the drill and the re-install.
- R-6a and R-6b would then run again with the same names. `tee` overwrites `rollback-probe.log` and `e10-rollback.log`. `count.py` line 10 opens its listing with `"w"`. `cp -r results/o3-full ~/ck-h12/live/results-rollback-probe` would land INSIDE the existing folder.
- R-8's `> ~/ck-h12/live/rollback-report.txt` also overwrites.

**1.2 BLOCKER (re-install). The suffix rule covers only files that are written.**
- A-3 says "Every file written in section 5 gets the suffix"; V-5i2 says the same.
- V-5h's `diff ~/ck-o3-iso/phaseC/probe3.tests ~/ck-h12/live/probe-h12.tests` (line 353) and V-6's `diff ... e10-h12.tests` (line 431) READ the unsuffixed files. If they are left unchanged on a re-install, they compare the first install's listing and pass falsely. That is the re-install's J18 probe evidence.
- C-5 has no `-reinstall` list.

**1.3 Should-fix. The suffix rule is prose with two examples.**
- On a re-install, about 12 command lines need hand edits. R-6a, by contrast, names its files.
- `tee` and `count.py` overwrite silently. A missed edit loses first-install evidence with no error.

## Check 2. Is SC (C-0, C-1, C-4) enough?

**What a `ck_run.sh` run leaves behind.** `ck_run.sh` is only `exec python3 -I .../ck_run.py "$@"` (line 2).
- `ck_run.py` cleans up after itself in its finally block. It removes `$M/compile-<name>.log` and `$M/build-<name>.log` (lines 930 to 932), `$M/results/<name>` (line 933) and the scratch tree (line 934). On failure, `report_leftover` prints "RUNNER warning: could not delete the scratch tree" (line 159). It also removes `base_tmp` and the `ckguard_` folder (lines 926 and 927).
- `sb_build.sh` line 26 removes `$M/tmp`.
- On the disk today, `ck-run/` and `results/` hold only `h12-base`, so earlier runs left no `ckrun-*` behind.
- What remains is `out/app` (C-1) and the run folder. The newest run folder (`runs/ck-test-20261215T013547Z`) holds `build-ckrun-test-*.log`, `record.json` and `results/`.
- So SC is enough on the normal path. SC's evidence claim (line 152 copy_results into `rundir/results`; record.json at line 923) is TRUE.

**2.1 UNSAFE on the Stop paths. SC can delete evidence that was never copied.**
- With rc 124, line 881 passes `None`, so no results reach the run folder.
- A `RUNNER REFUSED` after the build (line 880, `sys.exit(3)` in `refuse_survivors`, line 103) exits before `collect_outputs` and before `record.json`.
- In both cases the finally block deletes `results/<scratch>`, so `out/app/test-results/testDebugUnitTest` holds the only copy. C-1 then deletes it.
- These are exactly the listed Stops of L2-3, O-A1 ("the runner's sentence"), O-B1 and R-8.
- SC says the coordinator "confirms that these exist", but gives no action when they do not.

**2.2 UNSAFE for L2.**
- copy_results copies only names matching `TEST-*.xml`, plus a plain, fresh `ck-failures.json` (handoff.py lines 47 to 70).
- A renamed, planted or modified file, or `binary/*.bin`, from a successful R24 attempt exists only in `out/app`.
- The L2 Stop (line 547) says to do SC (L2-6) right away, which destroys the evidence of the very failure L2 looks for.
- Copying is possible: `out/app` is `drwxr-sr-x ckrunner`, `testDebugUnitTest` is `drwxrwsr-x`, and `count.py` reads it as the owner.

**2.3 Should-fix. SC has no reap.** The Stops of L2-3 and R-8 do not reap, and a survivor could still be writing while C-1 runs.

**2.4 Should-fix. U-26 is answered by the code.**
- The claim "not stated in any source read" is FALSE: `ck_run.py` lines 928 to 935 answer it, and `ck_run.py` is a listed source.
- 11.2 would then have 14 items.
- The remaining risk is a failed scratch deletion. SC can check for it: no `RUNNER warning` line in the report, and only `h12-base` under `ck-run/` and `results/`.

## Check 3. Commands new in v3

- **`stat -c '%U:%G %a' ~/ck-h12/live`: TRUE.** The path is right (the folder does not exist yet), it is tagged `[OWNER]`, and it has an Expect and a Stop. `mkdir -m` ignores the umask, and a symlink would show 777 and Stop.
- **The three R-6a listener-gone checks: TRUE.**
  - `ls .../out/app/test-results/testDebugUnitTest/ck-failures.json`: the owner can read that folder.
  - `grep -c 'handoff: rejected' rollback-probe.log`: handoff.py line 113 prints to `sb_build.sh` stdout, which `tee` captures.
  - `ls ~/ck-h12/live/results-rollback-probe`: a valid positive control.
  - Nit: these run under "R-6 [OWNER, root]" but none of them uses sudo.
- **The `| tee` forms: PARTLY.**
  - V-5g and V-6 read the Stop from the `exit=` line: TRUE.
  - Should-fix: `sb_build.sh` lines 10, 14 and 15 exit 3 BEFORE line 27 prints `exit=`, and their `refused:` goes to stderr, which `tee` does not capture. The V-5g Stop "an `exit=` value other than 1" misses the case where no `exit=` line appears at all.
  - For the `count.py | tee` lines, the Stop comes from the printed counts. That is acceptable.
- **O-A0 and O-B0: PARTLY.**
  - `H12HangProbeTest.kt` exists nowhere (`find` found nothing; `~/ck-h12/live` does not exist). O-A0's "Stop: any error" catches its absence only by accident. No precondition is stated.
  - None of L2-2b, O-A0 or O-B0 checks the sha256 recorded at approval (L2-1, 12 (b)). The source files are user-writable, the same reasoning as I-0.
  - `ExitProbeTest.kt` exists (231 bytes).
- **I-pre: PARTLY.**
  - It is placed after B-4 and before I-0: TRUE.
  - Nit: it has no Stop line.
  - On a re-install B-2 to B-4 are not re-run. They are read-only and would pass after a rollback, so re-running them is cheap.
- **Boundary 4b: TRUE.** It is in the section 1 list (line 47) and in A-3.
- **O-C1a and O-C1b: nits.**
  - In O-C1b, `cd /tmp` is inline.
  - O-C1b's `pgrep` has an Expect but no Stop.
  - O-C1a's "first two" is ambiguous across four commands.
- **Section 4 Stop path: should-fix.** It is not conditional. After a Stop between I-1 and V-4, V-5j, V-5k's `rm` (canaries never made) and C-5 (files never written) all error, and each error is itself a Stop.

## Check 4. Cross-references

- **Section 0: TRUE.** v2 sha256 80d96c7c... matches. Line counts match: plan 446, spec 207, PHASE_C 438, candidate 330. The "13 should-fix items" count is right.
- **Step ids:** every id is defined once and every cited id exists (P-10 appears only as "was P-10").
- **Steps with no row in 11.1:** B-5 and R-12 (nit).
- **I-pre** appears in two rows. The row "P-9, I-pre" carries P-9's source (REVIEW lines 771 to 773, 797); it was inherited from v2's "P-9, P-10" row, v2 line 761 (nit).
- **No stale build count.** "seven" appears only in V-5e's "seven lines `ok`", which is correct. P-7's list is complete.
- **LG-1 to LG-13:** intact.
- **11.2:** has 15 items and includes U-26. It would be 14 after finding 2.4.
- **Stale 11.3, should-fix:** D-2 (line 886) still says "test the subfolder, the parent is optional". That contradicts section 6 and 12 (n).
- **Stale 11.3, nit:** D-13 still says "the owner confirms", but 12 (g)(1) now says the quote is verified.
- **Nit:** R-6c says "all four apply" for C-0 to C-4, which is five ids.

## Check 5. Section 12 (j) to (q)

- **(j) TRUE.** Line 801 is quoted exactly.
- **(k) PARTLY, should-fix.** The quote of line 805 silently drops this clause: "whether a `missing` mutant (one that never ran) may ever leave the bar after an examination (the owner's "No" of 05:12 UTC replied to that question; the code still lets an examined `missing` mutant leave);". The line 795 quote is TRUE. The changelog's claim (item 12) that the phrase "was not found" is FALSE.
- **(l) TRUE.** Plan line 273.
- **(m) TRUE.** Plan line 312.
- **(n) TRUE.** Spec line 56 and plan line 317.
- **(o) TRUE.** Spec line 143, "NOT yet ruled on by the owner".
- **(p) TRUE.** Plan line 321 `~/ck-h12-box/rerun-logs/`; REVIEW line 797 `b3a0434`.
- **(q) TRUE.** O3_SPEC line 96 "any change of the init script"; spec line 190.
- **Body deciding a ruling:** only D-2 does (above). A-3's "no `ck_run.sh` run follows the re-install unless the owner rules" is a conservative default and is acceptable.

## Check 6. Safety

- **Restores: TRUE.** The only `sudo install` restore source is `.pre-h12` (line 684). The pre-O3 backup and `.2026-12-17` appear only in "never" text.
- **Q12: TRUE.** It is not changed or closed (F-1, V-8 and R-11 are unchanged in substance).
- **Runs before a boundary:** none. R-8 is inside boundary 4, and the re-install is after 4b.
- **Evidence deleted without a copy:** findings 1.1, 1.2, 2.1 and 2.2.
- **Half-installed with no stop path:** none found. I-1 and R-1 have Stops with recovery copies.

## Corrections (old text, new text)

**C1 (blocker 1.1).**
- In A-4, old: "or rollback without re-install (section 9, stop, H12 not closed)."
- New: "or rollback without re-install (section 9, stop, H12 not closed). If the rollback follows a re-install, every file name of R-6a, R-6b, R-6c's C-5 list and R-8 uses `rollback2` in place of `rollback` (`rollback2-probe.log`, `.tests`, `.counts`, `results-rollback2-probe`, `build-rollback2-probe.log`, `e10-rollback2.*`, `results-rollback2-e10`, `build-rollback2-e10.log`, `rollback2-report.txt`); the coordinator first checks with `ls` that none of them exists."

**C2 (blocker 1.2, with should-fix 1.3).**
- In A-3, old: "Every file written in section 5 gets the suffix `-reinstall` (for example `probe-h12-reinstall.log`, `results-probe-reinstall`)".
- New: "Every file name in section 5, written OR read, gets the suffix `-reinstall`, including the second argument of the two `diff` lines of V-5h and V-6 and the C-5 list. The names are: `probe-h12-reinstall.log`, `probe-h12-reinstall.tests`, `probe-h12-reinstall.counts`, `results-probe-reinstall`, `build-probe-reinstall.log`, `e10-h12-reinstall.log`, `e10-h12-reinstall.tests`, `e10-h12-reinstall.counts`, `results-e10-reinstall`, `build-e10-reinstall.log`. Before V-5g the coordinator checks with `ls` that none of them exists."
- Make the same change in V-5i2, from "every other file written in section 5" to "every other file name written or read in section 5".

**C3 (UNSAFE 2.1, 2.2 and 2.3).** In SC, old: "the coordinator confirms that these exist before the owner runs SC." New:
- "First `cd /tmp`, `sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap`, and `pgrep -u ckrunner | wc -l` (Expect `0`).
- Then the coordinator confirms that `runs/<id>/record.json` exists and that `runs/<id>/results` holds `TEST-*.xml`.
- If either is missing (rc 124: `ck_run.py` line 881; `RUNNER REFUSED`: line 880), after any L2 run, or on any Stop, the owner first runs `cp -r /media/temp_storage/strongbox-build/out/app/test-results/testDebugUnitTest ~/ck-h12/live/outapp-<run>` (`<run>` is `l2`, `od9-hang`, `od9-exit` or `rollback-r8`). Expect no output. Stop: any error.
- Only then C-1 and C-4."
- In the L2 Stop, old: "First remove the throwaway file (L2-5) and do SC (L2-6)". New: "First remove the throwaway file (L2-5); then SC (L2-6) including its `outapp-l2` copy".

**C4 (2.4).**
- In 11.2, remove U-26 and change the count to 14. Add to "Resolved": "U-26 (`ck_run.py` lines 928 to 935 remove `results/<scratch>`, the build and compile logs and the scratch tree; none were left on 2026-12-25)".
- In SC, old: "Folders that `sb_build.sh` leaves under `strongbox-build/results/` for a `ck_run.sh` scratch tree are not deleted by this runbook (U-26)."
- New: "`ck_run.py` removes its scratch tree and `results/<scratch>` itself (lines 933 and 934). Check: the report has no `RUNNER warning: could not delete the scratch tree` line, and `ls /media/temp_storage/strongbox-build/ck-run /media/temp_storage/strongbox-build/results` shows only `h12-base`. Stop: anything else."

**C5 (should-fix, V-5g Stop).**
- Old: "Stop: an `exit=` value other than 1."
- New: "Stop: no `exit=` line (`sb_build.sh` lines 10, 14 and 15 exit 3 first and print `refused:` to the terminal), any `refused:` on the terminal, or an `exit=` value other than 1."
- In V-6, old: "Stop: `refused:`; any other exit value." New: "Stop: no `exit=` line; `refused:` on the terminal; any other exit value."

**C6 (should-fix, hash at placement).** Before each `cp` in L2-2b, O-A0 and O-B0, add `sha256sum <source file>`. Expect: the hash recorded at L2-1. Stop: a missing file or another hash. In O-A0, add: "Precondition: the hang test exists only after its sheet and text are approved (12 (b)); until then, do not start 7.1."

**C7 (should-fix, D-2).**
- Old: "Resolved by the verifier: the JSON lives in the subfolder, `CK_NEVER_S` lists the parent; test the subfolder, the parent is optional."
- New: "The JSON lives in the subfolder and `CK_NEVER_S` lists the parent; v3 tests both; dropping either is an owner ruling (section 12 (n))."

**C8 (should-fix, 12 (k)).**
- Old: "the format of `examined_by`; whether the examination".
- New: "the format of `examined_by`; whether a `missing` mutant (one that never ran) may ever leave the bar after an examination (the owner's "No" of 05:12 UTC replied to that question; the code still lets an examined `missing` mutant leave); whether the examination".
- Correct the changelog's item 12 "not found" note.

**C9 (should-fix, section 4 Stop path).**
- Old: "V-5j (stop the listener, reap), V-5k (canaries), the evidence copies of the last run (V-5i2 or V-7b), the cleanup C-0 to C-5 (C-2 and C-3 only if `ck-run/o3-full` exists)".
- New: "reap and `pgrep` = 0; V-5j only if V-5d was started; V-5k only for the canaries that were placed; the evidence copies only of the runs that were done (V-5i2 and/or V-7b); C-0, C-1 and C-4; C-2 and C-3 only if `ck-run/o3-full` exists; C-5 only for the files those runs wrote".

**Nits (no blocking).**
- Add 11.1 rows for B-5 and R-12, and fix the "P-9, I-pre" row.
- O-C1b: put `cd /tmp` on its own line and add "Stop: any other count" to `pgrep`.
- R-6c: "all four apply" becomes "all five apply".
- D-13: becomes "verified (section 12 (g)(1))".
- I-pre: add "Stop: a backup check missing or failed"; on a re-install, re-run B-2 to B-4.
- The R-6 `NoNewPrivs` Stop ("repeat"): say whether it repeats only the worker check or the whole of R-6a, and with which names.
- Section 5 rule: also name `sb_build.sh` line 17 (`rm -f "$log"`).

v3 needs: C1 and C2 (blockers: a second rollback pass overwrites the drill's evidence and nests a `cp -r`; the re-install's `diff` lines and C-5 read first-install files), C3 (SC is UNSAFE on the rc 124, RUNNER REFUSED and L2 paths), and the should-fixes C4 to C9.


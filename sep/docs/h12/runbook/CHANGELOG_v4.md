# Runbook v3 to v4: changelog (2026-12-25)

Source: `sep/docs/h12/advisor/RUNBOOK_VERIFICATION_v3_2026-12-25.md` (C1 to C9 and "Nits"). v3 frozen: `~/ck-h12/RUNBOOK_DRAFT.v3.frozen.md` (sha256 `6104cfef53e74933f8b8016b8633c45041e2d5e820dbb42eeb72ce056c4b0730`, equal to `RUNBOOK_DRAFT_v3.md`). v4: `~/ck-h12/RUNBOOK_DRAFT_v4.md`. Diff: `~/ck-h12/RUNBOOK_v3_to_v4.diff`. Renumbering: none of the section numbers changed. SC is now six sub-steps (SC-1 to SC-6); the 11.2 list stays at 15 numbered items (U-26 removed, U-27 added).

## Corrections
- C1 (blocker) APPLIED: A-4 states the `rollback2` names for a second pass (R-6a, R-6b, R-6c's C-5 list, R-8; plus `outapp-rollback2-r8`) and an `ls` precheck with Expect/Stop. The `ls` command is this runbook's own, as the verifier worded the check.
- C2 (blocker) APPLIED: A-3 suffixes every file name in section 5 written OR read (both `diff` second arguments, C-5 list, `.counts`), gives the ten names, adds an `ls` precheck; V-5i2 says "written or read". A-3 also says only B-2 to B-4 are repeated (I-pre re-runs them). Verified by reading: the `diff` lines are at v3 lines 353 and 431.
- C3 (blocker, unsafe) APPLIED, with checks: SC is now SC-1 to SC-6: `cd /tmp`, reap, `pgrep` = 0, the coordinator checks `record.json`, `results/TEST-*.xml`, no `RUNNER warning`, `ck-run/` and `results/` hold only `h12-base`; the conditional `cp -r out/app/test-results/testDebugUnitTest ~/ck-h12/live/outapp-<run>` with an `ls` precheck that the destination does not exist (my own addition, to avoid a nested copy); then C-1 and C-4. Claims verified in code: `ck_run.py` line 880 (`refuse_survivors` after the build), line 881 (`None if rc == 124`), lines 921 to 923, 928 to 935 (finally block), 158 to 159 (`RUNNER warning`); `handoff.py` lines 47 to 70 (`copy_results` takes `TEST-*.xml` and the plain fresh JSON); `refuse_survivors` exits 3 (line 103). `stat` on 2026-12-25: `out/app` `drwxr-sr-x ckrunner:ckbuild`, `test-results` and `testDebugUnitTest` `drwxrwsr-x ckrunner:ckbuild`, the XML there `-rw-rw-r--`, so the owner can read and copy it (only the one XML file of the 20 December run was listed; `binary/` was not read: that its files are readable is NOT confirmed, so SC-5 keeps "Stop: any error"). The L2 Stop and L2-6 now include the `outapp-l2` copy.
- C4 APPLIED: U-26 removed (the verifier's 14 becomes 15 because of the new U-27; added to "Resolved": the code answers it); SC-4 holds the check. 
- C5 APPLIED: V-5g and V-6 Stops cover a missing `exit=` line and `refused:` on the terminal (`sb_build.sh` lines 10, 14, 15 read: `exit 3` with `refused:` to stderr, before line 27 prints `exit=`).
- C6 APPLIED: `sha256sum` before the `cp` in L2-2b, O-A0 and O-B0 (Expect: the hash recorded at L2-1); O-A0 states the precondition that the hang test exists only after its sheet is approved. For O-B0 the hash is that of the existing `ExitProbeTest.kt`; the Expect is "recorded at L2-1 or at the owner's approval of this reuse" (my wording; the file's sha256 is not recorded anywhere I read).
- C7 APPLIED: D-2 now says v3 and v4 test both folders and dropping either is an owner ruling (12 (n)).
- C8 APPLIED: 12 (k) quotes the full line 805 text including the `missing` mutant clause (checked on disk). The v3 changelog's item 12 note ("was not found") was wrong; the v3 changelog file is frozen history and is not edited.
- C9 APPLIED: the section 4 Stop path is the verifier's conditional list. One addition of mine: if the run stopped before its counts were taken, copy `out/app/test-results/testDebugUnitTest` to `outapp-stop` first.

## Nits
- 11.1 rows for B-5 and R-12 added; "P-9, I-pre" row fixed (P-9 only): APPLIED. The B-5 row's source is plan line 305 and spec line 56 and says the check itself is this runbook's own.
- O-C1b `cd /tmp` on its own line and `pgrep` Stop: APPLIED. O-C1a "first two" made explicit: APPLIED.
- R-6c "all four apply" to "all five apply": APPLIED.
- D-13 "owner confirms" to "verified": APPLIED.
- I-pre Stop line and re-run of B-2 to B-4 on a re-install: APPLIED.
- R-6 `NoNewPrivs` Stop: APPLIED as "repeat only the worker check during R-6b; do not rerun R-6a under the same names". That is this runbook's reading (R-6b starts a worker too); no source says it.
- Section 5 rule names `sb_build.sh` line 17 (`rm -f "$log"`): APPLIED (line 17 read).
- Verifier's nit "the three R-6a checks run under an [OWNER, root] tag but use no sudo": NOT APPLIED, they are plain commands inside the whole-R-6 tag; harmless, left as is.

## Gaps found by the drafter's own re-walk (below) and fixed
- G-a: a Stop in section 5 after a build that wrote no counts left its output only in `out/app` and the Stop path would delete it: `outapp-stop` copy added (section 4 Stop path).
- G-b: R-6a or R-6b stopping before their copies would block or lose evidence at R-6c: R-6c now says to make the copies first, or `outapp-rollback-stop`.
- G-c: Stop paths of L2-3, O-A1, O-B1 and R-8 pointed to reap/report only: each now points to SC with its `outapp-<run>` copy.
- G-d: the second rollback pass would reuse `outapp-rollback-r8`: `outapp-rollback2-r8` added to A-4.
- Not decided here (owner): whether L2 and OD9 are rerun after a re-install (12 (q)); if they are, the `outapp-*` names get `-reinstall` (stated in SC-5).

## Re-walk of every build or `ck_run.sh` run, in order (evidence deleted, copy before, cleanup before the next run)
Deletion facts: `sb_build.sh` line 17 removes `build-o3-full.log`; `copy_results` removes `results/o3-full` before copying (`handoff.py` lines 50 to 51); `ck-run-gradle` line 46 removes `out/app/test-results` before each test run; `ck_run.py` lines 928 to 935 remove its scratch tree, `results/<scratch>` and the scratch logs.

| # | Run | Evidence it deletes | Copy before | Cleanup before the next run |
|---|---|---|---|---|
| 1 | V-5g (first install) | nothing of the runbook's; out/app, build log, results/o3-full of earlier runs (none) | n/a | none: V-6 reuses the tree; V-5h counts and V-5i2 copies come first |
| 2 | V-6 | the V-5g `out/app` XML, `results/o3-full`, `build-o3-full.log` | V-5h (`.tests`, `.counts`) and V-5i2 (`results-probe`, `build-probe.log`) | V-7b copies, then C-0 to C-5 (all five) |
| 3 | L2-3 (`ck_run.sh`) | `out/app/test-results` of V-6 (already cleaned) | n/a for first; its own evidence: run folder, `l2-report.txt`, `outapp-l2` (always) | L2-6: SC-1 to SC-6 |
| 3s | Stop path of L2-3 or L2 attempt succeeded | only `out/app` holds a planted file | `outapp-l2` before C-1 (SC-5) | SC; no further run |
| 4 | O-A1 (hang) | the L2 `out/app` (already cleaned by SC) | run folder, `od9-hang-report.txt`; `outapp-od9-hang` if rc 124, RUNNER REFUSED or a Stop | O-A3: O-C1a then SC |
| 5 | O-B1 (exit) | Run A's `out/app` (cleaned) | run folder, `od9-exit-report.txt`; `outapp-od9-exit` on a Stop | O-C1b then SC; A-2 repeats SC |
| 6 | R-6a (`sb_build.sh`, after the drill's R-1 to R-5) | nothing (all cleaned) | n/a; the copies come after: `rollback-probe.*`, `results-rollback-probe`, `build-rollback-probe.log` | none; R-6b reuses the tree |
| 7 | R-6b | R-6a's XML, `results/o3-full`, log | the R-6a copies, above | R-6c (copies exist or are made first; C-0 to C-4; C-5 rollback names) |
| 8 | R-8 (`ck_run.sh`) | `out/app` (cleaned at R-6c) | run folder, `rollback-report.txt`, `outapp-rollback-r8` on a Stop | SC (via L2-6) |
| 9 | Re-install V-5g (after A-3, boundary 4b) | nothing (R-6c and SC done) | n/a; names suffixed `-reinstall`, `ls` precheck first | none; V-6 reuses the tree |
| 10 | Re-install V-6 | as 2 | `-reinstall` names of V-5h and V-5i2 | V-7b copies (`-reinstall`), then C-0 to C-5 |
| 11 | Second rollback pass after a re-install (R-1 to R-5, then R-6a, R-6b, R-8) | as 6 to 8 | `rollback2` names, `ls` precheck first (A-4); `outapp-rollback2-r8`, `outapp-rollback2-stop` | R-6c, then SC |
| 12 | Reruns of L2 and OD9 after a re-install | as 3 to 5 | owner ruling (12 (q)); `outapp-*-reinstall` | SC after each |
| S | Stop path in section 4/5 (any build) | `out/app` of the last run | evidence copies of what was done; `outapp-stop` when no counts were taken | C-0, C-1, C-4 (C-2 and C-3 if `o3-full` exists), C-5 only for written files, then R-1 to R-5 |

Result of the walk: no run in the table deletes evidence that has no copy once the four gaps above are fixed. The remaining soft spot: whether the files under `testDebugUnitTest/binary/` are readable by the owner was not observed (new visible UNKNOWN U-27 in SC-5 and in 11.2, with a Stop on the `cp`).

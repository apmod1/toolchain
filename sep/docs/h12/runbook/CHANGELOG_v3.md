# Runbook v2 to v3: changelog (2026-12-25)

Source: `sep/docs/h12/advisor/RUNBOOK_REVERIFICATION_v2_2026-12-25.md` (numbers 1 to 15 = its section "Corrections"; S1 to S13 = its should-fix labels; nits = its section 4). v2 frozen: `~/ck-h12/RUNBOOK_DRAFT.v2.frozen.md` (sha256 `80d96c7c568e4b106a3deed5eb3575ea1c6b91028bd95ffffa2e79225883857d`, equal to `RUNBOOK_DRAFT_v2.md`). v3: `~/ck-h12/RUNBOOK_DRAFT_v3.md`. Diff: `~/ck-h12/RUNBOOK_v2_to_v3.diff`. No section was renumbered; new step ids: I-pre (was P-10, moved into section 4), V-5i2, SC, L2-6, O-A0, O-A3, O-B0, O-C1a, O-C1b, R-6c, boundary 4b.

## The 15 corrections
- 1 (blocker 1) APPLIED: R-6c added (copies must exist, then C-0 to C-4, then C-5 with the rollback file names); R-12 now points to O-C1b and R-6c. Facts checked: `ck-run/o3-full` is recreated by V-5b inside R-6a, so all four cleanup lines apply.
- 2 (blocker 2) APPLIED: R-6a writes `rollback-probe.log`, `.tests`, `.counts` and `results-rollback-probe`; A-3 carries the verifier's `-reinstall` suffix rule in its words, says section 3 is not repeated, and requires boundary 4b (added to section 1, the section 3-to-9 boundary list).
- 3 (S1) APPLIED: A-2 is "SC" (C-0, C-1, C-4), not C-2 and C-3.
- 4 (S2) APPLIED: third terminal, same shell for both lines.
- 5 (S3) APPLIED: inverted rule for R-6a, the three checks (`ls` of the live `testDebugUnitTest` folder, `grep -c 'handoff: rejected'` on `rollback-probe.log`, `ls` of the copy), positive control (XML must exist). V-5i points to R-6.
- 6 (S5) APPLIED: the section 4 Stop path text, as worded by the verifier (V-5j, V-5k, evidence copies, cleanup, then R-1 to R-5; `ck_run.sh` stays forbidden).
- 7 (S6) APPLIED: V-5i split (V-5i2 [OWNER] for the copies); O-A0 and O-B0 with Expect/Stop; O-C1 split into O-C1a and O-C1b with `cd /tmp` as its own line; O-A1/O-B1 retagged "[OWNER; its Stop path is OWNER, root]"; R-6 tagged [OWNER, root]; R-8 tagged [OWNER] for the run and [COORDINATOR, read-only] for the reading.
- 8 (S7) APPLIED: P-7 lists every build including R-6a, R-6b, R-8 and the re-install.
- 9 (S8) APPLIED: `| tee ...probe-h12.counts` and `...e10-h12.counts`; both added to the C-5 list.
- 10 (S9) APPLIED: P-10 removed from section 2; I-pre in section 4 after B-4 and before I-0 (the v2 wording "section 4 start" is placed right before the Rule paragraph, which precedes I-0). Step table updated.
- 11 (S10) APPLIED: R-8 text reworded as the verifier gives.
- 12 (S11) APPLIED: section 12 (j) to (q) added with quotes read from `REVIEW_AND_STATUS.md` lines 795, 797, 801, 805, plan lines 273, 312, 317, spec lines 56, 143, 190 and `O3_SPEC.md` line 96 (the verifier's "whether a `missing` mutant may ever leave the bar" was not found in a line I read, so it is NOT quoted). Section 6 D-2 sentence and V-7 sentence changed as the verifier words them.
- 13 (S12) APPLIED: U-12 and U-16 moved out of "Resolved" into a "still open" sentence.
- 14 (S13) APPLIED: `stat -c '%U:%G %a' ~/ck-h12/live` after P-8's `mkdir`.
- 15 APPLIED: section 12 (g)(1) states the quote is verified at three places and commit `c1fedcd` (checked: `git log -1 c1fedcd` is 2026-12-18; handoff line 595 contains it); F-1 also says it is not a ruling on Q12 after H12.

## Nits
- V-5g note: `rm: cannot remove` lines come from `sb_build.sh` lines 11 and 26 (read), 470 of them in `probe3.log` (counted); the wrapper's `refused:` goes to `build-o3-full.log` (APPLIED).
- Line 11 "sections 3 and 4 before the root install" corrected (APPLIED).
- V-5k `cd /tmp` its own line (APPLIED).
- L2-3 foreground versus background wording (APPLIED).
- L2 Stop and R-1 Stop: remove the throwaway file and name the recovery copies (APPLIED).
- D-14 stray quoted "G4" removed (APPLIED).
- U-22 now cited in A-1 (APPLIED).
- "Row 12" scope nit: APPLIED in F-1.

## Order checks done by the drafter (rule: a `ck_run.sh` run followed by another needs evidence and a cleanup)
- Section 6: L2-3, then L2-5, L2-6 (SC) before section 7. Section 7: Run A, O-A3 (O-C1a, then SC) before Run B; Run B, O-C1b, SC. Section 9: R-6a and R-6b (sb_build) then R-6c before R-8; R-8 then SC. A-3 re-install: only sb_build runs, section 5 ends with its cleanup, no `ck_run.sh` unless the owner rules (12 (q)).
- The evidence for SC is the run folder `~/toolchain/sep/runs/<id>/results` plus `record.json` (`ck_run.py` lines 152 and 923 read), not a copy to `live/`: that is a reading of the code, so the coordinator confirms the folder before SC.

## New items
- UNKNOWN U-26 (what `sb_build.sh` leaves under `strongbox-build/results/` for a `ck_run.sh` scratch tree). 11.2 now has 15 numbered UNKNOWN items.

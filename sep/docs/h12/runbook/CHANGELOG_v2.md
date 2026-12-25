# Runbook v1 to v2: changelog (2026-12-25)

Source of the corrections: `sep/docs/h12/advisor/RUNBOOK_VERIFICATION_2026-12-25.md` (E = section (E), B = section (B), C = section (C)). Files: v1 `~/ck-h12/RUNBOOK_DRAFT.v1.md` (sha256 `080845bf...`, unchanged), v2 `~/ck-h12/RUNBOOK_DRAFT_v2.md`, diff `~/ck-h12/RUNBOOK_v1_to_v2.diff`. Section numbers of v1 are kept; step ids were added (I-0, I-1b, B-0, V-5i copies, V-7b, C-0 to C-5, L2-2a/2b, R-6a/6b) and A-2 now points to the same cleanup. The gates were renamed G1..G13 -> LG-1..LG-13 (E29).

## E corrections
- E1 APPLIED: V-5c now has the owner `sha256sum` of `ReachProbeTest.kt` with Expect `d4983209...66a6` (verified on disk).
- E2 APPLIED: V-5g states 4 min 19 s to 8 min 1 s, the normal `rm: cannot remove` lines, read `exit=` not `$?`.
- E3 APPLIED: V-5h now has the three commands (`count.py`, `diff` against `probe3.tests`, `grep -c 'message='`) before V-6, plus the `cp -r` evidence copy (in V-5i).
- E4 APPLIED: the PHASE_C citation is now line 321 (read; line 307 says something else).
- E5 APPLIED: the handoff citation is line 613 (ckedit rollback text), checked on disk; "handoff section 7" removed.
- E6 APPLIED: R-2 is the one line `git -C ~/toolchain show f6b6279:redirect-build.init.gradle > ...` with `sha256sum` (f6b6279 and blob hash `2f785639...` checked with git).
- E7 APPLIED: section 0 lists three modified files (re-checked: `git status` also shows untracked files, not listed).
- E8 APPLIED: decision 49's result cited via handoff line 638 and `probe3.counts`; full path of `factcheck2-evidence.txt`.
- E9 APPLIED: P-7 says seven builds and the `2.6G` display.
- E10 APPLIED: V-5c, V-5e, V-5j, V-5k, A-2, O-C1 are tagged `[OWNER, root]`; the new C-1, C-2 too.
- E11 APPLIED: B-0 precheck, "B-1 is never run again", section 3 first paragraph extended with `.2026-12-17` (`2603275c...`, checked).
- E12 APPLIED: I-0 and I-1b hash checks; section 4 rule (no build on Stop, rollback on the owner's word, no agent role runs `ck_run.sh` until A-4).
- E13 APPLIED: cleanup moved to the end of section 5 (V-7b, C-0 to C-5), `cd /tmp` its own first line, `cp -r` evidence before `rm -rf`, the owner told what it deletes; V-5a now says the cleanup at the end of section 5. A-2 kept as a repeat after sections 6 and 7 (v1 had it there).
- E14 APPLIED: A-3 says the drill is required and only the owner may waive it; re-install is another J18-list change; A-4 reworded ("rollback without re-install").
- E15 APPLIED: L2-2a `mkdir`, `rmdir` after the last removal (end of O-C1), "no ck-test agent session runs" sentence.
- E16 APPLIED: V-5c `sh -c "mkdir -p ... && echo ..."` split into two lines.
- E17 APPLIED: V-5i states `sb_build.sh` line 25 -> `handoff.py` line 112 -> `copy_results` line 69 (line 69 and 112 read on disk).
- E18 APPLIED: LG-4 (which carries v1's U-2 text) now says R22 cannot go through `sb_build.sh` (line 21) or `ck_run.sh` and quotes REVIEW line 779. The U-2 item is now an owner ruling (section 12 (a)).
- E19 APPLIED: LG-5 reworded; new UNKNOWN U-24 for R10 real-Gradle evidence.
- E20 APPLIED: LG-8 cites REVIEW lines 759 and 793 and the H-2 / R4 / R25 status (line 759 was read, its text is truncated in my read, so the "R PASS with the one recorded departure" wording is not repeated).
- E21 APPLIED: LG-11 carries the verifier's partial answers; new UNKNOWN U-25 for the unchecked remainder.
- E22 APPLIED: F-3 additions (rerun after any edit; README, DESIGN and OPEN stale; `/tmp` leftovers not touched).
- E23 APPLIED: V-6 has `count.py` and `diff` against `e10.tests`; arithmetic note replaced by "verified".
- E24 APPLIED: wording "The spec says the plan's inference was never tested".
- E25 APPLIED: U-7 bullet replaced by the binary-results text, marked inferred.
- E26 APPLIED: R-4 and R-5 have Stop lines; R-6 and R-8 have explicit commands (see C12).
- E27 APPLIED: O-C1 has the two explicit `rm` lines.
- E28 PARTLY APPLIED: the E12-trace sentence is in F-1 and section 12 (g). The instruction to mark "Row 12 leave as is" as unverified is NOT APPLIED as stated: could not confirm the verifier's claim. The quote IS on disk at `H11_DECISIONS.md` line 167 and `REVIEW_AND_STATUS.md` line 674 (read and grepped). F-1 cites both lines; the owner is asked to confirm (section 12 (g), D-13).
- E29 APPLIED: gates renamed LG-1 to LG-13 everywhere; cross references updated; D-14 notes it.
- E30 APPLIED: six explicit owner-approval boundaries at the end of section 1, repeated at sections 3, 6, 7, 9 and F-2.

## B items (missing or misordered requirements)
- B1 APPLIED: cleanup before L2 (see E13); the one rule stated once at the top of section 5.
- B2 APPLIED: evidence copies before V-6 and before the cleanup.
- B3 APPLIED: V-5h and V-6 carry the decision-43 comparisons (`diff`, message count).
- B4 APPLIED: drill required (A-3), re-install note.
- B5 APPLIED: section 4 rule (stop path and no agent role runs `ck_run.sh`).
- B6 APPLIED: LG-5 to LG-7 point to a pre-install run, plan Phase 5 step 0 stated as later.
- B7 APPLIED as UNKNOWN U-24.
- B8 APPLIED in LG-8 (merged-tree real-Gradle citation; H-2 / R4 / R25 status listed as not verified).
- B9 APPLIED in F-3.
- B10 APPLIED: LG-12 and section 12 (h) (spec line 205 checked).
- B11 APPLIED: F-1 and section 12 (g).
- B12 APPLIED: explicit boundaries (E30).
- B13 APPLIED: LG-10 labels the order as this runbook's own proposal.

## C items (unsafe or ambiguous commands)
- C1 APPLIED (B-0, B-1 sentence, recovery copies named).
- C2 APPLIED (I-0, I-1b).
- C3 APPLIED (R-2).
- C4 APPLIED by the move (E13/B1).
- C5 APPLIED (L2-2a, rmdir in O-C1).
- C6 APPLIED (C-0 own line, evidence copy before `rm -rf`).
- C7 APPLIED (tags, E10).
- C8 APPLIED (V-5c split).
- C9 APPLIED (V-5g and V-6 notes on `tee`, normal `rm` lines).
- C10 no change needed (the verifier judged V-5b acceptable; V-5e catches a failed archive).
- C11 APPLIED (R-4, R-5 Stop lines).
- C12 APPLIED: R-6 has R-6a/R-6b and the `until` loop, `grep NoNewPrivs`, `ls ... ck-failures.json`; R-8 names `H12LiveProbeTest` as the proposal and the commands to place, run, read and remove. The `until` loop is the source's own compound line (`PHASE_C_INSTALL.md` line 173), marked as such. The `ls` listener-gone check is this runbook's own command.
- C13 APPLIED (O-C1).
- C14 APPLIED as a proposal `mkdir -m 700` with the ruling in section 12 (f).
- C15 APPLIED (V-5h three commands).
- C16 no change (verifier: everything else is correct).

## Other changes
- Section 0: version 2 text, v1 sha256 `080845bfa53de5637a7014951c8c626cc607e9d6fe2318206810d475a0e0ddf5` (computed with `sha256sum`).
- New section 12 (owner rulings (a) to (i)).
- Section 11: step table updated; UNKNOWN list now 14 items (v1 had 19); resolved items listed; D-13 to D-16 added.
- Sections 6 and 7: the three tests are written from an owner-approved sheet (section 12 (b)); the spec's tests are no longer described as drafted by the coordinator alone.
- D-9 reworded; D-15 and D-16 record two citation corrections.

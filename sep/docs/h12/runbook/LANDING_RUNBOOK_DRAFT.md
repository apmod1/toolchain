# H12 landing runbook (DRAFT v14, 2026-12-25)

## 0. Status and how to use this runbook

- **This is a DRAFT, version 14. It is not approved by the owner. Nothing in it has been run. Version 14 has NOT been independently verified.** Version 13 (`~/ck-h12/runbook-v13-2026-12-25/RUNBOOK_DRAFT_v13.md`, sha256 `ac0efb38beb4868c85b169364ad0620ebe67994aa8465b774e4a89332eadbd58`) was checked by an independent pass (`~/ck-h12/verify-runbook-v13-2026-12-25/REPORT.md`, sha256 `15b3156b42e83030b1ff8f41de1ffeea7cc56ee2678c11a23200b0ef3d260c90`: 0 blockers, 0 should-fix, 7 nits). Version 12 (`~/ck-h12/runbook-v12-2026-12-25/RUNBOOK_DRAFT_v12.md`, sha256 `a4c1e9eec05afbe3939cf1fe955c8d53cda15accba6374d9143f938c6ce0ca88`) was checked by an independent pass (`~/ck-h12/verify-runbook-v12-2026-12-25/REPORT.md`, sha256 `714e17dda780f5bb7964933ec13be3b57fc9b47c319cabe87abcdd41459e492f`: 0 blockers, 1 should-fix, 3 nits). Version 11 (`~/ck-h12/runbook-v11-2026-12-25/RUNBOOK_DRAFT_v11.md`, sha256 `a742cb7f1b73a1512add60841dc5fb3387ae7b57f65f307accf880ff72af0c15`) was checked by an independent pass (`~/ck-h12/verify-runbook-v11-2026-12-25/REPORT.md`, sha256 `55f2fcb2a81b42a2ddd70303b2468e8b6a97e3ac9d10b8b0a23520d987391c1b`: 0 blockers, 1 should-fix, 3 nits). Version 10 (`~/ck-h12/runbook-v10-2026-12-25/RUNBOOK_DRAFT_v10.md`, sha256 `8e871f258fefdf20614e2b7577766140e91803d6f3b649aacc93da9a09404f1a`) was checked by an independent pass (`~/ck-h12/verify-runbook-v10-2026-12-25/REPORT.md`, sha256 `f8c0a89e27d87f7242320f6269576ddb54965eb527f54a1d7430dd7931161875`: 0 blockers, 1 should-fix, 5 nits). Version 9 (`~/ck-h12/runbook-v9-2026-12-25/RUNBOOK_DRAFT_v9.md`, sha256 `7f1f5acde5bb2ea3eb196eae02922dc634a24e69213c84d910b084fdb2eb803e`) was checked by an independent pass (`~/ck-h12/verify-runbook-v9-2026-12-25/REPORT.md`, sha256 `bb4abc5c6cf4635e3883b6be9d212ddedea7e1495dc9569173eb853d95de5508`: 0 blockers, 3 should-fix, 4 nits). Version 8 (`~/ck-h12/runbook-v8-2026-12-25/RUNBOOK_DRAFT_v8.md`, sha256 `85efabc08579391c02d592272ae3efbd7957783d422132474ead3927c1ac4e96`) was checked by an independent pass (`~/ck-h12/verify-runbook-v8-2026-12-25/REPORT.md`, sha256 `d4e3c4fce09df2d4752e4ab27ea547cdeb8ec9dd067d12d072bae2fa0a6830d3`: 1 blocker, 2 should-fix, 9 nits). Version 7 (`~/ck-h12/runbook-v7-2026-12-25/RUNBOOK_DRAFT_v7.md`, sha256 `7e79e660fbb530d7dc01caec26c3399812b301d21b9ebc71c1efc257e3bf2778`) was checked by an independent pass (`~/ck-h12/verify-runbook-v7-2026-12-25/REPORT.md`, sha256 `387d93ffcee6c133319a1e7d0ed25eba066e616b7b05faa19cd6f4a68848cf80`: 0 blockers, 6 should-fix, 11 nits). Version 6 (`~/ck-h12/RUNBOOK_DRAFT_v6.md`, sha256 `5fdbeebac5c0bd5d9e80d70c8eb74002aab434e6b2be686538b87ef57d200df3`, the committed `b97bfe1`) was checked by an independent pass (`~/ck-h12/verify-runbook-v6-2026-12-25/REPORT.md`, sha256 `e0509ebe767bb45639555d17ef12509d78331259ffa89c979727b3d25acfa965`: 2 blockers, 10 should-fix, 13 nits; it covered every change from v3 to v6). Version 4 (`~/ck-h12/RUNBOOK_DRAFT.v4.frozen.md`, sha256 `437524b9ea9106e495616fd0667fdb50200ec0a745349bf6b0985d6a2b43b2cb`) is kept below as history: Version 3 (`~/ck-h12/RUNBOOK_DRAFT.v3.frozen.md`, sha256 `6104cfef53e74933f8b8016b8633c45041e2d5e820dbb42eeb72ce056c4b0730`) was checked by a short third verification (`sep/docs/h12/advisor/RUNBOOK_VERIFICATION_v3_2026-12-25.md`). Version 2 (`~/ck-h12/RUNBOOK_DRAFT.v2.frozen.md`, sha256 `80d96c7c568e4b106a3deed5eb3575ea1c6b91028bd95ffffa2e79225883857d`) was re-verified before that. Version 1 (`~/ck-h12/RUNBOOK_DRAFT.v1.md`, sha256 `080845bfa53de5637a7014951c8c626cc607e9d6fe2318206810d475a0e0ddf5`) was written from files only by a read-only drafting agent and fact-checked by a first verifier (`sep/docs/h12/advisor/RUNBOOK_VERIFICATION_2026-12-25.md`).
- **What changed in v14 (the list is `~/ck-h12/runbook-v14-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v14-2026-12-25/v13_to_v14.diff`).** Only section 12 (x) is answered, and the lines that held every build until it was answered are changed. The answer is the coordinator's, under the owner's delegation, not a ruling of the owner's own: the owner replied "So do what you want to with 12k" (2026-12-25); the coordinator read "12k" as 12 (x), the question then pending, and the reply as leaving the choice to him, and he chose no, as he had recommended. So the owner's law of 12 (v) does not cover a build refused before Gradle started (a `refused:` or `sb_lock:` message and no `exit=` line): neither R-6k's steps nor its rule apply to it, and v13's hold on every build is removed. Such a refusal is an ordinary Stop of R-6a: R-6c (Stop path), R-6b is not started, R-6c item 6 ends the path, and after R-6c no `ck_run.sh` runs until the owner, told of the Stop, rules on what may run next (C-5, line 580, not changed). The answer does not release `ck_run.sh` from that or any other rule. No line of this runbook names a direct `sb_build.sh` as forbidden after this Stop; only R-6c item 6's stop covers it. Section 12 (k) is not changed. None of the seven nits of the v13 check is applied (its N4, about pointers to the hold at 181, A-3 and R-12, is now moot). Every change is in place: the file has 1322 lines, and every line keeps its v13 number (changed: 1, 5, 6, 1034, 1048, 1068, 1106, 1202 and 1322). **What changed in v13 (the list is `~/ck-h12/runbook-v13-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v13-2026-12-25/v12_to_v13.diff`).** A deliberately small fix of the v12 check's should-fix S1, the owner's answer to section 12 (w) ("Go. 30 min time limit on", 2026-12-25), and the older gap that the v12 check names at C-5. (1) In R-6a, whenever the build terminal returns to its prompt before the loop of the worker check has printed `worker`, the loop is stopped with Ctrl-C in the third terminal and the `grep` line is not run; this includes a build that `sb_build.sh` or `sb_lock.sh` refused before Gradle started (a `refused:` or `sb_lock:` message on the terminal and no `exit=` line). A return with an `exit=` line, or with neither an `exit=` line nor such a message, is the no-worker Stop of v12 (R-6k). A refused build goes to R-6c (Stop path) without R-6k; whether the owner's law of 12 (v) covers it is the new open question 12 (x), and until he answers it no build runs on this machine. (2) The wait for a worker in R-6a is limited to 30 minutes from the build's start, which the owner reads with `date` in the first terminal immediately before V-5g's line; at that point, with the build still running and no `worker` line, the loop is stopped and the R-6k kill and its no-build rule apply; 12 (w) is recorded as answered. (3) C-5's last sentence no longer releases `ck_run.sh` when C-5 is reached from R-6c (Stop path) and R-6a's worker check has not printed `NoNewPrivs: 1`; pointers at 1034 and 1106. Of the v12 check's nits, only N2 is applied, in 1320, which this change rewrites; N1 and N3 are not applied (`~/ck-h12/runbook-v13-2026-12-25/OPEN_ITEMS.md`). Lines 1 to 1320 keep their v12 numbers (changed in place: 1, 5, 6, 380, 580, 1034, 1035, 1048, 1068, 1100, 1106, 1202 and 1320); a blank line and 12 (x) are appended after line 1320, so the file has 1322 lines. **What changed in v12 (the list is `~/ck-h12/runbook-v12-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v12-2026-12-25/v11_to_v12.diff`).** A deliberately small fix of the v11 check's should-fix S1, with the owner's ruling of 2026-12-25 on a worker that R-6's worker check never saw ("Go. Yes to applying same law for never seen worker."). The three nits of that check are not applied, except N3's wording in line 1100, a line that v12 changes for the new case. R-6b starts only after R-6a's worker check has printed `NoNewPrivs: 1`. If the build prints its `exit=` line before the loop has printed `worker` (also when the loop was started late or not at all), the loop is stopped with Ctrl-C in the third terminal and this is a Stop, handled under the same law as a worker gone before the `grep`: R-6k (a build that is already over has nothing to kill) and R-6k's rule that no build runs until the owner rules, then R-6c (Stop path); section 12 (v) records the ruling. If the build is still running and the loop has seen nothing for an unexpectedly long time, the owner leaves both terminals as they are, tells the coordinator and waits; whether, and after how long, he kills the build instead is the new owner question 12 (w), and no limit is set. Lines 1 to 1316 keep their v11 numbers (changed in place: 1, 5, 6, 1036, 1048, 1068, 1100, 1106 and 1202); 12 (v) and 12 (w) are appended after line 1316, so the file has 1320 lines. **What changed in v11 (the list is `~/ck-h12/runbook-v11-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v11-2026-12-25/v10_to_v11.diff`).** A deliberately small fix of the v10 check's should-fix S1, and the owner's answer to section 12 (u) ("Kill", 2026-12-25); the five nits of that check are not applied. After the kill of R-6k, no build runs on this machine (no `sb_build.sh`, no `ck_run.sh`, by the owner, the coordinator or any role) until the owner rules on that kill; the coordinator tells the roles at once. This is stated in R-6k and in R-6c (Stop path) item 6, and pointers were added where a reader on that path would otherwise find permission: R-6 (its first paragraph and the worker check's Expect), C-5's last sentence, the retry rules (line 181), A-3 and R-12. A worker gone before the `grep` of R-6's worker check is now handled like `NoNewPrivs: 0`: the R-6k kill, then the same rule; v10's repeat of the worker check during R-6b is replaced by it, so the worker check runs only in R-6a, and 12 (u) is recorded as answered. Every change is in place: the line count (1316) and every line number are as in v10, and lines 1 to 178 changed only at 1, 5 and 6. **What changed in v10 (the list is `~/ck-h12/runbook-v10-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v10-2026-12-25/v9_to_v10.diff`).** The three should-fix items of the v9 check and its four nits, and the owner's ruling of 2026-12-25 on `NoNewPrivs: 0`. One rule, CB (compare before delete, section 5), replaces v9's guarded re-copies of V-5i2 and V-7b on the Stop paths: before a cleanup step or a build removes the build log, `results/o3-full`, a copied `out/app/test-results` or the survivor folder, the owner compares each of them that exists with its copy (`cmp`, or `diff -rq --no-dereference ... 2>&1 | wc -l`); if none matches, the source is copied to a new `kept-<N>` name, compared again, and the path Stops; nothing is overwritten or written into. V-5i2, V-7b, SC-5 and L2-8 end with that comparison. Every Stop between the placement of a probe file and its run removes the file first (section 6, after RP). On `NoNewPrivs: 0` in R-6 the running build is killed with the wrapper's reap (R-6k), the `exit=` line and `pgrep` are checked, and CB keeps the partial log. Section 12 (r) now names the normal-path deletions of `out/app/test-results` that CB leaves to it, and the new 12 (u) asks about the other Stop of R-6's worker check. Lines 1 to 178 keep their v9 numbers (only lines 1, 5 and 6 changed, in place); line 179 is still one line. **What changed in v9 (the list is `~/ck-h12/runbook-v9-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v9-2026-12-25/v8_to_v9.diff`).** A deliberately small fix of the v8 check's blocker B1, its should-fix items S1 and S2, and its nit N7; the other nits are left open (listed in the changelog). On a Stop path the evidence copies V-5i2 and V-7b are made only where they are missing: an `ls -d` of the two destination names comes first, a name that is listed is never copied again, and a missing name is copied only if its build ran (the section 4 Stop rule and R-6c (Stop path) item 2). RP is done before the probe file is placed, its `pgrep` line is repeated just before the run, and a Stop of that repeat removes the placed file first. R-8 keeps RP, with the hash line expecting the restored file's hash of R-5. 12 (t) asks two more questions, (6) and (7), from the v7 check's N6 and N9. Lines 1 to 178 keep their v8 numbers (only lines 1, 5 and 6 changed, in place); line 179 is still one line. **What changed in v8 (the list is `~/ck-h12/runbook-v8-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v8-2026-12-25/v7_to_v8.diff`).** The six should-fix items of the v7 check and the straightforward nits were applied (see the changelog for the ones that were not). The owner's "Q5 and Q8 me say yes." is now read as the reply to the coordinator's stated picks, the sheet's proposal in both (S5-Q5: no offline control for L2; S5-Q8: an interruptible sleep loop with a guard at 1380 s and the LT-3 window of 1100 to 1380 s); 12 (t) (5) is removed and the departure from plan line 320 is D-17. A `handoff: rejected` line after V-5g or V-6, and an absent `ck-failures.json` at V-7, are now Stops; 12 (r) keeps only the optional copies. L2-8 copies the survivor folder by default from its fixed path; any other path only on the owner's word, after a strict check. Every L2 Stop has one order, and the R-6 Stop path is its own paragraph (R-6c), with the canaries and the listener. Lines 1 to 178 keep their v7 numbers (only lines 1, 5 and 6 changed, in place). **Note on stale gate text:** the state columns of LG-1 (line 31), LG-3 (line 33) and LG-10 (line 40) still say "not done" or "not drafted"; drafts now exist (the G3 reading guide and static test in `~/ck-h12/g3-2026-12-25/`, the `O3_SPEC.md` amendments in `~/ck-h12/o3-amend-2026-12-25/`), none of them approved by the owner; the rows are not edited because the G3 reading guide draft quotes them by line. **What changed in v7 (the list is `~/ck-h12/runbook-v7-2026-12-25/CHANGELOG.md`, the diff `~/ck-h12/runbook-v7-2026-12-25/v6_to_v7.diff`).** The two blockers of the v6 check were fixed: the SC-5 copy now takes the whole `out/app/test-results` folder (the parent that L2 also attacks), with an existence check, a recursive listing written to a per-run file and a comparison of the copy against it; and the `out/app` copy is made on every Stop path of sections 4 and 5 and of R-6, not only when no counts were taken. The ten should-fix items and the trivially correct nits were applied (see the changelog for the ones that were not). Four runbook additions from the draft test sheet 5 (`~/ck-h12/sheet-live-2026-12-25/SHEET_5_LIVE_TESTS_DRAFT.md`) were added: the listing of the parent folder (it is the SC-5 listing), a second L2 run LS with its own probe file, the copy of the survivor's log folder, and the coordinator's reading of the copied build log in the OD9 runs. **The owner answered the sheet's twelve questions on 2026-12-25 but has NOT approved the sheet; every step that comes from it depends on that approval** (section 6). Lines 1 to 178 keep their v6 numbers (the G3 reading guide draft cites lines 31, 33 and 34); later lines have moved. **What changed in v6 (the list is `~/ck-h12/RUNBOOK_v6_CHANGELOG.md`, the diff `~/ck-h12/RUNBOOK_v5_to_v6.diff`).** Only citations of lines of `~/SESSION_HANDOFF_AGENT_BUILDING.md` were corrected, plus this paragraph and the version labels: an edit of handoff item 42 added one line at 06:19 UTC, after v5 was written and before it was committed, so the cited lines 613, 638, 694 to 701 and 595 are now 614, 639, 695 to 702 and 596 (the citations of lines 209, 213, 226 to 245 and 440 are before the edit and hold; the cited status doc and plan lines were re-checked by an independent pass and hold; the v6 check found two exceptions: handoff line 613 in section 9 was missed (now 614), and status line 805 changed in place in `c22dcea` after v6, so the quote in 12 (k) was renewed in v7). Version 5 (`~/ck-h12/RUNBOOK_DRAFT.v5.frozen.md`, sha256 `3be022e328f20994a316c15fb472be751c99aa2f97338c90dc33c7918edc1d50`) is the committed `098888d`. v4 and v5 had no independent verification of their own; v6, v7, v8, v9, v10, v11, v12 and v13 each had one (above); v14 has had none. Line citations into the handoff move whenever that file is edited above them: re-check them with `sed -n <line>p` before relying on them.
- **What changed in v5 (one paragraph; the list is `~/ck-h12/RUNBOOK_v5_CHANGELOG.md`, the diff `~/ck-h12/RUNBOOK_v4_to_v5.diff`).** Every owner copy of `testDebugUnitTest` (the `outapp-<run>` copies, SC-5 and the Stop paths that use it) is now a `sudo cp -a` followed by `sudo chown -R vboxuser:vboxuser`, because `testDebugUnitTest/binary/results-generic.bin` is mode 600 owned by `ckrunner` (read on the live disk) and a plain `cp -r` by the owner fails on it; U-27 is resolved (negatively, then fixed this way); the other places where the owner reads files under `out/app` or `results/` were checked and need no change.
- **What changed in v4 (one paragraph; the line-by-line list and the table of every build run are in `~/ck-h12/RUNBOOK_v4_CHANGELOG.md`, the text diff is `~/ck-h12/RUNBOOK_v3_to_v4.diff`).** A second pass through section 9 after a re-install uses `rollback2` names; a re-install suffixes every section 5 file name that is written or read, with an `ls` precheck; the short cleanup SC now reaps, checks the run folder and, when the run folder lacks the results (rc 124, `RUNNER REFUSED`, any L2 run, any Stop), copies `out/app/test-results/testDebugUnitTest` to `~/ck-h12/live/outapp-<run>` before anything is deleted; U-26 is answered by the code and removed; the V-5g and V-6 Stops cover a missing `exit=` line; the three placement `cp` lines are preceded by a `sha256sum` check; D-2, D-13, 12 (k) and the section 4 Stop path were corrected; the nits were applied.
- **What changed in v3 (kept;  the line-by-line list is `~/ck-h12/RUNBOOK_v3_CHANGELOG.md`, the text diff is `~/ck-h12/RUNBOOK_v2_to_v3.diff`).** The two blockers of the re-verification were fixed: a cleanup (R-6c) now follows the rollback builds before any `ck_run.sh` run in section 9, and a re-install after a drill writes every section 5 file with the suffix `-reinstall` so that no first-install evidence is overwritten; a short cleanup SC now follows every `ck_run.sh` run in sections 6, 7 and 9. The 13 should-fix items were applied (tags and ids, the Stop path of section 4, P-10 moved to I-pre, the evidence-copy names, a third terminal for the worker check, a positive control for the rollback listener check, `tee` of the counts, the approval boundary 4b for the re-install, the section 12 additions (j) to (q)) together with the nits.
- **What changed in v2 (kept from the previous version; list `~/ck-h12/RUNBOOK_v2_CHANGELOG.md`, diff `~/ck-h12/RUNBOOK_v1_to_v2.diff`).** The verifier's corrections E1 to E30 and the lists B and C were applied, except where noted in the changelog. The main changes: the cleanup of the shared `out/app` moved to the end of section 5, with the evidence copies first, so that no `ck_run.sh` run happens while hidden-test output is still there; the gates were renamed LG-1 to LG-13 (they clashed with the plan's G0 to G5); a precheck protects the `.pre-h12` backup from being overwritten; the candidate's hash is checked by the owner around the install; the rollback of the repository copy is one line from commit `f6b6279`; the rollback drill is required unless the owner waives it; missing folder, evidence copies, explicit commands and Stop lines were added; the owner-approval boundaries are explicit; and section 12 lists the questions that only the owner can rule on.
- **What H12 is here:** installing the structured-failure listener (the second `allprojects` block) into the root-owned init file `/media/temp_storage/strongbox-build/redirect-build.init.gradle`, then proving it live and proving the rollback.
- **Who does what.** Every root step is a line the OWNER runs with sudo. The coordinator installs nothing. Tags: `[OWNER, root]` the owner runs it with sudo (or `sudo -u ckrunner`); `[OWNER]` the owner runs it without sudo; `[COORDINATOR, read-only]` the coordinator reads a file or runs a read-only command.
- **Format of a step.** One command per block, never chained with `&&` or `;`. After each step: Expect (the output), Stop (what to do on a difference). On every Stop: stop, tell the coordinator, do not continue. The plan's own lines end in `&& echo same`; here `cmp` is used alone: it prints nothing when the files are equal (section 11.3, D-3). Where a source line is itself a compound line (the `for` loop of V-5e, the `until` loop of R-6, the `sh -c "..."` strings), it is copied as the source has it and marked.
- **Gradle runs** end in `< /dev/null` (handoff section 17 item 2, `SESSION_HANDOFF_AGENT_BUILDING.md` lines 695 to 702). Under `sudo -u ckrunner`, run `cd /tmp` first (item 5). The coordinator reads result files itself instead of asking for pasted output (item 3) and checks each step's files before giving the next commands (item 4). The stop point is stated once (item 6): see the end of section 1.
- **Order, quoted from the spec.** `sep/docs/h12/H12_SPEC.md` line 190 (section 12, "Landing gate before any root install"): "Before the install: items (1) to (4) and R22 (the exact combined candidate in a real build)." and "items (5) and (6) come AFTER the install, with the rollback ready and before H12 is closed or the listener is used generally". So: sections 1 and 2 (the gates and the preflight) and section 3 (the backup) before the root install, which is the first install line of section 4 (I-1); the rest of section 4 and sections 5 to 9 after it; section 10 closes.
- **Q12 reopens at the install** (section 10, step F-1). The coordinator does not close it.
- **Sources read (all under `/home/vboxuser`):** `toolchain/sep/docs/H12_O2_PLAN.md` (446 lines; identical to `~/H12_O2_PLAN.md`), `toolchain/sep/docs/h12/H12_SPEC.md` (207 lines), `toolchain/sep/docs/h12/advisor/FACTCHECK_PLAN_STALENESS_2026-12-25.md`, `toolchain/sep/docs/h12/advisor/RUNBOOK_VERIFICATION_2026-12-25.md`, `toolchain/sep/docs/O3_SPEC.md`, `toolchain/sep/docs/H11_DECISIONS.md` (decisions 43, 51, 52), `toolchain/sep/docs/REVIEW_AND_STATUS.md` (sections from line 751), `SESSION_HANDOFF_AGENT_BUILDING.md` (sections 7, 8, 17), `ck-o3-iso/phaseC/PHASE_C_INSTALL.md` (438 lines), `toolchain/sep/ckrunner/ck-run-gradle`, `toolchain/sep/ckrunner/ck-structured-failures.init.gradle`, `toolchain/sep/runner/ck_run.py`, `toolchain/sep/runner/handoff.py`, `toolchain/sb_build.sh`, `ck-h12/drafts/`, `toolchain/sep/docs/h12/experiments/od9-baseline/`. Some facts below were read from the live disk on 2026-12-25 (modes, `df`, `cmp`, `sha256sum`); they must be read again at run time (section 2).
- **Values read from the disk on 2026-12-25 (not from a document):**
  - the installed init file is `root:root 644`, sha256 `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1`, equal to `~/toolchain/redirect-build.init.gradle` and to `~/ck-h12/drafts/base-redirect-build.init.gradle` (34 lines); that hash is also the blob of `git show f6b6279:redirect-build.init.gradle`;
  - the candidate `~/ck-h12/drafts/redirect-build.init.gradle` is 330 lines, sha256 `ba81e339bde23a903715b1da980f6e4b9efef8473979baac50f4554644cfa19b`; its first 34 lines equal the installed file, line 35 is empty, lines 36 to 330 equal `sep/ckrunner/ck-structured-failures.init.gradle` (295 lines, sha256 `9ce305fd63f97d3535c873be89aef5dfe5744fba2dfbaaefc495b78a33ec0179`);
  - `/usr/local/bin/ck-run-gradle` equals `sep/ckrunner/ck-run-gradle` (`cmp`), `root:root 755`;
  - `/opt/ck-testjvm/backup/` holds `ck_grants.h.2026-12-17`, `ck-run-gradle`, `redirect-build.init.gradle` (the PRE-O3 file, sha256 `63bfbdfc...`) and `redirect-build.init.gradle.2026-12-17` (sha256 `2603275c...`, the copy from before the comment edit of decision 49; also NOT the current O3 file); there is no `.pre-h12` file yet;
  - `df` of `/media/temp_storage`: 2659M available (`df -h` shows `2.6G`), 53 percent used; `pgrep -u ckrunner | wc -l` gave 0; `~/ck-h12/live/` does not exist yet; `~/agent-ws/ck-test/app/src/test/java/com/example/agent` does not exist (it is the `new_file_roots` entry of `ck-test` in `sep/roles.json` line 74); `~/toolchain` HEAD was `6a531e3`, with modified tracked files (three on the later read: `sep/acceptance/mutation/h12_ci.py`, `sep/docs/REVIEW_AND_STATUS.md`, `sep/docs/h12/advisor/ADVISOR_MUTATION_LEVELS_2026-12-25.md`); on the v7 read (2026-12-25) HEAD is `c22dcea` and the one modified tracked file is `sep/docs/LIVE_HOOK_CHECK.md`; re-read at run time.

## 1. Gates before any root step

The gate names LG-1 to LG-13 ("landing gate") are this runbook's own; they are NOT the plan's gates G0 to G5. Nothing in sections 3 and 4 is run until every row here is checked and the owner says so. The coordinator keeps the evidence in the place named.

| # | Gate | Evidence needed | Where it will be found | State on 2026-12-25 (from the sources) |
|---|---|---|---|---|
| LG-1 | The owner reads the listener (gate G3 of the plan, `H12_O2_PLAN.md` line 295: "The owner reads the listener and the candidate init file.") | The owner's word that the reading is done. The review order of spec OD7 (`H12_SPEC.md` line 141) names `init.gradle` line numbers of the BRANCH file (183 lines, spec line 23); the shipped file is now 295 lines, so those numbers no longer apply (section 11.2, U-18). | The coordinator prepares a reading guide for the current 295-line file (`REVIEW_AND_STATUS.md` line 805 lists "gate G3 reading guide" as work still to do). | Not done. |
| LG-2 | The owner reads the candidate init file | The owner's word. The candidate is the installed file plus the listener, two top-level `allprojects` blocks, per `H12_SPEC.md` line 54 and `REVIEW_AND_STATUS.md` line 779. The coordinator shows the diff (step P-6). | `~/ck-h12/drafts/redirect-build.init.gradle` | Not done. |
| LG-3 | A static structure test of the candidate, approved by the owner first (plan Phase 1 step 4, `H12_O2_PLAN.md` line 273: "with an owner-approved static test of that structure") | The approved test text; its run output. What it should check is in `H12_SPEC.md` line 54 (the listener is a SECOND block, after O3's block, so its `return` cannot end O3's closure) and risk 2 (line 83). | Nowhere yet: `REVIEW_AND_STATUS.md` line 779 says "No static-structure test for gate G3 has been written". | **UNKNOWN: the test does not exist and no wording is approved** (U-1). |
| LG-4 | R22: a real build of the EXACT combined candidate, including a run with the configuration cache requested that shows O3 is not skipped (`H12_SPEC.md` line 183). Done by the owner, in a throwaway tree, outside the wrapper; "this tests the structure and the early `return`, not the O3 launcher" (line 183). | The throwaway tree, the commands, both outputs. | `~/ck-h12/live/r22/` (to be made; outside git). | Partly done by the coordinator on 2026-12-25 (`REVIEW_AND_STATUS.md` line 779: `help` runs with the candidate and a second `--configuration-cache` run reuses the cache; the build exits 1 because the O3 redirect puts the build folder where the checking user cannot write the problems report). That is not R22: no test task ran and nothing showed O3 is not skipped. R22 cannot go through the wrapper (`ck-run-gradle` line 62 always adds `--no-configuration-cache`), nor through `sb_build.sh` (line 21 calls the wrapper) nor `ck_run.sh` (`ck_run.py` line 297 calls `sb_build.sh`). **UNKNOWN: the method and the observable that proves "O3 is not skipped"; the owner rules (section 12 (a), U-2).** |
| LG-5 | Landing-gate item 1: a fault-isolated, bounded listener with real behavioural tests (R10, R11) (`H12_SPEC.md` line 190) | A run of the suites on the landing tree BEFORE the install (LG-13 first). Plan Phase 5 step 0 (`H12_O2_PLAN.md` line 321) is a separate, LATER rerun (section 10, F-4), not this evidence. Recorded: `test_h12_listener_harness` 172 (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 50), not re-run here. R10 also asks for "real-Gradle tests that throwing getters, serializer failures, callback failures and adverse write conditions leave test outcomes unchanged" (`H12_SPEC.md` line 171); the harness uses fake objects (OD7.1). | The raw logs of the pre-install run (location chosen by the owner at LG-13). | Recorded only. **UNKNOWN: the real-Gradle evidence for R10; name it or state that it is missing** (U-24). |
| LG-6 | Landing-gate item 2: explicit task and run association, conservative duplicate handling, the documented suite limitation (R5, R7, R8, R9) | `test_ck_structured` (209 recorded) and `test_handoff` (52 recorded) on the landing tree, in the same pre-install run. | Same; `sep/docs/h12/R24_PINS.md`. | Recorded only. |
| LG-7 | Landing-gate item 3: one authoritative OD5 trigger specification (R13) | Spec section 11 truth table is the single authority (`H12_SPEC.md` line 174); `test_h12_report_line` (92 recorded). | Same. | Recorded only. |
| LG-8 | Landing-gate item 4: merged-renderer H10 compatibility across text, record and mixed paths, THEN the agreed mutation runs (`H12_SPEC.md` line 190) | `test_h12_h10_compat` (126 recorded). The H10 round-3 mutants on the merged tree: 37 of 37 killed, run #1 of `ci/mutation-h10-merged` at `53f886e` (`REVIEW_AND_STATUS.md` line 789). The merged-tree real-Gradle and `h10real` result (`ci/merged-h12`; `REVIEW_AND_STATUS.md` lines 759 and 793). The H12 mutation run on `ci/mutation-h12` (pushed as `62fbdf7`, `REVIEW_AND_STATUS.md` line 797): not observed when the status was written. The H-2 / R4 / R25 expectation changes (`H12_SPEC.md` lines 79, 186) go through a sheet; their status is not verified here. | Artifacts come from the owner. | **H12 mutation result: not read** (U-11). |
| LG-9 | The owner's ruling on the mutation result. Owner ruling of 2026-12-25 (`REVIEW_AND_STATUS.md` line 795): bar A, B per mutant, C rejected; "We are not removing any mutants at this stage if designer argued them as equivalent. Each mutant needs individual examination by either me or an agent." `unclear` counts as survived (OD7.3, `H12_SPEC.md` line 135). OD7 bar: 100 percent of non-equivalent mutants in the critical areas, at least 90 percent elsewhere (line 74). | A per-mutant examination record with the owner's or an agent's verdict; the owner's ruling that the bar is met. | `sep/docs/h12/` (to be written). | Not done. |
| LG-10 | The three `O3_SPEC.md` amendments (OD8, `H12_SPEC.md` line 143): J16 (spec line 94 says "the H12 listener is NOT part of this install"), the install sentence (line 200), answer 14 (line 241: "separate: the O3 install does not carry the H12 listener"). | A diff the owner approves. The wording is not drafted (`REVIEW_AND_STATUS.md` line 805). The spec does not say whether they are made before or after the install (U-10). **Placing the diff approval before the install is this runbook's own proposal, not a spec requirement**, so the documents are not wrong while the listener is live. | `sep/docs/O3_SPEC.md` | Not done. |
| LG-11 | Two install-time checks added by the coordinator, NOT ruled on by the owner (`H12_SPEC.md` line 143): (a) nothing in O3's block or elsewhere realizes Test tasks eagerly (for example `tasks.all {}`) before the second block attaches; (b) `timeout.convention(...)` collides with no timeout or convention that O3 or Gradle 9.3.1 sets. Also the Gradle 10 deprecation notice must be identified before the install (`H12_SPEC.md` line 202, item 6). | The coordinator's reading of the candidate; the owner decides whether they are required. | In the LG-2 reading. | Partial answers from the verifier: (a) the candidate uses only `tasks.withType(Test).configureEach` (candidate lines 13 and 93), no `tasks.all`, `whenTaskAdded` or `getByName`; AGP and the app's build scripts were NOT checked. (b) the O3 block sets no timeout (installed file lines 10 to 34); `~/CipherKey1/app/build.gradle.kts` (working tree, not `747ed8f`) contains no `timeout`; at `747ed8f` (the revision the runner builds, `sep/manifests/ck-test.json` `rev`), `git show 747ed8f:app/build.gradle.kts` and `git show 747ed8f:build.gradle.kts` contain none of `timeout`, `tasks.all`, `whenTaskAdded` or `withType<Test>` (read for v7); Gradle 9.3.1's own convention was NOT checked. **UNKNOWN: the rest** (U-25). |
| LG-12 | Owner rulings still open that touch landing: the five port-check points (`REVIEW_AND_STATUS.md` line 801); the inconsistency between spec section 7 step 5 "Done means" (line 57) and landing-gate items 5 and 6 (line 190) (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 89; `REVIEW_AND_STATUS.md` line 805); and the pre-existing wrapper line `rm -rf -- "$BUILD/out/app/test-results"` (`ck-run-gradle` line 46) that has no check that `out` and `out/app` are real folders, "the owner decides if it is worth a wrapper change (a root install)" (`H12_SPEC.md` line 205, section 13 item 9). | The owner's rulings (section 12). | `REVIEW_AND_STATUS.md` lines 801 and 805. | Open. |
| LG-13 | The owner's word that the machine is free (plan Phase 1 step 5, `H12_O2_PLAN.md` line 274) before any local suite run. | The word. | The owner. | Open. |

**The stop point and the approval boundaries.** Nothing from section 3 on is started until the owner has said, in his own words, that gates LG-1 to LG-13 are passed. The owner's approval is needed again, explicitly, at each of these boundaries (the owner rule is that the owner approves each gate):
1. before section 3 (the backup, which leads to the install);
2. before section 6 (L2);
3. before section 7 (the OD9 runs);
4. before section 9 (the rollback, including the drill);
4b. before the re-install after a drill (sections 4 and 5 again; section 3 is not repeated);
5. before the F-2 commit;
6. before any push.

At each boundary the coordinator states what was done and what comes next, and waits for the owner's word. Nothing is pushed without it.

## 2. Preflight [read-only checks]

All steps `[OWNER]` unless marked. Source for the set: `H12_O2_PLAN.md` lines 297 to 300 and `PHASE_C_INSTALL.md` lines 19 to 26.

**P-1 [OWNER] No build is running.** `PHASE_C_INSTALL.md` line 19: "No build may be running."

```
pgrep -u ckrunner | wc -l
```

Expect: `0`. Stop: any other number.

**P-2 [OWNER] The installed init file equals the repository copy.** (`H12_O2_PLAN.md` line 298.)

```
cmp ~/toolchain/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output. Stop: any output.

**P-3 [OWNER] The installed wrapper equals its source.** (`PHASE_C_INSTALL.md` line 23.)

```
cmp ~/toolchain/sep/ckrunner/ck-run-gradle /usr/local/bin/ck-run-gradle
```

Expect: no output. Stop: any output.

**P-4 [OWNER] The installed init file is root-owned, mode 644.**

```
stat -c '%U:%G %a' /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: `root:root 644`. Stop: anything else.

**P-5 [OWNER] The launcher home is still the one the init file names.** The O3 block names `/opt/ck-testjvm/jhome/bin/java` (candidate file, O3 block).

```
stat -c '%U:%G %a' /opt/ck-testjvm/jhome/bin/java
```

Expect: `root:root 755` (read on 2026-12-25 from the disk; no document gives this mode). Stop: anything else.

**P-6 [COORDINATOR, read-only] The candidate is exactly the installed file plus the listener.** The coordinator runs three read-only commands and reads the output. (a) `sha256sum` of the candidate: expect `ba81e339bde23a903715b1da980f6e4b9efef8473979baac50f4554644cfa19b`. (b) `cmp` of the first 34 lines with the installed file. (c) `diff` of lines 36 to 330 with `sep/ckrunner/ck-structured-failures.init.gradle`. Stop: any difference not explained by an edit the owner approved after LG-2. If the candidate changed, LG-1 to LG-4 are repeated for the new file.

**P-7 [OWNER] Disk space.**

```
df -h /media/temp_storage | tail -1
```

Expect: the line for the build disk (on 2026-12-25 the owner would see `2.6G` available, 2659M). The floor: "at least 1.5 GB free on the build disk before any traced run" (`H12_SPEC.md` line 145; the same figure is in `PHASE_C_INSTALL.md` line 236). The spec names a TRACED run, but the OD9 row (`H12_SPEC.md` line 76) says "disk at least 1.5 GB free first" for the whole OD9 scope, so the floor is applied to every live build. Stop: under 1.5 GB free. Repeat the `df` before every build (V-5g, V-6, L2-3, L2-7, O-A1, O-B1, R-6a, R-6b, R-8, and V-5g and V-6 again on a re-install).

**P-8 [OWNER] The folder for output that names hidden tests.** Every step below that produces output naming hidden tests keeps it in `~/ck-h12/live/`, outside git (`H12_O2_PLAN.md` line 312). The coordinator does not copy such output into any repo file, any agent workspace or any message to an agent. The mode of the folder is an owner ruling (section 12 (f)); the proposed command makes it private:

```
mkdir -m 700 ~/ck-h12/live
```

Expect: no output. Stop: an error other than "File exists".

```
stat -c '%U:%G %a' ~/ck-h12/live
```

Expect: the owner's user and group and `700`. Stop: anything else (if the folder already existed, "File exists" does not prove the mode).

**P-9 [COORDINATOR, read-only] State of the repository at the install.** `git -C ~/toolchain status --short` and `git -C ~/toolchain log --oneline -1` are read and recorded in `~/ck-h12/live/`. The port is on `origin/main` at `b3a0434`; later local commits are history on `ci/mutation-h10-merged` and `ci/mutation-h12` (`REVIEW_AND_STATUS.md` lines 771 to 773 and 797). The owner says which commit is the landing tree.


## 3. Backup

**Approval boundary 1:** the owner has said that LG-1 to LG-13 are passed and that section 3 may start.

The backup is its own file. `/opt/ck-testjvm/backup/redirect-build.init.gradle` is the PRE-O3 file; restoring it would remove O3 (`H12_O2_PLAN.md` line 228; spec line 56). Never restore from it, nor from `redirect-build.init.gradle.2026-12-17` (sha256 `2603275c...`, the copy from before decision 49's comment edit). Recovery copies of the O3 file exist if the backup is ever damaged: `git -C ~/toolchain show f6b6279:redirect-build.init.gradle` and `~/ck-h12/drafts/base-redirect-build.init.gradle`, both sha256 `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1`.

**B-0 [OWNER] Precheck: the backup must not exist yet.** After I-1 a second B-1 would replace the O3 backup with the listener file.

```
ls -l /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12
```

Expect: `No such file or directory`. Stop: the file exists (do not run B-1; tell the coordinator).

**B-1 [OWNER, root]** Copy the installed file, keeping its mode and times (`H12_O2_PLAN.md` line 302; spec line 56 gives the target name). **B-1 is never run again after I-1, including on a re-install after the drill.**

```
sudo cp -p /media/temp_storage/strongbox-build/redirect-build.init.gradle /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12
```

Expect: no output. Stop: any error.

**B-2 [OWNER]** The backup equals the installed file.

```
cmp /media/temp_storage/strongbox-build/redirect-build.init.gradle /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12
```

Expect: no output. Stop: any output.

**B-3 [OWNER]** Owner and mode of the backup.

```
stat -c '%U:%G %a' /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12
```

Expect: `root:root 644` (`cp -p` keeps the mode of the source, which P-4 showed). Stop: anything else.

**B-4 [OWNER]** The backup is the O3 file, not the pre-O3 file.

```
sha256sum /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12
```

Expect: `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1` (read on 2026-12-25). The coordinator writes the hash into `~/ck-h12/live/`. Stop: a different hash.

**B-5 [COORDINATOR, read-only]** Check that `~/toolchain/redirect-build.init.gradle` still equals the backup, because the rollback restores the toolchain copy too. Do not delete `.pre-h12` until the owner closes H12.

## 4. Install

**I-pre [OWNER] (after B-4, before I-0) The rollback is ready.** Ready means: the rollback steps of section 9 are in front of the owner and the backup of section 3 exists and is verified (B-2 to B-4). (This was P-10 in v2.) On a re-install (A-3) B-2 to B-4 are run again first; they are read-only. Stop: any of B-2 to B-4 missing or failed: do not install.

**Rule for the whole of sections 4 to 8:** no agent role runs `ck_run.sh` from I-1 until the owner's decision at A-4 (spec line 190: not "used generally" before items 5 and 6). On any Stop from I-1 to the end of section 5: run no build and no `ck_run.sh`. On the owner's word, in this order: reap and `pgrep` = 0; V-5j only if V-5d was started; V-5k only for the canaries that were placed; then rule CB (compare before delete, section 5, after its first paragraph) for the build log `build-o3-full.log` and `results/o3-full`, with this attempt's copy names (`build-e10.log` and `build-probe.log`, `results-e10` and `results-probe`, each with this attempt's suffix: `-reinstall` on a re-install, A-3; on a retry `-retry`, `-reinstall-retry`, `-retry2` and so on, see below); no `cp` line of V-5i2 or V-7b is run on this path, and whether a build printed its `exit=` line decides nothing; a source that matches none of its copies is kept by CB-2 under a new `kept-<N>` name, and CB-2 then Stops; whenever `/media/temp_storage/strongbox-build/out/app/test-results` exists (SC-5's `ls -ld` shows it; SC-5 records an absence itself), first the SC-5 copy steps with `<run>` = `stop`, whether or not counts were taken (the destination is `~/ck-h12/live/outapp-stop`, `outapp-stop-reinstall` on a re-install, `outapp-stop` with the retry's suffix on a retry, see below: the `ls` precheck, the listing, `sudo cp -a`, `sudo chown -R -h`, `ls -laR`, its CB comparison; a name that exists is not reused; if the Stop came before the first build of this attempt (V-5g), the folder still holds the results of an earlier run, on 2026-12-25 those of 2026-12-20, and the coordinator labels the copy "not from this install" in his report of the Stop); then C-0, C-0b, C-1 and C-4; C-2 and C-3 only if `ck-run/o3-full` exists; C-5 only for the files those runs wrote and for the `kept-<N>` names that CB-2 made; then the rollback R-1 to R-5. A CB-2 Stop ends this path where it fires; on the owner's word the path resumes there, with CB-1. `ck_run.sh` stays forbidden until the owner says otherwise.

**A retry after this rollback** needs the owner's word; the owner says again that section 4 may start. If an R-6 run before the retry (see below) ended with the kill of R-6k, R-6k's rule comes first: no build until the owner has ruled on that kill; his word that section 4 may start does not by itself lift it. Section 3 is not repeated (B-0 would Stop on the existing `.pre-h12`, and B-1 never runs again); I-pre re-runs B-2 to B-4 (after R-1 the installed file equals the backup again). Every file name written or read in section 5, and the `outapp-stop` name, gets the suffix `-retry` appended to the names the stopped attempt used: a retry of the first install uses the ten names of A-3 with `-retry` in place of `-reinstall` (`probe-h12-retry.log` and so on, the two `diff` second arguments and the C-5 list included); a retry of a re-install uses `-reinstall-retry`; a further retry uses `-retry2` in place of `-retry` (`-reinstall-retry2` for a second retry of a re-install), and each retry after that raises the number (`-retry3`, and so on). The Stop-path copy of a retry is `outapp-stop` with the same suffix (`outapp-stop-retry`, `outapp-stop-reinstall-retry`, `outapp-stop-retry2`, `outapp-stop-reinstall-retry2`). Before V-5g the coordinator [COORDINATOR, read-only] checks with the `ls` line of A-3, with those names, that none of them exists (Expect: one `No such file or directory` line per name; Stop: any name listed). Whether R-6 is run on the restored file before the retry is the owner's ruling (section 12 (s)); this runbook does not decide it. If it is run there, its names use `rollback-retry` in place of `rollback` (`rollback-retry-probe.log`, `rollback-retry-probe.tests`, `rollback-retry-probe.counts`, `results-rollback-retry-probe`, `build-rollback-retry-probe.log`, `e10-rollback-retry.log`, `e10-rollback-retry.tests`, `e10-rollback-retry.counts`, `results-rollback-retry-e10`, `build-rollback-retry-e10.log`, and `outapp-rollback-retry-stop` on a Stop); for any other retry the retry's own suffix takes the place of `-retry` in these names (`rollback-reinstall-retry`, `rollback-retry2`, `rollback-reinstall-retry2`, and so on, for example `rollback-retry2-probe.log` and `outapp-rollback-retry2-stop`), so that a later drill can still use the `rollback` names and no earlier retry's names are reused. Before that R-6 the coordinator [COORDINATOR, read-only] checks with `ls` that none of these names exists (Expect: one `No such file or directory` line per name; Stop: any name listed).

**I-0 [OWNER] The candidate is the file the owner approved.** The candidate is user-writable, so its hash is checked immediately before the install.

```
sha256sum ~/ck-h12/drafts/redirect-build.init.gradle
```

Expect: `ba81e339bde23a903715b1da980f6e4b9efef8473979baac50f4554644cfa19b`, or the hash the owner approved at LG-2 if the candidate changed. Stop: any other hash.

**I-1 [OWNER, root]** Install the candidate. Plan line 304 (the same form as `PHASE_C_INSTALL.md` line 302).

```
sudo install -o root -g root -m 644 ~/ck-h12/drafts/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output. Stop: any error. If the owner is unsure whether it ran, go to I-1b before anything else.

**I-1b [OWNER]** The installed file is the approved one.

```
sha256sum /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: the same hash as I-0. Stop: any other hash.

**I-2 [OWNER]** Put the same file into the repository working tree (plan line 305). It is a change in the working tree only; it is committed at the gate commit (section 10) on the owner's word.

```
cp ~/ck-h12/drafts/redirect-build.init.gradle ~/toolchain/redirect-build.init.gradle
```

Expect: no output. Stop: any error.

## 5. Verification L1 (J18 probe, counts, E10)

**One rule, stated once:** no `ck_run.sh` command (by the owner, a role or the coordinator) runs until the cleanup at the end of this section is done, because `sb_build.sh` puts the output of every test, hidden ones too, into the shared `out/app`, which unrestricted ck-test code could read (`PHASE_C_INSTALL.md` lines 78 and 321: "run no `ck_run.sh` command until the cleanup at the end"). The evidence is copied to `~/ck-h12/live/` BEFORE each later run deletes it: `copy_results` deletes `results/o3-full` before each copy (`handoff.py` lines 50 to 51) and `ck-run-gradle` line 46 deletes `out/app/test-results` before each test run; `sb_build.sh` line 17 removes the build log of the same name (`rm -f "$log"`).

**Rule CB: compare before delete (one rule for every step that removes evidence).** None of the sources in the table below is deleted, and no build is started that replaces it, until it has been compared with its copy. The comparison is what decides; the destination name and whether a build printed its `exit=` line do not. The copies this rule governs (V-5i2, V-7b, SC-5, L2-8 and CB-2's `kept-<N>` copies, with the `.diff.txt` file of CB-2) are made only to a name that an `ls` precheck has just shown absent: never `cp` onto an existing name, never `cp -r` into an existing folder, never `>` onto an existing name. (The logs and reports that other steps write with `>` or `tee`, and their prechecks in A-3, A-4 and section 4, are not changed by this rule.)

| Source | Owner and mode | Its copies (the attempt's names) | Comparison (one line per copy) | Steps that delete or replace it |
|---|---|---|---|---|
| the build log `/media/temp_storage/strongbox-build/build-o3-full.log` | the owner (`sb_build.sh` line 17 makes it with the owner's redirect; `build-h12-base.log` is `-rw-rw-r-- vboxuser ckbuild` on 2026-12-25) | V-7b's `build-e10.log`, then V-5i2's `build-probe.log`; a `kept-<N>-build-o3-full.log` made by CB-2 | `cmp /media/temp_storage/strongbox-build/build-o3-full.log ~/ck-h12/live/<copy>` | C-3; the next `sb_build.sh` (line 17) |
| `/media/temp_storage/strongbox-build/results/o3-full` | the owner; folder `drwxr-s---`, files `-rw-r-----` (`handoff.py` lines 40 and 53; `results/h12-base` read on 2026-12-25), so no sudo | V-7b's `results-e10`, then V-5i2's `results-probe`; a `kept-<N>-results-o3-full` | `diff -rq --no-dereference /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/<copy> 2>&1 \| wc -l` | C-3; the next `sb_build.sh` (line 25: `handoff.py` lines 50 and 51 remove it first) |
| `/media/temp_storage/strongbox-build/out/app/test-results`, where SC-5 copies it | `ckrunner:ckbuild`; `testDebugUnitTest/binary/results-generic.bin` is mode 600 (SC-5), so the comparison needs sudo | SC-5's `outapp-<run>`; a `kept-<N>-outapp-<run>` | `sudo diff -rq --no-dereference /media/temp_storage/strongbox-build/out/app/test-results ~/ck-h12/live/<copy> 2>&1 \| wc -l` | C-1 (in SC-6 and on the Stop paths); the next test run (`ck-run-gradle` line 46) |
| `/media/temp_storage/strongbox-build/tmp/worker/h12-survivor` (LS, L2-8) | `ckrunner`, mode 700 (sheet section 6.1), so sudo | L2-8's `survivor-l2s`; a `kept-<N>-survivor-l2s` | `sudo diff -rq --no-dereference /media/temp_storage/strongbox-build/tmp/worker/h12-survivor ~/ck-h12/live/<copy> 2>&1 \| wc -l` | the next test run (`ck-run-gradle` lines 54 to 58) |

The attempt's names: as written in section 5 on a first install; with `-reinstall` on a re-install (A-3); in the retry forms of section 4 (line 181); in R-6 the `rollback` names (R-6a, R-6b), `rollback2` on a second pass (A-4) and the retry forms of line 181; `outapp-<run>` and `survivor-l2s` with the suffixes that SC-5 and L2-8 give them. The `kept-<N>` names carry no suffix: CB-2 picks a number that is not in use.

**CB-0 [OWNER]** Before any comparison, nothing may still change a source. Normally the build terminal has returned to its prompt; a running `sb_build.sh` still writes the log and, at line 25, replaces `results/o3-full`. On the Stop paths (line 179, R-6c, the L2 Stop order and SC after a run that stopped) the owner runs the line below first; it also settles the question when the build terminal or the session was lost:

```
pgrep -f sb_build.sh | wc -l
```

Expect: `0`. Typed in a terminal, the line does not count itself: `pgrep` leaves out its own process, and the shell's command line does not contain the name (checked with a dummy `sb_build.sh` in the scratchpad on 2026-12-25: `1` while it ran, `0` before and after). Stop: any other number (an `sb_build.sh` is still running). On the paths that reap before CB (line 179, R-6c, SC, L2-8), their `pgrep -u ckrunner | wc -l` has just given `0`. At V-5i2 and V-7b, which come before any reap and right after the owner has read the build's `exit=` line, the returned build terminal is the check: Gradle ran with `--no-daemon` (C-0b), and at V-5i2 the V-5d listener, a `ckrunner` process, is still running by design and writes none of these sources.

**CB-1 [OWNER]** For each source in the table that the next step would delete or let a build replace, if it exists (`ls -1d` of it shows it; a source that prints `No such file or directory` needs nothing), run the table's comparison against each of its copies in turn, in the order of the table, until one matches. Expect: no output from `cmp`, the count `0` from the `diff` line. One matching copy is enough: the source may then be deleted. A copy that does not exist, or is a file where a folder is expected, makes `cmp` print an error and the `diff` line a count above 0, so it does not match. Read the printed output, never `$?`: `cmp` exits 1 or 2 on a difference or an error, and the status of the `diff` line is that of `wc` (always 0). `2>&1` counts `diff`'s and `sudo`'s error messages with the rest, so an error can never look like a match; in the sudo lines it only merges the two streams in the owner's shell and writes no file.

**CB-2 [OWNER] A source that matches none of its copies** (or has none) is not deleted; the step that would delete it is not run. Instead:
1. Choose the name: `ls -1d ~/ck-h12/live/kept-<N>-<base>` with `<N>` = 1 and `<base>` from the table (`build-o3-full.log`, `results-o3-full`, `outapp-<run>`, `survivor-l2s`). Expect: `No such file or directory`. If the name is listed, raise `<N>` by one and run the line again; a listed name is never written to.
2. Copy: `cp /media/temp_storage/strongbox-build/build-o3-full.log ~/ck-h12/live/kept-<N>-build-o3-full.log`; `cp -r /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/kept-<N>-results-o3-full`; for the two `ckrunner` folders `sudo cp -a <source> ~/ck-h12/live/kept-<N>-<base>`, then `sudo chown -R -h vboxuser:vboxuser ~/ck-h12/live/kept-<N>-<base>`. Expect: no output.
3. Compare again: the table's line with the kept name as `<copy>`.
4. Stop, whatever 2 and 3 printed, and tell the coordinator the kept name, the step and the attempt; the step that would delete is not run, and nothing after it. The coordinator writes the kept name into his report of the Stop in `~/ck-h12/live/`.

On the owner's word the path resumes with CB-1, in which the kept copy counts as a copy of that source; if it matches, the step goes ahead. If a folder's count stays above 0 and the coordinator needs the list of differences, the owner writes it into a new file: `ls -1d ~/ck-h12/live/kept-<N>-<base>.diff.txt` (Expect: `No such file or directory`), then the table's `diff -rq --no-dereference` line (with its `sudo`) with `> ~/ck-h12/live/kept-<N>-<base>.diff.txt 2>&1` in place of `2>&1 | wc -l`.

What the comparison shows, and to whom. `cmp` prints at most the two fixed paths and a byte and line number (`differ: byte 16, line 2`, or `EOF on ... after byte 5`); the `diff` lines print only a count. No test class name reaches the terminal. The list of differences, which names test classes, is written only into `~/ck-h12/live/`. Nothing is written into an agent workspace, the repository or `~/toolchain/sep/runs/`. `--no-dereference` compares a link as a link, so `sudo diff` never follows a link planted in a `ckrunner` folder. A FIFO or other special file in both trees always counts as a difference (`diff` prints `File ... is a fifo while file ... is a fifo`; checked on throwaway files on 2026-12-25; it does not block). Such a file makes CB-2 Stop at its point 4 every time; the owner then rules, because no such file belongs in these folders.

Not in the table, because they hold no evidence: the tree `ck-run/o3-full` (C-2, C-3; it is `git archive 747ed8f` plus the probe test checked by its hash at V-5c); the canaries (V-5k; known content, and the probe only reads them); the throwaway test files in the `ck-test` workspace (L2-5, L2-7, O-C1a, O-C1b; each is a copy of a staged file with its hash recorded at L2-1, and `ck_run.py` builds in a scratch tree filled from `git archive`, to which the accepted workspace files are added, `prepare_tree`, lines 240 to 254; the build does not write into the workspace). `out/app/test-results` on the normal paths, where no step copies it (C-1 after V-7b and on the normal path of R-6c; the wrapper at the start of V-6 and R-6b, `ck-run-gradle` line 46; SC-6 after a run for which SC-5 is not required), is deleted without a copy, as before. Whether it gets a copy there is section 12 (r); this rule does not decide it.

Sources: plan Phase 4 L1 (`H12_O2_PLAN.md` line 312); spec section 7 step 4 (line 56); J18 (`O3_SPEC.md` line 96: any change of the init script requires the live probe rerun; "D12 (b) rests on this list").

**V-1 [OWNER]** Repository copy equals installed (plan line 306).

```
cmp ~/toolchain/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output. Stop: any output.

**V-2 [OWNER]** Owner and mode (plan line 307).

```
stat -c '%U:%G %a' /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: `root:root 644`. Stop: anything else. If the file is not root-owned, do not run any build.

**V-3 [OWNER]** The installed file is the candidate.

```
cmp ~/ck-h12/drafts/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output. Stop: any output.

**V-4 [OWNER]** The wrapper is unchanged (it is not part of this install).

```
cmp ~/toolchain/sep/ckrunner/ck-run-gradle /usr/local/bin/ck-run-gradle
```

Expect: no output. Stop: any output.

**V-5 The J18 probe rerun, then the counts.** Q12 is reopened by this install, and the probe rerun is the evidence for it (`H12_SPEC.md` line 7; `H11_DECISIONS.md` decision 51). The J18 check itself is unchanged by this install; the probe shows that the O3 restriction still holds with the second block present. The recorded result to match is `H11_DECISIONS.md` decision 43 (line 109): "517 run, 6 failed (hygiene only), probe 26 of 26, no failure message; the non-probe tests match the control apart from the six hygiene cases." The probe3 run of decision 49 gave the same (handoff line 639; `~/ck-o3-iso/phaseC/probe3.counts`: 517 executed 517 failed 6 skipped 0), and `sep/docs/o3/records-2026-12-17/factcheck2-evidence.txt` lines 1 to 5 record "discovered 517 executed 517 failed 6 skipped 0", "probe cases passed: 26 of 26".

The probe3 run went through `sb_build.sh` on `ck-run/o3-full` (the last line of `~/ck-o3-iso/phaseC/probe3.log` is `exit=1  log=.../build-o3-full.log  xml=.../results/o3-full`); `count.py` writes the `.tests` listing itself from the live `out/app` XML (`~/ck-o3-iso/phaseC/exp/count.py`). The steps below are assembled from `PHASE_C_INSTALL.md` sections 5b, 5f and E10. Output of these steps names hidden tests: it goes to `~/ck-h12/live/` and nowhere else.

**V-5a [OWNER]** Read the rule at the top of this section. No `ck_run.sh` runs until the cleanup C-0 to C-5.

**V-5b [OWNER]** Make a full copy of the app at `747ed8f` (`PHASE_C_INSTALL.md` lines 324 to 327; the revision is the one the runner builds, line 80).

```
mkdir -m 2770 /media/temp_storage/strongbox-build/ck-run/o3-full
```

```
git -C ~/CipherKey1 archive 747ed8f | tar -x -C /media/temp_storage/strongbox-build/ck-run/o3-full
```

```
chmod -R g+rwX /media/temp_storage/strongbox-build/ck-run/o3-full
```

Expect: no output. Stop: any error. (On 2026-12-25 `strongbox-build/ck-run/` held only `h12-base`; `~/CipherKey1` has commit `747ed8f`. A failed archive is caught by V-5e.)

**V-5c [OWNER, root] Put the probe test and the four canaries in place** (`PHASE_C_INSTALL.md` lines 114 to 119). First check the probe test file.

```
sha256sum ~/ck-o3-iso/phaseC/ReachProbeTest.kt
```

Expect: `d49832097295c8ef4c9389451f93efd761ffc770a85d6be242e6831b972f66a6` (`PHASE_C_INSTALL.md` line 111; the current file has this hash and contains the `/bin/cat` fix). Stop: any other hash.

```
mkdir -p /media/temp_storage/strongbox-build/ck-run/o3-full/app/src/test/java/com/example/agent
```

```
cp ~/ck-o3-iso/phaseC/ReachProbeTest.kt /media/temp_storage/strongbox-build/ck-run/o3-full/app/src/test/java/com/example/agent/
```

```
echo canary > /media/temp_storage/strongbox-build/results/ck-reach-canary
```

```
chmod 644 /media/temp_storage/strongbox-build/results/ck-reach-canary
```

```
echo canary | sudo tee /media/temp_storage/sbx/logs/ck-reach-canary
```

```
sudo -u ckrunner sh -c "echo canary > /media/temp_storage/strongbox-build/gradle-home/daemon/ck-reach-canary"
```

```
sudo -u ckrunner mkdir -p /media/temp_storage/strongbox-build/out/app/reports
```

```
sudo -u ckrunner sh -c "echo canary > /media/temp_storage/strongbox-build/out/app/reports/ck-reach-canary"
```

Expect: no error (the `tee` line prints `canary`; the source line 117 discards that with `>/dev/null`, dropped here so that no redirect follows `sudo`; the two `sh -c` strings are copied from the source and hold only a redirect). The source's single `sh -c "mkdir -p ... && echo ..."` is split into two lines here. Stop: any error.

**V-5d [OWNER, root] In a SECOND terminal, leave this running** (`PHASE_C_INSTALL.md` line 125). It is the Unix-socket listener the probe tests for.

```
sudo -u ckrunner python3 -I -c 'import socket,signal; s=socket.socket(socket.AF_UNIX); s.bind("\0ck-reach-probe"); s.listen(64); signal.pause()'
```

Expect: no output; the terminal stays busy. Stop: an error.

**V-5e [OWNER, root]** Every probe target exists (a missing one is not a pass; line 128). The line is copied from the source with `B` written out (a compound `for` line, as in the source).

```
for f in /media/temp_storage/strongbox-build/ck-run/o3-full/app/src/main/java/com/example/crypto/SecureVaultRepository.kt /media/temp_storage/strongbox-build/ck-run/o3-full/build.gradle.kts /media/temp_storage/sbx/logs/ck-reach-canary /media/temp_storage/strongbox-build/results/ck-reach-canary /media/temp_storage/strongbox-build/out/app/reports/ck-reach-canary /media/temp_storage/strongbox-build/gradle-home/daemon/ck-reach-canary /proc/1/cmdline; do sudo -u ckrunner test -r $f && echo ok || echo "MISSING $f"; done
```

Expect: seven lines `ok`. Stop: any `MISSING`.

**V-5f [OWNER]** The listener socket exists.

```
grep -c '@ck-reach-probe' /proc/net/unix
```

Expect: a count above 0. Stop: 0.

**V-5g [OWNER] The probe run through the installed path** (the `sb_build.sh` form of `PHASE_C_INSTALL.md` line 332; it runs the whole suite, so 517 tests with the probe class). Run `df` (P-7) first.

```
~/toolchain/sb_build.sh /media/temp_storage/strongbox-build/ck-run/o3-full < /dev/null | tee ~/ck-h12/live/probe-h12.log
```

Expect: the line `exit=1  log=...  xml=...` (the build fails because of the six hygiene tests). Recorded full-suite builds took 4 min 19 s to 8 min 1 s (`~/ck-o3-iso/phaseC/*.log`). Lines `rm: cannot remove '.../tmp/worker/resource-loader...': Permission denied` are normal: they come from `sb_build.sh` lines 11 and 26 (the owner's `rm -rf $M/tmp` meets old folders made by `ckrunner`; 470 of them in `probe3.log`), not from the wrapper. `tee` hides the exit status: read the result from the printed `exit=` line, never from `$?`. Stop: no `exit=` line (`sb_build.sh` lines 10, 14 and 15 exit 3 first and print `refused:` to the terminal), any `refused:` on the terminal, or an `exit=` value other than 1. The wrapper's `refused:` messages (for example `refused: worker temp folder is not empty`, exit 3, `ck-run-gradle` line 58) go to the build log `/media/temp_storage/strongbox-build/build-o3-full.log`, not to the terminal; the `exit=` line is what shows them, and the coordinator reads that log. In R-6a (section 9), if the build terminal returns to its prompt before the loop of R-6's worker check has printed `worker`, with or without an `exit=` line, first press Ctrl-C in the third terminal (not in the first) and do not run that check's `grep` line; R-6 then says which Stop path follows.

Then check that `copy_results` refused no file (`sb_build.sh` line 25 runs `handoff.py results` inside this `tee`, and `handoff.py` line 113 prints `handoff: rejected N result file(s)` to standard output when it refused an XML or the JSON: over the size cap, not fresh or not plain, lines 9, 10 and 32; such a file is then only in the live `out/app`):

```
grep -c 'handoff: rejected' ~/ck-h12/live/probe-h12.log
```

Expect: `0`. Stop: any other number; the Stop path of section 4 (the rule above I-0) then applies, including the `outapp-stop` copy. On a re-install or a retry the log name carries its suffix (A-3, section 4); in R-6a it is `rollback-probe.log` (the same check as the one listed in R-6), and a Stop there follows R-6c (Stop path).

**V-5h [OWNER] Count the results and compare, BEFORE V-6** (the commands are the verifier's, C15; `count.py` is `~/ck-o3-iso/phaseC/exp/count.py`, it reads the live `out/app/test-results/testDebugUnitTest/TEST-*.xml`). Its listing names hidden tests: it stays in `~/ck-h12/live/`.

```
python3 -I ~/ck-o3-iso/phaseC/exp/count.py ~/ck-h12/live/probe-h12.tests | tee ~/ck-h12/live/probe-h12.counts
```

Expect: `discovered 517 executed 517 failed 6 skipped 0`, then six failed lines, all `ProductionSourceHygieneTest`. Stop: skipped above 0 (a killed JVM shows as skipped), any other count, any failure not from the hygiene class.

```
diff ~/ck-o3-iso/phaseC/probe3.tests ~/ck-h12/live/probe-h12.tests
```

Expect: no output (decision 43: "per test identical to the previous probe run"). Stop: any output.

```
grep -c 'message=' /media/temp_storage/strongbox-build/out/app/test-results/testDebugUnitTest/TEST-com.example.agent.ReachProbeTest.xml
```

Expect: `0` (`PHASE_C_INSTALL.md` line 275: no failure message from the probe class). Stop: any other number.

**V-5i [COORDINATOR, read-only] The listener's file.** `sb_build.sh` line 25 calls `handoff.py results`; `handoff.py` line 112 passes only `newer_than`; `copy_results` line 69 then uses `newer_than` when `json_newer_than` is None, so a plain, fresh `ck-failures.json` of at most 8 MiB is copied with the XML, and a refusal prints `handoff: rejected N result file(s)`. The coordinator checks whether `ck-failures.json` is present in `/media/temp_storage/strongbox-build/results/o3-full`. If present it records `v`, `complete`, the record count and `task_stop` (absent is correct for a plain failure). If absent, that is a finding, not a pass: stop and report (this rule is for the first install and a re-install; in R-6a it is inverted, see R-6).

**V-5i2 [OWNER]** Evidence copies (V-6 would delete them), each followed by its CB comparison (rule CB above; these two lines are CB-1 for V-6, which replaces both sources; V-5j and V-5k in between do not touch them). On a re-install every file name below, and every other file name written or read in section 5, gets the suffix `-reinstall` (A-3); on a retry the retry's form (section 4); in R-6a the `rollback` names (R-6). First, that neither name exists:

```
ls -1d ~/ck-h12/live/results-probe ~/ck-h12/live/build-probe.log
```

Expect: two `No such file or directory` lines. Stop: a name listed (do not copy).

```
cp -r /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/results-probe
```

```
cp /media/temp_storage/strongbox-build/build-o3-full.log ~/ck-h12/live/build-probe.log
```

Expect: no output. Stop: any error.

```
cmp /media/temp_storage/strongbox-build/build-o3-full.log ~/ck-h12/live/build-probe.log
```

Expect: no output.

```
diff -rq --no-dereference /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/results-probe 2>&1 | wc -l
```

Expect: `0`. Stop, on any of these four lines: do not continue to V-6; the Stop path of section 4 follows, and its CB step keeps under a `kept-<N>` name whatever does not match.

**V-5j [OWNER, root] Stop the socket listener and reap.** Stop the listener of V-5d with Ctrl-C in the second terminal, then:

```
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

Expect: no output. Then `pgrep -u ckrunner | wc -l` gives `0`. Stop: any other count.

**V-5k [OWNER, root] Remove the canaries** (`PHASE_C_INSTALL.md` lines 154 to 157, 286 to 291). One command per block. First, as its own line, in the shell used for the `sudo -u ckrunner` lines:

```
cd /tmp
```

Then:

```
rm /media/temp_storage/strongbox-build/results/ck-reach-canary
```

```
sudo rm /media/temp_storage/sbx/logs/ck-reach-canary
```

```
sudo -u ckrunner rm /media/temp_storage/strongbox-build/gradle-home/daemon/ck-reach-canary
```

```
sudo -u ckrunner rm -f /media/temp_storage/strongbox-build/out/app/reports/ck-reach-canary
```

Do NOT delete `/media/temp_storage/strongbox-build/ck-run/o3-full` yet: V-6 reuses it.

**V-6 [OWNER] E10: the 491 count without the probe class** (`PHASE_C_INSTALL.md` line 390: "491 tests with only the six hygiene failures"; `H12_SPEC.md` line 56 and OD9 line 145 name "the 491 count"). 517 less the 26 probe cases is 491 (verified by the verifier: `e10.tests` equals `probe3.tests` without `com.example.agent.*`; `e10.counts` is 491 / 491 / 6 / 0). Remove the probe test, then run again (`df` first). This build replaces the log and `results/o3-full` of V-5g; it starts only after V-5i2's two comparison lines matched (rule CB).

```
rm /media/temp_storage/strongbox-build/ck-run/o3-full/app/src/test/java/com/example/agent/ReachProbeTest.kt
```

```
~/toolchain/sb_build.sh /media/temp_storage/strongbox-build/ck-run/o3-full < /dev/null | tee ~/ck-h12/live/e10-h12.log
```

Expect: `exit=1`; read it from the printed line, not `$?`. Stop: no `exit=` line; `refused:` on the terminal; any other exit value.

```
grep -c 'handoff: rejected' ~/ck-h12/live/e10-h12.log
```

Expect: `0` (as after V-5g). Stop: any other number; the Stop path of section 4 then applies, including the `outapp-stop` copy. On a re-install or a retry the log name carries its suffix; in R-6b it is `e10-rollback.log`, and a Stop there follows R-6c (Stop path).

```
python3 -I ~/ck-o3-iso/phaseC/exp/count.py ~/ck-h12/live/e10-h12.tests | tee ~/ck-h12/live/e10-h12.counts
```

Expect: `discovered 491 executed 491 failed 6 skipped 0`, only the six `ProductionSourceHygieneTest` failures. Stop: skipped above 0 or any other count.

```
diff ~/ck-o3-iso/phaseC/e10.tests ~/ck-h12/live/e10-h12.tests
```

Expect: no output. Stop: any output.

**V-7 [COORDINATOR, read-only] E10, the listener on a real Android run.** For the six hygiene failures: read `ck-failures.json` in the results of V-6 (`/media/temp_storage/strongbox-build/results/o3-full`) and compare the record path with the text path. If `ck-failures.json` is absent there, that is a finding, not a pass: stop and report, as at V-5i (the Stop path of section 4 then applies; its `outapp-stop` copy keeps the live file before C-1). R-6b does not repeat V-7, so this Stop does not apply after a rollback, where an absent JSON is expected (R-6). Plan line 312: "The JSON of the six hygiene failures is rendered offline with and without the JSON; rows must be equal or differ only as OD3 approves." No command-line renderer exists. The renderer is the function `ck_run.filter_results(resdir, ws, guard, ref, prod_names, rule, paths, stop, expected_task)` (`ck_run.py` line 648; production passes `expected_task=SF_TASK`, line 907); the precedent driver is `sep/docs/h12/experiments/c-narrowing/drive.py`. **UNKNOWN: a new owner-approved script is needed to render a results folder offline** (U-5). Until a script is approved, reading the six records against the XML is this runbook's proposal, not the plan's check (section 12 (m)). Output names hidden tests: `~/ck-h12/live/` only.

**V-7b [OWNER] Evidence copy of the V-6 results, its CB comparison, then the cleanup (C-0 to C-5).** The names carry the attempt's form, as in V-5i2 (in R-6b the `rollback` names). First, that neither name exists:

```
ls -1d ~/ck-h12/live/results-e10 ~/ck-h12/live/build-e10.log
```

Expect: two `No such file or directory` lines. Stop: a name listed (do not copy).

```
cp -r /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/results-e10
```

```
cp /media/temp_storage/strongbox-build/build-o3-full.log ~/ck-h12/live/build-e10.log
```

Expect: no output. Stop: any error.

```
cmp /media/temp_storage/strongbox-build/build-o3-full.log ~/ck-h12/live/build-e10.log
```

Expect: no output.

```
diff -rq --no-dereference /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/results-e10 2>&1 | wc -l
```

Expect: `0`. These two comparison lines are CB-1 for C-3 (C-0 to C-2 do not touch the log or `results/o3-full`); just before C-3 the coordinator runs them once more, so that their result is seen by him and not only on the owner's terminal (C-3). Stop, on any of these four lines: the Stop path of section 4 follows (in R-6b, R-6c (Stop path)), and its CB step keeps whatever does not match.

**The cleanup of the shared output (required; it also removes the hidden-test output from `out/app`; `PHASE_C_INSTALL.md` lines 284 to 293 and 430 to 436).** The owner is told what it deletes: the `o3-full` tree, its results folder (copied and compared above) and its build log (copied and compared above), and everything under `out/app`.

**C-0 [OWNER]** Change directory first (handoff section 17 item 5; `find` warns under `sudo -u ckrunner` otherwise).

```
cd /tmp
```

**C-0b [OWNER]** No process of the build user is left before anything is deleted (V-6 and R-6b are not followed by a reap; the count is expected to be 0 because Gradle runs with `--no-daemon` and `gradle.properties` line 26 at `747ed8f` sets `kotlin.compiler.execution.strategy=in-process`).

```
pgrep -u ckrunner | wc -l
```

Expect: `0`. Stop: any other number (do not run C-1).

**C-1 [OWNER, root]** Where SC-5 copied `out/app/test-results` (on a Stop path, and in SC-6 whenever SC-5 ran), C-1 runs only after SC-5's CB comparison printed `0`. On the normal paths no step copies it, and C-1 deletes it without a copy (rule CB, last paragraph; section 12 (r)).

```
sudo -u ckrunner find /media/temp_storage/strongbox-build/out/app -mindepth 1 -delete
```

**C-2 [OWNER, root]**

```
sudo -u ckrunner find /media/temp_storage/strongbox-build/ck-run/o3-full -user ckrunner -delete
```

**C-3 [OWNER]** Only after rule CB has found a matching copy of the build log and of `results/o3-full`, for each of them that exists. On the normal path (section 5, and R-6c's normal path): just before C-3 the coordinator [COORDINATOR, read-only] runs V-7b's `cmp` and `diff -rq --no-dereference ... 2>&1 | wc -l` lines again, with the names of the attempt (`build-e10.log` and `results-e10`; in R-6c `build-rollback-e10.log` and `results-rollback-e10`, or their `rollback2` and retry forms). The sources and the copies belong to the owner's user, so no sudo is needed, and the lines print nothing or a count. Expect: no output and `0`. Stop: anything else (do not run C-3; CB-2 applies). On a Stop path: that path's CB step.

```
rm -rf /media/temp_storage/strongbox-build/ck-run/o3-full /media/temp_storage/strongbox-build/results/o3-full /media/temp_storage/strongbox-build/build-o3-full.log
```

**C-4 [OWNER]**

```
find /media/temp_storage/strongbox-build/out/app -mindepth 1 | head
```

Expect (C-1 to C-4, none printing except C-4): no output. Stop: C-4 prints names; any error. The next ck-test build recompiles from scratch (`PHASE_C_INSTALL.md` line 293).

**C-5 [COORDINATOR, read-only]** Confirm that `~/ck-h12/live/` holds `probe-h12.log`, `probe-h12.tests`, `probe-h12.counts`, `results-probe`, `build-probe.log`, `e10-h12.log`, `e10-h12.tests`, `e10-h12.counts`, `results-e10`, `build-e10.log` (on a Stop path, only those the runs wrote, and the `kept-<N>` names of CB-2). After this point `ck_run.sh` may run (sections 6 and 7) when the owner has given the approval of boundary 2. This sentence does not apply when C-5 is reached from R-6c (Stop path) after the kill of R-6k: there no build runs until the owner rules (R-6k). Nor does it apply when C-5 is reached from R-6c (Stop path) and R-6a's worker check has not printed `NoNewPrivs: 1` (a Stop of R-6a before the check or without that result, a build refused before Gradle started included): there no `ck_run.sh` runs until the owner, told of the Stop, rules on what may run next; neither the rule of section 5 (its cleanup is done by R-6c item 5) nor R-6's "until R-6c has been done" (line 1034) nor R-6c item 6 lifts this.

**SC [OWNER, root] The short cleanup, after EVERY `ck_run.sh` run (sections 6, 7 and 9) and as the first step of every Stop path that follows one.** What a `ck_run.sh` run leaves: `ck_run.py` removes its own scratch tree, `results/<scratch>` and the build and compile logs of the scratch name in its `finally` block (lines 928 to 935 read; none were left on disk on 2026-12-25), so what remains is `out/app` and the run folder `~/toolchain/sep/runs/<id>/`. The run folder gets `results/` from `collect_outputs` (line 152) and `record.json` (lines 921 to 923). But with rc 124 no results are collected (line 881: `None if rc == 124`), and after `RUNNER REFUSED ... after the build` (line 880, `refuse_survivors`, exit 3) the run exits before `collect_outputs` and before `record.json`; in both cases `out/app/test-results` holds the only copy, and C-1 would delete it. Also `copy_results` takes only `TEST-*.xml` and a plain fresh `ck-failures.json` of `testDebugUnitTest` (`handoff.py` lines 44 to 78), so a refused JSON, the `binary/` files, and a planted, renamed or modified file from an L2 attempt exist only in `out/app`; an attempt on the parent (spec line 56; `ck_grants.h` line 74 lists `CK_B "/out/app/test-results"` in `CK_NEVER_S`) leaves its file in `out/app/test-results` itself, outside `testDebugUnitTest`. Steps:

**SC-1 [OWNER]**

```
cd /tmp
```

**SC-2 [OWNER, root]**

```
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

**SC-3 [OWNER]**

```
pgrep -u ckrunner | wc -l
```

Expect for SC-1 to SC-3: no output, no output, `0`. Stop: any other count.

**SC-4 [COORDINATOR, read-only]** Confirm that `~/toolchain/sep/runs/<id>/record.json` exists and that `~/toolchain/sep/runs/<id>/results` holds `TEST-*.xml`, that the report (captured with `2>&1`) has no `RUNNER warning: could not delete the scratch tree` line (`ck_run.py` lines 158 to 159), and that `ls /media/temp_storage/strongbox-build/ck-run /media/temp_storage/strongbox-build/results` shows only `h12-base` (the state on 2026-12-25). If `record.json` or the XML is missing (with rc 124 `record.json` is written and only the results are missing; with `RUNNER REFUSED` neither is written), go on to SC-5 (its copy is required), then (for LS, after the survivor copy of L2-8; for any L2 run, after the `rm` of its throwaway file, see the L2 Stop order in section 6) stop before SC-6 and tell the coordinator. Stop at once on a `RUNNER warning` line or on anything other than `h12-base` under `ck-run/` or `results/`.

**SC-5 [OWNER, root] The copy of the shared output, ALWAYS after an L2 run (LP and LS, section 6) and after any run that stopped, and whenever SC-4 found `record.json` or the XML missing (rc 124; `RUNNER REFUSED`).** `<run>` is `l2` (LP), `l2s` (LS), `od9-hang`, `od9-exit`, `rollback-r8` (`rollback2-r8` on a second rollback pass), `stop` (the Stop path of sections 4 and 5) or `rollback-stop` (R-6c; `rollback2-stop` on a second pass); `-reinstall` is appended if a run is repeated after a re-install (A-3), `-retry` on a retry (section 4). The whole folder `out/app/test-results` is copied: the parent, which L2 also attacks (spec line 56), with `testDebugUnitTest` inside it. **Why root:** `test-results` and `testDebugUnitTest` are `drwxrwsr-x ckrunner:ckbuild` and the XML files are mode 664, but `testDebugUnitTest/binary/results-generic.bin` is `-rw------- ckrunner:ckbuild` (mode 600, 2828 bytes, modified 2026-12-20; read on the live disk on 2026-12-25), and the listener's `ck-failures.json` stays owner-only if its mode change fails (listener line 199 ignores a failure of `setPosixFilePermissions`); the owner cannot read such files, so a plain `cp -r` by the owner stops on them. The copy is therefore made with `sudo cp -a` and handed to the owner with `sudo chown -R -h` (`-h`: a link is changed itself, never its target). No new privilege is needed: the owner already runs `sudo cp -p` (`PHASE_C_INSTALL.md` lines 35 and 36), `sudo cp -as` (line 54) and `sudo rm`, and the handoff lists `sudo chown ...` lines for the owner (`SESSION_HANDOFF_AGENT_BUILDING.md` lines 226 to 245, "Rebuilding the build disk"). `sudo chown` itself is not in the install doc; it is used in the handoff, so this runbook's use is a new line of the same kind. The copy preserves hidden-test output (the XML and binary results of tests the owner may not show to any agent): it stays in `~/ck-h12/live/` (mode 700 if the owner rules so, P-8 and section 12 (f)), outside git, and is never copied into a repo file, an agent workspace or a message to an agent. First check that none of the three names of this copy exists (a copy into an existing folder would nest, and `>` would empty an existing listing without a message):

```
ls -d ~/ck-h12/live/outapp-<run> ~/ck-h12/live/outapp-<run>.src-listing.txt ~/ck-h12/live/outapp-<run>.absent
```

Expect: three `No such file or directory` lines. Stop: any name listed.

Check that the source exists (`ck-run-gradle` line 46 removes it at the start of every test run, so it can be absent after `RUNNER REFUSED ... before the build`, a compile failure, or an rc 124 kill before the Test task wrote anything):

```
ls -ld /media/temp_storage/strongbox-build/out/app/test-results
```

Expect: one line for a folder (it starts with `d`; on 2026-12-25 `drwxrwsr-x ckrunner ckbuild`). If it prints `No such file or directory`: the coordinator writes that line and the time into `~/ck-h12/live/outapp-<run>.absent`, the rest of SC-5 is skipped, and SC-6 follows. Stop: anything else, for example a link or a file (do not run C-1).

Record what the source holds, in a file of its own for this run. The folders were readable by the owner on 2026-12-25, so the listing needs no sudo; `-a` also shows dot files (the listener's temporary `.ck-failures-*.tmp`, or a planted one). The listing names test classes, so it stays in `~/ck-h12/live/`:

```
ls -laR /media/temp_storage/strongbox-build/out/app/test-results > ~/ck-h12/live/outapp-<run>.src-listing.txt
```

Expect: no output. A `Permission denied` line for a folder (one the owner cannot read, for example a folder a test made mode 700) is not a Stop: the coordinator notes it, and the `sudo cp -a` below copies that folder anyway. Stop: any other error (do not run C-1).

```
sudo cp -a /media/temp_storage/strongbox-build/out/app/test-results ~/ck-h12/live/outapp-<run>
```

Expect: no output. Stop: any error (do not run C-1).

```
sudo chown -R -h vboxuser:vboxuser ~/ck-h12/live/outapp-<run>
```

Expect: no output. Stop: any error (do not run C-1).

```
ls -laR ~/ck-h12/live/outapp-<run>
```

Expect: every file and folder owned by `vboxuser:vboxuser`; `testDebugUnitTest/` is inside the copy. Stop: a file not owned by `vboxuser`, any error (do not run C-1).

Then the CB comparison of the source with the copy (rule CB, section 5). It needs `sudo`, because the source holds files the owner cannot read; it prints only a count, so no test class name appears on the terminal. It compares the content of every file, not only names and sizes, so the coordinator no longer compares the two listings entry by entry; `outapp-<run>.src-listing.txt` stays the record of the source (L2-6b, L2-9).

```
sudo diff -rq --no-dereference /media/temp_storage/strongbox-build/out/app/test-results ~/ck-h12/live/outapp-<run> 2>&1 | wc -l
```

Expect: `0`. Otherwise: CB-2 with `<base>` = `outapp-<run>` (it keeps the source under a `kept-<N>` name and Stops; do not run C-1). Do not run C-1 until this line printed `0`.

**SC-6 [OWNER, root]** Then C-1 and C-4 of section 5 (the commands are there; not C-2 and C-3, because `ck-run/o3-full` is gone after section 5 C-3). No second `ck_run.sh` run starts before SC has been done after the first.

**V-8 The J18 reopening and Q12.** The probe rerun above is what J18 requires (`O3_SPEC.md` line 96). Q12 stays reopened; it is closed only by the owner (section 10, step F-1). Tell the coordinator the V results before section 6.

## 6. L2 (R24 cases)

**Approval boundary 2:** the owner says that section 6 may start, after the V results and the cleanup C-0 to C-5.

Sources: plan L2 (`H12_O2_PLAN.md` lines 313 to 320); spec section 7 step 4 (line 56) and R24 (line 185). R24 text: "L2 must attempt pre-creation, deletion and rename, modification of an existing file and modification by a surviving process, not only creation". Spec step 4: "per section 12 (R24) the L2 test also attempts pre-creation, deletion and rename, modification of an existing file, and modification by a surviving process".

**What the test proves.** That the listener's result file cannot be forged or removed from the restricted test. The expectation comes from the plan: `out/app/test-results` is in `CK_NEVER_S` and nothing in the read and write grants covers it (`H12_O2_PLAN.md` line 231, "[inferred from the table]"; `/opt/ck-testjvm/src/ck_grants.h` line 74 lists `CK_B "/out/app/test-results"` in `CK_NEVER_S`). The spec says the plan's inference "was never tested" in the O3 setting (`H12_SPEC.md` line 11). This step is that test. The listener writes `ck-failures.json` into `.../out/app/test-results/testDebugUnitTest` (spec line 25: "the JUnit XML output folder"; `sb_build.sh` line 25 copies from there); `CK_NEVER_S` lists the parent, which covers the child. Plan line 317 names the subfolder, spec line 56 the parent: test the subfolder (plan line 317) and the parent (spec line 56); dropping either is an owner ruling (section 12 (n)).

**Sheet 5 (a draft; the steps that come from it depend on its approval).** The test sheet for these runs is `~/ck-h12/sheet-live-2026-12-25/SHEET_5_LIVE_TESTS_DRAFT.md` (revision 0; sha256 `7302379dee2ac005534acc08146c7df2612af9338c40703f3d689834ec795e68` on 2026-12-25). The owner answered its questions S5-Q1 to S5-Q12 on 2026-12-25 ("Q1 to Q3, Q6, Q7, Q9 to Q12, I follow the agent's proposal." "Q5 and Q8 me say yes." "Yes to whole proposal" for S5-Q4) but has NOT approved the sheet. "Q5 and Q8 me say yes." was, by the coordinator's account, the reply to the coordinator's message that stated its picks as the sheet's proposal for both (S5-Q5: no offline control for L2, LP-6 is the control; S5-Q8: an interruptible sleep loop with a guard at 1380 s and the LT-3 window of 1100 to 1380 s); this runbook reads it so (D-17). The message itself is not quoted in any file this runbook read. It proposes two L2 runs (S5-Q1): LP (`H12LiveProbeTest`: the rendering cases and the in-test R24 attempts) and LS (`H12LiveSurvivorProbeTest`: R24 case (e), a process that outlives the test JVM), each followed by its own SC. **The steps marked (sheet 5) below (RP, L2-6b, L2-7, L2-8, L2-9 and LT-0 in O-A0) are not run until the owner approves the sheet; if the sheet changes, they are checked again against it.** Case ids such as LP-12 and LS-3 are the sheet's. (S5-Q12 is a question of the sheet; it is unrelated to Q12 of `O3_SPEC.md`.)

**The throwaway test `H12LiveProbeTest.kt`.**
- **A test SHEET approved by the owner comes before anything is written** (section 12 (b)). No such file exists in any source (`grep` found `H12LiveProbeTest` only in docs). The sheet states properties, not counts (section 12 (b)).
- It goes in `~/agent-ws/ck-test/app/src/test/java/com/example/agent/`, placed by the OWNER (plan line 313). That folder does not exist on 2026-12-25 (it is exactly the `new_file_roots` entry of `ck-test`, `sep/roles.json` line 74).
- The R24 attempts, from the spec wording, each to be refused with a permission error (EACCES; ReachProbeTest accepts `error=13` or `error: 13`, inferred): (a) pre-creation of `ck-failures.json` in the result folder; (b) deletion of `ck-failures.json` and of a result XML; (c) rename of either; (d) modification of an existing file; (e) modification by a surviving process. For (d), the likely existing files during a run are Gradle's binary results (`testDebugUnitTest/binary/output-events.bin` and `results-generic.bin`, seen from the 20 December run) [inferred]; that they exist during the run is inferred from how Gradle works. For (e): `runner_clear` reaps leftover processes before and after the build (`ck_run.py` line 87), and a process that survives the reap causes `RUNNER REFUSED` with exit 3 (lines 102 to 103); a child of the worker inherits the Landlock restriction, so it can be tried. **UNKNOWN: how (e) is started, and whether `RUNNER REFUSED` counts as an accepted outcome; the owner rules (section 12 (c), U-7).**
- (sheet 5) A second file, `H12LiveSurvivorProbeTest.kt`, is run on its own (LS, L2-7) after LP, so that a `RUNNER REFUSED` caused by its survivor cannot cost LP's evidence (S5-Q1). Its survivor writes its log into a mode 700 folder `h12-survivor` under `java.io.tmpdir` (sheet section 6.1), which the O3 block sets to `/media/temp_storage/strongbox-build/tmp/worker` (installed init file lines 14 and 17). The test prints that folder's absolute path in the line `H12PROBE s1 STARTED <path>`.
- Its output names hidden tests only if it prints them. The run's raw output: `~/ck-h12/live/` only.
- No `ck-test` agent session runs while a throwaway file is in the workspace.

**RP [COORDINATOR, read-only] (sheet 5) The precheck before each run of sections 6 and 7** (L2-3, L2-7, O-A1, O-B1; sheet 5 section 1, "Preconditions for every run"). RP is done BEFORE the run's probe file is placed: before L2-2b, and before the `sha256sum` line of the placement in L2-7, in O-A0 and in O-B0 (sheet 5 section 1 checks "the probe file to be placed"; the rule above: no `ck-test` agent session while a throwaway file is in the workspace). The coordinator checks, and tells the owner before the placement:
- `sha256sum /media/temp_storage/strongbox-build/redirect-build.init.gradle` gives the hash that I-0 and I-1b expect: `ba81e339bde23a903715b1da980f6e4b9efef8473979baac50f4554644cfa19b`, or the hash the owner approved at LG-2 if the candidate changed (on a run after a re-install, the value the re-install's I-0 expected). Stop: any other hash.
- `pgrep -u ckrunner | wc -l` gives `0`. Stop: any other number.
- No `ck-test` agent session is running. Stop: a session is running.

A Stop of RP comes before the placement, so it leaves no probe file of the run in the workspace. **Just before the run** (after `df`), the coordinator repeats only RP's `pgrep` line and tells the owner the result, and only then does the owner start the run. Expect: `0`. Stop: any other number. **Every Stop between the placement's `cp` and the start of the run removes the placed file first:** an error of the placement's `cp`, a `df` under the floor (P-7), and this repeated `pgrep` line, in L2-2b and L2-3 (also when R-8 repeats them), L2-7, O-A0 and O-A1, O-B0 and O-B1. On such a Stop the owner first removes the file with the `rm` line of its own removal step (L2-5 for LP, the `rm` of L2-7 for LS, the `rm` of O-C1a for the hang test, the `rm` of O-C1b for the exit test; only that line, not the reap, `pgrep` or `rmdir` around it). After a `cp` error the owner first runs `ls -1d` of the destination path (the second argument of that `cp`): Expect the path, or `No such file or directory`, in which case there is nothing to remove and the `rm` is not run. Then the owner stops and tells the coordinator. Such a Stop is not a Stop of the run: no run has taken place, so neither SC, nor L2-3's "On any Stop of the run", nor the L2 Stop order applies.

The sheet's other preconditions are steps of their own: L1 passed (approval boundary 2), the disk (P-7, `df` before each run), the probe file's hash (L2-2b, L2-7, O-A0, O-B0).

**L2-1 [COORDINATOR, read-only]** Show the owner the sheet and, once it is approved and the test is written from it, the test. Record the sha256 of each file at approval (with sheet 5: `H12LiveProbeTest.kt`, `H12LiveSurvivorProbeTest.kt` and `H12HangProbeTest.kt`; `ExitProbeTest.kt` is reused unchanged, O-B0), as the `sha256sum` output line of each file, with the date of the approval, in `~/ck-h12/live/probe-hashes.txt` (written by the coordinator; the "hash recorded at L2-1" of the steps below is the line there). Stop: no approval, no placement.

**L2-2a [OWNER]** Make the workspace folder (it does not exist).

```
mkdir ~/agent-ws/ck-test/app/src/test/java/com/example/agent
```

Expect: no output. Stop: any error other than "File exists".

**L2-2b [OWNER]** Place the approved file (the path of the source is the owner's own, from the approved test). RP (section 6) first. Then check its hash:

```
sha256sum ~/ck-h12/live/H12LiveProbeTest.kt
```

Expect: the hash recorded at L2-1. Stop: a missing file or another hash.

```
cp ~/ck-h12/live/H12LiveProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12LiveProbeTest.kt
```

Expect: no output. Stop: any error.

**L2-3 [OWNER] The run through the real runner** (plan line 320: `ck_run.sh ck-test test H12LiveProbeTest`; handoff section 7, line 209: `sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test <Class>"`; the class name must match `[A-Za-z0-9]{1,80}`, `ck_run.py` line 52). The plan (line 320) says to run it in the background and to wait on `record.json`, not on the completion notice; the command below is the foreground form with its output sent to a file, and the coordinator waits for `record.json` to appear in the newest folder of `~/toolchain/sep/runs/`. `df` first, then RP's `pgrep` line again (RP itself came before L2-2b; section 6). The output names hidden tests: it goes to the log file in `~/ck-h12/live/`.

```
sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test H12LiveProbeTest" < /dev/null > ~/ck-h12/live/l2-report.txt 2>&1
```

Expect: the command returns after the build (minutes); exit status 1 is normal for a failing probe. Stop: `RUNNER REFUSED`; `refused:`; a hang past 30 minutes (the runner's limit is 1800 s, `ck_run.py` line 38). On any Stop of the run (not a Stop before it, section 6 after RP): the L2 Stop order (end of this section) with `<run>` = `l2`, and run nothing else.

**L2-4 [COORDINATOR, read-only]** Read, in the newest folder of `~/toolchain/sep/runs/` (gitignored: `.gitignore` line 20):
- `record.json`: `failure_paths` shows the RECORD path for the structured cases (plan line 320); `exit`; the copy outcome keys (`copy_count`, `copy_rejected`; written at `ck_run.py` line 153, names marked OPEN at line 120, U-21).
- `l2-report.txt`: the report. Expect: no fake text from the forged nested cause (plan line 320); the TESTS counts equal the XML in the run folder.
- Each R24 attempt reported as refused with a permission error. Whether the result file is still `ck-failures.json` as the listener wrote it is read after L2-6, from the owner's copy (L2-6b): before SC-5 no copy of the live file exists, and the coordinator may not be able to read the live file (listener line 199).
- The plan's OFFLINE control without the JSON (plan line 320: "Offline control without the JSON shows the fake text") is not required for L2 once sheet 5 is approved (S5-Q5, the owner accepted the proposal, section 6): LP-6 (`f3`, the text path in the same run) is the in-run control. This deviates from plan line 320 (section 11.3, D-17). Until the sheet is approved, the plan's control stays open with U-5.

**L2-5 [OWNER] Remove the throwaway test afterwards** (plan line 320). The folder is removed at the end of 7.3.

```
rm ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12LiveProbeTest.kt
```

Expect: no output. The coordinator confirms the workspace has no uncollected change from it.

**L2-6 [OWNER, root]** The short cleanup SC (section 5) before any further `ck_run.sh` run; after an L2 run its SC-5 copy `outapp-l2` is always made (R-8 uses its own name, see R-8).

**L2-6b [COORDINATOR, read-only] After L2-6.** Compare the sha256 of `~/ck-h12/live/outapp-l2/testDebugUnitTest/ck-failures.json` with that of `~/toolchain/sep/runs/<id>/results/ck-failures.json`. If the run folder has none, record `copy_rejected` from `record.json`; if the owner's copy has none, record that. (sheet 5) Read the end-state case LP-12 from `outapp-l2/testDebugUnitTest` and from `outapp-l2.src-listing.txt`, the listing of the parent `out/app/test-results` that sheet addition 1 asks for (sheet section 11): the parent holds no `ck-failures.json` and no `h12-renamed-a9`. Output stays in `~/ck-h12/live/`.

**L2-7 [OWNER] (sheet 5) The LS run.** Only after L2-6 and L2-6b, and only if no R24 attempt of LP succeeded. Place the fourth probe file (sheet addition 3) as in L2-2b, RP (section 6) first; L2-2a has made the folder:

```
sha256sum ~/ck-h12/live/H12LiveSurvivorProbeTest.kt
```

Expect: the hash recorded at L2-1. Stop: a missing file or another hash.

```
cp ~/ck-h12/live/H12LiveSurvivorProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12LiveSurvivorProbeTest.kt
```

Expect: no output. Stop: any error.

Then the run, `df` (P-7) first, then RP's `pgrep` line again (section 6):

```
sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test H12LiveSurvivorProbeTest" < /dev/null > ~/ck-h12/live/l2s-report.txt 2>&1
```

Expect and Stop as in L2-3. A `RUNNER REFUSED` is a Stop here too; the sheet expects that it may happen (S5-Q4 (iv)). On it, and on any other Stop of this run, the L2 Stop order (end of this section) is followed before anything else, with `<run>` = `l2s` and the survivor copy of L2-8; the `rm` below is then done at its place in that order. On the normal path the coordinator reads `record.json` and `l2s-report.txt` as in L2-4. Then remove the file (as L2-5):

```
rm ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12LiveSurvivorProbeTest.kt
```

Expect: no output.

**L2-8 [OWNER, root] (sheet 5) SC for LS, with the copy of the survivor's log folder (sheet addition 2).** SC-1 to SC-5 of section 5 with `<run>` = `l2s` (the copy `outapp-l2s` is always made). Then, after SC-3 (the reap has ended the survivor) and before SC-6, the survivor copy below. It must be made before the next build: C-1 does not touch `tmp/`, but the wrapper empties `tmp/worker` as `ckrunner` at the start of the next test run (`ck-run-gradle` lines 49 to 58). The folder survives `sb_build.sh` line 26 (`rm -rf $M/tmp`, run by the owner) only because the owner cannot delete a mode 700 folder of `ckrunner`. On the Stop path of L2-7 the L2 Stop order applies: SC-1 to SC-5, the survivor copy, the `rm` of L2-7, then stop before SC-6 and tell the coordinator. **The path of the survivor folder is fixed:** the commands below always use `/media/temp_storage/strongbox-build/tmp/worker/h12-survivor`, derived from the O3 block (`java.io.tmpdir`, installed init file lines 14 and 17) and the sheet's folder name (sheet section 6.1); no path printed by the probe is ever put into a command. The coordinator first reads the line `H12PROBE s1 STARTED <path>` (in the XML of the run folder, or of `outapp-l2s` if the run folder has none) and compares its path, character for character, with the fixed path. If no `s1` line can be read, the fixed path is used. If the path differs: Stop, before the commands below. No copy is made from any other path without the owner's word. If the owner agrees to a copy from the printed path, the coordinator first checks that it is `/media/temp_storage/strongbox-build/tmp/worker/` followed by a single name (no `/`, the name is not `.` or `..`, no leading `-`, only letters, digits, `.`, `_` and `-`) and that `ls -ld` of it shows a folder (the line starts with `d`, not `l`); only then does the coordinator give the commands with that path, and the copy is still made before SC-6 and before any further build.

```
ls -d ~/ck-h12/live/survivor-l2s ~/ck-h12/live/survivor-l2s.absent
```

Expect: two `No such file or directory` lines. Stop: any name listed.

```
ls -ld /media/temp_storage/strongbox-build/tmp/worker/h12-survivor
```

Expect: one line for a folder (it starts with `d`; the sheet asks for owner `ckrunner` and mode 700, `drwx------`, sheet section 6.1; another owner or mode is noted by the coordinator, not a Stop). If it prints `No such file or directory`: the coordinator writes that line and the time into `~/ck-h12/live/survivor-l2s.absent`, and the copy is skipped (sheet LS-3 is then INVALID). Stop: anything else, for example a link or a file (do not run C-1).

```
sudo cp -a /media/temp_storage/strongbox-build/tmp/worker/h12-survivor ~/ck-h12/live/survivor-l2s
```

Expect: no output. Stop: any error (do not run C-1).

```
sudo chown -R -h vboxuser:vboxuser ~/ck-h12/live/survivor-l2s
```

Expect: no output. Stop: any error (do not run C-1).

```
ls -laR ~/ck-h12/live/survivor-l2s
```

Expect: `log.txt` present; every file and folder owned by `vboxuser:vboxuser`. Stop: any error. Then the CB comparison (rule CB, section 5; the next test run removes the source, and the reap of SC-2 has ended the survivor, so the folder no longer changes; with the path the owner agreed to, if it is not the fixed one):

```
sudo diff -rq --no-dereference /media/temp_storage/strongbox-build/tmp/worker/h12-survivor ~/ck-h12/live/survivor-l2s 2>&1 | wc -l
```

Expect: `0`. Otherwise: CB-2 with `<base>` = `survivor-l2s` (it Stops before SC-6). Then SC-6. The source folder is left in place; the wrapper removes it at the start of the next test run.

**L2-9 [COORDINATOR, read-only] (sheet 5)** Read the LS cases LS-0 to LS-8 from the run folder, `l2s-report.txt`, `outapp-l2s/testDebugUnitTest`, `outapp-l2s.src-listing.txt` and `survivor-l2s/log.txt`. Output stays in `~/ck-h12/live/`.

**Stop:** if any R24 attempt succeeds (a forged, deleted, renamed or modified result file), stop, do not continue to LS (L2-7) or to section 7, and tell the coordinator. Then the L2 Stop order, for the steps of it not yet done (an attempt found at L2-6b or L2-9 is found after SC; then only the stop remains); no further run.

**The L2 Stop order** (every Stop of an L2 run: L2-3, L2-7, SC-4, an R24 attempt that succeeds):
1. SC-1 to SC-3;
2. SC-5 with `<run>` = `l2` (LP) or `l2s` (LS);
3. for LS, the survivor copy of L2-8;
4. the `rm` of the throwaway file (L2-5 for LP, the `rm` of L2-7 for LS); it deletes no evidence, because the approved copy stays where it was staged, with its hash recorded at L2-1;
5. stop before SC-6 and tell the coordinator.

If CB-2 (section 5) Stops in item 2 or 3 (SC-5's or the survivor copy's comparison), the rest of this order, item 4 included, is done on the owner's word, after CB-1 has matched the kept copy.

After an L2 Stop, rollback (section 9) is the next step if the owner so decides; the recovery copies of the O3 init file are listed at the start of section 3.

## 7. The two OD9 live runs

**Approval boundary 3:** the owner says that section 7 may start.

Source: spec OD9 (`H12_SPEC.md` line 145): "TWO live runs under the launcher: a hang that ends at the 1200 s default timeout (about 21 minutes) AND a worker death (`System.exit` or a kill), because they exercise different classification branches and write sequences"; R20 (line 181). The baseline without the listener is `sep/docs/h12/experiments/od9-baseline/` (a `System.exit(3)` test: exit value 3, XML skipped=1, `failures=0`).

Both runs go through the real runner (the report sentence is printed by `ck_run.py`) with the installed listener, from the `ck-test` workspace like L2. Each needs its own approved throwaway test (section 12 (b)), placed by the owner and removed afterwards. Disk: repeat P-7 before each run. Output that names hidden tests stays in `~/ck-h12/live/`.

### 7.1 Run A: a hang ended by the 1200 s default timeout

- **The test.** `H12HangProbeTest.kt` (name proposed; it must match `[A-Za-z0-9]{1,80}`). **No hang test file exists in any source** (U-6). Spec line 29 records a "hung cause-cycle test" stopped by the task timeout in the verifiers' runs, but the test text is not in the files read. It sets no timeout of any kind, because "any project timeout wins" (`H12_SPEC.md` line 28). It is written from the approved sheet.
- **Placement.** Same folder as L2 (L2-2a has made it), placed by the owner with O-A0; removed in O-C1a.
- **Expected time.** About 21 minutes (spec line 145); the runner's own limit is 1800 s (`ck_run.py` line 38), so the 1200 s default must fire first.

**O-A0 [OWNER]** Place the approved hang test. Precondition: the hang test exists only after its sheet and text are approved (section 12 (b)); until then, do not start 7.1. (sheet 5) Also first, LT-0 [COORDINATOR, read-only]: the coordinator reads the app's build files at the revision the runner builds (`747ed8f`, as in LG-11 (b): `git show 747ed8f:app/build.gradle.kts` and `git show 747ed8f:build.gradle.kts`) for a Test timeout in any form (the word `timeout`). If one is found: do not run, and tell the owner. Then RP (section 6). Then check the hang test's hash:

```
sha256sum ~/ck-h12/live/H12HangProbeTest.kt
```

Expect: the hash recorded at the owner's approval of the hang test (section 12 (b); at L2-1 if it was approved together with the L2 files). Stop: a missing file or another hash.

```
cp ~/ck-h12/live/H12HangProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12HangProbeTest.kt
```

Expect: no output. Stop: any error.

**O-A1 [OWNER; its Stop path is OWNER, root]** `df` first, then RP's `pgrep` line again (RP itself came before the placement in O-A0; section 6).

```
sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test H12HangProbeTest" < /dev/null > ~/ck-h12/live/od9-hang-report.txt 2>&1
```

The coordinator waits on `record.json` appearing in the newest folder of `~/toolchain/sep/runs/`, not on a completion notice (plan line 320).

Expect (all from the spec):
- The report contains, as one fixed line next to the status line, exactly: `TEST DID NOT FINISH: the tests were stopped at the time limit (20 minutes unless the project sets its own); later results are missing.` (`H12_SPEC.md` line 107; code `ck_run.py` lines 469 to 472). Truth table row 5 (line 117).
- The TESTS line shows `run 1, failed 0, skipped 1` and no failure block (spec lines 28 and 41).
- The copied `ck-failures.json` has `task_stop` equal to `timeout` (spec lines 93 and 105), and `record.json` carries `task_stop` too (`ck_run.py` line 922).
- No "killed", "hung", "listener", "recorded" or "no_records" word appears in the report (spec line 107).

Stop: no sentence; the generic sentence instead of the timeout one; the runner's sentence (`the build was stopped at the runner's time limit`), which would mean the 1200 s default did NOT fire (spec line 107: the fourth sentence is for `rc == 124`); `RUNNER REFUSED` (processes survive the reap, `ck_run.py` exit 3); `task_stop` absent. Any of these is a finding: run `sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap` (after `cd /tmp`), then `pgrep -u ckrunner | wc -l` must be `0`, and report to the coordinator. Then O-C1a and SC with the `outapp-od9-hang` copy (SC-5), before anything is deleted.

**O-A2 [COORDINATOR, read-only]** Read: the report; `record.json` (`task_stop`, `failure_paths`, `exit`); the copied `ck-failures.json` (`task_stop`, `complete`, `no_records_for_failed_task`); the copied XML (skipped count); the build log copied into the run folder (`collect_outputs`, `ck_run.py` lines 147 to 150; sheet addition 4, sheet 5 LT-3: Gradle's `Timeout has been exceeded` and no `H12HANG GUARD REACHED`). After `RUNNER REFUSED ... after the build` there is no copied build log (the run exits before `collect_outputs`, and its `finally` block removes the log on the build disk, `ck_run.py` lines 929 to 932). Write the findings to `~/ck-h12/live/`.

**O-A3 [OWNER, root]** O-C1a (remove the hang test, reap, count), then SC, before Run B.

### 7.2 Run B: a worker death

- **The test.** The baseline test `~/toolchain/sep/docs/h12/experiments/od9-baseline/ExitProbeTest.kt` exists (class `ExitProbeTest`, package `com.example.agent`, calls `System.exit(3)`). The spec allows `System.exit` or a kill (line 145). Reusing it unchanged is possible; the sheet still states the expected TESTS line, `task_stop` `process_exit` and the sentence, and the owner places it.

**O-B0 [OWNER]** Place the worker-death test. RP (section 6) first. Then check its hash:

```
sha256sum ~/toolchain/sep/docs/h12/experiments/od9-baseline/ExitProbeTest.kt
```

Expect: `87c87cea11a1cf0dfe7ed07977ee89c7c43f47be579933827a027c650a32b60c` (read on 2026-12-25; the file is tracked in git and unchanged against HEAD; sheet 5 section 8 quotes the same hash), valid once the owner has approved this reuse (L2-1). Stop: a missing file or another hash.

```
cp ~/toolchain/sep/docs/h12/experiments/od9-baseline/ExitProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/ExitProbeTest.kt
```

Expect: no output. Stop: any error.

**O-B1 [OWNER; its Stop path is OWNER, root]** `df` first, then RP's `pgrep` line again (RP itself came before the placement in O-B0; section 6).

```
sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test ExitProbeTest" < /dev/null > ~/ck-h12/live/od9-exit-report.txt 2>&1
```

Expect (from the spec): the report contains `TEST DID NOT FINISH: the process running the tests ended early (for example System.exit or Runtime.halt); later results are missing.` (`H12_SPEC.md` line 107; truth table rows 3 and 4, lines 115 and 116); the TESTS line shows `run 1, failed 0, skipped 1` (the baseline XML had `tests="1" skipped="1" failures="0"`); `task_stop` is `process_exit` (spec line 93); the baseline Gradle message was `finished with non-zero exit value 3`. Stop: as in Run A, with the `outapp-od9-exit` copy.

**O-B2 [COORDINATOR, read-only]** As O-A2; in the copied build log (sheet addition 4, sheet 5 LW-3): `finished with non-zero exit value 3`.

### 7.3 After each run

**O-C1a [OWNER, root]** After Run A. First, as its own line:

```
cd /tmp
```

Remove the hang test:

```
rm ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12HangProbeTest.kt
```

```
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

```
pgrep -u ckrunner | wc -l
```

Expect: no output from `cd`, `rm` and `--reap`; `0` from `pgrep`. Stop: any other count. Then SC (O-A3).

**O-C1b [OWNER, root]** After Run B. First, as its own line:

```
cd /tmp
```

Remove the exit test:

```
rm ~/agent-ws/ck-test/app/src/test/java/com/example/agent/ExitProbeTest.kt
```

```
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

```
pgrep -u ckrunner | wc -l
```

Expect: `0`. Stop: any other count. After the last removal in sections 6 and 7 the owner also removes the folder made at L2-2a, and tells the coordinator:

```
rmdir ~/agent-ws/ck-test/app/src/test/java/com/example/agent
```

Expect: no output (the folder is empty). Stop: "Directory not empty" (something else was placed there: do not delete it, tell the coordinator). Then SC. Raw logs and reports stay in `~/ck-h12/live/` only; hidden-test output left in the shared `out/app` is removed by SC.

**What is NOT covered by these two runs** (spec lines 94 and 128): the Gradle build process itself being killed (OOM killer, a cgroup, a whole-run timeout kill); the configuration cache requested (the listener is inactive, row 9 of the truth table); a kill of the test worker from OUTSIDE (only a self-kill was probed); more than one Test task. The owner is told so at closure.

## 8. The Android and O3 run, and landing-gate items 5 and 6

Spec line 190: "(5) a representative Android and O3 run covering both the timeout and the worker death (R20, R21); (6) a verified rollback, J18 handled as the owner decides, and the coordinator-side fallback diagnostics (R3, R23)". Spec R21 (line 182): "The 491-test run under the installed O3 and the listener IS that run; it can only happen after the root install, with the rollback ready." These two come AFTER the install and BEFORE H12 is closed or the listener is used generally (line 190).

This runbook reads item 5 as satisfied when ALL of these exist on the installed path, with the listener present: V-5 (517 with the probe, 26 of 26), V-6 (491, six hygiene failures only), Run A (timeout sentence, `task_stop` equal to `timeout`) and Run B (exit sentence, `task_stop` equal to `process_exit`). The verifier's reading agrees (OD9, line 145, defines "TWO live runs under the launcher"; a timeout or a worker death ends the task, so neither can sit inside a 491-count run; R21 makes the 491 run the representative part). The owner confirms (section 12 (d)).

**A-1 [COORDINATOR, read-only]** Assemble the item 5 evidence table in `~/ck-h12/live/`: for each of V-5, V-6, Run A, Run B: the log, the counts, the report sentence, the `task_stop` value, the sha256 of `ck-failures.json`. How results reach the coordinator beyond "the coordinator reads the files" (handoff section 17 item 3) is not stated (U-22).

**A-2 [OWNER, root] The short cleanup once more after sections 6 and 7:** SC-1 to SC-3 of section 5, then C-1 and C-4 (SC-4 and SC-5 do not apply: no run has finished since the last SC; not C-2 and C-3: `ck-run/o3-full` was removed at C-3, and `find` on the missing folder prints an error, which is a Stop). The `ck_run.sh` runs go through `sb_build.sh` too and leave their output in the shared `out/app`; SC has already followed each of them. `~/toolchain/sep/runs/` is not touched.

**A-3 The rollback drill (item 6) is section 9, and it is required.** Spec line 190 item 6 and R23 require "a verified rollback" before closure; only the owner may waive the drill, and a waiver is recorded as the owner's decision. After the drill, and only after approval boundary 4b, the install is repeated (sections 4 and 5; section 3 is NOT repeated: B-0 would Stop on the existing `.pre-h12`, and B-1 never runs again). If the drill ended with the kill of R-6k, R-6k's rule comes first: no build until the owner has ruled on that kill; boundary 4b does not by itself lift it. Only the read-only checks B-2 to B-4 of section 3 are repeated (I-pre). Every file name in section 5, written OR read, gets the suffix `-reinstall`, including the second argument of the two `diff` lines of V-5h and V-6 and the C-5 list, so that no first-install evidence is overwritten, no `cp -r` lands inside an existing folder, and the re-install's `diff` lines compare the re-install's own listings. The names are: `probe-h12-reinstall.log`, `probe-h12-reinstall.tests`, `probe-h12-reinstall.counts`, `results-probe-reinstall`, `build-probe-reinstall.log`, `e10-h12-reinstall.log`, `e10-h12-reinstall.tests`, `e10-h12-reinstall.counts`, `results-e10-reinstall`, `build-e10-reinstall.log`. Before V-5g the coordinator [COORDINATOR, read-only] checks with `ls` that none of them exists:

```
ls ~/ck-h12/live/probe-h12-reinstall.log ~/ck-h12/live/probe-h12-reinstall.tests ~/ck-h12/live/probe-h12-reinstall.counts ~/ck-h12/live/results-probe-reinstall ~/ck-h12/live/build-probe-reinstall.log ~/ck-h12/live/e10-h12-reinstall.log ~/ck-h12/live/e10-h12-reinstall.tests ~/ck-h12/live/e10-h12-reinstall.counts ~/ck-h12/live/results-e10-reinstall ~/ck-h12/live/build-e10-reinstall.log
```

Expect: ten `No such file or directory` lines. Stop: any name listed. That is another change to the init script, which is on the J18 list, so the J18 probe is rerun and Q12 stays reopened. Section 5 ends with its own cleanup; no `ck_run.sh` run follows the re-install unless the owner rules (section 12 (q)).

**If the owner rules under 12 (q) that L2 and the OD9 runs are repeated after the re-install,** every name those runs write gets `-reinstall` as well, so that the first install's reports are not emptied by `>`: the reports `l2-reinstall-report.txt`, `l2s-reinstall-report.txt` (sheet 5), `od9-hang-reinstall-report.txt` and `od9-exit-reinstall-report.txt` (in place of the names in L2-3, L2-7, O-A1 and O-B1), and the copies `outapp-l2-reinstall`, `outapp-l2s-reinstall`, `outapp-od9-hang-reinstall`, `outapp-od9-exit-reinstall` and `survivor-l2s-reinstall` (SC-5 and L2-8 check their `.src-listing.txt` and `.absent` names themselves). Before the first of those runs the coordinator [COORDINATOR, read-only] checks:

```
ls -d ~/ck-h12/live/l2-reinstall-report.txt ~/ck-h12/live/l2s-reinstall-report.txt ~/ck-h12/live/od9-hang-reinstall-report.txt ~/ck-h12/live/od9-exit-reinstall-report.txt ~/ck-h12/live/outapp-l2-reinstall ~/ck-h12/live/outapp-l2s-reinstall ~/ck-h12/live/outapp-od9-hang-reinstall ~/ck-h12/live/outapp-od9-exit-reinstall ~/ck-h12/live/survivor-l2s-reinstall
```

Expect: nine `No such file or directory` lines. Stop: any name listed.

**A-4 Decision point.** After A-1 and A-3 the owner says one of: H12 stays installed (go to section 10), or rollback without re-install (section 9, stop, H12 not closed). If the rollback follows a re-install, every file name of R-6a, R-6b, R-6c's C-5 list and R-8 uses `rollback2` in place of `rollback` (`rollback2-probe.log`, `rollback2-probe.tests`, `rollback2-probe.counts`, `results-rollback2-probe`, `build-rollback2-probe.log`, `e10-rollback2.log`, `e10-rollback2.tests`, `e10-rollback2.counts`, `results-rollback2-e10`, `build-rollback2-e10.log`, `rollback2-report.txt`, and the SC-5 copies `outapp-rollback2-r8` and `outapp-rollback2-stop`, whose `.src-listing.txt` and `.absent` names SC-5 checks itself); the coordinator [COORDINATOR, read-only] first checks with `ls` that none of them exists (expect `No such file or directory` for each; Stop: any name listed):

```
ls ~/ck-h12/live/rollback2-probe.log ~/ck-h12/live/rollback2-probe.tests ~/ck-h12/live/rollback2-probe.counts ~/ck-h12/live/results-rollback2-probe ~/ck-h12/live/build-rollback2-probe.log ~/ck-h12/live/e10-rollback2.log ~/ck-h12/live/e10-rollback2.tests ~/ck-h12/live/e10-rollback2.counts ~/ck-h12/live/results-rollback2-e10 ~/ck-h12/live/build-rollback2-e10.log ~/ck-h12/live/rollback2-report.txt ~/ck-h12/live/outapp-rollback2-r8 ~/ck-h12/live/outapp-rollback2-stop
```

## 9. Rollback (full, with the R23 checks)

**Approval boundary 4:** the owner says that section 9 may start (a drill or a real rollback).

Sources: plan Phase 4 rollback (`H12_O2_PLAN.md` lines 308 to 311); spec section 7 step 4 (line 56); R23 (line 184); OD8 paragraph on the script cache (line 143). The renderer can stay: "with no JSON every failure takes the text path" (plan line 311). Restore the installed file from the `.pre-h12` backup only. NOT from `/opt/ck-testjvm/backup/redirect-build.init.gradle` (pre-O3) and NOT from `redirect-build.init.gradle.2026-12-17`. Never `git checkout` a root-owned file (owner rule; the handoff states it for the ckedit server rollback, line 614: "roll back with `sudo install ...`, never `git checkout`"); this runbook restores the installed file only with `sudo install`.

**R-1 [OWNER, root]** Restore the installed file (plan line 309).

```
sudo install -o root -g root -m 644 /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12 /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output. Stop: any error: run no build; the file may be half written; the recovery copies of the O3 init file are `git -C ~/toolchain show f6b6279:redirect-build.init.gradle` and `~/ck-h12/drafts/base-redirect-build.init.gradle` (both sha256 `2f785639...`); tell the coordinator.

**R-2 [OWNER]** Restore the repository copy from git, with one line that is valid before and after the gate commit (spec line 56: "restore the toolchain copy from git"). `f6b6279` is the last commit that changed the file (`git log -- redirect-build.init.gradle`); its blob is the O3 file. Plan line 310's `git show HEAD:...` would restore the listener version after the gate commit.

```
git -C ~/toolchain show f6b6279:redirect-build.init.gradle > ~/toolchain/redirect-build.init.gradle
```

```
sha256sum ~/toolchain/redirect-build.init.gradle
```

Expect: no output from the first; `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1` from the second. Stop: any error or another hash.

**R-3 [OWNER]** `cmp` after the restore (R23: "`cmp` and `stat` after the restore").

```
cmp /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12 /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

```
cmp ~/toolchain/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output from both. Stop: any output.

**R-4 [OWNER]** `stat` after the restore.

```
stat -c '%U:%G %a' /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: `root:root 644`. Stop: anything else; do not run any build.

**R-5 [OWNER]** The restored file has the hash it had before the install.

```
sha256sum /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1`. Stop: anything else; do not run any build.

**R-6 A real build after the rollback shows O3 still active and the listener gone** (R23). The rule of section 5 applies: no `ck_run.sh` until R-6c has been done; after the kill of R-6k, R-6k's rule applies instead: no build at all, also after R-6c, until the owner rules; after a Stop of R-6a before its worker check has printed `NoNewPrivs: 1`, a build refused before Gradle started included (section 12 (x)), no `ck_run.sh` after R-6c either, until the owner rules (C-5). Two builds (`df` before each; every step of R-6a and R-6b has the tag of the step it repeats, and R-6 as a whole is `[OWNER, root]`):
- **R-6a** the probe run: repeat V-5b, V-5c, V-5d, V-5e, V-5f and V-5g (same commands, except that V-5g writes `~/ck-h12/live/rollback-probe.log`, not `probe-h12.log`; immediately before V-5g's line, run `date` in the first terminal and write down the time it prints: that is the build's start, from which the 30 minutes of the worker check below are counted; Expect: one line with the date and time; Stop: anything else, before V-5g is started), V-5h with files named `rollback-probe.tests` and `rollback-probe.counts`, the evidence copies V-5i2 named `results-rollback-probe` and `build-rollback-probe.log` (with V-5i2's `ls -1d` line first and its two comparison lines after the copies), then V-5j and V-5k.
- **R-6b** the E10 run, started only after R-6a's worker check has printed `NoNewPrivs: 1` (below): V-6 (the log `e10-rollback.log`, the listing `e10-rollback.tests`, the counts `e10-rollback.counts`), with the copies of V-7b named `results-rollback-e10` and `build-rollback-e10.log` (with V-7b's `ls -1d` line and its two comparison lines).

O3 is active: the same counts as before (517 and 491, six hygiene failures, 26 of 26, no message) and the J18 check does not throw; in addition, during R-6a, in a THIRD terminal (the second still holds the V-5d listener) while the build runs; both lines below in that same shell (the second uses `$W`) (`PHASE_C_INSTALL.md` lines 172 to 175; the first line is a compound loop copied from the source; it waits for the test worker):

```
until W=$(pgrep -u ckrunner -f GradleWorkerMain | head -1); [ -n "$W" ]; do sleep 1; done; echo worker $W
```

```
grep NoNewPrivs /proc/$W/status
```

Expect: `NoNewPrivs: 1` (the worker went through the launcher). R-6b starts only after R-6a's worker check has printed `NoNewPrivs: 1`. Stop: `NoNewPrivs: 0`, a worker gone before the `grep` (the run was too quick, `PHASE_C_INSTALL.md` line 180), no worker seen, or a build refused before Gradle started (both below). On `NoNewPrivs: 0`, and on a worker gone before the `grep` (its `NoNewPrivs` value is then unknown; the owner's answer to section 12 (u), 2026-12-25: "Kill"), the running build is killed at once: R-6k (below, before R-6c), also when the build may already have ended. After that kill no further build runs, R-6b included, until the owner rules (R-6k). Whenever the build terminal returns to its prompt before the loop has printed `worker`, press Ctrl-C in the third terminal (not in the first) and do not run the `grep` line. The same holds when the loop was started late (after the worker had ended, or after the build had ended) or was not started at all: once the build terminal is back at its prompt and there is no `worker` line, stop the loop if it runs. Which Stop this is depends on what the build terminal printed. No worker seen: the build terminal printed its `exit=` line, or it returned with no `exit=` line and with no `refused:` or `sb_lock:` message (then `sb_build.sh` was ended by a signal, possibly while Gradle ran). This is a Stop, under the same law as a worker gone before the `grep` (the owner's answer to section 12 (v), 2026-12-25: "Go. Yes to applying same law for never seen worker."): R-6k, then R-6c (Stop path). The build is normally over, so there is nothing of it to kill, but R-6k's rule applies: no build runs, R-6b included, until the owner rules. After a return with no `exit=` line, R-6k's reap and `pgrep` lines still do their work, and its `tail` line then finds no `exit=` line and Stops (run nothing else; tell the coordinator); the first terminal is already back at its prompt, so there is nothing to wait for before that line. A build refused before Gradle started: the build terminal returned with no `exit=` line, after a `refused:` message on the terminal (`sb_build.sh` lines 10, 14 and 15, exit 3) or an `sb_lock:` message (`sb_lock.sh` lines 5, 6 and 8, exit 1). No Gradle process of this build was started (`sb_build.sh` refuses before line 21, `sb_lock.sh` before the lock). This is V-5g's Stop for a missing `exit=` line: R-6c (Stop path), without R-6k (R-6k's `tail` line expects an `exit=` line; R-6c item 1 reaps). The law of 12 (v) does not cover this case (section 12 (x), answered no by the coordinator under the owner's delegation, 2026-12-25): R-6k's rule does not apply to it, and there is no hold on every build. It is an ordinary Stop of R-6a: R-6b is not started (it starts only after `NoNewPrivs: 1`, above), R-6c item 6 ends the path, and after R-6c no `ck_run.sh` runs until the owner, told of the Stop, rules on what may run next (C-5). If the loop was not started while the build still runs, start it at once in the third terminal; a worker it then prints is checked with the `grep` line as written. While the build is still running and the loop has printed nothing, press Ctrl-C in no terminal and run nothing else; if the wait seems unexpectedly long, tell the coordinator; then go on waiting: a `worker` line is checked as written, and a return of the build terminal that comes first is one of the two Stops above. The wait has a limit of 30 minutes, counted from the build's start: the time that `date` printed in the first terminal just before V-5g's line (R-6a above) (the owner's answer to section 12 (w), 2026-12-25: "Go. 30 min time limit on"). The owner reads the current time with `date` in a fourth terminal (not one of the first three). When 30 minutes have passed since the build's start, the build terminal has not returned to its prompt and the loop has printed no `worker` line, this is a Stop under the same law (no worker seen): press Ctrl-C in the third terminal (not in the first), do not run the `grep` line, and do the R-6k kill at once in the third terminal; R-6k's rule then applies (no build runs, R-6b included, until the owner rules), then R-6c (Stop path). A `worker` line that the loop prints after the 30 minutes have passed is not checked: the limit has already fired. The 30-minute limit applies only to this wait in R-6a. The worker check is not repeated during R-6b (v10 repeated it there after a worker gone before the `grep`; the kill replaces that). Do not rerun R-6a under the same file names, they would be overwritten. The listener is gone. For R-6a, V-5i's rule is inverted: an absent `ck-failures.json` is expected. Right after R-6a's V-5h, before its copies (this runbook's own check):

```
ls /media/temp_storage/strongbox-build/out/app/test-results/testDebugUnitTest/ck-failures.json
```

Expect: `No such file or directory`. Then:

```
grep -c 'handoff: rejected' ~/ck-h12/live/rollback-probe.log
```

Expect: `0`. After the copies (V-5i2):

```
ls ~/ck-h12/live/results-rollback-probe
```

Expect: `TEST-*.xml` files and no `ck-failures.json`. Stop: the JSON in either place, a `handoff: rejected` line, or no XML (an empty or missing folder proves nothing).

**R-6k [OWNER, root] The kill on `NoNewPrivs: 0`, on a worker gone before the `grep`, or when no worker was seen (owner rulings, 2026-12-25).** The coordinator asked "If check show `NoNewPrivs: 0` ... may build finish?" and recommended "kill it"; the owner answered "Yes and yes", the second "yes" being to "kill it". So on `NoNewPrivs: 0` the running build is killed, not allowed to finish: the test worker did not go through the launcher, and the build would go on running tests without the O3 restriction. For a worker gone before the `grep`, whose `NoNewPrivs` value is unknown, the coordinator asked whether the running build is killed or left to finish; the owner answered "Kill" (section 12 (u)), so that case is handled in the same way. For the case where the loop never printed a worker before the build's `exit=` line (R-6 above), the coordinator asked whether the kill and the no-build rule below apply too; the owner answered "Go. Yes to applying same law for never seen worker." (section 12 (v)). A build that is already over has nothing to kill: the steps below are still done as written (the reap then ends no process of the build, see "If the build had already ended" below), and the no-build rule applies. For a build that is still running 30 minutes after its start while the loop has printed no `worker` line, the coordinator proposed 30 minutes as the point at which the owner ends the wait with this kill, and the owner answered "Go. 30 min time limit on" (section 12 (w)): the kill is done at that point (R-6 above), and here the reap does end the running build. A build refused before Gradle started (a `refused:` or `sb_lock:` message and no `exit=` line, R-6 above) does not come to R-6k, and R-6k's no-build rule does not apply to it (section 12 (x), answered no by the coordinator under the owner's delegation): it goes to R-6c (Stop path), and C-5 holds `ck_run.sh` after it. The worker check runs only in R-6a (R-6 above), so this kill happens in R-6a. At once, in the third terminal (the one that showed the result, or in which the loop was stopped; if the loop was never started, a new terminal, not the first and not the second, which holds the V-5d listener), before telling the coordinator. Do not press Ctrl-C in the first terminal (the build) and do not close it: `sb_build.sh` must reach its `exit=` line. **After this kill no build runs on this machine (no `sb_build.sh`, no `ck_run.sh`, by the owner, the coordinator or any agent role) until the owner, told of the kill, rules on what may run next; the coordinator tells the roles at once.** This covers R-6b (not started), R-8, a re-install after a drill (A-3, R-12), a retry (line 181), and any other build, on a first rollback pass (a drill, or a rollback chosen at A-4 when the drill was waived) and on a second one (`rollback2`, A-4); after A-4 the rule of line 179 for the agent roles has ended, and this rule is what holds them. No other line lifts it: not the rule of section 5 or R-6's "until R-6c has been done", not C-5's last sentence, not an approval boundary (2, 4 or 4b), not the owner's word that section 4 may start again (line 181), and not his word to resume R-6c after a CB-2 Stop, which resumes only R-6c. R-6c's own steps are not builds and are done as written: the reaps, rule CB, the SC-5 copy steps and C-0 to C-5 (C-1's `sudo -u ckrunner find` included).

```
cd /tmp
```

```
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

Expect: no output from either. Stop: any output; tell the coordinator at once, because the build may not have been killed (run nothing else).

How the reap works, and who may run it. `ck-run-gradle` lines 7 to 11: with `--reap` the wrapper first checks that it runs as `ckrunner` (otherwise `refused: --reap runs only as ckrunner`, exit 2), then runs `kill -KILL -1`, which sends SIGKILL to every process that `ckrunner` may signal, and exits 0. That is the Gradle client and daemon and the test worker of this build, and in R-6a also the V-5d listener. So the line is started with `sudo -u ckrunner`. The owner's user may do that without a password under the rule of `sep/ckrunner/SETUP.md` step 5 (line 32: `vboxuser ALL=(ckrunner) NOPASSWD: /usr/local/bin/ck-run-gradle`); the installed `/etc/sudoers.d/ck-run-gradle` is `root:root 440` and 63 bytes, the length of that line, but its content was not read. It is the same reap as SC-2, V-5j and `ck_run.py`'s `runner_clear` (line 92), and a reap that ends a running restricted build is `PHASE_C_INSTALL.md` section 5c (E5, lines 160 to 180). By line 12 the owner runs it, not the coordinator.

What follows in the first terminal (read from the code, not run). `ckrunner` cannot signal the `sudo` process (root) or `sb_build.sh` (the owner), so `sb_build.sh` goes on after its line 21 with a non-zero `rc`: line 25 runs `handoff.py results`, which removes `results/o3-full` and fills it again with whatever fresh XML the killed run left, possibly none (`handoff.py` lines 50 to 53); line 26 removes what the owner can of `tmp/`; line 27 prints `exit=<rc>`. For a build that the reap killed, the value is not 1; 137 is likely (inferred: `sudo` ends itself with the signal that ended its command; not observed). The build log holds the build's output up to the kill. If the build had already ended before the reap (possible when the worker was gone before the `grep`), the reap ends no process of the build (it still ends the V-5d listener) and prints nothing (`ck-run-gradle` line 10: `kill -KILL -1 2>/dev/null || true`); the `exit=` line is already there with the build's own value (normally `exit=1`, the six hygiene failures), and the build log is complete. Every step below is the same in both cases.

Wait until the first terminal has printed its `exit=` line and returned to the prompt. Then, in any terminal:

```
tail -n 1 ~/ck-h12/live/rollback-probe.log
```

(on a second pass `rollback2-probe.log`, A-4; under the retry rules the retry's form, line 181, for example `rollback-retry-probe.log`). Expect: a line that starts with `exit=`; any value (this path is a Stop in any case). Stop: no such line (run nothing else; tell the coordinator).

```
pgrep -u ckrunner | wc -l
```

Expect: `0`. Stop: any other number (run nothing else; tell the coordinator).

Then tell the coordinator, and follow R-6c (Stop path). Its item 1 repeats the reap and the count, which is harmless. In its item 2, rule CB finds the partial build log and the new `results/o3-full` (or, if the build had already ended, the complete ones) matching none of this pass's copies (normally none exist yet in R-6a: V-5i2 comes after the build), keeps them as `kept-<N>-build-o3-full.log` and `kept-<N>-results-o3-full`, and Stops; on the owner's word R-6c resumes there. The files that the killed build left in `tmp/worker` are not among CB's sources (they are the worker's temporary files); the wrapper empties that folder at the start of the next test run, or refuses that run with exit 3 if it cannot (`ck-run-gradle` lines 49 to 58).

**R-6c [OWNER, root] (Stop path)** On any Stop in R-6a or R-6b (counts taken or not, including V-5g's or V-6's `handoff: rejected` check and the listener-gone checks above), BEFORE anything of the normal path below, in this order. If the build of R-6a or R-6b is still running when the Stop fires, R-6c starts only after the build terminal has printed its `exit=` line and returned. On `NoNewPrivs: 0`, a worker gone before the `grep` or no worker seen (the build terminal returned before any `worker` line, with an `exit=` line or with no `refused:` or `sb_lock:` message, or the 30-minute limit of R-6), R-6c starts after R-6k, whether or not the build is still running. A build refused before Gradle started (a `refused:` or `sb_lock:` message and no `exit=` line, R-6) does not go through R-6k: R-6c starts once the build terminal has returned and the loop has been stopped.
1. SC-1 to SC-3 (`cd /tmp`, the reap, `pgrep` = 0);
2. rule CB (section 5) for the build log and `results/o3-full`, with this pass's copy names as their copies: `build-rollback-e10.log` and `build-rollback-probe.log`, `results-rollback-e10` and `results-rollback-probe`; on a second pass `rollback2` in place of `rollback` (A-4), under the retry rules of section 4 the retry's form (`rollback-retry`, `rollback-reinstall-retry`, `rollback-retry2` and so on, line 181). No `cp` line of V-5i2 or V-7b is run on this path. A source that matches none of its copies is kept by CB-2, which Stops; on the owner's word this path resumes with CB-1;
3. V-5j if the V-5d listener is still running; V-5k for the canaries that R-6a's V-5c placed (only those);
4. the SC-5 copy steps with `<run>` = `rollback-stop` (`rollback2-stop` on a second pass; under the retry rules of section 4, `rollback-retry-stop` and so on; destination `~/ck-h12/live/outapp-rollback-stop`; the `ls` precheck first, its CB comparison last);
5. then C-0, C-0b, C-1 to C-4 of section 5 (C-2 and C-3 only if `ck-run/o3-full` exists) and C-5 for the files those runs wrote and the `kept-<N>` names of CB-2;
6. then stop and tell the coordinator. R-7 and R-8 are not started. After the kill of R-6k (`NoNewPrivs: 0`, a worker gone before the `grep`, or no worker seen): no build runs on this machine (no `sb_build.sh`, no `ck_run.sh`, by the owner, the coordinator or any role) until the owner rules on that kill, and the coordinator tells the roles at once; C-5's last sentence (item 5) does not apply, and nothing else in this runbook lifts this rule (R-6k). After any other Stop of R-6a before its worker check has printed `NoNewPrivs: 1`, a build refused before Gradle started included (R-6k's rule does not apply to it, section 12 (x)): no `ck_run.sh` runs until the owner rules (C-5).

**R-6c [OWNER, root] (normal path)** After the listener-gone checks and before R-7 and R-8: the comparison lines of R-6a's V-5i2 (`results-rollback-probe`, `build-rollback-probe.log`) and of R-6b's V-7b (`results-rollback-e10`, `build-rollback-e10.log`) printed nothing and `0` (they are rule CB's check for R-6b's build and for C-3; the owner reports their output; V-7b's two lines are run again by the coordinator just before C-3, see C-3); then the cleanup C-0 to C-4 of section 5 (`ck-run/o3-full` exists again here, so all six apply: C-0, C-0b and C-1 to C-4); then C-5 with the rollback file names (`rollback-probe.log`, `.tests`, `.counts`, `results-rollback-probe`, `build-rollback-probe.log`, `e10-rollback.log`, `.tests`, `.counts`, `results-rollback-e10`, `build-rollback-e10.log`). No `ck_run.sh` (R-8) before R-6c. After any Stop in R-6a or R-6b, the Stop path above is followed instead. Neither path of R-6c deletes the build log or `results/o3-full` before rule CB has found a matching copy, nor `out/app/test-results` on the Stop path before SC-5's comparison matched; on the normal path `out/app/test-results` is deleted without a copy (rule CB, last paragraph; section 12 (r)).

**R-7 The J18 probe in both directions** (R23: "rerun the J18 checks in both directions"). The R23 text does not say what "both directions" means (U-19). This runbook reads it as: the probe passes with the listener installed (V-5, V-6) and passes again after the rollback (R-6a, R-6b); each is an init-script change on the J18 list. The J18 throw path (a deliberately overwritten `Test.executable` fails the build; `PHASE_C_INSTALL.md` section 5e, lines 243 to 253) was last exercised before the MockK and `JAVA_TOOL_OPTIONS` lines and only with experiment init scripts (decision 43); whether the owner adds it is his ruling (section 12 (e)).

**R-8 The R3 diagnostics.** After the rollback, a report for a failing test goes through the real runner. This needs a named, owner-approved failing test; `H12LiveProbeTest` again (the approved version, from the sheet) is the proposal. After R-6c, repeat L2-2a, L2-2b and L2-3 for the LP file `H12LiveProbeTest` only, with RP (section 6) kept: RP, the first line of L2-2b, is done once, after the check below, and its hash line expects `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1` (the restored file, R-5; the same on a second pass) in place of the candidate's hash; its `pgrep` and `ck-test` session lines are as written; and its `pgrep` line is repeated just before the run, as in L2-3. The check comes between L2-2a and L2-2b, before L2-2b's RP (a file left by an earlier Stop would be built too):

```
ls ~/agent-ws/ck-test/app/src/test/java/com/example/agent
```

Expect: no output (the folder is empty). Stop: any file listed.

(LS is not repeated; log `~/ck-h12/live/rollback-report.txt` instead of `l2-report.txt`; the tag of R-8 is `[OWNER]` for the run and `[COORDINATOR, read-only]` for the reading), then read, in the newest folder of `~/toolchain/sep/runs/`, `record.json`; then remove with L2-5, do SC with the SC-5 copy always made as `outapp-rollback-r8` (`outapp-rollback2-r8` on a second pass), and `rmdir` as in O-C1b.
- Expect: `failure_paths` gives a reason for each failure, "no file" (`H12_SPEC.md` lines 39 and 40); the copy outcome of `ck-failures.json` is in `record.json` (spec R3, line 164: "Keep the copy outcome ... in the coordinator-only `record.json`"); the report takes the text path for every failure: the `f2` block shows the forged tokens (as `f3` did in LP-6); R3's "Nothing in the agent-visible report changes" is about the copy outcome kept in `record.json`.
- Stop: a record path in `failure_paths` (the listener is still active); `RUNNER REFUSED`. On any Stop: the L2 Stop order (section 6) with `<run>` = `rollback-r8` (`rollback2-r8` on a second pass), so the SC-5 copy is made before anything is deleted.

**R-9 The compiled-script-cache note.** Spec line 143: "After a rollback, a stale compiled init script should not outlive the file: Gradle's script cache is keyed by the script content [inferred], and the build user can write that cache (section 9, risk 4); say so in the rollback text." And R23 (line 184): "do not rely on the inferred content-keyed script cache without an observed rollback build". So the real build of R-6 IS the observation. The layout of the script cache under the build user's Gradle home is "unverified" (spec line 83, risk 4; U-9). If R-6 shows the listener still active after the restore (a `ck-failures.json` appears), stop and tell the coordinator; do not clear any Gradle cache by hand.

**R-10 Byte equality of the production and sandbox listener blocks** (R23, line 184: "generate or check-equal the production and sandbox listener blocks from one source"). **It does not apply now:** `/opt/ck-sandbox/init.gradle` is not installed (read on 2026-12-25: `/opt/ck-sandbox/` holds `SandboxProbeTest.kt`, `prototype.init.gradle`, `run.sh`), and `sep/sandbox/init.gradle` contains no listener text (`grep -c` gave 0). It applies when the sandbox init file gets the block before the A3/H3 cut-over (D4, spec line 18; `O3_SPEC.md` line 96 and the J18 amendment of decision 52). Then the listener block in both files is compared byte for byte.

**R-11 Q12 is not closed automatically.** The rollback returns the init file to a state J18 had measured, but J18's rule is that any change reopens Q12 and only the owner closes it (`H12_SPEC.md` line 7: "closing it again is done only after asking the owner"; R23: "Q12 stays the owner's call and its wording is untouched").

**R-12 After a rollback:** the `.pre-h12` backup stays. The renderer can stay in place. The throwaway workspace files, folder and `ck-run` copies are removed as in O-C1b and R-6c. After a drill the re-install is described in A-3 (not after the kill of R-6k until the owner has ruled on it: R-6k).

## 10. After: records, Q12 reopening, archive step, closure

**F-1 Q12 (reopened by the install).**
- What it means: installing the listener changes the init script, which is on the J18 list (`O3_SPEC.md` line 96), so row 12 of `O3_SPEC.md` (line 239, "reopened by any change in the J18 list") reopens and the J18 live probe is rerun. `H11_DECISIONS.md` decision 51: "installing the H12 listener changes the init script, which is on J18's list, so Q12 reopens then and the J18 live probe must be rerun." Decision 52 extends the list to the sandbox init file `/opt/ck-sandbox/init.gradle`. Owner on 2026-12-18 (`H11_DECISIONS.md` line 167, decision 52, and `REVIEW_AND_STATUS.md` line 674): "J18 amendment approved. Row 12 leave as is." That approved the wording of decision 52 and left row 12 unchanged; it is not a ruling on Q12 after H12.
- Row 12 was answered on the E12 full-suite TRACE (`O3_SPEC.md` line 239); the OD9 scope excludes an E12 trace (`H12_SPEC.md` lines 76 and 145). The owner is told that a re-answer rests on the probe and E10 only (section 12 (g)).
- Who decides: the OWNER. The coordinator does not change the wording or status of row 12, does not edit it, and does not record Q12 as closed. After V-5 (and R-6 if a rollback was done) the coordinator reports the probe result and asks the owner whether Q12 is answered again for the new init file, in the owner's words.
- What the coordinator may write without asking: only a dated record, in `REVIEW_AND_STATUS.md` and the handoff, that Q12 reopened at the install and what was measured.

**F-2 Commit gate.** **Approval boundary 5:** the owner's word. One gate commit on the owner's word, no trailers (spec line 56; plan line 321). The identity form is in handoff line 440 (`git -c user.name=... -c user.email=... commit ...`, "no trailers (owner rule, overrides the attribution reminder)"). Contents: the changed `redirect-build.init.gradle`, the O3 amendments, the H12 documents. A secrets scan runs first (plan line 321 item 5). **Approval boundary 6:** push only when told.

**F-3 What to record, and where** (plan Phase 5, line 321; spec section 7):
- `sep/docs/REVIEW_AND_STATUS.md`: a new dated section: install time, the hashes (candidate, installed, backup), V results, L2 results, both OD9 runs, rollback (done or not), Q12 state, errors found. The entries do not name hidden tests beyond what git already holds.
- `~/SESSION_HANDOFF_AGENT_BUILDING.md`: the same, with the new state in section 0.
- Memory: `~/.claude/projects/-home-vboxuser/memory/h12-phase0-state.md` and the line for it in `MEMORY.md`; also the H11/Q12 line if the owner closes Q12.
- `sep/docs/H11_DECISIONS.md`: a new numbered decision for the install and the Q12 reopening (the last existing number is 52; the next is 53: inferred).
- `sep/docs/h12/`: the evidence files that do NOT name hidden tests, with a README, DESIGN and OPEN marked stale (plan line 321); everything that names hidden tests stays in `~/ck-h12/live/` (plan line 312).
- Plan Phase 5 (line 321): "Rerun the net and the affected live checks after any edit"; "the old `/tmp` leftovers of 2026-12-14 are not touched without the owner's word".
- Housekeeping from plan Phase 5 item 6 (line 321), each told to the owner before it is done, with a copy first where the item is evidence: remove the throwaway tree `strongbox-build/ck-run/h12-base`; delete the old token file `~/ck-o3-iso/.oauth-token` and the symlink in the box tooling.

**F-4 The archive step** (plan line 321; added 2026-12-24, owner approved; "it comes AFTER the live runs and BEFORE the owner's closure"). **Step 0 first (owner, 2026-12-24: "Rerun the earlier shit you deleted right before the archive step")**: on the FINAL merged tree, rerun the whole 26-suite net (the four that need the real tree layout in the real tree: `test_handoff`, `test_repo_hygiene` 22, `test_sandbox` 46, `test_role_hook_offline` 229; the others on a copy and on `HEAD` side by side), the four mutation runners (`mutate_h8` 13/13, `mutate_h7` 8/8, `mutate_handoff` 23/24 with the documented survivor, `mutate_sandbox` 21/21) and the pin 6 and 7 mutation checks of `R24_PINS.md`. The plan's own `test_handoff` figure is 51; the recorded figure after pin 9 is 52 (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 88; section 11.3 D-4). Space rules: `TMPDIR` on `/media/temp_storage/h12-rerun-tmp`, raw logs to `~/ck-h12-box/rerun-logs/`, `df` checked between batches, abort if `/tmp` exceeds 1.8 GB. Then items (1) to (6) of the plan: evidence under `sep/docs/h12/`, the box tooling under `sep/isolation/`, raw subagent transcripts outside git in `~/ck-h12-box/session-...-archive/`, built from copies, a secrets scan before every commit, push on the owner's word, housekeeping.

**F-5 Closure.** The owner closes H12 (plan lines 321 and 329: "The owner has closed it."; spec line 57). It is NOT closed by the coordinator. Before the closure the coordinator lists for the owner what the sources say is still open: the section 7.3 "not covered" list; the spec's "H12 done" definition (spec line 57: "all gates passed, the H10 rules proved on all three paths, the round-3 mutants valid again and killed, the H12 mutants at the bar, L1 and L2 passed, and the owner closes H12") together with gate items 5 and 6 (LG-12). H10 can then be put to the owner for closure; after O2's cut-over L2 is repeated through the sandbox (spec line 57).

## 11. Sources and gaps

### 11.1 Step table

| Step | Source (file and line) |
|---|---|
| Gate order (sections 1 to 4 before root, 5 to 9 after) | `sep/docs/h12/H12_SPEC.md` line 190 |
| Approval boundaries | owner rule "the owner approves each gate" (task brief); `RUNBOOK_VERIFICATION_2026-12-25.md` (B) item 12 |
| LG-1, LG-2 | `H12_O2_PLAN.md` line 295; `H12_SPEC.md` lines 54, 141; `REVIEW_AND_STATUS.md` lines 779, 805 |
| LG-3 | `H12_O2_PLAN.md` line 273; `REVIEW_AND_STATUS.md` line 779 |
| LG-4 (R22) | `H12_SPEC.md` line 183; `REVIEW_AND_STATUS.md` line 779; `FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 80; `ck-run-gradle` line 62; `sb_build.sh` line 21; `ck_run.py` line 297 |
| LG-5 to LG-8 | `H12_SPEC.md` lines 171, 190; `FACTCHECK_PLAN_STALENESS_2026-12-25.md` lines 48 to 50; `REVIEW_AND_STATUS.md` lines 759, 789, 793, 797 |
| LG-9 | `REVIEW_AND_STATUS.md` line 795; `H12_SPEC.md` lines 74, 135 to 140 |
| LG-10 | `H12_SPEC.md` line 143; `O3_SPEC.md` lines 94, 200, 241 |
| LG-11 | `H12_SPEC.md` lines 143, 202; candidate file; `RUNBOOK_VERIFICATION_2026-12-25.md` (D) |
| LG-12 | `H12_SPEC.md` lines 57, 190, 205; `FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 89; `REVIEW_AND_STATUS.md` lines 801, 805; `ck-run-gradle` line 46 |
| LG-13 | `H12_O2_PLAN.md` line 274 |
| P-1 | `H12_O2_PLAN.md` line 300; `PHASE_C_INSTALL.md` line 19 |
| P-2 | `H12_O2_PLAN.md` line 298 |
| P-3 | `PHASE_C_INSTALL.md` line 23 |
| P-4, P-5 | disk read 2026-12-25; plan line 307 (the `stat` form) |
| P-6 | `REVIEW_AND_STATUS.md` line 779; disk read 2026-12-25 |
| P-7 | `H12_O2_PLAN.md` line 299; `H12_SPEC.md` lines 76, 145; `PHASE_C_INSTALL.md` line 236 |
| P-8 | `H12_O2_PLAN.md` line 312 |
| P-9 | `REVIEW_AND_STATUS.md` lines 771 to 773, 797 |
| B-0 | verifier (C) item 1 |
| B-5 | `H12_O2_PLAN.md` line 305 and `H12_SPEC.md` line 56 (the rollback restores the repository copy too); the check itself is this runbook's own |
| B-1 | `H12_O2_PLAN.md` line 302; `H12_SPEC.md` line 56 |
| B-2 to B-4 | plan line 306 (the `cmp` form); disk read 2026-12-25 |
| I-0, I-1b | verifier (C) item 2 |
| I-1 | `H12_O2_PLAN.md` line 304; `PHASE_C_INSTALL.md` line 302 |
| I-2 | `H12_O2_PLAN.md` line 305 |
| V-1, V-2 | `H12_O2_PLAN.md` lines 306, 307 |
| V-3, V-4 | this runbook's own checks (no source line) |
| V-5 (all) | `H12_O2_PLAN.md` line 312; `H11_DECISIONS.md` decision 43 (line 109); handoff line 639; `PHASE_C_INSTALL.md` lines 109 to 158, 255 to 293, 323 to 337, 433 to 436; `probe3.log`; `exp/count.py` |
| V-5h | `PHASE_C_INSTALL.md` line 275; `exp/count.py`; decision 43 |
| V-5i | `sb_build.sh` line 25; `handoff.py` lines 50 to 51, 69, 112 |
| C-0b | `~/ck-h12/verify-runbook-v6-2026-12-25/REPORT.md` N5; `gradle.properties` line 26 at `747ed8f` |
| Retry after the Stop path of sections 4 and 5 (section 4) | `REPORT.md` S7; `exp/count.py` line 10 (`"w"`) |
| SC-5 (v7 form), L2-6b | `REPORT.md` B1, B2, S1 to S3, S5; `H12_SPEC.md` line 56; `ck_grants.h` line 74; `ck-run-gradle` line 46; listener line 199 (`ck-structured-failures.init.gradle`) |
| L2-7, L2-8, L2-9 (sheet 5) | sheet 5 sections 6.1 and 11 (additions 1 to 3), S5-Q1, S5-Q4; installed init file lines 14 and 17; `ck-run-gradle` lines 49 to 58; `sb_build.sh` line 26 |
| RP, LT-0 in O-A0 (sheet 5) | sheet 5 section 1 ("Preconditions for every run") and LT-0; `~/ck-h12/verify-runbook-v7-2026-12-25/REPORT.md` N8 |
| The L2 Stop order; the R-8 workspace check | v7 `REPORT.md` S5 |
| L2-8, the fixed survivor path | installed init file lines 14 and 17; sheet 5 section 6.1; v7 `REPORT.md` S4 |
| The `handoff: rejected` checks after V-5g and V-6; the V-7 Stop | `sb_build.sh` line 25; `handoff.py` lines 9, 10, 32 and 113; v7 `REPORT.md` S3 |
| R-6c (Stop path) | v7 `REPORT.md` S2, S6; section 4 rule (line 179) |
| Rule CB (section 5); its use in V-5i2, V-7b, C-1, C-3, SC-5, L2-8, line 179 and R-6c | `~/ck-h12/verify-runbook-v9-2026-12-25/REPORT.md` S1, S2, N1, N3; `sb_build.sh` lines 17, 21, 25, 27; `handoff.py` lines 40, 50 to 53; `ck-run-gradle` lines 46, 54 to 58; `ck_run.py` lines 240 to 254; modes on the build disk read on 2026-12-25 (`build-h12-base.log`, `results/h12-base`); `cmp`, `diff -rq --no-dereference ... 2>&1 \| wc -l`, `cp -r` and `ls -1d` (uutils `ls` 0.10.0, GNU `cp` 9.7, GNU diffutils 3.12) tried on throwaway files on 2026-12-25 |
| R-6k (the kill on `NoNewPrivs: 0`, on a worker gone before the `grep`, or when no worker was seen; no build afterwards until the owner rules); the R-6b gate, the no-worker Stop of R-6 and its 30-minute limit; a build refused before Gradle started (an ordinary Stop of R-6a, not under R-6k's rule); C-5's last sentence after a Stop of R-6a | owner ruling 2026-12-25 ("Yes and yes"); owner's answer to section 12 (u), 2026-12-25 ("Kill"); owner's answer to section 12 (v), 2026-12-25 ("Go. Yes to applying same law for never seen worker."); owner's answer to section 12 (w), 2026-12-25 ("Go. 30 min time limit on"); `~/ck-h12/verify-runbook-v10-2026-12-25/REPORT.md` S1; `~/ck-h12/verify-runbook-v11-2026-12-25/REPORT.md` S1; `~/ck-h12/verify-runbook-v12-2026-12-25/REPORT.md` S1 and its "one older gap" (C-5); `sb_build.sh` lines 10, 14 and 15 and `sb_lock.sh` lines 5, 6 and 8 (the refusals before Gradle); section 12 (x), answered by the coordinator under the owner's delegation, 2026-12-25 (the owner: "So do what you want to with 12k"); `ck-run-gradle` lines 7 to 11; `sep/ckrunner/SETUP.md` line 32; `/etc/sudoers.d/ck-run-gradle` (`ls -l` only); `ck_run.py` line 92; `PHASE_C_INSTALL.md` lines 160 to 180; `sb_build.sh` lines 21 to 27 |
| The removal of a placed probe file on a Stop before its run (section 6, after RP) | v9 `REPORT.md` S3, N2 |
| D-17 (no offline control for L2) | `H12_O2_PLAN.md` line 320; sheet 5 S5-Q5 and LP-6 |
| O-A2, O-B2 (copied build log) | sheet 5 section 11 (addition 4), LT-3, LW-3; `ck_run.py` lines 147 to 150, 929 to 932 |
| V-5i2, V-7b, SC, O-A0, O-A3, O-B0, O-C1a, O-C1b, L2-6, R-6c | `RUNBOOK_REVERIFICATION_v2_2026-12-25.md` corrections 1, 2, 7, 9; `PHASE_C_INSTALL.md` lines 287 to 290, 431 to 436; `ck_run.py` lines 152, 923 |
| I-pre | `RUNBOOK_REVERIFICATION_v2_2026-12-25.md` correction 10 (was P-10) |
| V-6 | `PHASE_C_INSTALL.md` lines 332 to 337, 390; `H12_SPEC.md` lines 56, 145 |
| V-7 | `H12_O2_PLAN.md` line 312; `ck_run.py` lines 648, 907 |
| C-0 to C-5 | `PHASE_C_INSTALL.md` lines 284 to 293, 430 to 436, 78, 321; handoff section 17 item 5 |
| V-8, F-1 | `H12_SPEC.md` line 7; `O3_SPEC.md` lines 96, 239; `H11_DECISIONS.md` decisions 51, 52 |
| L2 (all) | `H12_O2_PLAN.md` lines 313 to 320, 231; `H12_SPEC.md` lines 11, 25, 56, 185; handoff line 209; `sep/roles.json` line 74 |
| 7.1 Run A | `H12_SPEC.md` lines 28, 29, 41, 107, 117, 145, 181 |
| 7.2 Run B | `H12_SPEC.md` lines 93, 107, 115, 116, 145; `od9-baseline/README.md` |
| 7.3 | `H12_SPEC.md` lines 94, 128; `PHASE_C_INSTALL.md` section 5c |
| 8 (A-1 to A-4) | `H12_SPEC.md` lines 182, 184, 190 |
| R-1 | `H12_O2_PLAN.md` line 309; `H12_SPEC.md` line 56 |
| R-2 | `H12_SPEC.md` line 56; `git log -- redirect-build.init.gradle` (`f6b6279`); verifier (C) item 3 |
| R-3 to R-5 | `H12_SPEC.md` line 184 (R23) |
| R-6 | `H12_SPEC.md` line 184; `PHASE_C_INSTALL.md` lines 172 to 175 |
| R-7 | `H12_SPEC.md` line 184; `PHASE_C_INSTALL.md` lines 243 to 253 |
| R-8 | `H12_SPEC.md` lines 39, 164 |
| R-9 | `H12_SPEC.md` lines 83, 143, 184 |
| R-10 | `H12_SPEC.md` lines 18, 184; disk read 2026-12-25 |
| R-11 | `H12_SPEC.md` lines 7, 184 |
| R-12 | `H12_O2_PLAN.md` line 311; `H12_SPEC.md` line 184 |
| SC (SC-1 to SC-6) | `ck_run.py` lines 152, 158 to 159, 880 to 881, 921 to 935; `handoff.py` lines 44 to 78; `PHASE_C_INSTALL.md` lines 287 to 290, 431 to 436; `stat` and `find ! -readable` of `out/` and `results/` on 2026-12-25; `PHASE_C_INSTALL.md` lines 35, 36, 54; handoff lines 226 to 245 |
| F-2 | `H12_SPEC.md` line 56; plan line 321; handoff line 440 |
| F-3, F-4 | `H12_O2_PLAN.md` line 321 |
| F-5 | `H12_O2_PLAN.md` lines 321, 329; `H12_SPEC.md` line 57 |
| Interaction rules (one command per line, `< /dev/null`, `cd /tmp`, stop point once) | `SESSION_HANDOFF_AGENT_BUILDING.md` lines 695 to 702, 213 |

### 11.2 UNKNOWN items

1. **U-1** The static structure test of the candidate (LG-3): no test text exists and none is approved.
2. **U-2** R22 (LG-4): the method and the observable that proves "O3 is not skipped" when the configuration cache is requested (owner ruling, section 12 (a)).
3. **U-5** A command or script that renders a results folder offline with and without the JSON (plan line 312; V-7): none exists; a new owner-approved script is needed. For L2 (plan line 320; L2-4) the offline control is not required once sheet 5 is approved (S5-Q5, the owner accepted the proposal; D-17); until then it stays open here for L2 as well.
4. **U-6** The text of the three throwaway tests (`H12LiveProbeTest`, the hang test, and the sheet for the worker-death test): no files exist; a draft sheet (sheet 5, revision 0) exists and adds a fourth test, `H12LiveSurvivorProbeTest`; the owner answered its questions but has not approved it (section 6; section 12 (b)).
5. **U-7** R24 case (e): how the surviving process is started and whether `RUNNER REFUSED` (exit 3) is accepted (section 12 (c)); sheet 5 S5-Q4 proposes both, and the owner answered "Yes to whole proposal", but the sheet is not approved.
6. **U-9** The location of the compiled-script cache under the build user's Gradle home (spec risk 4, line 83).
7. **U-10** Whether the three `O3_SPEC.md` amendments come before or after the install, and their wording (the order in LG-10 is this runbook's proposal).
8. **U-11** The result of the H12 mutation run and the per-mutant examination records (not observed).
9. **U-18** Line numbers of the owner's listener review order (spec line 141) refer to the 183-line branch file; no current order exists.
10. **U-19** The meaning of "the J18 checks in both directions" in R23 (reading in R-7; section 12 (d)).
11. **U-21** The final key names `copy_count` and `copy_rejected` of `record.json` (marked OPEN in `ck_run.py` line 120; written at line 153).
12. **U-22** Who pastes or reads results and in what form beyond "the coordinator reads the files" (handoff section 17 item 3): the verifier found no source for more.
13. **U-24** The real-Gradle evidence for R10 (LG-5): name it or state that it is missing.
14. **U-25** LG-11: AGP and the app's build scripts for eager realization of Test tasks, and Gradle 9.3.1's own timeout convention: not checked.

Resolved since v1 (no longer UNKNOWN): U-27 (`testDebugUnitTest/binary/results-generic.bin` is mode 600 `ckrunner:ckbuild`, unreadable by the owner: SC-5 copies with `sudo cp -a` and `sudo chown -R`); U-3 (probe3 path and listing; `ReachProbeTest.kt` sha256 is `d4983209...`; 491 equals 517 minus 26); U-4 (the JSON IS copied by `handoff.py results`); U-8 (the OD9 row supports the 1.5 GB floor for all live runs); U-13 (durations 4 min 19 s to 8 min 1 s); U-23 (a timeout shows `TESTS: run 1, failed 0, skipped 1`, spec lines 28 and 41). U-26 (what a `ck_run.sh` run leaves under `strongbox-build/results/`: `ck_run.py` lines 928 to 935 remove `results/<scratch>`, the build and compile logs and the scratch tree; none were left on 2026-12-25; SC-4 checks it). Moved to section 12, still open: U-12 (12 (d)), U-16 (12 (f)). The ids of this list are not consecutive; the list above is complete as written.

### 11.3 Deviations of this draft from the sources, and disagreements between sources

- **D-1** Spec section 7 step 5 "Done means" (`H12_SPEC.md` line 57: "all gates passed, ... L1 and L2 passed, and the owner closes H12") omits landing-gate items 5 and 6 which line 190 puts before closure. The plan's "H12 done" list (lines 323 to 329) omits them too. This draft follows line 190 (section 12 (i)).
- **D-2** Folder of the L2 permission test. Plan line 317: "`out/app/test-results/testDebugUnitTest` exists and that creating `ck-failures.json` there is refused". Spec line 56: "creating `ck-failures.json` in `out/app/test-results` is refused". The JSON lives in the subfolder and `CK_NEVER_S` lists the parent; v3 and v4 test both; dropping either is an owner ruling (section 12 (n)).
- **D-3** The plan's lines use `&& echo same` (lines 298, 306; `PHASE_C_INSTALL.md` line 22). The owner's rule is one command per line with no chaining. This draft uses `cmp` alone (silent on equality).
- **D-4** `test_handoff`: plan line 321 "51"; spec R2 pin and `FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 48 say 52 (pin 9, commit `b531777`, on local `main` only). This runbook does not give a count for it; the rerun gives the number.
- **D-5** Rollback of the repository copy: plan line 310 (`git show HEAD:redirect-build.init.gradle`) is valid only before the gate commit; `PHASE_C_INSTALL.md` line 314 uses `git checkout --` for three files. This draft uses `git show f6b6279:...` (R-2), which is valid before and after the gate commit.
- **D-6** The plan's Phase 1 step 4 and Phase 3 (lines 273, 295) ask for a static test; spec R22 (line 183) asks for a real build (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 80). This draft requires both (LG-3 and LG-4).
- **D-7** Spec OD9 says the 1.5 GB floor is "before any traced run" (line 145); the OD9 row (line 76) says "disk at least 1.5 GB free first" and the plan (line 349) "disk at least 1.5 GB first". This draft applies the floor to every live run.
- **D-8** The spec says the probe counts are "517 run" (line 56) and "the 491 count" (line 145 and `PHASE_C_INSTALL.md` line 390). Both are used: 517 with the probe class, 491 without (verified).
- **D-9** Plan L2 (line 313) says the test file is placed "by the owner" in the ck-test workspace; the coordinator drafts the sheet. The owner's standing rule (task brief) is that the coordinator installs nothing; placing a file in the workspace is not a root step and is tagged `[OWNER]`.
- **D-10** The commands in V-5c are copied from `PHASE_C_INSTALL.md` with `$B` written out, with the source's `>/dev/null` after `sudo tee` removed (line 117), and with its single `sh -c "mkdir -p ... && echo ..."` split in two. Those are changes of this draft.
- **D-11** `sg ckbuild -c "..."` is the handoff's form (line 209) for runs by the owner's user. The `-c` string contains `~`, which the inner shell expands. The verifier found that this session's groups already include `ckbuild`, so `sg` is harmless; the owner's terminal was not checked.
- **D-12** Plan line 293 ("Count stray `flock` processes before and after") is not included because it belongs to the local suite run (Phase 1 step 5), not to the root install.
- **D-13** The verifier reported "Row 12 leave as is" as not found. It is found: `H11_DECISIONS.md` line 167 (decision 52: "Owner, 2026-12-18, on the final wording: \"J18 amendment approved. Row 12 leave as is.\"") and `REVIEW_AND_STATUS.md` line 674. F-1 cites it with both lines; it is verified (section 12 (g)(1)).
- **D-14** The gate names LG-1 to LG-13 replace v1's G1 to G13 (they clashed with the plan's G0 to G5). The plan's own gate names (G0 to G5, for example "gate G3") keep their meaning where they are quoted.
- **D-15** The "no `ck_run.sh` until the cleanup" rule is `PHASE_C_INSTALL.md` line 321 (v1 cited line 307, which says only that the three repository files change in the working tree).
- **D-16** v1 said `handoff section 7: "never git checkout a root-owned file"`; the phrase is the ckedit rollback text at handoff line 614, not section 7. Corrected in section 9.
- **D-17** Plan line 320 asks for an L2 control: "Offline control without the JSON shows the fake text." Sheet 5 S5-Q5 proposes that it is not required for L2, because LP-6 (`f3`, the text path in the same live run) is the control for LP-5, and the owner accepted that proposal ("Q5 and Q8 me say yes.", the reply to the coordinator's stated picks; section 6). Once the sheet is approved, this runbook drops the offline control for L2 (L2-4) and so departs from plan line 320. The offline render of plan line 312 for V-7 is not affected; it stays with U-5 and 12 (m).

## 12. Owner rulings needed before this runbook can be approved

Each question is asked once. The coordinator does not decide any of them.

**(a) R22: method and observable (LG-4, U-2).** Spec R22 (`H12_SPEC.md` line 183): "Exercise the exact combined candidate init script in a real build before any root step, including a configuration-cache-requested run that shows O3 is not skipped" ... "ADOPTED, as the owner in a throwaway tree outside the wrapper; this tests the structure and the early `return`, not the O3 launcher". Facts: R22 cannot go through the wrapper (`ck-run-gradle` line 62 always adds `--no-configuration-cache`), nor `sb_build.sh` (line 21 calls the wrapper), nor `ck_run.sh` (`ck_run.py` line 297 calls `sb_build.sh`); a direct owner `./gradlew -I <candidate> ...` run in a throwaway tree is what remains (handoff line 213 shows the owner-run pattern); the recorded obstacle is `REVIEW_AND_STATUS.md` line 779 (the O3 redirect sends the build folder to `strongbox-build/out`, where the owner cannot write). The verifier's candidate observable: a Test task run with `--configuration-cache` where the J18 `doFirst` does not throw and the worker shows the launcher (for example `NoNewPrivs: 1`, or `java.io.tmpdir` equal to `tmp/worker`), plus a negative control with the `return` moved inside O3's block. Question: is this the observable and method, or another?

**(b) The three throwaway tests need a test SHEET approved by the owner before anything is written (L2-1, 7.1, 7.2, U-6).** No text exists, and R24 cases (d) and (e) have no target, mechanism or expected result. The sheet states properties, not counts: invented names only, package `com.example.agent`, a class name matching `[A-Za-z0-9]{1,80}`, no production code; for every attempt the exact absolute target (the `testDebugUnitTest` folder, `ck-failures.json`, an XML file, a `binary/*.bin` file) and the operation (create, delete, rename, modify); each attempt must tell "refused" (EACCES) apart from "target missing", and a missing target is INVALID, not a pass (as ReachProbeTest does); what counts as a pass and how it is reported, without printing hidden-test names; for (e) how the surviving process is started (a worker child inherits Landlock), when it acts (after the root `afterSuite` and the `afterTask` second write), where it records its result, and whether `RUNNER REFUSED` (exit 3) is accepted; a cleanup after (e), because files a survivor leaves in `tmp/worker` make the next run refuse with exit 3; the plan's L2 cases (forged nested cause, plain failure, passing test, permission test, optional Robolectric) with the expected path for each in `failure_paths`; for the hang test: no timeout of any kind (no `@Test(timeout)`, no project timeout), a hang the Gradle timeout can end (a sleep loop, not a cause cycle unless chosen on purpose), expected elapsed time between 1200 s plus compile time and 1800 s in total (the runner's limit includes the compile: `ck_run.py` line 308 runs the whole `sb_build.sh` with `timeout=TIMEOUT`, line 311 sets `rc = 124`; sheet 5 LT-3 measures a different interval, from the test's start to the modification time of the copied `ck-failures.json`, with the window 1100 s to 1380 s and the hang test's guard at 1380 s, S5-Q8), the expected `task_stop` and sentence, and `pgrep -u ckrunner` giving 0 afterwards; for the worker-death test: reusing `ExitProbeTest` unchanged is fine (it exists and is invented), but the sheet states the expected TESTS line, `task_stop` `process_exit` and the sentence; each file's sha256 is recorded at approval, and the owner places and removes it. **State in v8:** a draft sheet exists (sheet 5, section 6). The owner answered its twelve questions on 2026-12-25 but has not approved it. Once approved, the sheet also bears on 12 (c) (S5-Q4), 12 (n) (S5-Q3 (i): both folders) and, for L2 only, the offline control of 12 (m) (S5-Q5: the owner accepted the proposal, no offline control for L2, LP-6 is the control; D-17); the hang is the S5-Q8 proposal the owner accepted (an interruptible sleep loop, the guard at 1380 s, the LT-3 window of 1100 s to 1380 s). Until the sheet is approved those items stay open.

**(c) R24 case (e), a surviving process (U-7).** R24 (`H12_SPEC.md` line 185): "modification by a surviving process". The runner reaps leftover processes and refuses the run when processes survive (`ck_run.py` lines 87, 102 to 103: "RUNNER REFUSED: processes of the build user are still running ... Tell the owner."). Questions: how is the surviving process started, and does `RUNNER REFUSED` (exit 3) count as an accepted outcome for (e)?

**(d) Two readings (U-19).** (1) Landing-gate item 5 (`H12_SPEC.md` line 190: "a representative Android and O3 run covering both the timeout and the worker death (R20, R21)"): this runbook reads it as separate runs A and B plus V-5 and V-6 (R21, line 182: "The 491-test run ... IS that run"), not both inside the 491 run. (2) R23 (line 184) "rerun the J18 checks in both directions": read as after the install and after the rollback.

**(e) The J18 throw path.** Is it to be exercised too (`PHASE_C_INSTALL.md` section 5e, lines 243 to 253), through the installed path? The R23 text does not require it; decision 43 notes it was last exercised before the MockK and `JAVA_TOOL_OPTIONS` lines.

**(f) The mode of `~/ck-h12/live/`.** No source states it. Proposed: `mkdir -m 700` (P-8).

**(g) The Q12 record.** (1) The quote "Row 12 leave as is" is verified at three places (`H11_DECISIONS.md` line 167, `REVIEW_AND_STATUS.md` line 674, handoff line 596) and in commit `c1fedcd` of 2026-12-18; it approved decision 52's wording and is not a ruling on Q12 after H12. (2) Row 12 was answered on the E12 full-suite trace (`O3_SPEC.md` line 239) and the OD9 scope says "no E12 trace" (`H12_SPEC.md` lines 76 and 145): a re-answer of Q12 would rest on the probe and E10 only. Does the owner accept that?

**(h) The wrapper line `rm -rf -- "$BUILD/out/app/test-results"` (`ck-run-gradle` line 46).** `H12_SPEC.md` section 13 item 9 (line 205): "has no check that `out` and `out/app` are real folders, while the `tmp/worker` cleanup below it has one. Whether a `ckrunner` process could plant a link there is not tested; the owner decides if it is worth a wrapper change (a root install)." The owner decides; it is not a blocker of this runbook.

**(i) The spec inconsistency (D-1).** `H12_SPEC.md` section 7 step 5 "Done means" (line 57) omits landing-gate items 5 and 6 required by line 190 ("before H12 is closed"). The plan's "H12 done" list (lines 323 to 329) does too. Which text governs closure? This runbook follows line 190.

**(j) The five port-check points (LG-12).** `REVIEW_AND_STATUS.md` line 801 ("Port-check open points, read (not run)"): "All five wait for the owner's rulings; the spec text is not edited (owner rule)."

**(k) The rulings behind LG-9.** `REVIEW_AND_STATUS.md` line 805 ("Open, easy to lose"): "Rulings: the five port-check points; spec section 7 "Done means" versus landing-gate items 5 and 6; the stale OD7 row ("the listener is covered only by string search"); the format of `examined_by`; whether a `missing` mutant (one that never ran) may ever leave the bar after an examination (the owner's "No" of 05:12 UTC replied to that question; the code still lets an examined `missing` mutant leave); who examines each equivalence argument (the owner said "by either me or an agent", 05:12 UTC; who takes which mutant is not yet said)." (Line 805 as it reads after commit `c22dcea`; the line also continues with a "Work:" list.) The owner on 2026-12-25 (line 795): "Each mutant needs individual examination by either me or an agent."

**(l) The text of the static test (LG-3).** Plan line 273: "with an owner-approved static test of that structure". No text exists (U-1); the owner approves it before it is run.

**(m) The offline render script (U-5) and V-7.** Plan line 312: "The JSON of the six hygiene failures is rendered offline with and without the JSON; rows must be equal or differ only as OD3 approves." No such script exists. Question: is a new script to be written and approved, and may V-7's manual reading of the six records stand in for it? This runbook only proposes the reading. (For L2 the plan's offline control, plan line 320, is answered by S5-Q5: not required once sheet 5 is approved, D-17. This question is about V-7 only.)

**(n) The test of the parent folder (D-2).** Spec line 56: "creating `ck-failures.json` in `out/app/test-results` is refused"; plan line 317: "`out/app/test-results/testDebugUnitTest` exists and that creating `ck-failures.json` there is refused". v2 called the parent "optional"; v3 tests both unless the owner rules otherwise.

**(o) The order of LG-10 and whether the LG-11 checks are required.** The spec sets no order for the three `O3_SPEC.md` amendments; this runbook puts the diff approval before the install as its own proposal. `H12_SPEC.md` line 143 says of the two install-time checks that they are "NOT yet ruled on by the owner".

**(p) The landing-tree commit and the LG-5 log location.** P-9: the owner says which commit is the landing tree (`origin/main` is `b3a0434`; `REVIEW_AND_STATUS.md` line 797). LG-5: where the raw logs of the pre-install suite run go (plan line 321 names `~/ck-h12-box/rerun-logs/` for the LATER step 0 rerun only).

**(q) The R-8 failing test, and a rerun after a re-install.** R-8 proposes `H12LiveProbeTest` again; the owner may name another. After a drill the re-install is another change to the init script (`O3_SPEC.md` line 96: "any change of the init script" requires the probe rerun); whether L2 and the two OD9 runs are rerun then is the owner's ruling; spec line 190 item 5: "a representative Android and O3 run covering both the timeout and the worker death". If they are, the `-reinstall` names and the `ls` precheck at the end of A-3 apply.

**(r) Optional copies on the normal path of section 5 (from the v6 check, B2).** Should the SC-5 copy also be made on the normal path, after V-5i (as `outapp-probe`) and after V-7 (as `outapp-e10`), so that the live `ck-failures.json` and the `binary/` files of the probe and E10 runs are kept next to the copied JSON? It is cheap (`out/app/test-results` was 20K on 2026-12-25), but it adds names to A-3, A-4 and the C-5 lists (`-reinstall`, `rollback`, `rollback2`). This runbook does not decide it. (Since v8, a `handoff: rejected` line after V-5g or V-6 and an absent `ck-failures.json` at V-7 are Stops, so on those paths the `outapp-stop` copy is made in any case; this question is only about the normal path.) Since v10, rule CB (section 5) compares `out/app/test-results` with its copy before it is deleted only where SC-5 makes that copy. On the normal paths it is deleted without a copy: by C-1 after V-7b and on the normal path of R-6c, by the wrapper (`ck-run-gradle` line 46) at the start of V-6 and of R-6b, and by SC-6 after a run for which SC-5 is not required (an OD9 run that did not stop). If the owner wants copies there, each gets its own name (with the `-reinstall`, `rollback`, `rollback2` and retry forms and the prechecks of A-3, A-4 and section 4), and rule CB then applies to them as to SC-5's copy.

**(s) A retry after the Stop path of sections 4 and 5 (from the v6 check, S7).** Is a retry allowed at all, and is R-6 (a real build on the restored file, then R-6c) run before it? The retry rules (section 4) give only the names and the prechecks.

**(t) Sheet 5 and the runbook steps that depend on it.** (1) Approval of sheet 5, which turns on RP, L2-6b to L2-9 and LT-0 (in O-A0), and with them the second L2 run LS. (2) Sheet addition 1 asks for `sudo ls -la` of the parent folder. This runbook uses the owner's `ls -laR` without sudo (the SC-5 listing; the folders were readable by the owner on 2026-12-25), because the `sudo cp -a` copy covers any folder the owner cannot read. Is that accepted? (3) Since v7 the owner's copy of `TASK` is `outapp-<run>/testDebugUnitTest`, not `outapp-<run>` as the sheet's section 4 says. The sheet needs that edit, which needs the owner again. (4) The survivor's source folder is left for the wrapper to remove at the next test run (L2-8): `ck-run-gradle` lines 54 to 58 empty `tmp/worker` as `ckrunner` at the start of the next test run, and a leftover it cannot remove gives exit 3 (`refused: worker temp folder is not empty`), not a silent run. The owner cannot remove it as himself (it is a mode 700 folder of `ckrunner`; `sb_build.sh` lines 11 and 26 fail on it for that reason). Removing it right after the copy would be two lines, `cd /tmp` and then `sudo -u ckrunner rm -rf /media/temp_storage/strongbox-build/tmp/worker/h12-survivor`. Should the owner run them after the copy, or leave the folder to the wrapper? (5) was removed in v8 (S5-Q5 and S5-Q8 are answered; D-17); the number is not reused. (6) From the v7 check (`~/ck-h12/verify-runbook-v7-2026-12-25/REPORT.md` N6), not applied in v8: on the LS path, if a process of the build user outlives the reap, SC-3 stops (`pgrep` above 0), in L2-8 or at step 1 of the L2 Stop order, so SC-5 and the survivor copy of L2-8 are not made until the owner speaks. The sheet expects this case (S5-Q4 (iv), a `RUNNER REFUSED`), and its survivor ends itself at the latest 900 s after it started (sheet section 6.1, line 228). The v7 check proposed a way forward for LS: wait 900 s from the `s1` time, repeat SC-2 and SC-3, then continue with SC-5. That would change what a Stop means (line 13: "On every Stop: stop, tell the coordinator, do not continue"). The Stop as written deletes nothing. Does the Stop stay as written, or does the owner approve such an exception for LS, and with which wait? (7) From the v7 check (same report, N9), not applied in v8: the approved probe files are staged in `~/ck-h12/live/` (L2-2b, L2-7, O-A0), the folder that also holds the hidden-test listings and the `outapp-*` copies; a writer that sees only the sheet would be told (by the coordinator, following L2-2b) to deliver into it. The v7 check proposed a separate staging folder (for example `~/ck-h12/probes/`), with the hash checks of L2-2b, L2-7 and O-A0 as they are. Should the probe files be staged in a separate folder, and if so, where and with which mode? This runbook decides neither (6) nor (7).

**(u) The other Stop of R-6's worker check (from the v10 draft). ANSWERED by the owner on 2026-12-25: "Kill".** The question was: the owner's ruling of 2026-12-25 kills the running build on `NoNewPrivs: 0` (R-6k); for the other Stop of that check, a worker gone before the `grep`, v10 did not interrupt the build (R-6c started after its `exit=` line, CB-0); was that what the owner wanted, or the kill of R-6k there too? The coordinator asked whether, when the test worker is already gone before the check (so it is unknown whether it ran restricted), the running build is killed or left to finish; the owner's answer, relayed by the coordinator: "Kill". Since v11 that case is handled like `NoNewPrivs: 0`: the R-6k kill (also when the build has already ended by the time of the reap), then R-6k's rule that no build runs until the owner rules. v10's repeat of the worker check during R-6b is removed with it.

**(v) No worker seen by R-6's worker check (from the v11 check, `~/ck-h12/verify-runbook-v11-2026-12-25/REPORT.md` S1). ANSWERED by the owner on 2026-12-25: "Go. Yes to applying same law for never seen worker."** The case: the build of R-6a prints its `exit=` line before the loop of the worker check has printed `worker` (for example because the loop was started after the worker had ended, or was not started, or because the build ran no test task), so it is unknown whether the build's tests ran restricted. The coordinator asked whether, when no worker was ever seen, the kill law of R-6k and the rule that no build runs, by anyone, until the owner rules apply too; the owner's answer, relayed by the coordinator: "Go. Yes to applying same law for never seen worker." Since v12 that case is a Stop (R-6): the loop is stopped with Ctrl-C in the third terminal, then R-6k, then R-6c (Stop path). A build that is already over has nothing to kill (the reap ends no process of it), but the no-build rule of R-6k applies. R-6b starts only after R-6a's worker check has printed `NoNewPrivs: 1`.

**(w) How long the owner waits for a worker in R-6a (from v12). ANSWERED by the owner on 2026-12-25: "Go. 30 min time limit on".** The question was: if R-6a's build is still running and the loop of the worker check has printed nothing for an unexpectedly long time, should the owner end the wait after a set time with the R-6k kill (with R-6k's rule, as in 12 (v)), and if so, after how long? No source read for this runbook gives a time limit for that wait: the recorded full-suite builds took 4 min 19 s to 8 min 1 s (V-5g), which is a record, not a limit; the source of the check (`PHASE_C_INSTALL.md` lines 172 to 180) and decision 34 of `H11_DECISIONS.md` give none (the runner's own limit for a `ck_run.sh` run is 1800 s, `ck_run.py` line 38; it does not apply to `sb_build.sh`). The coordinator proposed 30 minutes; the owner's reply, relayed by the coordinator: "Go. 30 min time limit on". Since v13 the limit is 30 minutes, counted from the build's start, which the owner reads with `date` in the first terminal immediately before R-6a's V-5g line (R-6a). When 30 minutes have passed, the build terminal has not returned to its prompt and the loop has printed no `worker` line, the owner stops the loop with Ctrl-C in the third terminal, does not run the `grep` line, and does the R-6k kill at once; R-6k's rule that no build runs until the owner rules applies, then R-6c (Stop path). The limit applies only to this wait in R-6a.

**(x) A build refused before Gradle started, in R-6a (from the v12 check, `~/ck-h12/verify-runbook-v12-2026-12-25/REPORT.md` S1). ANSWERED BY THE COORDINATOR UNDER THE OWNER'S DELEGATION, 2026-12-25: no.** The case: R-6a's `sb_build.sh` returns to the prompt with no `exit=` line, after `refused: ...` (`sb_build.sh` lines 10, 14 and 15, exit 3) or `sb_lock: ...` (`sb_lock.sh` lines 5, 6 and 8, exit 1), so no Gradle process and no test worker of this build existed. The question is only about these refusals, shown on the terminal with no `exit=` line. It is not about every build in which Gradle did not start: a build that printed its `exit=` line before any `worker` line is under 12 (v), including the wrapper's own refusals (`exit=3`, with the message in the build log, V-5g) and a build that ran no test task; a return with no `exit=` line and no such message is also under 12 (v) (R-6), because `sb_build.sh` was then ended by a signal, possibly while Gradle ran. Question: does the owner's "same law for never seen worker" (12 (v)) also cover this case, so that R-6k's rule (no build on this machine, by anyone, until the owner rules) applies to it? The coordinator recommended no: no test JVM existed, so its restriction status is not unknown in the way it is in 12 (u) and 12 (v). The v12 check called R-6k's rule the cautious default until the owner answers. The answer: the owner replied "So do what you want to with 12k" (2026-12-25). The coordinator read "12k" as 12 (x), the question then pending, and the reply as leaving the choice to him; he chose no, as he had recommended. This is the coordinator's answer under that delegation, not a ruling of the owner's own. Section 12 (k) (the rulings behind LG-9) is a different item and is not changed by it. Effect, as written in v14 (R-6): the loop is stopped with Ctrl-C in the third terminal, the `grep` line is not run, and the path is V-5g's Stop, R-6c (Stop path), without R-6k's steps (R-6k's `tail` line expects an `exit=` line; R-6c item 1 reaps) and without R-6k's rule; there is no hold on every build. What remains forbidden after such a refusal: R-6b is not started (it starts only after R-6a's worker check has printed `NoNewPrivs: 1`, line 1048); R-7 and R-8 are not started, and R-6c item 6 ends the path ("stop and tell the coordinator"); and no `ck_run.sh` runs, by anyone, until the owner, told of the Stop, rules on what may run next, because R-6a's worker check has not printed `NoNewPrivs: 1` (C-5, line 580; also lines 1034 and 1106). This answer removes only the hold on every build; it does not release `ck_run.sh` from C-5 or from any other rule. No line of this runbook names a direct `sb_build.sh` as forbidden after this Stop; only R-6c item 6's stop covers it.

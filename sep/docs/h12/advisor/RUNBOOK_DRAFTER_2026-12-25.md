# Drafter agent (Sonnet, medium effort): landing runbook draft v1 (2026-12-25)

The draft itself is `~/ck-h12/RUNBOOK_DRAFT.md` (658 lines, outside git, not approved). This file records the drafter's task and its own report (its self-reported doubts).

Provenance: extracted by script from the agent's own transcript; harness boilerplate removed; MODEL OUTPUT, not an owner ruling.

## 1. The task (verbatim)

You are drafting a LANDING RUNBOOK for the H12 programme of the CipherKey1 agent-separation toolchain in ~/toolchain (SHA-256 git repo). Plain precise prose, no profanity, no chat voice. You may READ any file under ~/toolchain, ~/H12_O2_PLAN.md, ~/SESSION_HANDOFF_AGENT_BUILDING.md, ~/ck-o3-iso/phaseC/PHASE_C_INSTALL.md (the O3 install procedure, a good model for style), ~/ck-h12/drafts/ and ~/ck-h12-box/ (read only). You may WRITE exactly ONE file: `/home/vboxuser/ck-h12/RUNBOOK_DRAFT.md` (create the folder level if needed, it exists). Do NOT edit, create or delete anything else, do NOT run Gradle, any test suite, sudo, git commands that change state, or any install. Read-only shell commands (cat, grep, ls, stat, sha256sum, git show/log, wc) are fine. A second, stronger agent will fact-check your draft line by line, so every concrete value (path, file name, count, hash, exit code, flag) must come from a file you actually read; if a value is not in any source, write `UNKNOWN: <what is missing>` and list it in section 11. Never invent a command, flag, path or number.

WHAT TO PRODUCE: ONE runbook for the OWNER (and the coordinator) to land H12 (the structured-failure listener) onto the live runner. It merges what is now scattered: plan section 4.3 Phase 4 (`sep/docs/H12_O2_PLAN.md`, lines about 296 to 320: preflight, backup, install, rollback, L1 and L2), and the spec `sep/docs/h12/H12_SPEC.md` section 7 (landing), section 8 (decision table, OD8, OD9), section 11 (owner rulings), section 12 (second-review rows R1 to R25, especially R20 two OD9 live runs, R21 the Android and O3 run, R22 the exact combined candidate in a real build, R23 rollback verification, R24 the L2 cases, and the SIX-ITEM LANDING GATE), section 13 (design points, install-time checks). The fact check of the plan (`sep/docs/h12/advisor/FACTCHECK_PLAN_STALENESS_2026-12-25.md`) lists what the plan's Phase 4 lacks: use it as your checklist. Also read: `sep/docs/O3_SPEC.md` (J16, J18, row 12 = Q12, answer 14), `sep/docs/H11_DECISIONS.md` decisions 51 and 52 (Q12 reopens at the install; the J18 probe must be rerun; never change Q12 wording without asking), handoff section 17 (how to guide the owner through live steps: ONE COMMAND PER LINE, one command per block, end Gradle runs with `< /dev/null`, check each step's files before giving the next commands, `cd /tmp` first under `sudo -u ckrunner`, state a stop point once) and section 7 (sudo lines: one command per line; verify modes with `stat`; never `git checkout` a root-owned file).

RULES THE RUNBOOK MUST OBEY (all from the owner's standing instructions):
- Nothing is installed by the coordinator: every root step is a line the OWNER runs with sudo. Mark every step `[OWNER, root]`, `[OWNER]` or `[COORDINATOR, read-only]`.
- One command per line; never chain with && or ;. Each step: the exact command, the expected output, and a STOP condition ("if X, stop and tell the coordinator; do not continue").
- Do not close Q12 automatically: installing the listener is a J18-list change, so Q12 REOPENS; say what that means and who decides.
- Before the root install: the owner reads the listener and the candidate init file (gate G3) and approves a static structure test; R22 (a real build of the EXACT combined candidate, including a run with the configuration cache requested showing O3 is not skipped); landing-gate items 1 to 4. Items 5 and 6 (the Android and O3 run covering BOTH OD9 cases; a verified rollback) come AFTER the install and BEFORE the owner closes H12. State the order exactly as the spec's section 12 landing-gate paragraph gives it, quoting the spec line number.
- The candidate combined init file is `~/ck-h12/drafts/redirect-build.init.gradle` (NOT installed); the installed init file path, the backup folder, owners and modes, the wrapper and the launcher paths must be taken from the plan, the O3 install doc and the status doc, with file and line.
- Two live runs (OD9): a hang ended by the 1200 s default timeout (about 21 minutes) and a worker death. Say what each run needs (a throwaway test, where it is placed, who places it, what to read afterwards: `ck-failures.json` `task_stop`, the report sentence, `record.json`), the disk floor (1.5 GB free before a traced run: source it) and what to delete afterwards.
- L2 (R24): the listener result file must be shown to be unforgeable from the restricted test: pre-creation, deletion and rename, modification of an existing file, modification by a surviving process: take the exact wording from spec R24 and section 7 step 4.
- Rollback (R23): restore from the backup, `cmp` and `stat` after the restore, a real build afterwards showing O3 still active and the listener gone, the J18 probe in both directions, the R3 diagnostics, the compiled-script-cache note (the spec line that mentions it), and the byte-equality check of the production and sandbox listener blocks if it applies; Q12 is not closed automatically.
- Every step that produces output naming hidden tests stays in `~/ck-h12/live/` (outside git); say so.
- After the live runs: what to record where (status doc section, handoff, memory), the archive step reference (plan Phase 5 step 0 first: rerun of the deleted logs), and that the owner closes H12.

STRUCTURE (use these headings):
0. Status and how to use this runbook (a DRAFT, not approved; nothing in it has been run; the sources and the date).
1. Gates before any root step (G3 reading, static test, R22, gate items 1 to 4, the mutation run and its ruling): a checklist with the evidence needed for each and where it will be found.
2. Preflight [read-only checks].
3. Backup.
4. Install.
5. Verification L1 (J18 probe, counts, E10).
6. L2 (R24 cases).
7. The two OD9 live runs.
8. The Android and O3 run and landing-gate items 5 and 6.
9. Rollback (full, with the R23 checks).
10. After: records, Q12 reopening, archive step, closure.
11. Sources and gaps: a table with one row per runbook step (step id, source file and line) and a separate numbered list of every UNKNOWN and every place where two sources disagree (quote both).
Aim for a document an owner can follow at a terminal: concrete, short sentences, no filler. Length: as long as it needs, probably 350 to 600 lines. When finished, reply with: the file path, its line count, the number of UNKNOWN items, and the three things you are least sure of.

## 2. The agent's final report (verbatim)

Draft written to /home/vboxuser/ck-h12/RUNBOOK_DRAFT.md. It is 658 lines, longer than your 350 to 600 estimate, because each command sits in its own block. It has 19 UNKNOWN items (U-1 to U-23, ids not consecutive) and 12 deviations or source disagreements (D-1 to D-12), all in section 11. I wrote only that file. I ran no builds, no sudo and no git commands that change state. I did read live disk state with stat, cmp, sha256sum, df and ls.

Contents:
- **Section 1** is a gate table G1 to G13 with the evidence for each and its state on 2026-12-25. G3 (the static test) and G4 (R22) are open. The H12 mutation result had not been read when the status doc was written.
- **Sections 2 to 4** are the preflight, backup and install steps. The root steps use the plan's own commands, with `.pre-h12` as the backup name.
- **Sections 5 to 9** cover L1, L2 (R24), the two OD9 runs, landing-gate items 5 and 6, and the full rollback with the R23 checks.
- **Section 10** covers the Q12 reopening, the commit gate, the records, the archive step 0 and closure.
- **Section 11** has the step-to-source table, the UNKNOWN list and the disagreements.
- Landing-gate order is quoted from spec line 190.
- Q12 is never closed by the coordinator.
- Output that names hidden tests goes to `~/ck-h12/live/`, which does not exist yet (step P-8 creates it).

Facts I read from the disk and wrote into the draft (they must be re-read at run time):
- **Candidate init file:** it is the installed file (34 lines) plus a blank line plus `sep/ckrunner/ck-structured-failures.init.gradle` (295 lines) verbatim, 330 lines in all (candidate sha256 `ba81e339…`).
- **Installed init file:** `root:root 644`, sha256 `2f785639…`, equal to the repo copy.
- **Backup:** the folder `/opt/ck-testjvm/backup/` has no `.pre-h12` yet. The file `redirect-build.init.gradle` there is the pre-O3 file and must not be restored from.
- **Sandbox init:** the sandbox init file is not installed and has no listener, so the R23 byte-equality check of the production and sandbox listener blocks does not apply today.
- **Disk and processes:** 2659M free, 0 `ckrunner` processes.

Three things I am least sure of:
1. **J18 probe procedure (V-5, R-7).**
   - The exact commands of the probe3 run are not recorded in any one file. I assembled them from PHASE_C sections 5b, 5f and E10, run through `sb_build.sh`. The current sha of `ReachProbeTest.kt` is unknown, and so is whether `handoff.py results` copies the JSON without a freshness argument.
   - "491" being 517 minus the 26 probe cases is my arithmetic.
   - "J18 checks in both directions" (R23) is ambiguous. I read it as the probe passing with the listener installed and again after rollback. The throw path was only ever run with experiment init scripts.
2. **L2 and OD9 throwaway tests (sections 6 and 7).**
   - No `H12LiveProbeTest.kt` and no hang test exist in any source. The coordinator would have to draft them for the owner's approval.
   - R24 cases (d) "modification of an existing file" and (e) "modification by a surviving process" are underspecified. The runner reaps leftover processes, so (e) may not be runnable.
   - I reused the existing `ExitProbeTest.kt` from `od9-baseline` for the worker death.
   - Spec line 56 and plan line 317 name different result folders (`out/app/test-results` versus `…/testDebugUnitTest`), so I list both.
3. **Commands and readings that are mine, not the sources'.**
   - **Rollback (R-2):** after the gate commit, `git show HEAD:…` restores the wrong file. I added a `cp` from the `.pre-h12` backup, and no source gives that line.
   - **Gate G10:** I put the approval of the three O3_SPEC amendments before the install. The spec does not say before or after.
   - **R22 (G4):** no static test and no real-build command for R22 exists. I could not state what proves "O3 is not skipped". The wrapper always passes `--no-configuration-cache` (`ck-run-gradle` line 62), so R22 cannot go through it.
   - **Gate item 5:** I read it as satisfied by V-5, V-6, Run A and Run B together. The spec may mean the timeout and the death must happen inside the 491-test run.

Two inconsistencies in the sources to rule on:
- **Spec section 7 step 5, "Done means" (line 57):** it omits gate items 5 and 6 that line 190 requires before closure.
- **`test_handoff` count:** the plan says 51 and the recorded figure after pin 9 is 52. The runbook gives no count for it.

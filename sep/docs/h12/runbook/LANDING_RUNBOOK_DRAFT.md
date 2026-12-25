# H12 landing runbook (DRAFT, 2026-12-25)

## 0. Status and how to use this runbook

- **This is a DRAFT. It is not approved by the owner. Nothing in it has been run.** It was written on 2026-12-25 from files only, by a read-only drafting agent. A second agent is to fact-check it.
- **What H12 is here:** installing the structured-failure listener (the second `allprojects` block) into the root-owned init file `/media/temp_storage/strongbox-build/redirect-build.init.gradle`, then proving it live and proving the rollback.
- **Who does what.** Every root step is a line the OWNER runs with sudo. The coordinator installs nothing. Tags: `[OWNER, root]` the owner runs it with sudo; `[OWNER]` the owner runs it without sudo; `[COORDINATOR, read-only]` the coordinator reads a file or runs a read-only command.
- **Format of a step.** One command per block, never chained with `&&` or `;`. After each step: Expect (the output), Stop (what to do on a difference). On every Stop: stop, tell the coordinator, do not continue. The plan's own lines end in `&& echo same`; here `cmp` is used alone: it prints nothing when the files are equal (see section 11, deviation D-3).
- **Gradle runs** end in `< /dev/null` (handoff section 17 item 2, `SESSION_HANDOFF_AGENT_BUILDING.md` lines 694 to 701). Under `sudo -u ckrunner`, run `cd /tmp` first (same list, item 5). The coordinator reads result files itself instead of asking for pasted output (item 3) and checks each step's files before giving the next commands (item 4). The stop point is stated once, in one wording (item 6): see the box at the end of section 1.
- **Order, quoted from the spec.** `sep/docs/h12/H12_SPEC.md` line 190 (section 12, "Landing gate before any root install"): "Before the install: items (1) to (4) and R22 (the exact combined candidate in a real build)." and "items (5) and (6) come AFTER the install, with the rollback ready and before H12 is closed or the listener is used generally". So: sections 1 to 4 before the root install; sections 5 to 9 after it; section 10 closes.
- **Q12 reopens at the install** (section 10, step F-1). The coordinator does not close it.
- **Sources read (all under `/home/vboxuser`):** `toolchain/sep/docs/H12_O2_PLAN.md` (446 lines; identical to `~/H12_O2_PLAN.md` per the fact check), `toolchain/sep/docs/h12/H12_SPEC.md` (207 lines), `toolchain/sep/docs/h12/advisor/FACTCHECK_PLAN_STALENESS_2026-12-25.md`, `toolchain/sep/docs/O3_SPEC.md`, `toolchain/sep/docs/H11_DECISIONS.md` (decisions 43, 51, 52), `toolchain/sep/docs/REVIEW_AND_STATUS.md` (sections from line 751), `SESSION_HANDOFF_AGENT_BUILDING.md` (sections 7, 8, 17), `ck-o3-iso/phaseC/PHASE_C_INSTALL.md` (438 lines), `toolchain/sep/ckrunner/ck-run-gradle`, `toolchain/sep/ckrunner/ck-structured-failures.init.gradle`, `toolchain/sep/runner/ck_run.py`, `toolchain/sb_build.sh`, `ck-h12/drafts/`, `toolchain/sep/docs/h12/experiments/od9-baseline/`. Some facts below were read from the live disk on 2026-12-25 (modes, `df`, `cmp`, `sha256sum`); they must be read again at run time (section 2).
- **Values this draft read from the disk on 2026-12-25 (not from a document):**
  - the installed init file is `root:root 644`, sha256 `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1`, equal to `~/toolchain/redirect-build.init.gradle` and to `~/ck-h12/drafts/base-redirect-build.init.gradle` (34 lines);
  - the candidate `~/ck-h12/drafts/redirect-build.init.gradle` is 330 lines, sha256 `ba81e339bde23a903715b1da980f6e4b9efef8473979baac50f4554644cfa19b`; its first 34 lines equal the installed file, line 35 is empty, lines 36 to 330 equal `sep/ckrunner/ck-structured-failures.init.gradle` (295 lines, sha256 `9ce305fd63f97d3535c873be89aef5dfe5744fba2dfbaaefc495b78a33ec0179`);
  - `/usr/local/bin/ck-run-gradle` equals `sep/ckrunner/ck-run-gradle` (`cmp`), `root:root 755`;
  - `/opt/ck-testjvm/backup/` holds `ck_grants.h.2026-12-17`, `ck-run-gradle`, `redirect-build.init.gradle` (the PRE-O3 file) and `redirect-build.init.gradle.2026-12-17`; there is no `.pre-h12` file yet;
  - `df` of `/media/temp_storage`: 2659M available, 53 percent used; `pgrep -u ckrunner | wc -l` gave 0; `~/ck-h12/live/` does not exist yet; `~/toolchain` HEAD is `6a531e3`, with two modified tracked files (`sep/acceptance/mutation/h12_ci.py`, `sep/docs/REVIEW_AND_STATUS.md`).

## 1. Gates before any root step

Nothing in sections 3 and 4 is run until every row here is checked and the owner says so. The coordinator keeps the evidence in the place named.

| # | Gate | Evidence needed | Where it will be found | State on 2026-12-25 (from the sources) |
|---|---|---|---|---|
| G1 | The owner reads the listener (gate G3 of the plan, `H12_O2_PLAN.md` line 295: "The owner reads the listener and the candidate init file.") | The owner's word that the reading is done. The review order of spec OD7 (`H12_SPEC.md` line 141) names `init.gradle` line numbers of the BRANCH file; the shipped file is now 295 lines, so those numbers no longer apply (section 11, U-18). | The coordinator prepares a reading guide for the current 295-line file (`REVIEW_AND_STATUS.md` line 805 lists "gate G3 reading guide" as work still to do). | Not done. |
| G2 | The owner reads the candidate init file | The owner's word. The candidate is the installed file plus the listener, two top-level `allprojects` blocks, per `H12_SPEC.md` line 54 and `REVIEW_AND_STATUS.md` line 779. The coordinator shows the diff (step P-6). | `~/ck-h12/drafts/redirect-build.init.gradle` | Not done. |
| G3 | A static structure test of the candidate, approved by the owner first (plan Phase 1 step 4, `H12_O2_PLAN.md` line 273: "with an owner-approved static test of that structure") | The approved test text; its run output. What it should check is in `H12_SPEC.md` line 54 (the listener is a SECOND block, after O3's block, so its `return` cannot end O3's closure) and risk 2 (line 83). | Nowhere yet: `REVIEW_AND_STATUS.md` line 779 says "No static-structure test for gate G3 has been written". | **UNKNOWN: the test does not exist and no wording is approved** (U-1). |
| G4 | R22: a real build of the EXACT combined candidate, including a run with the configuration cache requested that shows O3 is not skipped (`H12_SPEC.md` line 183) | The throwaway tree, the commands, both outputs. Done by the owner, in a throwaway tree, outside the wrapper; "this tests the structure and the early `return`, not the O3 launcher" (line 183). | `~/ck-h12/live/r22/` (to be made; outside git). | Partly done by the coordinator on 2026-12-25 (`REVIEW_AND_STATUS.md` line 779: `help` runs with the candidate and a second `--configuration-cache` run reuses the cache; the build exits 1 because of the problems report). That is not R22: no test task ran and nothing showed O3 is not skipped. **UNKNOWN: the exact commands and the observable that proves "O3 is not skipped"** (U-2). |
| G5 | Landing-gate item 1: a fault-isolated, bounded listener with real behavioural tests (R10, R11) (`H12_SPEC.md` line 190) | Suite `test_h12_listener_harness` result on the final tree; the mutation result on the listener. | Plan Phase 5 step 0 rerun (`H12_O2_PLAN.md` line 321): raw logs go to `~/ck-h12-box/rerun-logs/`. Recorded count 172 (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 50), not re-run by this draft. | Recorded only. |
| G6 | Landing-gate item 2: explicit task and run association, conservative duplicate handling, the documented suite limitation (R5, R7, R8, R9) | `test_ck_structured` (209 recorded) and `test_handoff` (52 recorded) on the final tree. | `~/ck-h12-box/rerun-logs/`; `sep/docs/h12/R24_PINS.md`. | Recorded only. |
| G7 | Landing-gate item 3: one authoritative OD5 trigger specification (R13) | Spec section 11 truth table is the single authority (`H12_SPEC.md` line 174); `test_h12_report_line` (92 recorded). | Same. | Recorded only. |
| G8 | Landing-gate item 4: merged-renderer H10 compatibility across text, record and mixed paths, THEN the agreed mutation runs (`H12_SPEC.md` line 190) | `test_h12_h10_compat` (126 recorded). The H10 round-3 mutants on the merged tree: 37 of 37 killed, run #1 of `ci/mutation-h10-merged` at `53f886e` (`REVIEW_AND_STATUS.md` line 789). The H12 mutation run on `ci/mutation-h12` (pushed as `62fbdf7`, `REVIEW_AND_STATUS.md` line 797): the run itself had NOT been observed when the status was written. | Artifacts come from the owner. | **H12 mutation result: not read.** |
| G9 | The owner's ruling on the mutation result. Owner ruling of 2026-12-25 (`REVIEW_AND_STATUS.md` line 795): bar A, B per mutant, C rejected; "We are not removing any mutants at this stage if designer argued them as equivalent. Each mutant needs individual examination by either me or an agent." `unclear` counts as survived (OD7.3, `H12_SPEC.md` line 135). OD7 bar: 100 percent of non-equivalent mutants in the critical areas, at least 90 percent elsewhere (line 74). | A per-mutant examination record with the owner's or an agent's verdict; the owner's ruling that the bar is met. | `sep/docs/h12/` (to be written). | Not done. |
| G10 | The three `O3_SPEC.md` amendments (OD8, `H12_SPEC.md` line 143): J16 (spec line 94 says "the H12 listener is NOT part of this install"), the install sentence (line 200), answer 14 (line 241: "separate: the O3 install does not carry the H12 listener"). | A diff the owner approves. The wording is not drafted (`REVIEW_AND_STATUS.md` line 805: "the three `O3_SPEC.md` amendments as a diff" is work to do). The spec does not say whether they are made before or after the install (section 11, U-10); this draft puts the DIFF approval before the install so the documents are not wrong while the listener is live. | `sep/docs/O3_SPEC.md` | Not done. |
| G11 | Two install-time checks added by the coordinator, NOT ruled on by the owner (`H12_SPEC.md` line 143): (a) nothing in O3's block or elsewhere realizes Test tasks eagerly (for example `tasks.all {}`) before the second block attaches; (b) `timeout.convention(...)` collides with no timeout or convention that O3 or Gradle 9.3.1 sets. Also the Gradle 10 deprecation notice must be identified before the install (`H12_SPEC.md` line 202, item 6). | The coordinator's reading of the candidate for (a) and (b); the owner decides whether they are required. | In the G2 reading. | Open. |
| G12 | Owner rulings still open that touch landing: the five port-check points; the inconsistency between spec section 7 step 5 "Done means" (line 57) and landing-gate items 5 and 6 (line 190) (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 89; `REVIEW_AND_STATUS.md` line 805). | The owner's ruling. | `REVIEW_AND_STATUS.md` lines 801 and 805. | Open. |
| G13 | The owner's word that the machine is free (plan Phase 1 step 5, `H12_O2_PLAN.md` line 274) before any local suite run. | The word. | The owner. | Open. |

**The one stop point.** Nothing from section 3 on is started until the owner has said, in his own words, that gates G1 to G13 are passed.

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

**P-6 [COORDINATOR, read-only] The candidate is exactly the installed file plus the listener.** The coordinator runs three read-only commands and reads the output. (a) `sha256sum` of the candidate: expect `ba81e339bde23a903715b1da980f6e4b9efef8473979baac50f4554644cfa19b`. (b) `cmp` of the first 34 lines with the installed file. (c) `diff` of lines 36 to 330 with `sep/ckrunner/ck-structured-failures.init.gradle`. Stop: any difference not explained by an edit the owner approved after G2. If the candidate changed, G1, G2, G3 and G4 are repeated for the new file.

**P-7 [OWNER] Disk space.**

```
df -h /media/temp_storage | tail -1
```

Expect: the line for the build disk. The floor: "at least 1.5 GB free on the build disk before any traced run" (`H12_SPEC.md` line 145; the same figure is in `PHASE_C_INSTALL.md` line 236: "If the free space in the first line is under 1.5 GB, do not start"). The spec names a TRACED run; the live runs here are not traced, but the same floor is applied (section 11, U-8). Stop: under 1.5 GB free (2659M on 2026-12-25). Repeat the `df` before each of the three live runs.

**P-8 [OWNER] The folder for output that names hidden tests.** Every step below that produces output naming hidden tests keeps it in `~/ck-h12/live/`, outside git (`H12_O2_PLAN.md` line 312). The coordinator does not copy such output into any repo file, any agent workspace or any message to an agent.

```
mkdir ~/ck-h12/live
```

Expect: no output. (The mode of the folder is not specified by any source: U-16.) Stop: an error other than "File exists".

**P-9 [COORDINATOR, read-only] State of the repository at the install.** `git -C ~/toolchain status --short` and `git -C ~/toolchain log --oneline -1` are read and recorded in `~/ck-h12/live/`. The port is on `origin/main` at `b3a0434`; later local commits are history on `ci/mutation-h10-merged` and `ci/mutation-h12` (`REVIEW_AND_STATUS.md` lines 771 to 773 and 797). The owner says which commit is the landing tree.

**P-10 [OWNER] Before the install: the rollback must be ready.** Ready means: the plan Phase 4 rollback lines are in front of the owner (section 9) and the backup of step B-1 exists and is verified (B-2 to B-4).

## 3. Backup

The backup is its own file. `/opt/ck-testjvm/backup/redirect-build.init.gradle` is the PRE-O3 file; restoring it would remove O3 (`H12_O2_PLAN.md` line 228; spec line 56). Never restore from it.

**B-1 [OWNER, root]** Copy the installed file, keeping its mode and times (`H12_O2_PLAN.md` line 302; spec line 56 gives the target name).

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

The stop point of section 1 has been passed. No build, and no `ck_run.sh` command, runs between this step and the end of section 5 except the ones named there (`PHASE_C_INSTALL.md` line 307: the init file changes first; section 5 probes it).

**I-1 [OWNER, root]** Install the candidate. Plan line 304 (the same form as `PHASE_C_INSTALL.md` line 302).

```
sudo install -o root -g root -m 644 ~/ck-h12/drafts/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output. Stop: any error. If the owner is unsure whether it ran, go to V-1 before anything else.

**I-2 [OWNER]** Put the same file into the repository working tree (plan line 305). It is a change in the working tree only; it is committed at the gate commit (section 10) on the owner's word.

```
cp ~/ck-h12/drafts/redirect-build.init.gradle ~/toolchain/redirect-build.init.gradle
```

Expect: no output. Stop: any error.

## 5. Verification L1 (J18 probe, counts, E10)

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

**V-5 The J18 probe rerun, then the counts.** Q12 is reopened by this install, and the probe rerun is the evidence for it (`H12_SPEC.md` line 7; `H11_DECISIONS.md` decision 51). The J18 check itself is unchanged by this install; the probe shows that the O3 restriction still holds with the second block present. The recorded result to match is `H11_DECISIONS.md` decision 43: "517 run, 6 failed (hygiene only), probe 26 of 26, no failure message; the non-probe tests match the control apart from the six hygiene cases." Decision 49's run (`phaseC/probe3.*`) gave the same, and `factcheck2-evidence.txt` lines 1 to 5 record "discovered 517 executed 517 failed 6 skipped 0", "probe cases passed: 26 of 26".

**The exact command list of the probe3 run is not recorded in any one file** (U-3). The nearest recorded procedures are `PHASE_C_INSTALL.md` section 5b (lines 109 to 158: the probe test and the canaries), section 5f (lines 255 to 293: rerun with the fixed probe) and section 7 E10 (lines 323 to 337). The steps below assemble those lines for the INSTALLED path through `sb_build.sh`. The coordinator checks that each file named exists before the owner runs the next step (handoff section 17 item 4). Output of these steps names hidden tests: it goes to `~/ck-h12/live/` and nowhere else.

**V-5a [OWNER]** No `ck_run.sh` command and no other build runs until the cleanup step V-5k is done: `sb_build.sh` puts hidden-test output into the shared `out/app` (`PHASE_C_INSTALL.md` lines 78 and 321).

**V-5b [OWNER]** Make a full copy of the app at `747ed8f` (lines 324 to 327; the revision is the one the runner builds, `PHASE_C_INSTALL.md` line 80).

```
mkdir -m 2770 /media/temp_storage/strongbox-build/ck-run/o3-full
```

```
git -C ~/CipherKey1 archive 747ed8f | tar -x -C /media/temp_storage/strongbox-build/ck-run/o3-full
```

```
chmod -R g+rwX /media/temp_storage/strongbox-build/ck-run/o3-full
```

Expect: no output. Stop: any error. (Read on 2026-12-25: `strongbox-build/ck-run/` holds only `h12-base`; `~/CipherKey1` has commit `747ed8f`.)

**V-5c [OWNER]** Put the probe test and the four canaries in place (`PHASE_C_INSTALL.md` lines 114 to 119).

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
sudo -u ckrunner sh -c "mkdir -p /media/temp_storage/strongbox-build/out/app/reports && echo canary > /media/temp_storage/strongbox-build/out/app/reports/ck-reach-canary"
```

Expect: no error (the `tee` line prints `canary`; the source line 117 discards that with `>/dev/null`, which is dropped here only so that no redirect follows `sudo`; the `sh -c` lines are copied from the source and contain `&&` INSIDE the quoted string, which the source uses). The probe test file's sha256 recorded at line 111 is `d49832097295c8ef4c9389451f93efd761ffc770a85d6be242e6831b972f66a6`, BEFORE the owner-approved fix of the `/bin/cat` case, so a different current hash is expected: the coordinator reads the file and says (U-3). Stop: any error.

**V-5d [OWNER, root] In a SECOND terminal, leave this running** (`PHASE_C_INSTALL.md` line 125). It is the Unix-socket listener the probe tests for.

```
sudo -u ckrunner python3 -I -c 'import socket,signal; s=socket.socket(socket.AF_UNIX); s.bind("\0ck-reach-probe"); s.listen(64); signal.pause()'
```

Expect: no output; the terminal stays busy. Stop: an error.

**V-5e [OWNER]** Every probe target exists (a missing one is not a pass; line 128). The line is copied from the source with `B` written out.

```
for f in /media/temp_storage/strongbox-build/ck-run/o3-full/app/src/main/java/com/example/crypto/SecureVaultRepository.kt /media/temp_storage/strongbox-build/ck-run/o3-full/build.gradle.kts /media/temp_storage/sbx/logs/ck-reach-canary /media/temp_storage/strongbox-build/results/ck-reach-canary /media/temp_storage/strongbox-build/out/app/reports/ck-reach-canary /media/temp_storage/strongbox-build/gradle-home/daemon/ck-reach-canary /proc/1/cmdline; do sudo -u ckrunner test -r $f && echo ok || echo "MISSING $f"; done
```

Expect: seven lines `ok`. Stop: any `MISSING`.

**V-5f [OWNER]** The listener socket exists.

```
grep -c '@ck-reach-probe' /proc/net/unix
```

Expect: a count above 0. Stop: 0.

**V-5g [OWNER] The probe run through the installed path** (the `sb_build.sh` form of `PHASE_C_INSTALL.md` line 332, which runs the whole suite, so 517 tests with the probe class).

```
~/toolchain/sb_build.sh /media/temp_storage/strongbox-build/ck-run/o3-full < /dev/null | tee ~/ck-h12/live/probe-h12.log
```

Expect: the line `exit=1  log=...  xml=...` (the build fails because of the six hygiene tests). The process takes tens of minutes (U-13: no duration is recorded for this run; the OD9 baseline of one test took 3 min 28 s). Stop: `refused:` in the output; the wrapper's `refused: worker temp folder is not empty` (exit 3); an exit other than 1.

**V-5h [OWNER]** Count the results (`PHASE_C_INSTALL.md` line 333 uses `count.py` on a `.tests` file whose creation is not shown in the document: U-3). The coordinator counts the XML files itself from `/media/temp_storage/strongbox-build/results/o3-full` and writes the result to `~/ck-h12/live/`. Expect: discovered 517, executed 517, failed 6, skipped 0; the six failures only in `ProductionSourceHygieneTest`; the probe cases 26 of 26; no failure message from the probe class. Stop: anything else.

**V-5i [COORDINATOR, read-only] The listener's file.** The coordinator checks whether `ck-failures.json` is present next to the copied XML in `/media/temp_storage/strongbox-build/results/o3-full` (spec section 4, `H12_SPEC.md` line 32: `copy_results` copies it "when it is there"; whether `sb_build.sh`'s `handoff.py results` command passes the freshness argument for the JSON is not stated in what was read: U-4). If present, it records `v`, `complete`, the record count and `task_stop` (absent is correct for a plain failure). If absent: that is a finding, not a pass; stop and report.

**V-5j [OWNER] Stop the socket listener and reap.** Stop the listener of V-5d with Ctrl-C and reap:

```
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

Expect: no output. Then `pgrep -u ckrunner | wc -l` gives 0.

**V-5k [OWNER] Remove the canaries and the copy** (`PHASE_C_INSTALL.md` lines 154 to 157 and 286 to 291; 433 to 436). One command per block:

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

Do NOT delete `/media/temp_storage/strongbox-build/ck-run/o3-full` yet: V-6 reuses it. The shared `out/app` is emptied at the end of section 8.

**V-6 [OWNER] E10: the 491 count without the probe class** (`PHASE_C_INSTALL.md` line 390: "491 tests with only the six hygiene failures"; `H12_SPEC.md` line 56 and OD9 line 145 name "the 491 count"). 517 less the 26 probe cases is 491 (my arithmetic, consistent with the two records; U-3). Remove the probe test, then run again.

```
rm /media/temp_storage/strongbox-build/ck-run/o3-full/app/src/test/java/com/example/agent/ReachProbeTest.kt
```

```
~/toolchain/sb_build.sh /media/temp_storage/strongbox-build/ck-run/o3-full < /dev/null | tee ~/ck-h12/live/e10-h12.log
```

Expect: `exit=1`; 491 run; only the six `ProductionSourceHygieneTest` failures. Stop: any other count or failure.

**V-7 [COORDINATOR, read-only] E10, the listener on a real Android run.** For the six hygiene failures: read `ck-failures.json` (if present) and compare the record path with the text path. Plan line 312: "The JSON of the six hygiene failures is rendered offline with and without the JSON; rows must be equal or differ only as OD3 approves." **The command that renders a given results folder offline is not named in any source (U-5).** Until it is, this step is done by reading the six records against the XML. Output names hidden tests: `~/ck-h12/live/` only.

**V-8 The J18 reopening and Q12.** The probe rerun above is what J18 requires (`O3_SPEC.md` line 96). Q12 stays reopened; it is closed only by the owner (section 10, step F-1). Stop the section here: tell the coordinator the V results before section 6.

## 6. L2 (R24 cases)

Sources: plan L2 (`H12_O2_PLAN.md` lines 313 to 320); spec section 7 step 4 (line 56) and R24 (line 185). R24 text: "L2 must attempt pre-creation, deletion and rename, modification of an existing file and modification by a surviving process, not only creation". Spec step 4: "per section 12 (R24) the L2 test also attempts pre-creation, deletion and rename, modification of an existing file, and modification by a surviving process".

**What the test proves.** That the listener's result file cannot be forged or removed from the restricted test. The expectation comes from the plan: `out/app/test-results` is in `CK_NEVER_S` and nothing in the read and write grants covers it (`H12_O2_PLAN.md` line 231, "[inferred from the table]"; `ck_grants.h` read on 2026-12-25 lists `CK_B "/out/app/test-results"` in `CK_NEVER_S`). The plan itself says this "was never tested" in the O3 setting (`H12_SPEC.md` line 11). This step is that test. Where the plan names the folder `out/app/test-results/testDebugUnitTest` (line 317) and spec step 4 names `out/app/test-results` (line 56), both are tried (U-7 and section 11 D-2).

**The throwaway test `H12LiveProbeTest.kt`.**
- It goes in `~/agent-ws/ck-test/app/src/test/java/com/example/agent/`, placed by the OWNER (plan line 313: "in ck-test's `com/example/agent/`, placed by the owner"). The folder may have to be made with `mkdir -p`.
- **No such file exists in any source** (`grep` found `H12LiveProbeTest` only in docs). The coordinator drafts it and shows it to the owner; the owner approves it before it is placed (U-6). It must contain the cases of the plan (a forged nested cause; a plain failure; a passing test; the permission test; optionally a Robolectric failure) and the R24 cases below.
- The R24 attempts, from the spec wording, each to be refused with a permission error: (a) pre-creation of `ck-failures.json` in the result folder; (b) deletion of `ck-failures.json` and of a result XML; (c) rename of either; (d) modification of an existing file; (e) modification by a surviving process. **UNKNOWN (U-7):** which "existing file" (d) means, since the listener writes `ck-failures.json` only after the tests (listener file: root `afterSuite`), so during the test only earlier files such as XML of an earlier class can exist; and how (e) can be run, because the runner reaps leftover processes and refuses the run when processes survive (`ck_run.py` `runner_clear`; "RUNNER REFUSED", spec line 177). The owner rules both before the file is written.
- Its output names hidden tests only if it prints them. The run's raw output: `~/ck-h12/live/` only.

**L2-1 [COORDINATOR, read-only]** Show the owner the draft of `H12LiveProbeTest.kt`. Stop: no approval, no placement.

**L2-2 [OWNER]** Place the approved file (the path is the owner's own, from the approved draft).

```
cp ~/ck-h12/live/H12LiveProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12LiveProbeTest.kt
```

Expect: no output. Stop: any error.

**L2-3 [OWNER] The run through the real runner** (plan line 320: `ck_run.sh ck-test test H12LiveProbeTest`; handoff section 7, line 209: `sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test <Class>"`; the class name must match `[A-Za-z0-9]{1,80}`, `ck_run.py` line 52). The plan says to run it in the background and to wait on `record.json`, not on the completion notice. The output of the run names hidden tests: it goes to the log file in `~/ck-h12/live/`.

```
sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test H12LiveProbeTest" < /dev/null > ~/ck-h12/live/l2-report.txt 2>&1
```

Expect: the command returns after the build (minutes); exit status 1 is normal for a failing probe. Stop: `RUNNER REFUSED`; `refused:`; a hang past 30 minutes (the runner's limit is 1800 s, `ck_run.py` line 38).

**L2-4 [COORDINATOR, read-only]** Read, in the newest folder of `~/toolchain/sep/runs/` (the folder is gitignored: `sep/runs/`; the run id is printed nowhere agent-visible):
- `record.json`: `failure_paths` shows the RECORD path for the structured cases (plan line 320: "`failure_paths` shows the record path"); `exit`; the copy outcome keys (`copy_count`, `copy_rejected`; the key names are marked OPEN in `ck_run.py` line 120, U-21).
- `l2-report.txt`: the report. Expect: no fake text from the forged nested cause (plan line 320); the TESTS counts equal the XML in the run folder.
- Each R24 attempt reported as refused with a permission error; the result file still `ck-failures.json` as the listener wrote it (compare its sha256 with the copy in the run folder).
- An OFFLINE control without the JSON shows the fake text (plan line 320). The command for the control is not named in any source (U-5).

**L2-5 [OWNER] Remove the throwaway test afterwards** (plan line 320: "Remove the test file afterwards").

```
rm ~/agent-ws/ck-test/app/src/test/java/com/example/agent/H12LiveProbeTest.kt
```

Expect: no output. The coordinator confirms the workspace has no uncollected change from it.

**Stop:** if any R24 attempt succeeds (a forged, deleted, renamed or modified result file), stop, do not continue to section 7, and tell the coordinator. Rollback (section 9) is the next step if the owner so decides.

## 7. The two OD9 live runs

Source: spec OD9 (`H12_SPEC.md` line 145): "TWO live runs under the launcher: a hang that ends at the 1200 s default timeout (about 21 minutes) AND a worker death (`System.exit` or a kill), because they exercise different classification branches and write sequences"; R20 (line 181). The baseline without the listener is `sep/docs/h12/experiments/od9-baseline/` (a `System.exit(3)` test: exit value 3, XML skipped=1, `failures=0`).

Both runs go through the real runner (the report sentence is printed by `ck_run.py`) with the installed listener, from the `ck-test` workspace like L2. Each needs its own approved throwaway test, placed by the owner and removed afterwards. Disk: repeat P-7 before each run (floor 1.5 GB). Output that names hidden tests stays in `~/ck-h12/live/`.

### 7.1 Run A: a hang ended by the 1200 s default timeout

- **The test.** `H12HangProbeTest.kt` (name proposed; the class name must match `[A-Za-z0-9]{1,80}`). **No hang test file exists in any source** (U-5b). Spec line 29 records a "hung cause-cycle test" stopped by the task timeout in the verifiers' runs, but the test text is not in the files read. The coordinator drafts a test that does not return, shows it to the owner and the owner approves it first. It must set no timeout of its own, because "any project timeout wins" (`H12_SPEC.md` line 28) and a project timeout would not show the default.
- **Placement.** Same folder as L2, placed by the owner (command as L2-2 with this file name); removed afterwards.
- **Expected time.** About 21 minutes (spec line 145); the runner's own limit is 1800 s (`ck_run.py` line 38), so the 1200 s default must fire first.

**O-A1 [OWNER]**

```
sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test H12HangProbeTest" < /dev/null > ~/ck-h12/live/od9-hang-report.txt 2>&1
```

The coordinator waits on `record.json` appearing in the newest folder of `~/toolchain/sep/runs/`, not on a completion notice (plan line 320).

Expect (all from the spec):
- The report contains, as one fixed line next to the status line, exactly: `TEST DID NOT FINISH: the tests were stopped at the time limit (20 minutes unless the project sets its own); later results are missing.` (`H12_SPEC.md` line 107; code `ck_run.py` lines 469 to 472). Truth table row 5 (line 117).
- The report's TESTS line shows the skipped test and no failure block (spec line 28: the XML then shows one skipped test and no failure).
- The copied `ck-failures.json` has `task_stop` equal to `timeout` (spec lines 93 and 105), and `record.json` carries `task_stop` too (`ck_run.py` line 922).
- No "killed", "hung", "listener", "recorded" or "no_records" word appears in the report (spec line 107).

Stop: no sentence; the generic sentence instead of the timeout one; the runner's sentence (`the build was stopped at the runner's time limit`), which would mean the 1200 s default did NOT fire (spec line 107: the fourth sentence is for `rc == 124`); `RUNNER REFUSED` (processes survive the reap, `ck_run.py` exit 3); `task_stop` absent. Any of these is a finding: run `ck-run-gradle --reap` as in V-5j, then `pgrep -u ckrunner | wc -l` must be 0, and report to the coordinator.

**O-A2 [COORDINATOR, read-only]** Read: the report; `record.json` (`task_stop`, `failure_paths`, `exit`); the copied `ck-failures.json` (`task_stop`, `complete`, `no_records_for_failed_task`); the copied XML (skipped count). Write the findings to `~/ck-h12/live/`.

### 7.2 Run B: a worker death

- **The test.** The baseline test `~/toolchain/sep/docs/h12/experiments/od9-baseline/ExitProbeTest.kt` exists (it calls `System.exit(3)`, class `ExitProbeTest`, package `com.example.agent`). The spec allows `System.exit` or a kill (line 145). The owner may reuse it unchanged: the owner copies it into the ck-test workspace folder as in L2-2.

```
cp ~/toolchain/sep/docs/h12/experiments/od9-baseline/ExitProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/ExitProbeTest.kt
```

**O-B1 [OWNER]**

```
sg ckbuild -c "~/toolchain/sep/runner/ck_run.sh ck-test test ExitProbeTest" < /dev/null > ~/ck-h12/live/od9-exit-report.txt 2>&1
```

Expect (from the spec): the report contains `TEST DID NOT FINISH: the process running the tests ended early (for example System.exit or Runtime.halt); later results are missing.` (`H12_SPEC.md` line 107; truth table rows 3 and 4, lines 115 and 116); the TESTS line shows `run 1, failed 0, skipped 1` (the baseline XML had `tests="1" skipped="1" failures="0"`); `task_stop` is `process_exit` (spec line 93: exit gives `TestWorkerFailureException` then `ProcessExecutionException ... non-zero exit value N`); the baseline Gradle message was `finished with non-zero exit value 3`. Stop: as in Run A.

**O-B2 [COORDINATOR, read-only]** As O-A2.

### 7.3 After each run

**O-C1 [OWNER]** Remove the throwaway test file from the workspace (as L2-5, with the file's name). Then reap and count:

```
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

```
pgrep -u ckrunner | wc -l
```

Expect: `0`. The runs leave hidden-test output in the shared `out/app`; it is emptied in section 8. Raw logs and reports stay in `~/ck-h12/live/` only.

**What is NOT covered by these two runs** (spec lines 94 and 128): the Gradle build process itself being killed (OOM killer, a cgroup, a whole-run timeout kill); the configuration cache requested (the listener is inactive, row 9 of the truth table); a kill of the test worker from OUTSIDE (only a self-kill was probed); more than one Test task. The owner is told so at closure.

## 8. The Android and O3 run, and landing-gate items 5 and 6

Spec line 190: "(5) a representative Android and O3 run covering both the timeout and the worker death (R20, R21); (6) a verified rollback, J18 handled as the owner decides, and the coordinator-side fallback diagnostics (R3, R23)". Spec R21 (line 182): "The 491-test run under the installed O3 and the listener IS that run; it can only happen after the root install, with the rollback ready." These two come AFTER the install and BEFORE H12 is closed or the listener is used generally (line 190).

This draft reads item 5 as satisfied when ALL of these exist on the installed path, with the listener present: V-5 (517 with the probe, 26 of 26), V-6 (491, six hygiene failures only), Run A (timeout sentence, `task_stop` equal to `timeout`) and Run B (exit sentence, `task_stop` equal to `process_exit`). Whether R21 also requires the timeout and the death to be done INSIDE the 491-test run is not stated (U-12). The owner rules.

**A-1 [COORDINATOR, read-only]** Assemble the item 5 evidence table in `~/ck-h12/live/`: for each of V-5, V-6, Run A, Run B: the log, the counts, the report sentence, the `task_stop` value, the sha256 of `ck-failures.json`.

**A-2 [OWNER]** Clean the shared output (`PHASE_C_INSTALL.md` lines 287 to 290 and 433 to 436; required: it removes hidden-test output from `out/app`):

```
sudo -u ckrunner find /media/temp_storage/strongbox-build/out/app -mindepth 1 -delete
```

```
sudo -u ckrunner find /media/temp_storage/strongbox-build/ck-run/o3-full -user ckrunner -delete
```

```
rm -rf /media/temp_storage/strongbox-build/ck-run/o3-full /media/temp_storage/strongbox-build/results/o3-full /media/temp_storage/strongbox-build/build-o3-full.log
```

```
find /media/temp_storage/strongbox-build/out/app -mindepth 1 | head
```

Expect: the last command prints nothing. (Run `cd /tmp` first in that shell: handoff section 17 item 5.) Stop: it prints names.

**A-3 The rollback drill (item 6) is section 9.** Item 6 is "verified" only after section 9 has been run to the end; the owner decides whether to do the drill, and the decision is recorded.

**A-4 Decision point.** After A-1 and A-3 the owner says one of: H12 stays installed (go to section 10), or rollback (section 9 and stop).

## 9. Rollback (full, with the R23 checks)

Sources: plan Phase 4 rollback (`H12_O2_PLAN.md` lines 308 to 311); spec section 7 step 4 (line 56); R23 (line 184); OD8 paragraph on the script cache (line 143). The renderer can stay: "with no JSON every failure takes the text path" (plan line 311). Restore from the `.pre-h12` backup only. NOT from `/opt/ck-testjvm/backup/redirect-build.init.gradle` (pre-O3: restoring it removes O3; spec line 56). Never `git checkout` a root-owned file (handoff section 7: "never `git checkout` a root-owned file"; this runbook restores the installed file only with `sudo install`).

**R-1 [OWNER, root]** Restore the installed file (plan line 309).

```
sudo install -o root -g root -m 644 /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12 /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: no output. Stop: any error.

**R-2 [OWNER]** Restore the repository copy. Plan line 310 uses `git show HEAD:...`; that is correct only while HEAD still holds the O3 file, that is BEFORE the gate commit of section 10. After the gate commit HEAD holds the listener version, so use the backup instead (the backup is `root:root 644` and readable). Before the gate commit:

```
git -C ~/toolchain show HEAD:redirect-build.init.gradle > ~/toolchain/redirect-build.init.gradle
```

After the gate commit:

```
cp /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12 ~/toolchain/redirect-build.init.gradle
```

Expect: no output. Stop: any error.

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

Expect: `root:root 644`.

**R-5 [OWNER]** The restored file has the hash it had before the install.

```
sha256sum /media/temp_storage/strongbox-build/redirect-build.init.gradle
```

Expect: `2f7856391ebe656821a1250813443f44cbcbab4db21ae7930625c22ba1dc90f1`.

**R-6 A real build after the rollback shows O3 still active and the listener gone** (R23). O3 active: a build through the installed path starts the test worker through the launcher (`PHASE_C_INSTALL.md` section 5c line 174: `grep NoNewPrivs /proc/$W/status` shows `NoNewPrivs: 1` while a test worker runs) and the J18 check does not throw. Listener gone: the copied results hold no `ck-failures.json`, and a `ck_run.sh` report for a failing test takes the text path with the coordinator-only reason in `record.json` (`failure_paths`; spec lines 39 and 40). Use the 5b/V-5 procedure for one full probe run (the same steps as V-5b to V-5k), then the E10 run V-6.

**R-7 The J18 probe in both directions** (R23: "rerun the J18 checks in both directions"). **UNKNOWN what "both directions" means (U-19).** This draft reads it as: the probe passes with the listener installed (V-5) and passes again after the rollback (R-6: 517 run, 6 hygiene failures, 26 of 26). The J18 throw path (a deliberately overwritten `Test.executable` fails the build; `PHASE_C_INSTALL.md` section 5e, lines 243 to 253) was exercised only with experiment init scripts, not through the installed path; whether the owner wants it here is his ruling.

**R-8 The R3 diagnostics.** After the rollback a `ck_run.sh` report for a failing test: `record.json` shows `failure_paths` with a reason for each failure, and the copy outcome of `ck-failures.json` (spec R3, line 164: "Keep the copy outcome ... in the coordinator-only `record.json`"). Expect the reason "no file" for every failure. Nothing changes in the agent-visible report (R3).

**R-9 The compiled-script-cache note.** Spec line 143: "After a rollback, a stale compiled init script should not outlive the file: Gradle's script cache is keyed by the script content [inferred], and the build user can write that cache (section 9, risk 4); say so in the rollback text." And R23 (line 184): "do not rely on the inferred content-keyed script cache without an observed rollback build". So: the real build of R-6 IS the observation. The layout of the script cache under the build user's Gradle home is "unverified" (spec line 83, risk 4; U-9). If R-6 shows the listener still active after the restore (a `ck-failures.json` appears), stop and tell the coordinator; do not clear any Gradle cache by hand.

**R-10 Byte equality of the production and sandbox listener blocks** (R23, line 184: "generate or check-equal the production and sandbox listener blocks from one source"). **It does not apply now:** `/opt/ck-sandbox/init.gradle` is not installed (read on 2026-12-25: `/opt/ck-sandbox/` holds `SandboxProbeTest.kt`, `prototype.init.gradle`, `run.sh`), and `sep/sandbox/init.gradle` contains no listener text (`grep -c` gave 0). It applies when the sandbox init file gets the block before the A3/H3 cut-over (D4, spec line 17; `O3_SPEC.md` line 96 and J18 amendment of decision 52). Then: the owner or coordinator compares the listener block in both files byte for byte.

**R-11 Q12 is not closed automatically.** The rollback returns the init file to a state J18 had measured, but J18's rule is that any change reopens Q12 and only the owner closes it (`H12_SPEC.md` line 7: "closing it again is done only after asking the owner"; R23: "Q12 stays the owner's call and its wording is untouched").

**R-12 After a rollback:** the `.pre-h12` backup stays. The renderer can stay in place. The throwaway workspace files and `ck-run` copies are removed as in A-2.

## 10. After: records, Q12 reopening, archive step, closure

**F-1 Q12 (reopened by the install).**
- What it means: installing the listener changes the init script, which is on the J18 list (`O3_SPEC.md` line 96), so row 12 of `O3_SPEC.md` (line 239, "reopened by any change in the J18 list") reopens and the J18 live probe is rerun. `H11_DECISIONS.md` decision 51: "installing the H12 listener changes the init script, which is on J18's list, so Q12 reopens then and the J18 live probe must be rerun." Decision 52 extends the list to the sandbox init file `/opt/ck-sandbox/init.gradle`. Owner on 2026-12-18: "Row 12 leave as is."
- Who decides: the OWNER. The coordinator does not change the wording or status of row 12, does not edit it, and does not record Q12 as closed. After V-5 (and R-6 if a rollback was done) the coordinator reports the probe result and asks the owner whether Q12 is answered again for the new init file, in the owner's words.
- What the coordinator may write without asking: only a dated record, in `REVIEW_AND_STATUS.md` and the handoff, that Q12 reopened at the install and what was measured.

**F-2 Commit gate** (spec line 56; plan line 321). One gate commit on the owner's word, no trailers, push only when told. The identity form is in handoff line 440 (`git -c user.name=... -c user.email=... commit ...`, "no trailers (owner rule, overrides the attribution reminder)"). Contents: the changed `redirect-build.init.gradle`, the O3 amendments, the H12 documents. A secrets scan runs first (plan line 321 item 5).

**F-3 What to record, and where** (plan Phase 5, line 321 item 6; spec section 7):
- `sep/docs/REVIEW_AND_STATUS.md`: a new dated section: install time, the hashes (candidate, installed, backup), V results, L2 results, both OD9 runs, rollback (done or not), Q12 state, errors found.
- `~/SESSION_HANDOFF_AGENT_BUILDING.md`: the same, with the new state in section 0.
- Memory: `~/.claude/projects/-home-vboxuser/memory/h12-phase0-state.md` and the line for it in `MEMORY.md`; also the H11/Q12 line if the owner closes Q12.
- `sep/docs/H11_DECISIONS.md`: a new numbered decision for the install and the Q12 reopening (the last existing number is 52; the next is 53: inferred).
- `sep/docs/h12/`: the evidence files that do NOT name hidden tests; everything that does stays in `~/ck-h12/live/` (plan line 312).
- Housekeeping from plan Phase 5 item 6 (line 321): remove the throwaway tree `strongbox-build/ck-run/h12-base`; delete the old token file `~/ck-o3-iso/.oauth-token` and the symlink in the box tooling.

**F-4 The archive step** (plan line 321; added 2026-12-24, owner approved; "it comes AFTER the live runs and BEFORE the owner's closure"). **Step 0 first (owner, 2026-12-24: "Rerun the earlier shit you deleted right before the archive step")**: on the FINAL merged tree, rerun the whole 26-suite net (the four that need the real tree layout in the real tree: `test_handoff`, `test_repo_hygiene` 22, `test_sandbox` 46, `test_role_hook_offline` 229; the others on a copy and on `HEAD` side by side), the four mutation runners (`mutate_h8` 13/13, `mutate_h7` 8/8, `mutate_handoff` 23/24 with the documented survivor, `mutate_sandbox` 21/21) and the pin 6 and 7 mutation checks of `R24_PINS.md`. The plan's own `test_handoff` figure is 51; the recorded figure after pin 9 is 52 (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 88; section 11 D-4). Space rules: `TMPDIR` on `/media/temp_storage/h12-rerun-tmp`, raw logs to `~/ck-h12-box/rerun-logs/`, `df` checked between batches, abort if `/tmp` exceeds 1.8 GB. Then items (1) to (6) of the plan: evidence under `sep/docs/h12/`, the box tooling under `sep/isolation/`, raw subagent transcripts outside git in `~/ck-h12-box/session-...-archive/`, built from copies, a secrets scan before every commit, push on the owner's word, housekeeping.

**F-5 Closure.** The owner closes H12 (plan lines 321 and 329: "The owner has closed it."; spec line 57). It is NOT closed by the coordinator. Before the closure the coordinator lists for the owner what the sources say is still open: the section 7.3 "not covered" list; the spec's "H12 done" definition (spec line 57: "all gates passed, the H10 rules proved on all three paths, the round-3 mutants valid again and killed, the H12 mutants at the bar, L1 and L2 passed, and the owner closes H12") together with gate items 5 and 6 (G12). H10 can then be put to the owner for closure; after O2's cut-over L2 is repeated through the sandbox (spec line 57).

## 11. Sources and gaps

### 11.1 Step table

| Step | Source (file and line) |
|---|---|
| Gate order (sections 1 to 4 before root, 5 to 9 after) | `sep/docs/h12/H12_SPEC.md` line 190 |
| G1, G2 | `H12_O2_PLAN.md` line 295; `H12_SPEC.md` lines 54, 141; `REVIEW_AND_STATUS.md` lines 779, 805 |
| G3 | `H12_O2_PLAN.md` line 273; `REVIEW_AND_STATUS.md` line 779 |
| G4 (R22) | `H12_SPEC.md` line 183; `REVIEW_AND_STATUS.md` line 779; `FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 80 |
| G5 to G8 | `H12_SPEC.md` line 190; `FACTCHECK_PLAN_STALENESS_2026-12-25.md` lines 49, 50; `REVIEW_AND_STATUS.md` lines 789, 797 |
| G9 | `REVIEW_AND_STATUS.md` line 795; `H12_SPEC.md` lines 74, 135 to 140 |
| G10 | `H12_SPEC.md` line 143; `O3_SPEC.md` lines 94, 200, 241 |
| G11 | `H12_SPEC.md` lines 143, 202 |
| G12 | `H12_SPEC.md` lines 57, 190; `FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 89 |
| G13 | `H12_O2_PLAN.md` line 274 |
| P-1 | `H12_O2_PLAN.md` line 300; `PHASE_C_INSTALL.md` line 19 |
| P-2 | `H12_O2_PLAN.md` line 298 |
| P-3 | `PHASE_C_INSTALL.md` line 23 |
| P-4, P-5 | disk read 2026-12-25; plan line 307 (the `stat` form) |
| P-6 | `REVIEW_AND_STATUS.md` line 779; disk read 2026-12-25 |
| P-7 | `H12_O2_PLAN.md` line 299; `H12_SPEC.md` line 145; `PHASE_C_INSTALL.md` line 236 |
| P-8 | `H12_O2_PLAN.md` line 312 |
| P-9, P-10 | `REVIEW_AND_STATUS.md` lines 771 to 773, 797 |
| B-1 | `H12_O2_PLAN.md` line 302; `H12_SPEC.md` line 56 |
| B-2 to B-4 | plan line 306 (the `cmp` form); disk read 2026-12-25 |
| I-1 | `H12_O2_PLAN.md` line 304; `PHASE_C_INSTALL.md` line 302 |
| I-2 | `H12_O2_PLAN.md` line 305 |
| V-1, V-2 | `H12_O2_PLAN.md` lines 306, 307 |
| V-3, V-4 | draft's own checks (no source line) |
| V-5 (all) | `H12_O2_PLAN.md` line 312; `H11_DECISIONS.md` decision 43 (line 109); `PHASE_C_INSTALL.md` lines 109 to 158, 255 to 293, 323 to 337, 433 to 436 |
| V-6 | `PHASE_C_INSTALL.md` lines 332 to 337, 390; `H12_SPEC.md` lines 56, 145 |
| V-7 | `H12_O2_PLAN.md` line 312 |
| V-8, F-1 | `H12_SPEC.md` line 7; `O3_SPEC.md` lines 96, 239; `H11_DECISIONS.md` decisions 51, 52 |
| L2 (all) | `H12_O2_PLAN.md` lines 313 to 320, 231; `H12_SPEC.md` lines 11, 56, 185; handoff line 209 |
| 7.1 Run A | `H12_SPEC.md` lines 28, 29, 107, 117, 145, 181 |
| 7.2 Run B | `H12_SPEC.md` lines 93, 107, 115, 116, 145; `od9-baseline/README.md` |
| 7.3 | `H12_SPEC.md` lines 94, 128; `PHASE_C_INSTALL.md` section 5c |
| 8 (A-1 to A-4) | `H12_SPEC.md` lines 182, 190; `PHASE_C_INSTALL.md` lines 287 to 290, 433 to 436 |
| R-1 | `H12_O2_PLAN.md` line 309; `H12_SPEC.md` line 56 |
| R-2 | `H12_O2_PLAN.md` line 310 |
| R-3 to R-5 | `H12_SPEC.md` line 184 (R23) |
| R-6 | `H12_SPEC.md` line 184; `PHASE_C_INSTALL.md` line 174 |
| R-7 | `H12_SPEC.md` line 184 |
| R-8 | `H12_SPEC.md` lines 39, 164 |
| R-9 | `H12_SPEC.md` lines 83, 143, 184 |
| R-10 | `H12_SPEC.md` lines 17, 184; disk read 2026-12-25 |
| R-11 | `H12_SPEC.md` lines 7, 184 |
| F-2 | `H12_SPEC.md` line 56; plan line 321; handoff line 440 |
| F-3 | `H12_O2_PLAN.md` line 321 |
| F-4 | `H12_O2_PLAN.md` line 321 |
| F-5 | `H12_O2_PLAN.md` lines 321, 329; `H12_SPEC.md` line 57 |
| Interaction rules (one command per line, `< /dev/null`, `cd /tmp`, stop point once) | `SESSION_HANDOFF_AGENT_BUILDING.md` lines 694 to 701, 213 |

### 11.2 UNKNOWN items

1. **U-1** The static structure test of the candidate (gate G3): no test text exists and none is approved.
2. **U-2** R22: the exact commands, the throwaway project, the Gradle invocation (`--configuration-cache` is mentioned in `REVIEW_AND_STATUS.md` line 779, no flags beyond that), and what observable shows that O3 "is not skipped" when the configuration cache is requested (the wrapper always passes `--no-configuration-cache`, `ck-run-gradle` line 62, so R22 cannot be run through it).
3. **U-3** The exact command list of the probe3 run of 2026-12-17 (only "through the installed path on the full copy with `ReachProbeTest` added", decision 43); the current sha256 of `ReachProbeTest.kt` after the `/bin/cat` fix; how `$C/e10.tests` is made (`count.py` input); that 491 equals 517 minus the 26 probe cases is this draft's arithmetic.
4. **U-4** Whether `sb_build.sh`'s `handoff.py results` command (`handoff.py` lines 111 to 112 pass only `newer_than`) copies `ck-failures.json` when no `json_newer_than` is given.
5. **U-5** The command that renders a results folder offline with and without the JSON (plan line 312, line 320 "Offline control without the JSON"). **U-5b** A hang test file: none exists.
6. **U-6** The text of `H12LiveProbeTest.kt`: none exists.
7. **U-7** R24: which "existing file" case (d) means; how case (e), modification by a surviving process, can be run when the runner reaps leftovers; the exact permission-error text to expect.
8. **U-8** The disk floor for UNTRACED live runs: the spec and `PHASE_C_INSTALL.md` give 1.5 GB for a traced run only; no figure is given for the OD9 runs.
9. **U-9** The location of the compiled-script cache under the build user's Gradle home (spec line 83, "the layout is unverified").
10. **U-10** Whether the three `O3_SPEC.md` amendments come before or after the install, and their wording.
11. **U-11** The result of the H12 mutation run and the per-mutant examination records (not observed).
12. **U-12** Whether R21's "491-test run" must itself contain the timeout and the worker death, or whether separate runs satisfy gate item 5.
13. **U-13** Durations: no source gives the duration of a full 491/517 test run through `sb_build.sh`, or of the compile in the live runs.
14. **U-16** The mode of `~/ck-h12/live/`.
15. **U-18** The line numbers of the owner's listener review order (spec line 141) refer to the branch file; no current order exists.
16. **U-19** The meaning of "the J18 checks in both directions" in R23.
17. **U-21** The final key names `copy_count` and `copy_rejected` of `record.json` (marked OPEN in `ck_run.py` line 120; `REVIEW_AND_STATUS.md` line 801).
18. **U-22** The modification times, owner and mode the owner wants for `~/ck-h12/live/` outputs, and who pastes results: not stated (handoff item 3 says the coordinator reads them).
19. **U-23** The expected `ck_run.py` TESTS line text for Run A: the spec gives the sentence, not the full report.

(The ids are not consecutive: U-14, U-15, U-17 and U-20 were never assigned. The list above is complete as written.)

### 11.3 Deviations of this draft from the sources, and disagreements between sources

- **D-1** Spec section 7 step 5 "Done means" (`H12_SPEC.md` line 57: "all gates passed, ... L1 and L2 passed, and the owner closes H12") omits landing-gate items 5 and 6 which line 190 puts before closure. The plan's "H12 done" list (lines 323 to 329) omits them too. This draft follows line 190.
- **D-2** Folder of the L2 permission test. Plan line 317: "`out/app/test-results/testDebugUnitTest` exists and that creating `ck-failures.json` there is refused". Spec line 56: "creating `ck-failures.json` in `out/app/test-results` is refused". Both are listed in section 6.
- **D-3** The plan's lines use `&& echo same` (lines 298, 306; `PHASE_C_INSTALL.md` line 22). The owner's rule is one command per line with no chaining. This draft uses `cmp` alone (silent on equality).
- **D-4** `test_handoff`: plan line 321 "51"; spec R2 pin and `FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 48 say 52 (pin 9, commit `b531777`, on local `main` only). This runbook does not give a count for it; the rerun gives the number.
- **D-5** Rollback of the repository copy: plan line 310 (`git show HEAD:redirect-build.init.gradle`) is valid only before the gate commit; `PHASE_C_INSTALL.md` line 314 uses `git checkout --` for three files, which the handoff rule forbids for a root-owned file (the repository copy is not root-owned, but the installed file is restored only with `sudo install`). This draft adds `cp` from the `.pre-h12` backup for the case after the gate commit; that line is not in any source.
- **D-6** The plan's Phase 1 step 4 and Phase 3 (lines 273, 295) ask for a static test; spec R22 (line 183) asks for a real build (`FACTCHECK_PLAN_STALENESS_2026-12-25.md` line 80). This draft requires both (G3 and G4).
- **D-7** Spec OD9 says the 1.5 GB floor is "before any traced run" (line 145); the OD9 row (line 76) and the plan (line 349) say "disk at least 1.5 GB free first". This draft applies the floor to every live run.
- **D-8** The spec says the probe counts are "517 run" (line 56) and "the 491 count" (line 145 and `PHASE_C_INSTALL.md` line 390). Both are used: 517 with the probe class, 491 without (U-3).
- **D-9** Plan L2 (line 313) says the test file is placed "by the owner" in the ck-test workspace; the coordinator drafts it. The owner's standing rule (task brief) is that the coordinator installs nothing; placing a file in the workspace is not a root step and is tagged `[OWNER]`.
- **D-10** The commands in V-5c are copied from `PHASE_C_INSTALL.md` with `$B` written out and with the source's `>/dev/null` after `sudo tee` removed (line 117), so the `tee` prints `canary`. That is a change of this draft.
- **D-11** `sg ckbuild -c "..."` is the handoff's form (line 209) for runs by the owner's user. The `-c` string contains `~`, which the inner shell expands; whether the owner's session needs `sg` is not recorded beyond "covers a session that started before" the group membership (handoff line 209).
- **D-12** Plan Phase 4 `pgrep -u ckrunner | wc -l (expect 0)` is kept; plan line 293 ("Count stray `flock` processes before and after") is not included because it belongs to the local suite run (Phase 1 step 5), not to the root install.

# Verifier agent (Opus, high effort): fact check of the runbook draft v1 (2026-12-25)

Read-only verification of `~/ck-h12/RUNBOOK_DRAFT.md`. Verdict: usable only after its listed corrections; must not be run as written. Its corrections E1 to E30 and the lists B and C are applied by the drafter into v2 (see the status doc).

Provenance: extracted by script from the agent's own transcript; harness boilerplate removed; MODEL OUTPUT, not an owner ruling.

## 1. The task (verbatim)

You are an independent, READ-ONLY fact checker and verifier (high effort). Do NOT edit, create (outside your reply), delete, move, commit, push, or run any test suite, Gradle, sudo, or any install. Allowed: Read, grep, ls, stat, cmp, sha256sum, wc, df, `git -C ~/toolchain log/show/diff/ls-tree`, `bash -n` on a copied snippet, and python3 -I one-liners that only read. Cap yourself at about 60 tool calls. Plain precise prose, no profanity. Label every verdict TRUE / FALSE / PARTLY / UNSUPPORTED / CANNOT CHECK / UNSAFE with evidence (file and line, or the exact command output). Do not take any value, path, count, hash, flag or quote on faith, including from the draft and from this prompt.

OBJECT: `/home/vboxuser/ck-h12/RUNBOOK_DRAFT.md` (658 lines), a DRAFT landing runbook for H12 (the structured-failure listener, installed into the root-owned init script `/media/temp_storage/strongbox-build/redirect-build.init.gradle`) written by a Sonnet agent from: `~/toolchain/sep/docs/H12_O2_PLAN.md` (Phase 4, lines about 296 to 320, and Phase 5), `~/toolchain/sep/docs/h12/H12_SPEC.md` (sections 7, 8, 11, 12 (rows R1 to R25 and the six-item landing gate, line about 190), 13), `~/toolchain/sep/docs/O3_SPEC.md`, `~/toolchain/sep/docs/H11_DECISIONS.md` (decisions 51, 52), `~/ck-o3-iso/phaseC/PHASE_C_INSTALL.md`, the handoff (`~/SESSION_HANDOFF_AGENT_BUILDING.md` sections 7 and 17) and the fact check of the plan's staleness (`~/toolchain/sep/docs/h12/advisor/FACTCHECK_PLAN_STALENESS_2026-12-25.md`). The OWNER (not the coordinator) will run every root step with sudo, one command per line. The owner has not seen or approved the draft. The drafter's own report says it is least sure of: (1) the J18 probe procedure (V-5, R-7) assembled from several files; (2) the L2 and OD9 throwaway tests (sections 6 and 7: no `H12LiveProbeTest.kt` or hang test exists anywhere; R24 cases (d) and (e) underspecified; two different result-folder names in spec line 56 and plan line 317); (3) its own additions: a rollback `cp` line (R-2), the placement of the O3_SPEC amendments approval before the install (gate G10), R22 (G4: the wrapper always passes `--no-configuration-cache`, `ck-run-gradle` line 62, so R22 cannot go through it), and its reading of landing-gate item 5.

YOUR TASKS, in this order:
1. FACT CHECK every concrete value in the draft: each path, file name, folder, owner and mode, sha256 prefix, line count, command flag, exit code, test count, time limit, byte limit, disk floor, commit id, and every quoted spec/plan line number and quote. For each value give TRUE/FALSE with evidence; list every wrong or unsupported one with the exact corrected text. Check the live-state facts it says it read (candidate init file 330 lines = installed 34 lines + blank + listener 295 lines; candidate sha256 starts `ba81e339`; installed file `root:root 644` sha256 starts `2f785639`; backup folder `/opt/ck-testjvm/backup/` contents; 2659M free; 0 ckrunner processes) with the same commands (read-only).
2. COMPLETENESS against the sources: does the runbook contain EVERY landing requirement of spec sections 7, 8, 11, 12 (R20, R21, R22, R23, R24 and the six-item landing gate; R3 diagnostics; R10 and R11 install blockers; R13; any 'install-time checks' such as eager realization of Test tasks and a `timeout` convention collision named in the spec's OD8 row or section 13), the J18/Q12 requirements of O3_SPEC and decisions 51, 52, and the plan's Phase 4 and Phase 5 (archive step 0)? List every requirement that is missing, in the wrong order, or weakened, with the source line. Check the order of gates exactly against the spec's landing-gate paragraph.
3. SAFETY of each command: for every command the owner would type, say whether it is correct and safe: one command per line (no `&&`, `;`, pipes that hide failures); sudo targets exact; no step that could overwrite the wrong file (in particular the backup and rollback lines: the file `/opt/ck-testjvm/backup/redirect-build.init.gradle` is the PRE-O3 file and must never be used to restore; the `git show HEAD:...` rollback line that the drafter says restores the wrong file after a gate commit; the drafter's added `cp` line); no `git checkout` of a root-owned file; modes verified with `stat`; Gradle runs end with `< /dev/null`; nothing that could leave the runner in a half-installed state without a stop condition; every step has expected output and a stop condition. Mark each unsafe or ambiguous line UNSAFE with the fix.
4. RESOLVE the UNKNOWN items (U-*) and the deviations (D-*) in section 11 wherever the answer exists in a file you can read (for example the J18 probe commands in `PHASE_C_INSTALL.md`, the sha of `ReachProbeTest.kt`, whether `handoff.py` copies the JSON, the two result-folder names, `ck-run-gradle` line 62 and what R22 can use instead (for example the owner-run path `sb_build.sh` or a direct Gradle run as the owner with `-I`: check what exists and what the spec allows)). For each, state the answer with evidence or say it is truly unknown. Also give your own reading of the drafter's three self-doubts in (3) above: which reading of landing-gate item 5 and of R23 'J18 in both directions' the spec text supports.
5. WHAT THE DRAFT SAYS ABOUT THE TWO NEW THROWAWAY TESTS (`H12LiveProbeTest` and the hang test and the worker-death test): are they specified well enough for the owner to approve? What would a test sheet need (properties, not counts)? Do not write the tests.
6. Does any step contradict an owner standing rule: never change Q12 without asking; nothing installed by the coordinator; the owner approves each gate; do not delete files without telling the owner; output naming hidden tests stays outside git (`~/ck-h12/live/`); no push without the owner's word?

OUTPUT: (A) a table of value checks (value, verdict, evidence) grouped by runbook section; (B) the list of missing or misordered requirements; (C) the list of UNSAFE or ambiguous commands with fixes; (D) answers to the UNKNOWN and D-items; (E) the exact corrections to the draft as old text and new text pairs, numbered; (F) one line: 'draft is usable after the listed corrections' or 'draft needs a rewrite of: <sections>'.

## 2. The agent's final report (verbatim)

I fact-checked `/home/vboxuser/ck-h12/RUNBOOK_DRAFT.md` read-only, using 41 tool calls. I edited nothing, ran no suite, ran no Gradle and used no sudo.

Most values in the draft are correct. Four findings change the order or content of steps, not only their wording:
1. Hidden-test output is still in `out/app` when sections 6 and 7 run `ck_run.sh`.
2. The V-6 run deletes the V-5 evidence.
3. The workspace folder the L2 and Run B `cp` lines copy into does not exist.
4. The `.pre-h12` backup can be overwritten, and the owner never checks the candidate's hash just before the install.

The rollback line R-2 `git show HEAD:` is also unsafe after the gate commit.

## (A) Value checks, grouped by runbook section

**Section 0 and the live state (re-read 2026-12-25)**

| Value | Verdict | Evidence |
|---|---|---|
| Candidate is 330 lines, sha256 `ba81e339…` | TRUE | `wc -l`; `sha256sum` gives `ba81e339bde23a90…cfa19b` |
| Candidate = installed file (34 lines) + blank line 35 + listener lines 36–330 | TRUE | `cmp <(head -34 C) I` gives `head-same`; line 35 is 1 byte; `cmp <(sed -n 36,330p C) L` gives `tail-same` |
| Listener is 295 lines, sha256 `9ce305fd…` | TRUE | `wc -l`; `sha256sum` |
| Installed file is `root:root 644`, sha256 `2f785639…` | TRUE | `stat`; `sha256sum` |
| Installed file = `~/toolchain` copy = `drafts/base-…` (34 lines) | TRUE | all three hashes are `2f785639…`; `cmp` gives `repo-same` |
| `/usr/local/bin/ck-run-gradle` = repository copy, `root:root 755` | TRUE | `cmp` gives `wrap-same`; `stat` |
| Contents of `/opt/ck-testjvm/backup/` (4 files, no `.pre-h12`) | TRUE | `ls`/`stat`: all root-owned; the plain `redirect-build.init.gradle` is `63bfbdfc…` (pre-O3) |
| (missing from the draft) `redirect-build.init.gradle.2026-12-17` in the backup folder | — | It is `2603275c…`, also NOT the current O3 file (decision 49: the copy from before the comment edit). It must never be restored either. |
| 2659M free, 53 percent used | TRUE | `df -m` Avail 2659; `df -h` shows `2.6G` (the draft's P-7 should say the owner sees `2.6G`) |
| 0 ckrunner processes; `~/ck-h12/live/` absent; HEAD `6a531e3` | TRUE | `pgrep`; `ls`; `git log` |
| "two modified tracked files" | FALSE (STALE) | `git status --short` now shows three: also `sep/docs/h12/advisor/ADVISOR_MUTATION_LEVELS_2026-12-25.md` |
| Plan is 446 lines and equals `~/H12_O2_PLAN.md`; spec 207 lines; PHASE_C 438 lines | TRUE | `wc`; `cmp` |
| Handoff section 17 is at lines 694–701 | TRUE | `grep '^## 17'` gives 694 |
| Spec line 190 quotes in the draft's line 10 | TRUE | spec line 190 |

**Section 1 (gates)**

| Value | Verdict | Evidence |
|---|---|---|
| Plan line 295 quote (G1); spec line 141 review order; REVIEW line 805 "gate G3 reading guide" | TRUE | as cited |
| Spec line 54; REVIEW line 779 (G2, G3, G4 quotes); plan line 273 quote; risk 2 at line 83 | TRUE | as cited |
| G5 count 172 at FACTCHECK line 50 | TRUE as recorded | The mapping "w1 = `test_h12_listener_harness`" is UNSUPPORTED by commit `6442c6e`'s message; the suite files exist |
| G6 209 / 52; G7 92; G8 126 | TRUE as recorded | FACTCHECK lines 48–50 |
| G8 "37 of 37 killed", run #1 at `53f886e` | TRUE | REVIEW line 789: "All 37 mutants killed" |
| G8 `62fbdf7`, run not observed | TRUE | REVIEW lines 797 and 805 |
| G9 ruling quote | TRUE | REVIEW line 795 |
| G9 OD7.3 "Unclear counts as survived" (line 135); bar (line 74) | TRUE | as cited |
| G10 `O3_SPEC.md` lines 94, 200, 241 quotes; spec line 143 | TRUE | as cited |
| G11 spec lines 143 and 202 | TRUE | as cited |
| G12 spec lines 57 and 190; FACTCHECK line 89; REVIEW lines 801 and 805 | TRUE | as cited |
| G13 plan line 274 | TRUE | as cited |
| Gate labels G1–G13 | — | They clash with the plan's own gate names (Phase 3 = G3, Phase 4 = G4, Phase 5 = G5; "H12 done: G0 to G5 passed", plan lines 295–325). Rename them (for example LG-1 …). |

**Section 2 (preflight)**

| Value | Verdict | Evidence |
|---|---|---|
| P-1 (PHASE_C line 19; plan line 300); P-2 (plan line 298); P-3 (PHASE_C line 23) | TRUE | as cited |
| P-5 java `root:root 755` | TRUE | `stat` |
| P-7 quotes (spec line 145; PHASE_C line 236; plan line 299) | TRUE | as cited |
| P-7 "each of the three live runs" | FALSE | There are seven builds: V-5g, V-6, L2-3, O-A1, O-B1 and the two R-6 runs |
| P-8 plan line 312 | TRUE | as cited |

**Section 3 (backup)**

| Value | Verdict | Evidence |
|---|---|---|
| Plan lines 302 and 228; spec line 56 target name | TRUE | as cited |
| B-3 `cp -p` as root keeps `root:root 644` | TRUE | standard `cp -p` behaviour |

**Section 4 (install)**

| Value | Verdict | Evidence |
|---|---|---|
| I-1 (plan line 304 = PHASE_C line 302 form); I-2 (plan line 305) | TRUE | as cited |
| "PHASE_C_INSTALL.md line 307: the init file changes first; section 5 probes it" | FALSE | Line 307 says "The three repository files change in the working tree only; they are committed at the commit gate." The no-`ck_run.sh` rule is line 321. |

**Section 5 (V steps)**

| Value | Verdict | Evidence |
|---|---|---|
| V-1 and V-2 (plan lines 306–307); `O3_SPEC.md` line 96 "D12 (b) rests on this list"; spec line 7; decision 51 | TRUE | as cited |
| Decision 43 quote at `H11_DECISIONS.md` line 109 | TRUE | exact |
| "Decision 49's run (`phaseC/probe3.*`) gave the same" | PARTLY | Decision 49 states no result. The results are at handoff line 638 and in `~/ck-o3-iso/phaseC/probe3.counts` (517 / 517 / 6 / 0). |
| `factcheck2-evidence.txt` lines 1–5 | TRUE | No path is given; it is `~/toolchain/sep/docs/o3/records-2026-12-17/factcheck2-evidence.txt` |
| "exact command list … not recorded in any one file" | PARTLY | `probe3.log` ends `exit=1  log=…/build-o3-full.log  xml=…/results/o3-full`, so the run went through `sb_build.sh` on o3-full. `count.py` writes the `.tests` file itself (`exp/count.py` lines 2 and 10); `probe3.tests` is 11 s newer than the log. |
| V-5a (PHASE_C lines 78, 321); V-5b (lines 80, 324–327); `747ed8f` exists; `ck-run/` holds only `h12-base` | TRUE | as cited |
| V-5c lines 114–119 and the `>/dev/null` on line 117 | TRUE | as cited |
| ReachProbeTest hash "BEFORE the fix … a different current hash is expected" | FALSE | `sha256sum ~/ck-o3-iso/phaseC/ReachProbeTest.kt` gives `d4983209…66a6`, equal to line 111. The file contains `error: 13` (the fix) and has 26 `@Test` methods. |
| V-5d (line 125); V-5e (lines 128, 131); V-5f (line 132) | TRUE | as cited |
| V-5g `exit=1  log=…  xml=…` | TRUE | `sb_build.sh` line 27 |
| V-5g `refused: worker temp folder is not empty`, exit 3 | TRUE | `ck-run-gradle` line 58 |
| "takes tens of minutes" | FALSE / UNSUPPORTED | Full-suite builds in `phaseC/*.log` took 4 min 19 s to 8 min 1 s (`restricted.log`, `control.log`, `e4-*`, `e9b.log`, `trace.log`). The OD9 baseline took 3 min 28 s (`od9-baseline/README.md` line 8). |
| V-5h "`.tests` creation not shown" | FALSE | `count.py` creates it from `out/app/test-results/testDebugUnitTest/TEST-*.xml` |
| V-5i spec line 32 | TRUE | as cited |
| U-4 | RESOLVED | The JSON IS copied (see D) |
| V-5j: `--reap` prints nothing | TRUE | wrapper lines 7–11 |
| V-5k (lines 154–157, 286–291, 433–436) | TRUE | as cited |
| V-6 PHASE_C line 390 quote | TRUE | as cited |
| 491 = 517 − 26 | TRUE, verified | `grep -c '^com.example.agent.ReachProbeTest::' probe3.tests` gives 26; `diff <(grep -v '^com\.example\.agent\.' probe3.tests) e10.tests` gives no output; `e10.counts` is 491 / 491 / 6 / 0 |
| V-7 plan line 312 quote | TRUE | as cited |

**Section 6 (L2)**

| Value | Verdict | Evidence |
|---|---|---|
| Spec line 56 and R24 (line 185) quotes; plan line 231 quote | TRUE | as cited |
| `CK_B "/out/app/test-results"` in `CK_NEVER_S` | TRUE | `/opt/ck-testjvm/src/ck_grants.h` line 74 |
| "The plan itself says this 'was never tested' (H12_SPEC.md line 11)" | PARTLY | It is the SPEC that says "this was never tested" |
| No `H12LiveProbeTest` or hang test file exists | TRUE | grep outside `.md` files found none |
| Placement folder `com/example/agent` | TRUE as the allowed root, but the folder is MISSING | It is exactly `new_file_roots` of `ck-test` in `roles.json`; `ls` gives "No such file or directory" |
| Class-name rule `[A-Za-z0-9]{1,80}` | TRUE | `ck_run.py` line 52 |
| 1800 s limit | TRUE | `ck_run.py` line 38 (6000 s with `CK_SANDBOX`) |
| Handoff line 209 quote | TRUE | as cited |
| `sep/runs/` is gitignored | TRUE | `.gitignore` line 20 |
| `copy_count`/`copy_rejected` marked OPEN | TRUE | `ck_run.py` line 120; written at line 153 |

**Section 7 (OD9 runs)**

| Value | Verdict | Evidence |
|---|---|---|
| Sentences | TRUE | `ck_run.py` lines 469–472 (`1200//60` = 20); spec line 107 |
| Truth table rows 3, 4, 5 at lines 115–117 | TRUE | as cited |
| `task_stop` is in `record.json` | TRUE | `ck_run.py` line 922 |
| RUNNER REFUSED exits 3 | TRUE | `ck_run.py` lines 102–103 |
| Baseline XML `tests="1" skipped="1" failures="0"`; "finished with non-zero exit value 3"; `ExitProbeTest` calls `System.exit(3)`, package `com.example.agent` | TRUE | `od9-baseline/` files |
| Spec lines 28, 29, 93, 94, 105, 128, 145 | TRUE | as cited |

**Sections 8 to 10**

| Value | Verdict | Evidence |
|---|---|---|
| R21 quote (line 182); plan rollback lines 308–311; PHASE_C 5c line 174 and 5e lines 243–253; spec lines 143, 164, 184 | TRUE | as cited |
| "handoff section 7: 'never `git checkout` a root-owned file'" | UNSUPPORTED | Not in section 7 (lines 204–258). The only hit is line 613, the ckedit rollback text: "roll back with `sudo install …`, never `git checkout`". |
| R-10 `/opt/ck-sandbox/` contents | TRUE | `ls` |
| R-10 `sep/sandbox/init.gradle` has no listener text | TRUE | `grep -c` gives 0 |
| F-1 `O3_SPEC.md` line 239 quote and decision 51 quote | TRUE | as cited |
| "Row 12 leave as is" | CANNOT CHECK | not found by grep in `sep/docs`, the handoff or REVIEW |
| F-2 handoff line 440 | TRUE | as cited |
| Last decision is 52 | TRUE | as cited |
| Memory file exists | TRUE | `ls` |
| F-4 plan line 321 quotes (51, 22, 46, 229, 13/13, 8/8, 23/24, 21/21, 1.8 GB) | TRUE | as cited |
| F-5 plan line 329 and spec line 57 | TRUE | as cited |
| Commits `b3a0434`, `b531777`, `53f886e`, `62fbdf7`, `6a531e3` exist; `b531777` is on `main` and both CI branches, not on `origin/main` | TRUE | `git log`; `git branch --contains` |
| D-3 (PHASE_C line 22); D-5 (line 314); D-6 (FACTCHECK line 80); D-7 (spec line 76, plan line 349); D-12 (plan line 293) | TRUE | as cited |

## (B) Missing, misordered or weakened requirements

1. **Misordered (safety).** V-5a forbids `ck_run.sh` "until V-5k", but V-5k does not empty `out/app`. The `out/app` cleanup sits in A-2, after sections 6 and 7 have already run `ck_run.sh` three times.
   - PHASE_C line 321: "run no `ck_run.sh` command until the cleanup at the end".
   - PHASE_C line 78: hidden-test output in the shared `out/app` "which unrestricted ck-test code could read".
   - The cleanup (copy evidence first, then the `find -delete` lines and the `rm -rf`) must sit at the end of section 5, before L2.
2. **Misordered (evidence).** `copy_results` deletes `results/o3-full` before each copy (`handoff.py` lines 50–51). `ck-run-gradle` line 46 deletes `out/app/test-results` before each test run. `count.py` reads the shared `out/app`. So V-5h, V-5i and a copy of `results/o3-full` into `~/ck-h12/live/` must all happen before V-6. The same applies after V-6, before the cleanup.
3. **Missing (decision 43's own check).** "the non-probe tests match the control". It needs `count.py` into `~/ck-h12/live/`, `diff` against `~/ck-o3-iso/phaseC/probe3.tests` (V-5) and `e10.tests` (V-6), and the message count of PHASE_C line 275 (expect 0).
4. **Weakened (item 6, spec line 190).** "a verified rollback" is a landing gate before closure, and R23 asks for "a real build after the rollback". The draft's A-3 makes the drill optional ("the owner decides whether to do the drill"). The re-install after a drill is also missing: sections 3–5 again without B-1. That re-install is another J18-list change, so the probe is rerun and Q12 stays reopened. Only the owner may waive the drill.
5. **Missing: a stop path for a half-installed state.** If V-1 to V-5 fail, nothing says "rollback R-1 to R-5 on the owner's word". There is also no rule that no agent role runs `ck_run.sh` between I-1 and the A-4 decision (spec line 190: "before … the listener is used generally").
6. **Misplaced (G5–G7).** Landing-gate items (1)–(4) need suite results on the landing tree BEFORE the install. The draft points to plan Phase 5 step 0, which comes AFTER the live runs and before the archive (plan line 321).
7. **Missing (R10).** Item 1 cites R10, which asks for "real-Gradle tests that throwing getters, serializer failures, callback failures and adverse write conditions leave test outcomes unchanged". G5 names only the harness (fake objects, OD7.1). The real-Gradle evidence for R10 must be named, or its absence stated.
8. **Missing citation (G8).** The merged-tree real-Gradle and `h10real` result is recorded: REVIEW line 759 ("h10real: control all PASS, with the listener R PASS with the one recorded departure …"; REVIEW line 793 says it runs in `ci/merged-h12`). It is not cited. H-2 / R4 / R25 (spec section 7 step 3; rows at lines 79 and 186) are not in any gate row.
9. **Missing from plan Phase 5 (line 321).** "Rerun the net and the affected live checks after any edit"; "Docs (`sep/docs/h12/` with README; DESIGN and OPEN marked stale)"; "the old `/tmp` leftovers of 2026-12-14 are not touched without the owner's word".
10. **Missing (section 13 item 9).** The pre-existing wrapper `rm -rf` of `out/app/test-results` without a real-folder check (owner's decision). It belongs in G12 as an owner decision, not a blocker.
11. **Missing context for F-1.** Q12 / row 12 was answered on the E12 full-suite TRACE (`O3_SPEC.md` line 239). The OD9 scope says "no E12 trace" (spec lines 76 and 145). The owner should be told that the re-answer rests on the probe and E10 only.
12. **Gate order.** Apart from item 6 above, the draft matches spec line 190: items (1)–(4) and R22 before the install; (5) and (6) after, with the rollback ready. The one stop point bundles G1–G13 into one approval. The owner rule "the owner approves each gate" needs an explicit owner word at each boundary: before section 3, before section 6, before section 7, before section 9, before the F-2 commit and before any push. V-8 and A-4 already partly do this.
13. **G10 order.** The spec sets no order for the three `O3_SPEC.md` amendments. Putting them before the install is the draft's own proposal and must be labelled so; it is not a requirement. The draft does label it this way.

## (C) Unsafe or ambiguous commands, with fixes

1. **B-1 `sudo cp -p … .pre-h12` — UNSAFE if ever run twice.** After I-1 it would replace the O3 backup with the listener file. B-4 notices only afterwards.
   - Fix: before it, `[OWNER]` `ls -l /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12`. Expect `No such file or directory`; Stop if it exists.
   - Add the sentence "B-1 is never run again after I-1, including on a re-install after the drill".
   - Recovery copies exist if needed: `git show f6b6279:redirect-build.init.gradle` and `~/ck-h12/drafts/base-redirect-build.init.gradle`, both `2f785639…`.
2. **I-1 — ambiguous (a time gap between check and use).** P-6's hash check is coordinator-only. The candidate is user-writable, and V-3 compares against the same writable file.
   - Fix: `[OWNER]` `sha256sum ~/ck-h12/drafts/redirect-build.init.gradle` right before I-1. Expect `ba81e339…`, or the hash the owner approved at G2.
   - After I-1: `[OWNER]` `sha256sum /media/temp_storage/strongbox-build/redirect-build.init.gradle`, with the same Expect.
3. **R-2 "before the gate commit" `git -C ~/toolchain show HEAD:… >` — UNSAFE after the gate commit** (it restores the listener). The draft's two-case split relies on the owner knowing which case applies.
   - Fix: one line valid in both cases, still "from git" as spec line 56 asks: `git -C ~/toolchain show f6b6279:redirect-build.init.gradle > ~/toolchain/redirect-build.init.gradle`.
   - Why it works: `f6b6279` is the last commit that touched the file (`git log -- redirect-build.init.gradle`), and its blob is `2f785639…` (`git show HEAD:` and `origin/main:` both hash to it).
   - Follow it with `sha256sum ~/toolchain/redirect-build.init.gradle`, expecting `2f785639…`.
   - The draft's `cp` from `.pre-h12` is correct in content, but it is not "from git" and no source has it.
4. **Section 6 and 7 `sg ckbuild -c "…ck_run.sh…"` lines — UNSAFE in their current position** (B1). They become safe once the cleanup is moved.
5. **L2-2 `cp …/H12LiveProbeTest.kt ~/agent-ws/ck-test/app/src/test/java/com/example/agent/…`, and the Run B `cp` — they will fail:** the folder does not exist.
   - Fix: `[OWNER]` `mkdir ~/agent-ws/ck-test/app/src/test/java/com/example/agent` before the first one.
   - Add `rmdir ~/agent-ws/ck-test/app/src/test/java/com/example/agent` after the last removal, and tell the owner.
   - Also state that no `ck-test` agent session runs while a throwaway file is in the workspace.
6. **A-2 — ambiguous and destructive.**
   - "Run `cd /tmp` first" comes after the commands it is meant to precede. Make `cd /tmp` its own first line.
   - The `rm -rf …/results/o3-full …` deletes the evidence. Put a `cp -r /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/results-<run>` before it, and tell the owner.
7. **Tags.** V-5c, V-5e, V-5j, V-5k, A-2 and O-C1 contain `sudo` but are tagged `[OWNER]`. Change them to `[OWNER, root]`.
8. **V-5c `sudo -u ckrunner sh -c "mkdir -p … && echo canary > …"` — ambiguous** under the one-command rule. Split it:
   - `sudo -u ckrunner mkdir -p /media/temp_storage/strongbox-build/out/app/reports`
   - `sudo -u ckrunner sh -c "echo canary > /media/temp_storage/strongbox-build/out/app/reports/ck-reach-canary"`
9. **V-5g and V-6 `… < /dev/null | tee …` — ambiguous, not unsafe.** `tee` hides the exit status, so the Stop must be read from the printed `exit=` line, never from `$?`. Say so in the step. Also list the normal `rm: cannot remove '…/tmp/worker/resource-loader…': Permission denied` lines (they appear in `probe3.log`) as not a Stop.
10. **V-5b `git … archive 747ed8f | tar -x …` — acceptable.** This is the source form; a failed archive is caught by V-5e (the "MISSING" lines for `build.gradle.kts` and `SecureVaultRepository.kt`).
11. **R-4 and R-5 have no Stop line.** Add "Stop: anything else; do not run any build".
12. **R-6 and R-8 have no commands — ambiguous.**
    - "a `ck_run.sh` report for a failing test" needs a named, approved, owner-placed failing test (or H12LiveProbeTest again), with place, run and remove lines.
    - The NoNewPrivs check needs the PHASE_C line 173 `until W=$(pgrep -u ckrunner -f GradleWorkerMain | head -1) …` in a second terminal.
13. **O-C1 "as L2-5 with the file's name" — ambiguous.** Give the two explicit `rm` lines (`…/H12HangProbeTest.kt` and `…/ExitProbeTest.kt`).
14. **P-8 `mkdir ~/ck-h12/live` — the mode is unspecified.** Suggest `mkdir -m 700 ~/ck-h12/live` (the owner decides; U-16).
15. **V-5h has no command.** Add:
    - `python3 -I ~/ck-o3-iso/phaseC/exp/count.py ~/ck-h12/live/probe-h12.tests` (output names hidden tests and stays in `live/`). Expect `discovered 517 executed 517 failed 6 skipped 0`.
    - `diff ~/ck-o3-iso/phaseC/probe3.tests ~/ck-h12/live/probe-h12.tests`. Expect no output.
    - `grep -c 'message=' /media/temp_storage/strongbox-build/out/app/test-results/testDebugUnitTest/TEST-com.example.agent.ReachProbeTest.xml`. Expect `0`.
    - All three run before V-6.
16. **Everything else is correct and safe:** P-1 to P-5, P-7, B-2 to B-4, I-1 (target), I-2, V-1 to V-4, V-5d, V-5e, V-5f, V-5j, V-5k, R-1, R-3. Their sudo targets are exact, and none restores from the pre-O3 or the `.2026-12-17` file.

## (D) Answers to the UNKNOWN (U-*) and deviation (D-*) items

- **U-1:** truly unknown; no test text exists.
- **U-2 (R22):** cannot go through the wrapper (line 62 always adds `--no-configuration-cache`).
  - It cannot go through `sb_build.sh` either: line 21 calls the wrapper, and `ck_run.py` line 297 calls `sb_build.sh`.
  - What remains is a direct owner `./gradlew -I <candidate> …` run in a throwaway tree. Handoff line 213 shows the owner-run pattern; spec R22 says "as the owner in a throwaway tree outside the wrapper".
  - Recorded obstacle (REVIEW line 779): the O3 redirect sends the build folder to `strongbox-build/out`, where the owner cannot write.
  - The observable for "O3 not skipped" with the cache requested is in no source. A candidate observable: a Test task run with `--configuration-cache` where the J18 `doFirst` does not throw and the worker shows the launcher (for example `NoNewPrivs: 1`, or `java.io.tmpdir` equal to `tmp/worker`), plus a negative control with the `return` moved inside O3's block. The owner rules.
- **U-3:** mostly resolved.
  - Path: `sb_build.sh` on `ck-run/o3-full` (`probe3.log` last line).
  - Counts: `count.py <file>` writes the listing from the live `out/app` XML.
  - 491 = 517 − 26 is verified by diff.
  - The current ReachProbeTest sha256 is `d4983209…` (the fixed file).
- **U-4:** resolved; the JSON IS copied. `handoff.py` line 112 passes only `newer_than`, and `copy_results` line 69 uses `newer_than` when `json_newer_than is None`. So a plain, fresh file of at most 8 MiB is copied, and a refusal prints `handoff: rejected N result file(s)`.
- **U-5:** no command-line renderer exists. The renderer is `ck_run.filter_results(resdir, ws, guard, ref, prod_names, rule, paths, stop, expected_task)` (line 648; production passes `expected_task=SF_TASK`, line 907). The precedent driver is `sep/docs/h12/experiments/c-narrowing/drive.py`, which imports the branch `ck_run`. A new owner-approved script is needed.
- **U-5b, U-6:** truly unknown; no files exist.
- **U-7:** partly resolved.
  - (d) `out/app/test-results/testDebugUnitTest/binary/` holds `output-events.bin` and `results-generic.bin` (from the 20 Dec run). These are the likely "existing file" during a run; that they exist DURING the run is an inference from how Gradle works. The draft's "only XML of an earlier class" is UNSUPPORTED.
  - (e) `runner_clear` reaps before and after the build; only a process that survives the reap causes `RUNNER REFUSED` (exit 3). A child of the worker inherits Landlock, so it can be tried.
  - The error text is EACCES ("Permission denied"; ReachProbeTest accepts `error=13` or `error: 13`) [inferred].
- **U-8:** partly resolved. The OD9 row (spec line 76) says "disk at least 1.5 GB free first" for the whole OD9 scope, which supports applying the floor to every live run.
- **U-9:** truly unknown (spec risk 4).
- **U-10:** the spec sets no order; G10's order is the draft's proposal.
- **U-11:** unknown; the run has not been observed (REVIEW line 797).
- **U-12 (my reading):** separate runs satisfy item 5.
  - OD9 (line 145) defines "TWO live runs under the launcher". A timeout or a worker death ends the task, so neither can sit inside a 491-count run.
  - R21 makes the 491 run "that run" for the representative Android/O3 part.
  - Runs A and B are ck-test Android runs under O3.
  - The draft's reading is the supported one; the owner confirms.
- **U-13:** partly resolved. Full-suite builds took 4 min 19 s to 8 min 1 s (`phaseC/*.log`), well under the new 1200 s default. Add a Stop on skipped > 0 in V-5h and V-6.
- **U-16, U-22:** truly unknown.
- **U-18:** true; spec line 141 refers to the 183-line branch file (spec line 23).
- **U-19 (my reading):** "both directions" means after the install and after the rollback; each is an init-script change on the J18 list. The R23 text does not require the J18 throw path. Decision 43 notes it was last exercised before the MockK and `JAVA_TOOL_OPTIONS` lines; the owner may add it.
- **U-21:** the code writes `copy_count` and `copy_rejected` today (line 153); the names are OPEN (line 120).
- **U-23:** for a timeout the spec gives one skipped test and no failure (spec lines 28 and 41: `TESTS: run 1, failed 0, skipped 1`).
- **G11 (a):** the candidate uses only `tasks.withType(Test).configureEach` (lines 13 and 93). There is no `tasks.all`, `whenTaskAdded` or `getByName`. AGP and the app's build scripts were not checked.
- **G11 (b):** the O3 block sets no timeout (installed file lines 10–34). `~/CipherKey1/app/build.gradle.kts` (working tree, not `747ed8f`) contains no `timeout`. Gradle 9.3.1's own convention was not checked.
- **D-1:** TRUE; following line 190 is right.
- **D-2:** resolved. The JSON lives in `…/test-results/testDebugUnitTest` (spec line 25 says it goes "into the JUnit XML output folder"; `sb_build.sh` line 25 copies from there). `CK_NEVER_S` lists the parent, which covers the child. Test the subfolder; the parent is optional.
- **D-3, D-4, D-6, D-8, D-9, D-12:** TRUE as stated.
- **D-5:** resolved by `f6b6279` (C3).
- **D-7:** supported by line 76.
- **D-10:** harmless either way.
- **D-11:** this session's groups already include `ckbuild` (`id -Gn`); `sg` is harmless. The owner's terminal is not checked.

**The drafter's three self-doubts:**
1. The J18 procedure is assembled correctly in essence. It lacks the `count.py`, diff and message-count commands, and its cleanup is in the wrong order.
2. The tests are underspecified (see section 5 of this report).
3. On its own additions:
   - The `cp` rollback is correct in content, but a pinned commit is better.
   - G10 is the draft's own proposal.
   - "R22 cannot go through the wrapper" is TRUE (line 62), and it also cannot go through `sb_build.sh` or `ck_run`.
   - The draft's reading of item 5 is the supported one.

## (E) Corrections (old text → new text)

1. Old: "The probe test file's sha256 recorded at line 111 is `d49832097295c8ef4c9389451f93efd761ffc770a85d6be242e6831b972f66a6`, BEFORE the owner-approved fix of the `/bin/cat` case, so a different current hash is expected: the coordinator reads the file and says (U-3)."
   New: "Before the copy the owner runs `sha256sum ~/ck-o3-iso/phaseC/ReachProbeTest.kt`. Expect `d49832097295c8ef4c9389451f93efd761ffc770a85d6be242e6831b972f66a6` (line 111; the current file has this hash and contains the `/bin/cat` fix). Stop: any other hash."
2. Old: "The process takes tens of minutes (U-13: no duration is recorded for this run; the OD9 baseline of one test took 3 min 28 s)."
   New: "Recorded full-suite builds took 4 min 19 s to 8 min 1 s (`~/ck-o3-iso/phaseC/*.log`). Lines `rm: cannot remove '…/tmp/worker/resource-loader…': Permission denied` are normal (`probe3.log`). Read the result from the `exit=` line, not from `$?`."
3. Old (V-5h): "The coordinator counts the XML files itself from `/media/temp_storage/strongbox-build/results/o3-full` and writes the result to `~/ck-h12/live/`."
   New: the three commands of C15 (`count.py` into `~/ck-h12/live/probe-h12.tests`, `diff` against `probe3.tests`, `grep -c 'message='`), all run before V-6, plus `cp -r /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/results-probe`.
4. Old: "(`PHASE_C_INSTALL.md` line 307: the init file changes first; section 5 probes it)"
   New: "(`PHASE_C_INSTALL.md` line 321: run no `ck_run.sh` command until the cleanup at the end)"
5. Old: "(handoff section 7: \"never `git checkout` a root-owned file\"; this runbook restores the installed file only with `sudo install`)"
   New: "(owner rule; the handoff states it for the ckedit server rollback, line 613: \"roll back with `sudo install …`, never `git checkout`\"; this runbook restores the installed file only with `sudo install`)"
6. Old: the whole R-2 body, from "Plan line 310 uses" through the `cp /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12 ~/toolchain/redirect-build.init.gradle` block.
   New: "`git -C ~/toolchain show f6b6279:redirect-build.init.gradle > ~/toolchain/redirect-build.init.gradle` (f6b6279 is the last commit that changed the file; its blob is the O3 file, valid before and after the gate commit), then `sha256sum ~/toolchain/redirect-build.init.gradle`, Expect `2f785639…`."
7. Old: "with two modified tracked files (`sep/acceptance/mutation/h12_ci.py`, `sep/docs/REVIEW_AND_STATUS.md`)."
   New: "with modified tracked files (three on the later read: also `sep/docs/h12/advisor/ADVISOR_MUTATION_LEVELS_2026-12-25.md`); re-read at run time."
8. Old: "Decision 49's run (`phaseC/probe3.*`) gave the same, and `factcheck2-evidence.txt` lines 1 to 5 record"
   New: "The probe3 run of decision 49 gave the same (handoff line 638; `~/ck-o3-iso/phaseC/probe3.counts`), and `sep/docs/o3/records-2026-12-17/factcheck2-evidence.txt` lines 1 to 5 record"
9. Old: "Repeat the `df` before each of the three live runs."
   New: "Repeat the `df` before each of the seven builds (V-5g, V-6, L2-3, O-A1, O-B1, the two R-6 runs). With `-h` the owner sees `2.6G` (2659M) on 2026-12-25."
10. Retag as `[OWNER, root]`: V-5c, V-5e, V-5j, V-5k, A-2, O-C1.
11. Insert before B-1 the precheck of C1, and after B-1 the sentence "B-1 is never run again after I-1." Extend section 3's first sentence: "… Never restore from it, nor from `redirect-build.init.gradle.2026-12-17` (`2603275c…`, the copy from before decision 49)."
12. Insert before I-1 the owner `sha256sum` of the candidate, and after I-1 the `sha256sum` of the installed file (C2). Add to section 4: "On any Stop from I-1 to the end of section 5: no build; rollback R-1 to R-5 on the owner's word. No agent role runs `ck_run.sh` until the A-4 decision."
13. Move the A-2 commands to the end of section 5 (after V-7 and the evidence copies). Make `cd /tmp` the first line. Before the `rm -rf`, add `cp -r /media/temp_storage/strongbox-build/results/o3-full ~/ck-h12/live/results-e10`, and tell the owner what the `rm -rf` deletes. Old V-5a text "until the cleanup step V-5k is done" → "until the cleanup at the end of section 5 is done".
14. Old (A-3): "the owner decides whether to do the drill, and the decision is recorded."
    New: "Spec line 190 item 6 and R23 require it before closure; only the owner may waive it. After the drill, the install is repeated (sections 4 and 5, B-1 skipped): another init-script change, so the J18 probe is rerun and Q12 stays reopened."
    Old (A-4): "or rollback (section 9 and stop)" → "or rollback without re-install (section 9, stop, H12 not closed)".
15. Insert before L2-2: `mkdir ~/agent-ws/ck-test/app/src/test/java/com/example/agent` ("the folder does not exist on 2026-12-25; it is `new_file_roots` of `ck-test`"). Insert after the last removal in 7.3: `rmdir ~/agent-ws/ck-test/app/src/test/java/com/example/agent`. Add: "No `ck-test` agent session runs while a throwaway file is in the workspace."
16. Split the two `sh -c "mkdir -p … && echo …"` uses (V-5c) as in C8.
17. Old (V-5i): "whether `sb_build.sh`'s `handoff.py results` command passes the freshness argument for the JSON is not stated in what was read: U-4"
    New: "`sb_build.sh` line 25 → `handoff.py` line 112 → `copy_results` line 69 copies it with the same freshness bound as the XML; a refusal prints `handoff: rejected N result file(s)`."
18. Old (U-2): "so R22 cannot be run through it)" → "so R22 cannot be run through it, nor through `sb_build.sh` (line 21) or `ck_run.sh`; the recorded obstacle to a direct owner run is REVIEW line 779 (the build folder under `strongbox-build/out` is not writable by the owner))".
19. Old (G5): "Plan Phase 5 step 0 rerun (`H12_O2_PLAN.md` line 321): raw logs go to `~/ck-h12-box/rerun-logs/`."
    New: "A run of the suite on the landing tree BEFORE the install (G13 first); plan Phase 5 step 0 is a separate, later rerun (section 10, F-4). R10 also needs real-Gradle evidence: name it or state that it is missing."
20. G8: add "merged-tree real-Gradle and `h10real` (`ci/merged-h12`): REVIEW lines 759 and 793; H-2 / R4 / R25 sheet status".
21. G11: add the partial answers (a) and (b) from D.
22. F-3: add plan Phase 5's "Rerun the net and the affected live checks after any edit", "`sep/docs/h12/` with README; DESIGN and OPEN marked stale", and "the old `/tmp` leftovers of 2026-12-14 are not touched without the owner's word".
23. V-6: add `python3 -I ~/ck-o3-iso/phaseC/exp/count.py ~/ck-h12/live/e10-h12.tests` (Expect `discovered 491 executed 491 failed 6 skipped 0`) and `diff ~/ck-o3-iso/phaseC/e10.tests ~/ck-h12/live/e10-h12.tests` (Expect no output). Change its "U-3" arithmetic note to "verified: `e10.tests` equals `probe3.tests` without `com.example.agent.*`".
24. Old (section 6): "The plan itself says this \"was never tested\" in the O3 setting (`H12_SPEC.md` line 11)."
    New: "The spec says the plan's inference \"was never tested\" (`H12_SPEC.md` line 11)."
25. Old (U-7 bullet): "so during the test only earlier files such as XML of an earlier class can exist"
    New: "Gradle's binary results (`testDebugUnitTest/binary/output-events.bin`, `results-generic.bin`, seen from the 20 Dec run) are the likely existing files during a run [inferred]."
26. R-4 and R-5: add "Stop: anything else; no build." R-6 and R-8: add the exact commands (C12).
27. O-C1: replace "as L2-5, with the file's name" with the two explicit `rm` lines.
28. F-1: add "Row 12 was answered on the E12 trace; the OD9 scope excludes an E12 trace (spec lines 76 and 145); the owner is told the re-answer rests on the probe and E10 only." Mark "Owner on 2026-12-18: 'Row 12 leave as is.'" as unverified (not found in `sep/docs`, the handoff or REVIEW).
29. Rename gates G1–G13 to, for example, LG-1 to LG-13, so they do not clash with the plan's G0–G5.
30. Section 1 stop point: add an explicit owner approval at each later boundary (before sections 3, 6, 7 and 9, before F-2, before any push).

## Section 5: the three throwaway tests

They are not specified well enough for the owner to approve. No text exists, and R24 cases (d) and (e) have no target, mechanism or expected result. Each needs a test sheet stating properties, not counts:
- invented names only, package `com.example.agent`, a class name matching `[A-Za-z0-9]{1,80}`, no production code;
- for every attempt: the exact absolute target (the `testDebugUnitTest` folder, `ck-failures.json`, an XML file, a `binary/*.bin` file) and the operation (create, delete, rename, modify);
- each attempt must tell "refused" (EACCES) apart from "target missing", and a missing target is INVALID, not a pass (as ReachProbeTest does);
- what counts as a pass and how it is reported, without printing hidden-test names;
- for (e): how the surviving process is started (a worker child inherits Landlock), when it acts (after the root `afterSuite` and the `afterTask` second write), where it records its result, and whether `RUNNER REFUSED` (exit 3) is an accepted outcome. This needs an owner ruling;
- a cleanup after (e), because files a survivor leaves in `tmp/worker` make the next run refuse with exit 3;
- the plan's L2 cases (forged nested cause, plain failure, passing test, permission test, optional Robolectric), with the expected path for each in `failure_paths`;
- for the hang test: no timeout of any kind (no `@Test(timeout)`, no project timeout); a hang the Gradle timeout can end (a sleep loop, not a cause cycle unless chosen on purpose); expected elapsed time between 1200 s and 1800 s plus compile time; the expected `task_stop` and sentence; `pgrep -u ckrunner` gives 0 afterwards;
- for the worker-death test: reusing `ExitProbeTest` unchanged is fine (it exists and is invented), but the sheet states the expected TESTS line, `task_stop` `process_exit` and the sentence;
- each file's sha256 is recorded at approval, and the owner places and removes it.

## Section 6: owner standing rules

No step changes Q12: F-1 and R-11 leave it to the owner. Nothing is installed by the coordinator. Every push needs the owner's word. Four points need attention:
- **"The owner approves each gate":** it is only partly kept, because the single stop point bundles G1–G13 (E30).
- **Deletions:** A-2 deletes `results/o3-full` evidence, and F-3 housekeeping deletes `.oauth-token`, the symlink and `h12-base`. The owner must be told each time, with a copy made first (E13).
- **Hidden-test names:** `count.py` listings and logs must go to `~/ck-h12/live/` (E3, E23). The F-3 status entries must not name hidden tests beyond what git already holds. The throwaway files placed in the agent workspace do not name hidden tests.
- **Agent workspace:** placing files there is an owner action. Add the rule that no `ck-test` agent runs meanwhile (E15).

## (F) Verdict

The draft is usable after the listed corrections. Corrections B1/B2 (cleanup and evidence order), C1 (B-1 overwrite), C2 (candidate hash before I-1), C3 (R-2) and C5 (the missing workspace folder) change the order or content of steps. The draft must not be run as written.

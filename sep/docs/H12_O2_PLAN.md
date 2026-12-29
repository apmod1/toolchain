# PLAN: H12 with H10, the Q12 wording, A3/H3 with O2, and the ckedit server

## Status (approved only where marked as decided)

- **Approved or decided so far:** Q12 (2026-12-17); and, for the ckedit server on 2026-12-18, the test sheet, the protocol-version rule, the separate test file and mutation script, the K1 fix, the full fix list K-1, and keeping the writer's two extra cases (see the amendment notes below). **Everything else in this document is NOT approved**, and no other owner decision listed below has been answered. [UPDATE 2026-12-28: the last sentence is historical. Later decisions are marked in place below (H12: section 4.4; ckedit: section 5).]
- **[UPDATE 2026-12-21 (coordinator): the H12 decisions below are answered; this plan is a snapshot of the proposals, and for H12 the authority is `sep/docs/h12/H12_SPEC.md` (revision 5, APPROVED by the owner on 2026-12-21: "the spec is approved"; gate G0 closed) with its sections 8, 11, 12 and 13.]** OD1 and OD2 to OD9, OD11 and H-1 to H-3 now carry answers in the rows of section 4.4 (each marked "[ANSWERED ...]"); the recommendations in the right-hand column are the OLD ones and are not rewritten. The approval covers the spec as the basis for the sheets, not any sheet, code, merge, install or the H-2 expectation changes. Q12 reopens at the H12 install (unchanged). The text of section 4.3 (phases) and of the other sections is NOT updated to the later rulings (for example the fourth "TEST DID NOT FINISH" sentence, R11's whole-file `complete: false`, the second review's requirements R1 to R25 and the landing gate order are only in the spec). **The role Bash ceiling:** every "600 s" in this plan (S-gap 4, S-2, the Timeout line of 4.1) describes the state before 2026-12-21; on that day the owner had the ceiling raised for the roles to 2100000 ms (`BASH_MAX_TIMEOUT_MS` in `~/.claude/settings.json`; the three role briefs say 2100000; the owner reinstalled them and the coordinator verified); S-2 stays open for the sandbox path (runner limit 6000 s with `CK_SANDBOX=1`, not covered).
- **[UPDATE 2026-12-25 night (coordinator): H12 is ported into `main` and the merged-tree CI is green; the H10 round-3 mutants are 37 of 37 killed on the merged tree; the 305 H12 mutants are on `ci/mutation-h12` (`62fbdf7`, pushed 05:03 UTC, run not yet read); Phase 4 is being replaced by the draft landing runbook `sep/docs/h12/runbook/LANDING_RUNBOOK_DRAFT.md` (v6, NOT approved, nothing run). The authority stays `sep/docs/h12/H12_SPEC.md`. Stale sections below carry markers; the old text is kept.]** **This replaces my earlier H12 report and stands on its own.** Where it changes an earlier recommendation it says so. The main change: OD10, "sandbox, documentation note only", is replaced by section 3. **[UPDATE 2026-12-28 (coordinator): the H12 mutation run has been read and classified (bar not met; see the status doc); runbook v14 is committed (still a draft, not approved); two fixes to ck_run.py and the listener depth limit (approved L9) are on main; test sheet 6 for the mutation gaps is a draft; next are the sheet and its tests, mutant list v2 by the blind designer, the fixes to the mutation tool, a rerun of the merged-tree CI, one full run of all mutants, and the real-Gradle survivor run last. The "run not yet read" and "v6" statements earlier on this line and on lines 294 and 296 are historical.]** **[UPDATE 2026-12-28, later: every question of sheet 6 is answered (see the last section of the status doc), and the sheet is not yet rewritten; the candidate init file is stale (old listener).]** **[UPDATE 2026-12-28, end: sheet 6 is rewritten and APPROVED by the owner (`sep/docs/h12/sheets/SHEET_6_LIMITS.md`, commit `53d67f0`). No writer is launched yet; its box is prepared but not yet reviewed or approved. The approved sheet asks for listener code that does not exist yet (G19 placeholder node, G58/G60/G61 warn line, G59 no folder creation). The earlier statements on this line that sheet 6 is a draft or not yet rewritten are historical; "the last section of the status doc" there means "Session of 2026-12-28 (later)".]** **[UPDATE 2026-12-29: the sheet 6 suite (`sep/test_h12_limits.py`, 96 cases) and the listener changes it asks for are on `main`; nothing is installed; the candidate init file is still stale.]**
- **I created, edited and ran nothing.** No git command that changes state, no tests, no builds. I read only `~/toolchain`, the `~/ck*` folders and `~/SESSION_HANDOFF_AGENT_BUILDING.md`.
- **Not read** (outside my access): `/opt`, `/media`, `~/agent-ws`, `~/CipherKey1`, `~/.claude`, any token file. Section 7 turns these into checks for the coordinator or the owner.
- **Q12 is DECIDED (2026-12-17, added by the coordinator):** the owner chose Alternative A with an added sentence, approved row 12, and it is applied to the repo (`H11_DECISIONS.md` decision 51). The rest of this document stays unapproved. The rule still stands: Q12 is not changed without asking.
- **Owner caveat (2026-12-18): the owner will do Q12 housekeeping next session, to make sure this plan and `O3_SPEC.md` are in sync.** Until then the plan's Q12 drafts carry markers only; the drafted text was not rewritten. [UPDATE 2026-12-28: the housekeeping was done 2026-12-18 (decision 52).]
- **Q12 catch for track H:** installing the H12 listener changes the init script, a J18-list change, so **Q12 reopens at Phase 4** and the J18 live probe must be rerun. The same applies to the sandbox init file in track S: the owner added it to the J18 list by amendment on 2026-12-18 (`H11_DECISIONS.md` decision 52, `O3_SPEC.md` J18). [Housekeeping 2026-12-18: the phrase "closing it again is the owner's call" was deleted by the owner's ruling.]
- **Labels:** **[read]** = I read it in a file. **[run-by-others]** = from records or the coordinator, not re-run by me. **[inferred]** = my reasoning, not verified.
- **Amended 2026-12-17 and 2026-12-18 (ckedit; coordinator edits; advisor reviews are not saved as files, they exist only in the session transcript):** section 5 was changed in seven places after the owner said "I agree with your fixes, pending advisor review" (the advisor reviewed on 2026-12-18): the K2 design (no reservation for an empty result, restore size on failure), K2 as a black-box test, K1 as a review item with its two mutants marked expected survivors, the K6 test with a non-empty list, new tests first in a separate file, a fixed refusal message for K3, and the reproduced labels for K2, K5 and K6. Decided by the owner on 2026-12-18: the test sheet `~/ckedit-tests-2026-12-17/SHEET.md` is approved (with seven clarifications, made); the protocol version is echoed when it is a string; the new tests stay in a separate file with a separate mutation script `mutate_ck_edit_fixes.py`; K1 (bounded read, refusal `ckedit: file changed during the edit`); the writer's case `E3b_control_allowed_edit_works_with_plant_present` stays, on the owner's condition that its implementation is advisor-reviewed (reviewed 2026-12-18: sound, unchanged). Also decided on 2026-12-18: the whole fix list K-1 (see the K-1 note in section 5), including K7 and keeping the extra E4 case. **Progress 2026-12-18 (coordinator note, not an approval):** the code agent finished; its candidate server passes the new suite 30/30, the old suite 89/89 and the old mutation script 22/22 on a copy (evidence in `~/ckedit-tests-2026-12-17/fixed-candidate/`; the live server is unchanged and nothing is in git or installed). A blind mutant designer drafted 30 mutants but could not run its helper script (denied by the auto-mode check); the list is unverified, and the owner chooses how to continue. Still open: K8 (decided, not done), the verified mutant list and `mutate_ck_edit_fixes.py`, the owner's diff review, the root reinstall and the live hook check. The old `mutate_ck_edit.py` result (22/22 on the candidate) was rerun with its output saved on 2026-12-18 (`fixed-candidate/run-mutate-old-fixed.txt`). **[UPDATE 2026-12-28: the "still open" list in this bullet is done. The server, K8, both suites and `mutate_ck_edit_fixes.py` (26 of 30 mutants caught) are committed (`eced31c`, `efa3cb6`) and installed; the live hook check passed, most recently on Claude Code 2.1.358 (2026-12-25). Open: ckedit round 2 (K1 residual, K3, K4, K10, K11).]**
- **Amended 2026-12-17 (Q12 probe):** sections 2.2, 2.3, 3.2, 7 and 8 were updated from the coordinator's ad-hoc probe in `~/q12-probe-2026-12-17/` (not an E step). I read it with the owner's permission and ran nothing. Main change: the launched JVM itself reads `/proc/self/{cgroup,mountinfo,fd}`; the denials belong to descendants (jspawnhelper, a child JVM). So my earlier "`/proc/self/fd` fits is wrong" correction was itself wrong, and Alternative B is redrafted. New: under the launcher the JVM cannot see cgroup limits and sizes itself from host values (new S-gap 10, a watch item). Section 7 check 4 is answered for the minimal setting. Q12 stays a proposal; `O3_SPEC.md` is not edited. [Marked 2026-12-18: superseded, Q12 was decided on 2026-12-17 (see the Status block and decision 51); this sentence is left as written at the time.]

---

## 1. Order of work and shared root installs

| Track | What | Root installs | Live checks it triggers | Depends on |
|---|---|---|---|---|
| Q | Q12 wording (documents only) | none | none | owner answer only [decided 2026-12-17, see decision 51] |
| K | ckedit fixes | `sep/ck_edit_server.py`; the four agent files if the Python path changes | `LIVE_HOOK_CHECK.md`, all four roles. It is overdue anyway: last run on 2.1.346, now 2.1.351 [2026-12-28: DONE; last passed on 2.1.358] | independent |
| H | H12 ported onto main, made to work with H10, installed | `strongbox-build/redirect-build.init.gradle` | J18 probe rerun; H12 live checks L1 and L2 | owner decisions OD1 to OD11, H-1 to H-3 [2026-12-28: answered; ported, not installed] |
| S | O2 and A3/H3 | `ck-sandbox-run`; its sudoers line; `/opt/ck-sandbox/{init.gradle,handoff.py}`; root-owned read-only inputs; probably a second grant table and launcher home; removal of the old sudoers rule | everything in the "sandbox live checks" list (section 3) plus H12 L2 again | Track H done; disk fixed; the 600 s design chosen |

**Order:**
1. Q (any time).
2. K, together with the overdue live hook check. [2026-12-28: DONE.]
3. H.
4. S last, so the `/opt/ck-sandbox` copies of the listener and `handoff.py` are taken once, from final files.
5. Then repeat H12 L2 and the H10 real-path check through the sandbox (owner rule: repeat live checks affected by a change).

**Shared files:**
- The H12 listener block goes into two root-owned init files: now into `redirect-build.init.gradle`, later into the sandbox init file.
- `handoff.py` exists twice: the repo copy, and `/opt/ck-sandbox/handoff.py`.
- A test should assert that the copies match, or that they differ only in listed lines.

---

## 2. Topic 1: Q12 (proposal only) [marked 2026-12-18: decided 2026-12-17, see decision 51; the text below is the proposal as drafted, and `O3_SPEC.md` is the authority]

### 2.1 Where Q12 was written before 2026-12-17 [read] (history: these are the OLD lines; the current text is in `O3_SPEC.md`, rows and lines as amended by decisions 51 and 52)

`sep/docs/O3_SPEC.md`:
- line 8, the status block: "Open question that stays open: Q12 ...";
- line 26 and line 45, history notes;
- J15, line 93, last sentence: "Whether the JVM tolerates the denied opens ... is NOT known: E3 and E8 test it, Q12 stays open";
- the section 6 header (line 224), "Q12 stays open";
- row 12: "OPEN ... Known [R]: own `/proc/<pid>/{stat,maps}` and `/proc/self/{cgroup,mountinfo,fd}` fit ... Unknown: whether the JVM survives the denials".

Also `sep/docs/H11_DECISIONS.md` decision 45 ("not yet recorded as closed"), and the 2026-12-17 "Open" paragraph of `REVIEW_AND_STATUS.md`.

### 2.2 Evidence

All three trace reports are in `~/ck-o3-iso/phaseC/`, read with grep. The raw traces were deleted, as the procedure required.

| Trace | `/proc` results relevant to Q12 [read] |
|---|---|
| `trace-report.txt`, before activation and before the MockK agent line (decision 35; 517 run, 18 failed) | `/proc/self/cgroup` ok 2, **EACCES 2**; `/proc/self/fd` **EACCES 4**; `coredump_filter` EACCES 8; `/proc/N/stat` EACCES 4, ok 1; `/proc/N/cmdline` EACCES 2; MockK attach files under `/proc/N/cwd` and `/proc/N/root/tmp` EACCES; `/proc/net/if_inet6` ok 1, EACCES 1; mountinfo ok 2. jspawnhelper started 4 times, real `java` 4 times |
| `e12-report.txt`, after activation | cgroup ok 2; fd EACCES 1; coredump_filter EACCES 4; `/proc/N/stat` EACCES 1, ok 1; maps ok; mountinfo ok 2; if_inet6 ok |
| `e12b-report.txt`, after the init-script fix; the trace that counts (decision 41: 491 run, only the six hygiene failures) | the same as e12: **cgroup ok 2, no cgroup denial**; fd EACCES 1; coredump_filter EACCES 4; `/proc/N/stat` EACCES 1; `/sys/fs/cgroup/.../{cpu.max,memory.max}` EACCES. jspawnhelper started 1 time, real `java` 2 times |
| `~/q12-probe-2026-12-17/out/trace.txt`. The coordinator's ad-hoc probe of 2026-12-17: the installed launcher (sha256 `d1db353a...`) run directly as the owner's user on a tiny Java program; no Gradle, no app code; `strace -f -e trace=%file,%process`; not an E step [read; run-by-others] | **Launched JVM** (pid 1538315, main thread 1538316): `/proc/self/cgroup` ok, `/proc/self/mountinfo` ok, `/proc/self/fd` listed ok, `/proc/<own pid>/stat` ok. Denied: `coredump_filter` (read-write) 2, `/proc/<child pid>/stat` 1, cgroup `memory.max`/`cpu.max` at every level. **jspawnhelper** (pid 1538333, before it execs the child `java`): `/proc/self/fd` EACCES 1. **Child JVM** (same pid after exec, thread 1538459): `/proc/self/cgroup` EACCES, `coredump_filter` EACCES 2; it never opened mountinfo. Child exit 0, program exit 0 |

**Corrections to the current wording** [read]:
- **Withdrawn 2026-12-17:** my earlier correction ("`/proc/self/fd` fits" is wrong under restriction) was itself wrong. The probe shows the launched JVM lists its own `/proc/self/fd` and reads `/proc/self/{cgroup,mountinfo}`. The `/proc/self/fd` denial seen in every restricted trace was a descendant's (jspawnhelper) [read: probe trace]. The current clause "own ... `/proc/self/{cgroup,mountinfo,fd}` fit" is right for the launched JVM. What it lacks is that descendants are denied their own `/proc/self/*`. In e12b the worker never listed its own fd, so "fits" for fd rests on the 2026-12-14 recording and the probe.
- The review doc's "cgroup once" is imprecise. One distinct cgroup denial (2 opens) appears in the pre-activation trace only. Both post-activation traces show cgroup always ok.

**Attribution** [inferred from counts in the full-suite traces; confirmed per process only in the minimal probe of 2026-12-17 (row above), not in a Gradle run]:
- The number of `/proc/self/fd` denials equals the number of jspawnhelper starts in two independent traces (4 and 4; 1 and 1).
- J15 says descendants get no grant to their own `/proc/<pid>`. So a child, probably jspawnhelper, listing its own fds fits that rule. The probe shows exactly this: jspawnhelper's `/proc/self/fd` open is denied and the exec still proceeds (child exit 0).
- The pre-activation cgroup denials disappear together with the extra child JVMs (4 real java became 2) once the MockK agent loads at start. That fits a dynamic-attach child reading its own `/proc/self/cgroup`. The probe shows a child JVM denied its own `/proc/self/cgroup` (and `coredump_filter`) and still exiting 0. That the 5d child was the attach JVM is still inferred.

**One clause the current text lacks** [read, decision 33]:
- Before the agent line, MockK's dynamic attach failed: the attach files under `/proc/<pid>/cwd` and `/proc/<pid>/root/tmp` were denied, and five tests failed.
- So the grant did NOT satisfy the JVM's Attach API.
- It was resolved without widening any grant, by loading the agent at start (the `-javaagent` line, approved in decision 47).

**Tolerance is the strongest evidence** [run-by-others]: e12b had these denials and ran 491 tests with outcomes equal to the control, except the six hygiene tests. Child-JVM evidence comes from 5d and from the untraced probe3 run (26/26).

**Not proven:**
- calls outside `trace-java`'s syscall list (no `stat`, no `ioctl`; decision 46);
- **Now shown (probe, minimal setting): the denied cgroup reads DO change JVM ergonomics when a limit exists.**
  - Under `MemoryMax=2G` and `CPUQuota=100%`, plain java saw 1 CPU, 494 MB max heap and the serial GC; the launched java saw 2 CPUs, 1858 MB and G1. Its container log says "container memory limit failed ... using host value".
  - Under `MemoryMax=5G`: plain 1280 MB, launched 1858 MB.
  - On the current runner path the runner's code imposes no cgroup limit [read, 2026-12-18: `sep/ckrunner/ck-run-gradle` has no `systemd-run` or `ulimit` and sets only `-Xmx2560m` for the Gradle JVM; `sb_build.sh` uses a unit only when `CK_SANDBOX=1`]. A build runs in the cgroup of whoever started it [inferred: `sudo` does not move a process between cgroups; standard Linux behaviour, not tested here]. One scope was read on 2026-12-18 (this session's `session-2.scope`): `memory.max` and `cpu.max` were `max` at the scope, user and root levels [read]. The unrestricted recording of 2026-12-14 opened the `session-2.scope` limit files, but their values were not recorded, and the scopes of the other traces are unknown. So nothing changes there today for a caller in an unlimited scope. For O2, see S-gap 10.
  - Not shown in a Gradle run;
- workloads beyond the 491 + 26 tests;
- E3 and E8 rest on the coordinator's reading of the traces (decision 45);
- the raw traces are gone;
- the 2026-12-17 probe is not an E step: a tiny Java program run directly through the launcher, with no Gradle worker, Robolectric, MockK, full suite or installed init-script path; `%file` and `%process` traced, not `ioctl` [read: RESULTS.md].

**The extra evidence asked for here was answered empirically by the probe, in the minimal setting** [read: probe trace and outputs; run-by-others]:
- The child launch proceeds when jspawnhelper is denied `/proc/self/fd` (child exit 0). The JDK source was not read, so the fallback mechanism itself is not shown.
- HotSpot continues after a failed read-write open of `/proc/self/coredump_filter`, in both the launched and the child JVM (program exit 0).

### 2.3 Proposed text

**Alternative A (recommended): answered for the measured toolchain, reopened by any J18 trigger.**

- **Row 12, answer column:** [Marked 2026-12-18: the text approved in `O3_SPEC.md` row 12 differs from the draft below ("the launched JVMs (probably two, two denials each)" instead of "the launched JVM", plus a closing sentence on the miniature probe); the spec row is the authority.]
  "**ANSWERED 2026-12-17 for the measured toolchain (E3, E8; decisions 33, 35, 41, 45); reopened by any change in the J18 list.** Under the installed launcher, in the full-suite trace through the installed path (second E12 run: 491 run, only the six expected `ProductionSourceHygieneTest` failures), the JVM read its own `/proc/<pid>`, `/proc/<pid>/{stat,maps}`, `/proc/self/{cgroup,mountinfo}` and `/proc/net/if_inet6` successfully. Denied and tolerated, by process: the launched JVM was denied four read-write opens of `/proc/self/coredump_filter`, one `/proc/<child pid>/stat`, and the cgroup `cpu.max`/`memory.max` files. One listing of `/proc/self/fd` was denied to a descendant (jspawnhelper; attributed by a minimal probe of 2026-12-17 and by matching counts). Descendants get no grant to their own `/proc/<pid>` (J15): in the probe a child JVM was also denied its own `/proc/self/cgroup` and `coredump_filter` and ran to exit 0; in the pre-activation trace a child's `/proc/self/cgroup` (2 opens) and `/proc/self/fd` (4) were denied with no failure attributed to them. The launched JVM can list its own `/proc/self/fd` (probe). Because the cgroup limit files are denied, the JVM sizes its heap, CPU count and GC from host values, not from a cgroup limit (probe); the runner sets no such limit today. Dynamic attach (MockK) did NOT work under the grant; it is avoided by loading the agent at start (decision 47), not by a grant. Not shown in a Gradle run: which process made each denied open (raw traces deleted; per-process attribution comes from the minimal probe only); calls not traced (`stat`, `ioctl`); workloads other than this suite."
- **Line 8, status block:** "Q12 (whether the `/proc/<pid>` grant satisfies the JVM) is ANSWERED for the measured toolchain (section 6, row 12); any change in the J18 list reopens it."
- **Section 6 header:** "(approved by the owner with draft 4, 2026-12-15; Q12 answered 2026-12-17, see row 12)".
- **J15, replace the last sentence:** "Tolerance was shown by E3 and E8 (section 6, Q12): the denied opens, including descendants' opens of their own `/proc/self/*`, did not fail the suite; dynamic attach did, and is avoided by J16's start-time agent."
- **Lines 26 and 45** are history: leave them, and add "(answered 2026-12-17, see Q12)" only if the owner wants it.
- **H11_DECISIONS:** a new decision records the owner's answer and its exact words. Decision 45 itself is not edited.

**Alternative B (redrafted 2026-12-17; the first draft would have put an error into the spec):** keep Q12 OPEN. Leave "own ... `/proc/self/{cgroup,mountinfo,fd}` fit" as it is (the probe confirms it for the launched JVM) and add after it: "Descendants are denied their own `/proc/self/*` (J15): jspawnhelper's listing of `/proc/self/fd`, and a child JVM's `/proc/self/cgroup` and `coredump_filter`. All were tolerated in a minimal probe and in the traced suite. The denied cgroup limit files make the JVM size itself from host values." Then add the attach sentence.

**Alternative C:** "ANSWERED" with no qualifier and no reopen trigger. Not recommended: minimality and attribution are not shown.

**Q-1 (owner):** A, B or C, and whether the review doc's "cgroup once" is corrected in the same edit. Recommendation: A, with the correction. [Decided 2026-12-17: A, with the owner's added sentence (decision 51). The "cgroup once" correction was applied to the review doc on 2026-12-18 with the approved fact-check corrections.]

---

## 3. Topic 2: A3/H3 and O2, one item

### 3.1 What exists [read]

- **`sep/sandbox/ck-sandbox-run`**: the root wrapper. It runs one build in a throwaway systemd unit: `PrivateNetwork`, `PrivateTmp`, `ProtectSystem=strict`, `ProtectHome`, `ProtectProc=invisible`, `NoNewPrivileges`, `MemoryMax=5G`, `RuntimeMaxSec=5400`. Gradle home, `out`, `tmp`, `ck-home` and `android-user` are per run and bound onto the usual `strongbox-build` paths. It uses the read-only dependency cache `/opt/ck-depcache`, Gradle from `/opt/cktools/gradle/gradle-9.3.1/bin/gradle`, `-I /opt/ck-sandbox/init.gradle` and `--offline`. It refuses below `MIN_FREE_KB=1600000`. It copies results with `/opt/ck-sandbox/handoff.py` (newer-than 0), run as root, then `chown`s them. It also has a `--reap` that `pkill`s every `ckrunner` process.
- **`ck-sandbox-run.sudoers`**, **`init.gradle`**, **`prototype.init.gradle`**, **`setup.sh`** (refuses if `/opt/ck-depcache`, `/opt/ck-robolectric` or `/opt/ck-sandbox` exist; they exist), **`run.sh`** (prototype runs).
- **The switch:** `CK_SANDBOX=1`, read from the environment by `ck_run.py:37` and the three `sb_*.sh` scripts.
- **Offline tests:** `test_sandbox.py` (46 cases at last count; systemd is stubbed) and `mutate_sandbox.py` (21/21). Never run as root.
- **Not installed:** the wrapper, the sudoers line, `/opt/ck-sandbox/init.gradle` and `handoff.py` (handoff §10). No install procedure is written.
- **Prototype results** [run-by-others]: functional criteria met. Times: compile 322 s, first test run 365 s, later 2227 s and 2173 s (slow USB build disk); peak 2.8 GB memory; about 1.1 GB disk per run.

### 3.2 Gaps

The sandbox predates O1, O3, H12, invariant W and the sticky tmp. O2 is a rebase of the sandbox onto the current trust stack, not just turning a switch on.

- **S-gap 1: no O3 inside the sandbox** [read]. `sep/sandbox/init.gradle` has no `Test.executable`, no J16 lines, no J18 check, no `JAVA_TOOL_OPTIONS` and no MockK agent. A ck-test run with `CK_SANDBOX=1` would run an unrestricted worker, which would undo H11 for that path. **Never install the wrapper with this init file.**
- **S-gap 2: the grant table does not fit the sandbox layout** [inferred; must be measured]. The approved `ck_grants.h` grants:
  - G-dep = `CK_G/caches/modules-2/files-2.1`, but the sandbox reads jars from `/opt/ck-depcache/...`;
  - G-dist = `CK_G/wrapper/dists/.../gradle-9.3.1`, but the sandbox runs `/opt/cktools/gradle/gradle-9.3.1`;
  - the MockK `-javaagent` path points into `CK_G/caches/modules-2/...`, which is empty in a per-run Gradle home, and a missing jar stops the test JVM;
  - `tmp/worker` and `tmp/worker/home` must exist inside the per-run `tmp`.

  Copying O3's lines in unchanged would probably fail every test run.
- **S-gap 3: disk** [read]. The wrapper refuses below 1.6 GB; the build disk has 1.1 GB free. Every sandbox run would refuse today. The root disk (holds `/opt`) was 91 % full. [UPDATE 2026-12-28: the build disk has about 2.6 GB free, above the 1.6 GB floor, so a run would not refuse for space today; the root disk is 94 % full.]
- **S-gap 4: the 600 s limit** [read]. A cold per-run Gradle home took 322 + 365 s at best and over 2000 s on a bad day. Every sandbox run would outlive a role's 600 s Bash call. What a cut-off run leaves behind is untested (handoff §10.1). [UPDATE 2026-12-28: the role ceiling is 2100000 ms since 2026-12-21; the sandbox path (runner limit 6000 s) is still open.]
- **S-gap 5: H12 on the sandbox path** [read]. Results reach the runner through `/opt/ck-sandbox/handoff.py`, a second root-owned copy. It must be the H12 version to carry `ck-failures.json`, and the sandbox init file needs the listener block. (D4 already asked for this.)
- **S-gap 6: settings trusted from the environment** [read].
  - `ck_run.py` takes `CK_SANDBOX`, `CK_RUN_TIMEOUT`, `CK_RUN_M`, `CK_RUN_RUNS` and `CK_RUN_STUB` from the environment.
  - `sb_ws.py` takes `SEP_ROLES`, `SEP_GIT_DIR` and others.
  - Roles cannot set them: `bash_forms` are exact argv lists, so an assignment prefix does not match.
  - Roles do inherit the environment of whoever started Claude Code.
  - A cut-over that depends on an environment variable is therefore fragile.
- **S-gap 7: the old path stays usable** [read]. The `ck-run-gradle` sudoers rule and the `ckrunner`-owned shared Gradle home remain. A3/H3 close only when the old path is retired.
- **S-gap 8: the read-only inputs may be stale** [inferred]. `/opt/ck-depcache` was copied from the owner's cache on 2026-12-06. A dependency bump in the app breaks offline sandbox builds. A refresh procedure is needed.
- **S-gap 9: tests.** `test_sandbox.py` and `mutate_sandbox.py` cover the old wrapper text. Every change in 3.3 changes their expectations, which the owner sees first.
- **S-gap 10 (watch item, added 2026-12-17): the restricted JVM cannot see cgroup limits** [read: Q12 probe; run-by-others].
  - The launcher does not grant the cgroup `memory.max`/`cpu.max` files, so the worker sizes its heap, CPU count, GC and thread pools from host values. Probe: launched java 2 CPUs and 1858 MB under a 2G, one-CPU cap; plain java 1 CPU and 494 MB.
  - Not a gap today: the sandbox unit sets `MemoryMax=5G` and no `CPUQuota` [read], and Gradle 9.3.1 gave a plain-Java test worker `-Xmx512m` by default [run-by-others].
  - It becomes a gap if a `CPUQuota` or a lower `MemoryMax` is added, or if the AGP worker has no explicit heap (not checked). The unit could then be OOM-killed instead of the JVM failing cleanly. `MemoryMax` also covers the Gradle JVM (`-Xmx2560m`) and Kotlin.
  - Fix if needed, without a grant: explicit `-XX:MaxRAM=<unit limit>` and `-XX:ActiveProcessorCount=<n>` (or `maxHeapSize`) in the sandbox init file. That is a J16-style addition that needs owner approval, and as an init-script change it triggers the J18 probe.
  - A grant is the poor option: the unit's cgroup path changes on every run, so it cannot be a compiled-in constant [inferred].

### 3.3 Design proposal

- **Layout (S-1 owner decision).**
  - (a) **Recommended.** A table amendment for the sandbox path that grants root-owned read-only inputs instead of `ckrunner`-writable ones: G-dep becomes `/opt/ck-depcache/modules-2/files-2.1`, G-dist becomes `/opt/cktools/gradle/gradle-9.3.1`, and the MockK agent jar moves to a fixed root-owned path. This also shrinks O3's L7 (state in granted jar folders that `ckrunner` can write).
    - Decide the rows from a recording run inside the sandbox, as Phase B did.
    - It needs: owner review of the new rows; a launcher build from `sep/testjvm` with the second header; a second fake java home (for example `/opt/ck-testjvm/jhome-sbx`) until cut-over; and the J18 probe on both paths.
  - (b) Bind the read-only inputs onto the table's existing paths inside the unit. No table change, but the binds sit under the writable per-run Gradle home, and Gradle's metadata writes there are unmeasured.
  - (c) A union table for both paths. That widens the old path.
- **One init file content with listed differences.** The sandbox init file = O3 block (launcher path and agent path for the sandbox) + H12 listener block + sandbox lines. A test asserts that its diff against `redirect-build.init.gradle` is exactly the listed lines. After cut-over the two can become one file.
- **Wrapper changes.**
  - Create `tmp/worker` and `tmp/worker/home` in the per-run `tmp`, with the owner and mode of decision 49 (invariant W holds by construction).
  - Install `/opt/ck-sandbox/handoff.py` from the H12 repo version, with a test that it is byte-identical.
  - Keep `MIN_FREE_KB`.
- **600 s (S-2 owner decision).**
  - (a) **Recommended.** An asynchronous runner: `ck_run.sh ck-test submit test <Class>` returns a run id at once; a background job holds the lock and builds; `ck_run.sh ck-test result <id>` prints the filtered report when ready, or "running". The report never sits in a file the role can read. Needs new `bash_forms` in `roles.json` (root install), runner code, tests, and a hook live check.
  - (b) The coordinator runs builds and hands the filtered report back (the COORDINATOR_POLICY proposal). No install, but roles lose autonomy.
  - Either way, record what a cut-off run leaves behind: measure it once.
- **Disk (S-3 owner decision).** First a `du` inventory of `/media/temp_storage` (owner). Then either move the build area to a new, faster virtual disk (recommended: it addresses both the slowness and the space) or free space: `o3-exp`; the shared `gradle-home` after cut-over; `gradle-home-owner` only if the owner build moves.
- **Switch (S-4 owner decision).** At cut-over, remove the environment switch: `ck_run.py` and the `sb_*.sh` scripts always use the sandbox. Consider ignoring `CK_RUN_*`/`SEP_*` unless `CK_RUN_STUB` is set by the test harness. Remove the old `ck-run-gradle` sudoers line; keep the file for rollback.
- **Retire the shared state.** After cut-over the owner deletes or empties the shared `strongbox-build/{gradle-home,out,ck-home,android-user}`, keeping mount points if systemd needs them (check). This closes the A3 residual (`ckrunner` owns `wrapper/dists` and `caches/`).

### 3.4 How each part of A3/H3 is checked live

Each check runs through the sandbox path with a test that exists in the tree, and reports discovered and executed counts.

| Property | Check |
|---|---|
| No network (H3) | A probe test opens an external TCP connection: fails. Loopback to Gradle still works |
| Nothing carried over between runs or roles (A3, H3) | The prototype's `nothingCarriedOver` pattern: run 1 plants markers in every place it can write (Gradle home caches, `out`, `ck-home`, `android-user`, `tmp`); run 2 (another role) finds none |
| No leftover process | `pgrep -u ckrunner` is 0 after the run and after a killed run (E13 style) |
| O3 still active | `ReachProbeTest` 26/26 restricted through the sandbox; J8 (broken launcher stops the run); J18 throw path; E12-style trace if the disk allows (1.5 GB floor) |
| Same outcomes as the old path | Full copy at 747ed8f: 491 run, only the six hygiene failures; 517 with the probe |
| H12 | `ck-failures.json` reaches the run folder; H12 L2 repeated through `ck_run.sh` |
| H10 real path | The same L2 run: FAIL rows through the real `ck_run.py` |
| Timeouts | `ck_run.py`'s own timer (rc 124, no results read; H5): exercise it once with a short `CK_RUN_TIMEOUT` before the environment switch is removed, or with a test hook |

### 3.5 Phases (each ends at a gate)

- **S0 (owner + coordinator), prerequisites.** Disk inventory and decision; 600 s design decided; S-1 to S-4 answered; Track H done.
- **S1 (coordinator; general-purpose agent or boxed agent per S-5), spec and sheet.** Write `sep/docs/O2_SPEC.md` and `O2_SHEET.md` (statements for the wrapper, layout, switch, retirement and live checks). The owner approves them before any agent starts (lesson 15.1). S-5: the wrapper is a root-installed part, so the O3 precedent applies (boxed blind writer, boxed mutation designer). Recommend: boxed.
- **S2, build offline.** Wrapper and runner changes, `test_sandbox` expectations (shown first), new cases, mutation round. Then the whole regression net, including all `mutate_*` scripts.
- **S3 (owner, root), install beside the old path; switch still off.**
  1. Back up every target.
  2. Install `/opt/ck-sandbox/{init.gradle,handoff.py}`, `/usr/local/bin/ck-sandbox-run`, the sudoers line (checked with `visudo -c`), the read-only inputs, and the second launcher home if S-1(a).
  3. Rollback: reinstall the backups, `rm` the new files and the sudoers line. The old path is untouched.
- **S4 (owner runs; coordinator reads).** Recording run in the sandbox, then the table rows, owner review, launcher build. Then the 3.4 checks with the switch set only in the coordinator's or owner's shell, on a full copy (hidden-test output stays in `~/ck-o2/`).
- **S5, cut-over.** Code switch removed (commit gate), old sudoers line removed, shared state retired. Repeat the 3.4 checks and H12 L2.
  - Rollback: put the sudoers line back, revert the switch commit, and keep the old init script, wrapper and launcher home as they are.
- **S6, closure.** Docs; A3, H3 and H11 rows updated; the owner closes them.

**H11:** closes only with O1 (done), O3 (active on the old path; must be shown again inside the sandbox) and O2 (cut-over done), by the owner (D11). Q12 (Track Q) is an O3 documentation item, not a closure blocker unless the owner says so.

**S-6 (owner):** whether the static scan (`SCAN_SPEC.md`) belongs to H11 closure. It is not in D11's list.

---

## 4. Topic 3: H12 and keeping H10's guarantees

### 4.1 Corrections from my earlier H12 report, still valid [read] [MARKER 2026-12-25: several bullets are superseded: "mutate_h8 breaks" and the three invalid H10 anchors (OD6 and H-1: on the port the H10 anchors are 37 of 37 and `mutate_h8` is 13 of 13); "copy them byte for byte. Only `ck_run.py` needs a three-way merge" (the port used whole files of the code agent, `test_handoff.py` gained pin 9, `handoff.py` is byte-identical to the branch, and the three-way merge was recreated after the fact in `sep/docs/h12/port-check/`); "against a 600 s Bash limit" (the ceiling is 2100000 ms since 2026-12-21); "a file over 8,000,000 bytes is refused (no total byte budget)" (8 MiB in both limits since the owner's Q6b; R11 adds a total capture budget); "E4 tests creating a file in `out/app`" (R24 and spec section 7 step 4 also require pre-creation, delete and rename, modify, and modification by a surviving process)]

- **mutate_h8 breaks.** `sep/mutate_h8.py:17` anchors on `production_basenames(man["rev"]), rule)`. That text occurs 0 times in the H12 `ck_run.py` (the call gains `, paths=failure_paths`) and once on main. `build()` asserts exactly one occurrence, so mutate_h8 aborts.
- **New: 3 of the 37 round-3 H10 mutants become invalid on the H12 renderer.**
  - `causes_four` (`len(causes) < 3`), `cause_len_400` (`.strip())[:300])` and `omitted_not_counted` (`else: dropped += 1`) each occur 2 times there and once on main.
  - `h10_ci.py`'s `apply_edits` raises `AnchorError` when an anchor's count is not 1.
  - So the H10 mutation set can no longer be re-run on the merged tree as it is.
- **Ported files.** `handoff.py`, `test_handoff.py` and `mutate_handoff.py` are unchanged on main since 04c58c9: copy them byte for byte. Only `ck_run.py` needs a three-way merge (main changed it only through O1).
- **Paste placement.** Append the listener as a second top-level `allprojects` block after O3's block. Inside O3's block, `if (ccRequested) return` would skip the launcher and the J18 check whenever the configuration-cache flag cannot be read: a silent loss of O3.
- **J18 probe.** Any init-script change triggers the J18 probe rerun (D12(b)).
- **Rollback backup.** `/opt/ck-testjvm/backup/redirect-build.init.gradle` is the pre-O3 file; restoring it would remove O3. H12 needs its own backup.
- **Timeout.** The 1200 s default is fixed in production (the wrapper allows no `-D`). It limits the whole test task, not each test, against a 600 s Bash limit and the runner's 1800 s.
- **Whole-file fallbacks.** More than 2000 records, or a null raw exception, gives `complete:false`; a file over 8,000,000 bytes is refused (no total byte budget). Either sends every failure of the run to the text path [inferred].
- **Forging the JSON.** `out/app/test-results` is in `CK_NEVER_S`, and nothing in `CK_RO`/`CK_RW` covers it. The restricted worker cannot forge or delete the JSON [inferred from the table]. E4 tests creating a file in `out/app`, not writing into `test-results` itself.
- **The `main:` cases** of `test_ck_structured` are insulated from O1: `prepare_tree` and the other collaborators are replaced [inferred; confirm by running].
- **Docs.** (Corrected 2026-12-18: the repo docs and the handoff now say the 1d9f19f CI run was read. This bullet originally said they still called it unread.)

### 4.2 Which H10 rules must hold on each path, and how to prove it

**Paths:** text = no usable record; record = record matched; mixed = both in one report.

| H10 rule (SPEC rev 2 + AMENDMENTS_R3) | Text path | Record path | Mixed run | Proof |
|---|---|---|---|---|
| SPEC 1 to 12, 19, 22: the FAIL line, names withheld, counts | unchanged | unchanged: the FAIL line still comes from the XML (D5) | unchanged | **Invariant I-1:** the FAIL and TESTS lines are byte-identical with and without the JSON, for every fixture of the round-3, gaps, blind, deep and ck_names suites |
| SPEC 13: one `TESTS:` line; SPEC 17: unreadable XML gives no `TESTS:` and no rows | unchanged | `parse_results` runs before `load_structured` [read] | the same | Case: unreadable XML plus a valid JSON gives no `TESTS:` line and no rows |
| SPEC 14, 15: no control or line-break characters; `splitlines` count | `one_line` on cause text; the final pass in `main` | cause text is type (identifier pattern) + `one_line`(first line); the final pass in `main` still applies | the same | Cases: control characters, U+2028, NEL, CR, bidi in cause messages and in readable test file names, record path; SPEC 15 line count against harmless text |
| SPEC 16: same result files give the same report | yes | yes (records taken in order) | yes | Run twice, compare |
| SPEC 20: messages and causes redacted; frames only from readable test files | `clean()`; name membership | the same `clean` closure is passed to `sf_rows`; the same membership plus `prod_names` subtraction [read] | the same | Cases: lists unavailable (guard None) gives "withheld" on both paths; deny-listed name in a cause; leakcheck hit; a production-file frame never shown (a record-path version of `test_frames`) |
| SPEC 21: raw results only in the run folder | XML | XML + JSON; `failure_paths` only in `record.json` | the same | Existing `main:` cases, plus: no fallback reason in the report |
| Amendments 1 and 2: suppressed causes not shown; a type without a package ignored | yes | yes (chain only; `SF_TYPE_RE`) | yes | Record-path cases |
| Amendments 9, 11: exactly three rows, exact texts, at most 10 frames then `(+N more)`, at most 3 causes of at most 300 characters, cut after redaction | yes | `sf_rows` repeats the 3, 300 and `dropped` rules; the shared row code does the rest | yes | Record-path copies of the gaps-suite cases (`cause_len_400`, `causes_four`, `frames_eleven`, `omitted_not_counted`) |
| Amendments 12, 15: the 120/160-line caps never split a block; at most 30 blocks | yes | yes (same row count) | **untested** | Cases: 31 or more failures mixing both paths; long cause rows on the record path near the cap |
| Amendment 13 (top copy skipped), amendment 17 (nested verbatim copy: the cause line stays, first line only) | yes | not needed: the trace text is never parsed; the cause shows type + first line | n/a | The CI wrapper case was compared strictly and rows were equal [run-by-others: `accept.py` table note]; keep a fixture |
| Amendments 7, 8, 14: no forged frame or cause text from a message | only verbatim copies are caught (the accepted limit) | **closed** while a record matches | per failure | Record path: forged nested text with LF, CR and CRLF gives no fake row (exists: `test_ck_structured`, `accept.py` B1 to B3). Plus the H10 real-Gradle job with the listener |
| LIMITATIONS 16 (lone-CR nested, left unasserted by owner decision) | unchanged | moot | n/a | none (owner decision stands) |
| Known record-path differences: (a) a cause with a custom toString; (b) an empty-message cause shown as its type; (c) a throwing toString; (d) [inferred, tiny] line 0 is shown on the text path but dropped on the record path | n/a | differ | n/a | OD3: approve or reject each before its expectation is pinned |

**New suite `sep/test_h12_h10_compat.py`** [proposal]:
- Built on `test_ck_structured`'s helpers (`ex()`, `trace()`, `node()`), which make the XML trace text and the JSON node from one exception model.
- For each row above, it asserts the rule on the text path, the record path and a mixed file. Plus invariant I-1. Plus a differential run: same fixtures, no JSON, main's renderer against the H12 renderer, identical reports.
- Writer: from the H12 spec and the H10 spec, not from the code. Boxed or instruction-restricted, per OD7.

**H10 mutants.** Re-run the 37 round-3 mutants on the merged tree to show the text path is still guarded. Two options for the three invalid anchors (H-1). Then add matching mutants on the record path for every rule `sf_rows` repeats (3 causes, 300 characters, `dropped` counting, the 10-frame cap).

**Real Gradle.** Re-run the `h10real` job with the listener on the merged tree.
- B-nested should change from INFO x3 to PASS.
- This is an expectation change: shown to the owner first (H-2).

### 4.3 H12 phases (my earlier plan, updated)

- **Phase 0 (gate G0).** Doc corrections (the 1d9f19f run is now read). The coordinator drafts `sep/docs/h12/H12_SPEC.md` (JSON v2 contract, fallbacks, coordinator-only path record, install placement, timeout, the 4.2 table). The advisor reviews it; the owner approves it and answers OD1 to OD11 and H-1 to H-3. [2026-12-28: DONE; G0 closed 2026-12-21.]
- **Phase 1 (gate G1).**
  1. [MARKER 2026-12-25: done differently: the port used whole files of the code agent and no three-way merge was run at the port; the comparison was recreated after the fact in `sep/docs/h12/port-check/` (five points open for the owner).] Port into the `~/toolchain` working tree. Byte copies with sha256 checks. Three-way merge of `ck_run.py` with `git merge-file`; its diffs show only H12 hunks against HEAD and only O1 hunks against 1d9f19f.
  2. Code-side anchor fixes (OD6, H-1). [2026-12-28: DONE.]
  3. OD2 choice applied. [2026-12-28: DONE (option A).]
  4. [MARKER 2026-12-25: spec R22 (line 183) and the landing gate (line 190) require a REAL build of the exact combined candidate before any root step, not only a static test; a partial real run was done (status doc, "Candidate combined init file"); the static test is not written; Phase 3 below has the same gap.] [UPDATE 2026-12-28: a draft static test and reading guide exist in `~/ck-h12/g3-2026-12-25/` (not approved; the test passes 13 of 13 on the candidate and misses 8 of 45 breaks). **The candidate holds the OLD listener**: it lacks the depth-limit fix of `8e0f9b7` and must be rebuilt.] Candidate init file in `~/ck-h12/drafts/` (HEAD's file + the listener block), with an owner-approved static test of that structure.
  5. The whole local net, with the owner's word that the machine is free. The O1/O3 record numbers are the baseline:

     | Suites | Expected |
     |---|---|
     | `test_ck_structured` | 208 or the approved new number |
     | `test_handoff` | 51 |
     | `test_ck_run` | 289 |
     | `test_ck_names` | 85 |
     | `test_frames` | 4 |
     | `test_sb_ws` | 166 |
     | `test_ck_diag` | 15 |
     | round 3 / gaps / blind / deep (`SEP_BASELINE` 89e7887) | 155 / 68 / 266 / 451 |
     | `test_o1_blind` / `test_o1_followup` | 217 / 16 |
     | `test_h8_blind` / `test_h7_ab` | 67 / 20 |
     | `test_sandbox` / `test_repo_hygiene` | 46 / 22 |
     | `test_ck_structured_real` (with `JUNIT_JARS`) | as recorded |
     | `test_h12_h10_compat` | new |
     | `mutate_h8` / `mutate_h7` / `mutate_handoff` / `mutate_sandbox` | 13/13, 8/8, 23/24 (documented survivor), 21/21 |

     Count stray `flock` processes before and after; stop only our own. [UPDATE 2026-12-25: the table above is stale: `test_handoff` is 52 since pin 9 (`b531777`); `test_ck_structured` is 209 after the R24 rewrite of seven pins; `test_h12_h10_compat` ("new") is 126 (w4); rows missing: `test_h12_listener_harness` 172 (w1), `test_h12_report_line` 92 (w2), `test_role_hook_offline` 229, `test_mutantrole` 59, `test_lint_cases.sh` 21, `mutate_ck_edit` 22 of 22, `sigsheet` 27 tests; `test_ck_structured_real` is not on `main` (it is on `origin/ci/structured-h12` `78b9a1d`) and was not run; the stray-`flock` count was not done. Sources: `sep/docs/h12/R24_PINS.md` and the status doc.]
- **[UPDATE 2026-12-25: Phase 2 was done differently: the real-Gradle acceptance and `h10real` ran on `ci/merged-h12` (`641fe9f`, green), the 37 H10 mutants on `ci/mutation-h10-merged` (`53f886e`, run #1 green, 37 of 37 killed), the 305 H12 mutants on `ci/mutation-h12` (`62fbdf7`, pushed 2026-12-25 05:03 UTC, run not yet read); the workflow of `ci/mutation-h12` has no real-Gradle or `h10real` job. Owner rulings of 2026-12-25: "A with B applied per mutant to survivors the designer argues are unobservable. Reject C."; "We are not removing any mutants at this stage if designer argued them as equivalent. Each mutant needs individual examination by either me or an agent." (implemented by the coordinator as the `examined_by` field, `df6148f`); a killed mutant never leaves the bar (the coordinator's recommendation, accepted by the owner).]** **[UPDATE 2026-12-28: that run has been read: 229 killed, 74 survived, 2 unclear of 305; with the owner's ruling on four text-pin kills, 225 killed and 80 not killed. The bar is not met. The results predate `7d13f07` and `8e0f9b7`, so a new full run of all mutants is due.]** **Phase 2 (gate G2).** A throwaway CI branch `ci/mutation-h12` in a separate clone (never merge; push on the owner's word). It carries the real-Gradle acceptance, the `h10real` job, the round-3 H10 mutants and an independent designer's H12 mutants (boxed per OD7). The advisor reviews before the run (owner rule, 2026-12-07); kill bar per OD7; survivors classified by the designer.
- **Phase 3 (gate G3).** The owner reads the listener and the candidate init file. [2026-12-28: not done; the candidate must be rebuilt first (see Phase 1 step 4).]
- **[UPDATE 2026-12-25: the Phase 4 list below is being replaced by the landing runbook draft `sep/docs/h12/runbook/LANDING_RUNBOOK_DRAFT.md` (v6, NOT approved, nothing run; v4 to v6 not independently verified), which adds the two OD9 live runs (R20), the Android and O3 run (R21), R22, the rollback checks (R23), the L2 cases (R24) and the six-item landing gate of spec section 12; until the owner approves it, the text below stays the plan's own.]** **[UPDATE 2026-12-28: the runbook is at v14, not v6 (v13's changed lines were checked; v14 is self-checked only); still not approved. It records the old listener and candidate hashes.]** **Phase 4 (gate G4). Root steps, one command per line, run by the owner:**
  - Preflight:
    - `cmp ~/toolchain/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle && echo same`
    - `df -h /media/temp_storage | tail -1`
    - `pgrep -u ckrunner | wc -l` (expect 0)
  - Backup:
    - `sudo cp -p /media/temp_storage/strongbox-build/redirect-build.init.gradle /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12`
  - Install:
    - `sudo install -o root -g root -m 644 ~/ck-h12/drafts/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle` **[2026-12-28: DO NOT RUN this or the next line until the candidate is rebuilt: it holds the old listener.]**
    - `cp ~/ck-h12/drafts/redirect-build.init.gradle ~/toolchain/redirect-build.init.gradle`
    - `cmp ~/toolchain/redirect-build.init.gradle /media/temp_storage/strongbox-build/redirect-build.init.gradle && echo same`
    - `stat -c '%U:%G %a' /media/temp_storage/strongbox-build/redirect-build.init.gradle`
  - Rollback:
    - `sudo install -o root -g root -m 644 /opt/ck-testjvm/backup/redirect-build.init.gradle.pre-h12 /media/temp_storage/strongbox-build/redirect-build.init.gradle`
    - `git -C ~/toolchain show HEAD:redirect-build.init.gradle > ~/toolchain/redirect-build.init.gradle` **[2026-12-28: DO NOT USE: after the gate commit, `HEAD` holds the H12 file, not the old one. The runbook draft restores from `f6b6279:redirect-build.init.gradle`.]**
    - The renderer can stay: with no JSON every failure takes the text path.
  - **L1** (the J18 probe and real Android evidence): probe3 repeated (517 run, 6 hygiene failures, probe 26/26), then E10 counts (491). The JSON of the six hygiene failures is rendered offline with and without the JSON; rows must be equal or differ only as OD3 approves. Outputs name hidden tests, so they stay in `~/ck-h12/live/`.
  - **L2** (the real `ck_run.py` path): a throwaway `H12LiveProbeTest.kt` in ck-test's `com/example/agent/`, placed by the owner:
    - a forged nested cause;
    - a plain failure;
    - a passing test;
    - a test that checks `out/app/test-results/testDebugUnitTest` exists and that creating `ck-failures.json` there is refused with a permission error;
    - optionally a Robolectric failure.

    Run `ck_run.sh ck-test test H12LiveProbeTest` in the background (wait on `record.json`, not on the completion notice). Expect: no fake text in the report; `failure_paths` shows the record path; discovered and executed counts from the XML in the run folder. Offline control without the JSON shows the fake text. Remove the test file afterwards.
- **Phase 5 (gate G5).** Rerun the net and the affected live checks after any edit. Docs (`sep/docs/h12/` with README; DESIGN and OPEN marked stale). One gate commit on the owner's word (`git -c user.name=... -c user.email=...`, see handoff §14), no trailers; push only when told. **Archive step (added 2026-12-24, owner approved; it comes AFTER the live runs and BEFORE the owner's closure, as for H10, H11, O1 and O3):** (0) **Rerun first (owner, 2026-12-24: "Rerun the earlier shit you deleted right before the archive step")**: on the FINAL merged tree, rerun the whole 26-suite net (the four that need the real tree layout in the real tree: `test_handoff` 51 [52 since pin 9, 2026-12-25], `test_repo_hygiene` 22, `test_sandbox` 46, `test_role_hook_offline` 229, the others on a copy and on `HEAD` side by side) and the four mutation runners (`mutate_h8` 13/13, `mutate_h7` 8/8, `mutate_handoff` 23/24 with the documented survivor, `mutate_sandbox` 21/21) and the pin 6 and 7 mutation checks of `R24_PINS.md`, because the raw logs of 2026-12-24 were deleted from the scratchpad (only the numbers survive). Space: `TMPDIR` on `/media/temp_storage/h12-rerun-tmp`, raw logs to `~/ck-h12-box/rerun-logs/`, `df` checked between batches, abort if `/tmp` exceeds 1.8 GB (the `/tmp` per-user quota failed once on 2026-12-24); the old `/tmp` leftovers of 2026-12-14 are not touched without the owner's word; (1) evidence under `sep/docs/h12/` in git, with a README that says what is and is not archived and where each original lives: every round's agent output (suites, code files, `NOTES*.md`; the discarded w1 rewrite labelled WITHDRAWN), the triage and review reports (labelled model output), the sheet 3 work and real-data evidence, `R24_PINS.md` with the rewritten suite and diff, the mutation runs, the merged-tree CI artifacts' summaries, the OD9 and J18 live-run evidence, the install and rollback record; (2) the box tooling (`iso.py` of the four roles with its ROUND2 inputs and the model setting, `briefs/`, the shared notes, every `prepare-*` listing and approved tree sha256, the run logs) under `sep/isolation/`; (3) raw subagent transcripts stay OUTSIDE git in `~/ck-h12-box/session-…-archive/`, scanned for the token first; (4) built from copies, originals untouched, files that name hidden tests stay out, older repo material not touched; (5) a secrets scan before every commit; push on the owner's word; (6) housekeeping: delete the old token file `~/ck-o3-iso/.oauth-token` and the symlink in the box tooling, remove the throwaway tree `strongbox-build/ck-run/h12-base`, update `REVIEW_AND_STATUS.md`, the handoff and the memory notes. The owner closes H12.

**H12 done:** all of the following hold.
- G0 to G5 passed. [MARKER 2026-12-25: spec section 12 (landing gate, line 190) also requires, after the install and before H12 is closed, (5) a representative Android and O3 run covering both the timeout and the worker death (R20, R21) and (6) a verified rollback, J18 handled as the owner decides, and the coordinator-side fallback diagnostics (R3, R23); spec section 7 step 5 "Done means" (line 57) does not name them (coordinator's reading: an inconsistency inside the spec, for the owner to rule).]
- The 4.2 table proved on all three paths.
- The round-3 H10 mutants are valid again and killed on the merged tree.
- The H12 mutants meet the bar. [2026-12-28: not met. The H10 bullet above was met (37 of 37) on the code before `7d13f07`.]
- L1 and L2 passed.
- The owner has closed it.

**H10:** can then be put to the owner for closure.
- L2 is the first real-path run with failing tests.
- The accepted limit is closed on the record path.
- Residuals: the text fallbacks (per OD2), hostile tests (D2), LIMITATIONS 16, targeted rather than blind suites.
- After O2's cut-over, L2 is repeated through the sandbox.

### 4.4 H12 decisions (OD1 to OD11 from my earlier report, still open, plus new ones)

| Id | Question | Recommendation |
|---|---|---|
| OD1 | H12 spec [ANSWERED 2026-12-21: the owner approved the spec as a whole ("the spec is approved"); gate G0 is closed; what the approval covers: see the status block] | Yes: coordinator drafts, owner approves |
| OD2 | [NOTE 2026-12-19, not a rewrite: the recommendation in this row CONFLICTS WITH owner decision D3 ("no silent cuts"): under it a throwing `getCause` or `getStackTrace`, suppressed beyond 20 and `<cut>` nodes would be dropped with no count. Three options that keep D3 (A keep the branch rule, B record only when every loss is countable, C record plus a visible marker) are in `sep/docs/h12/H12_SPEC.md` OD2; DECIDED 2026-12-19: the owner chose A, "Let's go with A.", i.e. the branch rule stands and this row's recommendation is NOT adopted.] Partial or over-budget records | Show the record anyway, counting the cut frames as omitted; text only when no record matches |
| OD3 | Row differences (a) to (d) [DECIDED 2026-12-19 for (a), (b), (d): approved as recorded departures; (c) approved as narrowed to a throwing `toString`, on the owner's condition that it be testable: a real Gradle run confirmed it (`sep/docs/h12/experiments/c-narrowing/`); it is not yet pinned by a test; the wording of (a) to (d) is revised in `sep/docs/h12/H12_SPEC.md` section 5] | Approve; record them as departures |
| OD4 | Timeout [DECIDED 2026-12-19: the owner approved 1200 s: "I approve of the 1200s limit as well."] [NOTE 2026-12-21: the role Bash ceiling was raised to 2100000 ms the same day, so the 600 s limit no longer applies to the roles; S-2 remains for the sandbox path] | Keep 1200 s; the 600 s limit is handled in S-2 |
| OD5 | [ANSWERED 2026-12-20, and the recommendation in this row was OVERRULED: the line STAYS in H12; the owner said "Okay, let's do A and C": design A (runner only, the fallback of C) and design C (an optional top-level `task_stop` enum `timeout` / `process_exit` / `other` in the v2 JSON, written by a second write from `gradle.taskGraph.afterTask`); JSON version stays v2 ("v2 it is"); design B (a heuristic from the XML and the exit status) is DEFERRED, its experiment plan is `sep/docs/h12/experiments/DESIGN_B_PLAN.md`, not run; the three sentences are APPROVED ("A and C sentences are approved."). 2026-12-21: a FOURTH, runner-owned sentence for the runner's own timeout (rc 124) is approved ("OD5-b yes"): "TEST DID NOT FINISH: the build was stopped at the runner's time limit; no test results were collected."; it replaces the advisor's truth table row 11. Details: spec section 11.] "TEST DID NOT FINISH" block | Its own item |
| OD6 | [ANSWERED 2026-12-20: "I approve, pending a verification by an advisor agent"; the Opus review said approve with changes (respell the merged call with `functools.partial`, recount every anchor, `mutate_h8.py` 13 of 13 with `test_h7_ab.py` among its controls); CONFIRMED 2026-12-21: "OD6 yes", the changes are part of the ruling. Spec section 11.] mutate_h8 anchor | Fix in code (lesson 15.6) |
| OD7 | [ANSWERED 2026-12-20: "I accept all the recommendations for OD7" (eight changes of an Opus review: a behavioural listener harness first, `accept.py` fail-open expectations promoted from INFO to FAIL, string-search kills do not count, a baseline per CI run, abort on non-unique anchors, the designer never sees spec section 6, every "equivalent" spot-checked); the bar is 100 percent of non-equivalent mutants in the critical areas and at least 90 percent elsewhere; CONFIRMED 2026-12-21: "OD7 yes". Spec section 11.] Agents | Owner reviews the listener; boxed mutation designer on CI; kill bar to be given |
| OD8 | [ANSWERED 2026-12-20: "I accept the recommendation of the plan for OD8"; the `O3_SPEC.md` amendments are at THREE places (J16, the install sentence, answer 14), not two; two install-time checks (eager realization of Test tasks; a `timeout` convention collision) are the coordinator's, not ruled on.] Placement | Second `allprojects` block appended; an amendment to O3_SPEC J16 and answer 14 [2026-12-28: the amendments exist only as a draft diff in `~/ck-h12/o3-amend-2026-12-25/`, not approved] [UPDATE 2026-12-28, end: revision 2 of the two diffs there has the owner's approval as final wording; applied with decision 53 in `e0c9876` the same day.] |
| OD9 | [PARTLY ANSWERED 2026-12-20: the owner judged the free disk sufficient and said "Do the od9 check what you proposed" (the coordinator reads it as approving the scope and the baseline run); the baseline kill run is DONE (`sep/docs/h12/experiments/od9-baseline/`: `System.exit(3)` under the O3 launcher without the listener: exit value 3, XML skipped=1). The listener-dependent checks wait for the merge and the root install; since 2026-12-21 they are TWO live runs (a hang ended by the 1200 s timeout, about 21 minutes, and a worker death), which widens the scope the owner accepted (spec section 12, R20, under the owner's standing instruction).] [2026-12-28: the merge is done; these checks wait for the landing gates and the root install.] Live checks | Probe3 + E10 counts; no E12 trace; no live hang run; disk at least 1.5 GB first |
| OD10 | Sandbox | Replaced: handled by section 3 (S-gap 5) |
| OD11 | [ANSWERED 2026-12-20: "I will accept your recommendation", with the real-Gradle acceptance project and its CI job going into git under `sep/` (not `.github`, not `scripts/ci`), so that the evidence is in the merged tree.] What goes into git | Code, tests, fixtures, `sep/docs/h12/`; not `.github` or `scripts/ci`; one gate commit |
| H-1 | [ANSWERED 2026-12-20: accepted (the respelling of `sf_rows`); those three mutants then cover the text path only and the record path gets its own mutants.] The three invalid H10 anchors | Respell `sf_rows` so the text-path anchors are unique again (lesson 15.6). Alternative: owner-approved anchor edits in the frozen list |
| H-2 | [ANSWERED 2026-12-20, CONDITIONAL: "Run it on CI and read the result before the expectation changes". The CI run (`ci/structured-h12` `78b9a1d`) was made and read on 2026-12-21: with the listener the H10 real-Gradle acceptance fails check R on ONE case (`TraceShapeTest.causeTypeWithoutPackage`, OD3 difference (a)) and B-nested shows no fake text. The condition is met; the expectation changes (B-nested to PASS; an allow-list entry for that one case; plus the path assertion of spec section 12 R4) are NOT approved and NOT made: they go through a sheet. Spec section 8, H-2 row.] [UPDATE 2026-12-28: the changes are now made, through approved sheet 3, and ported (`sep/acceptance/`); the merged-tree CI was green on the code before `7d13f07` and `8e0f9b7`.] `h10real` B-nested from INFO to PASS | Approve as an expectation change |
| H-3 | [ANSWERED 2026-12-20: accepted.] [2026-12-28: written; 126 cases.] New suite `test_h12_h10_compat.py` and invariant I-1 | Yes |

---

## 5. Topic 4: the ckedit server (`sep/ck_edit_server.py`, 98 lines; findings [read]; K2, K5 and K6 partly reproduced on 2026-12-17, see the next note) [2026-12-28: K1, K2, K5 to K8 are INSTALLED (committed `eced31c`, `efa3cb6`); line numbers and "not installed" wording below are historical]

**Reproduced 2026-12-17 (amended by the coordinator)**, by a blind suite of 30 cases run against a copy of the current server (18 passed, 12 failed; evidence `~/ckedit-tests-2026-12-17/run-current2.txt` for the final suite and `run-current.txt` for its first draft; the 12 failing cases come from three defects; the suite is not in git): K2, as a failed write under a file-size limit (`EFBIG`), not a full disk or a kill: the file is left partly overwritten. K5, on a copy with the hook bypassed: a planted `.pyc` made the server edit denied files; severity unchanged. K6: `initialize` with a list as `params` and a non-UTF-8 line stop the server; `tools/call` with a list as `params` does NOT crash today. K1, K3, K4, K7, K8, K9 are not reproduced.

| # | Lines | Finding | Severity | Proposed fix |
|---|---|---|---|---|
| K1 | live 41 to 43; candidate 79 to 98 | **RETITLED 2026-12-18 (owner): K1 is now the RESIDUAL READ-MODIFY-WRITE RACE AND ROLLBACK, a REVIEW ITEM (no test, no code change asked).** **Already addressed in the candidate, do not re-prove:** the memory-cap defect below (unbounded `f.read()` after the size check) is fixed by `f.read(MAX_BYTES + 1)` plus the refusal `ckedit: file changed during the edit` (candidate lines 85 to 89); a reviewer needs only confirm those lines, not re-argue the original defect. **Scope of the review item** (both from reading the code; neither tested, labelled [inferred]): (a) RMW race: the server reads the file (candidate line 87), builds the result and writes it back (`store`, line 98) with no lock; a change made by another process between the read and the write is overwritten, and the rollback below puts back the bytes as READ earlier, not the bytes then in the file; the size check and bounded read do not close this window. (b) Rollback scope: `store()` restores the original bytes and size (best effort) only for a failure of the reservation or of the write; a failure in `f.seek`/`f.truncate`/`f.flush`/`os.fsync` after `store` returns (lines 99 to 102) is NOT restored, so new bytes stay (and, for a shorter result, a stale tail may stay); and in the restore itself `put(fd, data)` and `os.ftruncate` share one `try`, so if the rewrite fails the size is not restored and the error is swallowed. Related mutants: M01 and M02 (the bounded read and its boundary), M03, M06 to M08 (the restore; M06 to M08 are now killed by E5). **Mitigations are deferred to K10 (advisory lock) and K11 (description sentence; optimistic check); K1 remains the residual in any case (an advisory lock does not stop writers that do not take it).** Original finding, kept for history: **Unbounded `f.read()` after the `st_size` check.** A file that grows between `fstat` and the read is read whole. The result cap (line 50) still bounds what is written, so the risk is memory and passing the input check, not an oversized write. Growth needs a concurrent writer (a parallel Write call, or another process of the owner's user) | Low to medium | Keep the `st_size` check, then `data = f.read(MAX_BYTES + 1)`. If `len(data) > MAX_BYTES`, refuse with a **distinct** message (for example "file changed during the edit"). The distinct message keeps every existing size-cap mutant killable, because the tests assert "file too large" exactly. **Decided by the owner 2026-12-18 ("for the unbounded read problem let's go with the plan's recommendation"): the refusal text is exactly `ckedit: file changed during the edit`** |
| K2 | 52 to 54 | **Non-atomic write in place.** If the disk fills (the root disk, which holds `~/agent-ws`, was 91 % full [inferred]) or the process is killed mid-write, the file is partly overwritten; the original content is lost. No fsync | Medium | Before writing, when the result is longer than the file, call `os.posix_fallocate(fd, 0, len(out))`: the disk-full error then comes before any byte is overwritten. **Amended 2026-12-17:** a zero length raises `EINVAL` and a successful call extends the file at once (both checked on a scratch file), so the call is skipped for a result that is not longer than the file, and if anything fails after the reservation the original size is restored before the refusal. The restore is a review item: it cannot be seen from outside, because under a size limit the failed reservation left the size unchanged. [Corrected 2026-12-18 by the blind designer's witnesses, run on both versions: this holds only for a GROWING result, where `fallocate` fails first. A same-length edit under `RLIMIT_FSIZE` smaller than the file skips the reservation, so the partial write and the restore ARE observable from outside (mutants "no restore", "restore writes the result" and "failure swallowed"); they get cases in `SHEET_AMENDMENT1.md` E5. What stays a review item is the restore SCOPE (a failure in truncate, flush or fsync after a successful write is not restored), by the owner's ruling of 2026-12-18.] Then write, truncate, flush and `os.fsync`. This keeps the inode, mode and owner (the "mode kept" test) and creates no temp file in the hidden test folders. A kill mid-write stays a documented residual. Alternative: temp file plus `os.replace` through a directory fd. Rejected: it changes the inode and can leave temp files behind in hidden test folders |
| K3 | 26 and 35 | **The path is resolved twice.** `check_path` resolves `rp(path)`; line 35 opens `rp(path)` again. A directory component swapped in between is never checked. Roles cannot create symlinks (Write cannot; the Bash forms are fixed), so exploiting it needs another process of the owner's user | Low | **[Owner 2026-12-18: K3 is NON-BLOCKING for the current ckedit batch (diff review, reinstall, live hook check do not wait for it). The recipe in the rest of this cell is NOT a verified design spec: it was proposed by the planner from reading, never built, tested or reviewed against alternatives. IF K3 is ever promoted to a code change, consider REPLACING this proposed fix with directory anchoring through `openat` and `O_NOFOLLOW` (resolve the path component by component from a directory descriptor, or use `openat2` with `RESOLVE_NO_SYMLINKS` / `RESOLVE_BENEATH`; the O3 probes of 2026-12-15 measured `openat2` and `O_NOFOLLOW` behaviour on this machine, see handoff section 15 item 9 and `sep/docs/h11_experiment/BOX_PROBE_RESULTS_2026-12-15.txt`), rather than adding another `realpath`-style check after the open. This is a pointer for the future designer, not a design decision.]** Resolve once. After `os.open`, read `os.readlink("/proc/self/fd/%d" % fd)` and require it to equal the checked path, and `check_path(role, it, True)` to pass. If built, the refusal of the re-check must be a fixed message (amended; see the tests below) |
| K4 | 35 to 39 | `O_RDWR` open happens before the regular-file check. FIFOs are handled (`O_NONBLOCK`); opening a device node could have side effects. Roles cannot create device nodes | Low | Open with `O_PATH | O_NOFOLLOW`, `fstat`, then reopen read-write through `/proc/self/fd/N` only for a regular file |
| K5 | 11 | **Importing `role_hook` uses and writes `sep/__pycache__/role_hook.cpython-314.pyc`.** The file exists now [read]; the folder is the owner's user's 775. A planted `.pyc` changes the server's `check_path`; the PreToolUse hook (run as a script) still checks first. **Correction to handoff §9** [inferred; check]: as I understand Python, `-B` only stops writing `.pyc` files and an existing one is still read, so `-B` would not have closed this | Low (the same class as "guard files are replaceable") | Load `role_hook.py` from source: `exec(compile(...))` into a module with `__file__` set, and `sys.dont_write_bytecode = True`. Alternative: `-X pycache_prefix=<root-owned empty dir>` in the agent args. The real fix is a root-owned guard folder (a separate item) |
| K6 | 75 to 94 | **Protocol robustness.** `initialize` with non-dict `params` raises outside any `try` (lines 78, 85), and the server exits. Invalid UTF-8 on stdin breaks the `for line in sys.stdin` loop. JSON-RPC batches get no reply. `protocolVersion` is echoed even when missing (null) | Low (only the harness writes to stdin) | One `try` around the whole dispatch; read `sys.stdin.buffer` and decode each line; require `params` to be a dict; errors -32700/-32600 when an id is known; **echo `protocolVersion` when it is a string, and use a fixed fallback only when it is missing or not a string** (decided by the owner 2026-12-18: "Protocol version: go with advisor"; the first draft's fixed version would break the echo the existing suite pins and could break the live handshake [inferred]) |
| K7 | 34 | A string the encoder cannot handle (lone surrogate) is refused as "internal error: UnicodeEncodeError" | Cosmetic | An explicit refusal |
| K8 | agent files (`briefs/agents/*.md`) | `command: python3` is found through `PATH` | Low | `/usr/bin/python3` (root-owned agent files: reinstall + lint). **DONE IN THE REPO WORKING TREE 2026-12-18 (owner: "Fix all three lines"; NOT committed, NOT installed):** both the server command (line 9 of each agent file) and the hook command (line 16) now use `/usr/bin/python3`; `lint_agents.py` lines 42 and 47 (server command, pattern and parsed check) and line 58 (hook command) plus its docstring; `test_lint_cases.sh` line 21's sed pattern (it would have stopped matching) and two new cases (server command and hook command via PATH are refused). Line 57 of the lint (the regex that extracts the hook command) needed no change; the owner's "42, 57, 58" was read as 42, 47, 58. Checked: lint on the four updated repo files 0 problems; the 21 lint cases pass against the updated `ck-test.md` (a temp copy of the script, repointed; the script itself is unchanged); lint on the INSTALLED files now reports 12 problems until they are reinstalled (expected). The installed agent files (`~/.claude/agents/ck-*.md`, root-owned, mode 664) are unchanged: reinstall them in the same window as the server, after backing up the current ones (`~/ck-edit-rollback/agents/` holds only the 2026-12-07 files). **Advisor review of the K8 change (2026-12-18), all checks done:** (1) mutation check of the lint change on a backup, restored and `cmp`-identical afterwards: mutant "hook command accepts the PATH form too" is caught by exactly the new case "hook command found through PATH"; mutant "server command accepts the PATH form in BOTH checks" is caught by exactly "ckedit: server command found through PATH"; the two mutants that weaken only the pattern check (lines 42/43) or only the parsed check (lines 47/48) SURVIVE, which is known redundancy (each check backs up the other), not a gap; the lint messages that fire for the new cases are the intended ones. (2) A wider grep found one more consumer: `make_variants.sh` swaps the hook command in copies of the agent files with a sed that matched the old `python3 <sep>/role_hook.py` text; after the reinstall it would have matched nothing and produced "failure variants" that still held the real hook (a fail-closed check that tests nothing). Fixed: the pattern and the swapped commands use `/usr/bin/python3`, and a guard stops the script, removing the variant, if the swap did not happen (tested on a temp copy against new-form files: all 9 variants swapped; against the old installed form: stops with exit 1; the real agents folder was not touched). No `mutate_*` script anchors on lint or agent files. (3) **Coupling:** the four agent files, `lint_agents.py`, `test_lint_cases.sh` and `make_variants.sh` go together: one commit, one reinstall window, one rollback. Until the agent files are reinstalled, `lint_agents.py` and `test_lint_cases.sh` AS SHIPPED are red against the installed files (not a regression). After the reinstall and BEFORE the live hook check: `lint_agents.py` with no argument must show 0 problems and `test_lint_cases.sh` as shipped must show 21 of 21. `test_lint_cases.sh` goes from 19 to 21 cases (the line-21 case is an existing test with an adapted pattern and the same expectation; the two PATH cases are new, written by the coordinator after the code and mutation-checked as above). **[2026-12-28: K8 is committed (`eced31c`) and installed; the "not committed, not installed" text above is historical.]** |
| K9 | role_hook 131 to 136 | Refusal messages show the resolved path, which reveals symlink targets outside hidden folders. Shared with the hook | Informational | No change (it would alter hook expectations) |
| K10 | candidate 79 to 102 (the open to fsync region) | **Advisory lock around the critical section (REQUESTED by the owner 2026-12-18; out of K1's scope; NOT scheduled; the timing below is the advisor's proposal, not an owner ruling).** `fcntl.flock` on the opened descriptor, taken right after the regular-file check and before the size `fstat` and the read, so the existing size and type checks run under the lock and need no separate re-check; the rollback runs under it and closing the file releases it. **Constraints (advisor):** (1) `flock` is advisory, so it does NOT close the K1(a) race against writers that do not take it (the built-in Write, editors, the owner's tools); K1 stays a residual with the lock in place, and no text may say the lock closes it. (2) Never block: use `LOCK_EX \| LOCK_NB` or a bounded wait with a FIXED refusal text (a blocking lock can hang an MCP call forever); the lock goes after the permission check, so the H7 identical-refusal rule is untouched. (3) The lock belongs to the inode, so atomic rename (already rejected in K2) cannot be combined with it, and a lock file cannot live in the workspace because of the hidden folders. (4) Inside one server `main()` handles one request at a time, so today the lock protects only against another ckedit process or a cooperating writer. **Timing (advisor's proposal):** not in the current K batch (it would reopen the candidate: new sheet statement, blind writer, code agent, mutation round, and delay the overdue root reinstall and live hook check). Do it with K11, and K3 and K4 if they are ever built, as ONE later "ckedit round 2" (all touch the open, check, store region; one round costs one cycle, one root reinstall and one four-role live check), default after H12; move it EARLIER if anything lets two ckedit processes write the same workspace at the same time (parallel agents of one role, two roles sharing a write root), because only then does the lock protect anything real | Low (today) | Not decided |
| K11 | candidate `TOOL` (line 30) and the `edit` arguments | **Optimistic concurrency and an honest tool description (REQUESTED by the owner 2026-12-18; out of K1's scope; NOT scheduled; timing is the advisor's proposal, not an owner ruling).** Two parts. (a) **Description sentence (minimal, cheap):** state in `TOOL["description"]` that edit is not atomic and takes no lock, for example (advisor's wording, NOT approved): "Not atomic and takes no lock: if another process writes the same file during an edit, one of the two changes can be lost." Checked 2026-12-18: no test pins the description (the old suite checks only the tool name in `tools/list`, the new suite does not touch it) and no mutant anchor in either list lies inside the `TOOL` lines. **OWNER RULING 2026-12-18: NO. Part (a) stays outside the current K1 batch too, although it is the cheaper part; nothing is folded in before the diff review, and no rerun is planned now ("We are not running this again right now"). It travels with K10 and K11(b) into the later ckedit round 2.** For that round: it needs the owner's exact wording (the advisor's proposal above is not approved) and a full rerun (old suite 89, new suite 60, `mutate_ck_edit.py` 22/22, `mutate_ck_edit_fixes.py --expect-new 60` with the verdicts of run 3, adjusted for whatever the round adds). (b) **Optional expected-state check (deferred with K10):** an optional argument such as the sha256 of the file as last seen (content hash preferred over mtime), refused with a FIXED text on mismatch and only AFTER the permission check. Roles cannot compute a hash today (Read only; no hashing Bash form; ck-spec has no Bash), so the server would issue the token itself, for example the sha256 of the result in the edit reply; the first edit of a file has no token, so the argument must be optional. It changes the `inputSchema` that every role sees and may need a line in the root-owned briefs (lint and owner approval). It depends on K10: compare-then-write without a lock is its own time-of-check/time-of-use gap | Low (today) | (a) wording to the owner; (b) later, with K10 |

**Tests (amended 2026-12-17 and 2026-12-18: the new cases stay in a separate file, `test_ck_edit_fixes.py`, and are NOT merged into `test_ck_edit.py` (owner, 2026-12-18); expectation changes to existing tests are shown to the owner first):**
- K1: **review item, no test** (amended). A file that grows between the size check and the read cannot be shown from outside without a flaky race, and the in-process `os.fstat` replacement of the first draft is the harness the owner ruled out for O1. The fix stays in.
- K2: black-box (amended). The server runs with `RLIMIT_FSIZE` set below the size of the result; a growing edit is refused with `ckedit: cannot edit: File too large` and the file keeps its bytes, size and mode, and the server still answers. An edit with an empty result succeeds. Checked on a scratch file that, without the fix, a plain write under the limit leaves the file partly overwritten.
- K5: after a server run, no new `.pyc` in the test copy. And a planted `.pyc` with a matching header whose `check_path` allows everything is NOT used: a denied path is still refused.
- K6: `initialize` with a **non-empty** list as `params` (such as `[1]`; amended, because the server turns `[]` into `{}`, so an empty list would pass on the unfixed code) and an invalid-UTF-8 line. The server still answers the next request.
- K3, if it is ever built (amended): its refusal after the re-check must be a fixed message, because the text of `check_path` echoes the resolved path (K9) and could name a hidden path.
- K3 and K4: review items (lesson 15.4). They cannot be seen from outside without a race harness.

**Mutants (amended 2026-12-18, owner: use another mutation script for the new tests). The existing `mutate_ck_edit.py` stays as it is and keeps running only `test_ck_edit.py`; its anchors must still occur exactly once after the fixes. The mutants below go into a NEW script, `mutate_ck_edit_fixes.py`, which builds each mutant on a scratch copy and runs `test_ck_edit_fixes.py` with `SEP_UNDER_TEST` pointing at that copy. It can only be written after the fixes exist, because its anchors are in the fixed code; its mutant list is shown to the owner before any run. The final regression list gets both suites and both mutation scripts:** [2026-12-28: the script exists and ran: 26 of 30 caught; M12 and M26 accepted as equivalent, M01 a review item, M03 unresolved.]
- "read cap removed" (`f.read(MAX_BYTES + 1)` to `f.read()`): **expected survivor** (amended; K1 is a review item, no test)
- "read cap off by one": **expected survivor** (same reason)
- "fallocate removed"
- "params not checked"
- "loaded through import (`.pyc`)"
- "second path check removed" (equivalent from outside: listed as a review survivor) [Corrected 2026-12-19: no such mutant exists in the designer's list of 30, because K3 (the second path check) was never built; see `docs/ckedit/mutants/DESIGNER_README.md` and `docs/ckedit/advisor-reviews/1_...`]

**Where the suites run:** `test_ck_edit` fails on CI (68 of 89, environment), so the suite and its mutation check run locally only.

**Install (owner, one line at a time, no role running):** [2026-12-28: DONE 2026-12-18; the steps below are history.]
1. Back up (`~/ck-edit-rollback/` holds only the 2026-12-07 files and has NO copy of the current server until this step): `sudo cp -p ~/toolchain/sep/ck_edit_server.py ~/ck-edit-rollback/ck_edit_server.py.2026-12-<date>`, plus the agent files if K8 is taken.
2. `sudo install -o root -g root -m 664 <draft> ~/toolchain/sep/ck_edit_server.py` (same owner and mode as now), then `sha256sum`.
3. Optionally the owner removes `sep/__pycache__/role_hook.*.pyc`.
4. **Rollback:** `sudo install` the backup over the target. Never `git checkout` a root-owned file: it comes back owned by the owner's user (`~/ck-edit-proposal/PLAN.md` [read]).

**Live checks:** `sep/docs/LIVE_HOOK_CHECK.md`, all four roles. Own canary edited; absent and repeated strings refused; H9 case (existing and missing file give the same refusal); judged only from `role_hook.log`. Done once on the current Claude Code version, it also covers the overdue post-2.1.346 check. [2026-12-28: DONE; last passed on 2.1.358.]

**K-1 (owner):** take K1, K2, K5 and K6 now; K3 and K4 as review items; K8 yes or no. Recommendation: K1, K2, K5, K6 and K8 now; K3 and K4 recorded.

**K-1 DECIDED 2026-12-18 (owner: "Yes I approve the recommended fix list. For K7 and extra E4, go with the plan"):** fix now: K1, K2 (as amended), K5, K6, K8 and K7 (the K7 row's own fix, an explicit refusal; the owner's "go with the plan" is read that way, because K-1 never mentioned K7). Review items only: K3 and K4. K9: no change. The writer's case `E4_extra_ping_after_non_utf8_inside_json_shaped_line` stays (read as covered by the K6 test's invalid-UTF-8 input). K7 has no test in the approved sheet; adding one would need a sheet change shown to the owner first. **Attribution (added 2026-12-18):** the exact K1 text is the plan's example written out; the protocol rule is the advisor's proposal; the extra E3b case stays on the owner's condition of an advisor review (done); K8's scope is open: the agent files also start the hook with `python3` from PATH (`command`, line 16), which K8 as written does not name. [2026-12-28: settled: both lines use `/usr/bin/python3`, installed.]

---

## 6. All owner decisions in one list

- **Q12:** Q-1. [decided 2026-12-17]
- **O2:** S-1 (layout), S-2 (600 s), S-3 (disk), S-4 (switch and old path), S-5 (boxed agents for the root wrapper), S-6 (the scan and H11 closure).
- **H12 with H10:** OD1 to OD9 and OD11, OD10 replaced by section 3, H-1 to H-3. [All answered by 2026-12-21 except the listener-dependent part of OD9 and the two H-2 expectation changes; see the rows of 4.4. Still to come for H12: the sheets (each approved before a blind writer), the three `O3_SPEC.md` amendments, the port and merge, the install with the Q12 reopening.] [UPDATE 2026-12-28: the H-2 changes are made, the first four sheets are done, and the port and merge are done. Still to come: sheets 5 and 6 and their tests, approval of the `O3_SPEC.md` amendments, a new mutation run, the install with the Q12 reopening.] [UPDATE 2026-12-28, end: sheet 6 is approved; its tests, and sheet 5's approval and tests, are still to come.]
- **ckedit:** K-1.

Recommendations are next to each item above.

## 7. Checks for the coordinator or the owner (outside my access)

1. `cmp` the installed `redirect-build.init.gradle` and `ck_grants.h` against git. [2026-12-28: the init file matches git (sha256 `2f785639...`); `ck_grants.h` was not checked in this update.]
2. A `du` inventory of `/media/temp_storage` and the root disk.
3. Whether `/opt/ck-depcache` holds `byte-buddy-agent` 1.18.2, and whether it matches the app's current dependencies.
4. Answered empirically by the 2026-12-17 probe in the minimal setting (section 2.2): the child launch proceeds, and HotSpot continues after the failed `coredump_filter` write. Reading the JDK source stays optional, to show the mechanism.
5. Whether the app's build files set their own `Test.timeout`, or `org.gradle.configuration-cache`.
6. Whether systemd creates `BindPaths` targets that do not exist.
7. The ck-test workspace path for L2, and that `com/example/agent/` is empty.
8. The 1d9f19f artifact itself, for the record.
9. Python 3.14's `.pyc` behaviour with `-B` (K5).
10. The current mode of `/media/temp_storage/sbx/logs`.
11. The AGP `testDebugUnitTest` worker's heap and CPU count: does AGP or the app set `maxHeapSize` or a `-Xmx`? This is for S-gap 10; Gradle's `-Xmx512m` default was checked for a plain-Java project only.
12. The `memory.max`/`cpu.max` values of the cgroup that current runner builds run in (expected `max`), to confirm that the host-value fallback changes nothing on today's path. **Partly answered 2026-12-18:** the runner's code sets no limit and a build runs in its caller's cgroup; the one scope read (this session's `session-2.scope`) showed `max` for both files at every level. Still open: the values for other callers (the owner's own terminal session, a scheduled or service-started run), which are not known and are best read with `cat /proc/self/cgroup` plus the files, from inside the session that starts the build.

## 8. Not checked by me

- Nothing was run.
- Raw traces no longer exist.
- `ReachProbeTest` was read only for its case list.
- The H10 round-3 anchor counts were computed by a read-only Python one-liner over `git show` output; no files were written.
- The AGP and Robolectric behaviour of the listener, and the sandbox under O3, are inferred.
- Amendment of 2026-12-17: I read the coordinator's Q12 probe (`~/q12-probe-2026-12-17/`: `RESULTS.md`, `q12_probe.sh`, `SHA256SUMS`, `out/*` including `trace.txt`) and ran nothing. The probe ran the installed launcher (`out/launcher.filesha256`: `d1db353a...`, the installed binary's hash in the O3 records) directly on a tiny Java program, under `strace -f -e trace=%file,%process`, so `ioctl` was not traced. I matched thread and process ids from the `clone3` and `execve` lines. The probe is not an E step and does not replace E3 or E8.

### Critical Files for Implementation
- /home/vboxuser/toolchain/sep/runner/ck_run.py (merge target; text path and the record path in `sf_rows`; settings read from the environment)
- /home/vboxuser/ck-h10-ci/c4/sep/ckrunner/ck-structured-failures.init.gradle (listener) and /home/vboxuser/toolchain/redirect-build.init.gradle [2026-12-28: the current listener is `/home/vboxuser/toolchain/sep/ckrunner/ck-structured-failures.init.gradle` on `main`]
- /home/vboxuser/toolchain/sep/sandbox/ck-sandbox-run and /home/vboxuser/toolchain/sep/sandbox/init.gradle (O2 rebase) and /home/vboxuser/toolchain/sep/testjvm/include/ck_grants.h
- /home/vboxuser/toolchain/sep/docs/O3_SPEC.md (Q12 lines 8, 93, 224 and row 12; J16 and J18)
- /home/vboxuser/toolchain/sep/ck_edit_server.py with /home/vboxuser/toolchain/sep/test_ck_edit.py and /home/vboxuser/toolchain/sep/mutate_ck_edit.py; also /home/vboxuser/toolchain/sep/mutate_h8.py (line 17)

# O3 (the test-JVM launcher): decision packet for the owner (2026-12-15)

**Status (read this first).** **The owner approved `O3_SPEC.md` revision 4 as a whole on 2026-12-15 ("I did read draft 4 and I am good with it"; the spec as committed in `d3676e1`).** Section 5 holds the questions as they were PROPOSED. Section 7 records the answers, which came from a pasted external review that the owner told the coordinator to follow; with the approval they are the owner's answers. The approval FROZE the MECHANISM CONTRACT (handled rights, order of steps, refusal behaviour, header format, experiment steps), so a blind writer and a code agent may start against a test table once the gates of section 8 are met. It does NOT approve the PRODUCTION GRANT TABLE (paths and rights of the spec's 2.2a), which stays provisional until the live evidence (E3, E10, E12) exists and gets its own final review before the installation is accepted. Q12 (does the `/proc/<pid>` grant satisfy the JVM) stays open as an empirical question, not an owner decision.

Purpose: everything that must be settled BEFORE any blind test writer or code agent is launched. The lesson of O1: the T10 statement and two sheet defects were found after the
writer had started, which caused the "monkeypatching" episode. Nothing here is built. Basis: `H11_DECISIONS.md` decisions 1 to 9 and sections 3.2 to 3.11, the O3 spec (`O3_SPEC.md`,
draft 3 next to this file), the second advisor review of 2026-12-15, and read-only checks made today (section 4). Each open question has a PROPOSED DEFAULT; "yes" to a default is enough.

## 1. Where O3 stands

- Decided (decisions 1, 5, 6, 8): go with O3; a root-owned static **C** launcher applying a Landlock **allowlist** (never described as "block X, allow the rest"); no argument-shape detection or probe passthrough
  (every invocation is restricted); grant lists are compiled-in constants (no list parser; every change means recompile and root reinstall); H11 closes only with O1 + O2 + O3. O1 is done and pushed.
- Measured on this machine with a throwaway prototype (decision 3.10, 3.11; kernel 7.0.0-48, Landlock ABI 8): two Robolectric classes (9 tests) pass under the restriction; 12 of 12 must-fail probes denied (with controls);
  7 of 7 injected failures of Landlock calls stop java from starting (exit 97); Gradle 9.3.1 + AGP accept a JDK-shaped launcher as `Test.executable`; a `javaLauncher` mismatch fails loudly.
- NOT proven: that the Gradle JDK probe runs under the restriction (E2); which opens the JVM tolerates when denied (Q12/E3: the restricted run was not traced); the runner layout; Robolectric offline writes; the full suite.
- Not approved by you one by one: J1 to J9 as reworded, J10 to J17, and the new J18 below.

## 2. The J1 to J9 text drifted from what you approved (advisor item 1)

Decision 5 kept "J1 to J9 as written" in `SPEC.md` 3.2. `O3_SPEC.md` reworded them. Changes that go beyond wording, each needing your yes or no:

| J | Approved text (SPEC 3.2) | In the O3 spec | Beyond wording? |
|---|---|---|---|
| J1 | read, list, execute only under the grant lists (+ own `/proc/<pid>`) | adds: execute needs BOTH read and execute on the file; the ELF interpreter needs RX | clarification of the same rule (measured) |
| J2 | create, change, rename or delete only under the RW list | lists the operations; **J2a (new): reparenting (cross-directory rename or hard link) is denied everywhere, also inside RW**, because `REFER` is unhandled | **YES: a rename from one folder to another inside tmp no longer works** (Q5, check E7) |
| J3 | grant lists and Java path are constants; env and arguments cannot widen them | adds: minimum ABI and never-lists are constants too; no list parser; no config file | tightening |
| J4 | a grant entry that is (or passes through) a symlink causes refusal | adds: an entry that does not exist is **skipped and grants nothing** (Q2); the Java path is covered too (Q8) | **YES: missing entry = skipped, not refusal** |
| J5 | not applied in full: java not started, non-zero status; minimum ABI at least 6 | exact exit status 97, a fixed stderr line starting `ck-testjvm: refused:`, nothing on stdout; conditions enumerated incl. a failing final `exec`; restriction applied last | **YES: exit code and message are fixed** |
| J6 | inherited descriptors other than 0, 1, 2 are closed | same, also the launcher's own descriptors, closed AFTER the restriction | no |
| J7 | arguments and exit status pass through unchanged | adds: environment, cwd, stdin/stdout/stderr, umask pass through; **`argv[0]` given to Java is the constant real Java path** (Q3); the cwd `<scratch>/app` is never granted (J7); J7a: the launcher prints nothing to stdout | **YES: `argv[0]` is replaced** |
| J8 | no launcher, no `ck-test` test | same | no |
| J9 | cannot connect to abstract Unix sockets or signal outside the restriction | names the two scopes; inside the restriction both work | no |

Proposed default: approve all five "YES" rows as the O3 spec has them (each is measured or forced by the kernel interface), and approve J10 to J17 as drafted (the first-draft items you already green-lit: J10 no passthrough, J13 the two guard lists, J16/J17 init-script prerequisites).

## 3. New statement proposed from the advisor review

- **J18 (new):** the production init script ends the Test task's configuration with a `doFirst` check that THROWS if `Test.executable` is not the launcher (measured: 3.11 item 2 showed the property is honoured and a check prints `executable ok`; the throw path itself is untested). It turns an overwritten executable (part of L8) into a loud failure. It is a Gradle-side check, not launcher behaviour, and ties to D12.

## 4. Facts found today (read-only; they change the spec)

1. **Runner layout is simpler than feared.** `redirect-build.init.gradle` sets `layout.buildDirectory` to the constant absolute path `/media/temp_storage/strongbox-build/out/<project>`, NOT inside the scratch tree (scratch trees are `strongbox-build/ck-run/ckrun-test-*`, created by `prepare_tree`). The worker's `java.io.tmpdir` is the constant `/media/temp_storage/strongbox-build/tmp`. So category C (compiled classes and resources) and T-rw have constant runner paths. The `../../out/app/...` relative path seen in the recording was an artefact of the owner-build init script.
2. **`strongbox-build/tmp` is shared with the Gradle JVM** (`ck-run-gradle` exports `TMPDIR="$BUILD/tmp"`; `sb_build.sh` wipes and recreates it). **Proposal (advisor item 8): a constant worker-only subfolder** `strongbox-build/tmp/worker`, created by `sb_build.sh` (a repository file, not root-owned) and used as the worker's `java.io.tmpdir` by the init script. The T-rw grant is then that subfolder only, not the folder the Gradle JVM also uses.
3. **Q13(c) is answered by the code:** scratch trees live under `strongbox-build/ck-run` (already a SUBTREE never-entry). Since O1, `docs` and `public` are not in the ck-test tree at all, so those two entries are dropped from 2.3. `app/src/main` stays reachable in the tree, and is exactly what the allowlist must not grant.
4. **The wrapper's `JAVA_HOME` goes through a symlink** (`TOOLS=/media/temp_storage/cktools` -> `/opt/cktools`). J4 refuses links, so the launcher's Java path and the worker's grants must use `/opt/cktools/jdk` (already noted in spec 2.2 rule 2); the root-owned `ck-run-gradle` would need that change at install.
5. **Inconsistent table entries (advisor item 4), NOT frozen:** the spec's D row says `/dev/null` does not appear in the worker logs, but the prototype's compiled table grants `/dev/null` read-write (`h11_experiment/grants.h`). The D and P rows list `/dev/urandom`, `/proc/cpuinfo` and others that the as-run prototype table LACKED while the tests still passed. A pass with a smaller table is not a reason to drop entries: E3 must trace the restricted run (Q12). Every entry is decided only after that trace.
6. **The `[M]` evidence folders** (`/tmp/o3-drafter`, `/tmp/o3-drafter2`) still existed; their sources (44 KB, no binaries) were copied to `sep/docs/h11_experiment/spec-drafter-prototypes/`; the spec's `[M]` tags point there now.
7. **H12 coupling:** J16 bundled the H12 listener into the O3 root install. Nothing in O3 needs the listener, and H12 is unmerged and local only (`ci/structured-h12`, not pushed). The spec draft separates them.
8. **Closes an old item:** J16's Robolectric-offline settings (`-Drobolectric.offline=true -Drobolectric.dependency.dir=/opt/ck-robolectric`) are exactly the "offline Robolectric settings" of handoff section 10 item 2; O3 phase C records that.

## 5. Decisions needed, with proposed defaults

| # | Question | Proposed default |
|---|---|---|
| 1 | **D12 (L8):** a per-run canary that withholds results if the restriction was not applied, or accept L8 plus a live probe after each toolchain or init change? | (b) accept L8 + J18 throw + a live probe after each change. The canary only detects drift (a hostile test could forge results) and adds a runner change |
| 2 | Missing grant entry: skip silently or refuse to start | skip (a missing entry grants nothing and the test fails visibly) |
| 3 | `argv[0]` | the constant real Java path |
| 4 | Stderr on refusal | fixed prefix `ck-testjvm: refused:` plus a token from a closed set; tests assert only the prefix |
| 5 | REFER / J2a | keep unhandled; revisit after E7 |
| 6 | Handle EXECUTE (J12a) | yes |
| 7 | Test hook: `-DCK_GRANT_HEADER='"/abs/table.h"'` for tests, production build without it | yes. The sheet must state the exact header format (`CK_JAVA_PATH`, `CK_MIN_ABI`, list macros `CK_RX`, `CK_RO`, `CK_RW`, `CK_NEVER_C`, `CK_NEVER_S`; an empty list is `{ 0 }`, every list ends with the `0` sentinel) as a contract the writer depends on. `CK_JAVA_PATH` must be COVERED by `CK_RX` (equal to an RX entry or below an RX directory entry), not necessarily listed |
| 8 | Apply J4 (symlink refusal) to the Java path | yes |
| 9 | Real ABI-too-low cannot be faked offline | accept: review item + a test constant for the minimum |
| 10 | Caller closed 0, 1 or 2 | unspecified; accept |
| 11 | Who writes the sudo steps and when | after the design is frozen, one command per line, built-as-root with sha256 (3.4); reproducibility of the build is unestablished |
| 12 | `/proc/<pid>` grant vs the JVM | stays OPEN until E3/E8; no default |
| 13 | Never-lists: approve the two kinds and the names; add `strongbox-build/ck-home` as a subtree entry; `/` hard-wired as a container | yes to all four; (c) is answered (item 3 above) |
| 14 | **H12 coupling:** the O3 install carries the H12 listener, or O3 first and H12 later | separate: O3's init-script change carries only `Test.executable`, the J18 check and the J16 prerequisites |
| 15 | **How blind are the agents?** This is a root-installed security component. Boxed agents (`sep/isolation/`, needs `~/.oauth-token` re-created by you in a separate terminal), or instruction-restricted general-purpose subagents as for O1 | boxed for the C code agent AND the test writer, if you are willing to create the token; otherwise subagents with the O1 restrictions (weaker; say so in the record) |
| 16 | **Runner layout:** (A) a recording as `ckrunner` (needs root once), or (B) map from the owner layout, then prove with E3 and E10 | B first (fact 1 above makes the mapping small); the cost of B is explicit: every missing grant found in E10 means a recompile and a root reinstall |
| 17 | **How J5 is tested:** inject syscall failures (a seccomp injector, `inject.c`) as a black-box test, or review only (as you ruled for T6) | injector, offline, for the 7 measured paths; the real ABI-too-low stays a review item. Ask explicitly: you ruled T6 review-only because patching an internal function ties the test to the code; the injector works at the kernel interface, which is different, but it is your call |

## 6. Build order (advisor)

1. Spec revision 3 (`O3_SPEC.md`, written next to this packet), then your approval of the WHOLE document (not statements piecemeal).
2. Check `O3_SHEET.md` against the approved spec; it must carry the header-hook and injector contracts in its own words.
3. **Phase A, offline, launcher mechanism only,** built against a test table through the hook: blind writer plus a spec-only code agent (and a second independent implementation if you want the O1-style cross-check). Both agents are forbidden `sep/docs/h11_experiment/proto.c`, `grants.h`, `gen_grants.py` and the spec-drafter prototypes; only the writer may receive `inject.c`, and only if Q17 says so.
4. **Phase B:** the production grant table for the runner layout and a draft of the init-script change (J16, J18, the worker temp subfolder). Blocked on your layout decision (Q16) and on reading the runner's real tmp users.
5. **Phase C:** you do the root install; then the live steps E1 to E12, with E10 through `ck-run-gradle` as `ckrunner`.
6. Commit gate as for O1: one commit with spec, sheet, suite, code and the records, after the live steps pass.

Out of scope: O2 (the sandbox cut-over; carries A3/H3, the slow build disk, the 600 s ceiling).

## 7. Owner answers (2026-12-15)

**How these were given.** The owner pasted a detailed review of this packet (author not stated; it is the text that starts "1. Spec ambiguities to tighten before freezing") and wrote: "Follow its detailed guidance. If you have doubt, consult an advisor." The coordinator therefore records the review's verdicts as the owner's answers, subject to the doubts below, which were checked (two by measurement). The advisor then reviewed draft 4: it found two contradictions in the new step table (the Java path was granted although J1 forbids an implicit grant; the `/proc/<pid>` grant was missing from the steps), both fixed in the spec; it also found that the boxed-agent route had unchecked prerequisites (section 8). They are not the owner's own wording; on 2026-12-15 the owner read draft 4 of the spec and approved it ("I did read draft 4 and I am good with it"), which makes these answers the owner's.

| Q | Answer recorded | Note |
|---|---|---|
| 1 D12 | **(b)** accept L8, J18, live probe after each toolchain or init change | J18 compares for exact equality with the canonical launcher path; Phase C exercises the throw path |
| 2 | skip a missing grant entry | only for `CK_RX`, `CK_RO`, `CK_RW`; never `CK_JAVA_PATH`; never-list checks are lexical and first; a dangling symlink refuses |
| 3 | `argv[0]` = the real Java path | |
| 4 | prefix + token from a closed set | |
| 5 | `REFER` stays unhandled | revisit after E7 |
| 6 | handle `EXECUTE` | |
| 7 | header hook yes | contract: `{ 0 }` is a valid empty list; `CK_JAVA_PATH` must be covered by `CK_RX` (equal to an entry or below a directory entry) |
| 8 | J4 applies to the Java path | |
| 9 | ABI-too-low | upgraded: test it offline with a TEST HEADER that defines `CK_MIN_ABI` above the kernel's (for example 999; no command-line `-DCK_MIN_ABI`, which the header could overwrite); only the production value 6 is a review item |
| 10 | caller closed 0, 1 or 2: unspecified | |
| 11 | sudo steps after the design is frozen | |
| 12 | stays OPEN until E3 and E8 | |
| 13 | yes to all four | plus: a malformed never-list entry makes the launcher refuse |
| 14 | H12 separate | |
| 15 | boxed agents for both the writer and the code agent | one boxed C implementation + the blind suite + line-by-line review; a second implementation only if the owner asks. The owner must re-create `~/ck-h10-round3/.oauth-token` (now: wherever `sep/isolation/iso.py` is copied to) in a separate terminal |
| 16 | layout B first | |
| 17 | seccomp injector for J5 | J6 mandates `close_range(3, ~0U, 0)` so the injected `close_range` failure matches the implementation |

Also approved by the review: the beyond-wording changes J2a, J4 (skip), J5 (exit 97 and prefix), J7 (`argv[0]`), the statements J10 to J17, **J18**, and the worker-only temp folder `strongbox-build/tmp/worker`.

**Checked before recording (doubts):**
1. *J5 against J6.* The review is right: J5 said the restriction is applied last among the steps that can fail while the measured fault set includes a failing `close_range` after it. Draft 4 gives the exact order of steps (spec 2.1a) and rewords J5.
2. *Dangling symlinks and `openat2`.* Measured 2026-12-15 on this kernel: with `O_PATH | O_CLOEXEC` and `RESOLVE_NO_SYMLINKS`, a dangling or valid symlink as the last component gives `ELOOP` and a missing path `ENOENT`, as the review says; **but adding `O_NOFOLLOW` makes the last-component symlink open successfully as the link itself.** The review did not say so; the spec now forbids `O_NOFOLLOW`.
3. *File rights masks.* The prototype already masks by `S_ISDIR`; the exact masks are now spelled out.
4. *Not verified by running:* that `close_range` is available on every kernel the runner will see (it needs Linux 5.9; ABI 6 for Landlock implies a far newer kernel, so the question is moot for the launcher, but a failing `close_range` is a refusal either way).

## 8. Gates before any agent is launched (advisor, 2026-12-15, and what was done)

1. **DONE 2026-12-15: the owner read draft 4 and approved it as a whole.** The sheet may now be revised against it (next step).
2. **The sheet must then carry, in its own words:** the header format (`CK_JAVA_PATH`, `CK_MIN_ABI`, the list macros, `{ 0 }` as the empty list), `CK_JAVA_PATH` covered by `CK_RX` (equal to an entry or below a directory entry), the single-file rights masks, a test header that defines `CK_MIN_ABI` above the kernel's (for example 999) for the low-ABI refusal, exit 97 and the prefix `ck-testjvm: refused:`, and the injector contract: which syscalls (`create`, `add`, `restrict`, `prctl`, `close_range`), which errnos, and the writer WRITES ITS OWN injector (the archived `inject.c` silently injects nothing for an unknown syscall name): `inject.c` and everything else in `h11_experiment/` are forbidden to both agents (advisor review of the sheet, 2026-12-15; the injector syscalls now also include `openat2`, which follows from the approved step 4).
3. **`sep/isolation/iso.py` must be adapted for O3, and that is a change to security tooling that the owner must see.** It hard-codes the H10 revision `9543e08`, the H10 inputs and `STRIP_FILES`, the roles `test`/`code`/`design`/`jvm`, and an executor that runs ONE Python file against `sep/`. For O3 the executor must also compile C from the code agent's source with `-DCK_GRANT_HEADER`, run the writer's tests against the binary, and scrub the output of source lines. What changes will be written down and shown before use.
4. **Probe the mechanism inside the box (DONE 2026-12-15, offline; the end-to-end workflow is NOT yet proven and is required before launching: a harmless C program compiled and run inside the real executor box through the adapted `iso.py`, and a check that an agent session in the box cannot reach the forbidden prototype material):** Landlock ABI 8, a filesystem restriction, the abstract-socket scope and the signal scope all behave inside `bwrap --unshare-all` exactly as outside, and the seccomp injector works unprivileged inside it (`h11_experiment/BOX_PROBE_RESULTS_2026-12-15.txt`). Not yet checked: a compiled launcher with a test header inside the real executor box, and the real `claude -p` inside the box (needs the token).
5. **Owner action for the boxed route (Q15):** re-create the login token in a SEPARATE terminal (`claude setup-token`, then `(umask 077; cat > .oauth-token)` next to the copy of `iso.py` that is actually run; never inside the repository). Until then no boxed agent can start.
6. **D12 (b) rests on discipline, so the triggers are written down** (spec J18): a Gradle upgrade, an AGP bump, a JDK change, any change of the init script, a reinstall of the launcher or of the fake java home, a change of the grant table each require rerunning the live probe.
7. **The owner has now read draft 4 (2026-12-15).** The O3 commits are local; pushing them has not been authorised since (the earlier push authorisation covered the O1 batch).


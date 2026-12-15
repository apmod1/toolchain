# O3 spec: the test-JVM launcher (DRAFT 4, 2026-12-15, for owner approval of the whole document; nothing built)

Basis: H11_DECISIONS.md decisions 1 to 9, sections 3.2 to 3.9; SPEC.md 3.2 (J1 to J9) and section 2 (L1 to L8);
the probe rows of section 3.6; the recording run of 3.9 (`H11_RECORDING_RUN_2026-12-14.txt` and the raw strace logs).
Date of drafting 2026-12-14 (first draft and this revision).
Tags: **offline** = temp folders, no root, no Gradle, no network. **live** = owner-run, real build. **review** = reading source or install.
**[M]** = measured with a throwaway C prototype on this machine (kernel 7.0.0-48, Landlock ABI 8); first draft in `/tmp/o3-drafter`,
this revision in `/tmp/o3-drafter2` (the prototypes are not the launcher and not part of the deliverable).
**[P]** = measured by the earlier probe (3.6 rows). **[R]** = read in the recording logs. **[U]** = unverified.
The drafters' prototypes referred to by `[M]` as `/tmp/o3-drafter` and `/tmp/o3-drafter2` are archived (sources only) in `h11_experiment/spec-drafter-prototypes/`.
Decisions the owner must make before any agent starts, with proposed defaults: `O3_OWNER_PACKET.md`.

## 0. Changes since the first draft (all owner green-lit, 2026-12-14)

1. **J13 rewritten.** The first draft refused every grant (every grant lies below `/`). Now two kinds of never-entry: CONTAINER (grant refused only if it equals or is an ancestor) and SUBTREE (also refused below). Sections 2.3, J13, the compile-time hook, the sheet and a new Q13 follow.
2. **New J16, J17: init-script prerequisites** (`jna.tmpdir`, per-run HOME, `TMPDIR`, `-XX:-UsePerfData`, Robolectric offline), one root install together with `Test.executable` and the H12 listener. Reason: no write grant in the shared HOME. E12 added.
3. **Category T split** into T-rw (worker `java.io.tmpdir`, RW) and G-tmp (`<gradle-home>/.tmp`, READ-ONLY). J10 and its sheet case fixed.
4. **New section 2.2: "How the lists are derived"** (strace misses kernel opens such as the ELF interpreter; `readlink -f` on every entry; owner layout versus runner layout). The 2.2 table has a new column "from the recording (owner layout)".
5. **Q12 / J15 stays OPEN** and is now an explicit check in E3 and E8. NEW FINDING that changes its premise: the opens of `876719` and `876672` are not `/proc` entries (see J15).
6. **The working directory** (`<scratch>/app`, holds `src/main`) is never granted; E3 checks the worker tolerates EACCES on it; note in J7. The two `.` opens in the log are, on the evidence, the hsperfdata folder, not the cwd (J15).
7. **Dependency-cache grants revised** (decision 3.6 "one by one" is replaced by container read-only grants on exact cache folders; 2.4 rule 1, table row G, never-list).
8. Kept: decisions 5 to 9 (C launcher, no passthrough, no list parser, recompile and reinstall accepted); Q2 to Q10 stand as proposed defaults; Q1 (D12) and Q11 stay with the owner.

## 0a. Changes in draft 3 (2026-12-15, after the second advisor review and read-only checks; see `O3_OWNER_PACKET.md`)

1. J1 to J9 are marked where their text goes beyond what decision 5 approved (packet section 2): J2a, J4 (missing entry skipped), J5 (exit 97, fixed line), J7 (`argv[0]`) need a yes or no.
2. Measured results of 3.10 and 3.11 folded in (section 0b). **J18 added** (the `doFirst` throw check).
3. J16 no longer carries the H12 listener (H12 is separate and unmerged).
4. Runner layout facts: `out/` is the constant `strongbox-build/out/<project>`, the worker's `java.io.tmpdir` is `strongbox-build/tmp`; a worker-only subfolder `strongbox-build/tmp/worker` is proposed (2.2a, row T-rw). Q13(c) is answered: scratch trees live under `strongbox-build/ck-run`; the `docs` and `public` entries are dropped from 2.3 (not in the ck-test tree since O1).
5. Table rows D and P are UNRECONCILED: the prototype's compiled table granted `/dev/null` read-write although the D row says it is not in the worker logs, and lacked `/dev/urandom`, `/proc/cpuinfo` and others that the D and P rows list, yet the tests passed. Nothing is frozen on the strength of that pass; E3 must trace the restricted run (Q12).
6. Section 2.3 is renamed: its lists are assertions about what the grant table must never contain, not folders to block.

## 0b. Measured since draft 2 (decisions 3.10 and 3.11; kernel 7.0.0-48, Landlock ABI 8; prototype, owner layout)

- J5: seven injected failures (ABI query `ENOSYS` and `EOPNOTSUPP`, ruleset creation `ENOSYS`, `add_rule` `EINVAL`, `restrict_self` `EPERM`, `prctl` `EPERM`, `close_range` `EPERM`): all exit 97 with a refusal line and java NOT started; the control (an unrelated failing call) starts java. A real ABI-too-low cannot be faked.
- E1: with only `executable` set the build is accepted by Gradle 9.3.1 + AGP; `javaLauncher` set explicitly to the real JDK fails loudly with the toolchain-mismatch message. E6: the worker's loopback connection works (tests pass; the probe only binds). Two Robolectric classes (9 tests) pass under the restriction with the prototype's smaller-than-recorded table.
- J18 evidence: `Test.executable` set inside `tasks.withType(Test).configureEach` was honoured and a non-throwing `doFirst` check printed `executable ok`; the THROW path was not exercised.
- **E2 is NOT proven** (the prototype logged nothing; the probe very probably ran under it, by inference only). **Q12/E3 is NOT answered** (the restricted run was not traced and ran with `-XX:-UsePerfData`). The runner layout, the timeout kill, the configuration cache and the full suite were not tried.

## 0c. Changes in draft 4 (2026-12-15; the owner told the coordinator to follow the guidance of a pasted review and to consult the advisor on doubts; the owner's answers are in `O3_OWNER_PACKET.md` section 7)

1. **Exact order of steps (section 2.1a), J5 and J6 reworded.** The draft had a contradiction: J5 said the restriction is applied last among the steps that can fail, J6 said descriptors are closed after it, and the measured injection set includes a failing `close_range`. Now: no failure at ANY step, before or after `landlock_restrict_self`, ever reaches `execve`.
2. **J6 mandates `close_range(3, ~0U, 0)`** (one call; no `close()` loop, no `/proc/self/fd` scan), so the injector of Q17 and the implementation agree.
3. **No implicit grant: `CK_JAVA_PATH` must itself be covered by `CK_RX`** (J1, 2.2a, the header contract).
4. **J4 clarified** (three boundary cases) and the open flags fixed: `openat2` with `O_PATH | O_CLOEXEC` and `RESOLVE_NO_SYMLINKS`, and NEVER `O_NOFOLLOW` (measured 2026-12-15: with `RESOLVE_NO_SYMLINKS` alone a dangling or valid symlink as the last component gives `ELOOP`, a missing path gives `ENOENT`; adding `O_NOFOLLOW` makes the last-component symlink open successfully as the link itself, which would put the rule on the link).
5. **Single-file rights spelled out** (directory-only bits give `EINVAL` for a non-directory) and `S_ISDIR` detection required.
6. **J14 reworded** (static libc and kernel headers are allowed; no third-party library, no dynamic allocation).
7. **Header contract (Q7):** an empty list is `{ 0 }`; malformed entries of the never-lists cause refusal. **Q9:** the ABI-too-low path is testable offline by building with `CK_MIN_ABI` above the kernel's value.
8. **J18** must compare with the exact canonical launcher path, and Phase C must exercise the throw path.
9. Cleanups: row C no longer says `../../out/app/...` for the runner; `sb_build.sh` pre-creates the per-run `HOME` folder.

## 1. Purpose and scope

`ck-testjvm` (name is a placeholder) is a small C program, root-owned and statically linked. Gradle's `Test` task uses it as its
executable: `<fake-java-home>/bin/java`. On every start it applies one Landlock ruleset to itself and then `exec`s the real `java`
(no fork). The Gradle test worker JVM and every process it starts inherit the restriction and cannot lift it. The restriction is
an allowlist: the ruleset handles a set of access rights and every handled right is denied on every path that has no grant.
Purpose: test code run by `ck-test` cannot read production source or documents, cannot write outside its temp folder, and
cannot reach other processes through abstract Unix sockets or signals. Scope: the test worker only. Not the Gradle client or
daemon, not owner builds, not mutation drivers, not CI. Threat model: accidental leakage by an honest agent (H11 drafts).

## 2. Statements

### 2.1 What is restricted

| # | Statement | Check |
|---|---|---|
| J1 | The restricted process and all descendants can read files, list folders and execute files only under the grant lists (RX, RO, RW below), plus the directory of the launcher's own process `/proc/<pid>`. Execution needs BOTH read and execute on the file [M]. **There is no implicit grant: `CK_JAVA_PATH` must itself be covered by `CK_RX` (the production table has it under the JDK `bin` folder; a test table must list it too).** The ELF interpreter of a dynamic program is itself an executed file and needs RX [M, this revision: a dynamic program whose interpreter folder was not granted fails to start with EACCES; granted, it runs]. | offline |
| J2 | They can create, write, truncate, delete, rename, make folders or links or other nodes only under the RW list. Outside it each fails and the target is unchanged. | offline |
| J2a | **[NEEDS OWNER YES/NO: beyond decision 5]** Reparenting (hard link or rename from one directory to another) is denied everywhere, including inside RW, because `REFER` is not handled and not granted [M: EXDEV for a cross-directory rename inside RW; EXDEV for a hard link from a denied folder; the other direction EACCES]. See Q5. | offline |
| J3 | The grant lists, the Java path, the minimum ABI and the never-lists are compile-time constants. No argument, environment variable, file or other input can change them. The launcher has no list parser and reads no configuration file. | offline + review |
| J4 | **[NEEDS OWNER YES/NO: missing entry skipped (Q2)]** A grant entry, and the Java path, that is a symlink or has a symlink in any path component causes refusal (J5). An entry that does not exist is skipped and grants nothing (Q2); **this applies only to `CK_RX`, `CK_RO` and `CK_RW`, never to `CK_JAVA_PATH` (a missing Java path refuses); the J13 checks are lexical and run BEFORE anything is opened, so a never-listed entry refuses even if it does not exist; a dangling symlink is a symlink, so it refuses (`ELOOP`), it is not a missing entry (`ENOENT`, skipped). Entries are opened with `openat2` flags `O_PATH \| O_CLOEXEC` and `RESOLVE_NO_SYMLINKS` and NEVER with `O_NOFOLLOW`: measured 2026-12-15, with `RESOLVE_NO_SYMLINKS` alone a symlink as the last component (dangling or valid) gives `ELOOP` and a missing path `ENOENT`, while adding `O_NOFOLLOW` opens the last-component symlink successfully as the link itself.** Other open errors refuse. The program under test may still reach a file THROUGH a link (for example `/etc/localtime`) when the REAL file is granted: the denial follows the file actually opened [P rows 9, 13]. | offline |
| J5 | **[NEEDS OWNER YES/NO: exit status and message fixed]** Fail closed: if the restriction cannot be applied in full, nothing is started. Conditions: Landlock ABI below the constant minimum (6); ABI query fails; ruleset creation, any rule addition, `PR_SET_NO_NEW_PRIVS`, `landlock_restrict_self` or `close_range` fails; any entry is refused by J4 or J13; the final `exec` fails. Exit status 97, one fixed line on stderr starting `ck-testjvm: refused:`, nothing on stdout. No failure at ANY step of 2.1a, before or after `landlock_restrict_self`, ever reaches `execve`; a failure after the restriction (steps 7 and 8) exits 97 as well. | offline (injection); review (real low ABI) |
| J6 | All descriptors above 2 are closed before `exec` by ONE call `close_range(3, ~0U, 0)` (no `close()` loop, no scan of `/proc/self/fd`), made AFTER `landlock_restrict_self` (section 2.1a); it also drops the ruleset descriptor. The grant descriptors were closed at once after each `add_rule`. If `close_range` fails, nothing is started (J5). Descriptors 0, 1, 2 pass unchanged. Reason: a descriptor opened before the restriction stays readable [P row 11]. | offline |
| J7 | **[NEEDS OWNER YES/NO: `argv[0]` is replaced (Q3)]** `argv[1..]`, the whole environment, the working directory, stdin, stdout, stderr and the umask pass through unchanged. The exit status and any death by signal are those of Java, because the launcher does not fork (pid unchanged is by construction, not measured). `argv[0]` given to Java is the constant Java path (Q3). The working directory is `<scratch>/app` (it holds `src/main`) and is NEVER granted: opening it fails with EACCES, while `getcwd` and a relative path through it to a granted file work [M, this revision: `open("../../granted/f")` OK, `open(".")` EACCES]. Whether the worker tolerates that is checked in E3. | offline + live |
| J7a | The launcher prints NOTHING to stdout, ever, on success or refusal. Gradle parses the probe's stdout. | offline |
| J8 | If the configured launcher is missing or cannot start, no `ck-test` test runs. | live |
| J9 | The ruleset handles `LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET` and `LANDLOCK_SCOPE_SIGNAL`. A restricted process cannot connect to an abstract Unix socket created outside its restriction and cannot signal a process outside it [M: connect gives EPERM, `kill` gives EPERM; unrestricted control succeeds]. Inside the restriction both work. | offline |
| J10 | NO PASSTHROUGH. Every invocation is restricted, including Gradle's JDK probe `<home>/bin/java -Xmx32m -Xms32m -cp . <Probe>`. The launcher does not look at its arguments at all. There is no detection, no `-version` special case, no `@argfile` special case. The probe runs with cwd `<gradle-home>/.tmp/tmp-jvm<N>probe` and loads its class from `.`; the `@argfile` is `<gradle-home>/.tmp/gradle-worker-classpath<N>txt`. Both are covered by a READ-ONLY grant on `<gradle-home>/.tmp` (category G-tmp). Nothing recorded writes there [R: the probe's strace shows writes only to `/tmp/hsperfdata_*` and `/proc/self/coredump_filter`], so it is NOT a write grant. The probe's argument vector is fixed by Gradle, so `-XX:-UsePerfData` cannot reach it: whether the probe tolerates a denied `/tmp/hsperfdata_*` is checked in E2. | offline + live |
| J11 | `PR_SET_NO_NEW_PRIVS` is set before the restriction and stays set in Java [M]. | offline |
| J12 | Handled rights (the ruleset's handled set): read file, read dir, execute, write file, remove dir, remove file, make char, make dir, make reg, make sock, make fifo, make block, make sym, truncate; plus the two scopes of J9. Not handled: `REFER` (J2a), `IOCTL_DEV`, and all network rights. Unhandled network is ACCEPTED: loopback TCP works [M], and so do external TCP and pathname Unix sockets in any folder [M: connect to a pathname socket in a denied folder succeeded]. | offline (loopback, pathname socket); review |
| J12a | With `EXECUTE` handled, a file can be started only from a folder granted RX. Mapping a library with `dlopen` needs only read, so a library in a read-only grant loads [M]. Execute is "optional hardening" in the brief; this draft proposes handling it (Q6). | offline |
| J13 | **Two compiled-in never-lists.** (a) CONTAINER entries: a folder that legitimately holds granted folders below it. A grant (any list entry, or the Java path) is refused if it EQUALS a container entry or is an ANCESTOR of one; a grant BELOW a container entry is allowed. (b) SUBTREE entries: nothing at or under them may ever be granted. A grant is refused if it EQUALS a subtree entry, is an ANCESTOR of one, or lies BELOW one. `/` is always an implicit container entry, whatever the table says: only a grant of `/` itself is refused. Comparison is on whole path components (`/a/denyx` is neither equal nor below `/a/deny`). Entries must be absolute, normalised (no `.`, `..`, empty component, trailing slash), else refusal. Entries of both lists are the exact absolute paths of the chosen layout (section 2.3 gives the names). Purpose: catch a build or list change that puts source or shared state into a grant, without making every legal grant illegal. | offline + review |
| J14 | The launcher creates no file, writes no log, opens no network socket and runs no program except the final `exec`. Its source uses the static C/POSIX library and the Linux kernel headers (`<linux/landlock.h>`, `<linux/openat2.h>`) only: no third-party library, no `malloc`, `calloc` or `realloc`; the Landlock calls are raw `syscall(2)` calls (no libc wrapper exists). Static build; not `-nostdlib`. | review (+ offline for no file) |
| J15 | `/proc/self` is a symlink [M], so J4 would refuse it. The launcher therefore grants `/proc/<its own pid>` (found with `getpid`), read and list, no other `/proc` path except the named files in the table. After `exec` the pid is unchanged, so the grant stays valid [M: `/proc/self/status` readable, `/proc/1/cmdline` denied]. Children read only their own `/proc/<their pid>`, which is not granted. **What the recording shows (and does not):** [R] the JVM (pid 877420; 877406 was strace) read its own `/proc/877420/{stat,maps}`, `/proc/self/{cgroup,mountinfo}`, listed `/proc/self/fd`, read `/proc/877468/stat` of a CHILD (denied under J15), and OPENED `/proc/self/coredump_filter` for READ-WRITE (a write: denied, since own-pid is read-only). [R] The opens of `876719` (the Gradle daemon) and `876672` (probably the client) are NOT `/proc` entries: they are bare relative names, logged immediately after `opendir("/tmp/hsperfdata_vboxuser")` and `openat(".")`, i.e. the JVM's cleanup of stale perf-data files named by pid (the same pattern creates its own `877420` there). The two `.` opens are, on the same evidence, that folder and not the worker's cwd (inference from order; strace `%file` does not show `fchdir`). With `-XX:-UsePerfData` (J16) none of it should happen [U]. Whether the JVM tolerates the denied opens (child `/proc/<pid>/stat`, `coredump_filter`, `/proc/self/fd`, and any other-pid entry) is NOT known: E3 and E8 test it, Q12 stays open. | offline; live (E3, E8) |
| J16 | **INIT-SCRIPT PREREQUISITES (Gradle side, not launcher behaviour; LIVE + review).** One root install of `redirect-build.init.gradle` carries, together, (1) `Test.executable = <fake-java-home>/bin/java`, (2) the J18 check, and (3) for the test worker (the H12 listener is NOT part of this install: H12 is separate, unmerged and local only): `-Djna.tmpdir=<T>` (JNA otherwise extracts into `~/.cache/JNA/temp`), a per-run HOME and `-Duser.home` pointing into `<T>` (not the shared `strongbox-build/ck-home`), `TMPDIR=<T>` in the worker environment (libffi writes `/tmp/ffi*`), `-XX:-UsePerfData` (otherwise `/tmp/hsperfdata_<user>/<pid>`), and Robolectric offline: `-Drobolectric.offline=true -Drobolectric.dependency.dir=/opt/ck-robolectric` (the android-all jar already lies there; the recording shows it read from `~/.m2` and the worker created `~/.robolectric-download-lock`). `<T>` is the worker's per-run `java.io.tmpdir`. | live + review |
| J17 | Why J16: with it the restricted worker needs NO write grant outside `<T>`. Without it, the worker would need RW on the shared HOME (`strongbox-build/ck-home`) and on `/tmp`, which persist between runs and would reopen the persistence channel (A3/H3, N8/N9); J13 forbids those grants. Not tested: whether the recorded HOME, `/tmp` and `/proc/self` writes really disappear (E12); whether Robolectric offline writes the lock file anyway [U]. | live |
| J18 | **(NEW in draft 3; Gradle side, not launcher behaviour; NEEDS OWNER YES/NO.)** The production init script ends the `Test` configuration with a `doFirst` check that THROWS if `Test.executable` is not the launcher. The check compares for EXACT equality with the canonical launcher path (no prefix or name match). It turns an executable that was silently overwritten (part of L8) into a visible failure. Measured: the property survives and a non-throwing check prints `executable ok` (3.11 item 2); the throw path is untested, and Phase C MUST exercise it (overwrite `executable` on purpose and see the build fail). Ties to D12. | live + review **Changes that REQUIRE rerunning the live probe (D12 (b) rests on this list): a Gradle upgrade; an AGP bump (`dependabot.yml` exists, so these arrive); a JDK change; any change of the init script; a reinstall of the launcher or of the fake java home; a change of the grant table.** | live + review |

### 2.1a Order of steps (draft 4; the sheet and the injector depend on it)

| Step | Action | On failure |
|---|---|---|
| 1 | `getpid`; query the Landlock ABI (`landlock_create_ruleset(NULL, 0, VERSION)`); the ABI must be at least `CK_MIN_ABI` | refuse |
| 2 | Lexical validation of every table entry and of `CK_JAVA_PATH` (absolute, normalised, J13 never-lists). **Also lexical: `CK_JAVA_PATH` must be equal to, or lie below, an entry of `CK_RX`; otherwise refuse (no implicit grant; without this check the `execve` of step 8 would fail with `EACCES`, which also ends in exit 97, but later).** No file is opened yet, so a forbidden or malformed entry refuses even if the path does not exist | refuse |
| 3 | Create the ruleset (handled rights and scopes, J12) | refuse |
| 4 | (a) `CK_JAVA_PATH`: open with the same `openat2` flags as below, require `S_ISREG`, refuse on ANY error (including `ENOENT`), close it, and add **no rule for it** (it runs because step 2 proved a `CK_RX` entry covers it). (b) `/proc/<pid>` (path built at run time from the `getpid` of step 1; J15; step 2's lexical checks apply to it too, it lies below the `/proc` container): open with the same flags, directory RO mask, `add_rule`, close. (c) For each entry of `CK_RX`, `CK_RO`, `CK_RW`: `openat2(AT_FDCWD, path, { O_PATH \| O_CLOEXEC, RESOLVE_NO_SYMLINKS })` (never `O_NOFOLLOW`); `ENOENT` skips the entry (J4); any other error (including `ELOOP`, a symlink in any component or as the last one) refuses; `fstat`; `S_ISDIR` selects the rights mask (2.2a); `landlock_add_rule`; close the descriptor at once | refuse |
| 5 | `prctl(PR_SET_NO_NEW_PRIVS, 1)` | refuse |
| 6 | `landlock_restrict_self` | refuse |
| 7 | `close_range(3, ~0U, 0)` (drops the ruleset descriptor and anything inherited) | refuse |
| 8 | `execve(CK_JAVA_PATH, argv, environ)` with `argv[0] = CK_JAVA_PATH` | refuse |

**Time-of-check gap (accepted, recorded):** step 8 resolves `CK_JAVA_PATH` again after the checks of step 4. Swapping the file between them needs write access to the launcher's folder, which is root-owned and not writable by `ckrunner` (section 4); and a swapped file still has to lie in a folder granted RX, or the `execve` fails with `EACCES` and the run exits 97. Not defended further.

A failure at step 7 or 8 leaves a process that is already restricted; it exits with status 97 and never started Java. Closing the ruleset descriptor before step 6 is wrong (measured: it made the first prototype build fail at `restrict_self`).

### 2.2 How the lists are derived

The recording (3.9) is evidence, not the list. Rules for turning it into the constants:

1. **strace `%file` does not show the kernel's own opens.** In particular the ELF INTERPRETER (`/lib64/ld-linux-x86-64.so.2`) and what it loads are missing. Derive category X also with `readelf -l` (interpreter) and `readelf -d` (NEEDED, RPATH) on `java`, `lib/jspawnhelper`, `/usr/sbin/ldconfig` and the shared libraries, recursively. [R, this revision, owner JDK] both `java` and `jspawnhelper` request `/lib64/ld-linux-x86-64.so.2`; `java` has RPATH `$ORIGIN:$ORIGIN/../lib` and NEEDED `libjli.so libpthread.so.0 libdl.so.2 libc.so.6`; `jspawnhelper` NEEDED `libc libdl libpthread librt libm`; `ldconfig` shows no NEEDED entries. Without an RX grant on the interpreter's real file nothing starts (J1 [M]).
2. **Every entry is checked with `readlink -f`**, because J4 refuses links; the grant is the REAL path, the program may keep using the link. Links seen on this machine: `/etc/localtime` -> `/usr/share/zoneinfo/Etc/UTC`, `/sbin/ldconfig` -> `/usr/sbin/ldconfig`, `/lib` -> `/usr/lib`, `/bin` -> `/usr/bin`, `/lib64/ld-linux-x86-64.so.2` -> `/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2`, `libstdc++.so.6` -> `libstdc++.so.6.0.35`, `/media/temp_storage/cktools` -> `/opt/cktools` (all checked this revision). The runner's `JAVA_HOME=/media/temp_storage/cktools/jdk` therefore must become `/opt/cktools/jdk` (checked: `readlink -f` gives itself).
3. **Layout.** The recording used the OWNER layout (HOME `/home/vboxuser`, JDK `~/toolchain/jdk`, Gradle home `gradle-home-owner`, `~/.m2`). The runner layout differs (HOME `strongbox-build/ck-home`, JDK `/opt/cktools/jdk`, `strongbox-build/gradle-home`, `/opt/ck-robolectric`, shared `strongbox-build/tmp`). Two ways: (A) a runner-layout recording as `ckrunner` (needs root); (B) map the list from the owner layout and let E3 plus E10 prove it. Proposal: B first, A only if E3 shows a missing grant that mapping cannot explain. Either way the owner reviews the final list.
4. A recording covers the files the two tests touched. A missing grant shows as a visible EACCES (2.4 rule 6); every added path is reviewed.

### 2.2a The constant grant lists (CATEGORIES; candidates from the recording, owner layout)

Nothing in column 4 is frozen; each entry still needs the `readlink -f` check on the runner layout. **Runner layout: TO BE FIXED** for every row.

| Cat | Rights | What goes here | From the recording (owner layout), CANDIDATES, link-check pending |
|---|---|---|---|
| JAVA | exec by launcher | the real `java` binary | `/home/vboxuser/toolchain/jdk/bin/java`; runner `/opt/cktools/jdk/bin/java` (link-free, checked) |
| X | RX | JDK tree; dynamic loader and libraries; programs the worker runs | JDK: `<jdk>/lib`, `<jdk>/conf`, `<jdk>/bin`, `<jdk>/release` (e.g. `lib/jspawnhelper`, `lib/server/{libjvm.so,classes.jsa}`, `lib/modules`, `lib/tzdb.dat`); NOT in the recording: `/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2` (from `readelf`); recorded: `/usr/lib/x86_64-linux-gnu/{libc.so.6,libdl.so.2,libgcc_s.so.1,libm.so.6,libpthread.so.0,librt.so.1,libstdc++.so.6.0.35}`; exec: `/usr/sbin/ldconfig` (JNA's lookup; its failure may be tolerated [U]) |
| S | RO, single files | named system files | `/etc/ld.so.cache`, `/etc/nsswitch.conf`, `/etc/passwd`, `/usr/share/zoneinfo/Etc/UTC` (real file behind `/etc/localtime`), `/usr/lib/locale/locale-archive` |
| D | read (+write on the file) | devices | recorded: `/dev/random`, `/dev/urandom` (read). `/dev/null` and `/dev/tty` do NOT appear in the worker logs. **UNRECONCILED (draft 3): the prototype's compiled table granted `/dev/null` read-write and lacked `/dev/random` and `/dev/urandom`; decide after the E3 trace** |
| P | RO, single files | **UNRECONCILED (draft 3: the as-run prototype table lacked the entries below and the tests still passed; decide after the E3 trace)** named `/proc` and `/sys` files beyond own `/proc/<pid>` | `/proc/{cpuinfo,meminfo,stat,net/if_inet6}`, `/proc/sys/kernel/random/boot_id`, `/proc/sys/vm/overcommit_memory`, `/sys/devices/system/cpu/{online,possible}`, `/sys/kernel/mm/hugepages`, `/sys/kernel/mm/transparent_hugepage/{enabled,hpage_pmd_size}`, `/sys/fs/cgroup/cgroup.controllers`. The `cpu.max`/`memory.max` files lie under `user.slice/user-1000.slice/session-2.scope`: a login-session name, NOT constant, so it cannot be a compile-time entry; E3 checks the JVM tolerates their denial (container probing) |
| G-dep | RO (container grant) | dependency jars | `<gradle-home>/caches/modules-2/files-2.1` (about 70 jar folders seen) |
| G-trf | RO (container grant) | transformed artifacts | `<gradle-home>/caches/9.3.1/transforms` (about 130 `<hash>/transformed` seen); the `9.3.1` component changes with a Gradle upgrade |
| G-wm | RO | worker jar | `<gradle-home>/caches/9.3.1/workerMain` |
| G-dist | RO | Gradle's own libraries on the worker classpath (35 files) | `<gradle-home>/wrapper/dists/gradle-9.3.1-bin/<hash>/gradle-9.3.1`; `<hash>` and `9.3.1` are path components that change with a Gradle upgrade (the hash must be read once and written into the constant) |
| G-tmp | RO | the probe's working folder and the `@argfile` (J10) | `<gradle-home>/.tmp` (holds `tmp-jvm<N>probe`, `gradle-worker-classpath<N>txt`; other runs' argfiles are visible too: a class path listing, accepted) |
| C | RO | compiled classes, merged resources, test config under shared `out/` | `<out>/app/intermediates/` subfolders seen: `built_in_kotlinc/debugUnitTest/compileDebugUnitTestKotlin/classes`, `compile_and_runtime_r_class_jar/debug/processDebugResources`, `runtime_app_classes_jar/debug/bundleDebugClassesToRuntimeJar`, `apk_for_local_test/debugUnitTest/packageDebugUnitTestForUnitTest`, `unit_test_config_directory/debugUnitTest/generateDebugUnitTestConfig/out/com/android/tools`, `packaged_manifests/debugUnitTest/processDebugUnitTestManifest`; `assets/debug/mergeDebugAssets` is named in `test_config.properties` but not opened in the recording. Folders, not per-class files: only two test classes ran. Owner layout: reached by the relative path `../../out/app/...` (works through a denied cwd [M]). Runner layout (draft 3, read from `redirect-build.init.gradle`): the constant absolute path `/media/temp_storage/strongbox-build/out/app/intermediates/...` |
| R | RO | Robolectric offline inputs | runner `/opt/ck-robolectric` (holds `android-all-instrumented-16-robolectric-13921718-i7.jar`); owner layout read it from `~/.m2/repository/org/robolectric/android-all-instrumented/16-robolectric-13921718-i7/` |
| T-rw | RW | the worker's `java.io.tmpdir` ONLY, and the per-run HOME/JNA/`TMPDIR` folders below it (J16) | owner `/media/temp_storage/o3-exp/tmp` (junit, resource-loader, robolectric-*, libconscrypt, about 440 write paths); runner: the constant `/media/temp_storage/strongbox-build/tmp` is today also the Gradle JVM's `TMPDIR` and is wiped and recreated by `sb_build.sh` per run. **Draft 3 proposal: a worker-only constant subfolder `strongbox-build/tmp/worker`** (created by `sb_build.sh`, which also pre-creates the per-run `HOME` folder `tmp/worker/home`, because some tools assume `$HOME` exists; set as `java.io.tmpdir` by the init script), so the grant is that subfolder only |

Right sets: RX = read file + read dir + execute. RO = read file + read dir. RW = RO + write file, remove dir/file, make
(char, dir, reg, sock, fifo, block, sym), truncate. A single-file entry gets only the rights that make sense for a file: **RX = `READ_FILE | EXECUTE`; RO = `READ_FILE`; RW = `READ_FILE | WRITE_FILE | TRUNCATE`**. The launcher must detect `S_ISDIR` (after the `O_PATH` open, `fstat`) and apply the directory masks only to directories: Landlock returns `EINVAL` when a directory-only right (`READ_DIR`, `MAKE_*`, `REMOVE_*`) is passed for a regular file or a device such as `/etc/passwd` or `/dev/null`. (The throwaway prototype already did this: `if (!S_ISDIR(st.st_mode)) rights &= FILE_OK;`.)

**The dependency-cache tradeoff (owner green-lit, replaces decision 3.6 "one by one").** Listing every jar and `transforms/<hash>` folder adds no protection, because every such folder is equally writable by `ckrunner` (A3) and holds only public artifacts, while the hashes change with every dependency or AGP bump (`.github/dependabot.yml` exists) and each bump would force a recompile and a root reinstall. The container grants above keep exactly the folders the recording showed and never the whole `gradle-home`, `daemon/`, `native/` or `kotlin-profile/`.

The test-build hook (proposal, Q7): the constants live in one header `ck_grants.h`. A build with
`-DCK_GRANT_HEADER='"/abs/table.h"'` includes that header instead. The header defines `CK_JAVA_PATH` (string), `CK_MIN_ABI`
(number), and the list macros `CK_RX`, `CK_RO`, `CK_RW`, `CK_NEVER_C` (container entries) and `CK_NEVER_S` (subtree entries), each a brace initializer of string literals ending in `0`.
Contract for the sheet: an EMPTY list is written `{ 0 }` (the sentinel alone) and must be valid; `CK_JAVA_PATH` must also appear in `CK_RX` (no implicit grant); a malformed entry of `CK_NEVER_C` or `CK_NEVER_S` (relative, not normalised) makes the launcher refuse (J5); a test may define `CK_MIN_ABI` above the kernel's ABI (for example 999) to exercise the real ABI-too-low refusal path offline (Q9); only the production value (6) stays a review item. The production build command has no `-D`. This hook exists only at compile time; no run-time input can select a table.

### 2.3 What the grant table must never contain (assertion lists, J13; a guard on what may be granted, not a list of folders to block)

Exact absolute paths are fixed with the lists; names below are the layout names.

**CONTAINER entries** (a grant equal to or above them is refused; grants below are the normal case): `/`, `/media`, `/media/temp_storage`, `strongbox-build`, `gradle-home`, `out/app`, `/proc`, `/etc`, `/home`, `/tmp`, `/var`.
Why each is a container: the legal grants live below them (`gradle-home/caches/...`, `out/app/intermediates/...`, `/proc/<pid>`, `/etc/passwd`, `strongbox-build/tmp`). Granting the container itself would hand over daemon logs, Kotlin incremental caches, other processes' `environ`, the shared HOME.

**SUBTREE entries** (equal, above or below is refused): `strongbox-build/ck-run` (scratch trees live there: `prepare_tree` makes them with `mkdtemp(dir=<build>/ck-run)`, so this one entry covers every `app/src/main` below a scratch tree; `docs` and `public` are not in the ck-test tree since O1), `strongbox-build/results`, `sbx/logs`, `out/app/reports`, `out/app/test-results`, `gradle-home/daemon`, `gradle-home/native`, `gradle-home/kotlin-profile`. Proposed addition, NOT in the owner's list: `strongbox-build/ck-home` (the shared HOME, J17). Also by rule outside the lists: the launcher's own folder and the fake java home must not be writable (section 4).

Worked examples (container `C`, subtree `S`): grant `gradle-home/caches/modules-2/files-2.1` is below container `gradle-home`: allowed. Grant `gradle-home`: refused (equal). Grant `strongbox-build`: refused (ancestor of `ck-run` and of `gradle-home`). Grant `gradle-home/daemon/x`: refused (below subtree). Grant `gradle-home/daemonx`: allowed (not a component match). Grant `/`: refused. Grant `/etc/passwd`: allowed.

### 2.4 Narrowness rules (decision 6, 3.6, revised)

1. Grant the exact CACHE folders the recording showed (G rows) and the `intermediates/` class folders by category, never `gradle-home` as a whole, never `out/app`, never `daemon/`, `native/`, `kotlin-profile/`. Per-artifact grants are NOT used (tradeoff above).
2. `/proc/<own pid>` plus named files only. Other `ckrunner` processes' `environ` and `cmdline` stay denied.
3. `/etc`: single files only.
4. `app/src/test` is NOT granted at the start. Add it only if the recording run shows a need (the worker needs test classes, probably not test sources).
5. The same lists serve both the Gradle probe and the real worker (J10). If the probe needs a path the worker does not, it is added and the owner sees it.
6. A missing grant makes a test fail with an access error (visible). That is the intended failure direction.
7. Only `<T>` is writable (T-rw). A recorded write outside `<T>` is fixed in the init script (J16), never by a write grant.

## 3. What the launcher does NOT enforce

| # | Not enforced | Source |
|---|---|---|
| L1 | Bytecode of production classes is readable (they must be loadable). | SPEC 2 |
| L2 | Reflection and in-process access. | SPEC 2 |
| L3 | Output channels: messages, test names, counts, timing (H10). | SPEC 2 |
| L6 | Existence and metadata of a denied path: `stat` works [P row 5], an open of a missing file in a denied folder gives ENOENT, not EACCES [P row 4]. | SPEC 2 |
| L7 | State in the granted class and jar folders (stale or planted files, stale hidden test classes). Landlock cannot subtract. O2 removes it. The container cache grants widen this to every cached artifact; they are all `ckrunner`-writable anyway (A3). | SPEC 2 |
| L8 | A restriction that is silently not applied (init script replaced, toolchain `javaLauncher` wins). The launcher cannot detect that it was not used. | SPEC 2 |
| N-a | Network: loopback TCP, external TCP, pathname Unix sockets [M]. A helper process outside the domain that answers requests can read files for the test (L4, N6, N7). O2 only. | J12 |
| N-b | Device ioctls (`IOCTL_DEV` not handled), `ptrace` and other mechanisms outside Landlock [U]. | J12 |
| N-c | Anything inside the granted lists: class, resource and jar contents, the temp folder. | by design |
| N-d | Processes of the same domain among themselves (they may signal and connect to each other). | J9 |

**L8 and D12, an owner decision, not decided here.** Choose (a) a per-run canary that the runner adds to every `ck-test` run
and that withholds results if it fails or is absent (detects drift, not a hostile test, which could forge its result file), or
(b) accept L8 and run the live probe (sheet Part C) after every toolchain or init change. Related: the existing hygiene test
`ProductionSourceHygieneTest` (reads `src/main/java`) would be green under a restriction only if the restriction were absent (3.7); it could be a free canary in owner runs [U].

## 4. Install facts (steps written later)

- The binary is `root:root`, mode 755, statically linked, in a root-owned folder that `ckrunner` cannot write.
- The source (`ck_testjvm.c`, `ck_grants.h`), the exact build command and the sha256 of the binary are recorded at install; the owner builds as root and compares. Build command placeholder: `gcc -O2 -static -Wall -Wextra -o ck-testjvm ck_testjvm.c`. Reproducibility of the build is [U].
- The fake java home is a symlink farm of the real JDK with `bin/java` replaced by the launcher binary. Its folders are root-owned and not writable by `ckrunner` (else the launcher could be swapped).
- ONE root install of `redirect-build.init.gradle` (root-owned) carries `Test.executable`, the J18 check and the J16 prerequisites together (not the H12 listener). A changed grant means recompile and root reinstall; a Gradle upgrade changes the G-trf, G-wm and G-dist paths, so it also means recompile and reinstall.
- Install steps, sudo lines, rollback: **written later**, when the design is frozen (3.5 item 6).

## 5. Bounded real experiment (LIVE, owner-run, separate from offline tests)

Prerequisite R0, the recording run: DONE once in the owner layout (3.9). Open: the layout mapping (2.2 rule 3). Then, with the launcher built from the
frozen lists, no step below may rely on an unrestricted call:

| Step | What is checked |
|---|---|
| E1 | Gradle 9.3.1 accepts `<fake-java-home>/bin/java` as `Test.executable` and AGP's unit-test task does not override it with a `javaLauncher` (no `validateExecutableMatchesToolchain` error; L8). Whether Gradle also wants `lib/`, `release` or `bin/javac` in the home [U]. (The owner-layout recording already showed acceptance of a wrapper, 3.9.) |
| E2 | The JDK probe passes UNDER the restriction: Gradle parses the probe's stdout correctly; its cwd and `@argfile` come from the G-tmp read grant (J10); the probe tolerates a denied `/tmp/hsperfdata_*` (its argument vector cannot carry `-XX:-UsePerfData`) and prints nothing extra to stdout; the probe reports the real `java.home`, and Gradle accepts that (fake home versus real home [U]). |
| E3 | The worker command line with `@argfile` and its stdin config works under the same constant grants (M1 to M4: load classes, Robolectric offline, libsodium from tmp, results back). Explicit tolerance checks: (a) the JVM tolerates EACCES on opening its working directory `<scratch>/app` (J7); (b) it tolerates the denied opens of other processes' entries, i.e. the daemon's and client's (`876719`, `876672` in the recording; on the evidence hsperfdata names, J15), the child's `/proc/<pid>/stat`, `/proc/self/coredump_filter` (read-write) and the `cpu.max`/`memory.max` files; (c) with `-XX:-UsePerfData` no `/tmp/hsperfdata_*` access is attempted (strace of the restricted worker). |
| E4 | The worker really is restricted: the Part C probe test fails to read the denied targets and to write outside tmp. |
| E5 | A timeout kill from outside ends the worker and leaves no stray process (H1, H5). |
| E6 | The worker's loopback connection to Gradle works. |
| E7 | The worker, or a library, does not need a cross-directory rename or hard link inside tmp (J2a, Q5). |
| E8 | Children of the worker (`jspawnhelper`, `ldconfig`, anything it starts) still run; whether a child needs its own `/proc/<pid>` (J15) is seen here; the same tolerance checks as E3(b) for each child, in particular a child reading another pid's `/proc` entry. |
| E9 | Full suite pass/fail equals the unrestricted owner run (M5); `ProductionSourceHygieneTest` listed as an explained difference. |
| E10 | The same through the real path as `ckrunner` via `ck-run-gradle`, after install, in the RUNNER layout (this is the proof of the mapped list, 2.2 rule 3). J8: break the launcher on purpose, the run stops. |
| E11 | The wrapper adds `--no-configuration-cache` itself (read in `ck-run-gradle`), so the configuration-cache variant is not needed unless that changes. |
| E12 | J16 works: a restricted run under strace shows NO write or create outside `<T>` (no `~/.cache/JNA`, no `~/.robolectric-download-lock`, no `/tmp/ffi*`, no `/tmp/hsperfdata_*`), Robolectric reads the android-all jar from `/opt/ck-robolectric` and nothing from `~/.m2`, and the init script is the only root-owned file that sets all of it. |

## 6. Questions for the owner

1. **D12 (L8):** per-run canary, or accept L8 plus a live probe after each toolchain or init change?
2. **Missing grant entry:** skip silently (proposed: shrinks the grant, tests fail visibly), or refuse to start?
3. **`argv[0]`:** pass the constant real Java path (proposed). Java finds its libraries from its own path, so the real path is safer than the fake one.
4. **Stderr:** one fixed line, or the fixed prefix plus a short reason token? Proposed: prefix plus token from a closed set, tests assert only the prefix.
5. **REFER (J2a):** keep unhandled (denies every cross-directory rename and hard link, even in tmp), or handle and grant it on RW only? Safe in principle because a source with no REFER cannot be moved in [M: a rename from a denied folder fails with EACCES either way]. Decide after E7.
6. **EXECUTE (J12a):** handle it (proposed; exec only from RX folders) or leave unhandled?
7. **Test hook:** is a compile-time header hook for the test table acceptable in the production source? Alternative: tests use a source copy with the table text replaced (the writer then needs the table's source format).
8. **Java path symlink:** apply J4 to the Java path too (proposed)?
9. **Real ABI-too-low** cannot be faked offline (a seccomp filter can fail a call, not change the returned version). Accept a review item plus the `CK_MIN_ABI` test constant?
10. **Closed standard descriptors:** if the caller closed 0, 1 or 2, behaviour is unspecified; accept?
11. **Install:** who writes the sudo steps and when (3.5 item 6)? Reproducibility of the binary build is not established.
12. **STILL OPEN. Does the grant of `/proc/<pid>` satisfy the JVM?** Known [R]: own `/proc/<pid>/{stat,maps}`, `/proc/self/{cgroup,mountinfo,fd}` fit; a child's `/proc/<pid>/stat` and a read-write open of `/proc/self/coredump_filter` do NOT; the daemon and client opens were mis-read as `/proc` entries and are hsperfdata names (J15). Unknown: whether the JVM survives the denials. Answer only by E3 and E8.
13. **Never-list (J13):** (a) approve the two kinds (container, subtree) and the entry names of 2.3; (b) add `strongbox-build/ck-home` as a subtree entry (proposed by the drafter, not in your list); (c) ANSWERED in draft 3: scratch trees live under `strongbox-build/ck-run` (one subtree entry); (d) accept that `/` is hard-wired as a container entry, so a table cannot grant `/`.

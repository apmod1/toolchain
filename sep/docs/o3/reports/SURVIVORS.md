# Survivors: verdicts for the 19 undetected mutants

Basis: `O3_SPEC.md` and `src/ck_testjvm.c` only. I built the original and the mutants with a test header (`-DCK_GRANT_HEADER`) and ran the witnesses marked "RUN" on this machine (Linux 7.0, Landlock ABI 8, uid 1000). The other witnesses come from reading the code and the spec.

Test setup used for every RUN witness:
- A static helper program `prog` is the stand-in for java: `CK_JAVA_PATH` is a copy of it in an RX folder.
- Table: `CK_RX {rxdir}`, `CK_RO {rodir, "/dev/null"}`, `CK_RW {rwdir}`, `CK_MIN_ABI 1`, `CK_NEVER_C {"/", "/proc"}`, `CK_NEVER_S {"/nonexistent/deny"}`.
- `prog` prints what it observes.

Grouping: m09, m19, m21, m25, m29, m34, m49, m70, m92 and m93 are A. m15, m46, m47, m79, m80, m81, m89 and m90 are B. m45 is B in its plain form, with an injection witness. In m45, m46 and m47 the launcher's own step can only be made to fail by fault injection (or a kernel without Landlock), and the spec names injection only in J5's test tag ("offline (injection)"), so I count it as something the spec does not specify in detail.

## m09-nnp-after-restrict: (A) WITNESS, conditional on the caller's privilege
- Input: any valid table, for example the one above. The launcher starts as an unprivileged process (no `CAP_SYS_ADMIN`) that does NOT already have no_new_privs set. Argument: `args`.
- Original: step 5 sets no_new_privs, then `restrict_self` succeeds. Java runs and exits 0.
- Mutant: `restrict_self` runs first. The kernel requires no_new_privs or `CAP_SYS_ADMIN` for it, so it fails with EPERM. The mutant prints `ck-testjvm: refused: restrict-self` and exits 97 without starting Java.
- Spec: 2.1a puts step 5 before step 6, and J11 says no_new_privs is set before the restriction. The offline tag says "no root".
- Not run: this sandbox's shell already has `NoNewPrivs: 1`, which is inherited, so original and mutant behave the same here. The suite must start the launcher from a process without that flag (for example a fresh `setpriv --no-new-privs` is the opposite of what is needed). The kernel behaviour is from my knowledge of Landlock, not from the spec. With root or an inherited flag the mutant is equivalent.

## m15-java-not-regular-ignored: (B) NO WITNESS beyond the stderr token
- If the Java path is a directory, FIFO or device, the original refuses at step 4a (97). The mutant goes on and `execve` fails with EACCES, because `execve` only accepts regular files. It then exits 97 through `refuse("exec")`.
- Exit status, stdout and stderr prefix are the same. The files are unchanged, because the launcher creates none.
- Sentences relied on: J5 ("the final `exec` fails" → 97; "No failure at ANY step … ever reaches `execve`") and 2.1a step 8. Q4 and 4.15 say the reason token comes from a closed set and "tests assert only the prefix". The spec does not say which token goes with which condition.
- The only difference is the token: `java-not-regular` against `exec`. A suite that checked tokens would see it, but the spec does not make the token a contract.

## m19-proc-missing-skipped: (A) WITNESS, environmental (not run, I could not create the namespace here)
- Input: valid table. The launcher runs where `/proc/<getpid()>` does not exist, for example in a mount namespace with no `/proc` mounted, or in a pid namespace with the parent's `/proc` still mounted. The open then gives ENOENT.
- Original: step 4(b) refuses (`entry-open`, exit 97, prefix on stderr, Java not started).
- Mutant: ENOENT is skipped and Java starts. Its exit status is Java's, and `/proc/self` is unreadable.
- Spec: 2.1a step 4(b) ("open … add_rule, close"; failure column: refuse) and J15 (the grant is mandatory). Step 4(c) skips ENOENT only for the `CK_RX`, `CK_RO` and `CK_RW` entries; J4 says so.
- Needs a way to hide `/proc`, which needs a namespace (root or user-namespace rights). The spec offline tag says "no root". `unshare -Urm` failed in this sandbox. For an unprivileged suite there is no witness.

## m21-proc-writable: (A) WITNESS (RUN)
- Input: the table above; `prog proc`, which opens `/proc/self/coredump_filter` with `O_WRONLY`.
- Original: `open` returns -1, errno 13 (EACCES).
- Mutant: `open` returns fd 3. The launcher gives `/proc/<pid>` the RW mask.
- Spec: J15 ("read and list, no other `/proc` path") and the recording note that the `coredump_filter` write is denied "since own-pid is read-only". J2: writes only under the RW list.

## m25-rw-gets-exec: (A) WITNESS (RUN)
- Input: a regular executable file `rwdir/copy` (a static program, mode 755) in the RW folder, which is not in the RX list. `prog exec <rwdir>/copy` calls `execv` on it.
- Original: `execv` fails with errno 13 (EACCES). The helper prints `exec errno 13`.
- Mutant: the copy runs. The helper's `execv` does not return, and the new image's output replaces it.
- Spec: J12a ("a file can be started only from a folder granted RX") and J1 (execute only under the RX lists). Any program the helper creates in RW and then starts shows the same difference.

## m29-rw-lacks-truncate: (A) WITNESS (RUN)
- Why it matters: `FS_HANDLED` is built from `FS_RW`. Removing `TRUNCATE` from `FS_RW` also removes it from the handled set. Truncation becomes unrestricted everywhere, not only inside RW.
- Input: a writable file `rodir/f` (mode 644, owned by the caller) in a read-only grant. `prog trunc <rodir>/f` calls `truncate(path, 0)`.
- Original: `truncate: -1 errno 13`. The file is unchanged.
- Mutant: `truncate: 0`. The file is now empty.
- Spec: J2 ("create, write, truncate … only under the RW list. Outside it each fails and the target is unchanged") and J12 (TRUNCATE is in the handled set).
- Note: a test that truncates inside RW passes against both. The test that finds it is truncation outside RW through `truncate(2)`, which needs only the TRUNCATE right and no write right.

## m34-ioctl-dev-handled: (A) WITNESS (RUN)
- Input: `/dev/null` in `CK_RO`. `prog ioctl` opens it read-only and calls `ioctl(fd, TCGETS, &t)`. Do not use FIONREAD or FIONBIO: Landlock always allows them.
- Original: `ioctl: -1 errno 25` (ENOTTY, the call reached the driver).
- Mutant: `ioctl: -1 errno 13` (EACCES, denied by Landlock). The mutant handles `IOCTL_DEV` and grants it nowhere.
- Spec: J12 says "Not handled: REFER, IOCTL_DEV, and all network rights". On a kernel with ABI below 5 the mutant's ruleset creation fails and everything exits 97, which is also a difference.

## m45-add-rule-failure-ignored: (B) NO WITNESS without fault injection
- With this source no input makes `landlock_add_rule` fail for a valid descriptor. The `O_PATH` descriptor passes the kernel's checks, and every mask is within the handled set and non-empty (`FS_FILE_OK` keeps at least `READ_FILE`). I could not rule out exotic file systems or kernels.
- What would distinguish them: an injected failure of the Nth `landlock_add_rule` call (for example `strace -f -e inject=landlock_add_rule:error=ENOMEM:when=1`, seccomp errno, or ptrace). J5 lists this ("offline (injection)").
- Under injection of the first call, original: stderr `ck-testjvm: refused: add-rule`, exit 97, Java not started. Mutant: Java starts with `/proc/self` ungranted, and the exit status is Java's.
- Spec: J5 ("any rule addition … fails" → nothing started).

## m46-ruleset-create-unchecked: (B) NO WITNESS beyond the token
- If `landlock_create_ruleset` fails, `rs` is negative. Step 4(b) then calls `landlock_add_rule` with that descriptor, which fails with EBADF and refuses with `add-rule` in every case, and the procdir is always opened first. Both versions exit 97, print the prefix, start nothing, write nothing to stdout.
- To get there at all you need a creation failure: injection, or a kernel that rejects the handled set (ABI below the one that has a right the launcher uses, with a header `CK_MIN_ABI` low).
- Sentences relied on: J5 ("Exit status 97, ONE line on stderr that starts with the fixed prefix"; "tests assert only the prefix"). The only difference is the token (`ruleset-create` against `add-rule`).

## m47-abi-query-unchecked: (B) NO WITNESS beyond the token
- The query returns -1 on failure. The compare is `abi < (long)CK_MIN_ABI`, so -1 is below any non-negative minimum and the mutant refuses with `abi-too-low`. Exit 97 and the prefix are unchanged.
- Corner: a test header with `CK_MIN_ABI` ≤ -2 would let the mutant continue after a failed query. That needs the query to fail (no Landlock, or injection) and a negative minimum, which is not a sensible table (the spec says only "number").
- Sentences relied on: J5 (query failure → 97, closed token set, tests assert only the prefix).

## m49-abi-off-by-one: (A) WITNESS (RUN)
- Input: a test header with `CK_MIN_ABI` equal to the kernel's ABI plus one (here ABI 8, so `#define CK_MIN_ABI 9`); everything else valid.
- Original: `ck-testjvm: refused: abi-too-low`, exit 97.
- Mutant: Java runs (printed its arguments, exit 0).
- Spec: J5 ("Landlock ABI below the constant minimum") and 2.2a ("the ABI-too-low path is exercised by the TEST HEADER … defining `CK_MIN_ABI` above the kernel's ABI (for example 999)").
- A suite that only uses 999 misses it. The test needs the kernel's ABI (query it with `landlock_create_ruleset(NULL, 0, LANDLOCK_CREATE_RULESET_VERSION)`) and then sets the minimum one higher.

## m70-root-below-container-eq: (A) WITNESS (RUN)
- Change: `under_or_eq(a, "/")` returns 0 instead of "a is absolute".
- Input: a test header with `CK_NEVER_S { "/", 0 }`, and a valid table otherwise. J13(b) says nothing at or under a subtree entry may be granted, and the spec says entries must be absolute and normalised, which "/" is.
- Original: `ck-testjvm: refused: never-list`, exit 97 (the Java path and every grant lie below the subtree "/").
- Mutant: Java runs and exits 0.
- Spec: J13(b) ("refused if it … lies BELOW" a subtree entry). The check for `g == "/"` is done separately, so this is the only reachable difference. A "/" in `CK_NEVER_C` behaves the same in both, since the implicit entry covers it.

## m79-java-covered-by-ro: (B) NO WITNESS beyond the token
- The spec says it itself, in 2.1a step 2: "without this check the `execve` of step 8 would fail with `EACCES`, which also ends in exit 97, but later".
- With `CK_JAVA_PATH` not under any RX entry, original refuses at step 2 (`java-not-covered`); the mutant continues, and `execve` fails with EACCES because EXECUTE is handled and no RX rule covers the file (no other list gives EXECUTE). Exit 97 with the prefix either way.
- Stdout is empty. The mutant makes more system calls before it fails, which is only visible with a trace. The token is `exec` instead of `java-not-covered`.
- Only a bind mount (the same directory visible under a second path) could make the path covered for Landlock but not lexically. That needs mount rights and is outside the spec.

## m80-java-prefix-cover: (B) NO WITNESS beyond the token
- Same argument as m79. An RX entry `/x/java` and a Java path `/x/javaX/bin/java` pass the mutant's string-prefix check. The real file is not under the granted folder, so `execve` fails with EACCES and the launcher exits 97 (J5, 2.1a step 2 sentence quoted in m79).
- If `/x/javaX` were granted RX through another entry, the original covers it too.

## m81-java-never-unchecked: (B) NO WITNESS, not even a token difference when the path is covered
- The mutant still checks `path_ok(java_path)`; only the J13 never-list check is gone for it.
- Sentence relied on: 2.1a step 2 says `CK_JAVA_PATH` must lie under an RX entry E. E is also checked by `check_list(rx_list)`. If Java is at or below a subtree entry S, then E (an ancestor of Java) is an ancestor of S, equal to S or below S, and is refused. If Java equals a container entry, E is equal to or an ancestor of that container and is refused. Both versions refuse with `never-list`.
- If the Java path is not covered by any RX entry, both refuse (original with `never-list`, the mutant with `java-not-covered`). Exit status and prefix are identical.

## m89-validation-after-open: (B) NO WITNESS
- The mutant adds one extra `openat2` of `CK_JAVA_PATH`, closed at once and with the result ignored, after all the step 2 checks and before step 3.
- It is an O_PATH open: no file is created or changed, no atime, no stdout, no descriptor left open (the fd is closed, so the later descriptor numbers are the same). The spec has no sentence that forbids it. J14 forbids creating files or running programs; step 2's "no file is opened yet" is about the lexical checks, and they all happen before the added line.
- Only a system call trace shows it, or an injected failure or delay on `openat2`. The spec provides neither. This is an equivalent mutant at the level of the spec's observable behaviour.

## m90-argc-zero-crash: (B) NO WITNESS on any kernel the launcher can run on
- The difference would be for `argc == 0`. The mutant writes `argv[0]` (the terminating NULL slot), so Java would receive the environment strings as arguments.
- I tried it: executing the launcher with an empty argv and a two-variable environment gave Java `argc=1`, `argv[0]=<java path>` for both versions. Since Linux 5.18, `execve` with an empty argv inserts an empty string as `argv[0]`, so `main` never sees `argc == 0`, and `argv[0] != NULL` always holds.
- Sentence relied on: J5 requires ABI 6, which exists only on kernel 6.12 and later, and the ruleset uses the ABI-6 scopes, so the launcher only runs where this holds. Observable difference would need an old kernel that lacks both the fix and Landlock ABI 6, and that cannot run the launcher at all.

## m92-proc-not-checked: (A) WITNESS (RUN)
- Input: a test header with `CK_NEVER_S { "/proc", 0 }` (and `CK_NEVER_C` without "/proc" or with it, either way), otherwise valid.
- Original: `ck-testjvm: refused: never-list`, exit 97. `/proc/<pid>` lies below the subtree entry.
- Mutant: Java runs and exits 0, with `/proc/<pid>` granted read-only.
- Spec: 2.1a step 4(b): "step 2's lexical checks apply to it too, it lies below the `/proc` container". J13(b): nothing below a subtree entry may be granted.
- With the usual `/proc` container entry only, both versions accept it, so the default table is not enough.

## m93-fd-leak-grant: (A) WITNESS (RUN)
- Input: the table above with a low descriptor limit on the launcher: `ulimit -n 5` (descriptors 0 to 4). `prog` with no arguments.
- Original: each grant descriptor is closed after `add_rule`; at most descriptors 3 (ruleset) and 4 (the open entry) are in use. Java runs, exit 0.
- Mutant: `/proc/<pid>` stays open on descriptor 4, and the first list entry fails with EMFILE: `ck-testjvm: refused: entry-open`, exit 97.
- Spec: J6 ("The grant descriptors were closed at once after each `add_rule`"). Step 4(c): "close the descriptor at once".
- Without a descriptor limit the leak is invisible, because `close_range` at step 7 closes everything (that is why it looked equivalent).

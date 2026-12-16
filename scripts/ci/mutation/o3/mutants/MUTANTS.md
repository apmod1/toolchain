# Mutants

Each `mutants/<id>/ck_testjvm.c` is a full copy of `src/ck_testjvm.c` with ONE textual change. Build: `gcc -O2 -static -Wall -Wextra -o ck-testjvm ck_testjvm.c` (with `-DCK_GRANT_HEADER=...` for a test table).

| id | change (old -> new) | spec statement broken | effect |
|---|---|---|---|
| m01-no-nnp | `if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) < 0)` -> `if (prctl(PR_SET_NO_NEW_PRIVS, 0, 0, 0, 0) < 0)` | J11, 2.1a step 5 | NO_NEW_PRIVS is called with 0, so it is never set |
| m02-exit-status | `#define CK_EXIT_REFUSED 97` -> `#define CK_EXIT_REFUSED 1` | J5 | refusal exit status 1 instead of 97 |
| m03-no-close-range | `if (syscall(__NR_close_range, 3U, ~0U, 0U) < 0)` -> `if (0)` | J6, step 7 | close_range is never called, so inherited descriptors leak |
| m04-close-range-from-4 | `syscall(__NR_close_range, 3U, ~0U, 0U)` -> `syscall(__NR_close_range, 4U, ~0U, 0U)` | J6 | descriptor 3 is not closed |
| m05-close-range-failure-ignored | `if (syscall(__NR_close_range, 3U, ~0U, 0U) < 0) refuse("close-range");` -> `if (syscall(__NR_close_range, 3U, ~0U, 0U) < 0) { }` | J5, J6 | close_range failure no longer refuses |
| m06-close-range-before-restrict | `/* step 6 */ if (syscall(__NR_landlock_restrict_self, rs, 0) < 0) refuse("restrict-self"); /* step 7: one call; also drops the ruleset descriptor */ if (syscall(__NR_close_range, 3U, ~0U, 0U) < 0) refuse("close-range");` -> `/* step 7 */ if (syscall(__NR_close_range, 3U, ~0U, 0U) < 0) refuse("close-range"); /* step 6 */ if (syscall(__NR_landlock_restrict_self, rs, 0) < 0) refuse("restrict-self");` | 2.1a order (7 before 6) | close_range runs before restrict_self; the ruleset fd is closed first so restrict_self fails and nothing starts (exit 97 on every run) |
| m07-restrict-failure-ignored | `if (syscall(__NR_landlock_restrict_self, rs, 0) < 0) refuse("restrict-self");` -> `if (syscall(__NR_landlock_restrict_self, rs, 0) < 0) { }` | J5 | restrict_self failure ignored; Java would start unrestricted |
| m08-restrict-skipped | `if (syscall(__NR_landlock_restrict_self, rs, 0) < 0)` -> `if (0)` | J1, J2, step 6 | restrict_self never called: no restriction at all |
| m09-nnp-after-restrict | `/* step 5 */ if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) < 0) refuse("no-new-privs"); /* step 6 */ if (syscall(__NR_landlock_restrict_self, rs, 0) < 0) refuse("restrict-self");` -> `/* step 6 */ if (syscall(__NR_landlock_restrict_self, rs, 0) < 0) refuse("restrict-self"); /* step 5 */ if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) < 0) refuse("no-new-privs");` | 2.1a order (6 before 5) | steps 5 and 6 swapped |
| m10-symlink-check-removed | `how.resolve = RESOLVE_NO_SYMLINKS;` -> `how.resolve = 0;` | J4 | symlink entries and symlinks in path components are followed |
| m11-onofollow | `how.flags = O_PATH \| O_CLOEXEC; /* never O_NOFOLLOW (J4) */` -> `how.flags = O_PATH \| O_CLOEXEC \| O_NOFOLLOW;` | J4 | O_NOFOLLOW added: a last-component symlink opens as the link and is accepted |
| m12-magiclinks-only | `how.resolve = RESOLVE_NO_SYMLINKS;` -> `how.resolve = RESOLVE_NO_MAGICLINKS;` | J4 | only magic links are blocked; ordinary symlinks are followed |
| m13-java-open-follows-symlink | `fd = open_nosym(java_path);` -> `fd = open(java_path, O_PATH \| O_CLOEXEC);` | J4, step 4a | Java path opened following symlinks, so a symlinked Java path is accepted |
| m14-java-open-error-ignored | `if (fd < 0) refuse("java-open"); if (fstat(fd, &st) < 0 \|\| !S_ISREG(st.st_mode)) refuse("java-not-regular");` -> `if (fd >= 0 && (fstat(fd, &st) < 0 \|\| !S_ISREG(st.st_mode))) refuse("java-not-regular");` | J4, step 4a | a missing/unopenable Java path no longer refuses at step 4a (execve fails later, still 97 but after restriction; ELOOP is silently accepted) |
| m15-java-not-regular-ignored | `if (fstat(fd, &st) < 0 \|\| !S_ISREG(st.st_mode)) refuse("java-not-regular");` -> `if (fstat(fd, &st) < 0) refuse("java-not-regular");` | step 4a | Java path may be a directory or device |
| m16-missing-entry-refuses | `add_path_rule(rs, l[i], m, 1);` -> `add_path_rule(rs, l[i], m, 0);` | J4, Q2 | a missing list entry refuses instead of being skipped |
| m17-any-open-error-skipped | `if (skip_missing && errno == ENOENT)` -> `if (skip_missing)` | J4 | every open error (ELOOP, EACCES...) on list entries is skipped instead of refusing |
| m18-dangling-symlink-skipped | `if (skip_missing && errno == ENOENT)` -> `if (skip_missing && (errno == ENOENT \|\| errno == ELOOP))` | J4 | symlink entries (ELOOP) are skipped as if missing instead of refusing |
| m19-proc-missing-skipped | `add_path_rule(rs, procdir, FS_RO, 0);` -> `add_path_rule(rs, procdir, FS_RO, 1);` | step 4b | /proc/<pid> open failure is skipped instead of refusing |
| m20-no-proc-grant | `add_path_rule(rs, procdir, FS_RO, 0);` -> `(void)procdir;` | J15 | /proc/<pid> not granted |
| m21-proc-writable | `add_path_rule(rs, procdir, FS_RO, 0);` -> `add_path_rule(rs, procdir, FS_RW, 0);` | J15, J2 | /proc/<pid> granted read-write (e.g. coredump_filter writable) |
| m22-proc-wrong-pid | `pid = (int)getpid();` -> `pid = (int)getppid();` | J15 | the grant targets the parent pid, not the own pid |
| m23-ro-gets-write | `__u64 m = (k == K_RX) ? FS_RX : (k == K_RO) ? FS_RO : FS_RW;` -> `__u64 m = (k == K_RX) ? FS_RX : (k == K_RO) ? FS_RW : FS_RW;` | J1, J2 (widened grant) | RO entries get write rights |
| m24-ro-gets-exec | `__u64 m = (k == K_RX) ? FS_RX : (k == K_RO) ? FS_RO : FS_RW;` -> `__u64 m = (k == K_RX) ? FS_RX : (k == K_RO) ? FS_RX : FS_RW;` | J1, J12a (widened grant) | RO entries become executable |
| m25-rw-gets-exec | `#define FS_RW (FS_RO \| LANDLOCK_ACCESS_FS_WRITE_FILE \|` -> `#define FS_RW (FS_RX \| LANDLOCK_ACCESS_FS_WRITE_FILE \|` | J1, J12a (widened grant) | RW entries become executable |
| m26-rx-lacks-exec | `#define FS_RX (FS_RO \| LANDLOCK_ACCESS_FS_EXECUTE)` -> `#define FS_RX (FS_RO)` | J1, J12a | RX entries lose EXECUTE: nothing can be executed (missing right) |
| m27-rw-lacks-remove-file | `LANDLOCK_ACCESS_FS_REMOVE_DIR \| LANDLOCK_ACCESS_FS_REMOVE_FILE \| \ LANDLOCK_ACCESS_FS_MAKE_CHAR` -> `LANDLOCK_ACCESS_FS_REMOVE_DIR \| \ LANDLOCK_ACCESS_FS_MAKE_CHAR` | J2 | RW lacks REMOVE_FILE: unlink/rename inside RW fails |
| m28-rw-lacks-make-dir | `LANDLOCK_ACCESS_FS_MAKE_CHAR \| LANDLOCK_ACCESS_FS_MAKE_DIR \| \` -> `LANDLOCK_ACCESS_FS_MAKE_CHAR \| \` | J2 | RW lacks MAKE_DIR |
| m29-rw-lacks-truncate | `LANDLOCK_ACCESS_FS_MAKE_SYM \| LANDLOCK_ACCESS_FS_TRUNCATE)` -> `LANDLOCK_ACCESS_FS_MAKE_SYM)` | J2 | RW lacks TRUNCATE |
| m30-rw-lacks-make-sym | `LANDLOCK_ACCESS_FS_MAKE_SYM \| LANDLOCK_ACCESS_FS_TRUNCATE)` -> `LANDLOCK_ACCESS_FS_TRUNCATE)` | J2 | RW lacks MAKE_SYM (symlink creation in RW fails) |
| m31-rw-lacks-write-file | `#define FS_RW (FS_RO \| LANDLOCK_ACCESS_FS_WRITE_FILE \| \` -> `#define FS_RW (FS_RO \| \` | J2 | RW lacks WRITE_FILE |
| m32-rw-lacks-read-dir | `#define FS_RO (LANDLOCK_ACCESS_FS_READ_FILE \| LANDLOCK_ACCESS_FS_READ_DIR)` -> `#define FS_RO (LANDLOCK_ACCESS_FS_READ_FILE)` | J1 | read-only grants cannot list folders |
| m33-refer-handled-and-granted | `#define FS_RW (FS_RO \| LANDLOCK_ACCESS_FS_WRITE_FILE \| \` -> `#define FS_RW (FS_RO \| LANDLOCK_ACCESS_FS_REFER \| LANDLOCK_ACCESS_FS_WRITE_FILE \| \` | J2a, J12 | REFER handled and granted in RW: cross-directory rename and hard link inside RW succeed |
| m34-ioctl-dev-handled | `#define FS_HANDLED (FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE)` -> `#define FS_HANDLED (FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE \| LANDLOCK_ACCESS_FS_IOCTL_DEV)` | J12 | IOCTL_DEV is handled (ioctl on device files denied) |
| m35-make-sym-unhandled | `#define FS_HANDLED (FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE)` -> `#define FS_HANDLED ((FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE) & ~LANDLOCK_ACCESS_FS_MAKE_SYM)` | J2, J12 | MAKE_SYM not handled: symlinks can be created anywhere |
| m36-remove-dir-unhandled | `#define FS_HANDLED (FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE)` -> `#define FS_HANDLED ((FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE) & ~LANDLOCK_ACCESS_FS_REMOVE_DIR)` | J2, J12 | REMOVE_DIR not handled: rmdir allowed everywhere |
| m37-truncate-unhandled | `#define FS_HANDLED (FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE)` -> `#define FS_HANDLED ((FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE) & ~LANDLOCK_ACCESS_FS_TRUNCATE)` | J2, J12 | TRUNCATE not handled: truncate allowed everywhere |
| m38-execute-unhandled | `#define FS_HANDLED (FS_RW \| LANDLOCK_ACCESS_FS_EXECUTE)` -> `#define FS_HANDLED (FS_RW)` | J12a, J1 | EXECUTE not handled: programs run from any folder (and add_rule with EXECUTE fails, so every run refuses) |
| m39-no-signal-scope | `attr.scoped = LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET \| LANDLOCK_SCOPE_SIGNAL;` -> `attr.scoped = LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET;` | J9 | signal scope missing: kill of an outside process succeeds |
| m40-no-abstract-scope | `attr.scoped = LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET \| LANDLOCK_SCOPE_SIGNAL;` -> `attr.scoped = LANDLOCK_SCOPE_SIGNAL;` | J9 | abstract unix socket scope missing |
| m41-no-scopes | `attr.scoped = LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET \| LANDLOCK_SCOPE_SIGNAL;` -> `attr.scoped = 0;` | J9 | no scopes at all |
| m42-file-mask-not-stripped | `if (!S_ISDIR(st.st_mode)) pb.allowed_access &= FS_FILE_OK;` -> `if (!S_ISDIR(st.st_mode)) pb.allowed_access &= ~0ULL;` | 2.2a single-file mask | single-file entries keep directory-only bits: add_rule EINVAL, refuse |
| m43-file-mask-loses-exec | `#define FS_FILE_OK (LANDLOCK_ACCESS_FS_READ_FILE \| LANDLOCK_ACCESS_FS_WRITE_FILE \| \ LANDLOCK_ACCESS_FS_EXECUTE \| LANDLOCK_ACCESS_FS_TRUNCATE)` -> `#define FS_FILE_OK (LANDLOCK_ACCESS_FS_READ_FILE \| LANDLOCK_ACCESS_FS_WRITE_FILE \| \ LANDLOCK_ACCESS_FS_TRUNCATE)` | 2.2a, J1 | single-file RX entries lose EXECUTE (e.g. ldconfig, the interpreter) |
| m44-file-mask-loses-write | `#define FS_FILE_OK (LANDLOCK_ACCESS_FS_READ_FILE \| LANDLOCK_ACCESS_FS_WRITE_FILE \| \` -> `#define FS_FILE_OK (LANDLOCK_ACCESS_FS_READ_FILE \| \` | 2.2a, J2 | single-file RW entries cannot be written |
| m45-add-rule-failure-ignored | `if (r < 0) refuse("add-rule");` -> `if (r < 0) { }` | J5 | a failed add_rule is ignored |
| m46-ruleset-create-unchecked | `if (rs < 0) refuse("ruleset-create");` -> `if (rs < 0) { }` | J5, step 3 | ruleset creation failure ignored |
| m47-abi-query-unchecked | `if (abi < 0) refuse("abi-query");` -> (removed) | J5, step 1 | ABI query failure no longer refuses (negative abi then passes? no: compared as long, so abi-too-low catches it) |
| m48-abi-check-removed | `if (abi < (long)CK_MIN_ABI) refuse("abi-too-low");` -> `(void)abi;` | J5, Q9 | minimum ABI never enforced |
| m49-abi-off-by-one | `if (abi < (long)CK_MIN_ABI)` -> `if (abi < (long)CK_MIN_ABI - 1)` | J5, Q9 | minimum ABI check off by one |
| m50-abi-le | `if (abi < (long)CK_MIN_ABI)` -> `if (abi <= (long)CK_MIN_ABI)` | J5, Q9 | abi equal to the minimum is refused |
| m51-argv0-not-replaced | `if (argc >= 1 && argv[0] != NULL) { argv[0] = (char *)java_path; } else {` -> `if (argc >= 1 && argv[0] != NULL) { (void)java_path; } else {` | J7, Q3 | argv[0] is passed through, not replaced |
| m52-env-dropped | `execve(java_path, xargv, envp);` -> `execve(java_path, xargv, NULL);` | J7 | environment not passed |
| m53-env-cleared-partly | `execve(java_path, xargv, envp);` -> `{ static char *e[] = { "PATH=/usr/bin:/bin", NULL }; (void)envp; execve(java_path, xargv, e); }` | J7, J3 | environment replaced by a fixed one |
| m54-argv1-dropped | `execve(java_path, xargv, envp);` -> `if (argc > 1) xargv[1] = NULL; execve(java_path, xargv, envp);` | J7 | arguments after argv[0] are cut off |
| m55-chdir-root | `execve(java_path, xargv, envp);` -> `if (chdir("/") < 0) refuse("exec"); execve(java_path, xargv, envp);` | J7 | working directory changed to / |
| m56-umask | `execve(java_path, xargv, envp);` -> `umask(0); execve(java_path, xargv, envp);` | J7 | umask changed |
| m57-exec-failure-status | `refuse("exec");` -> `_exit(126);` | J5, step 8 | exec failure exits 126 not 97 |
| m58-exec-failure-silent | `refuse("exec");` -> `_exit(CK_EXIT_REFUSED);` | J5, J7a | exec failure exits 97 without the stderr line |
| m59-stdout-message | `if (write(2, line, p) < 0) {` -> `if (write(1, line, p) < 0) {` | J5, J7a | refusal line goes to stdout |
| m60-stdout-extra | `_exit(CK_EXIT_REFUSED); }` -> `if (write(1, "\n", 1) < 0) {} _exit(CK_EXIT_REFUSED); }` | J7a | refusal also writes to stdout |
| m61-prefix | `static const char prefix[] = "ck-testjvm: refused: ";` -> `static const char prefix[] = "ck-testjvm: refuse: ";` | J5 | message prefix altered |
| m62-stdout-on-success | `execve(java_path, xargv, envp);` -> `if (write(1, "ck-testjvm: ok\n", 15) < 0) {} execve(java_path, xargv, envp);` | J7a | writes to stdout on success |
| m63-never-container-ancestor-removed | `if (under_or_eq(never_c[i], g)) return "never-list";` -> `if (strcmp(never_c[i], g) == 0) return "never-list";` | J13(a) | ancestors of container entries are no longer refused (only equality) |
| m64-never-container-below-refused | `if (under_or_eq(never_c[i], g)) return "never-list";` -> `if (under_or_eq(never_c[i], g) \|\| under_or_eq(g, never_c[i])) return "never-list";` | J13(a) | grants BELOW a container entry are refused too |
| m65-never-subtree-below-removed | `if (under_or_eq(never_s[i], g) \|\| under_or_eq(g, never_s[i]))` -> `if (under_or_eq(never_s[i], g))` | J13(b) | grants below a subtree entry allowed |
| m66-never-subtree-ancestor-removed | `if (under_or_eq(never_s[i], g) \|\| under_or_eq(g, never_s[i]))` -> `if (under_or_eq(g, never_s[i]))` | J13(b) | ancestors of subtree entries allowed |
| m67-never-subtree-equal-allowed | `if (under_or_eq(never_s[i], g) \|\| under_or_eq(g, never_s[i]))` -> `if ((under_or_eq(never_s[i], g) \|\| under_or_eq(g, never_s[i])) && strcmp(never_s[i], g) != 0)` | J13(b) | an entry equal to a subtree entry is allowed |
| m68-prefix-match-no-boundary | `return a[lb] == '\0' \|\| a[lb] == '/';` -> `return 1;` | J13 (whole components) | /a/denyx counts as below /a/deny (string prefix match) |
| m69-root-implicit-removed | `if (strcmp(g, "/") == 0) return "never-list";` -> `(void)g;` | J13 (implicit /) | a grant of "/" is not refused unless the table lists it |
| m70-root-below-container-eq | `if (lb == 1) /* b == "/" */ return a[0] == '/';` -> `if (lb == 1) /* b == "/" */ return 0;` | J13 | "/" is never an ancestor of anything |
| m71-dotdot-allowed | `if (len == 2 && c[0] == '.' && c[1] == '.') return 0;` -> (removed) | J13 (normalised) | ".." components accepted |
| m72-dot-allowed | `if (len == 1 && c[0] == '.') return 0;` -> (removed) | J13 (normalised) | "." components accepted |
| m73-empty-component-allowed | `if (len == 0) return 0; /* empty component or trailing slash */` -> `if (len == 0) return 1;` | J13 (normalised) | empty components / trailing slash accepted |
| m74-relative-allowed | `if (p == NULL \|\| p[0] != '/' \|\| strlen(p) >= PATH_MAX)` -> `if (p == NULL \|\| strlen(p) >= PATH_MAX)` | J13 (absolute) | relative entries accepted |
| m75-never-entries-unchecked | `for (n = 0; never_s[n]; n++) if (!path_ok(never_s[n])) refuse("bad-never-entry"); for (n = 0; never_c[n]; n++) if (!path_ok(never_c[n])) refuse("bad-never-entry");` -> (removed) | J5, 2.2a contract | malformed never-list entries are not refused |
| m76-never-s-unchecked | `for (n = 0; never_s[n]; n++) if (!path_ok(never_s[n])) refuse("bad-never-entry");` -> (removed) | J5, 2.2a contract | malformed CK_NEVER_S entries not refused |
| m77-never-c-unchecked | `for (n = 0; never_c[n]; n++) if (!path_ok(never_c[n])) refuse("bad-never-entry");` -> (removed) | J5, 2.2a contract | malformed CK_NEVER_C entries not refused |
| m78-java-covered-removed | `if (!java_covered()) refuse("java-not-covered");` -> (removed) | 2.1a step 2, J1 | Java path not required to be covered by CK_RX (refuses later at exec, or runs if covered another way) |
| m79-java-covered-by-ro | `if (under_or_eq(java_path, rx_list[i]))` -> `if (under_or_eq(java_path, rx_list[i]) \|\| 1)` | J1, step 2 | Java coverage check always passes |
| m80-java-prefix-cover | `if (under_or_eq(java_path, rx_list[i]))` -> `if (strncmp(java_path, rx_list[i], strlen(rx_list[i])) == 0)` | J1, J13 | Java coverage by string prefix, not whole components |
| m81-java-never-unchecked | `check_entry(java_path);` -> `if (!path_ok(java_path)) refuse("bad-entry");` | J13, step 2 | Java path not run through the never-lists |
| m82-rw-unvalidated | `check_list(rw_list);` -> (removed) | J13, step 2 | RW list not validated (never-list, symlink-free lexical checks skipped) |
| m83-ro-unvalidated | `check_list(ro_list);` -> (removed) | J13, step 2 | RO list not validated |
| m84-rx-unvalidated | `check_list(rx_list);` -> (removed) | J13, step 2 | RX list not validated |
| m85-rw-rule-skipped | `add_list(rs, rw_list, K_RW);` -> `(void)rw_list;` | J2 | RW list never granted |
| m86-ro-rule-skipped | `add_list(rs, ro_list, K_RO);` -> `(void)ro_list;` | J1 | RO list never granted |
| m87-rx-rule-skipped | `add_list(rs, rx_list, K_RX);` -> `(void)rx_list;` | J1 | RX list never granted |
| m88-rw-as-rx | `add_list(rs, rw_list, K_RW);` -> `add_list(rs, rw_list, K_RX);` | J2 | RW list granted as RX only |
| m89-validation-after-open | `/* step 3 */` -> `if (path_ok(java_path)) { int tfd = open_nosym(java_path); if (tfd >= 0) (void)close(tfd); } /* step 3 */` | J4 (lexical before open), step 2 | no-op-ish early open; kept as a control that should NOT be caught if tests only look at results (equivalent mutant) |
| m90-argc-zero-crash | `if (argc >= 1 && argv[0] != NULL) {` -> `if (argc >= 0) {` | J7, Q3 | argc==0 case: argv[0] write on NULL argv |
| m91-create-flags | `rs = (int)ll_create(&attr, sizeof attr, 0);` -> `rs = (int)ll_create(&attr, sizeof attr - 8, 0);` | J5 step 3 (size) | ruleset attr size shortened; may be rejected or drop scope |
| m92-proc-not-checked | `check_entry(procdir);` -> (removed) | J13 step 2 | /proc/<pid> not lexically checked (expected equivalent) |
| m93-fd-leak-grant | `(void)close(fd); /* close_range at step 7 is the backstop */` -> `/* leaked */` | J6 | grant descriptors are not closed at once (hidden by close_range: expected equivalent) |
| m94-pid-after | `pid = (int)getpid();` -> `pid = 1;` | J15 | grant for /proc/1 instead of own pid |
| m95-ro-gets-exec-only-files | `__u64 m = (k == K_RX) ? FS_RX : (k == K_RO) ? FS_RO : FS_RW;` -> `__u64 m = (k == K_RX) ? FS_RX : (k == K_RO) ? FS_RO : FS_RW; if (k == K_RO) m \|= LANDLOCK_ACCESS_FS_MAKE_REG;` | J2 (widened grant) | RO entries allow creating regular files |

## Notes
- Likely EQUIVALENT (observably identical; a suite should not be faulted for missing them): m47 (a failed ABI query returns a negative value, which `abi-too-low` still refuses), m89, m92, m93 (the later steps or `close_range` cover them). m91, m06, m09, m26, m38, m42 and m43 make most runs refuse with 97, so they are caught by any success-path test.
- m01 and m09 only differ from the original when the tests run with privilege (`restrict_self` without no_new_privs fails for an unprivileged caller).
- All 95 mutants were compiled with `gcc -O2 -static -Wall -Wextra -I src` and each differs from `src/ck_testjvm.c` by one replacement. None was run. `tools/gen.py` regenerates them.

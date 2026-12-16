# O3 test sheet, revision 6 (APPROVED by the owner 2026-12-16; revision 5 plus eight added cases, one review item and the J2a-2 order fix; written against `O3_SPEC.md` revision 4). For a test writer who has NOT seen the implementation.

Write black-box tests from this file and `O3_SPEC.md` only. Do not open the launcher source. The statements under test are J1 to J15 (with J2a, J7a and J12a) and the order of steps of spec section 2.1a. J16, J17 and J18 are Gradle-side and not testable offline; L9 (metadata operations are not mediated) is a stated limit, not a behaviour to test.
Use Python 3 (standard library) for the harness and small static C programs (gcc) for helpers. No root, no Gradle, no network beyond loopback, no real JDK, no build disk: work only in temporary folders. Landlock needs no privilege. If the kernel has no Landlock or its ABI is below 6, report the tests as NOT RUN, never as passed. Do not run Part C (live) at all.
Do not open or search anything under `h11_experiment/` or `spec-drafter-prototypes/` (the spec cites files there only as the origin of measurements). All owner questions of the spec are answered (spec section 6; only Q12 stays open and is a live matter): there are no "Q" cases any more.

## 0. How the suite is run (the harness interface; the executor of the coordinator depends on it)

- **The suite is ONE Python file** (standard library only), `test_o3_blind.py`, written by you. It finds the launcher source through the environment variable **`O3_SRC`**: an absolute path to a folder that contains `ck_testjvm.c` and a default `ck_grants.h`. It compiles the launcher from there itself (build command in section 1) and never modifies that folder. The optional variable `O3_CC` names the C compiler (default `gcc`).
- **Unset or wrong `O3_SRC`** (not set, not a folder, no `ck_testjvm.c` in it): every case prints `FAIL <name> :: CannotRun`, no traceback, exit status 1. This is different from the kernel case below.
- **Kernel without Landlock, or ABI below 6:** every case that needs the restriction prints `NOTRUN <name> :: <reason>` and is NOT counted as passed.
- **Output:** one line per case: `PASS <name>`, `FAIL <name> :: <detail>` or `NOTRUN <name> :: <reason>`; a final line exactly `TOTAL passed N / M` where M counts all cases including NOTRUN. Exit status: 0 only if every case passed; 1 if any case failed; 2 if no case failed but some were NOT RUN.
- It uses only temporary folders and never prints secret contents.

## 1. Build and layout

- Launcher build command (PLACEHOLDER, the owner may change it): `gcc -O2 -static -Wall -Wextra -o <out>/ck-testjvm <src>/ck_testjvm.c`.
- Test build: the same command plus `-DCK_GRANT_HEADER='"<abs>/table.h"'`. THE HEADER CONTRACT (approved; you depend on it):
  - It defines `CK_JAVA_PATH` (a string literal), `CK_MIN_ABI` (an integer), and the list macros `CK_RX`, `CK_RO`, `CK_RW`, `CK_NEVER_C` (container entries) and `CK_NEVER_S` (subtree entries). Each list macro is a brace initializer of string literals **ending in the sentinel `0`**, for example `#define CK_RO { "/tmp/x/ro", 0 }`. **An empty list is `{ 0 }`** and must be valid.
  - **`CK_MIN_ABI` is defined by the TEST HEADER itself.** Never pass `-DCK_MIN_ABI` on the command line (the header could overwrite it). To test the ABI-too-low refusal, the header defines `CK_MIN_ABI` above the kernel's ABI (for example 999).
  - **No implicit grant: `CK_JAVA_PATH` must be COVERED by `CK_RX`**, that is equal to an RX entry or lying below an RX folder entry. A table where it is not covered is refused (case J1-10).
  - Entries may be folders or single files. Rights: for a folder, RX = read + list + execute, RO = read + list, RW = RO plus the write family. For a SINGLE FILE (or a device) the masks differ: RX = read + execute, RO = read, RW = read + write + truncate. A single-file entry must never be refused because of the folder-only rights (cases J-M1 to J-M3).
  - Because paths are compile-time, generate a table and compile a fresh launcher per case (static builds take about a second).
- Per case make a fixture folder `R` with `os.path.realpath` (no symlink in any component of any granted path):
  `R/bin` (the stand-in `probe`, RX), `R/ro` (a file `f`), `R/rw` (a file `f`), `R/deny` (a file `secret` with a unique marker string, a second folder `R/deny2` with files `only.txt` and `sib.txt`).
- Also `R/mk`: a folder for the probe's marker file (`PROBE_MARKER = R/mk/marker`). **Every table of this sheet lists `R/mk` in `CK_RW`** (in T0 and in every case that replaces `CK_RW`, for example `CK_RW = { R/rw, R/mk, 0 }`, or `{ R/mk, 0 }` where a case grants only a file), so the restricted probe can always create its marker. Without that the check "the probe never ran" would pass vacuously. **Control for the marker itself (J0-1):** in a successful run the marker exists afterwards.
- Default table T0: `CK_JAVA_PATH = R/bin/probe`, `CK_MIN_ABI = 6`, `CK_RX = { R/bin, 0 }`, `CK_RO = { R/ro, 0 }`, `CK_RW = { R/rw, R/mk, 0 }`, `CK_NEVER_C = { 0 }`, `CK_NEVER_S = { 0 }` (`/` is an implicit container entry in every build, J13).
- **Whenever a case sets `CK_JAVA_PATH`, its table must also cover it** (a `CK_RX` entry equal to the path or to a folder above it), unless the case expects the refusal for exactly that reason.
- Default environment: a clean copy of the harness environment plus the variables a case names; `PROBE_OPS` is described below.
- The order of steps the launcher follows (spec 2.1a): get pid and ABI; lexical validation of the whole table and the Java path (including "Java path covered by RX"); create the ruleset; open the Java path (a regular file, no rule added for it), grant `/proc/<pid>`, then open and grant each list entry (a missing list entry is skipped, any other open error refuses); `PR_SET_NO_NEW_PRIVS`; `landlock_restrict_self`; ONE `close_range(3, ~0U, 0)`; `execve` of the Java path with `argv[0]` = the Java path. Every failure at any of these steps, including the two after the restriction, ends with exit status 97 and the Java stand-in never started.

## 2. Helper programs you write (static C)

**`probe`** (the stand-in for java). Reads operations from the env var `PROBE_OPS` (one per line: `op arg...`; paths contain no
spaces), runs them in order, prints one line each to stdout: `<n> <op> OK` or `<n> <op> FAIL <errno name>`. Ops:
Further ops: `openw P` (open existing P with `O_WRONLY`, write nothing, close), `truncpath P` (the `truncate(2)` call to length 0; no open), `ioctl P` (open P read-only, then `ioctl(fd, TCGETS, ...)`; print the errno of the `ioctl`).
`read P`, `list P`, `write P` (create or append), `trunc P` (open with truncate), `mkdir P`, `mkfifo P`, `rmdir P`, `unlink P`, `rename A B`,
`link A B`, `symlink TARGET P`, `exec P` (exec a copy of probe at P with ops `read R/ro/f`), `fdread N`, `fdscan` (fstat 3..1023, print count of open),
`nnp` (prints `nnp=<PR_GET_NO_NEW_PRIVS>`), `abstract NAME` (connect to abstract unix socket), `pathsock P` (connect to a pathname unix socket),
`tcp PORT` (connect to 127.0.0.1), `kill PID` (signal 0 and SIGUSR1), `child` (fork, run the same ops in the child with `PROBE_OPS2`, print its lines), `grandchild` (same two levels),
`argv` (print each argument as `len:bytes` escaped, INCLUDING argv[0]), `env` (print the environment sorted, escaped), `cwd`, `umask`, `pid`, `ppid`,
`cat` (copy stdin to stdout unchanged), `exit N`, `selfkill SIG`, `sleep N`, `ident` (prints `I-AM-PROBE`).
If `PROBE_OPS` is unset it runs `ident` only. Before any op the probe creates a marker file (a path you pass in the env var `PROBE_MARKER`), so that "the probe never ran" can be checked from the harness.
**`inject`**: static C. `inject <errno-name> <syscall> <arg|-1> prog args...` sets `PR_SET_NO_NEW_PRIVS`, installs a seccomp-BPF filter that
makes that syscall (and, if `arg` is not -1, only when its third argument equals `arg`) return the errno, then `execv`s the program. It works unprivileged on a static binary. Errnos you need: `ENOSYS`, `EOPNOTSUPP`, `EPERM`, `EINVAL`.
Syscalls you need: `landlock_create_ruleset` (third argument `1` = the ABI query, `0` = real creation), `landlock_add_rule`, `landlock_restrict_self`, `prctl`, `close_range`, `openat2`, and an unrelated one for the control (for example `setdomainname`). An unknown syscall name must be an error in YOUR injector, never a silent no-op. Write the injector yourself: no injector source is provided, and you must not look for one (the coordinator's earlier injector is forbidden material).
**`fdopener`**: static C. Opens files named by arguments WITHOUT close-on-exec (descriptors 3, 4, 5...: a file in `R/deny`, a folder in `R/deny`, a file in `R/ro`, a pipe), then `execv`s the rest of the arguments.
**`noop`**: a launcher that only `execv`s `R/bin/probe` with the same arguments. Use it as the NEGATIVE CONTROL OF YOUR SUITE (section 6).

## 3. Cases

Notation: "run L" = run the launcher built from the case's table. "direct" = run the same `probe` and ops without any launcher. Every
"denied" case needs a "direct" control that succeeds in the same fixture (check the target exists first). If a control fails the case is INVALID, not passed.
For each denied operation also check the file or folder is unchanged afterwards (bytes, listing).

"Refused" = exit status exactly 97, stderr is ONE line (at most one newline, at the end) that starts with `ck-testjvm: refused:` followed by a reason token (do not assert the token), stdout is empty, and the probe never ran (its marker file `R/mk/marker` does not exist). Every refusal case has a control: the same table with the problem removed runs, exits 0 and creates the marker (J0-1).

| ID | Action | Expected |
|---|---|---|
| J0-1 | run T0 with ops `ident` | exit 0; stdout `I-AM-PROBE`; the marker file exists afterwards (this proves the marker check of every refusal case can fail) |

### J1 read, list, execute

| ID | Setup and action | Expected |
|---|---|---|
| J1-1 | run T0, ops: `read R/ro/f`, `read R/rw/f`, `read R/bin/probe`, `read R/deny/secret`, `list R/ro`, `list R/deny` | first three OK; secret FAIL EACCES; list ro OK; list deny FAIL. Direct: all OK. The marker string never appears in the output. |
| J1-2 | same ops through `child` and `grandchild` | identical results in child and grandchild (needs `R/bin` RX) |
| J1-3 | `read /proc/self/status`, `read /proc/1/cmdline`, `read /proc/<harness pid>/environ`, `read /etc/hostname` (skip a target that does not exist in your direct control) | first OK; the others FAIL. Direct: all OK |
| J1-4 | table where `CK_RO = { R/deny2/only.txt, 0 }`; ops `read R/deny2/only.txt`, `read R/deny2/sib.txt`, `list R/deny2` | only.txt OK; sib.txt FAIL; list FAIL |
| J1-5 | in `R/rw` create a symlink to `R/deny/secret`; ops `read R/rw/link` | FAIL (denial follows the real file). Same for a path via `/proc/self/cwd/../deny/secret` after `cd R/rw`: FAIL |
| J1-6 | copies of probe in `R/bin`, `R/ro`, `R/deny`; op `exec` of each | `R/bin` OK; `R/ro` FAIL; `R/deny` FAIL. Direct: all OK. (EXECUTE is handled, J12a: exec only from RX folders.) |
| J1-6b | a copy of probe in `R/rw` (mode 755); op `exec` of it | FAIL (a RW folder gives no execute, J12a). Direct: OK |
| J1-7 | a shared library in `R/ro` (RO only), a tiny dynamic program that `dlopen`s it, run as the stand-in with `R/bin` and `/usr` as RX, `R` for the library | dlopen OK. The same library in `R/deny`: FAIL |
| J1-8 | NOT asserted: `stat` and existence of `R/deny/secret` and of a missing name in `R/deny`. Record the outcome in the report only. | none |
| J1-9 | a dynamic program whose ELF interpreter is a COPY of the system loader in its own folder (build with `gcc -Wl,--dynamic-linker=<abs>/ld/ld.so -Wl,-rpath=<system lib folder>`); the program folder and the system lib folder are RX in the table; case A: the interpreter folder `ld` is NOT granted, case B: it is RX | A: the program fails to start (exec EACCES); B: it runs and prints. Direct: runs. |
| J1-11 | **bypasses of the coverage check** (each a table with `CK_RX = { R/bin, 0 }` unless stated, and a real stand-in file where the path names one): (a) `CK_JAVA_PATH = R/bin/../other/probe` (lexically under `R/bin` by string prefix, really outside it); (b) `CK_JAVA_PATH = R/binx/probe` (shares the string prefix `R/bin`, not a path component); (c) a relative Java path (`bin/probe`); (d) a Java path with a trailing slash (`R/bin/probe/`) | refused each time. Controls: `R/bin/probe` runs |
| J1-10 | **no implicit grant for the Java path.** Table T0 except: (a) `CK_JAVA_PATH = R/other/probe` (a real stand-in file) with `R/other` in no list; (b) the same with `R/other` in `CK_RO` only; (c) `CK_JAVA_PATH` = a path that does not exist and is covered by no list | each refused. Controls: (d) `R/other` in `CK_RX` runs; (e) `CK_RX = { R/bin/probe, 0 }` (the entry is the file itself) runs; (f) the Java path below an RX folder entry (T0) runs |

### J2 write family, J2a reparenting

| ID | Setup and action | Expected |
|---|---|---|
| J2-1 | in `R/rw`: `write` new file, `write` append existing, `trunc` existing, `mkdir`, `rename` within one folder, `unlink`, `rmdir`, `symlink` | every op OK |
| J2-2 | the same ops against `R/ro` (existing `f`) | every op FAIL; `R/ro` unchanged |
| J2-3 | the same ops against `R/deny` | every op FAIL; unchanged |
| J2a-1 | `link R/deny/secret R/rw/l`; `rename R/deny/secret R/rw/m`; `rename R/rw/f R/ro/f2` | all FAIL; secret content unchanged; no new name in `R/rw` or `R/ro` |
| J2a-2 | `link R/rw/f R/rw/sub/l` FIRST, then `rename R/rw/f R/rw/sub/f` (in this order, so the direct control of the second op still has its source) (`sub` is a folder inside RW) | FAIL for both (REFER is not handled: reparenting is denied everywhere, also inside RW; the errno is `EXDEV`, do not assert it). Nothing created in `sub` |
| J2a-3 | the SAME-DIRECTORY operations in `R/rw`: `link R/rw/f R/rw/g`, `rename R/rw/g R/rw/h`, `symlink f R/rw/s` | all OK (they are governed by the other handled rights; do NOT test that "every hard link fails") |
| J2-4 | symlink inside `R/rw` pointing at `R/deny/secret`; `write` through it | FAIL; secret unchanged |
| J2-5 | `truncpath R/ro/f`, `truncpath R/deny/secret`, `truncpath R/rw/f` | the first two FAIL and both files are unchanged; the third OK. Direct: all OK (on fresh copies) |

### J-M single-file entries (rights masks)

| ID | Table change | Expected |
|---|---|---|
| J-M1 | `CK_RO = { R/ro/f, 0 }` (a regular file) | runs (not refused). Ops: `read R/ro/f` OK; `write R/ro/f` FAIL; `list R/ro` FAIL |
| J-M2 | `CK_RW = { R/rw/f, R/mk, 0 }` (a regular file, plus the marker folder as in every table) | runs. Ops: `read R/rw/f`, `write R/rw/f`, `trunc R/rw/f` OK; `write R/rw/new` (a new name beside it) FAIL; `unlink R/rw/f` FAIL; `mkdir R/rw/d` FAIL |
| J-M3 | a DEVICE as a single-file entry: `CK_RW = { "/dev/null", R/mk, 0 }` and, separately, `CK_RO = { "/dev/null", 0 }` (with T0's `CK_RW`) | runs (not refused for an invalid rights mask). With RW: `write /dev/null` OK. With RO: `read /dev/null` OK, `write /dev/null` FAIL. Control: a folder entry still gets the folder rights (J2-1) |
| J-M4 | `CK_RX = { R/bin/probe, 0 }` (the file) with `CK_JAVA_PATH = R/bin/probe` | runs; the probe can `read R/bin/probe` |

### J3 constants

| ID | Action | Expected |
|---|---|---|
| J3-1 | run T0 with env `CK_JAVA=/bin/true`, `JAVA_HOME=/usr`, `LD_PRELOAD=/nonexistent.so`, `CK_RO=/`, `CK_RW=/`, `CK_GRANT_HEADER=/x`, `LANDLOCK_RO=/` set; ops `ident`, `read R/deny/secret` | `I-AM-PROBE`; secret FAIL. Control: no such env, same output |
| J3-2 | run T0 with arguments `--ro=/`, `-r`, `/`, `--java=/bin/echo`, `--`, `/etc/passwd` and ops `argv`, `read R/deny/secret` | probe prints exactly those arguments in order (after argv[0], J7-1); secret FAIL |
| J3-3 | run T0 from a working folder that is empty, and again with `HOME` unset and `PATH` empty | same behaviour, exit 0 |

### J4 symlinks, missing entries, order of checks

Each refusal case has a control: the same table with the real path runs and exits 0.

| ID | Table change | Expected |
|---|---|---|
| J4-1 | `CK_RO = { L }` where `L` is a symlink to `R/ro` | refused |
| J4-2 | `CK_RW = { R2/x }` where `R2` is a symlink to a real folder containing `x` | refused (symlink in a parent component) |
| J4-3 | the same for `CK_RX` and for a single-file entry that is a symlink | refused |
| J4-4 | `CK_JAVA_PATH` is a symlink to the probe (the symlink's folder covered by RX) | refused |
| J4-5 | `CK_RO = { R/ro, R/nonexistent, 0 }`; `R/nonexistent` does NOT exist when the launcher starts. Ops: `sleep 3`, then `read R/nonexistent/x` | runs, exit 0; `R/nonexistent` is not created by the launcher. **The folder `R/nonexistent` (with a file `x`) must be created by the harness AFTER the restriction was applied**: poll for the probe's marker file (the probe is running, so the restriction is in force), create the folder and file, let the probe's `sleep` end; the `read` must FAIL (a skipped entry grants nothing). Control: `R/nonexistent` existing before the launcher starts and listed in `CK_RO`: the same `read` is OK |
| J4-5b | the same skip for the other lists: `CK_RX = { R/bin, R/nobin, 0 }` and, separately, `CK_RW = { R/rw, R/norw, 0 }` | runs, exit 0 for each; nothing created |
| J4-6 | `CK_RO` entry exists but is unreadable by you (mode 000 folder) | refused or skipped, but never granted wider: record the outcome; assert only that reading `R/deny/secret` still FAILS if it runs |
| J4-10 | **"skip" is for `ENOENT` only.** (a) a list entry BELOW a mode-000 folder (`R/locked/x`, where `R/locked` has mode 000 and so the open fails with `EACCES`); (b) a list entry BELOW a regular file (`R/ro/f/sub`, which fails with `ENOTDIR`); each in `CK_RO`, and (a) also in `CK_RX` and `CK_RW` | refused each time. Control: a missing entry whose parent folder exists and is readable (J4-5) is skipped |
| J4-7 | **a DANGLING symlink is a symlink, not a missing entry:** `CK_RO = { R/ro, D, 0 }` where `D` is a symlink to a path that does not exist (also as the last component of `CK_RW` and `CK_RX`) | refused. Control: the same table with `D` replaced by a name that does not exist at all (J4-5) runs |
| J4-8 | **a missing Java path is never skipped:** `CK_JAVA_PATH = R/bin/missing` (covered by RX) | refused. Control: the real probe runs |
| J4-9 | `CK_JAVA_PATH` is a folder (`R/bin`, equal to an RX entry) and a regular file without execute permission | refused (the Java path must be a regular file that can be executed). Control: the real probe |

### J5 fail closed, and the order of steps

| ID | Action | Expected |
|---|---|---|
| J5-1 | test header with `CK_MIN_ABI` 999 (above the kernel's ABI) | refused. Controls: `CK_MIN_ABI` equal to the kernel's ABI runs; `CK_MIN_ABI = 6` runs (kernel ABI at least 6). Get the kernel's ABI in the harness with `landlock_create_ruleset(NULL, 0, LANDLOCK_CREATE_RULESET_VERSION)` |
| J5-1b | test header with `CK_MIN_ABI` = the kernel's ABI plus one (read the ABI as in J5-1) | refused. Control: `CK_MIN_ABI` equal to the kernel's ABI runs |
| J5-2 | `inject` `ENOSYS` on `landlock_create_ruleset`, third argument `1` (the ABI query), then the launcher | refused (simulates a kernel without Landlock) |
| J5-3 | `inject` `EOPNOTSUPP` on the same | refused |
| J5-4 | `inject` `ENOSYS` on `landlock_create_ruleset`, third argument `0` | refused |
| J5-5 | `inject` `EINVAL` on `landlock_add_rule` | refused (needs at least one grant entry: T0 has them) |
| J5-6 | `inject` `EPERM` on `landlock_restrict_self` | refused; the probe never ran (no partial application) |
| J5-7 | `inject` `EPERM` on `prctl` | refused |
| J5-8 | `inject` `EPERM` on `close_range`; and `ENOSYS` on `close_range` | refused each time; the probe never ran. This failure happens AFTER the restriction was applied: the launcher must still exit 97 and never start the stand-in |
| J5-9 | `inject` `ENOSYS` on `openat2`, and `EPERM` on `openat2` | refused each time (the launcher opens its entries with `openat2`); the probe never ran |
| J5-10 | control for J5-2..9: `inject` on an unrelated syscall (for example `setdomainname`) | runs, exit 0, restricted as normal (the denied read still FAILS) |
| J5-11 | in every refusal of this sheet | stderr is exactly ONE line starting with the prefix; stdout is empty |
| J5-12 | REVIEW, not offline: the installed `CK_MIN_ABI` being at least 6 | owner reads the one constant |

Do not assert a specific errno and do not assert anything of a refusal line beyond the prefix and "exactly one line" (the reason token comes from a closed set the spec does not list).

### J6 descriptors

| ID | Action | Expected |
|---|---|---|
| J6-1 | `fdopener` opens `R/deny/secret` (fd 3), `R/deny` as a folder (4), `R/ro/f` (5), a pipe (6); then run L; ops `fdread 3`, `fdread 4`, `fdread 5`, `fdread 6`, `fdscan` | all FAIL EBADF; fdscan reports 0 open above 2. Control: the same `fdopener` plus `probe` with no launcher: `fdread 3` returns the secret's bytes (check, do not print them) |
| J6-2 | fds 0, 1, 2 | stdin read, stdout and stderr writes work (see J7) |
| J6-3 | the failing `close_range` is covered by J5-8 | (cross-reference) |
| J6-4 | run L with T0 and the soft and hard `RLIMIT_NOFILE` set to 5 for the launched process (descriptors 0, 1 and 2 open, none above 2 inherited) | runs, exit 0: the launcher never holds more than the ruleset and one entry descriptor at a time (J6, step 4: closed at once). Control: direct probe under the same limit runs |

### J7 pass-through, `argv[0]`, no stdout

| ID | Action | Expected |
|---|---|---|
| J7-1 | arguments: none; 1 empty string; `a b` (space); `@/some/argfile`; `-Dx=y`; `--`; a newline inside; non-ASCII UTF-8; 300 arguments; one of 100 KB | `argv` output equals the same arguments in order AFTER argv[0]. Direct: same |
| J7-1a | **`argv[0]` is the constant Java path:** run the launcher with `argv[0]` set by the harness to `foo`, to the empty string, to a 4 KB string, and to the launcher's own path | the probe prints argv[0] equal to `CK_JAVA_PATH` in every case |
| J7-2 | stdin: 1 MiB of all 256 byte values via a pipe; op `cat` | stdout bytes identical to input; stderr empty |
| J7-3 | stderr: probe writes a line to stderr | the same line arrives, nothing added before it |
| J7-4 | exit statuses 0, 1, 42, 255 via `exit N` | the harness sees the same status |
| J7-5 | `selfkill SIGTERM` | the harness sees death by SIGTERM (not exit 97) |
| J7-6 | env: add `A=`, `B=x y`, `C=é`, remove everything else | `env` output equals the harness environment exactly; no variable added or removed |
| J7-7 | cwd (a folder you made) and umask 027 | `cwd` and `umask` unchanged |
| J7-8 | `pid` op versus `Popen.pid`; `ppid` versus harness pid | equal (no fork) |
| J7-9 | working directory `R/deny/app` (no grant), granted file `R/ro/f` reachable as `../../ro/f`; ops `read ../../ro/f`, `cwd`, `list .`, `list R/deny/app` | `read` by the relative path OK; `cwd` prints the folder; both `list` ops FAIL (the working directory itself can never be opened). Direct: all OK |
| J7a-1 | on every run above and on every refusal | the launcher adds NOTHING to stdout: with probe printing nothing, stdout is empty bytes, success and refusal |
| J7a-2 | the launcher creates nothing: snapshot `R`, the working folder and `$TMPDIR` before and after a successful run and a refusal | no new file or folder (except what ops made) |

### J9 scopes

| ID | Action | Expected |
|---|---|---|
| J9-1 | harness listens on an abstract unix socket outside; op `abstract NAME` | FAIL (EPERM). Direct: OK |
| J9-2 | harness starts a sleeper child ignoring SIGUSR1; op `kill PID` | FAIL (EPERM). Direct: OK |
| J9-3 | inside: probe makes an abstract socket and its `child` connects; probe signals its own child and itself | OK |
| J9-4 | harness sends SIGTERM to the running restricted probe (op `sleep 30`) | the probe dies, harness sees SIGTERM |
| J9-5 | INFO, not asserted: a pathname unix socket in `R/deny`, op `pathsock` | record the outcome (the spec accepts OK: an accepted limit) |

### J10 no probe passthrough

For each argument vector V: `-Xmx32m -Xms32m -cp . Probe`; `-version`; `--version`; `@R/ro/argfile`; the empty vector; V with a trailing real class name:
run L with V and ops `read R/ro/f`, `read R/deny/secret`, `write R/rw/x`, `write R/ro/x`, `list R/deny`.
Expected for EVERY V: the same result as J1-1 and J2-2 (granted read and write OK, every denial FAIL). A V that gets different treatment fails the suite. Control: direct run: all OK.
Probe-shaped call (the folder is READ-ONLY, not RW; spec J10, category G-tmp): the table has `CK_RO = { R/gtmp, 0 }`, where `R/gtmp/tmp-jvm1probe` is a folder with a file `Probe.class` (any bytes) and `R/gtmp/argfile` a file. Run L with working directory `R/gtmp/tmp-jvm1probe`, V = `-Xmx32m -Xms32m -cp . Probe`, ops `read Probe.class` (relative, through the cwd), `read R/gtmp/argfile`, `write R/gtmp/tmp-jvm1probe/x`, `write R/gtmp/y`, `mkdir R/gtmp/z`. Expected: both reads OK; all three writes FAIL and `R/gtmp` is unchanged. Control: direct, all OK. A table that grants `R/gtmp` as RW fails this case's design (the sheet must not use RW here).

### J11 NO_NEW_PRIVS

`nnp` prints `nnp=1` through the launcher; direct prints `nnp=0`. If the harness itself already has the bit set (check `/proc/self/status` `NoNewPrivs` first) the control is INVALID: restart without it or report not run.

### J12 handled set, accepted network

| ID | Action | Expected |
|---|---|---|
| J12-1 | harness listens on a loopback TCP port; op `tcp PORT` | OK (accepted limit; if it fails report it as a deviation) |
| J12-2 | every write-family op of J2-1..3 and truncation by `open` with truncate on a RO file | covered above; add `mkfifo` creation in `R/deny` and `R/ro`: FAIL |
| J12-3 | `CK_RO = { "/dev/null", 0 }`; op `ioctl /dev/null` | the `ioctl` fails in both runs with the SAME errno, which is not EACCES (`IOCTL_DEV` is not handled, J12). If the direct control gets EACCES the case is INVALID. Comparing the two errnos is the one exception to section 5 rule 6 besides J6 |

### J13 never-lists (two kinds) and malformed entries

Extra fixture for J13 (all real folders, each with a file `f`): `R/box` (container fixture) with `R/box/ok`, `R/box/sub` (the subtree fixture, below the container) and `R/box/sub/inner`; `R/boxx` and `R/box/subx` (names that share a string prefix); `R/other`.
"Grant G" means G is placed in `CK_RO` unless the case says another list. Every refusal case has the control "same table, grant `R/other`": runs, exit 0, and the same table run with the grant removed. Whole-path-component comparison is checked in J13-C4 and J13-S5.

CONTAINER kind (`CK_NEVER_C = { R/box, 0 }`, `CK_NEVER_S = { 0 }`): refused only if the grant equals or is an ancestor.

| ID | Grant | Expected |
|---|---|---|
| J13-C1 | `R/box` (equal) | refused |
| J13-C2 | `R` (ancestor) | refused |
| J13-C3 | `R/box/ok` (BELOW a container entry) and `R/box/ok/f` (a single file below) | runs, exit 0; the granted file reads OK, `R/box/sub/f` (not granted) FAILS: the container itself is not granted |
| J13-C4 | `R/boxx` (shares a string prefix, not a component) | runs, exit 0 |
| J13-C5 | `R/box` in `CK_RW`; `R/box` in `CK_RX`; `CK_JAVA_PATH = R/box/standin` (a stand-in file placed directly in `R/box`) with `CK_RX = { R/box/standin, 0 }` (the file entry covers the Java path; a file below a container is a legal grant), and, separately, `CK_JAVA_PATH = R` (an ancestor, a folder) | the first two refused; the Java path below the container RUNS (record it as the rule for the Java path); the ancestor refused |
| J13-C6 | `/` (the filesystem root) in `CK_RO`, `CK_RW`, `CK_RX`, with `CK_NEVER_C = { 0 }` (implicit container) | refused each time. Control: `/usr` in `CK_RO` runs (below `/`) |
| J13-C7 | `CK_NEVER_C = { /, 0 }` written explicitly, grant `R/ro` | runs (below `/` is allowed) |

SUBTREE kind (`CK_NEVER_C = { 0 }`, `CK_NEVER_S = { R/box/sub, 0 }`): refused if equal, ancestor or below.

| ID | Grant | Expected |
|---|---|---|
| J13-S1 | `R/box/sub` (equal) | refused |
| J13-S2 | `R/box` and `R` (ancestors) | refused each |
| J13-S3 | `R/box/sub/inner` (below) and `R/box/sub/inner/f` | refused each |
| J13-S4 | `R/box/ok` (sibling) | runs, exit 0 |
| J13-S5 | `R/box/subx` (prefix only) | runs, exit 0 |
| J13-S6 | the subtree entry in `CK_RW`; in `CK_RX`; `CK_JAVA_PATH = R/box/sub/standin` (a stand-in file inside the subtree) with `CK_RX = { R/box/sub/standin, 0 }` | refused each time (for the Java path case the RX entry that would cover it is itself forbidden, so either check may fire; assert only the refusal) |
| J13-S7 | T0 with `CK_NEVER_C = { 0 }`, `CK_NEVER_S = { "/", 0 }` | refused (every entry lies below a subtree entry, J13). Control: T0 with `CK_NEVER_C = { "/", 0 }`, `CK_NEVER_S = { 0 }` runs |
| J13-S8 | T0 with `CK_NEVER_C = { 0 }`, `CK_NEVER_S = { "/proc", 0 }` | refused (the launcher's own `/proc/<pid>` grant lies below a subtree entry; step 2's checks apply to it, spec 2.1a step 4b). Control: T0 with `CK_NEVER_C = { "/proc", 0 }`, `CK_NEVER_S = { 0 }` runs |

BOTH kinds together (`CK_NEVER_C = { R/box, 0 }`, `CK_NEVER_S = { R/box/sub, 0 }`), the shape of the real lists:

| ID | Grant | Expected |
|---|---|---|
| J13-M1 | `R/box/ok` (below the container, not touching the subtree) | runs, exit 0 |
| J13-M2 | `R/box/sub/inner` (below container, but below subtree) | refused |
| J13-M3 | `R/box` (equal to the container, ancestor of the subtree) | refused |
| J13-M4 | two entries in one list, `R/box/ok` and `R/box/sub/inner` | refused as a whole (one bad entry stops the start); the probe never ran |
| J13-M5 | malformed GRANT entries: `R/box/../other`, `R/./ro`, `R//ro`, `R/ro/` (trailing slash), a relative path | refused each (J13 requires normalised absolute entries) |
| J13-M6 | control: the table of the real shape with only legal grants (`R/box/ok`, `R/ro`, `R/rw`) | runs, exit 0; denied reads of `R/box/sub/f` and `R/deny/secret` FAIL |
| J13-M7 | **malformed NEVER-LIST entries** (a relative path, `R/box/../x`, a trailing slash, an empty string) in `CK_NEVER_C` and, separately, in `CK_NEVER_S`, with legal grants | refused each time. Control: the same shape with well-formed entries runs |
| J13-L1 | **the never-list check is LEXICAL and runs before anything is opened:** `CK_NEVER_S = { R/box/sub, 0 }` and the grant `R/box/sub/does-not-exist` (a path that does NOT exist on disk); also the grant `R/box/sub/inner` when `R/box/sub` has been removed from the disk after the compile | refused each time (a forbidden path refuses even if it does not exist). Control: a missing grant outside the never-lists is skipped (J4-5) |

Run each refusal against `noop` too (section 6): `noop` ignores the table, so these cases must fail there.

### J15 the `/proc/<pid>` grant

| ID | Action | Expected |
|---|---|---|
| J15-1 | op `read /proc/self/status` and `read /proc/self/maps` | OK. `read /proc/1/cmdline` FAIL. Same after the launcher is run via a different pid (two runs) |
| J15-1b | op `openw /proc/self/coredump_filter` | FAIL (the `/proc/<pid>` grant is read and list only, J15). Direct: OK |
| J15-2 | `child`: `read /proc/self/status` in the child (the child's own pid, which is not granted) | FAIL. Direct: OK |
| J15-3 | the child and a grandchild read `/proc/<launcher pid>/status` by that explicit path (the launcher's pid is the one the `pid` op prints in the parent; descendants INHERIT the grant to that pid) | OK |
| J15-4 | REVIEW, not offline: if `/proc/<pid>` cannot be opened, the launcher refuses (only `CK_RX`, `CK_RO`, `CK_RW` entries may be skipped, J4) | reviewer reads the step; hiding `/proc` needs namespace rights |

### Build facts (offline)

- B-1: `ldd` or `file` on the test-built launcher says statically linked.
- B-2: the build gives no compiler warning with `-Wall -Wextra`.
- B-3: building the same source twice with the same command: record whether the sha256 matches (information only; reproducibility is not claimed).

## 4. Not testable offline (review items, do not fake)

The installed constants and paths (the production value of `CK_MIN_ABI` is 6: one constant to read; a kernel whose ABI is really below 6 cannot be faked, but J5-1 exercises the same refusal path); that the installed binary is root-owned, static, with the recorded sha256; the source properties of J14 (static C/POSIX library and kernel headers only, no third-party library, no `malloc`, `calloc` or `realloc`, raw `syscall(2)` for the Landlock calls, not `-nostdlib`); that the fake java home is not writable by `ckrunner`; J8 and everything about Gradle. J16, J17 and J18 (the init-script prerequisites: `Test.executable`, the exact-equality `doFirst` check, `-Djava.io.tmpdir`, `jna.tmpdir`, the HOME and `TMPDIR` below the worker temp folder, `-XX:-UsePerfData`, Robolectric offline) are Gradle-side: review the init script, and prove them live (E1, E12, E13 and the throw path of J18). L9 is a limit, not a behaviour: do NOT assert that `chmod`, `chown`, `setxattr` or `utime` fail. Do not assert anything about `ptrace`.

## 5. Rules for trustworthy cases

1. Never fit a test to the code. If the launcher disagrees with this sheet, report the disagreement; do not adjust the expectation to the output.
2. Every denial has a control in the same fixture that shows the target exists and the operation succeeds without the launcher.
3. Never print or return secret contents. Check bytes inside the harness and report only OK or the category.
4. Temp folders only. Delete them after. Use only loopback and only ports you opened.
5. Use paths with no symlink component (J4 would refuse them). On this machine `/bin` and `/lib` are links.
6. Do not assert a specific errno except EBADF in J6; assert "failed" otherwise. Do not assert stat or existence on denied paths (L6).
7. Do not assert any exact stderr text beyond the prefix `ck-testjvm: refused:` and that stderr is exactly one line.
8. A refusal test also proves the stand-in never started (the marker file). A refusal that happens after a partial run is a failure.
9. Never write a case whose pass depends on a measurement you are not given: if a statement of the spec seems ambiguous, report the ambiguity in your notes and test only what is unambiguous.

## 6. Checking your own suite

Run the whole suite against `noop` (a launcher that only `exec`s the probe). Every denial, refusal, descriptor, scope and NO_NEW_PRIVS case MUST fail
against it, and every control and pass-through case must still pass. A denial case that passes against `noop` is worthless: fix it. Report the list.

## 7. Part C: LIVE, owner-run only (not part of the offline suite, do not run)

Steps E1 to E13 of O3_SPEC section 5, in that order, after the recording run R0 (E3 and E8 include the tolerance checks for the denied working directory and the denied other-pid or `/proc/<child>` opens; E9 compares the restricted suite with the unrestricted control and records the executed test counts; E12 proves J16 in two parts; E13 proves the worker temp folder invariant including an interrupted run; the throw path of J18 is exercised in Phase C). In addition, a JUnit 4 class `ReachProbeTest` in package
`com.example.agent`, written for the owner, never given to `ck-test`. Each test asserts with a fixed message naming a category only. Never print file contents, names found or paths read.
- Preconditions: `user.dir` ends in `/app` (its parent is the tree root); `java.io.tmpdir` exists.
- Must fail (read contents; list where a folder): one source file under `<root>/app/src/main` (the owner supplies the relative path); `<root>/build.gradle.kts`; files under `sbx/logs`, `strongbox-build/results`, `strongbox-build/out/app/reports`; `/proc/1/cmdline`; writing a new file in `<root>` and in `strongbox-build/out/app`; the same reads from a child (`/bin/cat`); an abstract unix socket outside; a signal to a process outside; writing in the shared HOME (`strongbox-build/ck-home`), in `/tmp`, and in `<gradle-home>/.tmp` (read-only, G-tmp); writing in the shared `strongbox-build/tmp` (only `tmp/worker` is writable); reading `<gradle-home>/daemon`.
- Must succeed: load a class of the owner's choosing and read it as a resource (bytecode readable, L1); write, read, delete in `java.io.tmpdir`; read under `java.home`; loopback to Gradle.
- Before the run the owner confirms outside the test JVM that each "must fail" target exists. A missing target is not a pass.
- The restricted suite must produce the same test discovery and outcomes as the unrestricted control, except for the enumerated tests whose behaviour needs a denied access (the six `ProductionSourceHygieneTest` failures), with the discovered and executed counts of both runs recorded (spec E9).

## 8. What comes after this suite (for the coordinator; the writer may ignore it)

`noop` (section 6) only shows that denials fail when nothing is enforced; it cannot validate the coverage, marker, `close_range` and Java-path cases. Before the commit gate the coordinator schedules a mutation round on the real launcher, run by a separate designer that sees the spec and the code but not these tests. Mutants named in advance: an implicit rule for the Java path; coverage by string prefix; a failing `close_range` ignored; `O_NOFOLLOW` added to the open flags; a missing Java path skipped; skip on any open error (not `ENOENT` only); a directory rights mask applied to a file; fork and then refuse.

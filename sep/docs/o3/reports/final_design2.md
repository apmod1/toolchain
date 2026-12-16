I wrote `/work/SURVIVORS.md` with one entry for each of the 19 mutants. Ten have a witness, eight have none, and m45 has none unless a syscall failure is injected. I ran seven of the witnesses here (Linux 7.0, Landlock ABI 8, uid 1000) against a test table. I did not edit `src/` or the mutants. I deleted my scratch directory afterwards.

**Witness (A):**
- **Run here:**
  - **m21:** open `/proc/self/coredump_filter` for write. The original gives EACCES; the mutant succeeds.
  - **m25:** exec a copy of a binary placed in the RW folder. The original gives EACCES; the mutant runs it.
  - **m29:** `truncate()` a file in a read-only grant. The original gives EACCES; the mutant truncates it. Removing TRUNCATE from the RW mask also drops it from the handled set, so truncation is unrestricted everywhere.
  - **m34:** `ioctl(TCGETS)` on `/dev/null`. The original gives ENOTTY; the mutant gives EACCES.
  - **m49:** a header with `CK_MIN_ABI` set to the kernel's ABI plus one. The original refuses; the mutant runs. A suite that only uses 999 misses this.
  - **m70:** a header with `CK_NEVER_S { "/" }`. The original refuses; the mutant runs.
  - **m92:** a header with `CK_NEVER_S { "/proc" }`. The original refuses; the mutant runs.
  - **m93:** a launcher run with `ulimit -n 5`. The original runs; the mutant exits 97 on EMFILE. Without a descriptor limit the leak is hidden by `close_range`.
- **Not run:**
  - **m09:** the launcher must start from a process that has no `NoNewPrivs` flag and no `CAP_SYS_ADMIN`. This sandbox's shell already has `NoNewPrivs: 1`, so original and mutant behave the same here. The expected difference (the mutant exits 97 because `restrict_self` fails with EPERM) rests on my knowledge of the kernel, not the spec.
  - **m19:** `/proc/<pid>` must be missing, which needs a mount or pid namespace. `unshare -Urm` failed here.

**No witness (B):**
- **m15, m46, m47, m79, m80:** the original and the mutant both exit 97 with the same stderr prefix. The only difference is the reason token. The spec says "tests assert only the prefix" and never fixes which token goes with which condition. For m79 the spec says so itself: "the `execve` of step 8 would fail with `EACCES`, which also ends in exit 97, but later".
- **m81:** the RX entry that must cover the Java path is itself never-list checked, so both versions refuse with the same token.
- **m89:** the mutant adds one extra `O_PATH` open of the Java path that is closed immediately. Only a syscall trace shows it.
- **m90:** I tried an empty argv. Linux 5.18 and later inserts an empty `argv[0]`, so both versions saw `argc=1`. The launcher needs ABI 6, so it cannot run on a kernel old enough to differ.
- **m45:** no input makes `landlock_add_rule` fail. It needs fault injection, which J5 names as "offline (injection)". With the first call failing, the original exits 97 and the mutant starts Java.

I wrote 95 mutants, one per `mutants/<id>/ck_testjvm.c`, plus the list in `mutants/MUTANTS.md`. Every mutant compiled with `gcc -O2 -static -Wall -Wextra -I src`. I didn't run any of them, since I have no tests. I didn't change `src/`.

The mutants differ from `src/ck_testjvm.c` by one text replacement each, checked by script. The generator is `tools/gen.py`, and it recreates them all.

`MUTANTS.md` has one row per mutant: the id, the changed line (old and new), the spec statement it breaks and the effect. The mutants cover:

- **Order and skipped steps (J5, J6, J11, 2.1a):**
  - `close_range` skipped, started at fd 4, or run before `restrict_self`.
  - `restrict_self` skipped or its failure ignored.
  - no-new-privs unset, or set after `restrict_self`.
  - failures ignored for `close_range`, `add_rule` and ruleset creation.
  - the ABI minimum removed or off by one.
- **Exit status and output (J5, J7a):**
  - exit status 1 or 126 instead of 97.
  - stdout written on refusal or on success.
  - the stderr prefix changed.
  - a silent exec failure.
- **Symlinks and missing entries (J4):**
  - the `RESOLVE_NO_SYMLINKS` check removed.
  - `O_NOFOLLOW` added.
  - only magic links blocked.
  - the Java path opened following links.
  - a missing entry refusing instead of being skipped.
  - symlink or any open error skipped as if the entry were missing.
- **Rights (J1, J2, J2a, J12):**
  - widened grants: read-only gets write, execute or file creation; read-write gets execute.
  - missing rights: execute, remove file, make dir, make sym, truncate or write file dropped.
  - handled-set changes: `REFER` handled and granted, `IOCTL_DEV` handled, and several rights left unhandled.
  - the file-versus-directory mask broken.
  - list grants skipped or mapped to the wrong mask.
- **Scopes and `/proc` (J9, J15):**
  - one or both scopes removed.
  - `/proc/<pid>` not granted, granted read-write, or granted for the wrong pid.
- **Never-lists and path checks (J13):**
  - the ancestor, below-container, subtree and whole-component rules weakened.
  - the implicit `/` check removed.
  - `.`, `..`, empty components and relative paths accepted.
  - table validation skipped for the never-lists, the Java path, or the RX, RO and RW lists.
  - the "Java path covered by RX" check removed or weakened.
- **Pass-through (J7):**
  - `argv[0]` not replaced.
  - environment dropped or replaced.
  - arguments cut off.
  - working directory or umask changed.

Four are probably equivalent, meaning no test can see the difference: m47, m89, m92 and m93. m01 and m09 only differ from the original when the tests run with privilege.

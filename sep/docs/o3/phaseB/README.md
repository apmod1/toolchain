# O3 Phase B drafts (2026-12-16)

**Status.** DRAFT. Nothing here is approved, installed, committed or run. The whole grant table stays unapproved until the live evidence (E3, E10, E12) and the owner's own review. Q12 (is the `/proc/<pid>` grant enough for the JVM) stays open.

| File | What it is |
|---|---|
| `ck_grants.production.h` | draft table for the runner layout; every entry has its row and source |
| `table.diff` | that table against the implementer's default header |
| `check_table.py`, `check_output.txt` | read-only static check (runs no launcher) and its result |
| `drafts/`, `drafts.diff` | copies of the init script, `sb_build.sh` and `ck-run-gradle` with the proposed changes |

## Findings
1. `/proc/net` is a symlink to `self/net`, so the entry `/proc/net/if_inet6` (spec row P, and the implementer's default header) makes the launcher refuse EVERY run. It is dropped. Whether the JVM needs it, and whether the own-pid grant covers it, is for E3.
2. `/proc/<pid>` passes the never-lists with `/proc` as a container. `/proc` must never be a subtree entry.
3. Every other entry exists and has no link in its path, except `tmp/worker`, which `sb_build.sh` creates per run.
4. Only `ck-test` runs `Test` tasks (`ck-code` and `ck-mutant` only compile), so the init-script change affects no other role. It does affect any manual use of the wrapper.

## Left out on purpose
- X11, xcb and ALSA libraries (needed only by the graphical AWT and sound libraries of the JDK). Add only if E3 shows a denial.
- `/dev/null` (row D unreconciled; default is not granted for writing, and no read grant was recorded).
- The H12 listener.
- Install and `sudo` lines: they belong to Phase C preparation.

## Proposals the owner decides at install
- Launcher location: `/opt/ck-testjvm/`, fake java home `/opt/ck-testjvm/jhome` (root-owned, outside the `ckbuild`-writable build disk). The same string is in `Test.executable` and the J18 check.
- `libstdc++.so.6.0.35` is a versioned file name: an OS update can change it, which means a recompile and reinstall.

## Not done
The launcher was compiled with the draft table (no warnings) but never run with it. The offline sandbox variant (`sep/sandbox/`) is not changed.

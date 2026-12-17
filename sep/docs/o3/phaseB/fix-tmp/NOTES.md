# Draft: ck-run-gradle empties tmp/worker before a test run (not installed)

Files: `ck-run-gradle` (new), `ck-run-gradle.orig` (copy of the installed file, rollback source), `fix.diff`.

sha256
- orig: `fd757c9c08df599d78411a46a7e3141d555a4e9c9e758916c6fd6554b972b178`
- new: `eb56092167e34fab4a18dd80fc1a37a5538b68b80d33725511855c643a4b5e05`

## What
Only for `:app:testDebugUnitTest`, after the test-results removal and as ckrunner:
1. Refuse (exit 3) unless `tmp`, `tmp/worker` and `tmp/worker/home` are real folders (not links).
2. Give ckrunner u+rwx on its own locked-down folders, then delete the contents of `worker` and of `home`.
3. Refuse if anything is left.

Compile runs and `--reap` are unchanged.

## Why
The worker's mode 700 folders cannot be removed by `sb_build.sh` (vboxuser), so invariant W fails.

`worker` and `home` are emptied in place, not recreated (a deliberate departure from the proposal). `sb_build.sh` runs `chmod g+w` on them as vboxuser. chmod by a non-owner fails, so a ckrunner-owned `home` that survived its `rm -rf` would block every later run.

A refusal appears in `build-<name>.log` and fails the run. A direct wrapper call without `sb_build.sh` having made the folders is refused.

## No cleanup after the run
The wrapper still ends with `exec`. W only needs a clean start. Consequences:
- Leftovers (235 folders after one run) stay on the build disk until the next test run.
- `sb_build.sh`'s `rm -rf $M/tmp` (start and end) will still print "Permission denied". That alone does not mean the fix failed.
- Removing them after a run would need a new wrapper mode (e.g. `--clean-tmp`) and an `sb_build.sh` change.

## Risks and findings
- The link checks are hygiene. The wrapper only has ckrunner's rights.
- Not fixed, owner side: `tmp` is group-writable without the sticky bit, so ckrunner can rename `worker` or replace it with a link. `sb_build.sh`'s `mkdir -p` / `chmod g+w` follow links. A replaced `worker` can also make `sb_build.sh` refuse until the owner runs `sudo -u ckrunner find /media/temp_storage/strongbox-build/tmp -mindepth 1 -delete`.
- Assumes no surviving ckrunner process and the build lock held. `ck_run.py` reaps first; a direct `sb_build.sh` run does not. A survivor still writing leads to a refusal or a file appearing after the check.
- `CK_SANDBOX=1` uses `ck-sandbox-run`, not this file; not covered.
- After install, the repo copy `toolchain/sep/ckrunner/ck-run-gradle` differs until updated.

## Tests that anchor on this file (not run)
- `sep/test_handoff.py` (wrapper section, about lines 127-150): runs a copy with `BUILD` replaced. Its test-task call has no `tmp/`, so it will now exit 3 after removing the results. The case only checks the removal, so it should still pass. No case covers the new cleanup.
- `sep/mutate_handoff.py` lines 7, 24, 25: anchor on `ARGS+=(--no-configuration-cache)`, the path check and `umask 002 `. All unchanged.
- `ck_run.py` calls `--reap` only; unchanged.

## Verified
`bash -n`; a copy with `BUILD` in a throwaway folder and a fake `gradlew`, all as one user:
- locked (000/500/700) folders, hidden entries and planted links are removed, link targets kept, `home` keeps its inode;
- a compile task leaves `worker` alone;
- missing `tmp`, or `tmp`, `worker`, `home` as links, are refused without running Gradle.

## Not verified
The real two-user case (ckrunner and vboxuser), a real Gradle run, the existing tests and mutation scripts, the sudo path.

## Owner steps (no build may be running)
Install:
```
sha256sum /home/vboxuser/ck-o3-iso/phaseB/fix-tmp/ck-run-gradle
cmp /usr/local/bin/ck-run-gradle /home/vboxuser/ck-o3-iso/phaseB/fix-tmp/ck-run-gradle.orig && echo unchanged
sudo install -o root -g root -m 755 /home/vboxuser/ck-o3-iso/phaseB/fix-tmp/ck-run-gradle /usr/local/bin/ck-run-gradle
sha256sum /usr/local/bin/ck-run-gradle
```
Check (uses the full copy `ck-run/o3-full`; if it is gone, recreate it as in PHASE_C_INSTALL.md section 7):
```
B=/media/temp_storage/strongbox-build
mkdir -p $B/tmp/worker/home && chmod g+w $B/tmp $B/tmp/worker $B/tmp/worker/home
sudo -u ckrunner sh -c "mkdir -m 700 $B/tmp/worker/ck-stale && echo x > $B/tmp/worker/ck-stale/f"
~/toolchain/sb_build.sh $B/ck-run/o3-full < /dev/null
test ! -e $B/tmp/worker/ck-stale && echo cleared
grep 'refused: worker' $B/build-o3-full.log || echo no-refusal
ls -A $B/tmp/worker | wc -l
~/toolchain/sb_build.sh $B/ck-run/o3-full < /dev/null
ls -A $B/tmp/worker | wc -l
```
Expect `exit=0`, `cleared`, `no-refusal`, and two similar counts (not doubled). Then run E13 and the cleanup in PHASE_C_INSTALL.md section 7.

Rollback:
```
sudo install -o root -g root -m 755 /home/vboxuser/ck-o3-iso/phaseB/fix-tmp/ck-run-gradle.orig /usr/local/bin/ck-run-gradle
sha256sum /usr/local/bin/ck-run-gradle
```

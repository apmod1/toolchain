H11 O3 experiment files, 2026-12-14. EXPERIMENT ONLY: not the launcher, not reviewed, not for installation, owner layout (paths under /media/temp_storage/o3-exp,
/media/temp_storage/gradle-home-owner, ~/toolchain/jdk). They exist so the results in ../H11_DECISIONS.md section 3.10 can be reproduced and so the later implementer sees what was tried.
proto.c            the throwaway C launcher (Landlock allowlist, scopes, NO_NEW_PRIVS, closes descriptors above 2, execs the real java; has a debug re-exec under strace).
gen_grants.py      writes grants.h from the recording (realpath checks, ELF interpreter and ldconfig added by hand).
grants.h           the generated table that was used (owner layout; the production table does not exist yet).
ReachProbeTest.kt.txt   the probe test (rename to ReachProbeTest.kt under app/src/test/java/com/example/agent/ of a throwaway tree).
exp.init.gradle.txt     the scratch init script: Test.executable plus the prerequisites (jna.tmpdir, user.home, Robolectric offline, TMPDIR, HOME, -XX:-UsePerfData).
run_probe.sh.txt        runs the probe test restricted, then as a control with the unrestricted strace wrapper.
Build: gcc -O2 -static -Wall -Wextra -Wno-unused-parameter -o proto proto.c   (needs grants.h beside it).
inject.c                    seccomp injector: makes one syscall fail with a chosen errno, then execs a program (unprivileged); used to test the prototype's fail-closed paths. Build: gcc -O1 -static -o inject inject.c
exp.init.assert.gradle.txt  init variant with an execution-time check (doFirst) that Test.executable is still the launcher.
exp.init.launcher.gradle.txt  init variant that also sets javaLauncher explicitly to the real JDK (negative control for validateExecutableMatchesToolchain).
run_checks.sh.txt           runs the two variants on ExampleRobolectricTest.

Reproducibility (corrected after the fact check, 2026-12-14): these files reproduce the results only PARTLY. Not stored here: the recording wrapper (`fakejdk/bin/java.strace-wrapper`), the fake-JDK symlink recipe, the tree setup and the recording-run init script. The `*.gradle.txt` and `*.sh.txt` files must be renamed (drop `.txt`) before use;
`run_checks.sh.txt` expects `exp.init.assert.gradle` and `exp.init.launcher.gradle` beside it, and the prototype `proto` built into `fakejdk/bin/java`. The recording-run evidence file does not itself say that the pid names 876719 and 876672 are hsperfdata file names (that note is in ../H11_DECISIONS.md 3.9).

O3 probes of 2026-12-15: box_landlock_probe.c, openat2_probe.py, BOX_PROBE_RESULTS_2026-12-15.txt (Landlock, the two scopes and the injector inside a bwrap --unshare-all box; the openat2 flag table behind J4 of ../O3_SPEC.md).

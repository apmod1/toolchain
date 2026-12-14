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

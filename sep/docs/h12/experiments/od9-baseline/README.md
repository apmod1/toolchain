# OD9 baseline: a test JVM that calls System.exit, under the O3 launcher, WITHOUT the H12 listener (2026-12-20)

**What it is.** The part of the OD9 live checks that can run before H12 is merged or installed (owner, 2026-12-20: "Do the od9 check what you proposed"). It shows what the installed O3 path does today with a killed test JVM, as the "before" for the listener. It does NOT test the H12 listener, the J18 probe, the 491 count, or the default timeout: those need the merge and the root install.

**How.** A throwaway tree `strongbox-build/ck-run/h12-base` (the app at `747ed8f` from `git archive`, plus one invented Kotlin test `ExitProbeTest.kt`, in this folder: `System.exit(3)`), NOT in any agent workspace. Run through `~/toolchain/sb_build.sh <tree> --tests '*.ExitProbeTest'` (the wrapper accepts only `*.ClassName`: the first attempt with a fully qualified pattern was refused before Gradle started, `refused: bad --tests pattern`, exit 2, nothing measured). Path: sudo wrapper `ck-run-gradle` as `ckrunner`, installed init script `redirect-build.init.gradle` (O3 active; the log shows `JAVA_TOOL_OPTIONS: -XX:-UsePerfData`), Gradle 9.3.1.

**Result (one run).**
- Exit status 1 (`exit=1`), 3 min 28 s wall (BUILD FAILED in 3 min 25 s; it includes the compile of the app).
- Gradle: `Execution failed for task ':app:testDebugUnitTest'. > Test process encountered an unexpected problem. > Process 'Gradle Test Executor 1' finished with non-zero exit value 3`.
- The copied XML: `tests="1" skipped="1" failures="0"`, one `<testcase name="exits">` with a `<skipped/>` child (this folder).
- So under the O3 launcher a test that calls `System.exit` behaves as it did in the probe without the launcher (`c-verify/`): the same Gradle message, exit value N, skipped=1, no failure element. The launcher changed nothing visible for this case.
- What the agent would see through `ck_run.py` was NOT rendered here (the run went through `sb_build.sh`, not `ck_run.sh`); from the XML it would be `TESTS: run 1, failed 0, skipped 1` with `BUILD FAILED`, as the spec says (inferred).

**Side facts.**
- `sb_build.sh` printed 235 `rm: cannot remove ... tmp/worker/resource-loader...: Permission denied` lines: leftover folders of earlier runs (Dec 17) owned by `ckrunner`. Harmless: `ck-run-gradle` lines 45-58 empties `tmp/worker` as `ckrunner` before every test run and refuses to run (exit 3) if it is not empty. Checked: before this run `tmp/worker` held about 236 such folders, afterwards only `home`. See `run2.stdout.txt`.
- The preflight line `test ! -e $B/tmp && echo clean` did not print `clean` before the run (the folder existed, with those leftovers); the run was not stopped for it; it did not matter, for the reason above.
- NOT done: a hang run (without the listener there is no 1200 s default; only the runner's own 1800 s limit would stop it), a kill from outside, the J18 probe, the 491 count, anything with the listener.

**Left in place** (nothing was deleted): the throwaway tree `strongbox-build/ck-run/h12-base`, `strongbox-build/build-h12-base.log`, `strongbox-build/results/h12-base/`.

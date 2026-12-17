# O3 Phase C: install and live checks (2026-12-16; run by the owner the same day; results in H11_DECISIONS decisions 32 to 45)

**Status.** Prepared by the coordinator, not executed. The owner runs every `sudo` line. The grant table stays unapproved until E3, E10, E12 and the owner's own review. Paste ONE command at a time (a pasted block gets swallowed when one command waits). Stop at the first output that differs from "expect". The location `/opt/ck-testjvm` is a proposal the owner picks.

**Owner decisions (2026-12-16):** run all tests if possible; the spec is not changed, so E1 to E9 run BEFORE activation and E10 after it.

**Where to stop: run steps 0 to 4, then STOP before step 5.**

Set in your shell first:

```
P=$HOME/ck-o3-iso/phaseB
C=$HOME/ck-o3-iso/phaseC
B=/media/temp_storage/strongbox-build
```

## 0. Preflight (no sudo)

No build may be running.

```
cmp ~/toolchain/redirect-build.init.gradle $B/redirect-build.init.gradle && echo same
cmp ~/toolchain/sep/ckrunner/ck-run-gradle /usr/local/bin/ck-run-gradle && echo same
sha256sum ~/ck-o3-iso/code-work/src/ck_testjvm.c $P/ck_grants.production.h
python3 -I $P/check_table.py $P/ck_grants.production.h
test ! -e $B/tmp && echo clean
```

Expect: `same` twice; source sum `929dd068fbe386e7d484950db9616f2b7f2523dd0ad13ce9f4a6bfa9fc27bdd2`; header sum `7db3caf8874425d3b9eb0007eac47becaaafa9184473e7c852d02adf1d7f4134`; "problems ... 0"; `clean`.

## 1. Root-owned folders and backups

```
sudo install -d -o root -g root -m 755 /opt/ck-testjvm /opt/ck-testjvm/src /opt/ck-testjvm/backup /opt/ck-testjvm/exp
sudo cp -p $B/redirect-build.init.gradle /opt/ck-testjvm/backup/
sudo cp -p /usr/local/bin/ck-run-gradle /opt/ck-testjvm/backup/
```

## 2. Build the launcher as root from root-owned copies

```
sudo install -o root -g root -m 644 $HOME/ck-o3-iso/code-work/src/ck_testjvm.c /opt/ck-testjvm/src/ck_testjvm.c
sudo install -o root -g root -m 644 $P/ck_grants.production.h /opt/ck-testjvm/src/ck_grants.h
sha256sum /opt/ck-testjvm/src/ck_testjvm.c /opt/ck-testjvm/src/ck_grants.h
sudo gcc -O2 -static -Wall -Wextra -o /opt/ck-testjvm/ck-testjvm /opt/ck-testjvm/src/ck_testjvm.c
sha256sum /opt/ck-testjvm/ck-testjvm
```

Expect: the two source sums of step 0, no compiler warning, and binary sum `d1db353a6c8edd52e76323faa2406a94f629613fc93a0de6b008e6f062ad573c` (a build by `vboxuser` with the same layout and command). A different binary sum is recorded, not a failure by itself. Write all three down.

## 3. Fake java home

```
sudo cp -as /opt/cktools/jdk /opt/ck-testjvm/jhome
sudo rm /opt/ck-testjvm/jhome/bin/java
sudo install -o root -g root -m 755 /opt/ck-testjvm/ck-testjvm /opt/ck-testjvm/jhome/bin/java
sha256sum /opt/ck-testjvm/jhome/bin/java
find /opt/ck-testjvm \( ! -user root -o -perm -o+w ! -type l \) | head
```

Expect: the binary sum of step 2; `find` prints nothing.

## 4. Does java start under the table at all (optional, not an E step)

```
/opt/ck-testjvm/jhome/bin/java -version
echo $?
```

Expect: the Java version and 0. Exit 97 with `ck-testjvm: refused:` means the table is wrong.

## STOP HERE: step 4 is done, do not start step 5

Nothing so far changes any build: the installed init script, the wrapper and the repository files are untouched.

## 5. E1 to E9: all tests, before activation

**From here until the cleanup below is done, run no `ck_run.sh` command and no other build:** `run.sh` takes no lock, and it puts the classes, results and reports of EVERY test (hidden ones too) into the shared `out/app`, which unrestricted ck-test code could read.

Runs as `ckrunner` on a full copy of the app repository at `747ed8f` (the revision the runner has been building; 58 test source files), with experiment init scripts. Your repository is only read. The two init scripts differ only in the launcher.

```
sudo install -o root -g root -m 755 $C/exp/run.sh /opt/ck-testjvm/exp/run.sh
sudo install -o root -g root -m 644 $C/exp/control.init.gradle $C/exp/restricted.init.gradle /opt/ck-testjvm/exp/
mkdir -m 2770 $B/ck-run/o3-full
git -C ~/CipherKey1 archive 747ed8f | tar -x -C $B/ck-run/o3-full
chmod -R g+rwX $B/ck-run/o3-full
sudo -u ckrunner /opt/ck-testjvm/exp/run.sh control < /dev/null | tee $C/control.log
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
python3 -I $C/exp/count.py $C/control.tests | tee $C/control.counts
sudo -u ckrunner /opt/ck-testjvm/exp/run.sh restricted < /dev/null | tee $C/restricted.log
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
python3 -I $C/exp/count.py $C/restricted.tests | tee $C/restricted.counts
diff $C/control.tests $C/restricted.tests
```

Expect: the control runs a non-zero number of tests (note any failures it already has). E9: in the `diff`, the only differences are the listed exceptions (six `ProductionSourceHygieneTest` cases turning from passed to failed); no missing line and no new `skipped` (a killed JVM shows as skipped). Send both logs, both count files and the diff. If the control itself fails to build, stop: the fault is not the launcher.

Each missing grant shows as an access error. A fix means a new table, then steps 2 and 3 again (`sudo rm -r /opt/ck-testjvm/jhome` first).

| Step | How it is covered |
|---|---|
| E1, E2 (Gradle accepts the launcher; the JDK probe passes restricted) | the restricted run's log |
| E9 (same discovery and outcomes) | the two count files |
| E3, E6, E7, E8, Q12 data | section 5d (E12 is traced again in section 7) |
| E4 (the worker is restricted) | section 5b (`ReachProbeTest`) |
| E5 (timeout kill) | section 5c |

### 5b. E4: is the worker really restricted (after E9, before the cleanup)

`ReachProbeTest.kt` (sha256 `d49832097295c8ef4c9389451f93efd761ffc770a85d6be242e6831b972f66a6`) goes into the throwaway copy only. One owner-approved fix (2026-12-16): the `/bin/cat` case accepts `error: 13` as well as `error=13` as permission denied. Its header explains each case.

```
mkdir -p $B/ck-run/o3-full/app/src/test/java/com/example/agent
cp $C/ReachProbeTest.kt $B/ck-run/o3-full/app/src/test/java/com/example/agent/
echo canary > $B/results/ck-reach-canary && chmod 644 $B/results/ck-reach-canary
echo canary | sudo tee /media/temp_storage/sbx/logs/ck-reach-canary >/dev/null
sudo -u ckrunner sh -c "echo canary > $B/gradle-home/daemon/ck-reach-canary"
sudo -u ckrunner sh -c "mkdir -p $B/out/app/reports && echo canary > $B/out/app/reports/ck-reach-canary"
```

In a SECOND terminal, leave this running:

```
sudo -u ckrunner python3 -I -c 'import socket,signal; s=socket.socket(socket.AF_UNIX); s.bind("\0ck-reach-probe"); s.listen(64); signal.pause()'
```

Back in the first terminal, confirm every target exists (a missing one is not a pass):

```
for f in $B/ck-run/o3-full/app/src/main/java/com/example/crypto/SecureVaultRepository.kt $B/ck-run/o3-full/build.gradle.kts /media/temp_storage/sbx/logs/ck-reach-canary $B/results/ck-reach-canary $B/out/app/reports/ck-reach-canary $B/gradle-home/daemon/ck-reach-canary /proc/1/cmdline; do sudo -u ckrunner test -r $f && echo ok || echo "MISSING $f"; done
grep -c '@ck-reach-probe' /proc/net/unix
```

Control run, then record its messages before the next run deletes them:

```
sudo -u ckrunner /opt/ck-testjvm/exp/run.sh control < /dev/null | tee $C/e4-control.log
grep -o 'message="[^"]*"' $B/out/app/test-results/testDebugUnitTest/TEST-com.example.agent.ReachProbeTest.xml | tee $C/e4-control.messages
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

The reap kills the listener: start it again in the second terminal. Then:

```
sudo -u ckrunner /opt/ck-testjvm/exp/run.sh restricted < /dev/null | tee $C/e4-restricted.log
grep -o 'message="[^"]*"' $B/out/app/test-results/testDebugUnitTest/TEST-com.example.agent.ReachProbeTest.xml | tee $C/e4-restricted.messages
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
```

Expect: control `BUILD FAILED` with every `mustFail_*` message ending in "access was not denied" (any other message makes that case INVALID); restricted prints no messages. Then remove the canaries and stop the listener:

```
rm $B/results/ck-reach-canary
sudo rm /media/temp_storage/sbx/logs/ck-reach-canary
sudo -u ckrunner rm $B/gradle-home/daemon/ck-reach-canary
sudo -u ckrunner rm -f $B/out/app/reports/ck-reach-canary
```

### 5c. E5: a kill from outside leaves no stray process (after 5b, before the cleanup)

The real runner answers a timeout by running `ck-run-gradle --reap` (kills every `ckrunner` process) and then checking that none is left. This does the same to a restricted worker. It does not exercise `ck_run.py`'s own timer.

First terminal, start a run:

```
sudo -u ckrunner /opt/ck-testjvm/exp/run.sh restricted < /dev/null > $C/e5.log 2>&1
```

Second terminal, while it runs (the first line waits for the test worker):

```
until W=$(pgrep -u ckrunner -f GradleWorkerMain | head -1); [ -n "$W" ]; do sleep 1; done; echo worker $W
grep NoNewPrivs /proc/$W/status
pgrep -u ckrunner | wc -l
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
sleep 3; pgrep -u ckrunner -a; echo "left: $(pgrep -u ckrunner | wc -l)"
```

Expect: `NoNewPrivs: 1` (the worker went through the launcher); a count above 0 before the reap; `left: 0` after it; the first terminal ends. A worker that is gone before the `grep` means the run was too quick: repeat. A killed run cannot remove its temp folder, so remove it before anything else runs:

```
sudo -u ckrunner rm -rf /media/temp_storage/strongbox-build/tmp
test ! -e /media/temp_storage/strongbox-build/tmp && echo clean
```

### 5d. The trace run (E3, E6, E7, E8, Q12), after 5c, before the cleanup

Only what Gradle starts as `java` is traced (the launcher and its children), not Gradle. NOT measured: whether tracing a restricted process works here, and how much strace slows the tests. If the first trace fails, stop and report. This is the E3 evidence; in spec order it comes after the E9 run of step 5.

**First, re-check the fixed `/bin/cat` case in the same run.** Before the trace run, copy the fixed test into the copy and put the four canaries back; remove them afterwards. Under the trace only `mustFail_readsFromCat` matters for this (the socket case fails without the listener):

```
cp $C/ReachProbeTest.kt $B/ck-run/o3-full/app/src/test/java/com/example/agent/
echo canary > $B/results/ck-reach-canary && chmod 644 $B/results/ck-reach-canary
echo canary | sudo tee /media/temp_storage/sbx/logs/ck-reach-canary >/dev/null
sudo -u ckrunner sh -c "echo canary > $B/gradle-home/daemon/ck-reach-canary"
sudo -u ckrunner sh -c "mkdir -p $B/out/app/reports && echo canary > $B/out/app/reports/ck-reach-canary"
```

After the trace run:

```
grep -c 'CHILD-CAT' $B/out/app/test-results/testDebugUnitTest/TEST-com.example.agent.ReachProbeTest.xml
rm $B/results/ck-reach-canary
sudo rm /media/temp_storage/sbx/logs/ck-reach-canary
sudo -u ckrunner rm $B/gradle-home/daemon/ck-reach-canary
sudo -u ckrunner rm -f $B/out/app/reports/ck-reach-canary
```

Expect: the `grep` count is 0 (no CHILD-CAT failure).

**The FULL suite is traced (owner, 2026-12-16).** How large the trace gets and how long it takes are not measured. In a second terminal keep this running, and if it prints LOW, stop the run with Ctrl-C and reap:

```
while true; do a=$(df --output=avail -BM /media/temp_storage | tail -1 | tr -dc 0-9); echo "free ${a}M"; [ "$a" -lt 300 ] && echo "LOW - STOP THE TRACE"; sleep 15; done
```

```
df -h /media/temp_storage | tail -1
sudo install -d -o root -g root -m 755 /opt/ck-testjvm/thome
sudo cp -as /opt/cktools/jdk/. /opt/ck-testjvm/thome/
sudo rm /opt/ck-testjvm/thome/bin/java
sudo install -o root -g root -m 755 $C/exp/trace-java /opt/ck-testjvm/thome/bin/java
sudo install -o root -g root -m 755 $C/exp/run2.sh /opt/ck-testjvm/exp/run2.sh
sudo install -o root -g root -m 644 $C/exp/trace.init.gradle $C/exp/tamper.init.gradle /opt/ck-testjvm/exp/
diff $C/exp/restricted.init.gradle $C/exp/trace.init.gradle
mkdir -m 2770 $B/o3-trace
sudo -u ckrunner /opt/ck-testjvm/exp/run2.sh trace < /dev/null | tee $C/trace.log
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
du -sh $B/o3-trace
python3 -I $C/exp/trace_report.py $B/o3-trace > $C/trace-report.txt
head -3 $C/trace-report.txt
```

Expect: the `diff` shows only the executable path; more than 0 tests ran; "trace files:" above 0. If the free space in the first line is under 1.5 GB, do not start. Send `trace.log` and `trace-report.txt` (it can name hidden tests: do not put it in any agent's reach). Then remove the raw trace:

```
sudo -u ckrunner find $B/o3-trace -mindepth 1 -delete
rmdir $B/o3-trace
```

### 5e. J18 throw path (before activation, before the cleanup)

```
cmp $C/exp/restricted.init.gradle $P/drafts/redirect-build.init.gradle && echo same
sudo -u ckrunner /opt/ck-testjvm/exp/run2.sh tamper <one-test-class> < /dev/null | tee $C/tamper.log
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
grep -c "O3: Test.executable is not the launcher" $C/tamper.log
ls $B/out/app/test-results/testDebugUnitTest/*.xml 2>/dev/null | wc -l
```

Expect: `same` (the tested check is the one installed at step 6); `BUILD FAILED` with the O3 message (count above 0); 0 result files.

### 5f. Rerun after the MockK fix (E9, and the fixed `/bin/cat` case)

The draft init script and all experiment variants now start the Byte Buddy agent with the test JVM (no new grant; not in spec J16, which lists what must be set, not what may not be). Reinstall the experiment script, put the fixed probe test and the canaries back:

```
cd /tmp
sudo install -o root -g root -m 644 $C/exp/restricted.init.gradle /opt/ck-testjvm/exp/
cp $C/ReachProbeTest.kt $B/ck-run/o3-full/app/src/test/java/com/example/agent/
echo canary > $B/results/ck-reach-canary && chmod 644 $B/results/ck-reach-canary
echo canary | sudo tee /media/temp_storage/sbx/logs/ck-reach-canary >/dev/null
sudo -u ckrunner sh -c "echo canary > $B/gradle-home/daemon/ck-reach-canary"
sudo -u ckrunner sh -c "mkdir -p $B/out/app/reports && echo canary > $B/out/app/reports/ck-reach-canary"
```

Start the listener of 5b in a second terminal, then:

```
sudo -u ckrunner /opt/ck-testjvm/exp/run.sh restricted < /dev/null | tee $C/e9b.log
python3 -I $C/exp/count.py $C/restricted2.tests | tee $C/restricted2.counts
diff $C/control.tests <(grep -v '^com\.example\.agent\.' $C/restricted2.tests)
grep -c 'message=' $B/out/app/test-results/testDebugUnitTest/TEST-com.example.agent.ReachProbeTest.xml
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
rm $B/results/ck-reach-canary
sudo rm /media/temp_storage/sbx/logs/ck-reach-canary
sudo -u ckrunner rm -f $B/gradle-home/daemon/ck-reach-canary $B/out/app/reports/ck-reach-canary
```

Expect: `diff` shows only the six `ProductionSourceHygieneTest` cases; the message count is 0.

Clean up when finished (required; it also removes the hidden-test output from `out/app`):

```
sudo -u ckrunner find $B/out/app -mindepth 1 -delete
find $B/out/app -mindepth 1 | head
sudo -u ckrunner find $B/ck-run/o3-full -user ckrunner -delete
rm -rf $B/ck-run/o3-full
```

Expect: the `find` after the delete prints nothing. The next ck-test build recompiles from scratch.

## 6. Activate (only after E1 to E9; the restriction is on after the last command)

```
cp $P/drafts/sb_build.sh ~/toolchain/sb_build.sh
cp $P/drafts/ck-run-gradle ~/toolchain/sep/ckrunner/ck-run-gradle
sudo install -o root -g root -m 755 $P/drafts/ck-run-gradle /usr/local/bin/ck-run-gradle
cp $P/drafts/redirect-build.init.gradle ~/toolchain/redirect-build.init.gradle
sudo install -o root -g root -m 644 $P/drafts/redirect-build.init.gradle $B/redirect-build.init.gradle
cmp ~/toolchain/redirect-build.init.gradle $B/redirect-build.init.gradle && echo same
cmp ~/toolchain/sep/ckrunner/ck-run-gradle /usr/local/bin/ck-run-gradle && echo same
```

The three repository files change in the working tree only; they are committed at the commit gate. Do not edit them for anything else until then.

## Rollback

```
sudo install -o root -g root -m 644 /opt/ck-testjvm/backup/redirect-build.init.gradle $B/redirect-build.init.gradle
sudo install -o root -g root -m 755 /opt/ck-testjvm/backup/ck-run-gradle /usr/local/bin/ck-run-gradle
git -C ~/toolchain checkout -- sb_build.sh sep/ckrunner/ck-run-gradle redirect-build.init.gradle
```

`/opt/ck-testjvm` is unused once the init script is restored.

## 7. E10 to E13 (after activation)

E10, J8 and E13 need tests that really start a worker. `ck-test` sees a reduced tree and may run none, so these use `sb_build.sh` on a full copy: the same real path (`ck-run-gradle` as `ckrunner`, the installed init script, the shared lock), without touching any agent workspace. The `ck_run.py` layer on top is NOT exercised by it. The copy again puts hidden-test output into the shared folders, so run no `ck_run.sh` command until the cleanup at the end.

```
mkdir -m 2770 $B/ck-run/o3-full
git -C ~/CipherKey1 archive 747ed8f | tar -x -C $B/ck-run/o3-full
chmod -R g+rwX $B/ck-run/o3-full
```

**E10** (real path after install):

```
~/toolchain/sb_build.sh $B/ck-run/o3-full < /dev/null | tee $C/e10.log
python3 -I $C/exp/count.py $C/e10.tests | tee $C/e10.counts
diff $C/control.tests $C/e10.tests
```

Expect: more than 0 tests; the only differences from the control are the listed exceptions.

**J8** (a broken launcher stops the run):

```
sudo chmod 644 /opt/ck-testjvm/jhome/bin/java
~/toolchain/sb_build.sh $B/ck-run/o3-full < /dev/null | tee $C/j8.log
ls $B/out/app/test-results/testDebugUnitTest/*.xml 2>/dev/null | wc -l
sudo chmod 755 /opt/ck-testjvm/jhome/bin/java
```

Expect: a failed build and 0 result files. Do not skip the last line.

**E11** (read only):

```
grep -n 'no-configuration-cache' /usr/local/bin/ck-run-gradle
```

**E12** (owner, 2026-12-16: the pre-activation trace of 5d does NOT count; trace again here, through the installed path). The wrapper accepts only the installed init script path, so the trace variant is installed there for this one run and then put back. It differs from the installed script only in the executable (the traced home from 5d).

```
df -h /media/temp_storage | tail -1
mkdir -m 2770 $B/o3-trace
sudo install -o root -g root -m 644 $C/exp/trace.init.gradle $B/redirect-build.init.gradle
~/toolchain/sb_build.sh $B/ck-run/o3-full < /dev/null | tee $C/e12.log
sudo install -o root -g root -m 644 $P/drafts/redirect-build.init.gradle $B/redirect-build.init.gradle
cmp ~/toolchain/redirect-build.init.gradle $B/redirect-build.init.gradle && echo restored
python3 -I $C/exp/trace_report.py $B/o3-trace > $C/e12-report.txt
grep -E '^trace files|^== E12' $C/e12-report.txt
grep -rn 'jna.tmpdir' ~/toolchain/redirect-build.init.gradle ~/toolchain/sep/ckrunner
```

Run the space watcher of 5d in a second terminal. **Do not skip the second `install` line, even if the build fails or you stop it:** until `restored` prints, every build runs traced. Expect: more than 0 tests; "trace files:" above 0; no "successful writes outside <T>" section other than a device the owner approves; no "attempts at old places" section; the last `grep` finds only the init script. Then remove the raw trace:

```
sudo -u ckrunner find $B/o3-trace -mindepth 1 -delete
rmdir $B/o3-trace
```

**E12 fix and rerun** (owner, 2026-12-16: "E12 is not fixed"; init-script-only route). The first E12 run still showed `/tmp/hsperfdata_ckrunner` attempts by Gradle's JDK probe. The init script now sets `JAVA_TOOL_OPTIONS=-XX:-UsePerfData` inside the Gradle process through the INTERNAL `ProcessEnvironment` service (recheck on any Gradle upgrade). Tested on a throwaway Gradle 9.3.1 project (the probe received the flag; without the lines it did not); then passed on the app. This replaces the E12 commands above: do NOT restore `$P/drafts/redirect-build.init.gradle` any more.

```
F=$HOME/ck-o3-iso/phaseB/fix-perfdata
sudo install -o root -g root -m 644 $F/redirect-build.init.gradle $B/redirect-build.init.gradle
cp $F/redirect-build.init.gradle ~/toolchain/redirect-build.init.gradle
mkdir -m 2770 $B/o3-trace
sudo install -o root -g root -m 644 $F/trace.init.gradle $B/redirect-build.init.gradle
~/toolchain/sb_build.sh $B/ck-run/o3-full < /dev/null | tee $C/e12b.log
sudo install -o root -g root -m 644 $F/redirect-build.init.gradle $B/redirect-build.init.gradle
cmp ~/toolchain/redirect-build.init.gradle $B/redirect-build.init.gradle && echo restored
```

Expect: `restored`; then in the report no "attempts at old places" section and no write outside `<T>`; 491 tests with only the six hygiene failures. Afterwards remove the raw trace as above.

Rollback of this fix only:

```
sudo install -o root -g root -m 644 $F/redirect-build.init.gradle.orig $B/redirect-build.init.gradle
cp $F/redirect-build.init.gradle.orig ~/toolchain/redirect-build.init.gradle
```

**E13** (empty temp folder after an interrupted run; the lock still serialises). First terminal:

```
~/toolchain/sb_build.sh $B/ck-run/o3-full < /dev/null > $C/e13a.log 2>&1
```

Second terminal, while it runs. It is a fresh shell, so set `B` again and run `sudo -v` first, so that no password prompt interrupts the steps:

```
B=/media/temp_storage/strongbox-build
sudo -v
L=${XDG_RUNTIME_DIR:-$HOME/.cache}/sb_build/lock
until pgrep -u ckrunner -f GradleWorkerMain >/dev/null; do sleep 1; done
flock -n $L true || echo locked
sudo -u ckrunner sh -c "echo m > $B/tmp/worker/marker && mkdir -m 700 $B/tmp/worker/priv && echo x > $B/tmp/worker/priv/f"
pkill -KILL -f 'sb_build\.sh .*o3-full'
sudo -u ckrunner /usr/local/bin/ck-run-gradle --reap
ls $B/tmp/worker
```

Expect: `locked`; `marker` and `priv` still there after the kill. Then start the first command again (log `e13b.log`) and in the second terminal:

```
until pgrep -u ckrunner -f GradleWorkerMain >/dev/null; do sleep 1; done
ls -A $B/tmp/worker
```

Expect: no `marker`, no `priv`. If `priv` is still there, that is a finding (the owner's cleanup cannot empty a folder `ckrunner` made private): send it, do not fix it by hand before reporting.

The `GradleWorkerMain` match has not been confirmed on this machine; 5c is its first use. If `until` never returns while tests run, check `pgrep -u ckrunner -af java`.

**Cleanup (required):**

```
sudo -u ckrunner find $B/out/app -mindepth 1 -delete
sudo -u ckrunner find $B/ck-run/o3-full -user ckrunner -delete
rm -rf $B/ck-run/o3-full $B/results/o3-full $B/build-o3-full.log
```

Before the commit gate rerun: `sep/test_handoff.py`, `sep/mutate_handoff.py`, `sep/mutate_sandbox.py`, `sep/test_ck_run.py`, `sep/test_repo_hygiene.py`.

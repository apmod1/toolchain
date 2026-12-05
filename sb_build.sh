#!/bin/bash
# usage: sb_build.sh <worktree> <gradle args after :app:testDebugUnitTest...>; serialized across agents with flock.
# Results are copied to <build disk>/results/<worktree name>/ while the lock is still held (the shared out dir is wiped by the next run).
W="$1"; shift
M=${M:-/media/temp_storage/strongbox-build}
N=$(basename "$W")
exec 9>/tmp/sb_build.lock
flock 9
cd "$W" && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner
rm -rf /tmp/resource-loader* $M/tmp $M/out/app/test-results; mkdir -p $M/tmp
sudo -n -u ckrunner /usr/local/bin/ck-run-gradle "$W" -I $M/redirect-build.init.gradle :app:testDebugUnitTest "$@" --no-build-cache --no-daemon --console=plain > $M/build-$N.log 2>&1
rc=$?
rm -rf $M/results/$N && mkdir -p $M/results/$N && cp -r $M/out/app/test-results/testDebugUnitTest/. $M/results/$N/ 2>/dev/null
rm -rf $M/tmp   # the test JVMs' java.io.tmpdir (libsodium copies); wiped while the lock is still held
echo "exit=$rc  log=$M/build-$N.log  xml=$M/results/$N"

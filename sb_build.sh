#!/bin/bash
# usage: sb_build.sh <worktree> <gradle args after :app:testDebugUnitTest...>; serialized across agents with flock.
# Results are copied to <build disk>/results/<worktree name>/ while the lock is still held (the shared out dir is wiped by the next run).
W="$1"; shift
M=${M:-/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build}
N=$(basename "$W")
exec 9>/tmp/sb_build.lock
flock 9
cd "$W" && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/gradle-home
rm -rf /tmp/resource-loader* $M/out/app/test-results
./gradlew -I $M/redirect-build.init.gradle :app:testDebugUnitTest "$@" --no-build-cache --no-daemon --console=plain > $M/build-$N.log 2>&1
rc=$?
rm -rf $M/results/$N && mkdir -p $M/results/$N && cp -r $M/out/app/test-results/testDebugUnitTest/. $M/results/$N/ 2>/dev/null
echo "exit=$rc  log=$M/build-$N.log  xml=$M/results/$N"

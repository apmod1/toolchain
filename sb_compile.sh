#!/bin/bash
# usage: sb_compile.sh <worktree>   compile main sources only (no tests run); same lock as sb_build.sh.
W="$1"
M=${M:-/media/temp_storage/strongbox-build}
N=$(basename "$W")
exec 9>/tmp/sb_build.lock
flock 9
cd "$W" && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner
sudo -n -u ckrunner /usr/local/bin/ck-run-gradle "$W" -I $M/redirect-build.init.gradle :app:compileDebugKotlin --no-build-cache --no-daemon --console=plain > $M/compile-$N.log 2>&1
rc=$?
echo "exit=$rc  log=$M/compile-$N.log"
grep -E "^e: |error:|BUILD (SUCCESSFUL|FAILED)" $M/compile-$N.log | head -20

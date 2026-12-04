#!/bin/bash
# usage: sb_compile.sh <worktree>   compile main sources only (no tests run); same lock as sb_build.sh.
W="$1"
M=${M:-/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build}
N=$(basename "$W")
exec 9>/tmp/sb_build.lock
flock 9
cd "$W" && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/gradle-home
./gradlew -I $M/redirect-build.init.gradle :app:compileDebugKotlin --no-build-cache --no-daemon --console=plain > $M/compile-$N.log 2>&1
rc=$?
echo "exit=$rc  log=$M/compile-$N.log"
grep -E "^e: |error:|BUILD (SUCCESSFUL|FAILED)" $M/compile-$N.log | head -20

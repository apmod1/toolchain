#!/bin/bash
# usage: sb_compile_tests.sh <worktree>   compile main AND unit-test sources (no tests run); same lock as sb_build.sh.
W="$1"
M=${M:-/media/temp_storage/strongbox-build}
N=$(basename "$W")
. ~/toolchain/sb_lock.sh
cd "$W" && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner
log="$M/compile-$N.log"; rm -f "$log"; set -C   # H1: refuses a path planted by ckrunner
if [ "${CK_SANDBOX:-0}" = 1 ]; then   # throwaway systemd unit (A3/H3); not the default until the owner switches
  sudo -n /usr/local/bin/ck-sandbox-run "$W" :app:compileDebugUnitTestKotlin > "$log" 2>&1
else
  sudo -n -u ckrunner /usr/local/bin/ck-run-gradle "$W" -I $M/redirect-build.init.gradle :app:compileDebugUnitTestKotlin --no-build-cache --no-daemon --console=plain > "$log" 2>&1
fi
rc=$?
set +C
echo "exit=$rc  log=$M/compile-$N.log"
grep -E "^e: |error:|BUILD (SUCCESSFUL|FAILED)" $M/compile-$N.log | head -20
exit $rc

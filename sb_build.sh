#!/bin/bash
# usage: sb_build.sh <worktree> <gradle args after :app:testDebugUnitTest...>; serialized across agents with flock.
# Results are copied to <build disk>/results/<worktree name>/ while the lock is still held (the shared out dir is wiped by the next run).
W="$1"; shift
M=${M:-/media/temp_storage/strongbox-build}
N=$(basename "$W")
. ~/toolchain/sb_lock.sh
cd "$W" && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner
# H1: ckrunner can write below $M. Never delete through a linked folder, never redirect into an existing path.
for p in "$M/out" "$M/out/app"; do [ ! -L "$p" ] || { echo "refused: $p is a symlink" >&2; exit 3; }; done
rm -rf /tmp/resource-loader* $M/tmp; mkdir -p $M/tmp   # old test-results are removed by ck-run-gradle, as ckrunner
# O3: the restricted test worker writes only below tmp/worker; empty at the start of every run (invariant W)
# Sticky tmp and worker: ckrunner cannot rename or replace the owner's worker and home folders. No link is followed.
for q in "$M/tmp" "$M/tmp/worker" "$M/tmp/worker/home"; do [ ! -L "$q" ] || { echo "refused: $q is a symlink" >&2; exit 3; }; done
mkdir -p $M/tmp/worker/home && chmod g+w $M/tmp $M/tmp/worker $M/tmp/worker/home && chmod +t $M/tmp $M/tmp/worker || { echo "refused: cannot create the worker temp folder" >&2; exit 3; }
start=$(date +%s)
log="$M/build-$N.log"; rm -f "$log"; set -C      # noclobber: the redirect creates the file and refuses anything planted there
if [ "${CK_SANDBOX:-0}" = 1 ]; then   # throwaway systemd unit (A3/H3); not the default until the owner switches
  sudo -n /usr/local/bin/ck-sandbox-run "$W" :app:testDebugUnitTest "$@" > "$log" 2>&1
else
  sudo -n -u ckrunner /usr/local/bin/ck-run-gradle "$W" -I $M/redirect-build.init.gradle :app:testDebugUnitTest "$@" --no-build-cache --no-daemon --console=plain > "$log" 2>&1
fi
rc=$?
set +C
[ "${CK_SANDBOX:-0}" = 1 ] || python3 -I ~/toolchain/sep/runner/handoff.py results "$M" out/app/test-results/testDebugUnitTest "$M/results/$N" "$start"   # plain, fresh TEST-*.xml only
rm -rf $M/tmp   # the test JVMs' java.io.tmpdir (libsodium copies); wiped while the lock is still held
echo "exit=$rc  log=$M/build-$N.log  xml=$M/results/$N"
exit $rc

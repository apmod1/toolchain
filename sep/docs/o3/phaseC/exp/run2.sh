#!/bin/bash
# O3 experiment run for the trace and the J18 throw path. Run only as ckrunner. Usage: run2.sh trace|tamper [ClassName ...]
set -euo pipefail
[ "$(id -un)" = ckrunner ] || { echo "refused: run as ckrunner" >&2; exit 2; }
B=/media/temp_storage/strongbox-build
mode="${1:-}"; shift || true
case "$mode" in trace|tamper) ;; *) echo "usage: run2.sh trace|tamper [ClassName ...]" >&2; exit 2;; esac
filters=(); for c in "$@"; do filters+=(--tests "*.$c"); done
umask 002
export JAVA_HOME=/opt/cktools/jdk ANDROID_HOME=/media/temp_storage/cktools/android GRADLE_USER_HOME="$B/gradle-home"
export PATH="$JAVA_HOME/bin:/media/temp_storage/cktools/gradle/gradle-9.3.1/bin:/usr/bin:/bin"
export GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx2560m" TMPDIR="$B/tmp" HOME="$B/ck-home" ANDROID_USER_HOME="$B/android-user"
rm -rf -- "$B/out/app/test-results"
mkdir -p "$B/tmp/worker/home"
cd "$B/ck-run/o3-full"
rc=0
./gradlew -I "/opt/ck-testjvm/exp/$mode.init.gradle" :app:testDebugUnitTest "${filters[@]}" --no-build-cache --no-daemon --console=plain --no-configuration-cache 2>&1 || rc=$?
rm -rf -- "$B/tmp" || echo "note: could not remove all of $B/tmp"
echo "gradle exit $rc"
exit $rc

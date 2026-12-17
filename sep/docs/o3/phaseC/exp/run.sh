#!/bin/bash
# O3 experiment run, NOT installed anywhere. Run only as ckrunner:  sudo -u ckrunner /opt/ck-testjvm/exp/run.sh control|restricted
# Same environment as ck-run-gradle, on the full-repo copy, with an experiment init script.
set -euo pipefail
[ "$(id -un)" = ckrunner ] || { echo "refused: run as ckrunner" >&2; exit 2; }
B=/media/temp_storage/strongbox-build
case "${1:-}" in control|restricted) ;; *) echo "usage: run.sh control|restricted" >&2; exit 2;; esac
umask 002
export JAVA_HOME=/opt/cktools/jdk ANDROID_HOME=/media/temp_storage/cktools/android GRADLE_USER_HOME="$B/gradle-home"
export PATH="$JAVA_HOME/bin:/media/temp_storage/cktools/gradle/gradle-9.3.1/bin:/usr/bin:/bin"
export GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx2560m" TMPDIR="$B/tmp" HOME="$B/ck-home" ANDROID_USER_HOME="$B/android-user"
rm -rf -- "$B/out/app/test-results"
mkdir -p "$B/tmp/worker/home"
cd "$B/ck-run/o3-full"
rc=0
./gradlew -I "/opt/ck-testjvm/exp/$1.init.gradle" :app:testDebugUnitTest --no-build-cache --no-daemon --console=plain --no-configuration-cache 2>&1 || rc=$?
rm -rf -- "$B/tmp" || echo "note: could not remove all of $B/tmp"
echo "gradle exit $rc"
exit $rc

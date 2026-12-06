#!/bin/bash
# PROTOTYPE, run once with: sudo bash setup.sh
# Creates root-owned read-only inputs for the offline sandbox. Changes nothing the current runner uses.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 2; }
HERE="$(dirname "$(readlink -f "$0")")"
CACHE=/media/temp_storage/gradle-home-owner/caches/modules-2
JARNAME=android-all-instrumented-16-robolectric-13921718-i7.jar
JAR=/home/vboxuser/.m2/repository/org/robolectric/android-all-instrumented/16-robolectric-13921718-i7/$JARNAME
SHA512=0576318b89abb0a1c9a760a61bb68ccd2d509b33164b8265d6b1fb587a4b7629e1e805b6c7f8fbefab94fc03c8db8100b1d4856a32728803c242d2677aa7ec76   # matched the .sha512 on Maven Central on 2026-12-06
free=$(df --output=avail -k /opt | tail -1); [ "$free" -gt 1500000 ] || { echo "less than 1.5 GB free for /opt" >&2; exit 1; }
for d in /opt/ck-depcache /opt/ck-robolectric /opt/ck-sandbox; do [ ! -e "$d" ] || { echo "$d already exists; remove it first" >&2; exit 1; }; done
echo "$SHA512  $JAR" | sha512sum -c --quiet
install -d -o root -g root -m 755 /opt/ck-depcache /opt/ck-robolectric /opt/ck-sandbox
cp -r --no-preserve=mode,ownership "$CACHE" /opt/ck-depcache/modules-2
find /opt/ck-depcache \( -name '*.lock' -o -name gc.properties \) -delete
chmod -R u=rwX,go=rX /opt/ck-depcache
install -o root -g root -m 644 "$JAR" /opt/ck-robolectric/$JARNAME
echo "$SHA512  /opt/ck-robolectric/$JARNAME" | sha512sum -c --quiet
install -o root -g root -m 644 "$HERE/prototype.init.gradle" "$HERE/SandboxProbeTest.kt" /opt/ck-sandbox/
install -o root -g root -m 755 "$HERE/run.sh" /opt/ck-sandbox/run.sh
echo "setup done:"; du -sh /opt/ck-depcache /opt/ck-robolectric; df -h /opt | tail -1

#!/bin/bash
# PROTOTYPE, installed root-owned by setup.sh. Run with: sudo bash /opt/ck-sandbox/run.sh      (no builds running meanwhile)
# Four throwaway, offline, sandboxed builds: compile, test, test again, compile with a broken test file. `recheck`: the two test runs only.
# PASS CRITERIA (fixed before the first run): compile succeeds; both test runs succeed, including the probes; no ckrunner
# process or ckrunner-owned file outside the run's own folders remains; the broken compile reports its error with the
# scratch-tree path; peak disk and memory are printed and fit the machine.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 2; }
REV=747ed8f8357431e645f80166f4da08d3f7336568
B=/media/temp_storage/strongbox-build
S=/media/temp_storage/sbx
G=/opt/cktools/gradle/gradle-9.3.1/bin/gradle
install -d -o root -g root -m 755 "$S" "$S/logs"
R=""; SCRATCH=""; SAMPLER=""
cleanup() {
  if [ -n "$SAMPLER" ]; then kill "$SAMPLER" 2>/dev/null || true; SAMPLER=""; fi
  if [ -n "$R" ]; then rm -rf -- "$R"; R=""; fi
  if [ -n "$SCRATCH" ]; then rm -rf -- "$SCRATCH"; SCRATCH=""; fi
}
trap cleanup EXIT

one() {   # <label> <gradle args...>
  local label="$1"; shift
  local log="$S/logs/$label.log" marker="$S/logs/$label.marker" start rc=0
  R="$(mktemp -d "$S/run-XXXXXXXX")"; chmod 755 "$R"
  for d in gradle-home out tmp ck-home android-user; do install -d -o ckrunner -g ckbuild -m 2770 "$R/$d"; done
  SCRATCH="$(mktemp -d "$B/ck-run/ckrun-sbx-XXXXXXXX")"
  sudo -u vboxuser git -C /home/vboxuser/CipherKey1 archive "$REV" | tar -x -C "$SCRATCH" --no-same-owner
  install -m 644 /opt/ck-sandbox/SandboxProbeTest.kt "$SCRATCH/app/src/test/java/com/example/SandboxProbeTest.kt"
  if [ "$label" = broken ]; then printf 'package com.example\nval sandboxBroken: Int = "not a number"\n' > "$SCRATCH/app/src/test/java/com/example/SandboxBroken.kt"; fi
  chown -R vboxuser:ckbuild "$SCRATCH"; chmod -R g+rwX "$SCRATCH"; find "$SCRATCH" -type d -exec chmod g+s {} +
  touch "$marker"; start=$(date +%s)
  # sample the machine every 30 s, to tell a stuck build from a starved one (vmstat: wa = waiting for disk, st = time taken by the host)
  ( while sleep 30; do
      date -u +%T; vmstat 1 2 | sed -n '2p;4p'; head -1 /proc/pressure/io; ps -u ckrunner -o stat,pcpu,time,wchan:22,comm --sort=-pcpu | head -4
    done ) > "$S/logs/$label.samples" 2>&1 &
  SAMPLER=$!
  systemd-run --wait --pipe --collect --unit="ck-sbx-$label-$start" --uid=ckrunner --gid=ckbuild --working-directory="$SCRATCH" \
    -p PrivateNetwork=yes -p PrivateTmp=yes -p PrivateDevices=yes -p PrivateIPC=yes -p NoNewPrivileges=yes -p CapabilityBoundingSet= \
    -p ProtectSystem=strict -p ProtectHome=yes -p ProtectProc=invisible -p UMask=0002 -p MemoryMax=5G -p RuntimeMaxSec=3000 \
    -p TemporaryFileSystem=/media:ro -p TemporaryFileSystem=/dev/shm \
    -p BindPaths="$SCRATCH" -p BindPaths="$R/gradle-home:$B/gradle-home" -p BindPaths="$R/out:$B/out" -p BindPaths="$R/tmp:$B/tmp" \
    -p BindPaths="$R/ck-home:$B/ck-home" -p BindPaths="$R/android-user:$B/android-user" \
    -E JAVA_HOME=/opt/cktools/jdk -E ANDROID_HOME=/opt/cktools/android -E GRADLE_USER_HOME="$B/gradle-home" \
    -E GRADLE_RO_DEP_CACHE=/opt/ck-depcache -E HOME="$B/ck-home" -E ANDROID_USER_HOME="$B/android-user" -E TMPDIR="$B/tmp" \
    -E PATH=/opt/cktools/jdk/bin:/usr/bin:/bin -E GRADLE_OPTS=-Dorg.gradle.jvmargs=-Xmx2560m \
    "$G" -p "$SCRATCH" -I /opt/ck-sandbox/prototype.init.gradle --offline --no-daemon --no-build-cache --no-configuration-cache --console=plain "$@" \
    > "$log" 2>&1 || rc=$?
  kill "$SAMPLER" 2>/dev/null || true; SAMPLER=""; chmod 644 "$S/logs/$label.samples"
  {
    echo "=== SANDBOX $label: exit=$rc seconds=$(( $(date +%s) - start ))"
    echo "per-run disk: $(du -sh "$R" | cut -f1) (gradle-home $(du -sh "$R/gradle-home" | cut -f1)), scratch $(du -sh "$SCRATCH" | cut -f1), free after $(df -h --output=avail /media/temp_storage | tail -1 | tr -d ' ')"
    echo "ckrunner processes left: $(ps -u ckrunner --no-headers | wc -l)"
    echo "ckrunner files changed outside this run's folders:"
    find / /media/temp_storage /dev/shm /tmp -xdev -user ckrunner -newer "$marker" -not -path "$R/*" -not -path "$SCRATCH*" -not -path '/proc/*' 2>/dev/null | head -10 || true
    echo "(end of list)"
  } >> "$log"
  chmod 644 "$log"
  sed -n '/^=== SANDBOX/,$p' "$log"
  grep -E "BUILD (SUCCESSFUL|FAILED)|Memory peak|SandboxProbeTest.*(PASSED|FAILED)|^e: " "$log" | head -12 | cut -c1-220 || true
  cleanup
  return $rc
}

TESTS=(:app:testDebugUnitTest --tests com.example.SealedBlobEqualityTest --tests com.example.DecryptPlaintextBufferZeroingTest --tests com.example.SandboxProbeTest)
if [ "${1:-all}" = recheck ]; then      # only the two test runs, back to back: the second one is the carry-over check
  one test1 "${TESTS[@]}" || true
  one test2 "${TESTS[@]}" || true
else
  one compile :app:compileDebugUnitTestKotlin || { echo "compile failed: stopping. See $S/logs/compile.log"; exit 1; }
  one test1 "${TESTS[@]}" || true
  one test2 "${TESTS[@]}" || true
  one broken :app:compileDebugUnitTestKotlin || true
fi
echo "ALL RUNS DONE. Logs in $S/logs/"

#!/usr/bin/env bash
# H12 probe (bounded): where does the cause-cycle test spin, and does the init script's DEFAULT timeout (idea 2) stop it?
# Runs ONLY the testCycle task, with the listener (-I) and -Dck.testTimeoutSeconds=<limit> and -PckNoTimeouts (so the project sets no timeout and
# the init script's convention is the only one). While it runs, it takes thread dumps of the test worker ("Gradle Test Executor") with jstack
# at about 8 s, 12 s and 16 s after the worker appears, and records whether the dumps show the mapper that is suspected.
# usage: cycle_probe.sh <repo-root> <gradle-launcher> <out-dir> <work-dir> [limit-seconds, default 30]
# Always exits 0 unless it cannot start (an experiment: its findings are in <out-dir>/cycle-probe/summary.txt, judged by a person).
set -uo pipefail
repo="${1:?repo}"; gradle="${2:?gradle}"; out="${3:?out}"; work="${4:?work}"; limit="${5:-30}"
case "$limit" in ''|*[!0-9]*) echo "limit must be a number of seconds" >&2; exit 2 ;; esac
init="$repo/sep/ckrunner/ck-structured-failures.init.gradle"
test -f "$init" || { echo "missing $init" >&2; exit 1; }
pd="$out/cycle-probe"; proj="$work/project-cycle"
rm -rf "$pd" "$proj"; mkdir -p "$pd" "$work"
cp -r "$repo/sep/acceptance/structured/project" "$proj"
export GRADLE_USER_HOME="$work/gradle-home"
# shellcheck source=/dev/null
. "$repo/sep/acceptance/structured/select_java.sh" || exit 1
args=(--no-daemon --console=plain --continue --no-build-cache --no-configuration-cache --project-dir "$proj" -I "$init" "-Dck.testTimeoutSeconds=$limit" -PckNoTimeouts testCycle)
echo "gradle ${args[*]}" > "$pd/gradle.cmd"
start=$(date +%s)
timeout 300 "$gradle" "${args[@]}" > "$pd/gradle.log" 2>&1 &
gpid=$!
# wait (at most 120 s) for the test worker to appear
wpid=""
for _ in $(seq 1 240); do
  wpid="$(pgrep -f 'Gradle Test Executor' | head -n1 || true)"
  [ -n "$wpid" ] && break
  kill -0 "$gpid" 2>/dev/null || break
  sleep 0.5
done
echo "worker pid: ${wpid:-none} (found after $(( $(date +%s) - start )) s)" > "$pd/summary.txt"
if [ -n "$wpid" ]; then
  for delay in 8 4 4; do
    sleep "$delay"
    n=$(( $(date +%s) - start ))
    kill -0 "$wpid" 2>/dev/null || { echo "worker $wpid gone at $n s" >> "$pd/summary.txt"; break; }
    { jstack "$wpid" || jcmd "$wpid" Thread.print; } > "$pd/stack-${n}s.txt" 2>&1 || true
    ps -o pid,pcpu,etime,stat -p "$wpid" > "$pd/ps-${n}s.txt" 2>&1 || true
  done
fi
wait "$gpid"; rc=$?
end=$(date +%s)
{
  echo "gradle exit code: $rc, wall time $(( end - start )) s, limit $limit s"
  echo "log says timeout exceeded: $(grep -c 'Timeout has been exceeded' "$pd/gradle.log")"
  echo "default timeout applied by the init script (the project set none): $(grep -c 'exceeded its configured timeout of' "$pd/gradle.log") line(s) 'exceeded its configured timeout'"
  for f in "$pd"/stack-*s.txt; do [ -f "$f" ] || continue
    echo "$(basename "$f"): mapper frame present: $(grep -c 'DefaultThrowableToTestFailureMapper' "$f"), 'Test worker' thread present: $(grep -c '"Test worker"' "$f")"
    grep -A12 '"Test worker"' "$f" | head -n 14 | sed 's/^/    /'
  done
} >> "$pd/summary.txt"
[ -d "$proj/build/test-results" ] && cp -r "$proj/build/test-results" "$pd/results" || true
cat "$pd/summary.txt"
exit 0

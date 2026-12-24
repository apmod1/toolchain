#!/usr/bin/env bash
# Runs the synthetic project's tests with Gradle. A failing test run is the EXPECTED outcome: the exit code of Gradle is recorded, not obeyed.
# usage: run_project.sh <init|plain> <repo-root> <gradle-launcher> <out-dir> <work-dir>
#   init  : with -I <repo>/sep/ckrunner/ck-structured-failures.init.gradle      plain : without it
# Copies build/test-results to <out-dir>/results-<mode>/ and the Gradle log to <out-dir>/gradle-<mode>.log.
# Exits 1 only if the run produced no result files (for init: no TEST-*.xml or no ck-failures.json in the folder of the plain `test` task).
set -uo pipefail
mode="${1:?mode}"; repo="${2:?repo}"; gradle="${3:?gradle}"; out="${4:?out}"; work="${5:?work}"
case "$mode" in init|plain) ;; *) echo "mode must be init or plain" >&2; exit 2 ;; esac
init="$repo/sep/ckrunner/ck-structured-failures.init.gradle"
proj="$work/project-$mode"
mkdir -p "$out"
rm -rf "$proj"; mkdir -p "$work"
cp -r "$repo/sep/acceptance/structured/project" "$proj"
# a separate user home for every run so that nothing is shared but the downloaded dependencies
export GRADLE_USER_HOME="$work/gradle-home"
# shellcheck source=/dev/null
. "$repo/sep/acceptance/structured/select_java.sh" || exit 1
args=(--no-daemon --console=plain --continue --no-build-cache --no-configuration-cache --project-dir "$proj")
if [ "$mode" = init ]; then
  test -f "$init" || { echo "missing $init" >&2; exit 1; }
  args+=(-I "$init")
fi
# the tasks that may hang or kill the test JVM (cause cycle, exit, halt) run LAST, so a timeout there cannot cost the other results
args+=(test testChains testBudget testPass testBrokenMessage testBrokenToString testCycle testExit testHalt)
echo "gradle ${args[*]}" > "$out/gradle-$mode.cmd"
"$gradle" --version > "$out/gradle-version-$mode.txt" 2>&1 || true
timeout 20m "$gradle" "${args[@]}" > "$out/gradle-$mode.log" 2>&1
rc=$?
echo "gradle exit code: $rc (non-zero is expected: tests fail on purpose; 124 would be the 20 minute limit)" | tee "$out/gradle-$mode.rc"
rm -rf "$out/results-$mode"
if [ -d "$proj/build/test-results" ]; then cp -r "$proj/build/test-results" "$out/results-$mode"; else mkdir -p "$out/results-$mode"; fi
echo "--- files in results-$mode"; (cd "$out/results-$mode" && find . -type f | sort | head -100)
nxml="$(find "$out/results-$mode" -name 'TEST-*.xml' | wc -l)"
njson="$(find "$out/results-$mode" -name 'ck-failures.json' | wc -l)"
echo "XML files: $nxml, ck-failures.json files: $njson"
if [ "$nxml" -lt 1 ]; then
  echo "no JUnit XML was produced; last 60 lines of the Gradle log:" >&2
  tail -n 60 "$out/gradle-$mode.log" >&2 || true
  exit 1
fi
if [ "$mode" = init ]; then
  test -f "$out/results-$mode/test/ck-failures.json" || { echo "no ck-failures.json next to the XML of the plain test task" >&2; exit 1; }
fi
exit 0

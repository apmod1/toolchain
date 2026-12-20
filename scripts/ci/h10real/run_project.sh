#!/usr/bin/env bash
# Runs the synthetic project's tests with real Gradle. Failing tests are the EXPECTED outcome: the exit code of Gradle is recorded, not obeyed.
# usage: run_project.sh <gradle-launcher> <out-dir> <work-dir>
# Copies build/test-results/test to <out-dir>/results/ and the Gradle log to <out-dir>/gradle.log.
# Exits 1 only if no TEST-*.xml was produced (and then prints the tail of the Gradle log), 2 on a usage or Java problem.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
gradle="${1:?gradle launcher}"; out="${2:?out dir}"; work="${3:?work dir}"
proj="$work/project"
mkdir -p "$out" "$work"
rm -rf "$proj"
cp -r "$here/project" "$proj"
# a fresh Gradle user home: nothing is shared with other jobs
export GRADLE_USER_HOME="$work/gradle-home"
# shellcheck source=/dev/null
. "$here/select_java.sh" || exit 2
args=(--no-daemon --console=plain --continue --no-build-cache --no-configuration-cache --project-dir "$proj" test)
# H12 (this branch only): CK_INIT_SCRIPT=<path> adds `-I <path>` (the structured-failure listener), so that ck-failures.json is written next to the XML.
# Without it the run is exactly the one of ci/mutation-h10c (no listener: the text path).
if [ -n "${CK_INIT_SCRIPT:-}" ]; then
  test -f "$CK_INIT_SCRIPT" || { echo "CK_INIT_SCRIPT is not a file: $CK_INIT_SCRIPT" >&2; exit 2; }
  args=(-I "$CK_INIT_SCRIPT" "${args[@]}")
fi
echo "gradle ${args[*]}" > "$out/gradle.cmd"
"$gradle" --version > "$out/gradle-version.txt" 2>&1 || true
timeout 20m "$gradle" "${args[@]}" > "$out/gradle.log" 2>&1
rc=$?
echo "gradle exit code: $rc (non-zero is expected: tests fail on purpose; 124 would be the 20 minute limit)" | tee "$out/gradle.rc"
rm -rf "$out/results"
if [ -d "$proj/build/test-results/test" ]; then cp -r "$proj/build/test-results/test" "$out/results"; else mkdir -p "$out/results"; fi
nxml="$(find "$out/results" -name 'TEST-*.xml' | wc -l)"
echo "XML files: $nxml"
if [ "$nxml" -lt 1 ]; then
  echo "no JUnit XML was produced; last 60 lines of the Gradle log:" >&2
  tail -n 60 "$out/gradle.log" >&2 || true
  exit 1
fi
exit 0

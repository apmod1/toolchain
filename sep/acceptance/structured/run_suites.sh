#!/usr/bin/env bash
# Runs the repo's python suites that cover the structured-failure change. No secret and no CipherKey1 checkout are available,
# so test_frames.py (it reads production file names from a CipherKey1 revision) is NOT run.
# usage: run_suites.sh <repo-root> <out-dir> [<pre-H10 sep folder>]   (the pre-H10 folder is SEP_BASELINE for test_h10_deep.py only; without it that suite is NOT RUN)
# Writes <out-dir>/suites/<name>.log and <out-dir>/suites/summary.md; exits 1 if a suite that exists failed.
set -uo pipefail
# This script replaces $HOME/toolchain by a link to the checkout: only ever on a throw-away CI runner, never on a machine with a real toolchain.
if [ "${GITHUB_ACTIONS:-}" != true ]; then echo "run_suites.sh changes \$HOME/toolchain; refusing outside GitHub Actions" >&2; exit 2; fi
if [ -e "$HOME/toolchain" ] || [ -L "$HOME/toolchain" ]; then echo "refusing: $HOME/toolchain already exists" >&2; exit 2; fi
repo="${1:?repo}"; out="${2:?out}"; pre="${3:-}"
mkdir -p "$out/suites"
# the suites find the toolchain scripts through ~/toolchain (as in the round 3 workflow): point it at this checkout
ln -sfn "$repo" "$HOME/toolchain"
export SEP_UNDER_TEST="$repo/sep" PYTHONDONTWRITEBYTECODE=1
rc_all=0
{
  echo "| suite | result |"; echo "|---|---|"
} > "$out/suites/summary.md"
# the Groovy/Gradle jars for the listener harness come from the downloaded Gradle (GRADLE_BIN is set by the workflow); Java is the runner's
if [ -n "${GRADLE_BIN:-}" ]; then export GROOVY_JARS="$(dirname "$(dirname "$GRADLE_BIN")")/lib"; fi
for s in test_ck_structured.py test_handoff.py test_ck_run.py test_ck_names.py test_sb_ws.py test_ck_diag.py test_h10_round3.py test_h10_round3_gaps.py test_h10_blind.py test_h10_deep.py test_h12_listener_harness.py test_h12_report_line.py test_h12_h10_compat.py test_h12_limits.py test_redact.py test_h7_ab.py test_h8_blind.py test_o1_blind.py test_o1_followup.py; do
  if [ ! -f "$repo/sep/$s" ]; then
    echo "| $s | ABSENT (not in this checkout; not counted as a failure) |" >> "$out/suites/summary.md"; continue
  fi
  base=""
  if [ "$s" = test_h10_deep.py ] || [ "$s" = test_h12_h10_compat.py ]; then   # both compare with the code as it was before H10 (the compat suite passes it on to the six old suites it runs)
    if [ -z "$pre" ] || [ ! -d "$pre" ]; then echo "| $s | NOT RUN: no pre-H10 baseline folder was given |" >> "$out/suites/summary.md"; continue; fi
    base="$pre"
  fi
  limit=15m
  if [ "$s" = test_h12_limits.py ]; then limit=40m; fi     # a full run of this suite has taken about 19 minutes; one of its cases alone is allowed 1500 s
  tmp="$(mktemp -d)"
  ( cd "$repo/sep" && TMPDIR="$tmp" SEP_BASELINE="$base" timeout "$limit" python3 -B "$s" ) > "$out/suites/$s.log" 2>&1
  rc=$?
  rm -rf "$tmp"
  last="$(tail -n 2 "$out/suites/$s.log" | tr '\n' ' ' | cut -c1-200)"
  if [ "$rc" -eq 0 ]; then echo "| $s | PASS (exit 0) |" >> "$out/suites/summary.md"
  else echo "| $s | FAIL (exit $rc) last lines: \`$(echo "$last" | tr -d '`|')\` |" >> "$out/suites/summary.md"; rc_all=1; fi
  echo "$s exit $rc"
done
echo "| test_frames.py | NOT RUN: needs the CipherKey1 checkout (no secret in this workflow) |" >> "$out/suites/summary.md"
echo "| test_ck_structured_real.py | NOT RUN: needs /opt/cktools and local JUnit jars (it would only print SKIP); the CI project covers these cases with real Gradle |" >> "$out/suites/summary.md"
echo "| mutate_handoff.py | NOT RUN here (23 of 24 locally in three runs) |" >> "$out/suites/summary.md"
cat "$out/suites/summary.md"
exit $rc_all

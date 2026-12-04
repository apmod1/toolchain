#!/bin/bash
# Experiment in the SCRATCH copy only: is the N2 verdict deterministic? Run the audit class 4 times, uncached.
. "$HOME/toolchain/env.sh"
S="$HOME/toolchain/merge_scratch"
OUT="$HOME/toolchain/n2_flaky"
mkdir -p "$OUT"
cd "$S" || exit 1
for i in 1 2 3 4; do
  rm -rf /tmp/resource-loader*
  gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain \
    --tests 'com.example.SecurityAuditRegressionTest' > "$OUT/run$i.log" 2>&1
  echo "exit=$?" >> "$OUT/run$i.log"
  cp app/build/test-results/testDebugUnitTest/TEST-com.example.SecurityAuditRegressionTest.xml "$OUT/audit$i.xml" 2>/dev/null
done
rm -rf /tmp/resource-loader*
echo DONE > "$OUT/done.txt"

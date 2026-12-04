#!/bin/bash
# REAL tree. Part 1: mutation N2 against the pump-fixed Finding 2 test, 4 uncached runs of the audit class.
#                Part 2: production restored, full unmutated suite, uncached.
. "$HOME/toolchain/env.sh"
R="$HOME/CipherKey1"
B="$R/app/src/main/java/com/example"
F="crypto/SecureVaultRepository.kt"
OUT="$HOME/toolchain/n2_repo"
O="$HOME/toolchain/n2_repo_orig"
mkdir -p "$OUT" "$O"
cd "$R" || exit 1
if ! git diff --quiet -- app/src/main; then echo "production not clean; abort" > "$OUT/ABORT.txt"; exit 1; fi
cp "$B/$F" "$O/SecureVaultRepository.kt"
restore() { cp "$O/SecureVaultRepository.kt" "$B/$F"; }
trap restore EXIT

python3 -I "$HOME/toolchain/r5_mutate.py" "$B/$F" N2 > "$OUT/apply.txt" 2>&1 || { echo "APPLY FAILED" > "$OUT/ABORT.txt"; exit 1; }
for i in 1 2 3 4; do
  rm -rf /tmp/resource-loader*
  gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain \
    --tests 'com.example.SecurityAuditRegressionTest' > "$OUT/N2_run$i.log" 2>&1
  echo "exit=$?" >> "$OUT/N2_run$i.log"
  cp app/build/test-results/testDebugUnitTest/TEST-com.example.SecurityAuditRegressionTest.xml "$OUT/N2_run$i.xml" 2>/dev/null
done
restore
if diff -q "$O/SecureVaultRepository.kt" "$B/$F" > /dev/null && git diff --quiet -- app/src/main && [ "$(grep -rn MUTATION app/src | wc -l)" = "0" ]; then
  echo "RESTORED_IDENTICAL" > "$OUT/restore.txt"
else
  echo "RESTORE_DIFFERS" > "$OUT/restore.txt"
fi

rm -rf /tmp/resource-loader* "$R/app/build/test-results"
gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain > "$OUT/full.log" 2>&1
echo "exit=$?" >> "$OUT/full.log"
mkdir -p "$OUT/full_xml" && cp app/build/test-results/testDebugUnitTest/TEST-*.xml "$OUT/full_xml/" 2>/dev/null
rm -rf /tmp/resource-loader*
echo DONE > "$OUT/done.txt"

#!/bin/bash
# Real tree. Part A: the three repaired tests, final code, 4 uncached runs.
#                Part B: mutation F6a against the WHOLE suite (it survived in two classes), then restore and verify.
. "$HOME/toolchain/env.sh"
R="$HOME/CipherKey1"
B="$R/app/src/main/java/com/example"
OUT="$HOME/toolchain/final_checks"
O="$HOME/toolchain/final_checks_orig"
mkdir -p "$OUT" "$O"
cd "$R" || exit 1
if ! git diff --quiet -- app/src/main; then echo "production not clean; abort" > "$OUT/ABORT.txt"; exit 1; fi

for i in 1 2 3 4; do
  rm -rf /tmp/resource-loader*
  gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain \
    --tests 'com.example.CipherKeyImeServiceTest.b4B2B6*' \
    --tests 'com.example.SecurityAuditRegressionTest.Findings B1 and B6*' \
    --tests 'com.example.SecurityAuditRegressionTest.Audit Findings 1 to 10*' \
    > "$OUT/stab$i.log" 2>&1
  echo "exit=$?" >> "$OUT/stab$i.log"
  cp app/build/test-results/testDebugUnitTest/TEST-com.example.SecurityAuditRegressionTest.xml "$OUT/stab_audit$i.xml" 2>/dev/null
  cp app/build/test-results/testDebugUnitTest/TEST-com.example.CipherKeyImeServiceTest.xml "$OUT/stab_svc$i.xml" 2>/dev/null
  if grep -E "Task :app:testDebugUnitTest (FROM-CACHE|UP-TO-DATE)" "$OUT/stab$i.log" > /dev/null; then echo "INVALID" > "$OUT/stab_verdict$i.txt"; else echo "EXECUTED" > "$OUT/stab_verdict$i.txt"; fi
done

F="ime/EphemeralPeekController.kt"
cp "$B/$F" "$O/EphemeralPeekController.kt"
restore() { cp "$O/EphemeralPeekController.kt" "$B/$F"; }
trap restore EXIT
python3 -I "$HOME/toolchain/r5_mutate.py" "$B/$F" F6a > "$OUT/F6a_apply.txt" 2>&1 || { echo "APPLY FAILED" > "$OUT/ABORT.txt"; exit 1; }
rm -rf /tmp/resource-loader* "$R/app/build/test-results"
gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain > "$OUT/F6a_all.log" 2>&1
echo "exit=$?" >> "$OUT/F6a_all.log"
mkdir -p "$OUT/F6a_xml" && cp app/build/test-results/testDebugUnitTest/TEST-*.xml "$OUT/F6a_xml/" 2>/dev/null
restore
if diff -q "$O/EphemeralPeekController.kt" "$B/$F" > /dev/null && git diff --quiet -- app/src/main && [ "$(grep -rn MUTATION app/src | wc -l)" = "0" ]; then
  echo "RESTORED_IDENTICAL" > "$OUT/restore.txt"
else
  echo "RESTORE_DIFFERS" > "$OUT/restore.txt"
fi
rm -rf /tmp/resource-loader*
echo DONE > "$OUT/done.txt"

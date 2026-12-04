#!/bin/bash
# SCRATCH copy only. E2: pump-fixed Finding 2 test vs N2 (+ expiry probe), 4 runs, expecting 4 of 4 caught.
#                    E3: pump-fixed test vs UNMUTATED production, 2 runs, expecting pass.
#                    E4: current test vs N1 (T10), 3 runs, to check that verdict is deterministic too.
. "$HOME/toolchain/env.sh"
S="$HOME/toolchain/merge_scratch"
R="$HOME/CipherKey1"
SB="$S/app/src/main/java/com/example"
RB="$R/app/src/main/java/com/example"
OUT="$HOME/toolchain/n2_fix"
mkdir -p "$OUT"
cd "$S" || exit 1

one() { # label
  rm -rf /tmp/resource-loader*
  gradle cleanTestDebugUnitTest testDebugUnitTest --no-daemon --no-build-cache --console=plain \
    --tests 'com.example.SecurityAuditRegressionTest' > "$OUT/$1.log" 2>&1
  echo "exit=$?" >> "$OUT/$1.log"
  cp app/build/test-results/testDebugUnitTest/TEST-com.example.SecurityAuditRegressionTest.xml "$OUT/$1.xml" 2>/dev/null
}

# E2: production in scratch is already N2 + probe
for i in 1 2 3 4; do one "E2_run$i"; done

# E3: restore clean production
cp "$RB/crypto/SecureVaultRepository.kt" "$SB/crypto/SecureVaultRepository.kt"
for i in 1 2; do one "E3_run$i"; done

# E4: N1 on the controller, current test file
python3 -I "$HOME/toolchain/r5_mutate.py" "$SB/ime/EphemeralPeekController.kt" N1 || echo "N1 APPLY FAILED" > "$OUT/E4_apply_failed.txt"
for i in 1 2 3; do one "E4_run$i"; done
cp "$RB/ime/EphemeralPeekController.kt" "$SB/ime/EphemeralPeekController.kt"
rm -rf /tmp/resource-loader*
echo DONE > "$OUT/done.txt"

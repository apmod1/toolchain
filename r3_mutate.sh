#!/bin/bash
. $HOME/toolchain/env.sh
R=$HOME/CipherKey1; B=$R/app/src/main/java/com/example; O=$HOME/toolchain/r3_orig; OUT=$HOME/toolchain/r3_results
REPO=$B/crypto/SecureVaultRepository.kt; CTRL=$B/ime/EphemeralPeekController.kt; PLAY=$B/ui/screens/PlaygroundScreen.kt; SVC=$B/ime/CipherKeyImeService.kt
for f in $REPO $CTRL $PLAY $SVC; do cp $f $O/$(basename $f); done
restore() { cp $O/SecureVaultRepository.kt $REPO; cp $O/EphemeralPeekController.kt $CTRL; cp $O/PlaygroundScreen.kt $PLAY; cp $O/CipherKeyImeService.kt $SVC; }
run() { # key file testclass
  python3 -I $HOME/toolchain/r3_mutate.py "$2" "$1" || { echo "MUTATION_APPLY_FAILED $1" > $OUT/$1.log; restore; return; }
  (cd $R && gradle testDebugUnitTest --no-daemon --console=plain --tests "$3" > $OUT/$1.log 2>&1; echo "EXIT=$?" >> $OUT/$1.log)
  cp $R/app/build/test-results/testDebugUnitTest/TEST-$3.xml $OUT/$1.xml 2>/dev/null
  restore
}
run M1 $REPO com.example.ClearVaultAtomicityTest
run M2 $PLAY com.example.PlaygroundClipboardTest
run M3 $CTRL com.example.ProductionSourceHygieneTest
run M4 $REPO com.example.InFlightInvalidationTest
run M5 $CTRL com.example.InFlightInvalidationTest
run M6 $SVC  com.example.CipherKeyImeServiceTest
run M7 $CTRL com.example.InFlightInvalidationTest
run M8 $CTRL com.example.InFlightInvalidationTest
run M9 $REPO com.example.InFlightInvalidationTest
ok=1; for f in $REPO $CTRL $PLAY $SVC; do diff -q $O/$(basename $f) $f >/dev/null || ok=0; done
if [ $ok = 1 ]; then echo "RESTORED_IDENTICAL" > $OUT/done.txt; else echo "RESTORE_DIFFERS" > $OUT/done.txt; fi
grep -rn "MUTATION" $B | head >> $OUT/done.txt

#!/bin/bash
. $HOME/toolchain/env.sh
R=$HOME/CipherKey1; B=$R/app/src/main/java/com/example; O=$HOME/toolchain/r3_orig; OUT=$HOME/toolchain/r3_results
CTRL=$B/ime/EphemeralPeekController.kt; REPO=$B/crypto/SecureVaultRepository.kt; PLAY=$B/ui/screens/PlaygroundScreen.kt; SVC=$B/ime/CipherKeyImeService.kt
for f in $REPO $CTRL $PLAY $SVC; do cp $f $O/$(basename $f); done
restore() { cp $O/SecureVaultRepository.kt $REPO; cp $O/EphemeralPeekController.kt $CTRL; cp $O/PlaygroundScreen.kt $PLAY; cp $O/CipherKeyImeService.kt $SVC; }
runone() { # label key(or NONE)
  if [ "$2" != NONE ]; then python3 -I $HOME/toolchain/r3_mutate.py "$CTRL" "$2" || { echo APPLY_FAILED > $OUT/$1.log; restore; return; }; fi
  (cd $R && gradle testDebugUnitTest --no-daemon --console=plain --tests 'com.example.InFlightInvalidationTest' > $OUT/$1.log 2>&1; echo "EXIT=$?" >> $OUT/$1.log)
  cp $R/app/build/test-results/testDebugUnitTest/TEST-com.example.InFlightInvalidationTest.xml $OUT/$1.xml 2>/dev/null
  restore; rm -rf /tmp/resource-loader* 2>/dev/null
}
runone FIX_NONE NONE
runone FIX_M7 M7
runone FIX_M8 M8
runone FIX_M10 M10
ok=1; for f in $REPO $CTRL $PLAY $SVC; do diff -q $O/$(basename $f) $f >/dev/null || ok=0; done
[ $ok = 1 ] && echo RESTORED_IDENTICAL > $OUT/fix_done.txt || echo RESTORE_DIFFERS > $OUT/fix_done.txt
grep -rn MUTATION $B >> $OUT/fix_done.txt

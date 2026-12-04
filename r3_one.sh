#!/bin/bash
. $HOME/toolchain/env.sh
R=$HOME/CipherKey1; CTRL=$R/app/src/main/java/com/example/ime/EphemeralPeekController.kt; O=$HOME/toolchain/r3_orig; OUT=$HOME/toolchain/r3_results
cp $CTRL $O/EphemeralPeekController.kt
python3 -I $HOME/toolchain/r3_mutate.py "$CTRL" M10 || { echo APPLY_FAILED > $OUT/M10.log; exit 1; }
(cd $R && gradle testDebugUnitTest --no-daemon --console=plain --tests 'com.example.InFlightInvalidationTest' > $OUT/M10.log 2>&1; echo "EXIT=$?" >> $OUT/M10.log)
cp $R/app/build/test-results/testDebugUnitTest/TEST-com.example.InFlightInvalidationTest.xml $OUT/M10.xml 2>/dev/null
cp $O/EphemeralPeekController.kt $CTRL
rm -rf /tmp/resource-loader* 2>/dev/null; diff -q $O/EphemeralPeekController.kt $CTRL >/dev/null && echo "RESTORED_IDENTICAL" > $OUT/M10_done.txt || echo "RESTORE_DIFFERS" > $OUT/M10_done.txt
grep -rn "MUTATION" $R/app/src/main >> $OUT/M10_done.txt

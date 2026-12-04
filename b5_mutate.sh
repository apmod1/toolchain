#!/bin/bash
. $HOME/toolchain/env.sh
R=$HOME/CipherKey1; I=$R/app/src/main/java/com/example/ime; O=$HOME/toolchain/b5_orig; OUT=$HOME/toolchain/b5_results
run() { (cd $R && gradle testDebugUnitTest --no-daemon --console=plain --tests 'com.example.PromptCloseSequenceTest' > $OUT/$1.log 2>&1; echo "EXIT=$?" >> $OUT/$1.log); cp $R/app/build/test-results/testDebugUnitTest/TEST-com.example.PromptCloseSequenceTest.xml $OUT/$1.xml 2>/dev/null; }
restore() { cp $O/EphemeralPeekController.kt $O/ImeKeyboardUi.kt $I/; }
# Mutation 1: the counter never advances
python3 -I - <<EOF
p="$I/EphemeralPeekController.kt"; s=open(p).read()
old="previous.promptCloseSequence + if (promptClosed) 1L else 0L"; assert s.count(old)==1
open(p,"w").write(s.replace(old,"previous.promptCloseSequence + 0L"))
EOF
run mut1; restore
# Mutation 2: panel layout state not keyed on the counter
python3 -I - <<EOF
p="$I/ImeKeyboardUi.kt"; s=open(p).read()
for n in ("symbolsMode","accentsMode"):
    pass
s2=s.replace("remember(promptCloseSequence) { mutableStateOf(false) }","remember { mutableStateOf(false) }").replace("remember(promptCloseSequence) { mutableIntStateOf(0) }","remember { mutableIntStateOf(0) }")
assert s2!=s
open(p,"w").write(s2)
EOF
run mut2; restore
diff -q $O/EphemeralPeekController.kt $I/EphemeralPeekController.kt && diff -q $O/ImeKeyboardUi.kt $I/ImeKeyboardUi.kt && echo "RESTORED_IDENTICAL" > $OUT/done.txt || echo "RESTORE_DIFFERS" > $OUT/done.txt

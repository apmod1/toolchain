#!/bin/bash
. $HOME/toolchain/env.sh
R=$HOME/CipherKey1; F=$R/app/src/main/java/com/example/crypto/SecureVaultRepository.kt; O=$HOME/toolchain/clear_orig/SecureVaultRepository.kt; OUT=$HOME/toolchain/clear_results
cp $F $O
run() { (cd $R && gradle testDebugUnitTest --no-daemon --console=plain --tests 'com.example.ClearVaultAtomicityTest' > $OUT/$1.log 2>&1; echo "EXIT=$?" >> $OUT/$1.log); cp $R/app/build/test-results/testDebugUnitTest/TEST-com.example.ClearVaultAtomicityTest.xml $OUT/$1.xml 2>/dev/null; cp $O $F; }
mutate() { python3 -I - "$F" "$1" "$2" "$3" <<'EOF'
import sys
p,old,new,count=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4])
s=open(p).read(); assert s.count(old)==count,(old,s.count(old)); open(p,"w").write(s.replace(old,new))
EOF
}
# A: storage order reverted (anchors before the DataStore edit)
mutate '        dataStore.edit { mutablePrefs ->
            mutablePrefs.clear()
            mutablePrefs[KEY_COMPLETED_IME_ENCRYPT] = false' '        if (false) dataStore.edit { mutablePrefs ->
            mutablePrefs.clear()
            mutablePrefs[KEY_COMPLETED_IME_ENCRYPT] = false' 1
mutate '        vaultSealer.deleteKey()

        highestSequenceByVault.clear()' '        dataStore.edit { it.clear() }
        vaultSealer.deleteKey()

        highestSequenceByVault.clear()' 1
run mutA
# B: in-memory anti-replay clears moved before the persistent steps
mutate '        val installId = prefs[KEY_FOREIGN_INSTALL_ID] ?: anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null)

        dataStore.edit' '        val installId = prefs[KEY_FOREIGN_INSTALL_ID] ?: anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null)
        highestSequenceByVault.clear()

        dataStore.edit' 1
run mutB
# D: session authorization dropped
mutate 'authorizeAndInvalidateForClearInGate(requireUnlockedSession = sessionRequired)' 'authorizeAndInvalidateForClearInGate(requireUnlockedSession = false)' 1
run mutD
diff -q $O $F && echo RESTORED_IDENTICAL > $OUT/done.txt || echo RESTORE_DIFFERS > $OUT/done.txt
grep -c -E "if \(false\) dataStore|dataStore.edit \{ it.clear\(\) \}|requireUnlockedSession = false" $F >> $OUT/done.txt

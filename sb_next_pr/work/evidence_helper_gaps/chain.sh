#!/bin/bash
E=~/toolchain/sb_next_pr/work/evidence_helper_gaps
K=/home/vboxuser/CipherKey1-sb-tests10/app/src/test/java/com/example/ConcurrencyTestKit.kt
restore(){ cp $E/ConcurrencyTestKit.kt.orig $K; }
brk(){ # name, sed expr
  restore; sed -i "$2" $K; diff $E/ConcurrencyTestKit.kt.orig $K > $E/diff_$1.txt
  [ -s $E/diff_$1.txt ] || { echo "NO CHANGE $1" >> $E/chain.log; return; }
  rm -rf $E/$1; $E/runone.sh $1; echo "ran $1" >> $E/chain.log; }
restore
brk s_G2 's/workers.forEach { it.interruptIfAlive() }/Unit/'
brk s_G3 's/workers.forEach { it.thread.join(JOIN_MILLIS) }/Unit/'
brk s_G4 's/workers.filter { it.thread.isAlive }/workers.filter { !it.finished }/'
brk s_G5 's/if (alive.isNotEmpty()) {/if (false) {/'
brk s_G6 's/StrongBoxKeyStoreManager(context).deleteKeysExcept(emptySet(), emptySet())/runCatching { StrongBoxKeyStoreManager(context).deleteKeysExcept(emptySet(), emptySet()) }/'
restore
sha256sum $K > $E/restored.sha; diff -q $E/ConcurrencyTestKit.kt.orig $K >> $E/chain.log && echo "RESTORED identical" >> $E/chain.log
cmp $E/orig.sha $E/restored.sha >> $E/chain.log 2>&1
for i in 1 2 3 4 5; do rm -rf $E/green_$i; $E/runone.sh green_$i; echo "ran green_$i" >> $E/chain.log; done
echo ALLDONE >> $E/chain.log

#!/bin/bash
M=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build
EV=~/toolchain/sb_next_pr/work/evidence_final_tree_order
W=CipherKey1-sb-tests9
for spec in "alone KeyProtectionTruthfulnessTest" "forward ForwardOrderSuite" "reverse ReverseOrderSuite"; do
 set -- $spec
 ~/toolchain/sb_build.sh /home/vboxuser/$W --tests com.example.$2 > /dev/null 2>&1
 d=$EV/$1; mkdir -p $d; cp -r $M/results/$W/. $d/; cp $M/build-$W.log $d/
 echo "$1 finished" >> $EV/PROGRESS
done
echo done > $EV/DONE

#!/bin/bash
M=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build
EV=~/toolchain/sb_next_pr/work/evidence_order_runs
for spec in "CipherKey1-sb-tests5 CUR ForwardOrderSuite forward" "CipherKey1-sb-tests5 CUR ReverseOrderSuite reverse" "CipherKey1-sb-prehelper-b PRE ForwardOrderSuite forward" "CipherKey1-sb-prehelper-b PRE ReverseOrderSuite reverse"; do
 set -- $spec
 ~/toolchain/sb_build.sh /home/vboxuser/$1 --tests com.example.$3 > /dev/null 2>&1
 d=$EV/$2_$4; mkdir -p $d; cp -r $M/results/$1/. $d/; cp $M/build-$1.log $d/
done
echo done > ~/toolchain/sb_next_pr/work/tests5b/DONE

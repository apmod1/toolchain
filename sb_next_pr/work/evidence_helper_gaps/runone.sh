#!/bin/bash
# usage: runone.sh <name>
E=~/toolchain/sb_next_pr/work/evidence_helper_gaps; R=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build
~/toolchain/sb_build.sh /home/vboxuser/CipherKey1-sb-tests10 --tests com.example.TearDownKeyStateGuaranteesTest > $E/console_$1.txt 2>&1
mkdir -p $E/$1; cp $R/results/CipherKey1-sb-tests10/*.xml $R/build-CipherKey1-sb-tests10.log $E/$1/ 2>/dev/null
echo done > $E/$1/DONE

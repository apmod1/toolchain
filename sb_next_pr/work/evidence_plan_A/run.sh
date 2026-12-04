#!/bin/bash
# usage: run.sh <runname> <worktree-name> <classes...>
M=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build
E=$HOME/toolchain/sb_next_pr/work/evidence_plan_A
r=$1; w=$2; shift 2
args=(); for c in "$@"; do args+=(--tests "com.example.$c"); done
~/toolchain/sb_build.sh /home/vboxuser/$w "${args[@]}" > $E/$r.out 2>&1
mkdir -p $E/$r; cp -r $M/results/$w $E/$r/xml; cp $M/build-$w.log $E/$r/
grep -h -E '<testsuite |<testcase|<failure' $E/$r/xml/*.xml | cut -c1-260 > $E/$r/summary.txt
echo "bad-log-hits: $(grep -c 'No space left\|immutable workspace\|^e: ' $E/$r/build-$w.log)" >> $E/$r/summary.txt
echo done > $E/$r.done

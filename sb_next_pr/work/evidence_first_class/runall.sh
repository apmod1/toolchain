#!/bin/bash
E=~/toolchain/sb_next_pr/work/evidence_first_class
B=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build
for c in KeyProtectionTruthfulnessTest KeyFailureReportingTest KeyInspectionConcurrencyTest KeyInspectionGapTest KeyInspectionOneUnitTest KeyLockScopeTest KeyOutputGapTest PendingAdoptionFlagSurvivesProviderResetTest ProtectionStatusCommitFailureTest RateLimitLastStepGuardTest ReadOnlyKeyInspectionTest StatusCommitFailureViewsTest VaultStatusFlowKeyAbsenceTest; do
  ~/toolchain/sb_build.sh /home/vboxuser/CipherKey1-sb-tests7 --tests com.example.$c > $E/$c.out 2>&1
  mkdir -p $E/fixed_$c; rm -f $E/fixed_$c/*
  cp $B/results/CipherKey1-sb-tests7/*.xml $B/build-CipherKey1-sb-tests7.log $E/fixed_$c/ 2>/dev/null
  echo "$c $(grep -h -o 'tests="[0-9]*" skipped="[0-9]*" failures="[0-9]*" errors="[0-9]*"' $E/fixed_$c/*.xml | tr '\n' ' ') bad=$(grep -c 'No space left\|immutable workspace\|error:' $E/fixed_$c/*.log)" >> $E/summary.txt
done
echo ALLDONE >> $E/summary.txt

#!/bin/bash
# my own gate on the H12 branch: every relevant suite, one at a time, results to a file
cd /home/vboxuser/ck-h10-ci/c4
out=/home/vboxuser/ck-h10-round3/logs/h12-gate.txt; : > $out
for s in test_ck_structured.py test_handoff.py test_ck_run.py test_ck_names.py test_frames.py test_sb_ws.py test_ck_diag.py test_h10_round3.py test_h10_blind.py test_h10_deep.py test_h7_ab.py test_h8_blind.py test_redact.py test_spec_gate.py mutate_handoff.py; do
  r=$(/home/vboxuser/ck-h10-round3/tools/run_hidden_env.sh /home/vboxuser/ck-h10-ci/c4 $s 2>&1 | grep -E '^TOTAL|^killed|^mutants caught' | tail -1)
  echo "$s: ${r:-NO TOTAL LINE}" >> $out
done
echo DONE >> $out

cd /home/vboxuser/toolchain/sep
export PYTHONDONTWRITEBYTECODE=1
r() { n=$1; shift; ( "$@" ) > $OUT/$n.out 2>&1; echo "$n: $(tail -1 $OUT/$n.out | cut -c1-100)" >> $OUT/SUMMARY.txt; }
: > $OUT/SUMMARY.txt
SEP_UNDER_TEST=$PWD r o1_blind python3 -I test_o1_blind.py
SEP_UNDER_TEST=$PWD r h8_blind python3 -B test_h8_blind.py
r ck_run python3 -I test_ck_run.py
H7_SEP=$PWD SEP_UNDER_TEST=$PWD r h7_ab python3 -B test_h7_ab.py
SEP_UNDER_TEST=$PWD r sandbox python3 -B test_sandbox.py
r ck_names python3 -I test_ck_names.py
r ck_diag python3 -I test_ck_diag.py
SEP_UNDER_TEST=$PWD r h10_round3 python3 -I test_h10_round3.py
SEP_UNDER_TEST=$PWD r h10_gaps python3 -I test_h10_round3_gaps.py
SEP_UNDER_TEST=$PWD r h10_blind python3 -I test_h10_blind.py
SEP_UNDER_TEST=$PWD SEP_BASELINE=$BASE89/sep r h10_deep python3 -I test_h10_deep.py
r mutate_h8 python3 -I mutate_h8.py
echo ALLDONE >> $OUT/SUMMARY.txt

H='/home/vboxuser/CipherKey1-sb-tests8/docs/SECURITY_REVIEW_HISTORY_B1-B6.md'
C='/home/vboxuser/toolchain/sb_next_pr/work/docs_edit/commit_msg.txt'
t=open(H,encoding='utf-8').read()
o="so for G1 the evidence is that run and the mutation round below."
assert t.count(o)==1
t=t.replace(o,"so for G1 the evidence is that run and the mutation round below. The G1 run (console `console_s_G1.txt`, 04:04:33) was made by hand before the script `chain.sh` that made the G2 to G6 runs (first diff file 04:04:43); only that script saves a diff, and its first step restores the helper from `ConcurrencyTestKit.kt.orig`, so the G1 change was gone from the scratch copy by then (inferred from the file times and the script; not verified).")
assert t.endswith('\n')
add="""
(10) *Per-mutant record of round 4 and round 4b (by mutation; ids from the summary files; the change of each survivor as written by the mutant agent).* Round 4 Part A (`sb16`): group 1 (10) m03 m12 m14 m16 m20 m22 m23 m24 m29 m30; group 4 (24) m01 m02 m04 m05 m06 m07 m08 m09 m10 m11 m13 m15 m17 m18 m19 m21 m25 m26 m27 m28 m31 m32 m33 m34. Round 4 Part B: group 1 (1) M19; group 4 (3) P06_pending_kept_for_new_key, D04_discard_pending_kept, F02_generation_failure_sets_pending. Round 4 Part C (`sb15`), regrouped with `VaultStatusFlowKeyAbsenceTest` as the new test: group 1 (18) R01 R02 R03 R04 R05 R06 R08 R09 R10 R12 S01 S02 S03 S04 S05 S08 S09 S10; group 2 (4) R07 S06 S07 S11; group 3 (2) R11 S12; group 4 (0). Round 4b Part A: group 1 (25) m01 m02 m03 m04 m05 m06 m09 m10 m12 m13 m14 m15 m16 m17 m18 m20 m22 m23 m24 m25 m27 m28 m29 m30 m31; groups 2 and 3 (0); group 4 (9), with the change each one makes to `tearDownKeyState`: m07 interrupt uses `thread.interrupt()` unconditionally (candidate equivalent, by reading); m08 interrupt and join merged into one loop, each worker interrupted then joined before the next is interrupted (timing only, by reading); m11 join uses `Worker.join`, which re-interrupts, instead of `Thread.join` (candidate near-equivalent, by reading); m19 the reinstall moved out of the `finally` to after the `try` (candidate equivalent: the inner catch takes every `Throwable`, by reading); m21 the inner catch narrowed to `Exception`, `finally` kept (candidate equivalent, by reading); m26 the delete failure caught separately and recorded into the failure (candidate equivalent, by reading); m32, m33 and m34 the delete called with a non-empty first set, a non-empty second set, and the same non-empty set in both positions (candidates equivalent, by reading). The 15 survivors of round 4 Part A that were real gaps (by reading) are m01 m02 m04 (G1), m05 m06 (G2), m09 m10 (G3), m13 (G4), m15 m17 m18 m27 (G5), m25 m28 m31 (G6; m27 also), and all 15 were killed in 4b.
"""
open(H,'w',encoding='utf-8').write(t+add)
m=open(C,encoding='utf-8').read()
o="25/0/0/9) and the provenance of the failed first run of round 4.\n"
assert m.count(o)==1
m=m.replace(o,"""25/0/0/9) and the provenance of the failed first run of round 4. The paragraph lists
the mutant ids of every group of both rounds and the change made by each of the nine
round-4b survivors (m07 m08 m11 m19 m21 m26 m32 m33 m34: seven equivalent candidates
and two timing-only, by reading). Part B of round 4 is P06, D04, F02 and M19: M19 is
killed, the other three survive the full suite.
""")
open(C,'w',encoding='utf-8').write(m)
print('ok')

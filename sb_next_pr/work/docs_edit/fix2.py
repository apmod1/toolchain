D='/home/vboxuser/CipherKey1-sb-tests8/docs/'
H=D+'SECURITY_REVIEW_HISTORY_B1-B6.md'; R=D+'SECURITY_REVIEW_B1-B6.md'
def patch(path,pairs):
    t=open(path,encoding='utf-8').read()
    for o,n in pairs:
        assert t.count(o)==1,(t.count(o),o[:70]); t=t.replace(o,n)
    open(path,'w',encoding='utf-8').write(t)
patch(H,[
("Claude (the assistant) wrote this note; every claim carries its label. The plan","Claude (the assistant) wrote this note; claims are labelled where the source is a test, a mutation, a reading or the assistant's own record. The plan"),
("Production code (`app/src/main`) is unchanged by them (by diff of the trees, checked earlier).","Production code (`app/src/main`) is unchanged by them (verified by `git diff e160d5a HEAD -- app/src/main`, empty)."),
("for G1 a run with one failing test, G1, is stored but the change applied was not saved, so for G1 the evidence is that run and the mutation round below.","for G1 a run with one failing test, G1, is stored, but the change applied is not among the files stored in `evidence_helper_gaps/`, so for G1 the evidence is that run and the mutation round below."),
("; the guarantees class (`b5629e4`) was written against them by a new test agent that saw behaviour descriptions only.","; the guarantees class (`b5629e4`) was written against these gaps (by the assistant's record: by a new test agent that was given behaviour descriptions only, not the mutants)."),
("Part B (P06, D04, F02, M19 against the full suite only, so group 2 does not apply) 1 / n/a / 0 / 3","Part B (P06, D04, F02, M19, run against the full suite only, so nothing can fall in group 2) 1 / 0 / 0 / 3"),
("the second run (`ba68656`) succeeded in 28 min 28 s, baselines green twice (targeted 133 tests, full 484, holder 2).","the second run (`ba68656`) succeeded in 28 min 28 s (duration from the run page, by the assistant's record), baselines green twice (targeted 133 tests, full 484, holder 2; read from `baseline.json` by script, `work/docs_numbers.out`)."),
("failed after 23 s at the driver's clean-tree check","failed after 23 s (from the run page, by the assistant's record) at the driver's clean-tree check"),
("The tally was written down before the run and the nine survivors matched it exactly:","The tally was written down before the run (by the assistant's record, in the session handoff, not in a stored file of its own) and the nine survivors matched it exactly:"),
("(7) *CI of PR #31 (from artifacts supplied by the owner).*","(7) *CI of PR #31 (from artifacts supplied by the owner; read from the result XML).*"),
("(4) *Also stored.* The run","(4) *Also stored (verified by test).* The run"),
])
patch(R,[
("They tested a different file from the rows of Appendix A.1 and A.2: the 34 helper mutants m01 to m34 change `app/src/test/java/com/example/ConcurrencyTestKit.kt` (the shared teardown) and the 24 repository-level mutants R01 to R12 and S01 to S12 change `StrongBoxKeyStoreManager.kt` and `SecureVaultRepository.kt`; none of them has a row in the appendix, whose lines cover the mutants of rounds 1 to 3b only.","The 34 helper mutants m01 to m34 change `app/src/test/java/com/example/ConcurrencyTestKit.kt` (the shared teardown) and the 24 repository-level mutants R01 to R12 and S01 to S12 change `StrongBoxKeyStoreManager.kt` and `SecureVaultRepository.kt`; none of these 58 mutants has a row in Appendix A, and the summary files are their record."),
("Part B (P06, D04, F02, M19; full suite only) 1 / n/a / 0 / 3","Part B (P06, D04, F02, M19; full suite only) 1 / 0 / 0 / 3"),
("## Appendix A. Every mutant, one row each\n","## Appendix A. Every mutant, one row each\n\n*Note (2026-12-02): the 58 mutants of mutation rounds 4 and 4b (34 helper mutants m01 to m34, 24 repository-level mutants R01 to R12 and S01 to S12) have no rows here; see the note on rounds 4 and 4b in section 9.5.*\n"),
])
c='/home/vboxuser/toolchain/sb_next_pr/work/docs_edit/commit_msg.txt'
patch(c,[("1/n/a/0/3","1/0/0/3"),("the probe\norder correction,","the probe\norder finding,")])
print('ok')

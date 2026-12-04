D='/home/vboxuser/CipherKey1-sb-tests8/docs/'
H=D+'SECURITY_REVIEW_HISTORY_B1-B6.md'; R=D+'SECURITY_REVIEW_B1-B6.md'
W='~/toolchain/sb_next_pr/work/'
def patch(path,pairs):
    t=open(path,encoding='utf-8').read()
    for o,n in pairs:
        assert t.count(o)==1,(t.count(o),o[:70]); t=t.replace(o,n)
    open(path,'w',encoding='utf-8').write(t)
patch(H,[
("Claude (the assistant) wrote this note; claims are labelled where the source is a test, a mutation, a reading or the assistant's own record. The plan","Claude (the assistant) wrote this note. The plan"),
("Five commits on top of `e160d5a`, local until pushed: `bb6189e`","Five commits on top of `e160d5a`: `bb6189e`"),
("(duration from the run page, by the assistant's record)","(duration reported by the owner from the Actions page: not verified)"),
("failed after 23 s (from the run page, by the assistant's record) at","failed after 23 s (reported by the owner from the Actions page: not verified; the failing step is by reading of the run's output) at"),
("(by the assistant's record, in the session handoff, not in a stored file of its own)","(not verified: recorded only in the session handoff before the run)"),
("(by the assistant's record: by a new test agent that was given behaviour descriptions only, not the mutants)","(not verified: by the session handoff, a new test agent that was given behaviour descriptions only, not the mutants)"),
("Round 4b (commit `51a0cfd`, first run, no earlier failure;","Round 4b (commit `51a0cfd`, first run, no earlier failure, as reported by the owner: not verified;"),
("numbers by script from `work/round4_summary_run1.json`, `round4b_summary_run1.json`, `regroup_round4_partC.out`)","numbers by script from `"+W+"round4_summary_run1.json`, `round4b_summary_run1.json` and `regroup_round4_partC.out`, which are outside the repository)"),
("(computed by script from the stored XML of the full uncached run on the tree of `b5629e4`; `work/docs_numbers.py`, `docs_numbers.out`)","(computed by script from the stored XML of the full uncached run on the tree of `b5629e4`; `"+W+"docs_numbers.py` and `docs_numbers.out`, outside the repository)"),
("Part C (24 repository-level mutants against `VaultStatusFlowKeyAbsenceTest` and the helper round's classes): the driver's table counts the helper round's classes as the new tests and gives 0 / 22 / 2 / 0, regrouped with `VaultStatusFlowKeyAbsenceTest` as the new test 18 / 4 / 2 / 0","Part C (24 repository-level mutants, ids `sb15:R01_status_prepares_key` to `sb15:S12_discard_ignores_marker`, run against the targeted classes including `VaultStatusFlowKeyAbsenceTest`): regrouped with `VaultStatusFlowKeyAbsenceTest` as the new test 18 / 4 / 2 / 0 (the driver's own table counts the helper round's classes as the new tests and gives 0 / 22 / 2 / 0)"),
("(34 helper mutants of `ConcurrencyTestKit.tearDownKeyState`)","(34 helper mutants `sb16:m01` to `sb16:m34` of `ConcurrencyTestKit.tearDownKeyState`)"),
])
patch(R,[
("The 34 helper mutants m01 to m34 change `app/src/test/java/com/example/ConcurrencyTestKit.kt` (the shared teardown) and the 24 repository-level mutants R01 to R12 and S01 to S12 change `StrongBoxKeyStoreManager.kt` and `SecureVaultRepository.kt`; none of these 58 mutants has a row in Appendix A, and the summary files are their record.","The 34 helper mutants (`sb16:m01` to `sb16:m34`) change `app/src/test/java/com/example/ConcurrencyTestKit.kt` (the shared teardown) and the 24 repository-level mutants (`sb15:R01_status_prepares_key` to `sb15:S12_discard_ignores_marker`) change `StrongBoxKeyStoreManager.kt` and `SecureVaultRepository.kt`; none of these 58 mutants of round 4 has a row in Appendix A (4b re-ran the 34 helper mutants), and the summary files are their record. The `sb15` ids are not the `sb14:R01_...` rows already in A.2, which are other mutants."),
("(2026-12-02, GitHub Actions; summary files `work/round4_summary_run1.*`, `work/round4b_summary_run1.*`, `work/regroup_round4_partC.out`; text in section 12.11 of the history)","(2026-12-02, GitHub Actions; summary files `"+W+"round4_summary_run1.*`, `"+W+"round4b_summary_run1.*`, `"+W+"regroup_round4_partC.out`, which are outside the repository; text in section 12.11 of the history)"),
("*Note (2026-12-02): the 58 mutants of mutation rounds 4 and 4b (34 helper mutants m01 to m34, 24 repository-level mutants R01 to R12 and S01 to S12) have no rows here; see the note on rounds 4 and 4b in section 9.5.*","*Note (2026-12-02): the 58 helper and repository-level mutants of mutation round 4 (`sb16:m01` to `sb16:m34`, `sb15:R01_status_prepares_key` to `sb15:S12_discard_ignores_marker`; round 4b re-ran the 34 helper mutants) have no rows here; see the note on rounds 4 and 4b in section 9.5.*"),
])
patch('/home/vboxuser/toolchain/sb_next_pr/work/docs_edit/commit_msg.txt',[
("docs: record the plan completion, the teardown defect, mutation rounds 4 and 4b and the CI results","docs: record the teardown order defect, the helper tests, mutation rounds 4 and 4b and the CI results"),
("round 4: 10/0/0/24, 1/0/0/3, 18/4/2/0;","round 4: 10/0/0/24, 1/0/0/3, 18/4/2/0 regrouped with a driver table of 0/22/2/0;"),
])
print('ok')

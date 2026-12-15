# O1 prototype report

Files changed (see proto.diff): work/sep/runner/ck_run.py, work/sep/mutate_h8.py (only the allowed mutant deletion).

## Statements -> implementation (all in ck_run.py)
- T1/T2/T7: constant TEST_KEEP (11 entries); prepare_tree for ck-test calls `sb_ws.archive_into(rev, list(TEST_KEEP), scratch)` (module attribute). Path-component matching is git's pathspec matching (no trailing-slash/glob). Missing entries are skipped by archive_into; none existing -> die -> refused.
- T3: overlay loop unchanged, after prune.
- T4: only listed paths are extracted; prune unchanged for folders.
- T5: else-branch keeps the old ls-tree + archive_into of the whole revision for ck-code/ck-mutant; rmtree of app/src/test unchanged.
- T6: archive step wrapped like the prune (BaseException: rmtree scratch, report_leftover, KeyboardInterrupt re-raised, else refuse_reduction -> stdout `RUNNER REFUSED: ...`, sys.exit(3)). Message carries the exception type only.
- T8: symlink in kept folder -> die -> SystemExit(2) -> same wrap -> exit 3.
- T9: check_source_sets(rev) (git ls-tree -z --name-only rev -- app/src/), called first in prepare_tree for ck-test, before mkdtemp. Any direct child other than main/test/androidTest (folder or file) -> refuse_reduction naming it, exit 3. A failure of the check itself also refuses (exit 3).
- T10: the first os.walk loop of prune_for_test_role (the `src`/`test` name rule, and the now-pointless `rel == TEST_ROOT` skip) is deleted; docstring updated. File-by-file handling under app/src/test unchanged.

## Suites (SEP_UNDER_TEST / H7_SEP = work/sep, python3 -B)
- test_h8_blind.py: TOTAL passed 67 / 67
- test_ck_run.py: TOTAL passed 289 / 289
- test_h7_ab.py: TOTAL passed 20 / 20
- test_sandbox.py: TOTAL passed 46 / 46
- mutate_h8.py (after deleting "other source sets kept"): control green; mutants caught 13 / 13
Not run: any other suite.
Own ad-hoc check (temp git repo, not kept, no test files written to work/): T9 refuses with exit 3 naming app/src/debug; extraction holds only gradle*, app/src/main, app/src/test (docs/README absent); with sb_ws.archive_into patched to raise, prepare_tree exits 3 with the RUNNER REFUSED line and no scratch folder is left.

## Ambiguities / readings
- The spec's impact section says the H8 fixtures contain `app/src/testDebug`, but grep of the work copy finds no `testDebug` in test_ck_run.py or test_h8_blind.py, so those suites pass unchanged (the T9 conflict did not materialise here).
- The T9 refusal happens inside prepare_tree (after main created the run folder), not earlier in main; the spec only demands before the scratch folder. The run folder under RUNS remains, as for other refusals.
- Names in the T9 line are unicode-escaped if non-printable, so the line stays single-line.
- Removing the name rule made the `rel == TEST_ROOT` skip dead, so the whole first loop was removed, not just the branch.
- Mutant "prune error swallowed" still has its anchor text once; the reduction wrapper uses a separate helper (refuse_reduction) to avoid duplicating it.
Nothing in the spec was unsatisfiable.

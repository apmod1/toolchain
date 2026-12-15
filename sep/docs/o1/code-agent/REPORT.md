# O1 code report

Changed files (work/sep): runner/ck_run.py, mutate_h8.py (the one allowed edit). See code.diff.

## Changes in ck_run.py
- Constants KEEP_TEST (the fixed keep list, TEST_ROOT used for app/src/test) and ALLOWED_SRC (main, test, androidTest).
- check_source_sets(rev) (T9), printable(name), refuse_tree(why) (one refusal path, sys.exit(3), stdout).
- prepare_tree: for ck-test, check_source_sets before mkdtemp; extraction `sb_ws.archive_into(rev, list(KEEP_TEST), scratch)` inside try/except BaseException (rmtree scratch, report_leftover, re-raise KeyboardInterrupt, else refuse_tree(type name)); other roles keep the old whole-revision code unchanged.
- prune_for_test_role: the first os.walk loop (name rule plus the no-op dirs.remove of app/src/test) deleted; docstring updated. Module docstring line updated.

## Statements
- T1/T2/T4/T7: KEEP_TEST + archive_into with exact pathspecs (git ls-tree/archive match whole components; missing entries skipped by archive_into; folders only come from extracted members). Constant, no roles.json/workspace input.
- T3: overlay loop unchanged, after the reduction and prune.
- T5: else-branch is the old code; the app/src/test rmtree for ck-code/ck-mutant untouched.
- T6/exit note: the try/except BaseException around archive_into in prepare_tree; text carries only the type name; module attribute lookup `sb_ws.archive_into`.
- T8: link inside a kept folder: die -> SystemExit -> exit 3 + RUNNER REFUSED (checked on a temp repo). Link outside list: build proceeds (checked).
- T9: check_source_sets (git ls-tree -z --name-only rev app/src/, last component not in ALLOWED_SRC, folder or file), before scratch creation; named entry escaped (newline shows as \x0a).
- T10: name rule deleted, not narrowed. Checked: app/src/main/kotlin/src/testutil/X.kt and gradle/src/testdata/G.txt stay (temp repo, prune stubbed out for that check).

## Suites (SEP_UNDER_TEST / H7_SEP = work/sep, python3 -B)
- test_h8_blind.py: TOTAL passed 67 / 67
- test_ck_run.py: TOTAL passed 289 / 289
- test_h7_ab.py: TOTAL passed 20 / 20
- test_sandbox.py: TOTAL passed 46 / 46
- mutate_h8.py (after deleting "other source sets kept"): mutants caught 13 / 13 (control green)

## Throwaway check (temp git repos, not in work/)
Keep list result, gradlew exec bit, ck-code tree whole, T9 refusals (dir, plain file, newline name) exit 3 with no scratch left, link inside kept folder exit 3 no scratch left, no-keep-entry exit 3 no scratch left, link outside list ok. For the keep-list check I stubbed prune_for_test_role (it needs a real role rule); the prune itself is exercised by the suites. A full run through main with stub was not exercised by me beyond the suites.

## Ambiguities / readings
- T9 git failure while listing app/src is also refused with exit 3 (type only).
- Refusal text for the reduction: "the ck-test tree could not be built (<Type>)". For T9 the text names the entry instead of a type. Prune keeps its own refuse_read_rule text.
- die() still writes its `sb_ws: ...` line to STDERR (it names a member path) before the refusal; only the stdout line is limited to the type. Not changed (sb_ws is out of scope).
- The two H8 suites in orig carry no testDebug fixture entries (grep found none), so no expectation conflict occurred.
- Docs (H8_TEST_SHEET.md, REVIEW_AND_STATUS.md) not touched, not in scope.
- Unsatisfied: nothing known.

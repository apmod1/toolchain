# Message 3: amended sheet (revision 6) sent to the same blind test writer (SendMessage, 2026-12-15)

Sent after the owner approved the roles-file amendment and ruled T6 review-only. The writer applied it from the amended sheet; the coordinator did not edit the suite.

---
Please update your O1 blind suite to the amended sheet, revision 6.

The sheet at /tmp/claude-1000/s/309172047266/scratchpad/o1-writer/SHEET.md is now revision 6. The old one is kept as SHEET.rev5_previous.md; read both and note the differences. Two changes:

1. T6 is REVIEW ONLY. Remove all T6 cases (the 6 patched harness cases and the 3 controls). Write no replacement T6 test and do not patch sb_ws.archive_into anywhere.
2. For the revisions WITHOUT app/src/test (R1 of T3, the sparse revision and the no-keep revision of T2), the ck-test roles-file archive_paths is ["app/src/test", "build.gradle.kts", "README.md"] (reasons are in the sheet). Do NOT use it for the T8 revisions or any revision that has a tracked link under an archive path; those keep ["app/src/test"]. Make sure every revision that uses it really contains at least one of those paths.

Everything else stays unless the new sheet says otherwise. Same rules as before: you still must not read anything outside the o1-writer folder, run the programs under test, or search the filesystem. You may py_compile and run your own helper self-checks in temp folders. Write the updated suite to test_o1_blind.py (the previous version is saved as test_o1_blind.rev1_before_amendment.py; do not modify that copy) and update NOTES.md: drop T6 from the coverage list, record the archive_paths handling, and keep your remaining ambiguities. Reply with the new case count, the py_compile result, and the CannotRun check (SEP_UNDER_TEST unset: every case FAILs with CannotRun, exit 1, no traceback).

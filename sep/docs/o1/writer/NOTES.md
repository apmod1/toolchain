# NOTES for test_o1_blind.py (updated to SHEET.md revision 6; never run against the real programs)

## Coverage per sheet statement
- T1 (all 3 commands, R0): "no revision path outside keep list" (generic, any path of the revision not allowed), prefix traps absent,
  documents/dot files/unknown folders absent, androidTest absent, unlisted test sources absent, nested `main/debug/X.kt` and
  `main/res/x.txt` present. Every absence case also requires the run to have happened and the kept files to be present.
- T2 first half: all kept files compared byte for byte (includes a binary file and CRLF). Second half: R without `gradlew.bat`
  (runs, absent), sparse revision (several entries missing, no placeholder `gradle` folder), revision with NO keep entry
  (exit 3, RUNNER REFUSED:, no scratch folder) with control = same fixture plus `.env.example` (tree is exactly that file).
- T3 both forms: agent new file + changed listed test (R0); R1 with no `app/src/test` (exactly the agent file below app/src/test).
- T4: stub records dirs; every recorded folder must contain a file, except `app/src/test`; plus a revision where only an unlisted
  test source is under app/src/test (the folder itself may remain, nothing else under it).
- T5: ck-code and ck-mutant on R0: extras + kept files present, no app/src/test, workspaces/repo unchanged.
- T6: REVIEW ONLY per revision 6. No T6 case and no patching of sb_ws.archive_into anywhere. The externally visible part is covered by T8 and the T2 no-keep refusal.
- T7: three roles-file variants (ck-code, ck-mutant, both), tree identical to the baseline run, roles file really changed (control).
- T8: file symlink, folder symlink inside app/src/main, symlink inside gradle/wrapper: refused (3 commands). Outside the list
  (`docs/link`, `scripts/dirlink`): run proceeds, links absent.
- T9 (a) debug (names `debug` on the RUNNER REFUSED: line), (b) release, ciDebug, testDebug (with DebugOnlyTest.kt and
  debug.txt), sharedTest, (c) main+test control and R0 with androidTest, (d) ck-code/ck-mutant on the debug revision not refused
  and tree unchanged, (e) single file in debug, `app/src/.gitignore`, `app/src/notes.txt` refuse; `main/.gitkeep`,
  `main/debug/X.kt`, `test/release/Y.kt` (listed via --modify), `test/release/Z.txt` do not refuse and are kept.
- T10: the five files present with revision bytes; control: Hidden10Test.kt and androidTest absent. All 3 commands.
- gradlew exec bit (owner x bit), scratch root mode exactly 0o2770, repo/workspaces/manifests unchanged (digest before/after).
- Refusal rule: every refusal case asserts exit 3 + a line starting `RUNNER REFUSED:` + stub never called + nothing new under
  `<CK_RUN_M>/ck-run/`. Refusal cases are GATED on the R0 control for the same command (fail if the control did not run normally).
- CannotRun: with SEP_UNDER_TEST unset all 217 cases print FAIL ... CannotRun (checked by running my own file in that mode only).

## archive_paths handling (revision 6)
- The roles file is rewritten at every fixture preparation. Default ck-test archive_paths is ["app/src/test"].
- ["app/src/test", "build.gradle.kts", "README.md"] is used ONLY for: R1 of T3, the T2 sparse revision, the T2 no-keep revision
  and its one-keep control (same shape, same paths). The suite refuses to prepare (fixture defect, case FAILs) if such a revision
  contains none of build.gradle.kts / README.md or contains any tracked link. All T8 and other revisions keep ["app/src/test"].
- The T4 "only an unlisted source under app/src/test" revision has app/src/test, so it keeps the default.

## Could not test black-box
- Symlink inside `app/src/test` (a kept folder): sb_ws may refuse to build the workspace for it, which I cannot tell apart from the
  runner refusing. Only `app/src/main` and `gradle/` symlinks are used.
- T6 (reduction failure): review item for the owner, no test.
- That the scratch is deleted after a successful run is not asserted (sheet only says so in passing in the stub paragraph).
- Whether `test-all` passes `-` as the class to the stub is not asserted.

## Ambiguities / assumptions
- Sheet has two statements labelled T2 and two labelled T3; treated as separate statements.
- "Source file" under app/src/test is taken as `.kt` and `.java` only; `.kts` and sources inside `resources/` are not used (H8 behaviour not restated).
- T9(a) "names debug": required ON the RUNNER REFUSED: line itself (case sensitive). For (b) the variant folder name must be on that line.
- T9(d) "trees unchanged": read as the whole revision except `app/src/test` (so `app/src/debug/*` files must be present). If ck-code
  is meant to drop other things this is stricter than the sheet.
- Refusal lines are searched in stdout+stderr combined.
- "Repository unchanged" is checked as a digest of the whole fixture folder including `.git` (an index refresh by a git read command would count as a change).
- The 'RUNNER REFUSED:' line must start at column 0.
- Revisions with no `app/src/test` (R1, sparse, no-keep) assume `sb_ws.py build ck-test` works for them (the sheet implies it for R1).
- The stub always exits 0 with BUILD SUCCESSFUL, never imitates a Gradle "no tests found" failure.
- The mutant fixture (id M1, edit on Calc.kt `a + b` -> `a - b`) follows the sheet's file format.

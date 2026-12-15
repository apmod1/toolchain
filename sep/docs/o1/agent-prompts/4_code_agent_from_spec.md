# Prompt 4: the O1 code agent, from the spec only (general-purpose subagent, 2026-12-15)

Sent verbatim as the Agent tool prompt. Folder given to it: `O1_SPEC.md` (read-only, current revision with T10 and the refusal contract), `orig/` and `work/` copies of the `sep` tree. The prototype, the blind suite and the writer's folder were off limits. Its result was applied to the real tree.

---
You are the CODE AGENT for "O1" of a separation toolchain. You implement it from a written spec ALONE, in a scratch copy. Your result will be compared with an independently written implementation and with a blind test suite you will never see, so do not guess at tests and do not fit the code to any test of O1.

FOLDER (the only place you may work): /tmp/claude-1000/s/309172047266/scratchpad/o1-code/
- O1_SPEC.md : your specification (read-only). Statements T1 to T10, the refusal contract, the exit-code note, the implementation contracts, review notes. Read ALL of it first. T6 is review-only (no test exists for it); implement it carefully anyway, a human reviews the code against it.
- orig/ : a read-only pristine copy of the current `sep` tree plus a few root scripts. Never modify it. It is the baseline for the diff.
- work/ : a writable copy of the same tree. Make ALL changes here. The runner is work/sep/runner/ck_run.py.

WHAT TO BUILD (in work/sep/runner/ck_run.py; touch nothing else except the one allowed edit to mutate_h8.py below)
- T9: before any scratch folder is created, a ck-test run is REFUSED if the revision has a tracked entry directly under app/src/ other than main, test, androidTest (folder OR plain file). Exit via sys.exit(3), a line starting `RUNNER REFUSED:` on STDOUT at column 0 that names the offending entry (escape non-printable characters so it stays one line), stub never called, no scratch folder left. ck-code and ck-mutant unaffected.
- T1/T2/T3/T4/T7/T8: for role ck-test only, build the tree from the fixed keep list (a constant of the runner), matched by path component, extracting through `sb_ws.archive_into(rev, pathspecs, dest)` looked up as a MODULE ATTRIBUTE at call time (never `from sb_ws import archive_into`). Keep the H8 pruning of unlisted test sources inside app/src/test, the overlay of accepted agent files, and everything else as today.
- T6 and the exit-code note: wrap the reduction like the existing prune is wrapped so ANY failure of it removes the scratch folder and refuses with exit 3 and a `RUNNER REFUSED:` stdout line, no traceback, text carrying only the exception type; KeyboardInterrupt is cleaned up and re-raised as the prune does.
- T10: REMOVE the H8 prune's name rule (the branch that deletes any folder whose name contains `test` under a folder called `src`). Delete it; do not narrow it.
- T5: ck-code and ck-mutant trees byte for byte what they are today.
- Style: follow the file's existing style and comments; small, readable change; no new modules; no new dependencies.

HARD RESTRICTIONS (violating any invalidates the exercise; if you are about to, stop and say so in your report)
- Do NOT read, list, grep or open anything outside /tmp/claude-1000/s/309172047266/scratchpad/o1-code/ other than Python's standard library, the system tools you run, and temp folders you create. FORBIDDEN in particular: /tmp/claude-1000/s/309172047266/scratchpad/o1-writer/, /tmp/claude-1000/s/309172047266/scratchpad/o1-proto/ (another implementation exists there and you must not see it), every other scratchpad folder, /home/vboxuser/ck-h11-draft, /home/vboxuser/toolchain, /home/vboxuser/CipherKey1, /home/vboxuser/ck-h10-*, /home/vboxuser/agent-ws, /home/vboxuser/.claude, /opt, /media. Do not search for such files.
- Do NOT edit any existing test or suite under work/sep (test_*.py), and do NOT write tests of O1 into work/. Do not touch orig/ or O1_SPEC.md.
- No sudo, no Gradle, no network, no installing anything.

WHAT YOU MAY RUN, from work/sep with SEP_UNDER_TEST pointing at the work/sep folder (python3 -B; for test_h7_ab.py the variable is H7_SEP): these existing suites are your regression net; report each result line:
- test_h8_blind.py (expect 67/67), test_ck_run.py (expect 289/289), test_h7_ab.py, test_sandbox.py (needs the root scripts that sit next to sep/ in work/).
- mutate_h8.py: first make this ONE allowed edit in work/sep/mutate_h8.py: delete the mutant tuple named "other source sets kept" (its target line is gone). Then run it; expect all remaining mutants caught; report the result.
If a regression suite fails, find out whether your change or the environment caused it. If a suite expectation conflicts with the spec, DO NOT change the suite: report the case name, what it expects, what the spec says, and stop on that point.
You may also write a throwaway check of your own on a temp git repository (a fixture revision built in a temp folder) to see your behaviour, but do not place it in work/.

DELIVERABLES (all inside o1-code/): the patched work/ tree; `code.diff` (`diff -ru orig work`, only changed files, no pycache); REPORT.md with: what you changed, each statement T1 to T10 and where it is implemented, the exact result line of each suite you ran, each place where the spec was ambiguous or contradictory and the reading you chose, and anything you could not satisfy. Do not claim anything you did not run. Nothing is installed anywhere.

Final reply: file paths, suite result lines, ambiguities (short).

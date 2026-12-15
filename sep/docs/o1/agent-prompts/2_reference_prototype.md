# Prompt 2: the reference prototype of O1 (general-purpose subagent, 2026-12-15)

Sent verbatim as the Agent tool prompt. Folder given to it: `O1_SPEC.md` (read-only), `orig/` (read-only copy of the `sep` tree and root scripts) and `work/` (writable copy). The blind suite, the writer's folder and the owner's drafts were off limits.

---
You are the CODE AGENT for "O1" of a separation toolchain, building a REFERENCE PROTOTYPE in a scratch copy. The prototype will later be used to cross-check a blind test suite, so it must be written from the spec ALONE, never fitted to any test of O1.

FOLDER (the only place you may work): /tmp/claude-1000/s/309172047266/scratchpad/o1-proto/
- O1_SPEC.md : your specification (read-only). Statements T1 to T10 plus the refusal contract, the exit-code note and the T6 implementation contract. Read ALL of it first.
- orig/ : a read-only pristine copy of the current `sep` tree (and a few root scripts). Never modify it. It is the baseline for the diff.
- work/ : a writable copy of the same tree. Make ALL changes here. The runner is work/sep/runner/ck_run.py.

WHAT TO BUILD (in work/sep/runner/ck_run.py, and nothing else unless the spec forces it)
1. T9: before any scratch folder is created, a ck-test run is REFUSED if the revision has a tracked entry directly under app/src/ other than main, test, androidTest (folder OR plain file). Exit 3 via sys.exit(3), a line starting `RUNNER REFUSED:` on STDOUT at column 0 that names the offending entry, stub never called, no scratch folder left. ck-code and ck-mutant unaffected.
2. T1/T2/T3/T4/T7/T8: for role ck-test only, build the tree from the fixed keep list (a constant of the runner) instead of the whole revision, matched by path component, extracting through `sb_ws.archive_into(rev, pathspecs, dest)` looked up as a MODULE ATTRIBUTE at call time (the runner does `import sb_ws` already; never `from sb_ws import archive_into`). Keep the H8 pruning of unlisted test sources inside app/src/test, the overlay of accepted agent files, and everything else as today.
3. T6 and the exit-code note: wrap the reduction like the existing prune is wrapped so ANY failure of it (RuntimeError, SystemExit(2) from die(), anything) removes the scratch folder and refuses with exit 3 and a `RUNNER REFUSED:` stdout line, no traceback. KeyboardInterrupt is cleaned up and re-raised, as the prune does.
4. T10: REMOVE the H8 prune's name rule (the branch that deletes any folder whose name contains `test` under a folder called `src`). Do not narrow it: delete it. The file-by-file handling under app/src/test stays.
5. T5: ck-code and ck-mutant trees must be byte for byte what they are today.

HARD RESTRICTIONS (violating any invalidates the exercise; if you are about to, stop and say so in your report)
- Do NOT read, list, grep or open anything outside /tmp/claude-1000/s/309172047266/scratchpad/o1-proto/ other than Python's standard library, the system tools you run, and temp folders you create. In particular FORBIDDEN: /tmp/claude-1000/s/309172047266/scratchpad/o1-writer/ (test_o1_blind.py, NOTES.md, SHEET.md, against_current.out: a blind test suite for O1 exists and you must not see it or infer it), /home/vboxuser/ck-h11-draft, /home/vboxuser/toolchain, /home/vboxuser/CipherKey1, /home/vboxuser/ck-h10-*, /home/vboxuser/agent-ws, /home/vboxuser/.claude, /opt, /media, and any other scratchpad folder. Do not search for such files.
- Do NOT edit any existing test or suite under work/sep (test_*.py, mutate_*.py except as stated below), and do NOT write new tests of O1 into work/. Do not touch orig/ or O1_SPEC.md.
- No sudo, no Gradle, no network, no installing anything, nothing outside the folder and temp folders.

WHAT YOU MAY RUN, from work/sep with SEP_UNDER_TEST pointing at the work/sep folder (use `python3 -B` or `-I`; for test_h7_ab.py the variable is H7_SEP). These existing suites are your regression net; report each result:
- test_h8_blind.py: expect 67/67.
- test_ck_run.py: expect 289/289.
- test_h7_ab.py and test_sandbox.py (test_sandbox may need the root scripts that sit next to sep/ in work/).
- mutate_h8.py: run it ONLY after you make this one allowed edit in work/sep/mutate_h8.py: delete the mutant tuple named "other source sets kept" (its target line is gone). Expect 13 of 13 caught; report what you actually get. Do not run it against orig.
If any regression suite fails, find out whether your change or the environment caused it; if a suite expectation conflicts with the spec, DO NOT change the suite: report the case name, what it expects, what the spec says, and stop on that point.

DELIVERABLES (all inside o1-proto/): the patched work/ tree; `proto.diff` (`diff -ru orig work` limited to files you changed, no pycache); REPORT.md with: what you changed (short), each statement T1 to T10 and where it is implemented, the exact result line of each suite you ran, anything in the spec that was ambiguous or contradictory and the reading you chose, and anything you could not satisfy. Do not claim anything you did not run. Nothing is installed anywhere.

Final reply: the file paths, the suite result lines, and the ambiguities (short).

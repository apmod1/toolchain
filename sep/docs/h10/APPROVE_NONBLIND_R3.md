# H10 round 3: approval needed (non-blind tests) and the mutant designer brief

## Results
Old code: all 19 suites green. New code: test_ck_names 17, test_ck_run 6, test_frames 1 failures; all pass after the changes
below (85/85, 290/290, 4/4). mutate_h8, mutate_handoff and mutate_sandbox score the same on old and new code (14/14,
23/24, 21/21). No other program in sep/ reads the old report shape. These edits are the coordinator's, made after reading
the code. Exact lines: CHANGED_nonblind.diff.

## A. Changes (old -> new)
test_frames.py: "at T.kt:9" -> "at: T.kt:9".
test_ck_run.py:
 1. "at T.kt:42" -> "at: T.kt:42" (two cases).
 2. "3 stack frame(s) ... omitted" -> "omitted frames: 3".
 3. "Caused by:" present -> "causes: message withheld" present.
 4. "Caused by: <type>: Failed to persist ‹internal›" -> "causes: <same>".
 5. Withheld cause: "Caused by: message withheld (ref " -> some ENTRY of the causes row starts with "message withheld (ref ".
    (I first wrote a looser check, then tightened it to entry level.)
 6. Hidden-file frame absent: "at T.kt:42" not in the output -> "T.kt:42" not in any "at:" row.
test_ck_names.py:
 7. Cause lines counted -> entries of the causes row counted.
 8. Omitted notice -> "omitted frames: N" rows with N above 0.
 9. Shown frame lines -> "at:" rows other than "at: -".
10. Unreadable results: also require no "at:", "causes:" or "omitted frames:" row.

## What got weaker
- The line-count halves of the test_ck_names comparisons are now equal by construction (fixed rows) and prove nothing.
- The two cases named in Appendix A are unchanged; the round-3 cases supersede them (not "fixed").

## B. Mutant designer brief (sent only after your OK on A)
"You design faults to test a test suite you will not see. Your folder holds SPEC.md, AMENDMENTS_R3.md and sep/ (the program,
without tests). Write 15 to 30 small faults in how ck-test reports are rendered (sep/runner/ck_run.py) to MUTANTS.json, as a
list of {"id", "description", "expected_effect", "edits": [{"file", "old", "new"}]}. Each old text must occur exactly once,
the changed file must compile, and each fault must break a stated rule in SPEC.md or AMENDMENTS_R3.md; name the rule.
Write nothing else. Do not look for tests."

## Reply
Approve A? Approve B?

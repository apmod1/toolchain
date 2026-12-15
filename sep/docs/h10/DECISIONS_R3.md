# H10 round 3: decisions needed (2026-12-08). Reply by number.

## State
- Round 3 suite 148/149, blind 266/266, deep 451/451 (pre-H10 baseline), all on the candidate in `code-work/`.
- Removing a rule and rerunning: prefix fallback, nested skip, cap room and `(+N more)` are each caught. The old cap slice is NOT.
- Not run: new mutant designer, non-blind suites, CI, real Gradle. Nothing is in `~/toolchain`, committed or pushed.

## Needed before the next agent turn
1. Nested verbatim copies are skipped (item 17). This was the reviewer's call, not yours. Keep it? (Covers 8 new test cases and 1 rewritten.)
2. [RAN] With CR-only line ends, a nested copy's fake text shows in the row:
   `causes: java.lang.AssertionError: top Caused by: a.b.C: fake at a.B.c(Probe.kt:77)`
   LF and CRLF show only `... top`. None of 287 local real failures contains CR. Fix it?
3. Coder choice: if a nested copy ends on the `Caused by:` line, the rest of that line is skipped too. Keep?
4. Coder choice: nested copies are skipped even when the 3 cause slots are full. Keep?
5. The old cap slice splits a failure block when 41 to 43 lines precede the failures (arithmetic), and no test has such a count.
   May I send the tester exactly this: "Vary the number of lines before TESTS: (for example 40 to 44, 100 and 200 rejected
   files) with more than 30 failures, and require every printed block to be complete."
6. Tester: its prefix-shape cases expect no fake cause text, based on your "I do not want fake cause text from the message".
   Is that reading right?

## Can wait
7. Coder: text left on the same line after the TOP message copy is parsed as a normal line. Keep?
8. Coder: `omitted frames` counts hidden or fileless frames only; visible frames past 10 go into `(+N more)`. Keep?
9. Coder: an empty cause prints as an empty entry. Keep?
10. Cap: only ONE failure block is guaranteed when many lines precede. Enough?
11. Cap: no "N failures not shown" line; the total is on the TESTS: line only. Keep?
12. Tester assumption: with mismatched CR/CRLF/LF the copy is still skipped; those cases have no harmless-twin check. OK?
13. Tester assumption: U+2028 and U+0085 inside a trace line are flattened and do not split it. OK?
14. Known limit: a nested message that is NOT a verbatim copy can still put fake frame or cause entries inline. Accept?
15. Changed expectations in the old blind and deep suites (table in `logs/test-1.jsonl`), plus deep runs split into
    chunks of 30 failures. Approve? Ask and I will put the table in a file.
16. Run the non-blind suites against the candidate in a scratch copy?
17. Start a boxed mutant designer (uses Pro quota)?
18. Later: push a throwaway CI branch? `CK_READ_TOKEN` expires about 2026-12-15.

Note: digit-bearing words shown as `‹internal›` come from `redact.py`, which round 3 did not change.

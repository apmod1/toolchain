# H10 round 3: amendments to SPEC.md (SPEC.md unchanged). Replaces the earlier AMENDMENTS.md.
Every item is tagged with its source.
Owner's answer, 2026-12-08, to five questions (items 11, 12, per-failure omitted count, item 13, frame definition):
"1. yes 2. yes 3. no, per failure count is ok 4. yes 5. yes". Asked what 3 meant, the owner chose "Keep per-failure row".
[OWNER] = the owner decided it. [PROPOSED] = coordinator's wording or choice, not yet approved.

## Accepted departures [OWNER 2026-12-08]
1. Indented `Caused by:` lines (for example under `Suppressed:`) are not shown.
2. A cause whose type has no package is ignored.
3. `at ...` lines that are not frame-shaped are not counted.
4. A backtick name containing a tab is withheld.
5. A word that starts with a digit gives no allowed name.
6. Compile reports are not flattened (accidental-leakage threat model).

### Clarifications on 1 to 6
- [OWNER 2026-12-08] Frame shape for departure 3: trimmed, the line starts with `at ` and ends in `(...:<number>)`, `(Name.kt)`,
  `(Name.java)`, `(Native Method)`, `(Unknown Source)` or `(<generated>)`.
- The owner ruled on tabs only (departure 4). Tests assert nothing either way about backtick names with other control characters.

## Forged lines
7. [OWNER 2026-12-08] Forged-looking frame or cause lines are NOT out of scope.
8. [OWNER 2026-12-08] M22 needs to be fixed.

## Report format (changes SPEC 15 second sentence and SPEC 20)
9. [OWNER 2026-12-08] Each failure prints a fixed number of rows for frames, causes and omitted-frame count.
   Forged text may still show inside a row.
10. [OWNER 2026-12-08] SPEC 15 is tested as line count only (str.splitlines(), against the same run with harmless text),
    plus a check that genuine visible frames still print.
11. [OWNER 2026-12-08] Exact rows [TEXT], always all three after each FAIL line, 6 leading spaces:
      FAIL <class> > <test>: <message>        (2 leading spaces, unchanged)
          at: <File.kt:N>, <File.kt:N>        (`at: -` when none)
          causes: <text> | <text>             (`causes: -` when none; at most 3, each at most 300 chars)
          omitted frames: <N>                 (this failure only; 0 is printed)
    At most 10 frames are listed, then ` (+N more)`. The old per-run "stack frame(s) ... omitted" notice is removed.
12. [OWNER 2026-12-08] The 120-line cap never splits a failure's four rows.
13. [OWNER 2026-12-08] A copy of the top-level failure message at the start of the trace contributes no frame, cause or omitted
    count. CRLF, CR and LF count as the same line end for this comparison. When the trace does not start with the message,
    nothing is skipped. (Without this, text in the top message can fill the 3 cause slots and push out real causes.)
    Tests of this item check row CONTENT, which goes beyond item 10; the owner approved that.

## Costs of items 11 and 12, accepted [OWNER 2026-12-08]
- At most 30 failures fit under the 120-line cap (today up to 120 when there are no frames or causes).
- At most 10 frames are listed per failure.
- A per-failure omitted count replaces the per-run total: ck-test learns the hidden call depth of each test. New small channel.

## Extra signature: compiler diagnostics (carried over)
The stub can put diagnostic lines into the log: `e: file://<scratch_dir>/<repo-relative .kt path>:<line>:<column> <message>` (`w:` for warnings).
The report shows them for test files as indented `error <path>:<line>:<column> <message>` lines; ck-test messages are redacted like other messages.

## Extra environment variable (carried over)
SEP_BASELINE names a folder with the same programs as they were BEFORE this change (do not read its files). For behaviour the spec calls
unchanged, you may run the same fixture against both and compare the reports after normalising run ids and revision hashes.

## Owner reply during the run (2026-12-08), sent to the coder word for word
14. [OWNER] "Tell the coder I do not want fake cause text from the message. So if it takes a special rule, so be it."
15. [OWNER 2026-12-08] The 160-line total cap is fixed this round: failure blocks never get split or fully crowded out.
16. [OWNER 2026-12-08] The coordinator may send the test writer the ArrayComparisonFailure sentence (shape seen by the
    coordinator: 10 of 287 local failures).
17. [REVIEWER, delegated by the owner 2026-12-08 ("Ask advisor and it takes the shot"); the owner may override] When the text after a nested `Caused by: ` (or after `Caused by: <type>: `) is a verbatim copy of the top-level failure message, in either form the top-copy skip already accepts (the attribute as is, or without its leading `<type>: `), that copy is treated like the top copy: its continuation lines give no frame, no cause and no omitted count. The `Caused by:` line itself stays a cause. Text that is not a verbatim copy is handled as now. Two shapes this must cover: a nested cause that repeats the top message, and a wrapper exception whose message is its cause's `type: message`.

## Owner answers to DECISIONS.md 1-6 (2026-12-08)
Owner, word for word: "Consult advisor,  but I'm inclined to agree with your recommendations. Come back to me if advisor disagrees."
The reviewer disagreed only with item 3 as worded; asked again, the owner chose "First line only".
- 1 keep: item 17 is now [OWNER 2026-12-08, adopting the reviewer's call].
- 2 fix the CR-only nested copy.
- 3 [OWNER] CR, CRLF and LF all end a line; a nested copy's cause entry shows only the copy's first line; text after the copy is handled where it sits.
- 4 keep: copies are skipped when the 3 cause slots are full.
- 5 send the cap-test sentence to the tester.
- 6 yes: the tester's prefix-shape reading is right.

## Owner answers to DECISIONS.md 7-18 (2026-12-08)
Owner, word for word: "7-13. Kept 14. Accept it right now, put it on my to do, 15. Approve but make sure document 16. yes do it. 17-18. Do it once everything is in order"

## Owner answer to APPROVE_NONBLIND.md (2026-12-14)
Owner, word for word: "I approve. Make sure you have noted limitations (if you have not already)"
Approved: A (the non-blind test edits, CHANGED_nonblind.diff) and B (the mutant designer brief, BRIEF_DESIGN.md).

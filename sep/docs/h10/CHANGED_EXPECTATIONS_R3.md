# H10 round 3: changed expectations in existing tests
Approved by the owner 2026-12-08 (DECISIONS item 15: "Approve but make sure document").
The two sections below are the test writer's own reports, copied unchanged (logs/test-1.jsonl, logs/test-2.jsonl).
Its closing notes about who runs the files are from before the files were run.

## Turn 1: new row format (test_h10_deep.py, test_h10_blind.py)
**Changed expectations in existing tests (for you to approve).** The old and new strings below are shortened.

| File | Case | Old | New |
|---|---|---|---|
| `test_h10_deep.py` | `indentation_ok` | `at ` and `Caused by:` lines need 6 spaces | `at: `, `causes: ` and `omitted frames: ` rows need exactly 6 spaces |
| `test_h10_deep.py` | the two twin groups with `positive=` | `"Caused by:"`, `"at Probe.kt:5"` | `"left"`, `"at: Probe.kt:5"` |
| `test_h10_deep.py` | `cause_token` | `"Caused by:"` in the output | a `causes:` row that is not `-` |
| `test_h10_deep.py` | `cause_check` (amendment 1) | counts `Caused by:` lines | counts entries in the `causes:` row, split on ` \| ` |
| `test_h10_deep.py` | `frame_total` | shown `at` lines plus the old "stack frame(s) … omitted" notice | frames in the `at:` row, plus `(+N more)`, plus the `omitted frames:` rows |
| `test_h10_deep.py` | amendment 2 `noise` control | `"      at Probe.kt:5"` | `"      at: Probe.kt:5"` |
| `test_h10_blind.py` | `indented` | `at ` and `Caused by:` need 6 spaces | `at: `, `causes: ` and `omitted frames: ` need 6 spaces |
| `test_h10_blind.py` | control: injection run | an `at` line and a `Caused by:` line exist | an `at:` row and a `causes:` row that are not `-` |
| `test_h10_blind.py` | S13 many failures | `at` and `Caused by:` lines count toward ≤120 | the three new rows count toward ≤120 |
| `test_h10_blind.py` | unreadable results (SPEC 17) | no `FAIL`, `at `, `Caused by:` line | the same, plus the three new row prefixes |
| `test_h10_blind.py` | S20 | `"      at Probe.kt:5"` and a `Caused by:` line | `"      at: Probe.kt:5"` and a `causes:` row that is not `-` |

Nothing was deleted. The `"left"` token replaces `"Caused by:"` because I don't know whether the cause row repeats the `Caused by:` prefix. Neither file is part of the coordinator's single-file run, so these edits only matter if you run them separately.


## Turn 2: runs split for the 30-failure cap (test_h10_deep.py)
**Deep output (184 of 423 passed).** Almost all failures were `30 FAIL lines, wanted N`. That is the accepted 30-failure cost, so my batches of 35 to 76 failures could not pass. I changed `name_batch` and `twin_cases` in `test_h10_deep.py` to split their runs into chunks of at most 30 failures. Every chunk repeats the controls and has its own labelled checks. Add this row to the list of changed expectations. Nothing was deleted, and each probe is still checked.


## Exact line changes
CHANGED_blind.diff and CHANGED_deep.diff in this folder (against ~/ck-h10-tests/).

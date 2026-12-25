# Runbook v6 changelog (2026-12-25)

v6 is v5 (frozen at `~/ck-h12/RUNBOOK_DRAFT.v5.frozen.md`, sha256 `3be022e328f20994a316c15fb472be751c99aa2f97338c90dc33c7918edc1d50`, committed as `098888d`) with ONE kind of correction: line citations into `~/SESSION_HANDOFF_AGENT_BUILDING.md`.

Why: an edit of handoff item 42 (a new "Landing runbook" bullet, 06:19:25 UTC) added one line above the cited lines, after v5 was written (06:18:31) and before it was committed (06:21:23). The independent check of the applied document updates (record: `sep/docs/h12/advisor/FACTCHECK_APPLIED_DOC_UPDATES_2026-12-25.md`) found the citations one line early; the coordinator found a fifth (`595`) that the check did not list.

| v5 line | v5 text | v6 text | what the cited line holds now |
|---|---|---|---|
| 13 | handoff lines 694 to 701 | 695 to 702 | section 17 header (695) to item 6 (702) |
| 250 | handoff line 638 | 639 | the probe3 run, 517 run, 6 hygiene failures |
| 930 | handoff line 638 | 639 | same, in the step table |
| 958 | lines 694 to 701, 213 | 695 to 702, 213 | section 17; line 213 unchanged |
| 996 (D-16) | handoff line 613 | 614 | the ckedit rollback text ("never `git checkout`") |
| 1014 (12 (g)) | handoff line 595 | 596 | "Row 12 leave as is" (item 37, first bullet) |

Also changed: the title and the first bullet of section 0 (version 6), a new paragraph "What changed in v6" in section 0 (it adds one line to the file), and a sentence that handoff line citations must be re-checked with `sed -n <line>p` because they move whenever the handoff is edited above them.

Citations NOT changed because they are above the edited line and were checked: handoff lines 209, 213, 226 to 245, 440.

Verification (by the coordinator, not independent): a script read the handoff and confirmed that each of the 13 cited lines (695, 698, 699, 701, 702, 639, 614, 596, 209, 213, 226, 245, 440) holds the text the runbook attributes to it (0 problems); the diff v5 to v6 changes 10 lines; nothing else in the runbook was touched. v4, v5 and v6 have had NO independent verification (only v1, v2, v3 had).

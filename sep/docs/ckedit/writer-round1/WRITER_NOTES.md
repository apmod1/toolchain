# test_ck_edit_fixes.py: notes

Run: `SEP_UNDER_TEST=<sep folder> python3 -I test_ck_edit_fixes.py` (30 cases, Linux/POSIX only).
Written from SHEET.md and the reference suite alone. It has not been run against the real program.

## Coverage per statement
| Statement | Cases | What is checked |
|---|---|---|
| E2a | 3 refusals, 2 controls | Exact refusal text, old bytes, size and mode. Limit = file size (result 1 over, and much larger), and limit between file size and result (part of the growth can be stored before the failure). Controls: the same edits with no limit succeed. |
| E2b | 2 | Ping answered on the same process; a following same-size edit also works. |
| E2c | 2 | Whole content replaced by "" leaves an existing empty file, with and without a limit. |
| E2d | 8 | Grow, shrink, same size: exact bytes and mode (0640, one 0755); shrink and same size with limit = file size; growth with result exactly at the limit (+1 and +5000). |
| E3a | 2 | One allowed and one denied edit, then no `__pycache__/role_hook*.pyc`. Control: a plain import of a copy does write one. |
| E3b | 4 | Plant effective for a plain `-I` import; denied paths (ck-code build file, ck-test hidden test) still refused and unchanged; allowed edit still works with the plant present. |
| E4 | 7 | Each of the four inputs in a fresh process followed by its own ping (fresh id), all four in order in one process each followed by its own ping, a lone-ping control, and one extra (non-UTF-8 bytes inside a JSON-shaped line, beyond the sheet). |

## Not testable or not tested black-box
- The items under "Not to be tested" in the sheet.
- E2: only the EFBIG way of failing to store is exercised, as the sheet prescribes (no disk-full or I/O errors).
- E3: "loaded from source" is observed only through its effects: no pyc written, planted pyc not executed. Only the timestamp-header pyc is planted (what the sheet describes), not hash-based pycs.
- "All its expectations stay valid" (the reference suite) is not re-implemented. Note that the reference suite does `import role_hook` in-process from its own folder, so running it inside the folder under test can create a pyc there.

## Ambiguities in SHEET.md and choices made
- SHEET.md says it is a DRAFT not yet approved by the owner.
- E2 asks for a limit "smaller than the result", which cannot hold for E2c (empty result). E2c is run both with limit = file size and with none.
- E2d does not say whether ordinary edits run under a limit; both are covered.
- "Left exactly as it was" is read as bytes, size and mode. Inode, timestamps and stray temporary files beside the target are not checked, since the sheet says nothing about them.
- E4 does not say what the reply to a bad input should be, so it is not checked. All lines are sent on one stdin and then closed, as the reference suite does; a server that loses already-buffered input after a bad line would fail.
- E3b does not name the permission function. The plant wraps `check_path` (the name and `[0]` = allowed shape come from the reference suite). It also writes a marker file (path built into the planted code) whenever the planted module is executed, so loading it is caught even if the server calls another function.
- `E3b_control_allowed_edit_works_with_plant_present` goes beyond the sheet, which only says denied paths stay refused. It is there because every refusal case needs a control. A server that refused everything on finding a stray pyc would fail it.

## Assumptions
- `roles.json` mentions `$HOME/agent-ws` literally, as the reference's rewrite expects; otherwise cases fail with a "fixture:" message.
- The server is run with the same interpreter as the test (pyc magic number and cache tag come from it).
- "File too large" is Linux's text for EFBIG.
- `RLIMIT_FSIZE` also caps the server's own log writes. Limits are 40000 bytes or more and the limited requests carry at most about 5 KB of arguments (E2c uses a 300-byte file for this reason).
- The server answers and exits on end of input within 20 s.

## Update after the approved sheet (C1 to C7)
- C1: refusal compared by string equality to `result.content[0].text` with `isError` true (a missing `isError` counts as not refused). Already so; unchanged.
- C2: the E2a cases now assert complete bytes and size only; the mode assertion was removed from them. Mode is asserted in E2d only (now via `stat.S_IMODE`). No inode, timestamp or ownership checks.
- C3: soft and hard `RLIMIT_FSIZE` both set, fresh process per scenario, explicit non-default modes (0640, 0755), complete-bytes compare. Already so; only `S_IMODE` was new.
- C4: E2b ping uses a fresh id on the same process; all output lines are collected and the ping's is looked up by id (a result is required). Unchanged.
- C5: E3a already does an allowed and a denied edit first. Unchanged.
- C6: the control already inserts the copy's folder into `sys.path`, uses the same interpreter and tag, and must succeed first. It calls `role_hook.check_path` on paths the roles deny; the sheet does not name the function the server calls (assumption taken from the reference suite).
- C7: every line gets a terminator; each bad input is followed by its own ping with a fresh id (100+); replies matched by id; four inputs in fresh processes and all four in order in one process. The earlier all-in-one case with the extra fifth input was replaced.
- Beyond the sheet, kept: `E3b_control_allowed_edit_works_with_plant_present` and `E4_extra_ping_after_non_utf8_inside_json_shaped_line`.

# ckedit fixes: test sheet

*Location note (2026-12-18, added when the sheet was moved into the repository; no requirement text changed): this file is `sep/docs/CKEDIT_SHEET.md`; the amendment named below is `sep/docs/CKEDIT_SHEET_AMENDMENT1.md`; the spec and record is `sep/docs/CKEDIT_FIXES_SPEC.md`; the suite is `sep/test_ck_edit_fixes.py`; the evidence archive is `sep/docs/ckedit/`. The work-folder paths named in the text (`~/ckedit-tests-2026-12-17/`, `~/H12_O2_PLAN.md`) are where these lived before.*

**Status.** Written by the coordinator. The owner approved it on 2026-12-18 on condition that seven clarifications (below, marked C1 to C7) were made; they are made. The writer's extra case `E3b_control_allowed_edit_works_with_plant_present` stays (owner, 2026-12-18, on the condition that its implementation is advisor-reviewed; the advisor reviewed it on 2026-12-18: sound, unchanged). The sheet itself does not require it. The writer's extra case `E4_extra_ping_after_non_utf8_inside_json_shaped_line` also stays (owner, 2026-12-18, "go with the plan": read as covered by the K6 test's invalid-UTF-8 input). The sheet itself does not require it. **Amendment 1 (`SHEET_AMENDMENT1.md`, approved 2026-12-18) ADDS statements E5 to E8; E2 to E4 below are unchanged and stay in force.** (Status text updated 2026-12-18; no requirement text was changed.)

## The program
`ck_edit_server.py` is a small MCP server over stdio (one JSON-RPC message per line) with one tool, `edit`
(arguments `file_path`, `old_string`, `new_string`). It is started as `python3 -I ck_edit_server.py <role>`, sits in one folder
with `role_hook.py` and `roles.json`, and reads its roles from the file named by the env var `SEP_ROLES`. The style reference
shows how to set up roles, workspaces and calls, and the messages that exist today. All its expectations stay valid.

**Every case runs on a COPY.** Copy `ck_edit_server.py`, `role_hook.py` and `roles.json` from the folder under test into a fresh
temporary folder (no `__pycache__`) and run, plant and check only there. Never write anything into the folder under test.

## Statements (behaviour required AFTER the fixes)

**E2. If the result cannot be stored, the file is left as it was.** Make storing fail from outside: start the server
with `resource.RLIMIT_FSIZE` set (through `preexec_fn`) to a limit at least as large as the file and smaller than the result.
(Python ignores SIGXFSZ, so the server sees `OSError` EFBIG.)
- **Harness (C3).** In `preexec_fn` set BOTH the soft and the hard `RLIMIT_FSIZE` to the chosen byte limit. Use a fresh server
  process for every scenario that needs a different limit, in particular for the exact-limit success case. For ordinary edits:
  set a known non-default mode on the file explicitly; compare the complete file bytes (`read_bytes()`) against the complete
  expected value; compare permissions with `stat.S_IMODE`, not the whole `st_mode`.
- E2a. A growing edit whose result exceeds the limit is refused, and the file has its old bytes and old size. The refusal is
  observed in the tool reply to that request: `result.isError` is true and `result.content[0].text` equals exactly
  `ckedit: cannot edit: File too large` (string equality; no trimming, no extra text; not stderr, not the whole JSON line) (C1).
  Choose the file so that the replaced string is near its start.
- "As it was" means the bytes and the size (E2a) and the permission bits (E2d). Inode, timestamps, ownership and other metadata
  are NOT required to be unchanged (C2).
- E2b. After E2a, a `ping` request with a fresh id, sent to the same server process, is answered: keep reading output lines
  until the line with that id arrives, and require it to have a `result` (C4).
- E2c. An edit whose result is EMPTY succeeds and leaves an empty file.
- E2d. Ordinary growing, shrinking and same-size edits give exactly the expected bytes, with no trailing bytes and no
  NUL-byte padding, and keep the file mode. A growing edit whose result is exactly the limit succeeds (C3).

**E3. The permission module is loaded from source, never from a cached `.pyc`.**
- E3a. Running the server creates no `__pycache__/role_hook*.pyc` next to it. The permission code must have been exercised
  first: perform at least one allowed edit and one denied edit on that server, then assert the absence (starting and stopping
  the server is not enough) (C5).
- E3b. A planted `__pycache__/role_hook.<tag>.pyc` that python would accept as current for the real `role_hook.py` (header
  matching the source's mtime and size), and whose permission check allows everything, is NOT used: a path the roles file denies
  is still refused and unchanged. The planted file uses the actual cache tag of the interpreter that runs the test.
  Prove the plant is effective with a control, and require the control to succeed before the server result is meaningful (C6):
  a `python3 -I` program, run with the same interpreter, that first inserts the copy's folder into `sys.path` (isolated mode
  does not add it), then imports `role_hook`, then calls the same permission-check function the server calls on a path the
  copy's roles file denies, and shows the planted module permits it.

**E4. Bad input does not stop the server.** After each of these, a following `ping` on the same process is still answered:
an `initialize` whose `params` is a non-empty list such as `[1]`; a `tools/call` whose `params` is such a list; a line that is
not valid UTF-8 (send bytes, for example `b"\xff\n"`); a line that is not JSON (for example `b"not json\n"`). Every input line
ends with a line terminator and every request has a fresh id (C7).
- Run each of the four inputs in its own fresh server process, AND all four in order in ONE process (the stronger recovery
  test), each followed by its own `ping`.
- A bad input may legitimately produce an error reply before the ping reply. Do not assume the next output line is the ping's:
  keep reading until the line with the ping's id arrives, and require a `result` (C7).

## Not to be tested
A file that changes while the server is reading it, path re-check races and the order of `open` against the file-type check
(review items). The Python path in the agent files. No mutation tests in this job. [Note added 2026-12-18, not a requirement: the mutation check of the fixes is a separate script, `mutate_ck_edit_fixes.py`, run with both suites; the file-changes-while-reading item and the restore scope are now one review item, K1 in `~/H12_O2_PLAN.md` section 5 (residual read-modify-write race and rollback); the path re-check race is K3.]

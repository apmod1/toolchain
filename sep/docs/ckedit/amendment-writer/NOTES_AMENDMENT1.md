# Notes on the AMENDMENT1 extension of test_ck_edit_fixes.py

Existing cases: 30, unchanged (diff against the original shows only added lines). New cases: 30. Total: 60. Written from SHEET.md, AMENDMENT1.md and the two test files only; the program was not run or read.
Only shared helpers added: none changed. New helpers (`quiet_logs`, `pattern`, `forced`, `e5_*`, `e6_args`, `e7a`, `e7b`, `Session`, `e8b`, `e8c` and others) all sit in a block before the runner.

## Per statement

**E5a** (2 cases): `E5a_same_size_edit_crossing_limit_refused_file_unchanged`; control `E5a_control_same_edit_succeeds_with_limit_100`.
- File: 100 printable-ASCII bytes from a fixed linear-congruential sequence (no 10-byte window repeats; asserted at run time). Limit 50 (soft and hard), fresh process.
- Offsets used: replaced text = bytes 45..54 (10 bytes), replaced by 10 bytes that differ at every one of those offsets. The result differs from the original at offsets 50..54. The case checks the forcing rule itself before running (a fixture failure otherwise).
- Checks: `isError` true, text exactly `ckedit: cannot edit: File too large`, complete bytes, size 100, mode 0o640 unchanged.
- Control: same file, same edit, limit 100 (soft and hard): must succeed with exactly the expected bytes.

**E5b** (2 cases): `E5b_shrinking_edit_shifting_tail_refused_file_unchanged`; control `E5b_control_same_edit_succeeds_with_limit_100`.
- Replaced text = offsets 45..64 (20 bytes) replaced by the 10 bytes `SHRUNK-10!` (result 90 bytes). The tail is the non-repeating pattern, so shifting it by 10 changes bytes at offsets 50 and beyond (35 of the offsets 55..89 differ; checked by the forcing rule at run time). Same refusal checks as E5a (size must stay 100).

**E5c** (1 case): `E5c_ping_answered_and_mode_kept_after_same_size_refusal`: the E5a edit, then `ping` id 2 on the same process; requires the E5a refusal first, the ping `result`, bytes and mode 0o640 unchanged.

**E6** (3 cases): lone surrogate sent as the JSON escape `\ud800` (json.dumps writes it escaped) once as `old_string` (new `gamma`), once as `new_string` (old `alpha`, which is in the file); exact text `ckedit: strings must be encodable as UTF-8`; bytes and mode unchanged. Control: ordinary strings on the same fixture succeed.

**E7a** (3 cases): `initialize` with params `[1]` and `tools/call` with params `"x"`, each with an id: requires `error.code == -32602` and no `result`; then a ping with a fresh id must have a `result`. Control: valid `initialize`, valid edit and ping all get results.

**E7b** (6 cases): `"2024-11-05"` echoed (this is also the control, it proves the default is not hardwired); `5`, `["a"]`, `true`, `null` and an absent field (params `{}`) each give the string `"2025-06-18"` (type checked as str). The empty string is not tested.

**E7c** (2 cases): the bytes `{"jsonrpc":"2.0","id":9,"method":"ping","params":{"x":"\xff"}}` (built as bytes, one bad byte, asserted) then ping 10: id 10 must have a `result`, and no output line may have id 9. Null-id lines are allowed (they are stored under key None and ignored). Control: the same line with `"y"` instead of the bad byte IS answered as 9.

**E8a** (1 case): a symlink (absolute target) to a regular file, both inside the ck-code write root. In one process: control edit of a plain file in the root, then edit through the link. Requires success, the link still a symlink with the same `readlink`, the target still a regular non-link file with the new bytes.
**E8a2** (1 case): link in the root to a readable file outside the root (in the fixture's temp folder). In one process: the control plain edit succeeds, then the edit through the link is refused (`isError`, text begins `ckedit: denied:`), the target's bytes and mode unchanged, the link untouched (still a symlink, same target).

**E8b** (2 cases): a long-lived process driven request by request (`Session`, select-based reads with a timeout). Edit 1 succeeds; the fixture's roles file is then replaced (written beside it, renamed over it) with `write_roots` of ck-code set to a different folder; edit 2 on the same path must be refused with text beginning `ckedit: denied:` and bytes unchanged. Control: same flow but the roles file is rewritten with identical content; edit 2 must succeed.

**E8c** (7 cases): `new_string` as `5`, `null`, `["x"]`, and `old_string` as `5`, `null`, `["x"]` (the other argument an ordinary string), each in its own process: text exactly `ckedit: old_string and new_string must be strings`, bytes and mode unchanged. One control: ordinary strings succeed.

## Not testable black-box, or limited
- E5 forcing: the test only proves that a correct program cannot store the result at all; it cannot tell whether the program wrote the whole file or a range. For that reason the control is not "a low-offset edit under limit 50" (a correct whole-file writer would fail it); it is the same edit with limit 100.
- E5 uses `/dev/null` for the server's own `log` and `flag_log` in the fixture's private roles file (`quiet_logs`), because with a limit of 50 bytes the server's own log writes to a regular file could fail and be mistaken for an edit failure. Assumption: the server accepts `/dev/null` as a log path. If it does not, the E5 controls fail (they would show that, not hide it).
- E7c: "read until id 10 arrives" is done by reading the whole output of a process that is run to the end of its input (`subprocess.run`, same as existing cases). A server that never exits at EOF would hit the timeout. Not testable: whether the server decodes with replacement or drops the line (the sheet allows both).
- E8b relies on the server re-reading the roles file for the second call; that is the behaviour under test. The way to make the path "not writable" is my choice (`write_roots` replaced by an unrelated folder); the sheet says only that the path is outside the new write roots.

## Ambiguities and assumptions
- E8a/E8a2: "inside the write root" is taken to be the ck-code root `agent-ws/ck-code/app/src/main/java` used by the existing cases. Links use absolute targets; relative targets are not tested.
- E8a: the sheet says "the target's bytes change as expected"; I also require the target to stay a regular file and the link to be intact, which the sheet states. File mode of the target is not checked in E8a (the sheet does not require it).
- E6: for the `old_string` case the file does not contain the surrogate, so the refusal text for a non-matching `old_string` and the UTF-8 refusal could in principle compete; the amendment names the UTF-8 text, so that is what is expected.
- E7a: the amendment gives an error code only; the `message` text is not compared. The reply must have no `result` key.
- E7b: "returns the string" is checked as an exact `str` (so `true` or `5` echoed back would fail).
- SHEET.md E3a uses `__pycache__` under the program copy; the new cases do not touch that rule, but the `Session` process (E8b) also runs with `python3 -I` and from the copy, so any pyc it creates in the copy would be visible only to that case, which does not check for it.
- No contradiction between AMENDMENT1.md and SHEET.md found. SHEET.md says all harness rules C1 to C7 apply; C6/C7 reading rules were followed (reply matched by id, not by position).

# ckedit fixes: test sheet, AMENDMENT 1

**Status.** This file ADDS statements E5 to E8 to `SHEET.md`; `SHEET.md` and its statements E2 to E4 stay in force. All harness rules of `SHEET.md` (C1 to C7: exact reply texts compared as whole strings, reading output until the id of the request arrives, fresh ids, a COPY per case, complete file bytes compared, both soft and hard `RLIMIT_FSIZE`) apply here too.

E5 follows from the head statement of E2 ("If the result cannot be stored, the file is left as it was"), which has no exception for results that are not longer than the file. E6 to E8 state behaviour the program has today; the sheet did not require it before.

## Statements (added)

**E5. A write that fails part-way leaves the file as it was, also when the result is not longer than the file.** (Extends E2.)
- Harness: as E2 (C3), but the limit is SMALLER than the file. File of 100 bytes, `RLIMIT_FSIZE` 50 (soft and hard), a fresh server process per case.
- **Forcing rule for every E5 case.** `RLIMIT_FSIZE` only blocks a write at an offset at or beyond the limit. So choose the file and the edit so that the RESULT DIFFERS from the original at some byte offset at or beyond the limit; then no correct program can store the result, whatever way it writes (whole file or only the changed range).
- E5a. Same-size edit: the replaced string spans offsets 45 to 54 (it crosses the limit offset 50) and the replacement has the same length but different bytes. Expected: `result.isError` true, `result.content[0].text` equals exactly `ckedit: cannot edit: File too large`, and the complete file bytes and size equal the original.
- E5b. Shrinking edit under the same limit: the content after the replaced text is non-repeating (for example a counter pattern, so that every byte differs from its neighbours), the replaced text spans offsets 45 to 64 and is replaced by text 10 bytes shorter (result 90 bytes), so that shifting the tail changes bytes at offsets 50 and beyond. Expected: the same refusal text; the complete file bytes and size equal the original.
- E5c. After E5a, a `ping` with a fresh id on the same process is answered with a `result`; the file mode is unchanged.

**E6. A string that cannot be encoded as UTF-8 is refused and the file is untouched.**
- Send the JSON escape `\ud800` (a lone surrogate) once as `old_string` and once as `new_string` (the other argument an ordinary string, the file containing the ordinary `old_string`). Expected each time: `isError` true, text equals exactly `ckedit: strings must be encodable as UTF-8`, complete file bytes unchanged.

**E7. Protocol details of bad or unusual messages.**
- E7a. `initialize` with `params` equal to the list `[1]`, and `tools/call` with `params` equal to the string `"x"`, each WITH an id: the reply for that id has an `error` whose `code` is -32602 (and no `result`). A later `ping` is answered (as E4).
- E7b. `initialize` with `protocolVersion` the string `"2024-11-05"` returns `result.protocolVersion` equal to `"2024-11-05"`. With `protocolVersion` equal to `5`, to `["a"]`, to `true`, to `null`, and with the field absent, it returns the string `"2025-06-18"`. Do not test the empty string.
- E7c. A line that is not valid UTF-8 but whose bytes, with the offending byte replaced by U+FFFD, would be a valid `ping` request with id 9 (for example `{"jsonrpc":"2.0","id":9,"method":"ping","params":{"x":"\xff"}}` as bytes) is NOT ANSWERED AS REQUEST 9: send it, then a `ping` with id 10; read until id 10 arrives; require that no output line with id 9 appeared and that the id 10 line has a `result`. A reply with a null id (for example a standard parse error) is allowed, as in E4 and C7.

**E8. Three behaviours of the edit tool.**
- E8a. `file_path` names a symbolic link, inside the role's write root, to a regular file inside the write root. The edit succeeds on the TARGET: the target's bytes change as expected, and the link is still a symbolic link to the same target. **E8a2:** `file_path` names a symbolic link inside the write root whose target is a regular file OUTSIDE the write root (but readable by the test). The edit is refused (`isError` true, text begins `ckedit: denied:`) and the target's complete bytes are unchanged, and the link is untouched.
- E8b. One server process, one role. An allowed edit succeeds. The `roles.json` the process reads is then rewritten so that the same path is no longer writable for the role (the path is outside the new write roots). A second edit on the same process is refused (`isError` true, text begins `ckedit: denied:`) and the file bytes are unchanged.
- E8c. `new_string` given as the number `5`, as `null` and as the list `["x"]` (and `old_string` given the same way in a separate request): `isError` true, text equals exactly `ckedit: old_string and new_string must be strings`, file bytes unchanged.

## Not to be tested
As in `SHEET.md`.

# Survivor report: 14 surviving mutants of ck_edit_server.py

All runs: python3 -I, copies of ck_edit_server.py and role_hook.py in a temp folder, own roles.json (role "r", tools ["mcp__ckedit__edit"], write_roots [<tmp>/ws]) via SEP_ROLES, stdio exchange with a 20 s timeout. Each mutant copy was made by replacing "old" with "new" (count was 1 for all 14). "Rules on" says whether a witness rests on STATEMENTS.md or on code I can see.

## Table

| id | verdict | reason |
|----|---------|--------|
| M01 | WITNESS (growth race + RLIMIT_AS, probabilistic) | the later len(data) > MAX check hides the unbounded read in the reply; only memory use differs, visible as MemoryError |
| M03 | UNCLEAR (equal under every limit I could run) | the restore after the partial write hides the missing reservation; differs only on a full or fallocate-less filesystem, which I could not create |
| M06 | WITNESS (RLIMIT_FSIZE) | failed partial write leaves the new bytes in the file |
| M07 | WITNESS (RLIMIT_FSIZE) | restore rewrites the new bytes; same observable as M06 |
| M08 | WITNESS (RLIMIT_FSIZE) | failure swallowed: reply "edited ..." instead of "cannot edit: File too large" |
| M12 | EQUIVALENT | O_RDWR on a fifo does not block on Linux; O_NONBLOCK does nothing for regular files |
| M16 | WITNESS (symlink as file_path) | raw path + O_NOFOLLOW gives ELOOP; original resolves and edits the target |
| M17 | WITNESS (roles.json changed mid-process) | mutant keeps the first role definition |
| M19 | WITNESS (new_string 5, null, list) | AttributeError reported as internal error instead of the type message |
| M20 | WITNESS (lone surrogate) | "internal error: UnicodeEncodeError" instead of the UTF-8 message |
| M23 | WITNESS (non-object params) | no -32602; ping gets {}, initialize gets silence |
| M24 | WITNESS (protocolVersion 5, a list, true, "") | mutant echoes a non-string and drops an empty string |
| M25 | WITNESS (0xff inside a JSON string) | mutant answers the line the original skips |
| M26 | EQUIVALENT for K5 as worded (role_hook pyc); differs only in stdlib .pyc writing | role_hook is never imported; the flag only changes stdlib pyc writing |

Counts: WITNESS 11 (M01, M06, M07, M08, M16, M17, M19, M20, M23, M24, M25; all run: yes), EQUIVALENT 2 (M12; M26 for K5, with the stdlib-pyc caveat below), UNCLEAR 1 (M03).

## M01 read unbounded (K1)

Verdict: WITNESS, probabilistic, needs a growth race.

The mutant reads the whole file, but line 88 (`len(data) > MAX_BYTES` -> "file changed during the edit") is unchanged, so a grown file is still refused with the same text. The reply cannot tell them apart; only the amount read differs. An earlier run without a memory limit (toggler writing at offset 2,000,000) gave the same reply counts for both versions, which confirms that.

Setup: file ws/big of 2,000,000 bytes of "x". A second process loops forever: pwrite one byte at offset 400,000,000 (file becomes a 400 MB sparse file), then ftruncate back to 2,000,000. Server started with RLIMIT_AS = 300 MiB. Stdio: 300 times, one at a time, `tools/call edit {file_path: ws/big, old_string "NOPE", new_string "z"}`. The file is never edited (old_string absent).
Original, counts over 300 calls: "file changed during the edit" 64, "old_string not found" 184, "file too large" 52, MemoryError 0.
Mutant: "internal error: MemoryError" 32, "file changed during the edit" 46, "old_string not found" 172, "file too large" 50.
Why: when fstat sees 2,000,000 and the read sees the 400 MB file, the original reads 2,000,001 bytes; the mutant tries to allocate 400 MB. Run: yes. Rules on: code only (the comment on line 87 says the size may have grown). The race is probabilistic, so another run could show a different count; without a memory limit the replies are identical.

## M03 no reservation for a longer result (K2)

Verdict: UNCLEAR (no witness found; equal under everything I could run).

Under RLIMIT_FSIZE the original fails at posix_fallocate (EFBIG) before any write. The mutant writes up to the limit, hits EFBIG, then the restore writes the original bytes back and ftruncates to len(data). Both end with the same bytes, same size, same reply "cannot edit: File too large". Runs (run: yes, ORIG and M03 equal):
- file 40 bytes ("AAAAAAAAAA" + 30 "b"), limit 50, replace the A run with 30 "Z": both reply "cannot edit: File too large", file unchanged, size 40.
- file 100 bytes, limit 50, result 120 bytes: both identical, file unchanged, size 100.
The restore only rewrites blocks that already exist, so under RLIMIT_FSIZE it cannot fail. What is missing: (a) a full filesystem (ENOSPC) with a sparse input file, where restoring the zero-filled holes may need new blocks and fail, leaving new bytes in the file; (b) a filesystem without fallocate support (the original would refuse every longer edit with "Operation not supported", the mutant would succeed). `unshare -rm` is not permitted here, so I could not make a small tmpfs. Those two are arguments only, run: no. Rules on: K2 text (reserve first) plus the code.

## M06 no restore of bytes (K2)

Verdict: WITNESS. Run: yes.
Setup: ws/f.txt = "AAAAAAAAAA" + 90 "b" (100 bytes). RLIMIT_FSIZE = 50 (Python ignores SIGXFSZ, so pwrite gets EFBIG). Stdio: `tools/call edit file_path=ws/f.txt old_string="AAAAAAAAAA" new_string="ZZZZZZZZZZ"`.
Original: "ckedit: cannot edit: File too large"; file starts "AAAAAAAAAAbbbb...", size 100.
Mutant: same reply; file starts "ZZZZZZZZZZbbbb...", size 100 (the first 50 bytes of the result were written, the restore was skipped).
Same-length result, so no fallocate; put writes 50 bytes and fails at offset 50. Rules on: K2 text and the store() docstring ("the original bytes and size back").

## M07 restore writes the result (K2)

Verdict: WITNESS, same experiment as M06. Run: yes. Mutant: reply "cannot edit: File too large", file starts "ZZZZZZZZZZ", size 100; original: starts "AAAAAAAAAA". This setup separates both M06 and M07 from the original but not from each other. Rules on: K2 plus code.

## M08 failure swallowed (K2)

Verdict: WITNESS. Run: yes. Same setup as M06.
Original: "ckedit: cannot edit: File too large", isError true.
Mutant: "ckedit: edited <path>", isError false, file bytes equal the original (the restore ran, store returned, and f.truncate() to 100 bytes did not fail).
Note: with a longer result (file 40, limit 50, result 60) the mutant still says "cannot edit: File too large", because the later f.truncate() to 60 bytes fails with EFBIG. The witness needs a same-length or shorter result. Rules on: K2 text (refusal with the `cannot edit` text) plus code.

## M12 open not non-blocking (general)

Verdict: EQUIVALENT (on Linux, for what an unprivileged user can create).
Code path: line 79 opens with O_RDWR. On Linux, open(2) of a fifo with O_RDWR returns at once with or without O_NONBLOCK, and the fifo is then refused at line 81 (S_ISREG false). Run: yes: a fifo at ws/fifo gives "ckedit: not a plain file with a single link" immediately for both versions. O_NONBLOCK has no effect on regular files. A socket gives ENXIO and a directory EISDIR with or without the flag. Block or character devices need root to create, so I could not test them (a tty with modem lines is where the flag could matter). The comment on line 80 mentions fifos, but for fifos the thing that prevents blocking is O_RDWR.

## M16 open raw path not resolved (general)

Verdict: WITNESS. Run: yes. Rules on: code (check_path resolves with rp(), so a symlink inside the root passes; line 79 opens rp(path)).
Setup: ws/real.txt = "hello world\n"; ws/link.txt is a symlink to it. Stdio: `edit file_path=<ws>/link.txt old="hello" new="HELLO"`.
Original: "ckedit: edited <ws>/link.txt", real.txt becomes "HELLO world\n".
Mutant: "ckedit: cannot edit: Too many levels of symbolic links" (O_NOFOLLOW on the link), file unchanged.
A symlink in a directory component (ws/ld -> ws/d, edit ws/ld/f) is edited by both versions, so that is not a witness. A path with ".." is refused earlier by check_path.

## M17 role cached across calls (general)

Verdict: WITNESS. Run: yes. Rules on: the code comment on line 65 ("per call: the owner's modify list may change") and role_hook.load() reading the file on every call; nothing in STATEMENTS.md.
Setup: one server process; ws/f = "aaa bbb". Call 1: edit "aaa" -> "ccc". Then rewrite roles.json so write_roots is [<tmp>/other]. Call 2: edit "bbb" -> "ddd" on the same path.
Original: call 1 "edited"; call 2 "ckedit: denied: path outside the role's write roots: ...", file "ccc bbb".
Mutant: call 2 "edited", file "ccc ddd".
Note: the mutant still calls role_hook.load() every time (setdefault evaluates its argument), so a roles.json that becomes invalid still fails in the mutant; only a valid changed role is ignored.

## M19 new_string type not checked (general)

Verdict: WITNESS. Run: yes. Rules on: code.
Setup: ws/f = "aaa". Stdio: edit with old_string "aaa" and new_string 5; then null; then ["x"].
Original: each reply "ckedit: old_string and new_string must be strings", file unchanged.
Mutant: each reply "ckedit: internal error: AttributeError" (new.encode on a non-str), file unchanged.
The mutant still refuses, with a different text. The path check runs first in both.

## M20 surrogate error not caught (K7)

Verdict: WITNESS. Run: yes. Rules on: K7 text and code.
Setup: ws/f = "aaa". Stdio (JSON with the \ud800 escape): edit old_string "\ud800" new "b"; and edit old "aaa" new "\udfff".
Original: both "ckedit: strings must be encodable as UTF-8", file untouched.
Mutant: both "ckedit: internal error: UnicodeEncodeError", file untouched (the file is not opened before the encode in either version).

## M23 params type not checked (K6)

Verdict: WITNESS. Run: yes. Rules on: K6 text and code.
Correction to my own "observable" note: a ping with params [1] does not give silence in the mutant. ping and tools/list never touch params, so the mutant answers them normally (an error becomes {}).
Stdio: `{"id":7,"method":"initialize","params":[1]}`, `{"id":8,"method":"ping","params":[1]}`, `{"id":9,"method":"tools/call","params":"x"}`, `{"id":10,"method":"ping"}`.
Original: ids 7, 8, 9 each get error -32602 "params must be an object"; id 10 gets {}.
Mutant: id 7 no reply (params.get raises, caught in main); id 8 gets result {}; id 9 gets a result with "internal error: AttributeError"; id 10 gets {}.

## M24 protocolVersion echoes any truthy (K6)

Verdict: WITNESS. Run: yes. Rules on: K6 text and code.
Stdio: initialize with protocolVersion 5, ["a"], true, "", null, "2024-11-05" (ids 1..6).
Original: "2025-06-18", "2025-06-18", "2025-06-18", "" (an empty string is a string, so it is echoed), "2025-06-18", "2024-11-05".
Mutant: 5, ["a"], true, "2025-06-18" (the empty string is replaced), "2025-06-18", "2024-11-05".

## M25 invalid UTF-8 decoded leniently (K6)

Verdict: WITNESS. Run: yes. Rules on: K6 text and the comment on line 132.
Stdio bytes: `{"jsonrpc":"2.0","id":9,"method":"ping","params":{"x":"\xff"}}\n` (raw 0xff byte), then `{"jsonrpc":"2.0","id":10,"method":"ping"}\n`.
Original: only id 10 gets a reply.
Mutant: ids 9 and 10 both get {} (0xff becomes U+FFFD).

## M26 bytecode writing left on (K5)

Verdict: EQUIVALENT for K5 as worded (no role_hook .pyc read or written); a difference exists only for stdlib .pyc files.
Code path: load_hook() uses exec(compile(src)), so role_hook never goes through the import system and no role_hook .pyc can be produced or read, whatever sys.dont_write_bytecode says. Run: yes, with `-X pycache_prefix=<tmp>/pc` (the -I flag makes Python ignore PYTHONPYCACHEPREFIX), one ping:
Original: 8 .pyc files in the prefix, all from startup modules (encodings, sitecustomize, types, apport_python_hook).
Mutant: 26 .pyc files, adding stdlib modules imported after line 8 (json and its submodules, re internals, shlex, datetime, enum, functools, ...). Neither run wrote a role_hook or ck_edit_server .pyc, and no __pycache__ appeared next to the script.
So the mutant can be told apart only by watching where stdlib .pyc files get written (the cache folder). Whether that counts for K5 is the coordinator's call; K5 as worded concerns role_hook only.

## Other things that look wrong or fragile in the program

1. Time-of-check/time-of-use on the path: check_path resolves the path once, and line 79 resolves it again with rp(path). If a symlink in a directory component is swapped between the two, the file opened could lie outside the checked root. O_NOFOLLOW protects only the last component. Not tested (needs a race).
2. K2 says that anything failing after a reservation or partial write restores the original, but store() covers only the reservation and the put. A failure in f.truncate(), f.flush() or os.fsync() after a successful put (EIO on fsync, for example) leaves the new bytes in place with no restore, and a failed truncate of a shorter result would leave old tail bytes after the new content. Not triggered.
3. In store(), the restore is put(data) then ftruncate; if put(data) raises, ftruncate is skipped (same try), so the size is not restored. I could not make put(data) fail.
4. A bad roles.json at call time becomes "internal error: SystemExit" (role_hook.die exits with code 2 and writes only to stderr); safe, but the client gets no hint.

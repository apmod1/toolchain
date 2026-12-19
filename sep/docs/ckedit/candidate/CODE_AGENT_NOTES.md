# NOTES (ck_edit_server.py)

## Changes
- K1: after the unchanged `st.st_size > MAX_BYTES` check, `f.read(MAX_BYTES + 1)`; more than MAX_BYTES read -> Refused("file changed during the edit").
- K2: when len(out) > len(data) (data = what was read = the file's current length), `os.posix_fallocate(fd, 0, len(out))` runs before any overwrite; not called otherwise (empty result works). Write is done in place via a new helper `put()` (os.pwrite loop on the same fd, no temp file), then `f.seek(len(out)); f.truncate(); f.flush(); os.fsync(fd)`. On any failure after the reservation starts, best effort: rewrite the original bytes (only if writing had begun) and `os.ftruncate(fd, len(data))`, then re-raise, so OSError goes through the existing "cannot edit: <strerror>" path.
- K5: `sys.dont_write_bytecode = True` right after `import sys`, before other imports. `load_hook()` reads role_hook.py as bytes, builds a module (`type(sys)("role_hook")`, `__file__` set, registered in sys.modules), `exec(compile(src, path, "exec"), mod.__dict__)`. The old `sys.path.insert(0, HERE)` was removed (not needed; works under `python3 -I`). Checked: role_hook.py imports only sys, os, json, re, shlex, datetime.
- K6: stdin read as bytes (`sys.stdin.buffer`), each line decoded strictly as UTF-8 inside the handler (invalid -> skipped). Per-message work moved to `handle()`, called inside `try/except Exception` in the loop. Non-dict `params` -> error -32602 when an id is present. initialize echoes protocolVersion if a str, else "2025-06-18". Other behaviour unchanged.
- K7: encoding of old/new wrapped; UnicodeEncodeError -> Refused("strings must be encodable as UTF-8"). It happens after the permission check, the type check and the empty/equal check, and before the file is opened.

## Anchor check (count in edited file)
All 16 anchors in ANCHORS.txt: count 1 each.

## Ran
Anchor count script; throwaway server in a temp folder under `python3 -I` with an own roles.json: invalid UTF-8 line, non-JSON, non-object JSON (no reply, no crash), initialize with str and non-str version, params=[1] (-32602), a growing edit, a lone-surrogate new_string (K7 message, file untouched), 1-byte edit, edit to empty result (file empty/succeeds), denied path /etc/passwd, mode preserved (0640), no __pycache__ created. Also an RLIMIT_FSIZE=15 run (SIGXFSZ ignored): result "ckedit: cannot edit: File too large", file still b'hello world'. Throwaway files deleted.

## Not run / not verified
No test of the K1 race (file growing between fstat and read), of ENOSPC, or of a role_hook .pyc planted in a folder (only that none is created). No test of the 2,000,000-byte boundary.

## Ambiguities / assumptions
- `params` explicitly null is treated as "not an object" (-32602); only an ABSENT params is treated as {} (before, null became {}).
- A handler crash after a message with an id was parsed gives no reply (only the loop survives); the statement asked for no reply there.
- K2 "longer than the file's current length" uses len(data) as read, not st_size.
- Restoration writes the original bytes back only if the reservation succeeded and writing began; a failed reservation only restores the size.

## Follow-up: anchor '        f.truncate()\n'
Reserve, write and rollback moved to helper store(fd, data, out) (fallocate if longer, put, on failure rewrite original bytes if writing began and ftruncate to original size, re-raise). The with body now has plain statements: store(...); f.seek(len(out)); f.truncate(); f.flush(); os.fsync(fd). f.truncate() is at 8 spaces. A failure of the truncate/flush/fsync themselves is not rolled back (unhandled, as allowed). K1, K2, K5, K6, K7 otherwise unchanged. Behaviour checks re-run with same results (growing edit, surrogate refusal, empty result, RLIMIT_FSIZE=15 leaves 'hello world', mode 0640, no pyc). Throwaway files and __pycache__ deleted.
Self-check output:
```
count 1
compiles without it: yes
1 '        f.truncate()\n'
1 '    if not ok:\n        raise Refused'
1 ' or st.st_nlink != 1'
1 ' or sys.argv[1] not in role_hook.load()["roles"]'
1 'MAX_BYTES = 2_000_000'
1 'check_path(role, path, True)'
1 'data.find(old, at + 1)'
1 'if at < 0:'
1 'if data.find(old, at + 1) >= 0:'
1 'if len(out) > MAX_BYTES:'
1 'if old == "" or old == new:'
1 'if st.st_size > MAX_BYTES:'
1 'len(out) > MAX_BYTES'
1 'not stat.S_ISREG(st.st_mode) or '
1 'os.O_RDWR |'
1 'st.st_size > MAX_BYTES'
```

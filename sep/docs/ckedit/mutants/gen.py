import json
D = "/tmp/claude-1000/s/318262936661/scratchpad/ckedit-mutant/"
src = open(D + "ck_edit_server.py").read()
M = []


def a(name, st, old, new, viol, obs, eq="false: observable"):
    M.append(dict(name=name, statement=st, old=old, new=new, violates=viol, observable=obs, likely_equivalent=eq))


HEAD = ('    ok, reason = role_hook.check_path(role, path, True)  # before anything looks at the file; write implies read\n'
        '    if not ok:\n        raise Refused("denied: " + reason)\n')
MID = ('    old, new = args.get("old_string"), args.get("new_string")\n'
       '    if not isinstance(old, str) or not isinstance(new, str):\n        raise Refused("old_string and new_string must be strings")\n'
       '    if old == "" or old == new:\n        raise Refused("old_string is empty or equals new_string")\n'
       '    try:\n        old, new = old.encode("utf-8"), new.encode("utf-8")\n'
       '    except UnicodeEncodeError:                           # a lone surrogate, for example\n        raise Refused("strings must be encodable as UTF-8")\n')
OPEN = '    fd = os.open(role_hook.rp(path), os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)\n'
FST = ('    st = os.fstat(fd)                                    # before fdopen, which fails on a fifo with no useful message\n'
       '    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:\n        os.close(fd)\n        raise Refused("not a plain file with a single link")\n')
LATE = '    ok, reason = role_hook.check_path(role, path, True)\n    if not ok:\n        os.close(fd)\n        raise Refused("denied: " + reason)\n'

a("read unbounded", "K1", "data = f.read(MAX_BYTES + 1)", "data = f.read()",
  "The read is no longer bounded to MAX_BYTES + 1 bytes (reads the whole file however large it grew).",
  "Only a file that grows after the size check (race) or read-size instrumentation differs; a static file within the cap behaves identically.",
  "true for static files; visible only by growth race or read-size instrumentation")
a("changed-check off by one", "K1", 'if len(data) > MAX_BYTES:\n            raise Refused("file changed', 'if len(data) >= MAX_BYTES:\n            raise Refused("file changed',
  "A file of exactly MAX_BYTES bytes is refused with 'file changed during the edit' instead of being edited.",
  "Create a file of exactly 2,000,000 bytes holding a unique old_string and edit it to a same-size result; expect success, mutant refuses.")
a("no reservation for longer result", "K2", "os.posix_fallocate(fd, 0, len(out))", "pass",
  "Room is not reserved before overwriting when the result is longer.",
  "Under RLIMIT_FSIZE a longer result fails during the write instead of at reservation; the final file state is restored anyway, so only transient partial writes differ.",
  "mostly: final state equal after best-effort restore")
a("reserve even when not longer", "K2", "if len(out) > len(data):                         # reserve first", "if True:                                         # reserve first",
  "posix_fallocate is called for every edit, including a zero-length result (EINVAL).",
  "An edit whose result is empty is refused with 'cannot edit: Invalid argument' instead of succeeding with an empty file.")
a("empty result refused", "K2", "if len(out) > MAX_BYTES:", "if len(out) > MAX_BYTES or not out:",
  "An edit whose result is empty is refused as 'result too large' instead of leaving an empty file.",
  "Replace the whole content with an empty new_string; expect success and size 0, mutant refuses.")
a("no restore of bytes", "K2", "            if wrote:\n                put(fd, data)", "            if False:\n                put(fd, data)",
  "After a partial write fails, the original bytes are not written back.",
  "Run the server under RLIMIT_FSIZE smaller than an existing file; a same-length edit near the start partially writes then fails; mutant leaves new bytes in the file.")
a("restore writes the result", "K2", "                put(fd, data)\n", "                put(fd, out)\n",
  "The restore step writes the new bytes instead of the original ones.",
  "Same RLIMIT_FSIZE setup as the partial-write case: bytes after the refusal equal the edited text, not the original.")
a("failure swallowed", "K2", "            pass\n        raise\n", "            pass\n        return\n",
  "store() no longer re-raises, so a failed store is reported as a successful edit (and the file is then truncated to the result length).",
  "Under RLIMIT_FSIZE a longer result returns 'edited ...' with isError false and a damaged file instead of 'cannot edit: File too large'.")
a("truncate at old length", "K2", "        f.seek(len(out))\n", "        f.seek(len(data))\n",
  "The file is truncated at the original length instead of the result length (a longer result is cut, a shorter one keeps a stale tail).",
  "Any edit whose new_string length differs from old_string: read the file back and compare with the expected full content.")
a("reserves too much", "K2", "os.posix_fallocate(fd, 0, len(out))", "os.posix_fallocate(fd, len(data), len(out))",
  "Reservation covers len(data)+len(out) bytes, more than the result needs.",
  "With RLIMIT_FSIZE set exactly to the result size an edit that should succeed is refused (fresh server per limit); without a limit it looks identical.")
a("O_TRUNC on open", "general", "os.O_RDWR | os.O_NOFOLLOW", "os.O_RDWR | os.O_TRUNC | os.O_NOFOLLOW",
  "The file is truncated to empty as soon as it is opened, so every attempt (even refused ones) destroys the content.",
  "Any call that reaches the open, including 'old_string not found' on an allowed file: the file is empty afterwards.")
a("open not non-blocking", "general", "os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK", "os.O_RDWR | os.O_NOFOLLOW",
  "Opening is no longer non-blocking.",
  "Point an allowed path at a named pipe or other special file; on Linux O_RDWR on a fifo does not block, so a difference may not show.",
  "possibly true on Linux (O_RDWR on a fifo does not block)")
a("permission check after open", "general", HEAD + MID + OPEN, MID + OPEN + LATE,
  "The permission check runs after input validation and after the file is opened; a denied missing file yields an ENOENT message and a denied path with empty or identical strings yields a different refusal.",
  "Request a denied path with old_string equal to new_string: original 'denied: ...', mutant 'old_string is empty ...'; a denied nonexistent path gives 'cannot edit: No such file or directory'.")
a("permission check after file-type check", "general", HEAD + MID + OPEN + FST, MID + OPEN + FST + LATE,
  "The permission check runs only after the file is opened and classified, so denied paths that are hard-linked, non-regular or missing get a different refusal than 'denied'.",
  "Request a denied path that is a directory, a multi-link file or a missing file: original 'denied: ...' for all, mutant 'not a plain file...' or 'cannot edit: No such file or directory'.")
a("denied message leaks existence", "general", 'raise Refused("denied: " + reason)',
  'raise Refused("denied: " + reason + ("" if os.path.exists(str(path)) else " (no such file)"))',
  "The denial text differs for denied paths that exist and denied paths that do not.",
  "Compare the tool-error text for the same denied path with an existing file and a missing file; identical in the original.")
a("open raw path not resolved", "general", "fd = os.open(role_hook.rp(path),", "fd = os.open(path,",
  "The file opened is the raw path, not the resolved path that was permission-checked.",
  "Edit through a symlink to an allowed file: original succeeds, mutant gets 'cannot edit: Too many levels of symbolic links'; a relative or '..' path also differs.",
  "maybe: depends on whether rp resolves symlinks; test a symlink and a '..' path")
a("role cached across calls", "general", 'role = role_hook.load()["roles"][rolename]',
  'role = globals().setdefault("_ROLE", {}).setdefault(rolename, role_hook.load()["roles"][rolename])',
  "The role definition is read once and reused instead of per call, so changes to the owner's modify list are ignored.",
  "Change the roles file between two calls in one server process (grant or revoke a path) and repeat the edit; mutant uses the old rule.")
a("case-insensitive same check", "general", "or old == new:", "or old.lower() == new.lower():",
  "A change that only alters letter case is refused as 'equals new_string'.",
  "Edit 'abc' to 'ABC': original succeeds, mutant refuses.")
a("new_string type not checked", "general", "if not isinstance(old, str) or not isinstance(new, str):", "if not isinstance(old, str):",
  "A non-string new_string (number, null, list) is no longer refused with the type message.",
  "Send new_string as 5 or null: original 'old_string and new_string must be strings', mutant 'internal error: AttributeError'.")
a("surrogate error not caught", "K7", "    except UnicodeEncodeError:", "    except UnicodeDecodeError:",
  "A lone-surrogate string is no longer refused with the UTF-8 message; it falls to the generic handler.",
  'Send old_string or new_string as "\\ud800": original "ckedit: strings must be encodable as UTF-8", mutant "ckedit: internal error: UnicodeEncodeError".')
a("surrogates encoded anyway", "K7", 'old, new = old.encode("utf-8"), new.encode("utf-8")',
  'old, new = old.encode("utf-8", "surrogatepass"), new.encode("utf-8", "surrogatepass")',
  "Lone surrogates are encoded into invalid UTF-8 bytes instead of being refused.",
  'Send new_string "\\ud800" for an existing unique old_string: mutant edits the file (bytes ED A0 80 appear), original refuses and leaves it untouched.')
a("notifications get a reply", "K6", "    if mid is None:\n        return\n", "    if False:\n        return\n",
  "Messages without an id (notifications) receive a reply with id null.",
  "Send a notification (no id), then a ping: the first line read back is a reply with id null instead of the ping response.")
a("params type not checked", "K6", "    if not isinstance(params, dict):", "    if False:",
  "A non-object params gets no -32602 error (the handler raises and the server stays silent).",
  'Send {"id":7,"method":"ping","params":[1]}: original error -32602 with id 7, mutant no reply for id 7.')
a("protocolVersion echoes any truthy", "K6", 'pv if isinstance(pv, str) else "2025-06-18"', 'pv if pv else "2025-06-18"',
  "initialize echoes a non-string protocolVersion (number, list) instead of answering the default.",
  'initialize with protocolVersion 5: original returns "2025-06-18", mutant returns 5.')
a("invalid UTF-8 decoded leniently", "K6", 'raw.decode("utf-8")', 'raw.decode("utf-8", "replace")',
  "A line containing invalid UTF-8 is no longer skipped when the rest parses as JSON.",
  'Send bytes of a ping request whose JSON string value contains \\xff (id 9): original no reply, mutant answers id 9.')
a("bytecode writing left on", "K5", "sys.dont_write_bytecode = True", "sys.dont_write_bytecode = False",
  "Belt-and-braces setting dropped; role_hook is still compiled from source so no .pyc is written for it.",
  "Look for __pycache__/role_hook*.pyc after an edit; none appears because load_hook uses exec(compile()), unless role_hook imports other local modules.",
  "true: role_hook never goes through the import system")
IMP = ('    mod = type(sys)("role_hook")\n    mod.__file__ = path\n    sys.modules["role_hook"] = mod\n'
       '    exec(compile(src, path, "exec"), mod.__dict__)\n    return mod\n')
a("role_hook imported (reads cache)", "K5", IMP,
  '    sys.path.insert(0, HERE)\n    import importlib\n    return importlib.import_module("role_hook")\n',
  "role_hook is loaded through the import system, which trusts a cached __pycache__ .pyc whose recorded source mtime and size match.",
  "Plant a role_hook .pyc (matching the source stat) that permits a denied path; original still denies, mutant permits. Writing stays off, so no new cache file appears.")
a("role_hook imported and cache written", "K5", IMP,
  '    sys.dont_write_bytecode = False\n    sys.path.insert(0, HERE)\n    import importlib\n    return importlib.import_module("role_hook")\n',
  "role_hook is imported with bytecode writing on, so a role_hook .pyc is created in __pycache__ next to it.",
  "After one edit call, list __pycache__ in a copy of the server folder: a role_hook*.pyc exists in the mutant, none in the original.")
a("errors reported as success", "general", '"isError": failed}', '"isError": False}',
  "Refusals and failures come back with isError false.", "Any refused edit (not found, denied): the response has isError false.")
a("error text uses str(e)", "general", 'text, failed = "cannot edit: %s" % e.strerror, True', 'text, failed = "cannot edit: %s" % e, True',
  "The OS error text includes errno and file name instead of just the message.",
  "Trigger EFBIG with RLIMIT_FSIZE: original 'ckedit: cannot edit: File too large', mutant adds '[Errno 27] ... : path'.")

out = []
for i, m in enumerate(M, 1):
    m["id"] = "M%02d" % i
    c = src.count(m["old"])
    try:
        compile(src.replace(m["old"], m["new"]), "x", "exec")
        ok = True
    except Exception as e:
        ok = False
    print(m["id"], c, ok)
    out.append({k: m[k] for k in ("id", "name", "statement", "old", "new", "violates", "observable", "likely_equivalent")})
json.dump(out, open(D + "MUTANTS.json", "w"), indent=1)
print(len(out))

#!/usr/bin/env python3
"""ckedit: a minimal MCP (stdio) server with one tool, edit, for the role agents. stdlib only. argv[1] is the role name.

It exists because the built-in Edit tool checks file content before the PreToolUse hook runs (H9). Here the harness knows nothing
about the file, so role_hook.py decides first. The server repeats the same write check before it touches the file system
(its failure messages say something about content; a path that may be written may also be read). It never creates files; Write does that."""
import sys, os, json, stat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)            # the agent files start this with -I, which leaves the script folder off sys.path
import role_hook

MAX_BYTES = 2_000_000
TOOL = {"name": "edit", "description": "Replace one exact string in an existing file you may both read and write. old_string must occur exactly once. "
        "file_path must be absolute.", "inputSchema": {"type": "object", "properties": {k: {"type": "string"} for k in ("file_path", "old_string", "new_string")},
        "required": ["file_path", "old_string", "new_string"]}}


class Refused(Exception):
    pass


def edit(rolename, args):
    role = role_hook.load()["roles"][rolename]          # per call: the owner's modify list may change
    path = args.get("file_path")
    ok, reason = role_hook.check_path(role, path, True)  # before anything looks at the file; write implies read
    if not ok:
        raise Refused("denied: " + reason)
    old, new = args.get("old_string"), args.get("new_string")
    if not isinstance(old, str) or not isinstance(new, str):
        raise Refused("old_string and new_string must be strings")
    if old == "" or old == new:
        raise Refused("old_string is empty or equals new_string")
    old, new = old.encode("utf-8"), new.encode("utf-8")
    fd = os.open(role_hook.rp(path), os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    st = os.fstat(fd)                                    # before fdopen, which fails on a fifo with no useful message
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        os.close(fd)
        raise Refused("not a plain file with a single link")
    with os.fdopen(fd, "r+b") as f:
        if st.st_size > MAX_BYTES:
            raise Refused("file too large")
        data = f.read()
        at = data.find(old)
        if at < 0:
            raise Refused("old_string not found")
        if data.find(old, at + 1) >= 0:                  # at + 1: overlapping matches count
            raise Refused("old_string occurs more than once")
        out = data[:at] + new + data[at + len(old):]
        if len(out) > MAX_BYTES:
            raise Refused("result too large")
        f.seek(0)
        f.write(out)
        f.truncate()
    return "edited " + path


def call_tool(rolename, params):
    try:
        if params.get("name") != "edit" or not isinstance(params.get("arguments"), dict):
            raise Refused("unknown tool or no arguments")
        text, failed = edit(rolename, params["arguments"]), False
    except Refused as e:
        text, failed = str(e), True
    except OSError as e:
        text, failed = "cannot edit: %s" % e.strerror, True
    except (Exception, SystemExit) as e:                 # SystemExit: role_hook.load() on a bad roles.json
        text, failed = "internal error: %s" % type(e).__name__, True
    return {"content": [{"type": "text", "text": "ckedit: " + text}], "isError": failed}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in role_hook.load()["roles"]:
        sys.exit("ckedit: usage: ck_edit_server.py <role>")
    for line in sys.stdin:
        try:
            msg = json.loads(line)
            mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        except Exception:
            continue
        if mid is None:
            continue
        reply = {"jsonrpc": "2.0", "id": mid}
        if method == "initialize":
            reply["result"] = {"protocolVersion": params.get("protocolVersion"), "capabilities": {"tools": {}}, "serverInfo": {"name": "ckedit", "version": "1"}}
        elif method == "tools/list":
            reply["result"] = {"tools": [TOOL]}
        elif method == "tools/call":
            reply["result"] = call_tool(sys.argv[1], params)
        elif method == "ping":
            reply["result"] = {}
        else:
            reply["error"] = {"code": -32601, "message": "method not found"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()

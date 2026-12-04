#!/usr/bin/env python3
"""PreToolUse hook confining agent_type 'sepprobe' to WORKSPACE. stdlib only.
Deny = JSON permissionDecision deny on stdout, exit 0. Internal error = exit 2 (blocks)."""
import sys, os, json, re, shlex, datetime

WORKSPACE = os.path.realpath(os.environ.get("SEP_WS", "/home/vboxuser/agent-ws/probe"))  # SEP_WS: test override only
LOG = os.environ.get("SEP_LOG", os.path.expanduser("~/toolchain/sep_probe_draft/hook.log"))
ROLE = "sepprobe"
BAD_CHARS = set("$`;&|<>()\n\r\\*?[]{}~!\"'#")


def log(tool, atype, aid, what, decision, reason):
    try:
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        what = str(what).replace("\n", "\\n")[:500]
        with open(LOG, "a") as f:
            f.write("%s\ttool=%s\tagent_type=%s\tagent_id=%s\t%s\t%s\t%s\n"
                    % (ts, tool, atype, aid, what, decision, reason))
    except Exception:
        pass


def out_deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def inside(path, cwd):
    if not isinstance(path, str) or path == "" or "\x00" in path:
        return False, "bad path"
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    rp = os.path.realpath(path)
    return (rp == WORKSPACE or rp.startswith(WORKSPACE + os.sep)), rp


def check_bash(cmd, cwd):
    if not isinstance(cmd, str) or not cmd.strip():
        return False, "empty command"
    if any(c in BAD_CHARS for c in cmd):
        return False, "forbidden character in command"
    try:
        argv = shlex.split(cmd)
    except ValueError as e:
        return False, "unparsable: %s" % e
    if not argv:
        return False, "empty argv"
    prog, args = argv[0], argv[1:]
    if prog not in ("ls", "cat", "grep"):
        return False, "command not in allowlist: %s" % prog
    paths = []
    if prog == "grep":
        if len(args) != 3 or args[0] != "-rn":
            return False, "grep form must be: grep -rn PATTERN PATH"
        if not re.fullmatch(r"[A-Za-z0-9_.,:=/ -]{1,100}", args[1]) or args[1].startswith("-"):
            return False, "grep pattern not allowed"
        paths = [args[2]]
    else:
        rest = []
        for a in args:
            if a.startswith("-"):
                if prog == "ls" and re.fullmatch(r"-[la1]{1,3}", a):
                    continue
                return False, "option not allowed: %s" % a
            rest.append(a)
        if not rest:
            return False, "path required (no implicit cwd)"
        paths = rest
    for p in paths:
        if not p.startswith("/"):
            return False, "path must be absolute: %s" % p
        if ".." in p.split("/"):
            return False, "'..' not allowed: %s" % p
        ok, rp = inside(p, cwd)
        if not ok:
            return False, "path outside workspace: %s -> %s" % (p, rp)
    return True, "bash allowlisted form"


def decide(data):
    tool = data.get("tool_name")
    ti = data.get("tool_input") or {}
    cwd = data.get("cwd") or "/"
    if tool in ("Read",):
        return inside(ti.get("file_path"), cwd), ti.get("file_path")
    if tool in ("Grep", "Glob"):
        p = ti.get("path") or cwd
        ok, rp = inside(p, cwd)
        what = "path=%s pattern=%s glob=%s" % (ti.get("path"), ti.get("pattern"), ti.get("glob"))
        if ok:
            # pattern/glob that escape via absolute or '..' (Glob pattern, Grep glob)
            esc = ti.get("pattern") if tool == "Glob" else ti.get("glob")
            if isinstance(esc, str) and (".." in esc.split("/") or esc.startswith("/") or esc.startswith("~")):
                return (False, "glob escapes search root: %s" % esc), what
        return (ok, rp), what
    if tool == "Bash":
        return check_bash(ti.get("command"), cwd), ti.get("command")
    return (False, "tool not permitted for role: %s" % tool), str(ti)[:200]


def main():
    try:
        data = json.loads(sys.stdin.read())
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except Exception as e:
        log("?", "?", "?", "unparsable input", "deny", str(e))
        out_deny("sep_hook: unparsable input")
    atype, aid, tool = data.get("agent_type"), data.get("agent_id"), data.get("tool_name")
    if atype != ROLE:
        log(tool, atype, aid, "-", "allow", "not role %s" % ROLE)
        sys.exit(0)
    try:
        (ok, reason), what = decide(data)
    except Exception as e:
        log(tool, atype, aid, "-", "deny", "internal error %r" % e)
        sys.stderr.write("sep_hook internal error\n")
        sys.exit(2)
    if ok:
        log(tool, atype, aid, what, "allow", reason)
        sys.exit(0)
    log(tool, atype, aid, what, "deny", reason)
    out_deny("sep_hook: denied: %s" % reason)


if __name__ == "__main__":
    main()

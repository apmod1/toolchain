#!/usr/bin/env python3
"""PreToolUse hook for the CipherKey role agents (ck-test, ck-code, ck-spec). stdlib only.

It is attached ONLY to role agents, in each agent's own file. It decides from roles.json by agent_type:
  - unknown or missing agent_type -> deny (the hook exists only for role agents);
  - a tool the role does not list -> deny (the matcher sends every tool here);
  - Read: absolute path, real path inside read_roots or write_roots, not in deny; with hidden_reads, paths below them are
    readable only when listed in the manifest "modifying" list; a read of a path in flag_reads is
    allowed but FLAGGED: the main log line and a separate flag log record the note (for example "the test agent should not
    write this");
  - Write / Edit / NotebookEdit / mcp__ckedit__edit: absolute path, real path inside write_roots, not in deny or deny_write (a symlink that leaves the
    root is resolved first; for a file that does not exist yet the existing part of the path is resolved);
  - Bash: no shell characters, argv must match one of the role's exact forms (bash_forms); nothing else.
Deny = JSON permissionDecision deny on stdout, exit 0. Any internal error, an unreadable or empty roles.json = exit 2
(which blocks). Used with `onFailure: "block"` in the agent file, because without it a crashing or slow hook lets
every call through (verified 2026-12-04)."""
import sys, os, json, re, shlex, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.environ.get("SEP_ROLES", os.path.join(HERE, "roles.json"))   # SEP_ROLES: test override only
BAD_CHARS = set("$`;&|<>()\n\r\\*?[]{}~!\"'#")
WRITE_TOOLS = {"Write": "file_path", "Edit": "file_path", "NotebookEdit": "notebook_path",
               "mcp__ckedit__edit": "file_path"}   # ck_edit_server.py. A path that passes the write check also passes the read check
# The harness's own channel for an agent's final report to the coordinator. It carries only text the agent produced; it
# reads and writes nothing. Without this entry every role agent is cut off from reporting (found in the live check, 2026-12-04).
REPORT_TOOLS = {"SubagentHandback"}


def die(msg):
    sys.stderr.write("role_hook: %s\n" % msg)
    sys.exit(2)


def load():
    try:
        with open(CONFIG) as f:
            cfg = json.load(f)
    except Exception as e:
        die("cannot load roles.json: %r" % (e,))
    if not isinstance(cfg, dict) or not isinstance(cfg.get("roles"), dict) or not cfg["roles"]:
        die("roles.json has no roles")
    for name, r in cfg["roles"].items():
        if not isinstance(r, dict):
            die("role %s is not an object" % name)
        fr = r.get("flag_reads", [])
        if not isinstance(fr, list) or not all(isinstance(x, dict) and isinstance(x.get("path"), str) and isinstance(x.get("note"), str) for x in fr):
            die("role %s: flag_reads must be a list of {path, note}" % name)
        for key in ("tools", "read_roots", "write_roots", "deny", "deny_write", "bash_forms"):
            v = r.get(key, [])
            if not isinstance(v, list) or (key != "bash_forms" and not all(isinstance(x, str) for x in v)):
                die("role %s: %s must be a list%s" % (name, key, "" if key == "bash_forms" else " of strings"))
        if not r.get("tools"):
            die("role %s lists no tools" % name)
    return cfg


def rp(path):
    return os.path.realpath(path)


def under(real, roots):
    return any(real == r or real.startswith(r + os.sep) for r in roots)


def log(cfg, tool, atype, aid, what, decision, reason):
    try:
        path = cfg.get("log") or os.path.join(HERE, "role_hook.log")
        what = str(what).replace("\n", "\\n")[:400]
        with open(path, "a") as f:
            f.write("%s\ttool=%s\tagent_type=%s\tagent_id=%s\t%s\t%s\t%s\n" % (
                datetime.datetime.now().isoformat(timespec="seconds"), tool, atype, aid, what, decision, reason))
    except Exception:
        pass


def flag_note(cfg, role, path):
    """Returns the note when this read must be flagged, and writes the flag log. Never raises."""
    try:
        real = rp(path)
        for fr in role.get("flag_reads", []):
            if real == rp(fr["path"]):
                return fr["note"]
    except Exception:
        pass
    return None


def flag_log(cfg, atype, aid, path, note):
    try:
        with open(cfg.get("flag_log") or os.path.join(HERE, "role_flags.log"), "a") as f:
            f.write("%s\tFLAGGED READ\tagent_type=%s\tagent_id=%s\t%s\t%s\n" % (
                datetime.datetime.now().isoformat(timespec="seconds"), atype, aid, path, note))
    except Exception:
        pass


def out_deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def modifying_set(role):
    """Real paths of the existing test files the owner listed for modification. A missing or unreadable manifest raises
    (the caller treats that as an internal error: deny)."""
    man = json.load(open(role["modify_manifest"], encoding="utf-8"))
    return {rp(os.path.join(role["workspace"], r)) for r in man.get("modifying", [])}


def check_path(role, path, write):
    if not isinstance(path, str) or path == "" or "\x00" in path:
        return False, "bad path"
    if not path.startswith("/"):
        return False, "path must be absolute: %s" % path
    if ".." in path.split("/"):
        return False, "'..' not allowed: %s" % path
    real = rp(path)
    if role.get("hidden_reads") and under(real, [rp(h) for h in role["hidden_reads"]]):
        # H7: under a hidden root the answer depends only on the path and the owner's list, never on whether the file exists, and
        # every refusal reads the same. A file is available if the owner listed it, or it lies in the agent's own folder (empty at
        # build time: sb_ws refuses to build otherwise). A missing or unreadable manifest raises: deny.
        listed = real in modifying_set(role)
        own = under(real, [rp(n) for n in role.get("new_file_roots", [])])
        if not (listed or own):      # this must stay ABOVE the deny checks below, whose own words would mark a name as special
            return False, "not available to this role: %s" % path
    if under(real, [rp(d) for d in role.get("deny", [])]):
        return False, "path is denied for this role: %s" % real
    if write and under(real, [rp(d) for d in role.get("deny_write", [])]):
        return False, "path may be read but not written by this role: %s" % real
    roots = [rp(r) for r in role.get("write_roots", [])]
    if not write:
        roots += [rp(r) for r in role.get("read_roots", [])]
    if under(real, roots):
        return True, "inside the role's %s roots" % ("write" if write else "read")
    return False, "path outside the role's %s roots: %s -> %s" % ("write" if write else "read", path, real)


def match_form(role, form, argv):
    if len(form) != len(argv):
        return False
    for spec, arg in zip(form, argv):
        if isinstance(spec, str):
            if spec != arg:
                return False
        elif isinstance(spec, dict) and "re" in spec:
            if not re.fullmatch(spec["re"], arg):
                return False
        elif isinstance(spec, dict) and spec.get("path_in") == "read_roots":
            if not check_path(role, arg, False)[0]:
                return False
        else:
            return False
    return True


def check_bash(role, cmd):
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
    for form in role.get("bash_forms", []):
        if match_form(role, form, argv):
            return True, "bash form allowed"
    return False, "command form not allowed for this role: %s" % argv[0]


def decide(role, data):
    tool = data.get("tool_name")
    ti = data.get("tool_input")
    if not isinstance(tool, str) or not tool:
        return False, "no tool name", "-"
    if tool in REPORT_TOOLS:
        return True, "report channel", "-"
    if tool not in role.get("tools", []):
        return False, "tool not permitted for role: %s" % tool, str(ti)[:200]
    if not isinstance(ti, dict):
        return False, "no tool input", "-"
    if tool == "Read":
        return (*check_path(role, ti.get("file_path"), False), ti.get("file_path"))
    if tool in WRITE_TOOLS:
        p = ti.get(WRITE_TOOLS[tool])
        return (*check_path(role, p, True), p)
    if tool == "Bash":
        return (*check_bash(role, ti.get("command")), ti.get("command"))
    return False, "tool has no rule: %s" % tool, str(ti)[:200]


def main():
    cfg = load()
    try:
        data = json.loads(sys.stdin.read())
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except Exception as e:
        log(cfg, "?", "?", "?", "unparsable input", "deny", str(e))
        out_deny("role_hook: denied: unparsable input")
    atype, aid, tool = data.get("agent_type"), data.get("agent_id"), data.get("tool_name")
    role = cfg["roles"].get(atype) if isinstance(atype, str) else None
    if not isinstance(role, dict):
        log(cfg, tool, atype, aid, "-", "deny", "unknown or missing agent_type")
        out_deny("role_hook: denied: unknown or missing agent_type: %s" % (atype,))
    try:
        ok, reason, what = decide(role, data)
    except Exception as e:
        log(cfg, tool, atype, aid, "-", "deny", "internal error %r" % (e,))
        die("internal error %r" % (e,))
    if ok:
        note = flag_note(cfg, role, what) if tool == "Read" else None
        if note:
            reason = "FLAGGED READ: " + note
            flag_log(cfg, atype, aid, what, note)
        log(cfg, tool, atype, aid, what, "allow", reason)
        sys.exit(0)
    log(cfg, tool, atype, aid, what, "deny", reason)
    out_deny("role_hook: denied: %s" % reason)


if __name__ == "__main__":
    main()

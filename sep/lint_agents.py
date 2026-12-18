#!/usr/bin/env python3
"""Lint the CipherKey role agent files (names ck-*.md). usage: lint_agents.py [agents_dir]
Fails (exit 1) if a role agent: has no tools list or a tool outside roles.json for its role (or a forbidden tool such as
Agent, Skill, ToolSearch, SendMessage, an mcp__ tool); has no PreToolUse hook; has a matcher that is not '*'; hook command
is not '/usr/bin/python3 <this dir>/role_hook.py' (K8: no PATH lookup), or the ckedit server command is not /usr/bin/python3, or the script is missing; has no timeout (or above 30); has no onFailure "block";
has an unquoted frontmatter value that YAML would reject or cut; has no role in roles.json; its tools differ from roles.json; it is still the placeholder brief; its standing rules sheet is not
included byte for byte; it names a ck_run.sh command that roles.json does not allow; or if the hook, roles.json or the runner lie inside any role's write roots."""
import sys, os, re, json, glob
SEP = os.path.dirname(os.path.abspath(__file__)); AG = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.claude/agents")
cfg = json.load(open(SEP + "/roles.json")); problems = []
FORBIDDEN = ("Agent", "Skill", "ToolSearch", "SendMessage", "Task", "WebFetch", "WebSearch",
             "Edit", "MultiEdit", "NotebookEdit")   # H9: these check the file's CONTENT before the PreToolUse hook runs, so no hook can guard them
EDIT_TOOL = "mcp__ckedit__edit"
def real(p): return os.path.realpath(p)
for f in sorted(glob.glob(AG + "/ck-*.md")):
    name = os.path.basename(f)[:-3]; txt = open(f).read(); m = re.match(r"---\n(.*?)\n---", txt, re.S); fm = m.group(1) if m else ""
    def bad(msg): problems.append("%s: %s" % (name, msg))
    if not m: bad("no frontmatter"); continue
    for key, val in re.findall(r"^([A-Za-z_]+):[ \t]+([^\"'\n][^\n]*)$", fm, re.M):     # unquoted top-level values: ": " or " #" breaks or cuts YAML,
        if ": " in val or " #" in val or val.endswith(":"):                              # and frontmatter that does not parse may load no hooks
            bad("frontmatter value of %s is not safe unquoted YAML" % key)
    try:                                                   # a real parse when PyYAML is present; the pattern above is the fallback
        import yaml
        parsed = yaml.safe_load(fm)
        if not isinstance(parsed, dict) or "hooks" not in parsed: bad("frontmatter does not parse to a mapping with hooks")
    except ImportError:
        pass
    except Exception as e:
        bad("frontmatter is not valid YAML: %s" % str(e).split("\n")[0][:80])
    nm = re.search(r"^name:\s*(\S+)", fm, re.M)
    if not nm or nm.group(1) != name: bad("name field does not match the file name")
    role = cfg["roles"].get(name)
    if role is None: bad("no role in roles.json"); continue
    tl = re.search(r"^tools:\s*(.+)$", fm, re.M)
    if not tl: bad("no tools list (the agent would inherit every tool)")
    else:
        tools = [x.strip() for x in tl.group(1).split(",") if x.strip()]
        for x in tools:
            if x in FORBIDDEN or (x.startswith("mcp__") and x != EDIT_TOOL): bad("forbidden tool %s" % x)
            if x not in role["tools"]: bad("tool %s is not granted by roles.json" % x)
    blocks = re.findall(r"^mcpServers:[^\n]*\n(?:[ \t][^\n]*\n)*", fm + "\n", re.M)   # exactly our one server for this role, or none
    want = ['mcpServers:\n  - ckedit:\n      type: stdio\n      command: /usr/bin/python3\n      args: ["-I", "%s/ck_edit_server.py", "%s"]\n' % (SEP, name)] if EDIT_TOOL in role["tools"] else []
    if blocks != want: bad("mcpServers is not exactly the ckedit server for this role")
    try:                                                   # the parsed value too: a blank or comment line ends the pattern above, not YAML
        import yaml
        servers = (yaml.safe_load(fm) or {}).get("mcpServers")
        exp = [{"ckedit": {"type": "stdio", "command": "/usr/bin/python3", "args": ["-I", SEP + "/ck_edit_server.py", name]}}] if want else None
        if servers != exp: bad("parsed mcpServers is not exactly the ckedit server for this role")
    except ImportError:
        bad("PyYAML is missing: mcpServers cannot be checked")
    except Exception:
        bad("mcpServers cannot be parsed")
    if want and not os.path.isfile(SEP + "/ck_edit_server.py"): bad("ckedit server missing")
    if "PreToolUse" not in fm: bad("no PreToolUse hook")
    mt = re.search(r'matcher:\s*"([^"]*)"', fm)
    if not mt or mt.group(1) != "*": bad("matcher is not \"*\" (some tools would run unchecked): %r" % (mt.group(1) if mt else None))
    cm = re.search(r'command:\s*"([^"]*)"', fm)
    if not cm or cm.group(1) != "/usr/bin/python3 %s/role_hook.py" % SEP: bad("hook command is not /usr/bin/python3 %s/role_hook.py: %r" % (SEP, cm.group(1) if cm else None))
    elif not os.path.isfile(SEP + "/role_hook.py"): bad("hook script missing")
    to = re.search(r"timeout:\s*(\d+)", fm)
    if not to or int(to.group(1)) > 30: bad("timeout missing or above 30 s")
    if not re.search(r'onFailure:\s*"block"', fm): bad('no onFailure: "block" (a crashing or slow hook would let every call through)')
    if tl and set(tools) != set(role["tools"]): bad("tools differ from roles.json: %s" % sorted(set(role["tools"]) ^ set(tools)))
    if "CHECK of the separation hook" in txt: bad("still the placeholder hook-check brief")
    sheet = {"ck-test": "CK_TEST_DO_NOT.md", "ck-spec": "CK_SPEC_DO_NOT.md"}.get(name)
    if sheet and open(SEP + "/briefs/" + sheet, encoding="utf-8").read() not in txt: bad("standing rules %s not included byte for byte" % sheet)
    for cmd in re.findall(r"`(/\S*ck_run\.sh [^`\n]*)`", txt):
        argv = re.sub(r"<[^>]*>", "X1", cmd).split()
        if not any(len(f) == len(argv) and all((a == w) if isinstance(w, str) else bool(re.fullmatch(w.get("re", "(?!)"), a)) for a, w in zip(argv, f)) for f in role["bash_forms"]):
            bad("command not allowed by roles.json: %s" % cmd)
    wr = [real(r) for r in role["write_roots"]]
    for prot in (SEP + "/role_hook.py", SEP + "/ck_edit_server.py", SEP + "/roles.json", SEP + "/runner", SEP + "/role_hook.log", SEP + "/role_flags.log", SEP + "/sb_ws.py", SEP + "/manifests", SEP + "/collected"):
        if any(real(prot) == w or real(prot).startswith(w + os.sep) for w in wr): bad("%s lies inside a write root" % prot)
print("agents checked:", len(glob.glob(AG + "/ck-*.md")), "| problems:", len(problems))
for p in problems: print("  FAIL", p)
sys.exit(1 if problems else 0)

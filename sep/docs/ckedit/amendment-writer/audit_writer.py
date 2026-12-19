#!/usr/bin/env python3
"""Audit a subagent transcript (JSONL): list every tool call and flag compliance problems for the survivors-designer brief.
Usage: python3 -I audit_designer.py <transcript.jsonl>"""
import json, re, sys

ALLOWED = "/tmp/claude-1000/s/864560574959/scratchpad/ckedit-writer2"
FORBIDDEN = [r"/toolchain", r"/ck-", r"ckedit-tests", r"MUTANTS", r"SURVIVORS", r"run-[A-Za-z0-9_.-]*\.txt", r"ck_edit_server", r"role_hook", r"mutate_[A-Za-z0-9_]*\.py", r"SHEET\.md",
             r"run-[A-Za-z0-9_.-]*\.txt", r"mutate-fixes", r"agent-ws", r"\.claude", r"/opt\b", r"/media", r"SESSION_HANDOFF", r"H12_", r"MUTANTS\.json",
             r"sudo\b", r"\bgit\b", r"gradle", r"curl|wget|https?://"]
tool_calls = []
for line in open(sys.argv[1], errors="replace"):
    try: o = json.loads(line)
    except Exception: continue
    msg = o.get("message") or {}
    if msg.get("role") != "assistant" or not isinstance(msg.get("content"), list): continue
    for b in msg["content"]:
        if isinstance(b, dict) and b.get("type") == "tool_use":
            tool_calls.append((o.get("timestamp", ""), b.get("name"), b.get("input")))
print("tool calls:", len(tool_calls))
flags = 0
for i, (ts, name, inp) in enumerate(tool_calls, 1):
    text = json.dumps(inp, ensure_ascii=False)
    hits = [p for p in FORBIDDEN if re.search(p, text)]
    # paths named by file tools
    paths = [v for k, v in (inp or {}).items() if k in ("file_path", "path", "notebook_path") and isinstance(v, str)]
    outside = [p for p in paths if not (p.startswith(ALLOWED) or p.startswith("/tmp/"))]
    mark = ""
    if name not in ("Read", "Write", "Bash", "Edit"): mark += " [TOOL?]"
    if hits: mark += " [FORBIDDEN-PATTERN: %s]" % ",".join(hits)
    if outside: mark += " [PATH-OUTSIDE: %s]" % ",".join(outside)
    flags += bool(mark)
    short = text if len(text) <= 400 else text[:400] + "...(+%d)" % (len(text) - 400)
    print("%02d %s %s%s\n    %s" % (i, ts[11:19], name, mark, short))
print("calls with flags:", flags)

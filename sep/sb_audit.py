#!/usr/bin/env python3
"""Audit an agent transcript (JSONL) for tool calls that touch paths outside the allowed roots.
usage: sb_audit.py <transcript> <allowed_root> [<allowed_root> ...]
Reports every absolute path, '~' path, '..' and risky command (git, find / grep -r on a parent, cd out) found in tool inputs.
Regex based: it only sees what the tool calls say, not what a script does when it runs."""
import sys, json, re, os
t=sys.argv[1]; roots=[os.path.realpath(r) for r in sys.argv[2:]]
home=os.path.expanduser("~")
path_re=re.compile(r"(?:(?<=[\s\"'=(:])|^)(~/[^\s\"'|;&<>)]*|/[A-Za-z0-9_.@+-][^\s\"'|;&<>)]*)")
ok_prefix=("/usr/","/bin/","/dev/null","/proc/self")
calls=0; hits=[]
for line in open(t,errors="ignore"):
    try: o=json.loads(line)
    except Exception: continue
    m=o.get("message",o); c=m.get("content") if isinstance(m,dict) else None
    if not isinstance(c,list): continue
    for x in c:
        if not (isinstance(x,dict) and x.get("type")=="tool_use"): continue
        if x.get("name")=="SubagentHandback": continue
        calls+=1; inp=x.get("input",{}); s=json.dumps(inp)
        found=set()
        for p in path_re.findall(s.replace("\\n"," ")):
            q=os.path.realpath(os.path.expanduser(p.rstrip(",.")))
            if any(q==r or q.startswith(r+os.sep) for r in roots) or q.startswith(ok_prefix): continue
            found.add(p)
        risky=[k for k in ("git ","gradlew","sb_build","sb_compile","../","cd ..") if k in (inp.get("command","") if isinstance(inp,dict) else "")]
        if found or risky: hits.append((x.get("name"),sorted(found)[:6],risky,s[:160]))
print("tool calls scanned:",calls,"| flagged:",len(hits))
for h in hits[:25]: print("  ",h[0],"paths:",h[1],"risky:",h[2],"\n      ",h[3])

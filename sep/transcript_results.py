#!/usr/bin/env python3
"""Print, per agent transcript (JSONL), each tool call and the text of its result, abbreviated. usage: transcript_results.py <file> [...]"""
import sys, json
for f in sys.argv[1:]:
    print("=====", f.split("/")[-1][:14])
    calls = {}
    for line in open(f, errors="ignore"):
        try: o = json.loads(line)
        except Exception: continue
        m = o.get("message", o); c = m.get("content") if isinstance(m, dict) else None
        if not isinstance(c, list): continue
        for x in c:
            if not isinstance(x, dict): continue
            if x.get("type") == "tool_use":
                calls[x.get("id")] = (x.get("name"), json.dumps(x.get("input"))[:110]); 
            elif x.get("type") == "tool_result":
                r = x.get("content"); r = " ".join(y.get("text", "") for y in r if isinstance(y, dict)) if isinstance(r, list) else str(r)
                n, i = calls.get(x.get("tool_use_id"), ("?", "?"))
                print("  %-16s %-112s -> %s" % (n, i, r.replace("\n", " ")[:170]))

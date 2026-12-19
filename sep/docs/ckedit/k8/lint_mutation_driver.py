import subprocess, shutil, sys, os
L=os.path.expanduser("~/toolchain/sep/lint_agents.py"); W="/tmp/claude-1000/s/864560574959/scratchpad/lintmut/lint_agents.WORKING.py"; T="/tmp/claude-1000/s/864560574959/scratchpad/lintmut/t.sh"
src=open(W).read()
H_OLD='cm.group(1) != "/usr/bin/python3 %s/role_hook.py" % SEP'
H_NEW='cm.group(1) not in ("/usr/bin/python3 %s/role_hook.py" % SEP, "python3 %s/role_hook.py" % SEP)'
B_OLD='    if blocks != want: bad('
B_NEW='    if blocks != want and blocks != [w.replace("/usr/bin/python3", "python3") for w in want]: bad('
P_OLD='        if servers != exp: bad('
P_NEW='        if servers != exp and servers != ([{"ckedit": {"type": "stdio", "command": "python3", "args": ["-I", SEP + "/ck_edit_server.py", name]}}] if want else None): bad('
M=[("a: hook command accepts PATH form too",[(H_OLD,H_NEW)]),
   ("b: server command accepts PATH form in BOTH checks (lines 42/43 and 47/48)",[(B_OLD,B_NEW),(P_OLD,P_NEW)]),
   ("c1: only the pattern check (42/43) accepts PATH form",[(B_OLD,B_NEW)]),
   ("c2: only the parsed check (47/48) accepts PATH form",[(P_OLD,P_NEW)])]
try:
    for name,edits in M:
        s=src
        for o,n in edits:
            assert s.count(o)==1,(name,o[:50],s.count(o)); s=s.replace(o,n)
        compile(s,"x","exec"); open(L,"w").write(s)
        p=subprocess.run(["bash",T],capture_output=True,text=True,timeout=300)
        wrong=[l for l in p.stdout.splitlines() if l.startswith("WRONG")]
        tot=[l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
        print("MUTANT",name,"->", "CAUGHT" if wrong else "SURVIVED", "|", tot[0] if tot else "no total"); [print("    ",w) for w in wrong]
finally:
    shutil.copy2(W,L)

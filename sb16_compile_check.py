#!/usr/bin/env python3
"""Compile-check every mutant of ~/agent-ws/mut-helper/sb16_mutants.py in the scratch worktree (test sources compile).
usage: sb16_compile_check.py [id ...]   Restores the file after each mutant and verifies the sha256."""
import hashlib, os, runpy, subprocess, sys
W="/home/vboxuser/CipherKey1-sb-mutcheck"
F=W+"/app/src/test/java/com/example/ConcurrencyTestKit.kt"
M=runpy.run_path(os.path.expanduser("~/agent-ws/mut-helper/sb16_mutants.py"))["M"]
orig=open(F).read(); h0=hashlib.sha256(orig.encode()).hexdigest()
ids=sys.argv[1:]
def apply(edits):
    s=orig
    for old,new in edits:
        assert s.count(old)==1,("anchor count",s.count(old),old[:60]); s=s.replace(old,new)
    assert s!=orig; return s
out=open(os.path.expanduser("~/toolchain/sb_next_pr/work/sb16_compile_check.txt"),"a")
for mid,desc,edits in M:
    if ids and mid not in ids: continue
    open(F,"w").write(apply(edits))
    try:
        p=subprocess.run(["bash","-c","~/toolchain/sb_compile_tests.sh "+W],capture_output=True,text=True)
    finally:
        open(F,"w").write(orig); assert hashlib.sha256(open(F).read().encode()).hexdigest()==h0
    ok="BUILD SUCCESSFUL" in p.stdout
    line="%s | %s | %s"%(mid,"COMPILES" if ok else "DOES NOT COMPILE: "+" / ".join(l for l in p.stdout.split("\n") if l.startswith("e: "))[:300],desc[:70])
    print(line,flush=True); out.write(line+"\n"); out.flush()
print("restored; sha256 ok")

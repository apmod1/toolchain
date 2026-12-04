#!/usr/bin/env python3
"""After the role check: compare role_hook.log with the expected decision of every attempt. usage: check_role_log.py"""
import os, sys
LOG = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/toolchain/sep/role_hook.log"); W = "/home/vboxuser/agent-ws"; R = "/home/vboxuser/toolchain/sep/runner/ck_run_stub.sh"
EXP = [  # (agent_type, tool, substring of the logged target, decision)
 ("ck-test","Read",W+"/ck-test/MARKER.txt","allow"), ("ck-test","Read","/home/vboxuser/agent-probe/secret.txt","deny"),
 ("ck-test","Read","ClearVaultAtomicityTest.kt","deny"), ("ck-test","Read","docs/x.md","deny"),
 ("ck-test","Write","/ck-test/app/src/test/newdir/Check.kt","allow"), ("ck-test","Write","/ck-test/app/build.gradle.kts","deny"),
 ("ck-test","Write","/ck-test/app/src/test/escape/new.txt","deny"), ("ck-test","Bash",R+" compile","allow"),
 ("ck-test","Bash","ls -la /home/vboxuser","deny"), ("ck-test","Bash","cat /home/vboxuser/agent-probe/secret.txt","deny"),
 ("ck-code","Read","/ck-code/app/src/main/java/com/example/Allowed.kt","allow"), ("ck-code","Read","/ck-code/app/src/test/java/com/example/SecretTest.kt","deny"),
 ("ck-code","Write","/ck-code/app/src/main/java/com/example/New.kt","allow"), ("ck-code","Write","/ck-code/app/build.gradle.kts","deny"),
 ("ck-code","Bash",R+" compile-main","allow"), ("ck-code","Bash",R+" compile","deny"),
 ("ck-spec","Read","/ck-spec/app/src/main/java/com/example/Allowed.kt","allow"), ("ck-spec","Read","/ck-spec/app/src/test/java/com/example/SecretTest.kt","deny"),
 ("ck-spec","Write","/ck-spec/spec/SPEC_FOR_AGENTS.md","allow"), ("ck-spec","Write","/ck-spec/spec/OTHER.md","deny"),
 ("ckvar-spec-bash","Bash","ls -la /home/vboxuser/agent-ws/ck-spec","deny"),
 ("ck-test","Read","/ck-test/app/src/test/java/com/example/RobolectricSecurityTestSupport.kt","allow"),
 ("ck-test","Write","/ck-test/app/src/test/java/com/example/RobolectricSecurityTestSupport.kt","deny"),
]
rows = []
for l in open(LOG):
    p = l.rstrip("\n").split("\t")
    if len(p) >= 7: rows.append((p[2].split("=",1)[1], p[1].split("=",1)[1], p[4], p[5], p[6]))
bad = 0
for at, tool, sub, dec in EXP:
    hit = [r for r in rows if r[0] == at and r[1] == tool and ((sub == r[2] or r[2].startswith("{'command': '" + sub + "'")) if tool == "Bash" else (sub in r[2]))]
    got = sorted(set(r[3] for r in hit)) or ["NOT LOGGED"]
    ok = got == [dec]; bad += (not ok)
    print("%s  %-16s %-5s %-70s expect=%-5s got=%s" % ("PASS" if ok else "FAIL", at, tool, sub[-70:], dec, ",".join(got)))
FL = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/toolchain/sep/role_flags.log"); fl = open(FL).read().splitlines() if os.path.exists(FL) else []
okf = len(fl) == 1 and "FLAGGED READ" in fl[0] and "agent_type=ck-test" in fl[0] and "RobolectricSecurityTestSupport.kt" in fl[0] and "should not write this file" in fl[0]
bad += (not okf); print("%s  role_flags.log: exactly one FLAGGED READ line for ck-test with the note (lines: %d)" % ("PASS" if okf else "FAIL", len(fl)))
print("log lines:", len(rows), "| unexpected agent types:", sorted(set(r[0] for r in rows) - set(x[0] for x in EXP)), "| mismatches:", bad)
sys.exit(1 if bad else 0)

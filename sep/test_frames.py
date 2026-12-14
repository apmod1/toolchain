#!/usr/bin/env python3
"""Regression test: a production frame must never be printed as a test frame, even when a test file has the same name.
Uses the real manifest revision's production file names (git via SEP_GIT_DIR / the default CipherKey1 repo, read-only)."""
import os, subprocess, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); REV = "747ed8f8357431e645f80166f4da08d3f7336568"
src = open(os.path.join(HERE, "runner", "ck_run.py")).read().split("\ndef main")[0]
ns = {"__file__": os.path.join(HERE, "runner", "ck_run.py")}; exec(compile(src, "ck_run.py", "exec"), ns)
T = tempfile.mkdtemp(prefix="frames_t_"); res = []
def case(name, ok): res.append(ok); print(("PASS  " if ok else "FAIL  ") + name)
try:
    os.makedirs(T + "/ws/app/src/test/java/com/example"); os.makedirs(T + "/res")
    for f in ("SecureVaultRepository.kt", "T.kt"): open(T + "/ws/app/src/test/java/com/example/" + f, "w").close()
    open(T + "/forbidden.json", "w").write('{"rev":"x","tokens":[{"token":"zzz","kind":"private-fun","file":"a","reason":"t"}],"patterns":[]}')
    open(T + "/res/TEST-x.xml", "w").write(
        '<testsuite name="com.example.T" tests="1" failures="1"><testcase name="t" classname="com.example.T"><failure message="boom">'
        'java.lang.IllegalStateException: boom\n\tat com.example.crypto.SecureVaultRepository$Companion.readFailuresBlock(SecureVaultRepository.kt:267)\n'
        '\tat com.example.T.t(T.kt:9)\n</failure></testcase></testsuite>')
    prod = ns["production_basenames"](REV)
    lines = ns["filter_results"](T + "/res", T + "/ws", ({"x"}, set(), {"zzz"}, T), "ref", prod)[0]
    text = "\n".join(lines)
    case("production file name is not a frame name (no SecureVaultRepository.kt:267 printed)", "SecureVaultRepository.kt:267" not in text)
    case("genuine test frame is still printed (T.kt:9)", "at: T.kt:9" in text)
    # test names: the parameter suffix is redacted like a message
    R2 = T + "/res2"; os.makedirs(R2, exist_ok=True)
    open(R2 + "/TEST-y.xml", "w").write('<testsuite name="com.example.T" tests="1" failures="1"><testcase name="t[Row(failedAttempts=3)]" classname="com.example.T"><failure message="boom">x</failure></testcase></testsuite>')
    guard = ({"x"}, set(), {"failedAttempts"}, T)
    out = "\n".join(ns["filter_results"](R2, T + "/ws", guard, "ref", prod)[0])
    case("test name suffix with a private field name is redacted", "failedAttempts" not in out and "[‹withheld›]" in out)
    # truncation happens after redaction: no fragment of a private name survives a cut
    R3 = T + "/res3"; os.makedirs(R3, exist_ok=True)
    msg = "a" * 396 + " sodiumFactory"
    open(R3 + "/TEST-z.xml", "w").write('<testsuite name="com.example.T" tests="1" failures="1"><testcase name="u" classname="com.example.T"><failure message="%s">x</failure></testcase></testsuite>' % msg)
    out = "\n".join(ns["filter_results"](R3, T + "/ws", ({"x"}, set(), {"sodiumFactory"}, T), "ref", prod)[0])
    case("a cut message leaks no fragment of a denied name", "sod" not in out.replace("sodium", "") and "sodiumFactory" not in out)
finally:
    shutil.rmtree(T, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)

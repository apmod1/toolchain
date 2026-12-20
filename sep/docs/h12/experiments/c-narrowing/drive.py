#!/usr/bin/env python3
"""Experiment for OD3 (c): what do the SHIPPED listener and the production renderer do with an exception whose toString throws, and with one whose
getMessage throws? Not part of the repository. Real Gradle 9.3.1 (offline), real JUnit 4.13.2, invented class names only."""
import json, os, shutil, subprocess, sys, tempfile

BR = os.path.expanduser("~/ck-h10-ci/c4/sep")
RUNNER = BR + "/runner/ck_run.py"; LISTENER = BR + "/ckrunner/ck-structured-failures.init.gradle"
GRADLE = "/opt/cktools/gradle/gradle-9.3.1/bin/gradle"; JDK = "/opt/cktools/jdk"
X = os.path.dirname(os.path.abspath(__file__)); JARS = X + "/jars"; P = X + "/proj"; GH = X + "/gh"
sys.dont_write_bytecode = True; sys.path.insert(0, BR + "/runner")

TESTS = {
 "BrokenToStringTest": '''package demo;
import org.junit.Test;
public class BrokenToStringTest {
    static class BrokenToString extends RuntimeException {
        BrokenToString() { super("message of the broken-toString exception"); }
        @Override public String toString() { throw new IllegalStateException("toString exploded"); }
    }
    @Test public void toStringThrows() { throw new BrokenToString(); }
}
''',
 "BrokenMessageTest": '''package demo;
import org.junit.Test;
public class BrokenMessageTest {
    static class BrokenMessage extends RuntimeException {
        @Override public String getMessage() { throw new IllegalStateException("getMessage exploded"); }
    }
    @Test public void getMessageThrows() { throw new BrokenMessage(); }
}
''',
 "PlainFailTest": '''package demo;
import org.junit.Test;
import static org.junit.Assert.assertEquals;
public class PlainFailTest {
    @Test public void plain() { assertEquals(2, 3); }
}
''',
}

def sh(cmd, cwd, timeout=600):
    env = dict(os.environ, JAVA_HOME=JDK, GRADLE_USER_HOME=GH, JUNIT_JARS=JARS)
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout)
    return p.returncode, p.stdout + p.stderr

if os.path.exists(P): shutil.rmtree(P)
src = P + "/src/test/java/demo"; os.makedirs(src)
for n, t in TESTS.items(): open(src + "/" + n + ".java", "w").write(t)
open(P + "/settings.gradle", "w").write("rootProject.name = 'cexp'\n")
open(P + "/build.gradle", "w").write("""plugins { id 'java' }
def jars = System.getenv('JUNIT_JARS')
dependencies { testImplementation files("$jars/junit-4.13.2.jar", "$jars/hamcrest-core-1.3.jar") }
test { useJUnit() }
""")
rc, out = sh([GRADLE, "--offline", "--no-daemon", "--console=plain", "--continue", "--no-build-cache", "-I", LISTENER, "test"], P)
print("gradle rc", rc, "| tail:", " / ".join(l for l in out.strip().splitlines()[-4:]))
RES = P + "/build/test-results/test"
print("result files:", sorted(os.listdir(RES)))
doc = json.load(open(RES + "/ck-failures.json"))
print("JSON: v=%s complete=%s no_records_for_failed_task=%s records=%d" % (doc["v"], doc["complete"], doc.get("no_records_for_failed_task"), len(doc["records"])))
def chain(n):
    while n: yield n; n = n["cause"]
for r in doc["records"]:
    f = r["failures"][0]; top = f["top"]
    print("  record %-22s kind=%s dtype=%s | dmsg=%r | xm=%r | ts=%r | top.type=%s top.message=%r partial(any node)=%s frames=%d/%d" % (
        r["test"], r["kind"], f["dtype"], f["dmsg"], f["xm"], f["ts"], top["type"], top["message"], any(n["partial"] for n in chain(top)), len(top["frames"]), top["frames_total"]))

# the production renderer, loaded as the unit suite does
SRC = open(RUNNER).read(); ns = {"__file__": RUNNER, "__name__": "ck_run_under_test"}
exec(compile(SRC.split("\ndef main")[0], "ck_run.py", "exec"), ns)
T = tempfile.mkdtemp(prefix="cexp_"); WS = T + "/ws"; TD = WS + "/app/src/test/java/demo"; os.makedirs(TD)
for n, t in TESTS.items(): open(TD + "/" + n + ".java", "w").write(t)
open(T + "/forbidden.json", "w").write('{"rev":"x","tokens":[{"token":"zzzdeny","kind":"private-fun","file":"a","reason":"t"}],"patterns":[]}')
GUARD = (set(), set(), {"zzzdeny"}, T)
def render(d, paths=None): return ns["filter_results"](d, WS, GUARD, "ref", set(), None, paths=paths)
for label, with_json in (("WITH the JSON (record path where it matches)", True), ("WITHOUT the JSON (text path: what H10 shows today)", False)):
    d = T + ("/with" if with_json else "/without"); os.makedirs(d)
    for f in os.listdir(RES):
        if f.startswith("TEST-") or (with_json and f == "ck-failures.json"): shutil.copy(RES + "/" + f, d)
    paths = []; lines = render(d, paths)[0]
    print("\n=== " + label)
    for p in paths: print("  path taken:", p)
    for l in lines: print("  |", l[:200])

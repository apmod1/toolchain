import os, shutil, subprocess, sys
X = os.path.dirname(os.path.abspath(__file__)); P = X + "/proj"; GH = X + "/gh"; JARS = X + "/jars"
GRADLE = "/opt/cktools/gradle/gradle-9.3.1/bin/gradle"; JDK = "/opt/cktools/jdk"
def run(name, extra=()):
    if os.path.exists(P): shutil.rmtree(P)
    d = P + "/src/test/java/demo"; os.makedirs(d)
    shutil.copy(X + "/tests/%s.java" % name, d)
    open(P + "/settings.gradle", "w").write("rootProject.name = 'cv'\n")
    open(P + "/build.gradle", "w").write("plugins { id 'java' }\ndef jars = System.getenv('JUNIT_JARS')\ndependencies { testImplementation files(\"$jars/junit-4.13.2.jar\", \"$jars/hamcrest-core-1.3.jar\") }\ntest { useJUnit() }\n")
    env = dict(os.environ, JAVA_HOME=JDK, GRADLE_USER_HOME=GH, JUNIT_JARS=JARS)
    cmd = [GRADLE, "--offline", "--no-daemon", "--console=plain", "--no-build-cache", "-I", X + "/probe.init.gradle"] + list(extra) + ["test"]
    try:
        p = subprocess.run(cmd, cwd=P, capture_output=True, text=True, env=env, timeout=240); rc = p.returncode; out = p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        rc = "HARNESS-TIMEOUT"; out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    print("=" * 20, name, extra, "rc", rc)
    for l in out.splitlines():
        if l.startswith("PROBE") or "Timeout" in l or "finished with" in l or "FAILED" in l or "What went wrong" in l or "exit value" in l or "Test Executor" in l: print("  " + l[:400])
    res = P + "/build/test-results/test"
    print("  results dir:", sorted(os.listdir(res)) if os.path.isdir(res) else None)
    if os.path.isdir(res):
        for f in sorted(os.listdir(res)):
            if f.endswith(".xml"): print("  XML:", " | ".join(l.strip()[:140] for l in open(res + "/" + f).read().splitlines()[:4]))
for n, e in [("PlainFailTest", ()), ("ExitTest", ()), ("HaltTest", ()), ("KillTest", ()), ("SpinTest", ("-Dck.t=25",))]:
    run(n, e)

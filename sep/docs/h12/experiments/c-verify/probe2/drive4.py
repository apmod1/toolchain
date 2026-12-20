import os, shutil, subprocess
X = os.path.dirname(os.path.abspath(__file__)); P = X + "/proj"; GH = X + "/gh"; JARS = X + "/jars"
GRADLE = "/opt/cktools/gradle/gradle-9.3.1/bin/gradle"; JDK = "/opt/cktools/jdk"
names = ["AllSuite", "FailClass", "ExitClass"]
if os.path.exists(P): shutil.rmtree(P)
d = P + "/src/test/java/demo"; os.makedirs(d); [shutil.copy(X + "/tests/%s.java" % n, d) for n in names]
open(P + "/settings.gradle", "w").write("rootProject.name = 'cv'\n")
open(P + "/build.gradle", "w").write("plugins { id 'java' }\ndef jars = System.getenv('JUNIT_JARS')\ndependencies { testImplementation files(\"$jars/junit-4.13.2.jar\", \"$jars/hamcrest-core-1.3.jar\") }\ntest { useJUnit(); include '**/AllSuite.class' }\n")
env = dict(os.environ, JAVA_HOME=JDK, GRADLE_USER_HOME=GH, JUNIT_JARS=JARS)
p = subprocess.run([GRADLE, "--offline", "--no-daemon", "--console=plain", "--no-build-cache", "-I", X + "/probe2.init.gradle", "test"], cwd=P, capture_output=True, text=True, env=env, timeout=240)
out = p.stdout + p.stderr
print("rc", p.returncode)
for l in out.splitlines():
    if l.startswith("PROBE2") or "FAILED" in l or "exit value" in l or "What went wrong" in l: print("  " + l[:520])
res = P + "/build/test-results/test"
for f in sorted(os.listdir(res)):
    if f.endswith(".xml"):
        t = open(res + "/" + f).read()
        print("XML:", f, "| tests/skipped/failures:", [l for l in t.splitlines() if "<testsuite " in l][0][:140])
        print("  testcases:", [l.strip()[:70] for l in t.splitlines() if "<testcase " in l], "| failure elements:", t.count("<failure"), "| skipped elements:", t.count("<skipped"))

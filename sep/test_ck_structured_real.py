#!/usr/bin/env python3
"""Real-Gradle checks of ckrunner/ck-structured-failures.init.gradle (H12). SLOW (about 3 minutes, 4 Gradle runs, one at a time) and it needs the
toolchain at /opt/cktools (JDK + Gradle 9.3.1) and JUnit: JUNIT_JARS=<folder with junit-4.13.2.jar and hamcrest-core-1.3.jar> (default /tmp/ck_h12r3/jars).
No network (--offline, a private GRADLE_USER_HOME under /tmp). Without the toolchain or the jars it prints SKIP and `TOTAL passed 0 / 0` and exits 0:
the hidden-home helper (run_hidden.sh) has no /opt, so this suite is run directly: python3 sep/test_ck_structured_real.py
It always runs the SHIPPED listener (-I), except in the one case that must break it on purpose (a copy whose configuration-cache flag throws).
Invented names only. Each case prints PASS/FAIL; the last line is TOTAL passed X / Y."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); FIX = HERE + "/fixtures_structured"; LISTENER = HERE + "/ckrunner/ck-structured-failures.init.gradle"
GRADLE = "/opt/cktools/gradle/gradle-9.3.1/bin/gradle"; JDK = "/opt/cktools/jdk"
JARS = os.environ.get("JUNIT_JARS", "/tmp/ck_h12r3/jars")
sys.dont_write_bytecode = True
res = []
def case(name, ok, note=""):
    res.append(bool(ok)); print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else "  " + str(note)[-500:]))
if not (os.path.exists(GRADLE) and os.path.exists(JARS + "/junit-4.13.2.jar") and os.path.exists(JARS + "/hamcrest-core-1.3.jar")):
    print("SKIP  no Gradle 9.3.1 under /opt/cktools or no JUnit jars in %s (set JUNIT_JARS)" % JARS); print("TOTAL passed 0 / 0"); sys.exit(0)

W = tempfile.mkdtemp(prefix="ck_sf_real_"); GH = W + "/gh"
def gradle(proj, args, init=LISTENER):
    env = dict(os.environ, JAVA_HOME=JDK, GRADLE_USER_HOME=GH, JUNIT_JARS=JARS)
    cmd = [GRADLE, "--offline", "--no-daemon", "--console=plain", "--continue", "--no-build-cache"] + ([] if init is None else ["-I", init]) + args
    p = subprocess.run(cmd, cwd=proj, capture_output=True, text=True, env=env, timeout=900)
    return p.returncode, p.stdout + p.stderr
def load(proj, task):
    p = "%s/build/test-results/%s/ck-failures.json" % (proj, task)
    return json.load(open(p)) if os.path.isfile(p) else None
def digest(s):
    b = re.sub(r"\r\n|\r", "\n", s).encode("utf-8"); return len(b), hashlib.sha256(b).hexdigest()
def nodes(n):
    while n: yield n; n = n["cause"]
def kept(r): return sum(len(n["frames"]) for n in nodes(r["failures"][0]["top"]))
def partial(r): return any(n["partial"] for n in nodes(r["failures"][0]["top"]))
try:
    # ---------------------------------------------------------------- A: the generator project (the committed fixtures come from it)
    A = W + "/gen"; shutil.copytree(FIX + "/gen", A)
    rc, out = gradle(A, ["test", "testBudgetFailure", "testBudgetTask"])
    T = load(A, "test"); BF = load(A, "testBudgetFailure"); BT = load(A, "testBudgetTask")
    case("A: the shipped listener wrote ck-failures.json for all three tasks and the build was not broken by it", T and BF and BT and "Could not" not in out and "ck-structured-failures" not in out and "Initialization script" not in out, out[-600:])
    R = {r["test"]: r for r in T["records"]}
    # R09 / R10: the xm text on a FRESH run
    xm = lambda t: R[t]["failures"][0]["xm"]
    case("R09: a null-message exception gives the bare class name as xm (as the XML shows)", xm("noMessage") == "java.lang.IllegalStateException", xm("noMessage"))
    case("R09: an empty message gives 'type: ' (colon and space, nothing after)", xm("emptyMessage") == "java.lang.IllegalStateException: ", repr(xm("emptyMessage")))
    case("R10: a message gives 'type: message' with the space", xm("plain") == "java.lang.AssertionError: expected 2 but was 3", xm("plain"))
    case("R10: a custom toString() is not what xm shows (type + detail message is)", xm("customToString").endswith("$1: raw message") and "CUSTOM-TOSTRING" not in xm("customToString"), xm("customToString"))
    f = R["multiline"]["failures"][0]
    case("R10: xm_len/xm_sha of a multi-line message are the length and SHA-256 of the line-end-normalised text", (f["xm_len"], f["xm_sha"]) == digest("java.lang.AssertionError: first\r\nsecond\rthird\nfourth"), (f["xm_len"], f["xm_sha"]))
    # R11: a task that has failing tests with records never carries the no-records flag
    case("R11: tasks with recorded failures do not carry no_records_for_failed_task", all("no_records_for_failed_task" not in d and d["complete"] is True for d in (T, BF, BT)), [d.get("no_records_for_failed_task") for d in (T, BF, BT)])
    # budgets on a fresh run
    RF = {r["test"]: r for r in BF["records"]}
    case("R05/R06 (fresh run): the 26 x 930 frame chain keeps exactly 20000 frames and is partial; the 4 x 930 chain keeps 3720 and is whole", kept(RF["longChain25"]) == 20000 and partial(RF["longChain25"]) and kept(RF["chain3"]) == 3720 and not partial(RF["chain3"]), [kept(r) for r in BF["records"]])
    kk = [kept(r) for r in BT["records"]]; pp = [partial(r) for r in BT["records"]]
    case("R07/R08 (fresh run): the per-task budget is exactly 60000 frames; four whole failures, then partial ones only", sum(kk) == 60000 and pp.count(False) == 4 and pp == sorted(pp), (kk, pp))
    case("R22 (fresh run): a trace of 1024 frames (the JVM cap) is kept whole and not partial; one of 320 too", not partial(R["deepFrames"]) and kept(R["deepFrames"]) == 1024 and not partial(R["manyFrames"]), None)
    case("R22 (fresh run): a trace of 1100 frames (over the 1024 cap) keeps 1024, says frames_total 1100 and is partial", partial(R["overCap"]) and kept(R["overCap"]) == 1024 and R["overCap"]["failures"][0]["top"]["frames_total"] == 1100, kept(R["overCap"]))
    # the committed fixtures equal a fresh run (the fixtures are not stale)
    committed = json.load(open(FIX + "/listener-output.json"))
    key = lambda d: sorted(d["records"], key=lambda r: (r["class"], r["test"]))
    case("A: the committed listener-output.json equals a fresh run of the shipped listener", key(committed) == key(T), None)
    def gz(p):
        import gzip; return json.loads(gzip.open(p).read().decode())
    case("A: the committed budget fixtures equal a fresh run", key(gz(FIX + "/budget/failure/ck-failures.json.gz")) == key(BF) and key(gz(FIX + "/budget/task/ck-failures.json.gz")) == key(BT), None)

    # ---------------------------------------------------------------- B: a small project: passing task, killed JVM, a write that fails
    B = W + "/mini"; src = B + "/src/test/java/demo"; os.makedirs(src)
    open(B + "/settings.gradle", "w").write("rootProject.name = 'mini'\n")
    open(B + "/build.gradle", "w").write('''plugins { id 'java' }
def jars = System.getenv('JUNIT_JARS')
dependencies { testImplementation files("$jars/junit-4.13.2.jar", "$jars/hamcrest-core-1.3.jar") }
test { enabled = false }
['OkTest', 'FailTest', 'ExitTest', 'WriteFailTest'].each { cls ->
    tasks.register('test' + cls.replace('Test', ''), Test) {
        useJUnit(); ignoreFailures = true
        testClassesDirs = sourceSets.test.output.classesDirs; classpath = sourceSets.test.runtimeClasspath
        filter { includeTestsMatching "demo.${cls}" }
    }
}
''')
    open(src + "/OkTest.java", "w").write("package demo; import org.junit.Test; public class OkTest { @Test public void passes() { } }\n")
    open(src + "/FailTest.java", "w").write("package demo; import org.junit.Test; public class FailTest { @Test public void fails() { throw new IllegalStateException(\"boom\"); } }\n")
    open(src + "/ExitTest.java", "w").write("package demo; import org.junit.Test; public class ExitTest { @Test public void exits() { System.exit(3); } }\n")
    # the test makes a NON-EMPTY folder named ck-failures.json in its own results folder, so that the listener's final rename must fail
    open(src + "/WriteFailTest.java", "w").write('package demo; import org.junit.Test; public class WriteFailTest { @Test public void blocks() { '
        'new java.io.File(System.getProperty("user.dir"), "build/test-results/testWriteFail/ck-failures.json/keep").mkdirs(); throw new IllegalStateException("after planting"); } }\n')
    rc, out = gradle(B, ["testOk", "testFail", "testExit"])
    rcw, outw = gradle(B, ["testWriteFail"])               # alone: the killed JVM of testExit would put its own errors into the log
    ok_ = load(B, "testOk"); fail_ = load(B, "testFail"); exit_ = load(B, "testExit")
    case("R11: a passing task gets a file with no records, complete, and NO no_records_for_failed_task", ok_ is not None and ok_["records"] == [] and ok_["complete"] is True and "no_records_for_failed_task" not in ok_, ok_)
    case("N1: a failing task with a record has no flag", fail_ and len(fail_["records"]) == 1 and "no_records_for_failed_task" not in fail_, fail_)
    case("N1: a test JVM that exits (System.exit) gives a file with no records AND no_records_for_failed_task true (complete stays true)", exit_ is not None and exit_["records"] == [] and exit_["complete"] is True and exit_.get("no_records_for_failed_task") is True, exit_)
    wdir = B + "/build/test-results/testWriteFail"
    case("R21: when the final rename fails, no .ck-failures-*.tmp is left", os.path.isdir(wdir) and not glob.glob(wdir + "/.ck-failures-*"), os.listdir(wdir) if os.path.isdir(wdir) else None)
    case("R21: the planted folder is still there (the move really failed) and the build was not failed by the listener", os.path.isdir(wdir + "/ck-failures.json/keep") and rcw == 0 and "BUILD SUCCESSFUL" in outw and "Could not" not in outw and "DirectoryNotEmpty" not in outw, (rcw, outw[-500:]))
    case("R21 (control): the other tasks of that run did write their files and no .ck-failures-*.tmp is left anywhere", not glob.glob(B + "/build/test-results/*/.ck-failures-*") and ok_ is not None and fail_ is not None)
    mode = oct(os.stat(B + "/build/test-results/testFail/ck-failures.json").st_mode & 0o777)
    case("the written file is rw-r--r-- (the owner of the runner must be able to read it)", mode == "0o644", mode)

    # ---------------------------------------------------------------- C: fail closed when the configuration-cache flag cannot be read (R02), and the cache on
    s = open(LISTENER).read(); a = "ccRequested = gradle.startParameter.configurationCacheRequested"
    assert s.count(a) == 1
    broken = W + "/unreadable.init.gradle"; open(broken, "w").write(s.replace(a, "ccRequested = { throw new RuntimeException('flag unreadable') }.call()"))
    C = W + "/c"; shutil.copytree(B, C, ignore=shutil.ignore_patterns("build", ".gradle"))
    rc, out = gradle(C, ["testFail"], init=broken)
    case("R02: if the flag cannot be read the listener does nothing (no file) and the build is not broken", load(C, "testFail") is None and "flag unreadable" not in out and "FAILURE: Build failed" not in out and "BUILD SUCCESSFUL" in out, out[-400:])
    rc, out = gradle(C, ["--rerun-tasks", "testFail"], init=LISTENER)
    case("R02 (control): the same project with the shipped listener does write the file", load(C, "testFail") is not None and len(load(C, "testFail")["records"]) == 1, out[-300:])
    D = W + "/d"; shutil.copytree(B, D, ignore=shutil.ignore_patterns("build", ".gradle"))
    rc, out = gradle(D, ["--configuration-cache", "testFail"])
    case("configuration cache requested: the build is not broken by the listener (no 'Could not load'), no file is written", "Could not load" not in out and "Configuration cache entry stored" in out and load(D, "testFail") is None and "BUILD SUCCESSFUL" in out, out[-500:])
finally:
    shutil.rmtree(W, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

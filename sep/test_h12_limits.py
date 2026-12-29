#!/usr/bin/env python3
"""H12 sheet 6: behaviour at the limits, fault isolation, report cases through main(),
a missing dtype key and the runner's time limit.

Programs are found only through SEP_UNDER_TEST.  Standard library only; Groovy/Java from
/opt/cktools as sheet section 1.3 says.  Output: one line per case, then the total (H4).

Optional: arguments name statement ids or case-name prefixes to run a subset (the total
then counts the selected cases only).
"""
import ctypes
import hashlib
import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

CASES = []
SUITE_TMP = None          # set in main()
TASK = ":app:testDebugUnitTest"
CLS = "com.example.agent.Probe"
MARK = "H12_SUITE_MARK"

S_TIMEOUT = ("TEST DID NOT FINISH: the tests were stopped at the time limit (20 minutes unless the "
             "project sets its own); later results are missing.")
S_EXIT = ("TEST DID NOT FINISH: the process running the tests ended early (for example System.exit or "
          "Runtime.halt); later results are missing.")
S_GENERIC = "TEST DID NOT FINISH: the test run stopped before it ended normally; later results are missing."
S_RUNNER = ("TEST DID NOT FINISH: the build was stopped at the runner's time limit; no test results were "
            "collected.")


# ---------------------------------------------------------------------------- framework

class CheckFailed(Exception):
    pass


class SetupFailed(Exception):
    pass


class UnderTestRaised(Exception):
    pass


def check(cond, msg):
    if not cond:
        raise CheckFailed(msg)


def eq(got, want, what):
    if got != want:
        raise CheckFailed("%s: expected %s, got %s" % (what, short(want), short(got)))


def short(v, n=600):
    s = repr(v)
    return s if len(s) <= n else s[:n] + "...(%d chars)" % len(s)


def case(name, limit=150):
    def deco(fn):
        CASES.append((name, fn, limit))
        return fn
    return deco


def _descendants(root):
    kids = {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % d, "rb") as f:
                st = f.read().decode("latin-1")
            ppid = int(st.rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        kids.setdefault(ppid, []).append(int(d))
    out, todo = [], [root]
    while todo:
        for k in kids.get(todo.pop(), []):
            out.append(k)
            todo.append(k)
    return out


def _stop_leftovers(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
    except OSError:
        pass
    for _ in range(3):
        left = _descendants(os.getpid())
        if not left:
            break
        for p in left:
            try:
                os.kill(p, signal.SIGKILL)
            except OSError:
                pass
        time.sleep(0.02)
        try:
            while os.waitpid(-1, os.WNOHANG)[0]:
                pass
        except ChildProcessError:
            pass


def run_guarded(fn, limit):
    """Run fn in a forked child.  Returns (ok, detail)."""
    r, w = os.pipe()
    sys.stdout.flush()
    sys.stderr.flush()
    pid = os.fork()
    if pid == 0:
        os.close(r)
        res = [False, "case did not report"]
        try:
            os.setsid()
            fn()
            res = [True, ""]
        except (CheckFailed, SetupFailed, UnderTestRaised) as e:
            res = [False, "%s: %s" % (type(e).__name__, e)]
        except BaseException as e:  # H1: includes SystemExit
            res = [False, "%s: %s\n%s" % (type(e).__name__, e, traceback.format_exc(limit=-6))]
        try:
            data = json.dumps(res).encode()
            while data:
                data = data[os.write(w, data):]
        finally:
            os._exit(0)
    os.close(w)
    buf = b""
    deadline = time.monotonic() + limit
    timed_out = False
    while True:
        left = deadline - time.monotonic()
        if left <= 0:
            timed_out = True
            break
        if select.select([r], [], [], min(left, 1.0))[0]:
            chunk = os.read(r, 65536)
            if not chunk:
                break
            buf += chunk
    os.close(r)
    if timed_out:
        for p in [pid] + _descendants(pid):   # collected while the tree is still intact
            try:
                os.kill(p, signal.SIGKILL)
            except OSError:
                pass
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    _stop_leftovers(pid)
    if timed_out:
        return False, "time limit of %s s passed" % limit
    try:
        ok, detail = json.loads(buf.decode())
    except ValueError:
        return False, "the case process died without a result"
    return ok, detail


def tmpdir(prefix="c"):
    return Path(tempfile.mkdtemp(prefix=prefix + "-", dir=SUITE_TMP))


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("SEP_", "CK_", "SB_", "GIT_"))}
    env.update({k: str(v) for k, v in extra.items()})
    return env


def sep():
    v = os.environ.get("SEP_UNDER_TEST")
    check(v, "SEP_UNDER_TEST is not set")
    p = Path(v).resolve()
    check(p.is_dir(), "SEP_UNDER_TEST is not a folder: %s" % p)
    return p


def program(rel):
    p = sep() / rel
    check(p.is_file(), "program under test is missing: %s" % p)
    return p


def run_proc(args, env, timeout, input_bytes=None, cwd=None):
    p = subprocess.Popen(args, env=env, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, start_new_session=True)
    try:
        out, err = p.communicate(input_bytes, timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.communicate()
        raise CheckFailed("subprocess did not end within %s s: %s" % (timeout, " ".join(map(str, args[-5:]))))
    return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


# ---------------------------------------------------------------------------- Groovy harness

HARNESS = r'''
import groovy.json.JsonOutput
import groovy.transform.AutoImplement
import java.lang.reflect.InvocationHandler
import java.lang.reflect.Proxy
import java.time.Duration
import org.gradle.api.Project
import org.gradle.api.Task
import org.gradle.api.logging.Logger
import org.gradle.api.provider.Property
import org.gradle.api.tasks.TaskState
import org.gradle.api.tasks.testing.*
import org.codehaus.groovy.control.CompilerConfiguration
import org.codehaus.groovy.control.customizers.ImportCustomizer

class Marker extends java.lang.AssertionError {
    Marker() { super((Object) 'h12-injected') }
    Marker(String m) { super((Object) m) }
}

class LogRec implements InvocationHandler {
    List calls = Collections.synchronizedList([])
    Map throwOn = [:]
    Logger proxy
    LogRec() { proxy = (Logger) Proxy.newProxyInstance(Logger.classLoader, [Logger] as Class[], this) }
    Object invoke(Object p, java.lang.reflect.Method m, Object[] a) {
        def n = m.name
        if (n == 'getName') return 'h12'
        if (n == 'hashCode') return 1
        if (n == 'equals') return p.is(a[0])
        if (n == 'toString') return 'h12-logger'
        if (n.startsWith('is')) return true
        def args = []
        for (x in (a == null ? [] : a)) {
            if (x instanceof Object[]) { for (y in x) args.add(y) } else args.add(x)
        }
        calls.add([name: n, args: args])
        if (throwOn[n] != null) throw throwOn[n].call()
        return null
    }
    int count(String n) { calls.findAll { it.name == n }.size() }
    List dump() {
        calls.collect { c ->
            [name: c.name,
             throwable: c.args.any { it instanceof Throwable },
             args: c.args.collect { x ->
                 x instanceof Throwable ? ('<throwable ' + x.getClass().name + '> ' + H.safeMsg(x)) : String.valueOf(x) }]
        }
    }
}

@AutoImplement
class Prop implements Property<Duration> {
    Duration explicit
    Duration conv
    Closure boom
    int conventionCalls
    int thrown
    Property<Duration> convention(Duration v) {
        conventionCalls++
        if (boom != null) { thrown++; throw boom.call() }
        conv = v
        return this
    }
    void set(Duration v) { explicit = v }
    Duration effective() { explicit != null ? explicit : conv }
    Duration get() { effective() }
    Duration getOrNull() { effective() }
    Duration getOrElse(Duration d) { effective() != null ? effective() : d }
    boolean isPresent() { effective() != null }
}

class Dir { File asFile }
class OutLoc {
    StubTask t
    def get() {
        if (t.outThrows > 0) { t.outThrows--; t.outFired++; throw new Marker('output location') }
        new Dir(asFile: t.outDir)
    }
}

@AutoImplement
class StubTask implements Task {
    String path
    Prop timeoutProp = new Prop()
    List listeners = []
    int addCalls
    Closure addBoom
    File outDir
    int outThrows
    int outFired
    int actionsRun
    int warns
    Logger log
    Project projectProxy
    // Task declares setProperty: without this, the generated no-op swallows every "task.x = y"
    void setProperty(String n, Object v) { getMetaClass().setProperty(this, n, v) }
    String getPath() { path }
    String getName() { path.tokenize(':')[-1] }
    Property<Duration> getTimeout() { timeoutProp }
    Logger getLogger() { log }
    Project getProject() { projectProxy }
    int compareTo(Task o) { path <=> o.path }
    void addTestListener(Object l) {
        addCalls++
        if (addBoom != null) throw addBoom.call()
        listeners.add(l)
    }
    Object getReports() { [junitXml: [outputLocation: new OutLoc(t: this)]] }
}

@AutoImplement
class StubState implements TaskState {
    Throwable failure
    Throwable getFailure() { failure }
}

class StubTaskGraph {
    List hooks = []
    void afterTask(Closure c) { hooks.add(c) }
}
class StubStartParameter {
    def cc
    boolean getConfigurationCacheRequested() {
        if (cc == 'throw') throw new Marker('configuration cache getter')
        return cc == true
    }
    boolean isConfigurationCacheRequested() { getConfigurationCacheRequested() }
}
class StubGradle {
    StubStartParameter startParameter = new StubStartParameter()
    StubTaskGraph taskGraph = new StubTaskGraph()
}
class StubColl {
    StubTasks owner
    void configureEach(Closure c) { owner.actions.add(c) }
}
class StubTasks {
    List actions = []
    StubColl withType(Class c) { new StubColl(owner: this) }
}
class StubProject {
    StubGradle gradle
    Logger logger
    StubTasks tasks = new StubTasks()
    String path = ':app'
    String name = 'app'
    StubProject getProject() { this }
}

class Desc implements TestDescriptor {
    String name
    String className
    TestDescriptor up
    boolean composite
    Closure parentBoom
    int parentFired
    String getName() { name }
    String getDisplayName() { name }
    String getClassName() { className }
    boolean isComposite() { composite }
    TestDescriptor getParent() {
        if (parentBoom != null) { parentFired++; throw parentBoom.call() }
        return up
    }
}

class Res implements TestResult {
    String rt
    List fails = []
    Closure boom
    Closure hold
    int fired
    TestResult.ResultType getResultType() { TestResult.ResultType.valueOf(rt) }
    Throwable getException() { null }
    List<Throwable> getExceptions() { [] }
    List<TestFailure> getFailures() {
        if (hold != null) hold.call()
        if (boom != null) { fired++; throw boom.call() }
        return fails
    }
    TestFailure getAssumptionFailure() { null }
    long getStartTime() { 0L }
    long getEndTime() { 1L }
    long getTestCount() { 1L }
    long getSuccessfulTestCount() { rt == 'SUCCESS' ? 1L : 0L }
    long getFailedTestCount() { rt == 'FAILURE' ? 1L : 0L }
    long getSkippedTestCount() { 0L }
}

class Det implements TestFailureDetails {
    String cls
    String msg
    String getMessage() { msg }
    String getClassName() { cls }
    String getStacktrace() { '' }
    boolean isAssertionFailure() { false }
    boolean isFileComparisonFailure() { false }
    boolean isAssumptionFailure() { false }
    byte[] getExpectedContent() { null }
    byte[] getActualContent() { null }
    String getExpected() { null }
    String getActual() { null }
}

class Fail extends TestFailure {
    Throwable raw
    Det det
    Closure rawBoom
    int rawFired
    List<TestFailure> getCauses() { [] }
    Throwable getRawFailure() {
        if (rawBoom != null) { rawFired++; throw rawBoom.call() }
        return raw
    }
    TestFailureDetails getDetails() { det }
}

class Env {
    String name
    File dir
    LogRec log = new LogRec()
    StubGradle gradle = new StubGradle()
    StubProject project
    List<StubTask> tasks = []
    String prop
    String loadStatus
    List actionStatus = []
    List calls = []
    List xml = []
    Desc root = new Desc(name: 'Gradle Test Run :app:testDebugUnitTest', composite: true)
    Map classDescs = [:]

    Env(String name, Map o = [:]) {
        this.name = name
        dir = new File(H.base, name)
        dir.mkdirs()
        gradle.startParameter.cc = o.containsKey('cc') ? o.cc : false
        prop = o.prop
        project = new StubProject(gradle: gradle, logger: log.proxy)
        def p = (Project) Proxy.newProxyInstance(Project.classLoader, [Project] as Class[],
            { px, m, a ->
                if (m.name == 'getLogger') return log.proxy
                if (m.name == 'getPath') return ':app'
                if (m.name == 'getName') return 'app'
                if (m.name == 'getProject') return px
                if (m.name == 'hashCode') return 2
                if (m.name == 'equals') return px.is(a[0])
                if (m.name == 'toString') return 'h12-project'
                return null
            } as InvocationHandler)
        def paths = o.tasks ?: [':app:testDebugUnitTest']
        paths.eachWithIndex { path, i ->
            def out = new File(dir, "t${i}/results")
            if (o.noDir) out.parentFile.mkdirs() else out.mkdirs()
            tasks.add(new StubTask(path: path, outDir: out, log: log.proxy, projectProxy: p))
        }
        H.envs[name] = this
    }

    Env load() {
        if (prop == null) System.clearProperty('ck.testTimeoutSeconds')
        else System.setProperty('ck.testTimeoutSeconds', prop)
        def cfg = new CompilerConfiguration()
        def ic = new ImportCustomizer()
        ic.addStarImports(H.imports as String[])
        cfg.addCompilationCustomizers(ic)
        def binding = new Binding()
        def pr = project
        binding.setVariable('gradle', gradle)
        binding.setVariable('allprojects', { Closure c ->
            c.delegate = pr
            c.resolveStrategy = Closure.DELEGATE_FIRST
            c.maximumNumberOfParameters > 0 ? c.call(pr) : c.call()
        })
        def shell = new GroovyShell(H.class.classLoader, binding, cfg)
        def src = H.listenerFile.getText('UTF-8')
        loadStatus = H.guard { shell.evaluate(src, 'ck_listener_under_test.groovy') }
        tasks.each { t ->
            int warnsBefore = log.count('warn')
            project.tasks.actions.each { a ->
                t.actionsRun++
                actionStatus.add(H.guard {
                    def own = (Closure) a.clone()   // as Gradle does: one delegate per task
                    own.delegate = t
                    own.resolveStrategy = Closure.DELEGATE_FIRST
                    own.maximumNumberOfParameters > 0 ? own.call(t) : own.call()
                })
            }
            t.warns = log.count('warn') - warnsBefore
        }
        return this
    }

    List listeners(int ti = 0) {
        def l = tasks[ti].listeners
        if (!l) throw new IllegalStateException('no test listener was added to the stub test task (load: ' + loadStatus + ', actions: ' + actionStatus + ')')
        return l
    }
    void step(String op, Closure c) { calls.add([op: op, status: H.guard(c)]) }

    Desc classDesc(String cls, int ti = 0) {
        def key = ti + ':' + cls
        if (!classDescs.containsKey(key)) {
            if (!classDescs.containsKey('root' + ti)) {
                classDescs['root' + ti] = true
                listeners(ti).each { l -> step('beforeSuite(root)') { l.beforeSuite(root) } }
            }
            def d = new Desc(name: cls, className: cls, up: root, composite: true)
            classDescs[key] = d
            listeners(ti).each { l -> step('beforeSuite') { l.beforeSuite(d) } }
        }
        return classDescs[key]
    }

    Desc test(String cls, String tname, List fails, Map o = [:]) {
        int ti = o.task ?: 0
        def d = new Desc(name: tname, className: cls, up: classDesc(cls, ti))
        def r = new Res(rt: 'FAILURE', fails: fails, boom: o.boom)
        listeners(ti).each { l ->
            step('beforeTest') { l.beforeTest(d) }
            step('afterTest ' + tname) { l.afterTest(d, r) }
        }
        if (o.boom != null && r.fired == 0) calls.add([op: 'getFailures fault', status: 'NOT FIRED'])
        if (!o.noxml) xml.add([task: ti, cls: cls, test: tname, fails: fails])
        return d
    }

    Res suite(String cls, List fails, Map o = [:]) {
        int ti = o.task ?: 0
        classDesc('com.example.agent.Other', ti)
        def d = new Desc(name: cls, className: cls, up: root, composite: true)
        def r = new Res(rt: 'FAILURE', fails: fails, boom: o.boom)
        d.parentBoom = o.parentBoom
        listeners(ti).each { l -> step('afterSuite ' + cls) { l.afterSuite(d, r) } }
        if (o.boom != null) H.out['suiteBoomFired_' + name] = r.fired
        if (o.parentBoom != null) H.out['parentFired_' + name] = d.parentFired
        return r
    }

    void rootAfter(String rt = 'FAILURE', int ti = 0) {
        def r = new Res(rt: rt)
        listeners(ti).each { l -> step('root afterSuite') { l.afterSuite(root, r) } }
    }

    void hook(Throwable failure, Task target = null) {
        def t = target ?: tasks[0]
        def st = new StubState(failure: failure)
        gradle.taskGraph.hooks.each { c ->
            step('afterTask') {
                int n = c.maximumNumberOfParameters
                if (n >= 2) c.call(t, st) else if (n == 1) c.call(t) else c.call()
            }
        }
    }

    File json(int ti = 0) { new File(tasks[ti].outDir, 'ck-failures.json') }
    void snap(String label, int ti = 0) {
        def f = json(ti)
        if (f.isFile()) new File(dir, "snap-${label}.json").bytes = f.bytes
    }

    Map dump() {
        [load: loadStatus, actions: actionStatus, calls: calls, logger: log.dump(),
         hooks: gradle.taskGraph.hooks.size(),
         tasks: tasks.collect { t ->
             [listeners: t.listeners.size(), addCalls: t.addCalls, outFired: t.outFired,
              actionsRun: t.actionsRun, warns: t.warns,
              conv: t.timeoutProp.conv == null ? null : t.timeoutProp.conv.toMillis(),
              timeout: t.timeoutProp.effective() == null ? null : t.timeoutProp.effective().toMillis(),
              conventionCalls: t.timeoutProp.conventionCalls, thrown: t.timeoutProp.thrown]
         },
         xml: xml.collect { x ->
             [task: x.task, cls: x.cls, test: x.test,
              fails: x.fails.collect { f -> [type: f.det.cls, msg: f.det.msg, body: H.trace(f)] }]
         }]
    }
}

class H {
    static File base
    static File listenerFile
    static List imports
    static Map out = [:]
    static Map envs = [:]

    static void init(String[] a) {
        base = new File(a[0])
        listenerFile = new File(a[1])
        imports = new File(a[2]).readLines('UTF-8').findAll { it }
    }
    static String guard(Closure c) {
        try { c.call(); return 'returned' }
        catch (Throwable t) {
            System.err.println('h12 driver: raised')
            t.printStackTrace()
            return 'raised ' + t.getClass().name
        }
    }
    static String safeMsg(Throwable t) {
        try { return t.getMessage() } catch (Throwable x) { return '<unreadable>' }
    }
    static StackTraceElement probe(int line) {
        new StackTraceElement('com.example.agent.Probe', 'works', 'Probe.kt', line)
    }
    static StackTraceElement[] frames(Object id, int n) {
        def a = new StackTraceElement[n]
        for (int j = 0; j < n; j++) a[j] = new StackTraceElement('c' + id, 'm', 'F.kt', j + 1)
        return a
    }
    static <T extends Throwable> T st(T t, List frames) {
        t.setStackTrace(frames as StackTraceElement[])
        return t
    }
    static AssertionError ae(String msg, Throwable cause = null) {
        def e = new AssertionError((Object) msg)
        e.setStackTrace([probe(5)] as StackTraceElement[])
        if (cause != null) e.initCause(cause)
        return e
    }
    static RuntimeException rt(String msg, Object id, int n = 1) {
        def e = new RuntimeException(msg)
        e.setStackTrace(frames(id, n))
        return e
    }
    static Fail fail(Throwable t, Map o = [:]) {
        def msg = o.containsKey('msg') ? o.msg : safeMsg(t)
        def cls = o.containsKey('type') ? o.type : t.getClass().name
        new Fail(raw: t, det: new Det(cls: cls, msg: msg), rawBoom: o.rawBoom)
    }
    static String trace(Fail f) {
        def fallback = "\n\tat com.example.agent.Probe.works(Probe.kt:5)\n"
        def head = f.det.msg == null ? f.det.cls : f.det.cls + ': ' + f.det.msg
        if (f.raw == null) return head + fallback
        try {
            def sw = new StringWriter()
            def pw = new PrintWriter(sw)
            f.raw.printStackTrace(pw)
            pw.flush()
            return sw.toString()
        } catch (Throwable x) {
            return 'unprintable' + fallback
        }
    }
    static Class cls(String source) {
        new GroovyClassLoader(H.class.classLoader).parseClass(source)
    }
    static void done() {
        out.envs = envs.collectEntries { k, v -> [k, v.dump()] }
        new File(base, 'h12-out.json').setText(JsonOutput.toJson(out), 'UTF-8')
        System.out.flush()
        System.exit(0)
    }
}
'''

SCRIPT_HEAD = r'''
import java.time.Duration
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import org.gradle.api.GradleException
import org.gradle.api.tasks.testing.*
H.init(args)
def out = H.out
def CLS = 'com.example.agent.Probe'
'''

GROOVY = {"error": "Groovy harness was not prepared"}


def find_java():
    p = Path("/opt/cktools/jdk")
    if p.is_dir():
        j = p / "bin" / "java"
        if j.is_file():
            return str(j)
        return None
    home = os.environ.get("JAVA_HOME")
    if home and (Path(home) / "bin" / "java").is_file():
        return str(Path(home) / "bin" / "java")
    return shutil.which("java")


def find_jars():
    spec = os.environ.get("GROOVY_JARS")
    entries = spec.split(os.pathsep) if spec else ["/opt/cktools/gradle/gradle-9.3.1/lib"]
    jars = []
    for e in entries:
        if not e:
            continue
        p = Path(e)
        if p.is_dir():
            jars += sorted(p.glob("*.jar")) + sorted((p / "plugins").glob("*.jar"))
        elif p.is_file():
            jars.append(p)
    return [str(j) for j in jars]


def prepare_groovy():
    """Compile the stub harness once.  A failure is kept and fails every listener case."""
    global GROOVY
    try:
        java = find_java()
        if not java:
            raise SetupFailed("no Java found (/opt/cktools/jdk, JAVA_HOME, PATH)")
        jars = find_jars()
        if not jars:
            raise SetupFailed("no Groovy/Gradle jars found")
        imports = []
        for j in jars:
            if "runtime-api-info" in os.path.basename(j):
                with zipfile.ZipFile(j) as z:
                    text = z.read("default-imports.txt").decode()
                imports = sorted(set(re.findall(r"import\s+([\w.]+)\.\*", text)))
        if not imports:
            imports = ["org.gradle.api", "org.gradle.api.tasks", "org.gradle.api.tasks.testing",
                       "org.gradle.api.logging"]
        d = tmpdir("harness")
        (d / "Harness.groovy").write_text(HARNESS, encoding="utf-8")
        (d / "imports.txt").write_text("\n".join(imports) + "\n", encoding="utf-8")
        (d / "classes").mkdir()
        cp = os.pathsep.join(jars)
        rc, out, err = run_proc([java, "-Dfile.encoding=UTF-8", "-cp", cp,
                                 "org.codehaus.groovy.tools.FileSystemCompiler", "--encoding", "UTF-8",
                                 "-d", str(d / "classes"), str(d / "Harness.groovy")],
                                clean_env(), 240, cwd=str(d))
        if rc != 0:
            raise SetupFailed("the Groovy harness does not compile:\n" + (out + err)[-3000:])
        GROOVY = {"java": java, "cp": str(d / "classes") + os.pathsep + cp,
                  "imports": str(d / "imports.txt")}
    except BaseException as e:
        GROOVY = {"error": "%s: %s" % (type(e).__name__, e)}


class G:
    """Result of one Groovy driver run."""

    def __init__(self, base, out, stderr):
        self.base, self.out, self.stderr = base, out, stderr

    def env(self, name):
        check(name in self.out["envs"], "driver returned no run '%s'" % name)
        return self.out["envs"][name]

    def results(self, name, ti=0):
        return self.base / name / ("t%d" % ti) / "results"

    def has_json(self, name, ti=0):
        return (self.results(name, ti) / "ck-failures.json").is_file()

    def json_path(self, name, ti=0):
        p = self.results(name, ti) / "ck-failures.json"
        check(p.is_file(), "run '%s': no ck-failures.json was written%s" % (name, self.hint()))
        return p

    def doc(self, name, ti=0):
        return json.loads(self.json_path(name, ti).read_bytes().decode("utf-8"))

    def snap(self, name, label):
        p = self.base / name / ("snap-%s.json" % label)
        check(p.is_file(), "run '%s': no file at snapshot '%s'%s" % (name, label, self.hint()))
        return json.loads(p.read_bytes().decode("utf-8"))

    def hint(self):
        s = self.stderr.strip()
        return ("\nstderr tail:\n" + s[-1500:]) if s else ""

    def returned(self, *names):
        """Every load, configuration action and callback returned normally."""
        for n in (names or self.out["envs"]):
            e = self.env(n)
            eq(e["load"], "returned", "run '%s': evaluating the listener%s" % (n, self.hint()))
            for a in e["actions"]:
                eq(a, "returned", "run '%s': configuration action%s" % (n, self.hint()))
            bad = [c for c in e["calls"] if c["status"] != "returned"]
            check(not bad, "run '%s': callbacks did not return: %s%s" % (n, short(bad[:5]), self.hint()))


def groovy(body, timeout=120):
    check("error" not in GROOVY, GROOVY.get("error"))
    listener = program("ckrunner/ck-structured-failures.init.gradle")
    d = tmpdir("g")
    base = d / "runs"
    base.mkdir()
    (d / "drv").mkdir()
    script = d / "drv" / "case.groovy"
    script.write_text(SCRIPT_HEAD + body + "\nH.done()\n", encoding="utf-8")
    rc, out, err = run_proc([GROOVY["java"], "-Xmx1600m", "-Dfile.encoding=UTF-8",
                             "-Dgroovy.source.encoding=UTF-8", "-cp", GROOVY["cp"],
                             "groovy.ui.GroovyMain", "-c", "UTF-8", str(script), str(base), str(listener),
                             GROOVY["imports"]], clean_env(), timeout, cwd=str(d / "drv"))
    res = base / "h12-out.json"
    check(rc == 0 and res.is_file(), "the Groovy driver died (rc %s):\n%s" % (rc, (out + err)[-3000:]))
    return G(base, json.loads(res.read_text(encoding="utf-8")), err)


# ---------------------------------------------------------------------------- node helpers

def walk(node):
    todo = [node]
    while todo:
        n = todo.pop(0)
        if n is None:
            continue
        yield n
        todo.append(n.get("cause"))
        todo.extend(n.get("suppressed") or [])


def recs(doc, test=None):
    r = doc.get("records")
    check(isinstance(r, list), "document has no record list")
    return r if test is None else [x for x in r if x.get("test") == test]


def rec(doc, test):
    r = recs(doc, test)
    eq(len(r), 1, "number of records of test %s" % test)
    return r[0]


def top(doc, test, i=0):
    f = rec(doc, test)["failures"]
    check(len(f) > i, "test %s: failure entry %d is missing" % (test, i))
    return f[i]["top"]


def whole(node):
    return all(n.get("partial") is False and n.get("type") != "<cut>" for n in walk(node))


def some_partial(node):
    return any(n.get("partial") is True for n in walk(node))


def kept(node):
    return sum(len(n.get("frames") or []) for n in walk(node))


def flag_absent(doc, what):
    check("no_records_for_failed_task" not in doc, "%s: no_records_for_failed_task must be absent" % what)


# ---------------------------------------------------------------------------- XML and documents

def _attr(s):
    return (escape(s, {'"': "&quot;"}).replace("\r", "&#13;").replace("\n", "&#10;").replace("\t", "&#9;"))


def _xmlsafe(s):
    return "".join(c if c in "\t\n\r" or 0x20 <= ord(c) < 0xD800 or 0xE000 <= ord(c) <= 0xFFFD
                   or ord(c) >= 0x10000 else "?" for c in s)


def fx(type_, msg, body=None, tag="failure", no_type=False, message=None):
    if message is None:
        message = type_ if msg is None else "%s: %s" % (type_, msg)
    if body is None:
        body = "%s\n\tat com.example.agent.Probe.works(Probe.kt:5)\n" % message
    return {"tag": tag, "type": None if no_type else type_, "message": message, "body": body}


def xml_text(cls, cases):
    """cases: [(test name, [fx dicts])]"""
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="%s" tests="%d" failures="%d">\n'
           % (_attr(cls), len(cases), sum(1 for c in cases if c[1] and c[1] != "skipped"))]
    for name, fails in cases:
        out.append('<testcase name="%s" classname="%s">' % (_attr(name), _attr(cls)))
        if fails == "skipped":
            out.append("<skipped/>")
        else:
            for f in fails:
                t = "" if f["type"] is None else ' type="%s"' % _attr(f["type"])
                out.append('<%s message="%s"%s>%s</%s>'
                           % (f["tag"], _attr(_xmlsafe(f["message"])), t,
                              escape(_xmlsafe(f["body"])).replace("\r", "&#13;"), f["tag"]))
        out.append("</testcase>\n")
    out.append("</testsuite>\n")
    return "".join(out)


def write_xml(resdir, cases, cls=CLS, per_file=100):
    """Writes TEST-*.xml files; the order of the failures is the order of `cases`."""
    for i in range(0, max(len(cases), 1), per_file):
        name = "TEST-%s%s.xml" % (cls, "" if len(cases) <= per_file else ".p%04d" % (i // per_file))
        (resdir / name).write_text(xml_text(cls, cases[i:i + per_file]), encoding="utf-8")


def txt(key, value):
    if value is None:
        return {key: None}
    b = value.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    return {key: value, key + "_len": len(b), key + "_sha": hashlib.sha256(b).hexdigest()}


def frame(line=5, f="Probe.kt", c=CLS, m="works"):
    return {"c": c, "m": m, "f": f, "l": line}


def node(type_, msg, frames=None, cause=None, suppressed=None, partial=False, in_common=0):
    frames = [frame()] if frames is None else frames
    suppressed = suppressed or []
    n = {"type": type_}
    n.update(txt("message", msg))
    n.update({"frames": frames, "frames_total": len(frames), "in_common": in_common,
              "suppressed_total": len(suppressed), "partial": partial, "cause": cause,
              "suppressed": suppressed})
    return n


AE = "java.lang.AssertionError"


def entry(msg="boom", type_=AE, top_node=None, **over):
    full = "%s: %s" % (type_, msg)
    e = {"dtype": type_}
    e.update(txt("dmsg", msg))
    e.update(txt("xm", full))
    e.update(txt("ts", full))
    e["top"] = top_node if top_node is not None else node(type_, msg)
    e.update(over)
    return e


def record(test, entries, cls=CLS, kind="test"):
    return {"kind": kind, "class": cls, "test": test, "failures": entries}


def document(records, task=TASK, **extra):
    d = {"v": 2, "task": task, "complete": True, "records": records}
    d.update(extra)
    return d


def simple(test, msg=None, **kw):
    """(xml case, record) of an ordinary failure that matches."""
    msg = msg or ("msg of " + test)
    return (test, [fx(AE, msg, **kw)]), record(test, [entry(msg)])


def dump_json(path, doc):
    path.write_bytes(json.dumps(doc, ensure_ascii=False).encode("utf-8"))


def make_ws(extra_files=()):
    ws = tmpdir("ws")
    d = ws / "app/src/test/java/com/example/agent"
    d.mkdir(parents=True)
    (d / "Probe.kt").write_text("class Probe { fun works() {} }\n", encoding="utf-8")
    for n in extra_files:
        (d / n).write_text("class Foo\n", encoding="utf-8")
    return ws


def resdir_with(cases, doc=None, raw=None, cls=CLS):
    d = tmpdir("res")
    write_xml(d, cases, cls)
    if doc is not None:
        dump_json(d / "ck-failures.json", doc)
    if raw is not None:
        (d / "ck-failures.json").write_bytes(raw)
    return d


# ---------------------------------------------------------------------------- direct calls

WORKER = r'''
import json, os, sys, traceback
from pathlib import Path
sep = sys.argv[1]
real = os.fdopen(os.dup(1), "w", encoding="utf-8")
os.dup2(2, 1)
runner = os.path.join(sep, "runner")
sys.path.insert(0, runner)
ns = None

def load_ck():
    global ns
    if ns is None:
        path = os.path.join(runner, "ck_run.py")
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        for i, line in enumerate(lines):
            if line.startswith("def main"):
                break
        else:
            raise RuntimeError("ck_run.py has no line that starts with 'def main'")
        g = {"__file__": path, "__name__": "ck_run_h12"}
        exec(compile("\n".join(lines[:i]) + "\n", path, "exec"), g)
        ns = g
    return ns

def one(op):
    kind = op["op"]
    if kind == "filter":
        paths, stop = [], {}
        kw = {"paths": paths, "stop": stop}
        if op.get("expected_task") is not None:
            kw["expected_task"] = op["expected_task"]
        lines, run, failed, skipped = load_ck()["filter_results"](
            Path(op["resdir"]), Path(op["ws"]), None, "ref", set(), **kw)
        return {"lines": list(lines), "run": run, "failed": failed, "skipped": skipped,
                "paths": paths, "stop": stop}
    if kind == "load":
        flags = {}
        data, why = load_ck()["load_structured"](
            Path(op["resdir"]), min_mtime=op.get("min_mtime", 0), flags=flags,
            expected_task=op.get("expected_task"))
        return {"none": data is None, "why": why, "flags": flags,
                "keys": None if data is None else len(data)}
    if kind == "copy":
        import handoff
        n, rejected = handoff.copy_results(Path(op["root"]), op["rel"], Path(op["dst"]), **op.get("kw", {}))
        return {"n": n, "rejected": [str(x) for x in rejected]}
    raise ValueError(kind)

out = []
for op in json.load(sys.stdin):
    try:
        out.append({"ok": one(op)})
    except BaseException as e:
        out.append({"error": "%s: %s\n%s" % (type(e).__name__, e, traceback.format_exc(limit=-5))})
json.dump(out, real, default=str)
real.flush()
'''


def direct(ops, timeout=90):
    program("runner/ck_run.py")
    program("runner/handoff.py")
    d = tmpdir("w")
    (d / "drv").mkdir()
    w = d / "drv" / "worker.py"
    w.write_text(WORKER, encoding="utf-8")
    home = d / "home"
    home.mkdir()
    rc, out, err = run_proc([sys.executable, "-B", "-I", str(w), str(sep())],
                            clean_env(HOME=home, PYTHONDONTWRITEBYTECODE=1), timeout,
                            input_bytes=json.dumps(ops).encode(), cwd=str(d / "drv"))
    try:
        res = json.loads(out)
    except ValueError:
        raise UnderTestRaised("direct call process ended without a result (rc %s):\n%s" % (rc, err[-2000:]))
    vals = []
    for r in res:
        if "error" in r:
            raise UnderTestRaised(r["error"])
        vals.append(r["ok"])
    return vals


def op_filter(resdir, ws, expected_task=None):
    return {"op": "filter", "resdir": str(resdir), "ws": str(ws), "expected_task": expected_task}


class Rendered:
    def __init__(self, r):
        self.r = r
        self.paths = r["paths"]
        self.stop = r["stop"]
        lines = [x.lstrip() for x in r["lines"]]
        check(len(lines) % 4 == 0, "filter_results: lines do not come in groups of four: %s" % short(lines[:12]))
        self.rows = []
        for i in range(0, len(lines), 4):
            f, a, c, o = lines[i:i + 4]
            check(f.startswith("FAIL ") and a.startswith("at: ") and c.startswith("causes: ")
                  and o.startswith("omitted frames: "), "unexpected failure block: %s" % short(lines[i:i + 4]))
            self.rows.append({"at": a, "causes": c, "omitted": int(o.split(":", 1)[1])})
        eq(len(self.paths), r["failed"], "entries in paths against failed count")
        eq(len(self.rows), r["failed"], "failure blocks against failed count")

    def idx(self, test):
        hit = [i for i, p in enumerate(self.paths) if p.get("test") == test]
        eq(len(hit), 1, "entries in paths for test %s" % test)
        return hit[0]

    def path(self, test):
        p = self.paths[self.idx(test)]
        check(p.get("path") in ("structured", "text"), "path of %s is %r" % (test, p.get("path")))
        if p["path"] == "text":
            check(isinstance(p.get("why"), str) and p["why"], "text entry of %s has no reason" % test)
        return p["path"]

    def why(self, test):
        return self.paths[self.idx(test)].get("why")

    def row(self, test):
        return self.rows[self.idx(test)]

    def expect(self, **want):
        for t, p in want.items():
            eq(self.path(t), p, "path of %s (why: %r)" % (t, self.why(t)))


def render(cases, doc=None, ws=None, raw=None, expected_task=None, cls=CLS):
    d = resdir_with(cases, doc, raw, cls)
    return Rendered(direct([op_filter(d, ws or make_ws(), expected_task)])[0])


def xml_from_env(g, name, ti=0):
    cases = []
    for x in g.env(name)["xml"]:
        if x["task"] == ti:
            cases.append((x["test"], [fx(f["type"], f["msg"], body=f["body"]) for f in x["fails"]]))
    return cases


def render_listener(g, name, ti=0, cases=None, with_json=True, timeout=120):
    """Feed the listener's file to the renderer (section 1.4)."""
    d = tmpdir("feed")
    write_xml(d, cases if cases is not None else xml_from_env(g, name, ti))
    if with_json:
        shutil.copyfile(g.json_path(name, ti), d / "ck-failures.json")
    return Rendered(direct([op_filter(d, make_ws())], timeout)[0])


# ---------------------------------------------------------------------------- stub build, main()

STUB = r'''
import json, os, sys, time, shutil
with open(PLAN, encoding="utf-8") as f:
    plan = json.load(f)
role, cmd, cls, scratch, m = sys.argv[1:6]
name = os.path.basename(scratch)
with open(os.path.join(m, ("compile-" if cmd == "compile" else "build-") + name + ".log"), "w") as f:
    f.write("> Task :app:x\n" + plan["log"] + "\n")
if cmd != "compile":
    out = os.path.join(m, "results", name)
    os.makedirs(out, exist_ok=True)
    kept = {}
    for e in plan["files"]:
        p = os.path.join(out, e["name"])
        k = e["kind"]
        if k == "file":
            shutil.copyfile(e["src"], p)
            if e.get("mtime") is not None:
                os.utime(p, (e["mtime"], e["mtime"]))
            elif e.get("offset") is not None:
                t = int(time.time()) + e["offset"]
                os.utime(p, (t, t))
            kept[e["name"]] = os.stat(p).st_mtime
        elif k == "link":
            os.symlink(e["src"], p)
        elif k == "dir":
            os.mkdir(p)
        elif k == "fifo":
            os.mkfifo(p)
    with open(plan["mtimes"], "w") as f:
        json.dump(kept, f)
if plan.get("pidfile"):
    with open(plan["pidfile"], "w") as f:
        f.write(str(os.getpid()))
with open(plan["called"], "a") as f:
    f.write(role + " " + cmd + " " + cls + "\n")
time.sleep(plan.get("sleep", 0))
sys.exit(plan["exit"])
'''

RUNID = re.compile(r"ck-(?:test|code)-\d{8}T\d{6}Z(?:-\d+)?")


def java_like_fixture():
    pub = "\n".join("    fun publicOp%02d(x: Int): Int = x" % i for i in range(22))
    priv = "\n".join("    private fun hiddenStep%02d(x: Int): Int = x" % i for i in range(24))
    return "package com.example.fx\nclass VaultFacade {\n%s\n%s\n}\n" % (pub, priv)


class Build:
    """One fixture repository, roles file and set of workspaces."""

    def __init__(self, roles=("ck-test",)):
        program("sb_ws.py")
        program("runner/ck_run.py")
        d = self.dir = tmpdir("main")
        self.home, self.repo = d / "home", d / "repo"
        self.manifests, self.collected = d / "manifests", d / "collected"
        self.m, self.runs, self.locks = d / "M", d / "runs", d / "locks"
        for p in (self.home, self.repo, self.manifests, self.collected, self.m, self.runs, self.locks):
            p.mkdir()
        build_files = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew",
                       "app/build.gradle.kts"]
        files = {f: "// fixture\n" for f in build_files}
        files["app/src/main/java/com/example/fx/VaultFacade.kt"] = java_like_fixture()
        files["app/src/test/java/com/example/HiddenTest.kt"] = "class HiddenTest { fun hiddenCase() {} }\n"
        for rel, text in files.items():
            p = self.repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        genv = clean_env(HOME=self.home, GIT_CONFIG_NOSYSTEM=1, GIT_CONFIG_GLOBAL="/dev/null")
        for args in (["init", "-q"], ["add", "-A"],
                     ["-c", "user.name=h12", "-c", "user.email=h12@example.invalid", "commit", "-q", "-m", "f"],
                     ["rev-parse", "HEAD"]):
            rc, out, err = run_proc(["git", "-C", str(self.repo)] + args, genv, 60)
            if rc != 0:
                raise SetupFailed("git %s failed: %s" % (args[0], err))
        self.sha = out.strip()
        self.ws = {r: d / ("ws-" + r) for r in ("ck-test", "ck-code")}
        gitdir = str(self.repo / ".git")
        rj = {}
        for r in roles:
            ws = str(self.ws[r])
            role = {"workspace": ws, "tools": ["Read", "Write"], "read_roots": [ws], "deny": [gitdir],
                    "deny_write": [gitdir], "bash_forms": []}
            if r == "ck-test":
                role.update({"archive_paths": ["app/src/test"], "write_roots": [ws + "/app/src/test"],
                             "hidden_reads": [ws + "/app/src/test"],
                             "new_file_roots": [ws + "/app/src/test/java/com/example/agent"],
                             "modify_manifest": str(self.manifests / "ck-test.json")})
            else:
                role.update({"archive_paths": ["app/src/main"] + build_files,
                             "write_roots": [ws + "/app/src/main"]})
            rj[r] = role
        self.roles = d / "roles.json"
        self.roles.write_text(json.dumps({"roles": rj}), encoding="utf-8")
        for r in roles:
            rc, out, err = run_proc([sys.executable, "-B", str(sep() / "sb_ws.py"), "build", r, "--rev", self.sha],
                                    self.env(), 60, cwd=str(d))
            if rc != 0:
                raise SetupFailed("sb_ws.py build %s failed (rc %s): %s %s" % (r, rc, out[-800:], err[-1200:]))
        if "ck-test" in roles:
            self.agent = self.ws["ck-test"] / "app/src/test/java/com/example/agent"
            self.agent.mkdir(parents=True, exist_ok=True)
            (self.agent / "Probe.kt").write_text("class Probe { fun works() {} }\n", encoding="utf-8")
        self.n = 0

    def env(self, stub="/bin/false", limit=120):
        return clean_env(HOME=self.home, GIT_CONFIG_NOSYSTEM=1, GIT_CONFIG_GLOBAL="/dev/null",
                         PYTHONDONTWRITEBYTECODE=1, SEP_ROLES=self.roles, SEP_GIT_DIR=self.repo / ".git",
                         SEP_MANIFESTS=self.manifests, SEP_COLLECTED=self.collected, SEP_WS_ANY_DEST=1,
                         CK_RUN_M=self.m, CK_RUN_RUNS=self.runs, SB_LOCK_DIR=self.locks, CK_RUN_STUB=stub,
                         CK_RUN_TIMEOUT=limit)

    def run(self, files=(), exit=1, log=None, role="ck-test", cmd="test", sleep=0, limit=120,
            pidfile=False, wall=90):
        """files: list of dicts {name, kind, data(bytes)|src, mtime, offset}."""
        self.n += 1
        sd = self.dir / ("stub%d" % self.n)
        (sd / "content").mkdir(parents=True)
        plan_files = []
        for i, e in enumerate(files):
            e = dict(e)
            data = e.pop("data", None)
            if data is not None:
                src = sd / "content" / str(i)
                src.write_bytes(data)
                e["src"] = str(src)
            plan_files.append(e)
        plan = {"exit": exit, "log": log or ("BUILD SUCCESSFUL" if exit == 0 else "BUILD FAILED"),
                "files": plan_files, "sleep": sleep, "called": str(sd / "called"),
                "mtimes": str(sd / "mtimes.json"), "pidfile": str(sd / "pid") if pidfile else None}
        (sd / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        stub = sd / "stub.py"
        stub.write_text("#!%s -I\nPLAN = %r\n%s" % (sys.executable, str(sd / "plan.json"), STUB),
                        encoding="utf-8")
        stub.chmod(0o755)
        args = [sys.executable, "-I", "-B", str(sep() / "runner/ck_run.py"), role, cmd]
        if cmd == "test":
            args.append("Probe")
        before = set(os.listdir(self.runs))
        start = time.monotonic()
        rc, out, err = run_proc(args, self.env(stub, limit), wall, cwd=str(self.dir))
        r = Run()
        r.elapsed = time.monotonic() - start
        r.rc, r.out, r.err = rc, out, err
        r.lines = out.split("\n")
        if r.lines and r.lines[-1] == "":
            r.lines.pop()
        check("Traceback (most recent call last)" not in out + err,
              "traceback in the runner's output:\n%s\n%s" % (out[-1200:], err[-2000:]))
        check((sd / "called").is_file(), "the stub build was not called (rc %s):\n%s\n%s"
              % (rc, out[-1500:], err[-1500:]))
        new = sorted(set(os.listdir(self.runs)) - before)
        r.run_dirs = [self.runs / n for n in new if (self.runs / n).is_dir()]
        r.pid = int((sd / "pid").read_text()) if pidfile and (sd / "pid").is_file() else None
        r.mtimes = json.loads((sd / "mtimes.json").read_text()) if (sd / "mtimes.json").is_file() else {}
        return r


class Run:
    def run_dir(self):
        eq(len(self.run_dirs), 1, "number of new run folders")
        return self.run_dirs[0]

    def record(self):
        p = self.run_dir() / "record.json"
        check(p.is_file(), "no record.json in the run folder")
        return json.loads(p.read_text(encoding="utf-8"))

    def norm(self):
        return RUNID.sub("RUNID", self.out)

    def tests_line(self):
        t = [x for x in self.lines if x.startswith("TESTS:")]
        eq(len(t), 1, "number of TESTS: lines\n%s\n%s" % (self.out[-1500:], self.err[-800:]))
        return t[0]

    def counts(self):
        m = re.match(r"TESTS: run (\d+), failed (\d+), skipped (\d+)", self.tests_line())
        check(m, "unreadable TESTS: line %r" % self.tests_line())
        return tuple(int(x) for x in m.groups())

    def sentences(self):
        return [x for x in self.lines if "TEST DID NOT FINISH" in x]

    def has_build(self, prefix):
        check(any(x.startswith(prefix) for x in self.lines), "no line starting %r in:\n%s" % (prefix, self.out[-1500:]))


def jf(doc, name="ck-failures.json", **kw):
    e = {"name": name, "kind": "file", "data": json.dumps(doc, ensure_ascii=False).encode("utf-8")}
    e.update(kw)
    return e


def xf(cases, **kw):
    e = {"name": "TEST-%s.xml" % CLS, "kind": "file", "data": xml_text(CLS, cases).encode("utf-8")}
    e.update(kw)
    return e


def one_failed():
    c, r = simple("works")
    return c, r


# ============================================================================ cases

@case("H8: the guard records a raising, an exiting and an over-time dummy case as failed", 60)
def h8():
    def raises():
        raise KeyError("dummy")

    def exits():
        sys.exit(0)

    pidfile = tmpdir("h8") / "pid"

    def slow():
        p = subprocess.Popen(["sleep", "30"], start_new_session=True)
        pidfile.write_text(str(p.pid))
        time.sleep(30)

    ok, d = run_guarded(raises, 10)
    check(not ok and "KeyError" in d, "raising dummy: %r %r" % (ok, d))
    ok, d = run_guarded(exits, 10)
    check(not ok and "SystemExit" in d, "sys.exit(0) dummy: %r %r" % (ok, d))
    ok, d = run_guarded(slow, 2)
    check(not ok and "time limit" in d, "over-time dummy: %r %r" % (ok, d))
    check(not alive(int(pidfile.read_text())), "the over-time dummy's process was not stopped")
    ok, d = run_guarded(lambda: None, 10)
    check(ok, "a passing dummy was recorded as failed: %r" % d)


def alive(pid):
    try:
        with open("/proc/%d/stat" % pid, "rb") as f:
            return f.read().rsplit(b")", 1)[1].split()[0] not in (b"Z", b"X")
    except OSError:
        return False


# ---------------------------------------------------------------- A. exception graphs

def _boundary(body, whole_env, cut_env):
    g = groovy(body)
    g.returned()
    a, b = top(g.doc(whole_env), "w"), top(g.doc(cut_env), "w")
    check(whole(a), "run '%s' must be written whole; partial or cut nodes: %d" % (
        whole_env, sum(1 for n in walk(a) if n.get("partial") or n.get("type") == "<cut>")))
    check(some_partial(b), "run '%s' must have at least one partial node" % cut_env)
    return g, a, b


CHAIN = r'''
def mk = { String name, int n, boolean sup ->
    def e = new Env(name).load()
    def list = (0..<n).collect { i -> i == 0 ? H.ae('m') : H.rt('m' + i, i) }
    for (int i = 0; i < n - 1; i++) { if (sup) list[i].addSuppressed(list[i + 1]) else list[i].initCause(list[i + 1]) }
    e.test(CLS, 'w', [H.fail(list[0])])
    e.rootAfter()
}
'''


@case("G1: a cause chain of 25 exceptions is whole, 26 is partial")
def g1():
    g, a, b = _boundary(CHAIN + "mk('n25', 25, false); mk('n26', 26, false)", "n25", "n26")
    eq(len(list(walk(a))), 25, "nodes written for 25 exceptions")
    render_listener(g, "n25").expect(w="structured")
    render_listener(g, "n26").expect(w="text")


@case("G2: suppressed links count toward depth: 24 links whole, 25 partial")
def g2():
    g, a, b = _boundary(CHAIN + "mk('n25', 25, true); mk('n26', 26, true)", "n25", "n26")
    eq(len(list(walk(a))), 25, "nodes written for 25 exceptions")
    render_listener(g, "n25").expect(w="structured")
    render_listener(g, "n26").expect(w="text")


TREE = r'''
int uid = 0
def one = { -> H.rt('x', ++uid) }
def supTree = { Throwable t, List sizes ->
    sizes.each { int k ->
        def c = one(); t.addSuppressed(c)
        k.times { c.addSuppressed(one()) }
    }
    t
}
def rec = { String name, Throwable t ->
    def e = new Env(name).load()
    e.test(CLS, 'w', [H.fail(t)])
    e.rootAfter()
}
'''


@case("G3a: 300 exceptions in one failure are whole, 301 are partial")
def g3a():
    body = TREE + r'''
rec('n300', supTree(H.ae('m'), [14] * 19 + [13]))
rec('n301', supTree(H.ae('m'), [14] * 20))
'''
    g, a, b = _boundary(body, "n300", "n301")
    eq(len(list(walk(a))), 300, "nodes written for 300 exceptions")
    render_listener(g, "n300").expect(w="structured")
    render_listener(g, "n301").expect(w="text")


@case("G3b: the cause tree and the suppressed tree share the 300")
def g3b():
    body = TREE + r'''
def topTree = { -> supTree(H.ae('m'), [10] * 20) }          // 1 + 220
def causeTree = { -> supTree(one(), [5] * 20) }              // 121
def both = topTree(); both.initCause(causeTree())
rec('both', both)
def e = new Env('apart').load()
e.test(CLS, 'a', [H.fail(topTree())])
def c = causeTree()
e.test(CLS, 'b', [H.fail(c)])
e.rootAfter()
'''
    g = groovy(body)
    g.returned()
    check(some_partial(top(g.doc("both"), "w")), "1 + 220 + 121 exceptions must give a partial failure")
    d = g.doc("apart")
    check(whole(top(d, "a")) and len(list(walk(top(d, "a")))) == 221, "control: the suppressed tree alone is whole")
    check(whole(top(d, "b")) and len(list(walk(top(d, "b")))) == 121, "control: the cause tree alone is whole")
    render_listener(g, "both").expect(w="text")


@case("G4: a shared exception object without a cycle is written once")
def g4():
    body = r'''
def run = { String name, boolean shared ->
    def e = new Env(name).load()
    def t = H.ae('m')
    def a = H.rt('sh', 'S')
    def b = shared ? a : H.rt('sh', 'S')
    t.initCause(a); t.addSuppressed(b)
    e.test(CLS, 'w', [H.fail(t)])
    e.test(CLS, 'o', [H.fail(H.ae('ordinary'))])
    e.rootAfter()
}
run('shared', true); run('separate', false)
'''
    g = groovy(body)
    g.returned()
    for name, shared in (("shared", True), ("separate", False)):
        t = top(g.doc(name), "w")
        check(t.get("cause") is not None and len(t.get("suppressed") or []) == 1, name + ": both places must exist")
        places = [t["cause"], t["suppressed"][0]]
        if shared:
            cuts = [p for p in places if p.get("type") == "<cut>"]
            eq(len(cuts), 1, "shared object: number of cut places")
            eq(cuts[0].get("partial"), True, "cut node partial")
            full = [p for p in places if p.get("type") != "<cut>"][0]
            check(full.get("partial") is False and full.get("message") == "sh" and len(full["frames"]) == 1,
                  "the other place must hold the exception in full: %s" % short(full))
        else:
            for p in places:
                check(p.get("partial") is False and p.get("type") == "java.lang.RuntimeException"
                      and p.get("message") == "sh", "control: both separate objects are whole: %s" % short(p))
        render_listener(g, name).expect(w="text" if shared else "structured", o="structured")


@case("G5: sameness is object identity, not equals()")
def g5():
    body = r'''
def C = H.cls("""package com.example.agent
class EqT extends RuntimeException {
    EqT() { super('same') }
    boolean equals(Object o) { true }
    int hashCode() { 7 }
}""")
def a = H.st(C.newInstance(), [H.probe(7)])
def b = H.st(C.newInstance(), [H.probe(7)])
out.equal = a.equals(b)
out.distinct = !a.is(b)
def e = new Env('r').load()
def t = H.ae('m'); t.addSuppressed(a); t.addSuppressed(b)
e.test(CLS, 'w', [H.fail(t)])
e.rootAfter()
'''
    g = groovy(body)
    g.returned()
    check(g.out["equal"] and g.out["distinct"], "control: a.equals(b) is not true in the driver")
    t = top(g.doc("r"), "w")
    eq(len(t.get("suppressed") or []), 2, "suppressed nodes")
    for n in t["suppressed"]:
        check(n.get("partial") is False and n.get("type") == "com.example.agent.EqT", "suppressed node: %s" % short(n))
    check(whole(t), "failure is not whole")
    render_listener(g, "r").expect(w="structured")


# ---------------------------------------------------------------- B. frame budgets

BIG = r'''
int uid = 0
// the message of each exception names its real frame count
def ex = { int n -> uid++; H.rt('f' + uid + '-' + n, uid, n) }
// split total into parts of at most 1024, as even as possible
def parts = { int total, int count -> (0..<count).collect { int i -> (total.intdiv(count) + (i < total % count ? 1 : 0)) as int } }
def chain = { List sizes ->
    def list = sizes.collect { ex(it as int) }
    for (int i = 0; i < list.size() - 1; i++) list[i].initCause(list[i + 1])
    list[0]
}
def chainTotal = { int total -> chain(parts(total, Math.max(1, (total + 1023).intdiv(1024)))) }
def supTotal = { int total, int count ->
    def p = parts(total, count)
    def t = ex(p[0])
    p.drop(1).each { t.addSuppressed(ex(it)) }
    t
}
def mixed = { int total, int links, int sups ->
    int half = total.intdiv(2)
    def t = chain(parts(half, links))
    parts(total - half, sups).each { t.addSuppressed(ex(it)) }
    t
}
def rec1 = { String name, Throwable t ->
    def e = new Env(name).load()
    e.test(CLS, 'w', [H.fail(t)])
    e.rootAfter()
}
'''


def budget_common(doc, tests=None):
    """Common rule of G6-G8: partial iff some node holds fewer frames than frames_total."""
    eq(doc.get("complete"), True, "complete")
    for r in recs(doc):
        for f in r["failures"]:
            nodes = list(walk(f["top"]))
            fewer = any(len(n["frames"]) < n["frames_total"] for n in nodes)
            eq(any(n["partial"] for n in nodes), fewer, "%s: some node partial (against frames cut)" % r["test"])
            for n in nodes:
                m = re.fullmatch(r"f\d+-(\d+)", str(n.get("message")))
                check(m, "%s: a node that is none of the recorded exceptions (type %r, message %s)"
                      % (r["test"], n.get("type"), short(n.get("message"), 80)))
                eq(n.get("frames_total"), int(m.group(1)), "%s: frames_total of exception %s"
                   % (r["test"], n["message"]))


def totals_real(doc, test, sizes_total):
    eq(sum(n["frames_total"] for n in walk(top(doc, test))), sizes_total, "%s: sum of frames_total" % test)


def measure_k():
    g = groovy(BIG + "rec1('big', chainTotal(24576))")
    g.returned()
    d = g.doc("big")
    budget_common(d)
    t = top(d, "w")
    check(some_partial(t), "the clearly oversized failure has no partial node (nothing was cut)")
    check(not any(n["type"] == "<cut>" for n in walk(t)), "the oversized failure must have no <cut> node")
    totals_real(d, "w", 24576)
    k = kept(t)
    check(k > 0, "no frame was kept, so a failure with K frames cannot be built")
    render_listener(g, "big").expect(w="text")
    return k


@case("G6: a failure with exactly K frames is whole, K+1 obeys the common rule", 180)
def g6():
    k = measure_k()
    g = groovy(BIG + "rec1('k', chainTotal(%d)); rec1('k1', chainTotal(%d))" % (k, k + 1))
    g.returned()
    for name, total in (("k", k), ("k1", k + 1)):
        d = g.doc(name)
        budget_common(d)
        totals_real(d, "w", total)
    check(whole(top(g.doc("k"), "w")), "the failure with exactly K frames is not whole")
    render_listener(g, "k").expect(w="structured")


def _g7(shape, k):
    big = k + 1000

    def need(frames):
        return max(2, (frames + 1023) // 1024)   # exceptions of at most 1,024 frames each

    if shape == "a":
        n = need(big)
        check(n <= 21, "set-up: the shape cannot be built (more than 20 suppressed exceptions needed)")
        mk = lambda total: "supTotal(%d, %d)" % (total, n)
    else:
        links, sups = need(big // 2), need(big - big // 2)
        check(links <= 25 and sups <= 20,
              "set-up: the shape cannot be built (more than 25 links or 20 suppressed exceptions needed)")
        mk = lambda total: "mixed(%d, %d, %d)" % (total, links, sups)
    g = groovy(BIG + "rec1('over', %s); rec1('at', %s)" % (mk(big), mk(k)))
    g.returned()
    for name, total in (("over", big), ("at", k)):
        d = g.doc(name)
        budget_common(d)
        totals_real(d, "w", total)
    check(some_partial(top(g.doc("over"), "w")), "more than K frames spread over the failure: not partial")
    check(whole(top(g.doc("at"), "w")), "control: exactly K frames in the same shape is not whole")
    render_listener(g, "over").expect(w="text")
    render_listener(g, "at").expect(w="structured")


@case("G7a: top exception and suppressed exceptions share one failure budget", 220)
def g7a():
    _g7("a", measure_k())


@case("G7b: cause chain and suppressed exceptions share one failure budget", 220)
def g7b():
    _g7("b", measure_k())


@case("G8a: two failures of three quarters of K in one task are both whole", 220)
def g8a():
    q = measure_k() * 3 // 4
    g = groovy(BIG + r'''
def e = new Env('r').load()
e.test(CLS, 'a', [H.fail(chainTotal(%d))])
e.test(CLS, 'b', [H.fail(chainTotal(%d))])
e.rootAfter()
rec1('alone', chainTotal(%d))
''' % (q, q, q))
    g.returned()
    d = g.doc("r")
    budget_common(d)
    budget_common(g.doc("alone"))
    totals_real(g.doc("alone"), "w", q)
    for t in ("a", "b"):
        totals_real(d, t, q)
    check(whole(top(g.doc("alone"), "w")), "control: the failure alone is not whole")
    for t in ("a", "b"):
        check(whole(top(d, t)), "failure %s is not whole" % t)
    render_listener(g, "r").expect(a="structured", b="structured")


@case("G8b: ten small failures, then three quarters of K, are all whole", 220)
def g8b():
    q = measure_k() * 3 // 4
    g = groovy(BIG + r'''
def e = new Env('r').load()
10.times { e.test(CLS, 's' + it, [H.fail(ex(3))]) }
e.test(CLS, 'b', [H.fail(chainTotal(%d))])
e.rootAfter()
''' % q)
    g.returned()
    d = g.doc("r")
    budget_common(d)
    eq(len(recs(d)), 11, "records")
    for i in range(10):
        totals_real(d, "s%d" % i, 3)
    totals_real(d, "b", q)
    r = render_listener(g, "r")
    for t in ["s%d" % i for i in range(10)] + ["b"]:
        check(whole(top(d, t)), "failure %s is not whole" % t)
        r.expect(**{t: "structured"})


@case("G8c: a second task starts with a fresh budget after the first used up its own", 220)
def g8c():
    q = measure_k() * 3 // 4
    g = groovy(BIG + r'''
def e = new Env('r', [tasks: [':app:testDebugUnitTest', ':app:testReleaseUnitTest']]).load()
4.times { e.test(CLS, 'big' + it, [H.fail(chainTotal(24576))], [noxml: true]) }
e.test(CLS, 'late', [H.fail(chainTotal(%d))])
e.rootAfter('FAILURE', 0)
e.test(CLS, 'second', [H.fail(chainTotal(%d))], [task: 1])
e.rootAfter('FAILURE', 1)
''' % (q, q))
    g.returned()
    d0, d1 = g.doc("r", 0), g.doc("r", 1)
    budget_common(d0)
    budget_common(d1)
    for i in range(4):
        totals_real(d0, "big%d" % i, 24576)
    totals_real(d0, "late", q)
    totals_real(d1, "second", q)
    check(some_partial(top(d0, "late")), "set-up: the first task did not use up its budget")
    check(whole(top(d1, "second")), "the failure in the second task is not whole")


@case("G56: exactly 20,000 frames per failure are whole, 20,001 are partial", 200)
def g56():
    body = BIG + r'''
rec1('n', supTotal(20000, 20))
def t = ex(1000); 19.times { t.addSuppressed(ex(it == 7 ? 1001 : 1000)) }
rec1('n1', t)
'''
    g = groovy(body)
    g.returned()
    for name, total in (("n", 20000), ("n1", 20001)):
        d = g.doc(name)
        eq(d.get("complete"), True, name + ": complete")
        for n in walk(top(d, "w")):
            check(n["frames_total"] in (1000, 1001), "%s: frames_total %r is not the real count" % (name, n["frames_total"]))
        totals_real(d, "w", total)
    check(whole(top(g.doc("n"), "w")), "20,000 frames are not whole")
    eq(kept(top(g.doc("n"), "w")), 20000, "frames kept of 20,000")
    check(some_partial(top(g.doc("n1"), "w")), "20,001 frames: no partial node")
    render_listener(g, "n").expect(w="structured")
    render_listener(g, "n1").expect(w="text")


@case("G57: exactly 60,000 frames per task are whole, the next frame is cut", 260)
def g57():
    body = BIG + r'''
def big = { int last -> chain([1000] * 14 + [last]) }
def run = { String name, int fourth ->
    def e = new Env(name).load()
    3.times { e.test(CLS, 'f' + it, [H.fail(big(1000))]) }
    e.test(CLS, 'f3', [H.fail(big(fourth))])
    e.test(CLS, 'f4', [H.fail(ex(1))])
    e.rootAfter()
}
run('full', 1000); run('less', 999)
'''
    g = groovy(body, 180)
    g.returned()
    full, less = g.doc("full"), g.doc("less")
    for d, fourth in ((full, 15000), (less, 14999)):
        eq(d.get("complete"), True, "complete")
        for i in range(4):
            totals_real(d, "f%d" % i, 15000 if i < 3 else fourth)
    for i in range(4):
        check(whole(top(full, "f%d" % i)), "failure f%d of 15,000 frames is not whole" % i)
    fifth = top(full, "f4")
    eq(fifth.get("partial"), True, "fifth failure partial")
    eq(fifth.get("frames_total"), 1, "fifth failure frames_total")
    for i in range(5):
        check(whole(top(less, "f%d" % i)), "control: failure f%d is not whole" % i)
    render_listener(g, "full").expect(f0="structured", f1="structured", f2="structured", f3="structured", f4="text")
    r = render_listener(g, "less")
    for i in range(5):
        r.expect(**{"f%d" % i: "structured"})


# ---------------------------------------------------------------- C. throwing getters

def _g9(getter):
    if getter == "getSuppressed":
        source = r'''
def C = H.cls("""package com.example.agent
class Sup extends AssertionError {
    Sup() { super((Object) 'g9 message') }
}""")
def mk = { Closure boom, List hits ->
    C.metaClass.getSuppressed = { -> hits[0]++; throw boom.call() }
    C.newInstance()
}
'''
    else:
        source = r'''
def C = H.cls("""package com.example.agent
class Thr extends AssertionError {
    String mode; Closure boom; List hits
    Thr() { super() }
    String getMessage() { if (mode == 'getMessage') { hits[0]++; throw boom.call() }; return 'g9 message' }
    StackTraceElement[] getStackTrace() { if (mode == 'getStackTrace') { hits[0]++; throw boom.call() }; return super.getStackTrace() }
    Throwable getCause() { if (mode == 'getCause') { hits[0]++; throw boom.call() }; return super.getCause() }
}""")
def mk = { Closure boom, List hits ->
    def t = C.newInstance(); t.mode = '%s'; t.boom = boom; t.hits = hits; t
}
''' % getter
    body = source + r'''
def run = { String name, Closure boom ->
    def e = new Env(name).load()
    def hits = [0]
    def t = mk(boom, hits)
    H.st(t, [H.probe(5)])
    e.test(CLS, 'w', [H.fail(t, [msg: 'g9 message'])])
    out['hits_' + name] = hits[0]
    e.test(CLS, 'o', [H.fail(H.ae('ordinary'))])
    e.rootAfter()
}
run('error', { -> new Marker() })
run('runtime', { -> new IllegalStateException('h12') })
'''
    g = groovy(body)
    g.returned()
    for name in ("error", "runtime"):
        check(g.out["hits_" + name] >= 1, "%s: the injected %s override did not fire" % (name, getter))
        d = g.doc(name)
        eq(len(recs(d)), 2, name + ": records")
        eq(d.get("complete"), True, name + ": complete")
        eq(top(d, "w").get("partial"), True, name + ": node partial")
        check(whole(top(d, "o")), name + ": the ordinary failure is not whole")
        render_listener(g, name).expect(w="text", o="structured")


for _getter in ("getMessage", "getStackTrace", "getCause", "getSuppressed"):
    case("G9 %s: a throwing %s costs only that node" % (_getter, _getter))(
        (lambda x: lambda: _g9(x))(_getter))


@case("G10: a throwing toString gives ts null and leaves the node whole")
def g10():
    body = r'''
def C = H.cls("""package com.example.agent
class Ts extends AssertionError {
    Closure boom; List hits
    Ts() { super((Object) 'm') }
    String toString() { if (boom != null) { hits[0]++; throw boom.call() }; return 'com.example.agent.Ts: m' }
}""")
def run = { String name, Closure boom ->
    def e = new Env(name).load()
    def hits = [0]
    def t = C.newInstance(); t.boom = boom; t.hits = hits
    H.st(t, [H.probe(5)])
    e.test(CLS, 'w', [H.fail(t)])
    out['hits_' + name] = hits[0]
    e.rootAfter()
}
run('bad', { -> new Marker() })
run('good', null)
'''
    g = groovy(body)
    g.returned()
    check(g.out["hits_bad"] >= 1, "the throwing toString was not called")
    d = g.doc("bad")
    f = rec(d, "w")["failures"][0]
    check("ts" in f and f["ts"] is None, "ts must be null: %s" % short(f.get("ts")))
    eq(f["top"].get("partial"), False, "node partial")
    eq(d.get("complete"), True, "complete")
    check(rec(g.doc("good"), "w")["failures"][0].get("ts") is not None, "control: ts is null with a working toString")
    render_listener(g, "bad").expect(w="structured")


def _lost_callback(call_bad, call_good, good_kind):
    body = r'''
def run = { String name, boolean bad ->
    def e = new Env(name).load()
    e.classDesc(CLS)
    if (bad) { %s } else { %s }
    e.rootAfter('FAILURE')
}
run('bad', true); run('good', false)
''' % (call_bad, call_good)
    g = groovy(body)
    g.returned("good")
    g.returned("bad")
    d = g.doc("bad")
    eq(d.get("complete"), False, "complete after the lost callback")
    flag_absent(d, "after the loss")
    c = g.doc("good")
    eq(c.get("complete"), True, "control: complete")
    eq(len(recs(c)), 1, "control: records")
    eq(recs(c)[0].get("kind"), good_kind, "control: record kind")
    return g


@case("G11: a throwing getFailures in afterTest gives complete false")
def g11():
    g = _lost_callback("e.test(CLS, 'w', [H.fail(H.ae('m'))], [boom: { -> new Marker() }])",
                       "e.test(CLS, 'w', [H.fail(H.ae('m'))])", "test")
    check(all(c["status"] != "NOT FIRED" for c in g.env("bad")["calls"]), "the getFailures fault did not fire")


@case("G12: a throwing getFailures of a failing suite gives complete false")
def g12():
    g = _lost_callback("e.suite(CLS, [H.fail(H.ae('m'))], [boom: { -> new Marker() }])",
                       "e.suite(CLS, [H.fail(H.ae('m'))])", "suite")
    check(g.out["suiteBoomFired_bad"] >= 1, "the getFailures fault did not fire")


@case("G13: a throwing getParent gives complete false and keeps the earlier record")
def g13():
    body = r'''
def run = { String name, boolean bad ->
    def e = new Env(name).load()
    e.test(CLS, 'w', [H.fail(H.ae('m'))])
    e.suite('com.example.agent.Suite', [H.fail(H.ae('s'))], bad ? [parentBoom: { -> new Marker() }] : [:])
    e.rootAfter()
}
run('bad', true); run('good', false)
'''
    g = groovy(body)
    g.returned()
    check(g.out["parentFired_bad"] >= 1, "getParent was not called, the fault did not fire")
    d, c = g.doc("bad"), g.doc("good")
    eq(d.get("complete"), False, "complete")
    eq(c.get("complete"), True, "control: complete")
    eq(rec(d, "w"), rec(c, "w"), "the record made earlier")


@case("G14: a null stack element is left out and does not cost the record")
def g14():
    body = r'''
def C = H.cls("""package com.example.agent
class Nul extends AssertionError {
    boolean withNull; List hits = [0]
    Nul() { super((Object) 'm') }
    StackTraceElement[] getStackTrace() {
        def f = new StackTraceElement('com.example.agent.Probe', 'works', 'Probe.kt', 5)
        hits[0]++
        def a = new StackTraceElement[withNull ? 2 : 1]
        a[0] = f
        return a
    }
}""")
def run = { String name, boolean withNull ->
    def e = new Env(name).load()
    def t = C.newInstance(); t.withNull = withNull
    H.st(t, [H.probe(5)])
    e.test(CLS, 'w', [H.fail(t)])
    out['hits_' + name] = t.hits[0]
    e.test(CLS, 'o', [H.fail(H.ae('ordinary'))])
    e.rootAfter()
}
run('nul', true); run('plain', false)
'''
    g = groovy(body)
    g.returned()
    check(g.out["hits_nul"] >= 1, "the overridden getStackTrace was not called")
    d = g.doc("nul")
    t = top(d, "w")
    eq(len(t["frames"]), 1, "frames without the null")
    check(t["frames"][0] is not None and t["frames"][0].get("f") == "Probe.kt", "the kept frame: %s" % short(t["frames"]))
    eq(t.get("partial"), True, "node partial")
    eq(d.get("complete"), True, "complete")
    render_listener(g, "nul").expect(w="text", o="structured")
    check(whole(top(g.doc("plain"), "w")), "control: [frame] is not whole")
    render_listener(g, "plain").expect(w="structured", o="structured")


@case("G15: a class-name lookup whose result throws does not cost the record")
def g15():
    body = r'''
def C = H.cls("""package com.example.agent
class Stand extends AssertionError {
    Closure impl; List hits = [0]
    Stand() { super((Object) 'm') }
    def getExceptionClassName() { hits[0]++; return impl.call() }
}""")
def run = { String name, Closure impl ->
    def e = new Env(name).load()
    def t = C.newInstance(); t.impl = impl
    H.st(t, [H.probe(5)])
    e.test(CLS, 'w', [H.fail(t)])
    out['hits_' + name] = t.hits[0]
    e.rootAfter()
}
run('bad', { -> new Object() { String toString() { throw new Marker() } } })
run('good', { -> 'com.example.agent.Named' })
'''
    g = groovy(body)
    g.returned()
    for n in ("bad", "good"):
        check(g.out["hits_" + n] >= 1, n + ": getExceptionClassName was not called")
    d = g.doc("bad")
    eq(d.get("complete"), True, "complete")
    eq(top(d, "w").get("type"), "com.example.agent.Stand", "type")
    eq(top(g.doc("good"), "w").get("type"), "com.example.agent.Named", "control: type")


@case("G16: Gradle's PlaceholderException is recorded under the original class name")
def g16():
    body = r'''
def PE = Class.forName('org.gradle.internal.serialize.PlaceholderException')
def ctor = PE.getConstructor(String, String, Throwable, String, Throwable, Throwable)
def run = { String name, String original ->
    def e = new Env(name).load()
    def p = ctor.newInstance([original, 'why', null, original + ': why', null, null] as Object[])
    H.st(p, [H.probe(9)])
    e.test(CLS, 'w', [H.fail(H.ae('m', p))])
    e.rootAfter()
}
run('nopkg', 'MyCheckError')
run('pkg', 'com.example.agent.MyCheckError')
'''
    g = groovy(body)
    g.returned()
    for name, orig in (("nopkg", "MyCheckError"), ("pkg", "com.example.agent.MyCheckError")):
        c = top(g.doc(name), "w").get("cause")
        check(c is not None, name + ": no cause node")
        eq(c.get("type"), orig, name + ": cause type")
        withj = render_listener(g, name)
        without = render_listener(g, name, with_json=False)
        withj.expect(w="structured")
        if name == "nopkg":
            eq(withj.row("w")["causes"], "causes: -", "record path causes row")
            eq(without.row("w")["causes"], "causes: -", "text path causes row")
        else:
            check(withj.row("w")["causes"] != "causes: -", "control: no cause on the record path")
            check(without.row("w")["causes"] != "causes: -", "control: no cause on the text path")


def _g17(boom):
    body = r'''
def e = new Env('r', [tasks: [':app:testDebugUnitTest', ':app:testReleaseUnitTest']])
e.tasks[0].addBoom = { -> %s }
e.load()
''' % boom
    g = groovy(body)
    g.returned()
    e = g.env("r")
    check(e["tasks"][0]["addCalls"] == 1, "control: the throwing stub counted %d calls" % e["tasks"][0]["addCalls"])
    eq(e["tasks"][0]["listeners"], 0, "set-up: the injected addTestListener fault did not fire")
    check(all(t["actionsRun"] >= 1 for t in e["tasks"]), "no configuration action ran for some stub task")
    eq(e["tasks"][1]["listeners"], 1, "listeners on the other task")
    eq(e["tasks"][1]["addCalls"], 1, "addTestListener calls on the other task")


case("G17a: addTestListener throwing an Error is contained")(lambda: _g17("new Marker()"))
case("G17b: addTestListener throwing IllegalStateException is contained")(
    lambda: _g17("new IllegalStateException('h12')"))


@case("G18: a failed first write whose info log throws is contained")
def g18():
    body = r'''
def e = new Env('r').load()
e.test(CLS, 'w', [H.fail(H.ae('m'))])
def dir = e.tasks[0].outDir
dir.setWritable(false, false)
boolean writable = true
try { File.createTempFile('probe', null, dir).delete() } catch (IOException x) { writable = false }
if (writable) { dir.setWritable(true, false); assert dir.delete(); dir.text = 'not a folder' }
int before = e.log.count('info')
e.log.throwOn['info'] = { -> new Marker() }
e.rootAfter()
out.infos = e.log.count('info') - before
out.wasFile = dir.isFile()
out.listing = dir.isDirectory() ? (dir.list() as List) : []
dir.setWritable(true, false)
'''
    g = groovy(body)
    g.returned()
    check(g.out["infos"] >= 1, "logger.info was not called for the failed write")
    eq(g.out["listing"], [], "files in the unwritable results folder")
    stray = [str(p) for p in g.base.rglob("*") if p.name == "ck-failures.json" or p.name.startswith(".ck-failures-")]
    eq(stray, [], "files left behind")


# ---------------------------------------------------------------- D. complete and records

@case("G19a: a failure without an exception object is recorded with a cut node")
def g19a():
    body = r'''
def e = new Env('r').load()
e.test(CLS, 'n', [new Fail(raw: null, det: new Det(cls: 'java.lang.AssertionError', msg: 'gone'))])
e.test(CLS, 'o', [H.fail(H.ae('ordinary'))])
e.rootAfter()
def c = new Env('ctl').load()
c.test(CLS, 'n', [H.fail(H.ae('gone'))])
c.rootAfter()
'''
    g = groovy(body)
    g.returned()
    d = g.doc("r")
    eq(len(recs(d)), 2, "records")
    eq(d.get("complete"), True, "complete")
    flag_absent(d, "with records")
    f = rec(d, "n")["failures"][0]
    eq(f.get("dtype"), "java.lang.AssertionError", "dtype")
    eq(f.get("dmsg"), "gone", "dmsg")
    eq(f.get("xm"), "java.lang.AssertionError: gone", "xm")
    check("ts" in f and f["ts"] is None, "ts must be null")
    t = f["top"]
    eq((t.get("type"), t.get("partial"), t.get("message"), t.get("frames"), t.get("frames_total"), t.get("cause")),
       ("<cut>", True, None, [], 0, None), "top (type, partial, message, frames, frames_total, cause)")
    r = render_listener(g, "r")
    r.expect(n="text", o="structured")
    check(str(r.why("n")).startswith("record is partial"),
          "reason does not begin with 'record is partial': %r" % r.why("n"))
    eq(r.row("n"), render_listener(g, "r", with_json=False).row("n"), "rows against the text path")
    check(top(g.doc("ctl"), "n").get("partial") is False, "control: partial with an exception object")
    render_listener(g, "ctl").expect(n="structured")


@case("G19b: a null failure as the only failed test leaves no flag")
def g19b():
    g = groovy(r'''
def e = new Env('r').load()
e.test(CLS, 'n', [new Fail(raw: null, det: new Det(cls: 'java.lang.AssertionError', msg: 'gone'))])
e.rootAfter()
''')
    g.returned()
    d = g.doc("r")
    eq(len(recs(d)), 1, "records")
    eq(d.get("complete"), True, "complete")
    flag_absent(d, "with a record")


@case("G19c: two failures of one test stay in order; a throwing getRawFailure loses the record")
def g19c():
    g = groovy(r'''
def e = new Env('r').load()
e.test(CLS, 'n', [new Fail(raw: null, det: new Det(cls: 'java.lang.AssertionError', msg: 'same')), H.fail(H.ae('same'))])
e.rootAfter()
def c = new Env('boom').load()
def f = H.fail(H.ae('m'), [rawBoom: { -> new Marker() }])
c.test(CLS, 'w', [f], [noxml: true])
out.fired = f.rawFired
c.rootAfter()
''')
    g.returned()
    f = rec(g.doc("r"), "n")["failures"]
    eq(len(f), 2, "failure entries")
    eq([x["top"].get("type") for x in f], ["<cut>", "java.lang.AssertionError"], "order of entries")
    render_listener(g, "r").expect(n="text")
    check(g.out["fired"] >= 1, "getRawFailure was not called")
    eq(g.doc("boom").get("complete"), False, "complete with a throwing getRawFailure")


@case("G20: an empty failures list gives no record and is not a drop")
def g20():
    g = groovy(r'''
def e = new Env('empty').load()
e.test(CLS, 'w', [])
e.rootAfter()
def c = new Env('one').load()
c.test(CLS, 'w', [H.fail(H.ae('m'))])
c.rootAfter()
''')
    g.returned()
    d = g.doc("empty")
    eq(recs(d), [], "records")
    eq(d.get("complete"), True, "complete")
    eq(d.get("no_records_for_failed_task"), True, "flag")
    c = g.doc("one")
    eq(len(recs(c)), 1, "control: records")
    flag_absent(c, "control")


@case("G21: a suite without failures after 2,000 records changes nothing", 240)
def g21():
    g = groovy(r'''
def run = { String name, List fails ->
    def e = new Env(name).load()
    2000.times { i -> e.test(CLS, 't' + i, [H.fail(H.ae('m'))], [noxml: true]) }
    e.suite('com.example.agent.Suite', fails)
    e.rootAfter()
}
run('empty', [])
run('one', [H.fail(H.ae('s'))])
''', 200)
    g.returned()
    d = g.doc("empty")
    eq(d.get("complete"), True, "complete")
    eq(len(recs(d)), 2000, "records")
    eq(g.doc("one").get("complete"), False, "control: complete with one suite failure")


THREADS = r'''
def seq = { String name, Map fo ->
    def e = new Env(name).load()
    def f = H.fail(H.ae('m'), fo)
    e.test(CLS, 'w', [f], [noxml: true])
    out['fired_' + name] = f.rawFired
    e.rootAfter()
}
def race = { String name, Map fo ->
    def e = new Env(name).load()
    def l = e.listeners()[0]
    def d = new Desc(name: 'w', className: CLS, up: e.classDesc(CLS))
    def entered = new CountDownLatch(1)
    def release = new CountDownLatch(1)
    def f = H.fail(H.ae('m'), fo)
    def res = new Res(rt: 'FAILURE', fails: [f])
    res.hold = { -> entered.countDown(); release.await(60, TimeUnit.SECONDS) }
    l.beforeTest(d)
    String sa = 'did not return', sb = 'did not return'
    def a = Thread.startDaemon { sa = H.guard { l.afterTest(d, res) } }
    out['entered_' + name] = entered.await(30, TimeUnit.SECONDS)
    def b = Thread.startDaemon { sb = H.guard { l.afterSuite(e.root, new Res(rt: 'FAILURE')) } }
    long t0 = System.currentTimeMillis()
    Long since = null
    while (b.isAlive() && System.currentTimeMillis() - t0 < 2000) {
        def s = b.getState()
        if (s == Thread.State.BLOCKED || s == Thread.State.WAITING || s == Thread.State.TIMED_WAITING) {
            if (since == null) since = System.currentTimeMillis()
            if (System.currentTimeMillis() - since > 700) break
        } else since = null
        Thread.sleep(20)
    }
    release.countDown()
    a.join(60000); b.join(60000)
    out['fired_' + name] = f.rawFired
    e.calls.add([op: 'thread A', status: sa])
    e.calls.add([op: 'thread B', status: sb])
}
'''


def _g22(fo, complete, records):
    g = groovy(THREADS + "seq('seq', %s); race('race', %s)" % (fo, fo))
    g.returned()
    check(g.out["entered_race"], "thread A never reached getFailures")
    if "rawBoom" in fo:
        for name in ("seq", "race"):
            check(g.out["fired_" + name] >= 1, name + ": the throwing getRawFailure was not called")
    for name in ("seq", "race"):
        d = g.doc(name)
        eq(d.get("complete"), complete, name + ": complete")
        if records is not None:
            eq([r["test"] for r in recs(d)], records, name + ": records")
            flag_absent(d, name)
    eq(recs(g.doc("race")), recs(g.doc("seq")), "records of the two-thread and one-thread runs")


case("G22a: the root afterSuite waits for a record being made", 200)(lambda: _g22("[:]", True, ["w"]))
case("G22b: the root afterSuite sees a record that is being lost", 200)(
    lambda: _g22("[rawBoom: { -> new Marker() }]", False, None))


# ---------------------------------------------------------------- E. second write

STOP = r'''
def timeoutFailure = { -> new RuntimeException('Execution failed for task', new GradleException('Timeout has been exceeded')) }
'''


@case("G23: no write by the task hook after a failed first write")
def g23():
    g = groovy(STOP + r'''
def run = { String name, boolean bad ->
    def e = new Env(name).load()
    e.test(CLS, 'w', [H.fail(H.ae('m'))])
    if (bad) e.tasks[0].outThrows = 1
    e.rootAfter()
    out['fired_' + name] = e.tasks[0].outFired
    e.hook(timeoutFailure())
}
run('bad', true); run('good', false)
''')
    g.returned()
    eq(g.out["fired_bad"], 1, "times the output-location fault fired at the root afterSuite")
    check(not g.has_json("bad"), "ck-failures.json appeared after a failed first write")
    eq(g.doc("good").get("task_stop"), "timeout", "control: task_stop")


@case("G59: a missing output folder is not created and counts as a failed write")
def g59():
    g = groovy(r'''
def e = new Env('miss', [noDir: true]).load()
e.test(CLS, 'w', [H.fail(H.ae('m'))])
def dir = e.tasks[0].outDir
e.rootAfter()
out.exists = dir.exists()
def names = []
dir.parentFile.eachFileRecurse { names.add(it.name) }
out.listing = names
assert dir.mkdirs() || dir.isDirectory()
e.rootAfter()
def c = new Env('there').load()
c.test(CLS, 'w', [H.fail(H.ae('m'))])
c.rootAfter()
c.rootAfter()
''')
    g.returned()
    eq(g.out["exists"], False, "the missing folder exists after the first call")
    eq([n for n in g.out["listing"] if n == "ck-failures.json" or n.startswith(".ck-failures-")], [],
       "files left under the parent")
    d, c = g.doc("miss"), g.doc("there")
    eq(d.get("complete"), False, "complete after the failed write")
    flag_absent(d, "after the failed write")
    eq(c.get("complete"), True, "control: complete")
    eq(len(recs(c)), 1, "control: records")
    eq(recs(d), recs(c), "the earlier record")


@case("G24: afterTask of another task does not touch the file")
def g24():
    g = groovy(STOP + r'''
def e = new Env('r').load()
e.test(CLS, 'w', [H.fail(H.ae('m'))])
e.rootAfter()
e.snap('first')
def other = new StubTask(path: ':app:lintDebug', outDir: e.tasks[0].outDir, log: e.log.proxy)
e.hook(timeoutFailure(), other)
e.snap('other')
e.hook(timeoutFailure())
''')
    g.returned()
    a = (g.base / "r/snap-first.json")
    b = (g.base / "r/snap-other.json")
    check(a.is_file() and b.is_file(), "the file of the first write is missing")
    check(a.read_bytes() == b.read_bytes(), "the file changed after afterTask of a different task")
    check("task_stop" not in g.snap("r", "other"), "task_stop after a different task")
    eq(g.doc("r").get("task_stop"), "timeout", "control: task_stop for the test task itself")


@case("G25: the second write is built from memory of the first write")
def g25():
    g = groovy(STOP + r'''
def e = new Env('late').load()
e.test(CLS, 'T0', [H.fail(H.ae('zero'))])
e.rootAfter()
e.snap('first')
e.test(CLS, 'T1', [H.fail(H.ae('one'))])
e.hook(timeoutFailure())
def c = new Env('early').load()
c.test(CLS, 'T0', [H.fail(H.ae('zero'))])
c.test(CLS, 'T1', [H.fail(H.ae('one'))])
c.rootAfter()
''')
    g.returned()
    a, b = g.snap("late", "first"), g.doc("late")
    eq([r["test"] for r in recs(a)], ["T0"], "records of the first write")
    eq(recs(b), recs(a), "records of the second write")
    eq(b.get("task_stop"), "timeout", "task_stop")
    eq(b.get("complete"), a.get("complete"), "complete")
    render_listener(g, "late").expect(T0="structured", T1="text")
    eq(sorted(r["test"] for r in recs(g.doc("early"))), ["T0", "T1"], "control: records")


# ---------------------------------------------------------------- F. stop reason

def _stops(defs, runs):
    """runs: [(name, groovy expression for the task failure, expected task_stop or None)]"""
    body = defs + r'''
def stop = { String name, Throwable f ->
    def e = new Env(name).load()
    e.test(CLS, 'w', [H.fail(H.ae('m'))])
    e.rootAfter()
    e.hook(f)
}
''' + "".join("stop('%s', %s)\n" % (n, x) for n, x, _ in runs)
    g = groovy(body)
    g.returned()
    for name, _, want in runs:
        d = g.doc(name)
        if want is None:
            check("task_stop" not in d, "%s: task_stop must be left out, got %r" % (name, d.get("task_stop")))
        else:
            eq(d.get("task_stop"), want, "%s: task_stop" % name)
    return g


@case("G26: the superclass walk is the class and 10 superclasses")
def g26():
    defs = r'''
def src = new StringBuilder('package com.example.agent\n')
def prev = 'org.gradle.api.GradleException'
(1..11).each { i ->
    src << "class S${i} extends ${prev} { S${i}(String m) { super(m) } }\n"
    prev = 'S' + i
}
def gcl = new GroovyClassLoader(H.class.classLoader)
gcl.parseClass(src.toString())
def mk = { int n -> gcl.loadClass('com.example.agent.S' + n).newInstance(['Timeout has been exceeded'] as Object[]) }
'''
    _stops(defs, [("ten", "mk(10)", "timeout"), ("eleven", "mk(11)", "other")])


@case("G27: a null message does not end the walk")
def g27():
    _stops("", [("timeout", "new RuntimeException((String) null, new GradleException('Timeout has been exceeded'))",
                 "timeout"),
                ("ordinary", "new RuntimeException((String) null, new IllegalStateException('x'))", "other")])


THROWING = r'''
def C = H.cls("""package com.example.agent
class Link extends RuntimeException {
    boolean badMessage; boolean badCause; List hits = [0]; Closure boom
    Link(Throwable c) { super('plain', c) }
    String getMessage() { if (badMessage) { hits[0]++; throw (Throwable) boom.call() }; return super.getMessage() }
    Throwable getCause() { if (badCause) { hits[0]++; throw (Throwable) boom.call() }; return super.getCause() }
}""")
def made = [:]
def mk = { String name, boolean bm, boolean bc, Throwable cause ->
    def t = C.newInstance([cause] as Object[]); t.boom = { -> new Marker() }; t.badMessage = bm; t.badCause = bc; made[name] = t; t
}
def timeout = { -> new GradleException('Timeout has been exceeded') }
'''


def _g28(runs):
    body = THROWING + r'''
def stop = { String name, Throwable f ->
    def e = new Env(name).load()
    e.test(CLS, 'w', [H.fail(H.ae('m'))])
    e.rootAfter()
    e.hook(f)
    out['hits_' + name] = f.hits[0]
}
''' + "".join("stop('%s', mk('%s', %s, %s, %s))\n" % (n, n, m, c, x) for n, m, c, x in runs)
    g = groovy(body)
    g.returned()
    for name, *_ in runs:
        check(g.out["hits_" + name] >= 1, name + ": the throwing getter was not called")
        eq(g.doc(name).get("task_stop"), "other", name + ": task_stop")


case("G28a: a throwing getMessage of the task failure gives other")(
    lambda: _g28([("msg", "true", "false", "null")]))
case("G28b: a throwing getCause of the task failure gives other")(
    lambda: _g28([("cause", "false", "true", "null")]))
case("G28c: the walk ends at a throwing link, a timeout behind it is not seen")(
    lambda: _g28([("msg", "true", "false", "timeout()"), ("cause", "false", "true", "timeout()")]))


@case("G29: a verification failure with a throwing getMessage leaves the key out")
def g29():
    g = groovy(r'''
def C = H.cls("""package com.example.agent
class Ver extends org.gradle.api.internal.exceptions.MarkedVerificationException {
    boolean bad; int hits; Closure boom
    Ver() { super('There were failing tests') }
    String getMessage() { if (bad) { hits++; throw (Throwable) boom.call() }; return super.getMessage() }
}""")
def stop = { String name, boolean bad ->
    def t = C.newInstance(); t.boom = { -> new Marker() }; t.bad = bad
    def e = new Env(name).load()
    e.test(CLS, 'w', [H.fail(H.ae('m'))])
    e.rootAfter()
    int before = t.hits
    e.hook(t)
    out['hits_' + name] = t.hits - before
}
stop('bad', true)
stop('good', false)
''')
    g.returned()
    check(g.out["hits_bad"] >= 1, "the throwing getMessage was not called")
    for name in ("bad", "good"):
        d = g.doc(name)
        check("task_stop" not in d, "%s: task_stop must be left out, got %r" % (name, d.get("task_stop")))


# ---------------------------------------------------------------- G. total capture budget

B30 = r'''
def proc = { -> new org.gradle.process.ProcessExecutionException("x finished with non-zero exit value 1") }
def run = { String name, int n, int msgLen, int lastLen ->
    def e = new Env(name).load()
    def m = 'a' * msgLen
    for (int i = 0; i < n; i++) e.test(CLS, String.format('t%05d', i), [H.fail(H.ae(m))], [noxml: true])
    def cause = new RuntimeException('c' * lastLen); H.st(cause, [H.probe(7)])
    e.test(CLS, 'tlast', [H.fail(H.ae('top', cause))], [noxml: true])
    e.rootAfter()
    e.hook(proc())
    long size = e.json().isFile() ? e.json().length() : -1L
    e.calls.removeAll { it.status == 'returned' }
    H.envs.remove(name)
    out['calls_' + name] = e.calls
    return size
}
int msgLen = 1200
long a = 0, per = 0
for (int attempt = 0; attempt < 4; attempt++) {
    a = run('m1_' + attempt, 1, msgLen, 1000)
    per = run('m2_' + attempt, 2, msgLen, 1000) - a
    out.plusOne = run('m3_' + attempt, 1, msgLen, 1001) - a
    if (per >= 3500 && per <= 6500) break
    if (per <= 0) break
    msgLen = Math.max(100, Math.min(7500, (msgLen * 5000L).intdiv(per) as int))
}
out.per = per
out.msgLen = msgLen
if (per >= 3100 && per <= 6900 && out.plusOne == 1) {
    int n = 1 + ((5999999L - a).intdiv(per) as int)
    long s = run('probe', n, msgLen, 1000)
    int len = 1000 + (int) (5999999L - s)
    out.n = n
    out.len = len
    out.probe = s
    if (len >= 1000 && len <= 7998) {
        out.sizeExact = run('exact', n, msgLen, len)
        out.sizeOver = run('over', n, msgLen, len + 1)
    }
}
'''


@case("G30: the total budget is checked against the longest form, to the byte", 600)
def g30():
    g = groovy(B30, 560)
    o = g.out
    for k, v in o.items():
        if k.startswith("calls_"):
            eq(v, [], "callbacks that did not return in run %s" % k[6:])
    if o.get("plusOne") != 1:
        raise SetupFailed("one more letter in the cause message does not add exactly one byte: %r (per failure %r)"
                          % (o.get("plusOne"), o.get("per")))
    if "len" not in o or "sizeExact" not in o:
        raise SetupFailed("could not place the last failure at the edge: %s" % short(
            {k: o.get(k) for k in ("per", "msgLen", "n", "len", "probe")}))
    n, m, ln = o["n"], "a" * o["msgLen"], o["len"]
    if n + 1 >= 2000:
        raise SetupFailed("too many failures for the record cap: %d" % n)
    d = g.doc("exact")
    eq(d.get("complete"), True, "(a) complete (longest form 6,000,000 bytes)")
    eq(len(recs(d)), n + 1, "(a) records")
    eq(d.get("task_stop"), "process_exit", "(a) task_stop")
    size = g.json_path("exact").stat().st_size
    if size != 5999999:
        raise SetupFailed("(a) file size is %d, not 5,999,999 (the edge was not placed exactly)" % size)
    over = g.doc("over")
    eq(over.get("complete"), False, "(b) complete (longest form 6,000,001 bytes)")
    flag_absent(over, "(b)")
    eq(over.get("task_stop"), "process_exit", "(b) task_stop")
    eq(recs(over), recs(d)[:-1], "(b) earlier records")

    body = "java.lang.AssertionError: %s\n\tat com.example.agent.Probe.works(Probe.kt:5)\n" % m
    cases = [("t%05d" % i, [fx(AE, m, body=body)]) for i in range(n)]
    cbody = ("java.lang.AssertionError: top\n\tat com.example.agent.Probe.works(Probe.kt:5)\n"
             "Caused by: java.lang.RuntimeException: %s\n\tat com.example.agent.Probe.works(Probe.kt:7)\n")
    for name, length, want in (("exact", ln, "structured"), ("over", ln + 1, "text")):
        cs = cases + [("tlast", [fx(AE, "top", body=cbody % ("c" * length))])]
        r = render_listener(g, name, cases=cs, timeout=150)
        eq(len(r.paths), n + 1, "%s: entries in paths" % name)
        bad = [p for p in r.paths if p.get("path") != want]
        check(not bad, "%s: all must be %s, %d are not, first: %s" % (name, want, len(bad), short(bad[:2])))


# ---------------------------------------------------------------- H. matching

@case("G31: any failure entry of a record may match")
def g31():
    first = entry("first message", top_node=node(AE, "first message", [frame(11)]))
    second = entry("second message", top_node=node(AE, "second message", [frame(22)]))
    doc = document([record("w", [first, second])])
    r = render([("w", [fx(AE, "second message")])], doc)
    r.expect(w="structured")
    check("Probe.kt:22" in r.row("w")["at"] and "Probe.kt:11" not in r.row("w")["at"],
          "at: must show the second entry's frame: %r" % r.row("w")["at"])
    render([("w", [fx(AE, "neither message")])], doc).expect(w="text")


@case("G32a: non-ASCII node message with UTF-8 length matches")
def g32a():
    e = entry("zzz", top_node=node(AE, "héllo"))
    e.update(txt("dmsg", "zzz"))
    e.update(txt("xm", "zzz2"))
    e.update(txt("ts", "zzz3"))
    doc = document([record("w", [e])])
    render([("w", [fx(AE, "héllo")])], doc).expect(w="structured")
    render([("w", [fx(AE, "héllp")])], doc).expect(w="text")


@case("G32b: non-ASCII xm with UTF-8 length matches")
def g32b():
    e = entry("zzz", top_node=node(AE, "zzz4"))
    e.update(txt("xm", AE + ": grüße ☃"))
    e.update(txt("dmsg", "zzz"))
    e.update(txt("ts", "zzz3"))
    doc = document([record("w", [e])])
    render([("w", [fx(AE, "grüße ☃")])], doc).expect(w="structured")
    render([("w", [fx(AE, "grüßf ☃")])], doc).expect(w="text")


@case("G33: a cut stored text never breaks a match (emoji at the 8,000 edge)", 240)
def g33():
    g = groovy(r'''
def e = new Env('r').load()
def emoji = new String(Character.toChars(0x1F600))
def prefix = 'java.lang.AssertionError: '.length()
(7994..8001).each { p ->
    e.test(CLS, 'full' + p, [H.fail(H.ae('a' * (p - prefix) + emoji + 'b' * 1000))])
    e.test(CLS, 'msg' + p, [H.fail(H.ae('a' * p + emoji + 'b' * 1000))])
}
e.test(CLS, 'ascii', [H.fail(H.ae('a' * (8000 - prefix) + 'x' + 'b' * 1000))])
e.test(CLS, 'asciimsg', [H.fail(H.ae('a' * 8000 + 'x' + 'b' * 1000))])
e.test(CLS, 'differs', [H.fail(H.ae('a' * 9000))])
e.rootAfter()
''')
    g.returned()
    eq(g.doc("r").get("complete"), True, "complete")
    cases = xml_from_env(g, "r")
    cases = [(n, f) if n != "differs" else (n, [fx(AE, "a" * 8999 + "z", body=f[0]["body"])]) for n, f in cases]
    r = render_listener(g, "r", cases=cases)
    wrong = [(n, r.why(n)) for n, _ in cases if n != "differs" and r.path(n) != "structured"]
    check(not wrong, "not structured: %s" % short(wrong))
    r.expect(differs="text")


@case("G34: a failure reported with <error> uses its record")
def g34():
    top_n = node(AE, "m", [frame(5)], cause=node("java.lang.RuntimeException", "why", [frame(9)]))
    doc = document([record("w", [entry("m", top_node=top_n)])])
    body = (AE + ": m\n\tat com.example.agent.Probe.works(Probe.kt:5)\n"
            "Caused by: java.lang.RuntimeException: why\n\tat com.example.agent.Probe.works(Probe.kt:9)\n")
    a = render([("w", [fx(AE, "m", body=body, tag="error")])], doc)
    b = render([("w", [fx(AE, "m", body=body)])], doc)
    a.expect(w="structured")
    b.expect(w="structured")
    eq(a.row("w"), b.row("w"), "rows of <error> against <failure>")


@case("G35: a stored text without _len and _sha is the whole text")
def g35():
    e = {"dtype": AE, "dmsg": "q1", "xm": AE + ": abc", "ts": "q2", "top": node(AE, "q3")}
    e["top"] = {k: v for k, v in e["top"].items() if k not in ("message_len", "message_sha")}
    doc = document([record("w", [e])])
    render([("w", [fx(AE, "abcdef")])], doc).expect(w="text")
    render([("w", [fx(AE, "abc")])], doc).expect(w="structured")


def _g36(dtype_null):
    e = entry("m", top_node=node(AE, "m", [frame(33)]))
    if dtype_null:
        e["dtype"] = None
    c2, r2 = simple("o")
    doc = document([record("w", [e]), r2])
    cases = [("w", [fx(AE, "m", no_type=True)]), c2]
    r = render(cases, doc)
    r.expect(w="text", o="structured")
    eq(r.row("w"), render(cases, None).row("w"), "rows against the same XML without JSON")
    render([("w", [fx(AE, "m")]), c2], doc).expect(w="structured", o="structured")


case("G36a: an XML failure without type matches no record")(lambda: _g36(False))
case("G36b: an XML failure without type matches no record with dtype null")(lambda: _g36(True))


# ---------------------------------------------------------------- I. file shape, task

def _g37(bad_suite):
    c, r = simple("w")
    c2, r2 = simple("o")
    good = record("com.example.agent.Suite", [entry("s")], kind="suite")
    render([c, c2], document([r, r2, good])).expect(w="structured", o="structured")
    render([c, c2], document([r, r2, bad_suite])).expect(w="text", o="text")


@case("G37a: a suite record whose failures is not a list refuses the file")
def g37a():
    bad = record("com.example.agent.Suite", [], kind="suite")
    bad["failures"] = "nope"
    _g37(bad)


@case("G37b: a wrong node field type inside a suite record refuses the file")
def g37b():
    bad = record("com.example.agent.Suite", [entry("s")], kind="suite")
    bad["failures"][0]["top"]["frames_total"] = "1"
    _g37(bad)


def _g38(under_cause):
    c1, r1 = simple("w")
    c2, r2 = simple("o")

    def other(message):
        s = node("java.lang.RuntimeException", "s")
        if message is not None:
            s = {k: v for k, v in s.items() if not k.startswith("message")}
            s["message"] = message
        holder = node("java.lang.RuntimeException", "h", suppressed=[s])
        t = node(AE, "msg of o", cause=holder) if under_cause else node(AE, "msg of o", suppressed=[s])
        return record("o", [entry("msg of o", top_node=t)])

    render([c1, c2], document([r1, other(None)])).expect(w="structured", o="structured")
    r = render([c1, c2], document([r1, other(5)]))
    r.expect(w="text", o="text")


case("G38a: a number as message in a suppressed node under the top refuses the file")(lambda: _g38(False))
case("G38b: a number as message in a suppressed node under a cause refuses the file")(lambda: _g38(True))


@case("G39: what the listener writes for a chain of 28, the reader accepts")
def g39():
    g = groovy(r'''
def e = new Env('r').load()
def list = (0..<28).collect { i -> i == 0 ? H.ae('m') : H.rt('m' + i, i) }
for (int i = 0; i < 27; i++) list[i].initCause(list[i + 1])
e.test(CLS, 'w', [H.fail(list[0])])
e.test(CLS, 'o', [H.fail(H.ae('ordinary'))])
e.rootAfter()
''')
    g.returned()
    d = g.doc("r")
    eq(d.get("complete"), True, "control: complete")
    check(some_partial(top(d, "w")), "control: no partial node")
    render_listener(g, "r").expect(w="text", o="structured")


def _g55(link):
    def chain(bad):
        n = None
        for i in range(27, 0, -1):
            kw = {}
            if n is not None:
                kw = {"cause": n} if link == "cause" else {"suppressed": [n]}
            m = node(AE if i == 1 else "java.lang.RuntimeException", "deep" if i == 1 else "n%d" % i, **kw)
            if bad and i == 27:
                m = {k: v for k, v in m.items() if not k.startswith("message")}
                m["message"] = 27
            n = m
        return n

    c2, r2 = simple("o")
    cases = [("w", [fx(AE, "deep")]), c2]
    render(cases, document([record("w", [entry("deep", top_node=chain(False))]), r2])).expect(
        w="structured", o="structured")
    render(cases, document([record("w", [entry("deep", top_node=chain(True))]), r2])).expect(w="text", o="text")


case("G55a: the reader accepts 27 nodes on a cause path")(lambda: _g55("cause"))
case("G55b: the reader accepts 27 nodes on a suppressed path")(lambda: _g55("suppressed"))


@case("G40: task_stop null is unknown and the file is used (direct call)")
def g40():
    c, r = simple("w")
    ws = make_ws()
    for doc, want in ((document([r], task_stop=None), "unknown"), (document([r]), None)):
        d = resdir_with([c], doc)
        a, b = direct([{"op": "load", "resdir": str(d)}, op_filter(d, ws)])
        ren = Rendered(b)
        ren.expect(w="structured")
        check(a["none"] is False, "the file was refused: %r" % a["why"])
        if want:
            eq(a["flags"].get("task_stop"), want, "flags task_stop")
            eq(ren.stop.get("task_stop"), want, "stop task_stop")
        else:
            check("task_stop" not in a["flags"] and "task_stop" not in ren.stop,
                  "control: task_stop key without a key in the file")


@case("G40 main: task_stop null is recorded as unknown, no sentence", 200)
def g40m():
    b = Build()
    c, r = one_failed()
    x = b.run([xf([c]), jf(document([r], task_stop=None))])
    eq(x.counts(), (1, 1, 0), "counts")
    eq(x.record().get("task_stop"), "unknown", "record.json task_stop")
    x.has_build("BUILD FAILED")
    eq(x.sentences(), [], "TEST DID NOT FINISH lines")
    y = b.run([xf([c]), jf(document([r]))])
    eq(y.counts(), (1, 1, 0), "control: counts")
    y.has_build("BUILD FAILED")
    check("task_stop" not in y.record(), "control: record.json has task_stop")


@case("G41: the task name is compared as a whole")
def g41():
    c, r = simple("w")
    c2, r2 = simple("o")
    ws = make_ws()
    names = ["testDebugUnitTest", "x:app:testDebugUnitTest", ":app:testDebugUnitTest2", TASK]
    ops = [op_filter(resdir_with([c, c2], document([r, r2], task=n)), ws, TASK) for n in names]
    res = [Rendered(x) for x in direct(ops)]
    for n, x in zip(names[:-1], res):
        for t in ("w", "o"):
            eq(x.path(t), "text", "task %r, test %s" % (n, t))
    res[-1].expect(w="structured", o="structured")


@case("G42: a file refused for its task gives no stop value (direct call)")
def g42():
    c, r = simple("w")
    ws = make_ws()
    for task, ok in ((":app:other", False), (TASK, True)):
        d = resdir_with([c], document([r], task=task, task_stop="timeout", no_records_for_failed_task=True))
        a, b = direct([{"op": "load", "resdir": str(d), "expected_task": TASK}, op_filter(d, ws, TASK)])
        if ok:
            eq(a["flags"].get("task_stop"), "timeout", "control: flags")
            eq(b["stop"].get("task_stop"), "timeout", "control: stop")
            eq(a["flags"].get("no_records"), True, "control: flags no_records")
            eq(b["stop"].get("no_records"), True, "control: stop no_records")
        else:
            for k in ("task_stop", "no_records"):
                check(k not in a["flags"], "flags holds %s of a refused file" % k)
                check(k not in b["stop"], "stop holds %s of a refused file" % k)


@case("G42 main: a file refused for its task prints no sentence", 200)
def g42m():
    b = Build()
    c, r = one_failed()
    x = b.run([xf([c]), jf(document([r], task=":app:other", task_stop="timeout", no_records_for_failed_task=True))])
    eq(x.counts(), (1, 1, 0), "counts")
    x.has_build("BUILD FAILED")
    eq(x.sentences(), [], "TEST DID NOT FINISH lines")
    y = b.run([xf([c]), jf(document([r], task_stop="timeout", no_records_for_failed_task=True))])
    y.has_build("BUILD FAILED")
    eq(y.sentences(), [S_TIMEOUT], "control: sentence")


# ---------------------------------------------------------------- J. freshness, copy, rows

def copy_op(root, dst, **kw):
    return {"op": "copy", "root": str(root), "rel": "results/r", "dst": str(dst), "kw": kw}


def copy_src(cases, doc=None):
    root = tmpdir("src")
    d = root / "results" / "r"
    d.mkdir(parents=True)
    write_xml(d, cases)
    if doc is not None:
        dump_json(d / "ck-failures.json", doc)
    return root, d


@case("G43: a ck-failures.json from the same second as the bound is accepted")
def g43():
    c, r = simple("w")
    t = int(time.time()) - 100
    for age, ok in ((0, True), (1, False)):
        root, d = copy_src([c], document([r]))
        os.utime(d / "ck-failures.json", (t - age, t - age))
        dst = tmpdir("dst") / "out"
        a, b = direct([{"op": "load", "resdir": str(d), "min_mtime": t},
                       copy_op(root, dst, json_newer_than=t)])
        eq(a["none"], not ok, "load_structured refuses (file %d s older than the bound; why %r)" % (age, a["why"]))
        eq((dst / "ck-failures.json").is_file(), ok, "copied (file %d s older than the bound)" % age)
        eq("ck-failures.json" in b["rejected"], not ok, "listed as refused")
        eq(b["n"], 1, "XML files copied")


@case("G44 copy: an XML result from the epoch is copied")
def g44():
    c, _ = simple("w")
    root, d = copy_src([c])
    f = next(d.glob("TEST-*.xml"))
    os.utime(f, (0, 0))
    dst = tmpdir("dst") / "out"
    a = direct([copy_op(root, dst, newer_than=0)])[0]
    eq(a["n"], 1, "XML files copied")
    check((dst / f.name).is_file(), "the file is not in dst")


@case("G44 main: an XML result from the epoch is counted", 200)
def g44m():
    b = Build()
    c, _ = one_failed()
    a = b.run([xf([c], mtime=0)])
    eq(a.counts(), (1, 1, 0), "counts")
    eq(len([x for x in a.lines if x.lstrip().startswith("FAIL ")]), 1, "FAIL lines")
    now = b.run([xf([c])])
    eq(a.norm(), now.norm(), "report against the current-time file")


@case("G45 copy: a folder and a FIFO among the results are ignored", 60)
def g45():
    c, _ = simple("w")
    root, d = copy_src([c])
    (d / "TEST-dir.xml").mkdir()
    os.mkfifo(d / "TEST-fifo.xml")
    dst = tmpdir("dst") / "out"
    a = direct([copy_op(root, dst)], timeout=30)[0]
    eq(a["n"], 1, "XML files copied")
    eq(sorted(os.listdir(dst)), ["TEST-%s.xml" % CLS], "files in dst")


@case("G45 main: a folder and a FIFO among the results do not change the report", 200)
def g45m():
    b = Build()
    c, _ = one_failed()
    a = b.run([xf([c]), {"name": "TEST-dir.xml", "kind": "dir"}, {"name": "TEST-fifo.xml", "kind": "fifo"}],
              wall=40)
    eq(a.counts(), (1, 1, 0), "counts")
    g = b.run([xf([c])])
    eq(a.norm(), g.norm(), "report against the good file only")


@case("G46: failure_paths has one entry per failed test", 200)
def g46():
    b = Build()
    c1, r1 = simple("works")
    c2, _ = simple("other")
    a = b.run([xf([c1, c2]), jf(document([r1]))])
    _, failed, _ = a.counts()
    fp = a.record().get("failure_paths")
    check(isinstance(fp, list), "no failure_paths in record.json")
    eq(len(fp), failed, "entries against the failed count")
    eq(len(fp), 2, "entries")
    eq(sorted(x.get("path") for x in fp), ["structured", "text"], "paths")
    check([x for x in fp if x["path"] == "text"][0].get("why"), "the text entry has no reason")


@case("G47: a frame in Foo(1).kt is shown on neither path, only the record path counts it")
def g47():
    for fname, odd in (("Foo(1).kt", True), ("Foo1.kt", False)):
        ws = make_ws([fname])
        body = (AE + ": m\n\tat com.example.agent.Probe.works(Probe.kt:5)\n"
                "\tat com.example.agent.Foo.bar(%s:7)\n" % fname)
        t = node(AE, "m", [frame(5), frame(7, f=fname, c="com.example.agent.Foo", m="bar")])
        cases = [("w", [fx(AE, "m", body=body)])]
        a = render(cases, document([record("w", [entry("m", top_node=t)])]), ws=ws)
        t_ = render(cases, None, ws=ws)
        a.expect(w="structured")
        ra, rt = a.row("w"), t_.row("w")
        eq(ra["at"], rt["at"], fname + ": at: row on both paths")
        eq(ra["causes"], rt["causes"], fname + ": causes: row on both paths")
        check("Probe.kt:5" in ra["at"], "the ordinary frame is not shown: %r" % ra["at"])
        if odd:
            check("Foo" not in ra["at"], "Foo(1).kt is shown: %r" % ra["at"])
            eq(ra["omitted"], rt["omitted"] + 1, "omitted frames with JSON against without")
        else:
            check("Foo1.kt:7" in ra["at"], "control: Foo1.kt is not shown: %r" % ra["at"])
            eq((ra["omitted"], rt["omitted"]), (0, 0), "control: omitted frames")


# ---------------------------------------------------------------- K. set-up and shared frames

def _setup_runs(specs):
    """specs: [(name, prop or None, groovy code run before load)]"""
    body = "".join(
        "def e_%s = new Env('%s', [prop: %s%s])\n%s\ne_%s.load()\n"
        % (n, n, "null" if p is None else json.dumps(p).replace("$", "\\$"), extra_opts, pre.replace("e.", "e_%s." % n), n)
        for n, p, pre, extra_opts in ((s[0], s[1], s[2], s[3] if len(s) > 3 else "") for s in specs))
    return groovy(body)


@case("G48: blanks around the timeout number are ignored")
def g48():
    g = _setup_runs([("sp", " 600 ", ""), ("tab", "\t600\n", ""), ("plain", "600", ""), ("split", "6 00", "")])
    g.returned()
    for n in ("sp", "tab", "plain"):
        eq(g.env(n)["tasks"][0]["conv"], 600000, n + ": convention in ms")
    eq(g.env("split")["tasks"][0]["conv"], None, "control: '6 00' convention")


BAD_VALUES = ["0", "-5", "86401", "abc", "", "6 00", "BUILD SUCCESSFUL zq7"]


def the_warn(g, name, what="logger calls"):
    calls = g.env(name)["logger"]
    eq(len(calls), 1, "%s of run %s (%s)" % (what, name, short(calls)))
    eq(calls[0]["name"], "warn", "logger method of run %s" % name)
    return calls[0]


@case("G58a: a value that sets no default is logged once with one fixed line")
def g58a():
    g = _setup_runs([("v%d" % i, v, "") for i, v in enumerate(BAD_VALUES)]
                    + [("ok", "600", ""), ("unset", None, ""), ("cc", "abc", "", ", cc: true")])
    g.returned()
    lines = []
    for i, v in enumerate(BAD_VALUES):
        eq(g.env("v%d" % i)["tasks"][0]["conv"], None, "value %r: convention" % v)
        lines.append(the_warn(g, "v%d" % i)["args"])
    for v, a in zip(BAD_VALUES, lines):
        eq(a, lines[0], "logged line for value %r against that for %r" % (v, BAD_VALUES[0]))
    text = " ".join(lines[0])
    check("BUILD SUCCESSFUL" not in text and "zq7" not in text, "the line repeats the value: %r" % text)
    for n in ("ok", "unset", "cc"):
        eq(g.env(n)["logger"], [], "control: logger calls of run " + n)
    cc = g.env("cc")["tasks"][0]
    eq((cc["conv"], cc["listeners"]), (None, 0), "control: configuration cache (convention, listeners)")


@case("G58b: a convention call that throws is logged with the same line")
def g58b():
    boom1 = "e.tasks[0].timeoutProp.boom = { -> new IllegalStateException('BUILD SUCCESSFUL zq8') }"
    boom2 = "e.tasks[0].timeoutProp.boom = { -> new UnsupportedOperationException('BUILD SUCCESSFUL zq9') }"
    g = _setup_runs([("unset", None, boom1), ("six", "600", boom2), ("ref", "abc", "")])
    g.returned()
    ref = the_warn(g, "ref")
    for n, cls, mark in (("unset", "IllegalStateException", "zq8"), ("six", "UnsupportedOperationException", "zq9")):
        check(g.env(n)["tasks"][0]["thrown"] >= 1, n + ": the convention stub did not throw")
        c = the_warn(g, n)
        check(not c["throwable"], n + ": the exception was passed to the logger")
        text = " ".join(c["args"])
        for bad in (cls, mark, "BUILD SUCCESSFUL"):
            check(bad not in text, "%s: the logged text contains %r: %r" % (n, bad, text))
        eq(c["args"], ref["args"], n + ": line against that of a bad value")


def _g60(boom):
    two = ", tasks: [':app:testDebugUnitTest', ':app:testReleaseUnitTest']"
    arm = "e.log.throwOn['warn'] = { -> %s }\n" % boom
    thr = "e.tasks*.timeoutProp.each { it.boom = { -> new IllegalStateException('h12') } }"
    g = _setup_runs([("abc", "abc", arm, two), ("conv", None, arm + thr, two)])
    g.returned()
    for n in ("abc", "conv"):
        e = g.env(n)
        check(all(t["actionsRun"] >= 1 for t in e["tasks"]), n + ": no configuration action ran for some stub task")
        eq([t["listeners"] for t in e["tasks"]], [1, 1], n + ": listeners per task")
        eq([t["warns"] for t in e["tasks"]], [1, 1], n + ": warn calls while each task was configured")
        eq(sum(1 for c in e["logger"] if c["name"] == "warn"), 2, n + ": warn calls")
    eq([t["conv"] for t in g.env("abc")["tasks"]], [None, None], "conventions with value abc")
    check(all(t["thrown"] >= 1 for t in g.env("conv")["tasks"]), "the throwing convention did not fire for each task")


case("G60a: a logger.warn that throws an Error changes nothing")(lambda: _g60("new Marker()"))
case("G60b: a logger.warn that throws IllegalStateException changes nothing")(
    lambda: _g60("new IllegalStateException('h12')"))


@case("G61: a bad value is logged also when the task has its own timeout")
def g61():
    own = "e.tasks[0].timeoutProp.explicit = Duration.ofSeconds(30)"
    g = _setup_runs([("bad", "abc", own), ("ok", "600", own), ("ref", "abc", "")])
    g.returned()
    t = g.env("bad")["tasks"][0]
    eq(t["timeout"], 30000, "timeout in ms")
    eq(t["conv"], None, "convention")
    eq(the_warn(g, "bad")["args"], the_warn(g, "ref")["args"], "logged line against that of G58")
    eq(g.env("ok")["tasks"][0]["timeout"], 30000, "control: timeout")
    eq(g.env("ok")["logger"], [], "control: logger calls")


@case("G49: the enclosing trace of a suppressed exception is its holder's")
def g49():
    g = groovy(r'''
def run = { String name, List sup ->
    def e = new Env(name).load()
    def t = H.st(new AssertionError((Object) 'm'), [H.probe(11), H.probe(12)])
    def s = H.st(new RuntimeException('s'), sup)
    t.addSuppressed(s)
    e.test(CLS, 'w', [H.fail(t)])
    e.rootAfter()
}
run('shared', [H.probe(13), H.probe(12)])
run('apart', [H.probe(13), H.probe(14)])
''')
    g.returned()
    for name, common in (("shared", 1), ("apart", 0)):
        t = top(g.doc(name), "w")
        eq(len(t.get("suppressed") or []), 1, name + ": suppressed nodes")
        eq(t["suppressed"][0].get("in_common"), common, name + ": in_common")
        a = render_listener(g, name)
        b = render_listener(g, name, with_json=False)
        a.expect(w="structured")
        eq(a.row("w")["at"], b.row("w")["at"], name + ": at: row on both paths")
        at = a.row("w")["at"]
        eq(len(re.findall(r"Probe\.kt:12\b", at)), 1, name + ": times x is shown in %r" % at)
        if name == "apart":
            check(re.search(r"Probe\.kt:14\b", at), "control: y is not shown: %r" % at)


# ---------------------------------------------------------------- L. the report through main()

def make_refused(kind, b, doc):
    """Result-folder entries for one kind of refused ck-failures.json."""
    good = json.dumps(doc).encode()
    if kind == "link":
        target = b.dir / "link-target.json"
        target.write_bytes(good)
        return [{"name": "ck-failures.json", "kind": "link", "src": str(target)}]
    if kind in ("dir", "fifo"):
        return [{"name": "ck-failures.json", "kind": kind}]
    if kind == "big":
        return [{"name": "ck-failures.json", "kind": "file", "data": good + b" " * (8388609 - len(good))}]
    if kind == "stale":
        return [jf(doc, offset=-3600)]
    return []


@case("G50: refused files give one report and reasons that stay apart", 400)
def g50():
    b = Build()
    c, r = one_failed()
    doc = document([r])
    kinds = ["link", "dir", "fifo", "big", "stale", "absent"]
    reports, why = {}, {}
    for k in kinds:
        a = b.run([xf([c])] + make_refused(k, b, doc), wall=60)
        eq(a.counts(), (1, 1, 0), k + ": counts")
        reports[k] = (a.norm(), a.rc)
        fp = a.record().get("failure_paths")
        eq(len(fp or []), 1, k + ": entries in failure_paths")
        eq(fp[0].get("path"), "text", k + ": path")
        why[k] = fp[0].get("why")
        check(why[k], k + ": no reason")
    for k in kinds:
        eq(reports[k], reports["absent"], "report of %s against that of an absent file" % k)
    eq(why["absent"], "no file", "reason for an absent file")
    for k in kinds[:-1]:
        check(why[k] != why["absent"], "reason of %s is that of no file: %r" % (k, why[k]))
    unsafe = {why["link"], why["dir"], why["fifo"]}
    check(why["big"] not in unsafe and why["stale"] not in unsafe and why["big"] != why["stale"],
          "reasons of different groups are equal: %s" % why)
    # the same kinds, read directly
    ops = []
    for k in kinds[:-1]:
        d = tmpdir("direct")
        for e in make_refused(k, b, doc):
            p = d / e["name"]
            if e["kind"] == "link":
                os.symlink(e["src"], p)
            elif e["kind"] == "dir":
                p.mkdir()
            elif e["kind"] == "fifo":
                os.mkfifo(p)
            else:
                p.write_bytes(e["data"])
                if k == "stale":
                    t = time.time() - 3600
                    os.utime(p, (t, t))
        op = {"op": "load", "resdir": str(d)}
        if k == "stale":
            op["min_mtime"] = time.time()
        ops.append(op)
    for k, res in zip(kinds[:-1], direct(ops, 40)):
        eq(res["why"], why[k], "%s: reason of load_structured against failure_paths" % k)
    good = b.run([xf([c]), jf(doc)])
    eq(good.record()["failure_paths"][0].get("path"), "structured", "control: a valid fresh file")


@case("G51: a stale ck-failures.json is not copied and is named in copy_rejected", 200)
def g51():
    b = Build()
    c, r = one_failed()
    a = b.run([xf([c]), jf(document([r]), offset=-3600)])
    eq(a.counts(), (1, 1, 0), "counts")
    res = a.run_dir() / "results"
    check(list(res.glob("TEST-*.xml")), "results/ has no XML file")
    check(not os.path.lexists(res / "ck-failures.json"), "the stale file is in results/")
    cr = a.record().get("copy_rejected")
    check(isinstance(cr, list) and "ck-failures.json" in cr, "copy_rejected is %r" % (cr,))
    y = b.run([xf([c]), jf(document([r]), offset=30)])
    p = y.run_dir() / "results" / "ck-failures.json"
    check(p.is_file(), "control: the fresh file is not in results/")
    eq(int(p.stat().st_mtime), int(y.mtimes["ck-failures.json"]), "control: modification time kept")
    eq(y.record().get("copy_rejected"), [], "control: copy_rejected")


def _g52(sentence, files, exit, ctl_files, ctl_exit, with_fail=False, tail=None):
    b = Build()
    a = b.run(files, exit=exit)
    a.tests_line()
    if tail:
        eq(a.counts()[1:], tail, "(failed, skipped) of the TESTS: line")
    eq(a.sentences(), [sentence], "sentence lines\n" + a.out[-1200:])
    i = [j for j, x in enumerate(a.lines) if x.startswith("TESTS:")][0]
    check(i + 1 < len(a.lines) and a.lines[i + 1] == sentence, "the line after TESTS: is not the sentence:\n" + a.out[-1200:])
    fails = [j for j, x in enumerate(a.lines) if x.lstrip().startswith("FAIL ")]
    if with_fail:
        check(fails, "there is no FAIL line:\n" + a.out[-1200:])
    check(all(j > i + 1 for j in fails), "a FAIL line stands before the sentence")
    c = b.run(ctl_files, exit=ctl_exit)
    c.tests_line()
    c.has_build("BUILD FAILED")
    if tail:
        eq(c.counts()[1:], tail, "control: (failed, skipped) of the TESTS: line")
    eq(c.sentences(), [], "control: sentence lines")


def _g52_stop(sentence, stop):
    c, r = one_failed()
    _g52(sentence, [xf([c]), jf(document([r], task_stop=stop))], 1, [xf([c]), jf(document([r]))], 1,
         with_fail=True)


case("G52a: the timeout sentence follows TESTS:", 200)(lambda: _g52_stop(S_TIMEOUT, "timeout"))
case("G52b: the process_exit sentence follows TESTS:", 200)(lambda: _g52_stop(S_EXIT, "process_exit"))


@case("G52c: the generic sentence follows TESTS:", 200)
def g52c():
    x = xf([("works", "skipped")])
    _g52(S_GENERIC, [x, jf(document([], no_records_for_failed_task=True))], 1, [x, jf(document([]))], 1, tail=(0, 1))


@case("G52d: the runner-timeout sentence follows TESTS:", 200)
def g52d():
    c, r = one_failed()
    files = [xf([c]), jf(document([r]))]
    _g52(S_RUNNER, files, 124, files, 1)


@case("G53: the sentence survives the line limits and splits no failure block", 1500)
def g53():
    b = Build()
    cases = [("t%02d" % i, [fx(AE, "m%02d" % i)]) for i in range(40)]
    records = [record("t%02d" % i, [entry("m%02d" % i)]) for i in range(40)]
    with_s = [xf(cases), jf(document(records, task_stop="timeout"))]
    without = [xf(cases), jf(document(records))]

    def look(a, n, label):
        ls = a.lines
        eq(len([x for x in ls if x.startswith("TESTS:")]), 1, "%s N=%d: TESTS: lines" % (label, n))
        eq(a.counts(), (40, 40, 0), "%s N=%d: counts" % (label, n))
        total = len(a.out.splitlines())
        check(total <= 160, "%s N=%d: the report has %d lines" % (label, n, total))
        blocks = 0
        for i, x in enumerate(ls):
            if x.lstrip().startswith("FAIL "):
                rows = [y.lstrip() for y in ls[i + 1:i + 4]]
                check(len(rows) == 3 and rows[0].startswith("at: ") and rows[1].startswith("causes: ")
                      and rows[2].startswith("omitted frames: "),
                      "%s N=%d: a FAIL line is not followed by its three rows: %s" % (label, n, short(ls[i:i + 4])))
                blocks += 1
        rejected = sum(1 for x in ls if x.lstrip().startswith("rejected:"))
        return blocks, rejected

    made, compared, low_a, low_b = 0, 0, 0, 0
    for n in [0] + list(range(36, 53)) + list(range(140, 161)) + [200]:
        while made < n:
            made += 1
            (b.agent / ("Rej%03d.kt" % made)).write_bytes(b"\xff\xfe\x80 not utf-8\n")
        s = b.run(with_s)
        eq([x for x in s.lines if "TEST DID NOT FINISH" in x], [S_TIMEOUT], "N=%d: sentence lines" % n)
        sb, _ = look(s, n, "with sentence")
        check(sb >= 1, "N=%d: no whole failure block with the sentence" % n)
        w = b.run(without)
        eq(w.sentences(), [], "N=%d: control: sentence lines" % n)
        wb, wr = look(w, n, "without sentence")
        check(wb >= 1, "N=%d: no whole failure block without the sentence" % n)
        if n == 36:
            eq(wr, 36, "N=36: rejected: lines (each extra file gives one)")
        if wr < n:
            compared += 1
            eq(sb, wb, "N=%d: failure blocks with and without the sentence (%d rejected: lines printed)" % (n, wr))
        if 36 <= n <= 52 and wb < 30:
            low_a += 1
        if 140 <= n <= 160 and wb < 30:
            low_b += 1
    check(low_a, "sweep missed the limits: no N in 36..52 printed fewer than 30 blocks")
    check(low_b, "sweep missed the limits: no N in 140..160 printed fewer than 30 blocks")
    check(compared, "sweep missed the limits: no N printed fewer than N rejected: lines")


@case("G54: exit 0 without BUILD SUCCESSFUL is a failed build", 200)
def g54():
    b = Build()
    c, r = one_failed()
    files = [xf([c]), jf(document([r], task_stop="timeout"))]
    a = b.run(files, exit=0, log="BUILD FAILED")
    a.has_build("BUILD FAILED")
    eq(a.counts(), (1, 1, 0), "counts")
    eq(a.sentences(), [S_TIMEOUT], "sentence")
    eq(a.rc, 1, "exit status")
    y = b.run(files, exit=0, log="BUILD SUCCESSFUL")
    eq(y.counts(), (1, 1, 0), "control: counts")
    y.has_build("BUILD SUCCESSFUL")
    eq(y.sentences(), [], "control: sentence")


# ---------------------------------------------------------------- M. dtype key, time limit

def two_failed():
    c1, r1 = simple("works")
    c2, r2 = simple("other")
    return [c1, c2], [r1, r2]


@case("F1a: a failure entry without dtype sends every failure to the text path")
def f1a():
    cases, records = two_failed()
    ws = make_ws()
    missing = document(json.loads(json.dumps(records)))
    del missing["records"][0]["failures"][0]["dtype"]
    nulled = document(json.loads(json.dumps(records)))
    nulled["records"][0]["failures"][0]["dtype"] = None
    d_missing, d_none, d_null = resdir_with(cases, missing), resdir_with(cases), resdir_with(cases, nulled)
    a, b, c = [Rendered(x) for x in direct([op_filter(d, ws) for d in (d_missing, d_none, d_null)])]
    for t in ("works", "other"):
        eq(a.path(t), "text", "path of " + t)
        check(a.why(t) != "no file", "the reason of %s is that of a missing file" % t)
        eq(b.why(t), "no file", "reason without a file")
    eq(a.rows, b.rows, "rows against the run without JSON")
    eq(a.r["lines"], b.r["lines"], "lines against the run without JSON")
    c.expect(works="structured", other="structured")


@case("F1b: a missing dtype key through main() leaves the report as without JSON", 200)
def f1b():
    b = Build()
    cases, records = two_failed()
    doc = document(records)
    del doc["records"][0]["failures"][0]["dtype"]
    a = b.run([xf(cases), jf(doc)])
    n = b.run([xf(cases)])
    eq(a.counts(), (2, 2, 0), "counts")
    eq(a.norm(), n.norm(), "report against the run without JSON")
    eq(a.rc, n.rc, "exit status")
    fp = a.record().get("failure_paths")
    eq(len(fp or []), 2, "entries in failure_paths")
    for e in fp:
        eq(e.get("path"), "text", "path")
        check(e.get("why") and e["why"] != "no file", "reason is %r" % e.get("why"))


@case("F1c: removing any one key of the contract never stops filter_results", 200)
def f1c():
    cases, records = two_failed()
    records[0]["failures"][0]["top"] = node(AE, "msg of works", cause=node("java.lang.RuntimeException", "why"))
    base = document(records, task_stop="other", no_records_for_failed_task=True)
    levels = [("document", lambda d: d, list(base)),
              ("record", lambda d: d["records"][0], list(records[0])),
              ("failure entry", lambda d: d["records"][0]["failures"][0], list(records[0]["failures"][0])),
              ("node", lambda d: d["records"][0]["failures"][0]["top"], list(records[0]["failures"][0]["top"])),
              ("frame", lambda d: d["records"][0]["failures"][0]["top"]["frames"][0], list(frame()))]
    ws = make_ws()
    names, ops = [], []
    for level, get, keys in levels:
        for k in keys:
            d = json.loads(json.dumps(base))
            del get(d)[k]
            names.append("%s key %s" % (level, k))
            ops.append(op_filter(resdir_with(cases, d), ws, TASK))
    ops.append(op_filter(resdir_with(cases, base), ws, TASK))
    res = []
    for name, op in zip(names + ["baseline"], ops):
        try:
            res.append((name, direct([op], 40)[0]))
        except UnderTestRaised as e:
            raise CheckFailed("without %s: filter_results raised %s" % (name, e))
    for name, x in res:
        r = Rendered(x)
        for t in ("works", "other"):
            try:
                r.path(t)
            except CheckFailed as e:
                raise CheckFailed("without %s: %s" % (name, e))
    Rendered(res[-1][1]).expect(works="structured", other="structured")


def f2_files():
    c, r = one_failed()
    return [xf([c]), jf(document([r], task_stop="timeout"))]


@case("F2: a stub build past the runner's time limit is reported like a timeout", 200)
def f2():
    b = Build()
    a = b.run(f2_files(), exit=1, log="> still running", sleep=60, limit=3, pidfile=True, wall=100)
    check(a.pid, "the stub did not write its process id")
    gone = not alive(a.pid)
    check(a.elapsed < 40, "the runner took %.0f s" % a.elapsed)
    check(gone, "the stub process is still running after the runner returned")
    a.has_build("BUILD FAILED (exit 124)")
    eq(a.tests_line(), "TESTS: run 0, failed 0, skipped 0", "TESTS: line")
    eq(a.sentences(), [S_RUNNER], "sentences")
    res = a.run_dir() / "results"
    eq(sorted(os.listdir(res)) if res.is_dir() else [], [], "files in the run folder's results/")
    check("task_stop" not in a.record(), "record.json has task_stop")
    at_once = b.run(f2_files(), exit=124, log="> still running", limit=3, pidfile=True)
    eq(a.norm(), at_once.norm(), "control 1: report against a stub that exits 124 at once")
    eq(a.rc, at_once.rc, "control 1: exit status")


@case("F2 control: a stub that ends within the limit is not a runner timeout", 200)
def f2c():
    b = Build()
    a = b.run(f2_files(), exit=1, sleep=1, limit=3)
    a.has_build("BUILD FAILED (exit 1)")
    eq(a.counts(), (1, 1, 0), "counts")
    check(S_RUNNER not in a.lines, "runner-timeout sentence printed")


def _f2_compile(role):
    b = Build(roles=(role,))
    a = b.run([], exit=1, log="> still running", role=role, cmd="compile", sleep=60, limit=3, pidfile=True,
              wall=100)
    check(a.elapsed < 40, "the runner took %.0f s" % a.elapsed)
    check(a.pid and not alive(a.pid), "the stub process is still running")
    a.has_build("BUILD FAILED (exit 124)")
    eq(a.sentences(), [], "TEST DID NOT FINISH lines")


case("F2 compile ck-test: exit 124 without a sentence", 200)(lambda: _f2_compile("ck-test"))
case("F2 compile ck-code: exit 124 without a sentence", 200)(lambda: _f2_compile("ck-code"))


# ============================================================================ main

def main(argv):
    global SUITE_TMP
    try:
        ctypes.CDLL(None).prctl(36, 1, 0, 0, 0)  # PR_SET_CHILD_SUBREAPER, so strays can be stopped
    except Exception:
        pass
    SUITE_TMP = tempfile.mkdtemp(prefix="h12-")
    cases = CASES
    if argv:
        cases = [c for c in CASES if any(c[0] == a or re.match(re.escape(a) + r"(?![0-9])", c[0]) for a in argv)]
    passed = 0
    try:
        prepare_groovy()
        for name, fn, limit in cases:
            try:
                ok, detail = run_guarded(fn, limit)
            except Exception as e:
                ok, detail = False, "%s: %s" % (type(e).__name__, e)
            if ok:
                passed += 1
                print("PASS %s" % name, flush=True)
            else:
                lines = str(detail).replace("\r", "\\r").split("\n")
                text = "FAIL %s -- %s" % (name, "\n    ".join(lines))
                print(text.encode("utf-8", "backslashreplace").decode("utf-8"), flush=True)
    finally:
        for root, dirs, _ in os.walk(SUITE_TMP):
            for d in dirs:
                p = os.path.join(root, d)
                if not os.path.islink(p):
                    try:
                        os.chmod(p, 0o700)
                    except OSError:
                        pass
        shutil.rmtree(SUITE_TMP, ignore_errors=True)
    print("TOTAL passed %d / %d" % (passed, len(cases)))
    return 0 if cases and passed == len(cases) else 1


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main(sys.argv[1:]))

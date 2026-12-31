#!/usr/bin/env python3
"""H12 sheet 6, two statements: the task hook's Check (group E, "Rules") and the fractional
bound of G43.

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
    Closure boom
    int fired
    Throwable getFailure() {
        if (boom != null) { fired++; throw boom.call() }
        return failure
    }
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
    Logger logger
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
        gradle.logger = log.proxy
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
        binding.setVariable('logger', log.proxy)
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

    StubState hook(Throwable failure, Task target = null, Closure stateBoom = null) {
        def t = target ?: tasks[0]
        def st = new StubState(failure: failure, boom: stateBoom)
        gradle.taskGraph.hooks.each { c ->
            step('afterTask') {
                int n = c.maximumNumberOfParameters
                if (n >= 2) c.call(t, st) else if (n == 1) c.call(t) else c.call()
            }
        }
        return st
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


def make_ws(extra_files=()):
    ws = tmpdir("ws")
    d = ws / "app/src/test/java/com/example/agent"
    d.mkdir(parents=True)
    (d / "Probe.kt").write_text("class Probe { fun works() {} }\n", encoding="utf-8")
    for n in extra_files:
        (d / n).write_text("class Foo\n", encoding="utf-8")
    return ws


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


# ---------------------------------------------------------------------------- H8: the guard

# H8: "The suite proves H1 and H2 on itself before the real cases: one private dummy case that
# raises, one that calls `sys.exit(0)` and one that passes its time limit are each recorded as
# failed by the guard. The result is ONE reported case."
@case("H8: the guard records a raising, an exiting and an overrunning dummy as failed", limit=40)
def h8_guard():
    def raises():
        raise KeyError("dummy")

    def exits():
        sys.exit(0)

    def overruns():
        time.sleep(30)

    ok, detail = run_guarded(raises, 10)
    check(not ok and "KeyError" in detail, "raising dummy: %r %r" % (ok, detail))
    ok, detail = run_guarded(exits, 10)
    check(not ok and "SystemExit" in detail, "exiting dummy: %r %r" % (ok, detail))
    start = time.monotonic()
    ok, detail = run_guarded(overruns, 1)
    check(not ok and "time limit" in detail, "overrunning dummy: %r %r" % (ok, detail))
    check(time.monotonic() - start < 15, "the overrunning dummy was not stopped in time")


# ---------------------------------------------------------------------------- E: the task hook

# One driver run holds three fresh listener runs.  Each is: one failed test, the root
# afterSuite (first write), the task hook with a task failure, then a further root afterSuite.
#   fault   : the hook's body or write is made to fail
#   nofault : the same calls without the fault (shows that this hook call does write)
#   lost    : the same calls with the fault, and one record lost in afterTest
HOOK_BODY = r'''
def seq = { String name, String kind, boolean lose ->
    def e = new Env(name).load()
    e.test(CLS, 'works', [H.fail(H.ae('boom'))])
    if (lose) e.test(CLS, 'lost', [H.fail(H.ae('gone'))], [boom: { new Marker('getFailures') }])
    e.rootAfter()
    def r = [:]
    def f = e.json()
    def dir = e.tasks[0].outDir
    def kept = new File(dir.parentFile, 'results.kept')
    r.firstWritten = f.isFile()
    if (f.isFile()) new File(e.dir, 'first.json').bytes = f.bytes

    // true when neither a new file in the folder nor the existing file can be written
    def blocked = {
        def probe = new File(dir, 'h12-probe')
        try { if (probe.createNewFile()) { probe.delete(); return false } } catch (IOException x) { }
        if (f.isFile()) {
            try { new FileOutputStream(f, true).close(); return false } catch (IOException x) { }
        }
        return true
    }
    boolean swapped = false
    if (kind == 'write') {
        f.setWritable(false, false)
        dir.setWritable(false, false)
        r.blocked = blocked()
        if (!r.blocked) {
            // permissions do not bind this user: put a plain file where the folder was
            dir.setWritable(true, false)
            f.setWritable(true, false)
            swapped = dir.renameTo(kept)
            if (swapped) dir.text = 'not a folder'
            r.blocked = swapped && blocked()
        }
    }

    def before = e.log.calls.size()
    def st = e.hook(new GradleException('Timeout has been exceeded'), null,
                    kind == 'body' ? { new Marker('task state failure getter') } : null)
    r.logged = e.log.calls.size() - before
    r.stateFired = st.fired

    if (kind == 'write') {
        r.stillBlocked = blocked()
        if (swapped) { dir.delete(); kept.renameTo(dir) }
        dir.setWritable(true, false)
        f.setWritable(true, false)
    }
    r.afterExists = f.isFile()
    if (f.isFile()) new File(e.dir, 'after.json').bytes = f.bytes

    // removed, so that a file seen later was written by the further root afterSuite
    f.delete()
    r.removed = !f.exists()
    e.rootAfter()
    r.furtherWritten = f.isFile()
    if (f.isFile()) new File(e.dir, 'further.json').bytes = f.bytes
    out[name] = r
}
seq('fault', KIND, false)
seq('nofault', 'none', false)
seq('lost', KIND, true)
'''


def hook_check(kind):
    g = groovy("def KIND = '%s'\n" % kind + HOOK_BODY)
    g.returned("fault", "nofault", "lost")          # nothing escapes to the caller

    def raw(name, label):
        p = g.base / name / (label + ".json")
        check(p.is_file(), "run '%s': no file '%s'%s" % (name, label, g.hint()))
        return p.read_bytes()

    def parsed(name, label):
        return json.loads(raw(name, label).decode("utf-8"))

    # set-up and proof of the injected fault (H7)
    for name in ("fault", "nofault", "lost"):
        r = g.out[name]
        check(r["firstWritten"], "set-up, run '%s': the first write made no file%s" % (name, g.hint()))
        check("task_stop" not in parsed(name, "first"), "set-up, run '%s': task_stop in the first write" % name)
        check(r["removed"], "set-up, run '%s': the file could not be removed before the probe" % name)
    for name in ("fault", "lost"):
        r = g.out[name]
        if kind == "body":
            check(r["stateFired"] >= 1, "run '%s': the injected body fault did not fire (the hook never read "
                  "state.failure)%s" % (name, g.hint()))
        else:
            check(r["blocked"] and r["stillBlocked"],
                  "set-up, run '%s': the file and its folder could not be made unwritable" % name)

    # control: without the fault the same hook call rewrites the file
    check("task_stop" in parsed("nofault", "after"),
          "control: without a fault the hook call added no task_stop, so the case cannot tell%s" % g.hint())

    r = g.out["fault"]
    check(r["logged"] >= 1, "the hook error was not logged: no logger call during the task hook%s" % g.hint())
    check(r["afterExists"], "after the hook error the first file is gone")
    check(raw("fault", "after") == raw("fault", "first"),
          "after the hook error the file is not byte-identical: %s" % short(raw("fault", "after")))
    check("task_stop" not in parsed("fault", "after"), "after the hook error the file has task_stop")

    check(r["furtherWritten"], "the further root afterSuite wrote no file%s" % g.hint())
    further, first = parsed("fault", "further"), parsed("fault", "first")
    check(further.get("complete") is True,
          "further root afterSuite after a hook error: complete is %r, not true" % further.get("complete"))
    eq(further.get("records"), first.get("records"), "records of the further write against the first write")

    # control: a record lost in afterTest does show in `complete`
    check(g.out["lost"]["furtherWritten"], "control: the run with the lost record wrote no file%s" % g.hint())
    got = parsed("lost", "further").get("complete")
    check(got is False, "control: a record lost in afterTest gave complete %r, not false" % got)


# Sheet, group E, Rules: "When the hook's body or its write fails, the first file stays as it was
# [...] A hook error is logged and is not counted as a dropped record: `complete` describes failure
# records only, and a later write by the root `afterSuite` is not affected by it. Check: after a
# hook error that was provably injected before the replacement step, something is logged, the file
# is byte-identical with no `task_stop`, and a further root `afterSuite` call (a probe of the
# counter, not a supported sequence) writes `complete: true`; as a control, a record lost in
# `afterTest` gives `complete: false`. Nothing escapes to the caller."
# Fault here: the hook's BODY fails (state.failure throws the marker Error).
@case("E hook: a failing hook body is logged, keeps the first file and is not a dropped record")
def e_hook_body():
    hook_check("body")


# Sheet, group E, Rules: "When the hook's body or its write fails, the first file stays as it was
# [...] A hook error is logged and is not counted as a dropped record: `complete` describes failure
# records only, and a later write by the root `afterSuite` is not affected by it. Check: after a
# hook error that was provably injected before the replacement step, something is logged, the file
# is byte-identical with no `task_stop`, and a further root `afterSuite` call [...] writes
# `complete: true`; as a control, a record lost in `afterTest` gives `complete: false`. Nothing
# escapes to the caller."
# Fault here: the hook's WRITE fails (the file and its folder cannot be written).
@case("E hook: a failing hook write is logged, keeps the first file and is not a dropped record")
def e_hook_write():
    hook_check("write")


# Sheet, group E, Rules: "except that a failure of the final replacement step can leave no file
# (the reader then takes the text path)"
# Only the reader's side: the folder a lost file leaves behind is made by hand.
@case("E hook: with no file left after a failed replacement, the reader takes the text path")
def e_hook_no_file():
    d = tmpdir("res")
    xml, _ = simple("works")
    write_xml(d, [xml])
    check(not (d / "ck-failures.json").exists(), "set-up: there is a ck-failures.json")
    r = direct([op_filter(d, make_ws())])[0]
    eq(r["failed"], 1, "failed count")
    eq([(p.get("test"), p.get("path")) for p in r["paths"]], [("works", "text")], "paths without a file")


# ---------------------------------------------------------------------------- G43: fractional bound

# name of the file's time relative to the whole second T, its offset in ns, accepted or not
FRACTION_TABLE = (("T + 0.25", 250_000_000, True), ("T", 0, True), ("T - 0.25", -250_000_000, False))


def set_mtime(path, ns):
    os.utime(path, ns=(ns, ns))
    got = os.stat(path).st_mtime_ns
    check(got == ns, "set-up: modification time of %s reads back as %d ns, wanted %d" % (path, got, ns))


def whole_second():
    return int(time.time()) - 100


# G43: "With a fractional bound T + 0.75, files with modification times T + 0.25 and T are
# accepted and T − 0.25 is refused, by both."
# Group J, Rules: "The age is compared in whole seconds: a file from the same second as the bound
# is accepted. The fractional part of the bound is discarded before the comparison, so a file
# written earlier within the same second also passes"
@case("G43 fraction: load_structured with min_mtime T + 0.75 accepts T + 0.25 and T, refuses T - 0.25")
def g43_load():
    t = whole_second()
    ops = []
    for _, offset, _ in FRACTION_TABLE:
        d = tmpdir("res")
        xml, rec_ = simple("works")
        write_xml(d, [xml])
        dump_json(d / "ck-failures.json", document([rec_]))
        set_mtime(d / "ck-failures.json", t * 10**9 + offset)
        ops.append({"op": "load", "resdir": str(d), "min_mtime": t + 0.75})
    res = direct(ops)
    wrong = []
    for (label, _, accepted), r in zip(FRACTION_TABLE, res):
        if accepted and (r["none"] or r["keys"] != 1):
            wrong.append("file at %s must be accepted, got data %s (why: %r)"
                         % (label, "None" if r["none"] else "with %r keys" % r["keys"], r["why"]))
        if not accepted and not r["none"]:
            wrong.append("file at %s must be refused, but data was returned" % label)
    check(not wrong, "; ".join(wrong))


# G43: "With a fractional bound T + 0.75, files with modification times T + 0.25 and T are
# accepted and T − 0.25 is refused, by both."  ("by both": `load_structured` and `copy_results`.)
# Group J, Rules: "The age is compared in whole seconds: a file from the same second as the bound
# is accepted. The fractional part of the bound is discarded before the comparison"
@case("G43 fraction: copy_results with json_newer_than T + 0.75 accepts T + 0.25 and T, refuses T - 0.25")
def g43_copy():
    t = whole_second()
    ops, dsts = [], []
    for _, offset, _ in FRACTION_TABLE:
        xml, rec_ = simple("works")
        root, d = copy_src([xml], document([rec_]))
        set_mtime(d / "ck-failures.json", t * 10**9 + offset)
        dst = tmpdir("dst") / "out"
        dsts.append(dst)
        ops.append(copy_op(root, dst, json_newer_than=t + 0.75))
    res = direct(ops)
    wrong = []
    for (label, _, accepted), r, dst in zip(FRACTION_TABLE, res, dsts):
        # the call did its work: the XML file is there whatever happens to the JSON file
        check((dst / ("TEST-%s.xml" % CLS)).is_file(), "file at %s: the XML result was not copied" % label)
        copied = (dst / "ck-failures.json").is_file()
        if accepted and (not copied or "ck-failures.json" in r["rejected"]):
            wrong.append("file at %s must be accepted: copied %s, refused names %r" % (label, copied, r["rejected"]))
        if not accepted and copied:
            wrong.append("file at %s must be refused, but it was copied" % label)
    check(not wrong, "; ".join(wrong))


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

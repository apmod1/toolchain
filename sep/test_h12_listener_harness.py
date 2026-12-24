#!/usr/bin/env python3
"""H12 sheet 1 (role w1): blind behavioural harness for the Gradle listener.

Evaluates $SEP_UNDER_TEST/ckrunner/ck-structured-failures.init.gradle UNCHANGED with Groovy and
stub objects (one JVM run, many scenarios), then checks the JSON that the listener wrote.
Every case prints PASS or FAIL and a name starting with the statement id of the sheet.
Last line: TOTAL passed X / Y. Exit code 0 only when all passed.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

B = 6000000
EIGHT_MIB = 8388608
HEADER_ALLOWANCE = 65536  # ASSUMPTION (see NOTES.md): "fixed header allowance" of L14(ii)
LISTENER_REL = os.path.join("ckrunner", "ck-structured-failures.init.gradle")
DEFAULT_LIB = "/opt/cktools/gradle/gradle-9.3.1/lib"
DEFAULT_JAVA = "/opt/cktools/jdk/bin/java"
TEST_FILE_NAME = "test_h12_listener_harness.py"

HARNESS_GROOVY = r'''// H12 blind harness (driver side). Evaluates the listener file UNCHANGED against stubs.
import java.lang.reflect.*
import java.nio.file.*
import java.nio.file.attribute.*
import java.time.Duration
import java.util.concurrent.*
import java.util.concurrent.atomic.*
import org.codehaus.groovy.control.CompilerConfiguration
import org.codehaus.groovy.control.customizers.ImportCustomizer
import org.codehaus.groovy.runtime.InvokerHelper
import org.gradle.api.tasks.testing.*
import groovy.json.JsonSlurper

class J {
  static String enc(Object o) { StringBuilder sb = new StringBuilder(); w(sb, o); sb.toString() }
  static void w(StringBuilder sb, Object o) {
    if (o == null) { sb.append('null') }
    else if (o instanceof Boolean || o instanceof Number) { sb.append(o.toString()) }
    else if (o instanceof Map) {
      sb.append('{'); boolean first = true
      for (Object e : ((Map) o).entrySet()) {
        if (!first) sb.append(','); first = false
        str(sb, e.key.toString()); sb.append(':'); w(sb, e.value)
      }
      sb.append('}')
    } else if (o instanceof Collection) {
      sb.append('['); boolean first = true
      for (Object e : (Collection) o) { if (!first) sb.append(','); first = false; w(sb, e) }
      sb.append(']')
    } else { str(sb, o.toString()) }
  }
  static void str(StringBuilder sb, String s) {
    sb.append('"')
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i)
      if (c == (char) '"') sb.append('\\"')
      else if (c == (char) '\\') sb.append('\\\\')
      else if (c < 0x20 || c > 0x7e) sb.append(String.format('\\u%04x', (int) c))
      else sb.append(c)
    }
    sb.append('"')
  }
}

class StubProp {
  def explicit = null; def conv = null; List log = Collections.synchronizedList([]); boolean boom = false
  def convention(Object v) { log << ['convention', v]; if (boom) throw new IllegalStateException('stub convention failure'); conv = v; return this }
  def set(Object v) { log << ['set', v]; explicit = v }
  boolean isPresent() { explicit != null || conv != null }
  def get() { def v = (explicit != null ? explicit : conv); if (v == null) throw new IllegalStateException('stub: no value'); v }
  def getOrNull() { explicit != null ? explicit : conv }
  def getOrElse(Object d) { explicit != null ? explicit : (conv != null ? conv : d) }
  def getEffective() { explicit != null ? explicit : conv }
}
class StubRegFile { File f; File getAsFile() { f } }
class StubLoc { StubTask t; def get() { if (t.failLoc) throw new IllegalStateException('stub location failure'); new StubRegFile(f: t.xmlDir) } }
class StubXml { StubLoc outputLocation }
class StubReports { StubXml junitXml }
class StubLogger {
  List msgs = Collections.synchronizedList([])
  void info(String s, Object o) { msgs << [s, o] }
  void info(String s) { msgs << [s] }
  def methodMissing(String n, Object a) { msgs << [n]; null }
}
class StubTask {
  String path; String name = 'testDebugUnitTest'
  StubProp timeout = new StubProp(); StubProp markA = new StubProp(); StubProp markB = new StubProp(); StubProp markC = new StubProp()
  List listeners = Collections.synchronizedList([]); File xmlDir; boolean failLoc = false
  StubReports reports; StubLogger logger = new StubLogger(); List unknown = []
  StubTask(String p, File d) { path = p; xmlDir = d; reports = new StubReports(junitXml: new StubXml(outputLocation: new StubLoc(t: this))) }
  def addTestListener(Object l) { listeners << l; null }
}
class StubTaskSet {
  List tasks
  def withType(Object cls) { this }
  def configureEach(Closure c) { tasks.each { t -> Closure cc = (Closure) c.clone(); cc.delegate = t; cc.resolveStrategy = Closure.DELEGATE_FIRST; cc.call(t) }; null }
}
class StubProject { String name; def gradle; List tasksList = []; def getTasks() { new StubTaskSet(tasks: tasksList) } }
class StubStartParam {
  boolean cc; boolean throwing
  boolean getConfigurationCacheRequested() { if (throwing) throw new IllegalStateException('stub cc getter'); cc }
  boolean isConfigurationCacheRequested() { getConfigurationCacheRequested() }
}
class StubTaskGraph {
  List closures = Collections.synchronizedList([]); boolean throwReg
  def afterTask(Object c) { if (throwReg) throw new IllegalStateException('stub taskGraph.afterTask'); closures << c; null }
}
class StubGradle { StubStartParam startParameter; StubTaskGraph taskGraph }
class StubState {
  Throwable failure; boolean boom
  Throwable getFailure() { if (boom) throw new IllegalStateException('stub state.failure'); failure }
}

class T extends RuntimeException {
  String msg; Throwable cz; StackTraceElement[] st
  boolean badMsg, badCause, badStack, badTs, tsSet; String tsText
  AtomicInteger nMsg = new AtomicInteger(), nStack = new AtomicInteger()
  T(String m, Throwable c = null, int frames = 3) { super(null, null, true, false); msg = m; cz = c; st = Fr.make(frames, 'pkg.C', 0) }
  T sups(List l) { l.each { addSuppressed((Throwable) it) }; this }
  String getMessage() { nMsg.incrementAndGet(); if (badMsg) throw new IllegalStateException('stub getMessage'); msg }
  Throwable getCause() { if (badCause) throw new IllegalStateException('stub getCause'); cz }
  StackTraceElement[] getStackTrace() { nStack.incrementAndGet(); if (badStack) throw new IllegalStateException('stub getStackTrace'); st }
  String toString() { if (badTs) throw new IllegalStateException('stub toString'); tsSet ? tsText : (getClass().getName() + (msg != null ? ': ' + msg : '')) }
}
class Brk {
  // makes getSuppressed() of a throwable throw (Throwable.getSuppressed is final; needs --add-opens java.base/java.lang)
  static void breakSuppressed(Throwable t) {
    def f = Throwable.class.getDeclaredField('suppressedExceptions')
    f.setAccessible(true)
    f.set(t, new ArrayList() { Object[] toArray(Object[] a) { throw new IllegalStateException('stub getSuppressed') } })
  }
}
class Fr {
  static StackTraceElement[] make(int n, String prefix, int offset) {
    StackTraceElement[] a = new StackTraceElement[n]
    for (int i = 0; i < n; i++) a[i] = new StackTraceElement(prefix + (i + offset), 'm' + (i + offset), 'C' + (i + offset) + '.java', 10 + i)
    a
  }
  static StackTraceElement ste(String c, String m, String f, int l) { new StackTraceElement(c, m, f, l) }
}

class Stubs {
  static GroovyClassLoader gcl = new GroovyClassLoader(Stubs.class.getClassLoader())
  static Map<String, Class> cache = [:]
  static Class cls(String fqcn) {
    Class c = cache[fqcn]
    if (c == null) {
      int i = fqcn.lastIndexOf('.')
      String pkg = fqcn.substring(0, i), simple = fqcn.substring(i + 1)
      String ext = (fqcn == 'acme.MyTimeout') ? cls(NAMES.GE).getName() : 'RuntimeException'
      String src = "package ${pkg}\nclass ${simple} extends ${ext} {\n" +
        "  String m; Throwable c; boolean badMsg; boolean badCause\n" +
        "  ${simple}(String m, Throwable c) { super(null, null, false, false); this.m = m; this.c = c }\n" +
        "  String getMessage() { if (badMsg) throw new IllegalStateException('stub getMessage'); m }\n" +
        "  Throwable getCause() { if (badCause) throw new IllegalStateException('stub getCause'); c }\n}\n"
      if (ext != 'RuntimeException') {
        src = "package ${pkg}\nclass ${simple} extends ${ext} {\n  ${simple}(String m, Throwable c) { super(m, c) }\n}\n"
      }
      c = gcl.parseClass(src, simple + '.groovy')
      if (c.getName() != fqcn) throw new IllegalStateException('stub class name ' + c.getName())
      cache[fqcn] = c
    }
    c
  }
  static final Map<String, String> NAMES = [
    TEE: 'org.gradle.api.tasks.TaskExecutionException',
    GE: 'org.gradle.api.GradleException',
    TWF: 'org.gradle.api.internal.tasks.testing.TestWorkerFailureException',
    PEE: 'org.gradle.process.ProcessExecutionException',
    MVE: 'org.gradle.api.internal.exceptions.MarkedVerificationException',
    LAE: 'org.gradle.internal.exceptions.LocationAwareException',
    ODD: 'org.gradle.internal.operations.OddInternalException',
    X: 'acme.PlainFailure', SUBGE: 'acme.MyTimeout']
  // spec: list of [key, message] or [key, message, flags]; outermost first; returns the outermost
  static Throwable chain(List spec) {
    Throwable prev = null
    for (int i = spec.size() - 1; i >= 0; i--) {
      List s = (List) spec[i]
      Throwable t = (Throwable) cls(NAMES[s[0]]).getConstructor(String, Throwable).newInstance(s[1], prev)
      Map fl = s.size() > 2 ? (Map) s[2] : [:]
      if (fl.badMsg) t.badMsg = true
      if (fl.badCause) t.badCause = true
      prev = t
    }
    prev
  }
}

class Mk {
  static List calls = Collections.synchronizedList([])
  static Closure boom(String w) { return { -> throw new IllegalStateException('stub ' + w) } }
  static Object proxy(Class iface, Map impl) {
    InvocationHandler h = { Object p, Method m, Object[] a ->
      calls << (iface.getSimpleName() + '.' + m.getName())
      if (impl.containsKey(m.getName())) { def v = impl[m.getName()]; return (v instanceof Closure) ? ((Closure) v).call() : v }
      switch (m.getName()) {
        case 'toString': return 'stub-' + iface.getSimpleName()
        case 'hashCode': return System.identityHashCode(p)
        case 'equals': return p.is(a[0])
      }
      Class rt = m.getReturnType()
      if (rt == boolean.class) return false
      if (rt == long.class) return 0L
      if (rt == int.class) return 0
      return null
    } as InvocationHandler
    Proxy.newProxyInstance(iface.getClassLoader(), [iface] as Class[], h)
  }
  static TestDescriptor desc(String name, String cls, TestDescriptor parent, Map o = [:]) {
    (TestDescriptor) proxy(TestDescriptor, [
      getName: (o.nameBoom ? boom('descriptor.getName') : name),
      getDisplayName: name,
      getClassName: (o.clsBoom ? boom('descriptor.getClassName') : cls),
      getParent: (o.parentBoom ? boom('descriptor.getParent') : (o.parentCount != null ? { -> ((AtomicInteger) o.parentCount).incrementAndGet(); throw new IllegalStateException('stub descriptor.getParent') } : parent)),
      isComposite: (parent == null || o.composite == true)])
  }
  static TestResult result(String type, List fails, Map o = [:]) {
    Closure fl = o.failuresF ?: (o.failuresBoom ? boom('result.getFailures') : { -> fails ?: [] })
    (TestResult) proxy(TestResult, [
      getResultType: (o.typeBoom ? boom('result.getResultType') : TestResult.ResultType.valueOf(type)),
      getFailures: fl,
      getException: { -> (fails ? fails[0].getRawFailure() : null) },
      getExceptions: { -> (fails ? fails.collect { it.getRawFailure() } : []) }])
  }
  static TestFailure fail(Throwable raw, String dcls = 'java.lang.AssertionError', String dmsg = 'details message', Map o = [:]) {
    def details = o.detNull ? null : proxy(TestFailureDetails, [
      getClassName: (o.dclsBoom ? boom('details.getClassName') : dcls),
      getMessage: (o.dmsgBoom ? boom('details.getMessage') : dmsg),
      getStacktrace: '', isAssertionFailure: false])
    new StubFailure(raw: (o.rawBoom ? boom('getRawFailure') : { -> raw }), det: { -> details })
  }
}
class StubFailure extends TestFailure {
  Closure raw; Closure det
  List<TestFailure> getCauses() { [] }
  Throwable getRawFailure() { raw.call() }
  TestFailureDetails getDetails() { det.call() }
}

class Fx {
  File work; StubGradle gradle; List<StubTask> tasks = []; List<StubProject> projects = []; String evalError
  static String listenerText
  static GroovyShell shell
  static Map<String, Object> compiled = [:]
  static synchronized GroovyShell shell() {
    if (shell == null) {
      CompilerConfiguration cfg = new CompilerConfiguration()
      ImportCustomizer ic = new ImportCustomizer()
      ic.addStarImports('org.gradle.api', 'org.gradle.api.tasks', 'org.gradle.api.tasks.testing', 'org.gradle.api.provider', 'org.gradle.api.file', 'org.gradle.api.logging')
      cfg.addCompilationCustomizers(ic)
      shell = new GroovyShell(Fx.class.getClassLoader(), new Binding(), cfg)
    }
    shell
  }
  static synchronized Class compile(String text) {
    Object c = compiled[text]
    if (c == null) {
      try { c = shell().getClassLoader().parseClass(text, 'ck_listener_under_test.gradle') } catch (Throwable t) { c = t }
      compiled[text] = c
    }
    if (c instanceof Throwable) throw (Throwable) c
    (Class) c
  }
  static Fx make(File work, Map o = [:]) {
    Fx fx = new Fx(work: work)
    work.mkdirs()
    fx.gradle = new StubGradle(
      startParameter: new StubStartParam(cc: (o.cc == true), throwing: (o.cc == 'throw')),
      taskGraph: new StubTaskGraph(throwReg: (o.regThrows == true)))
    int np = (o.projects ?: 1), nt = (o.tasksPerProject ?: 1), n = 0
    for (int p = 0; p < np; p++) {
      StubProject pr = new StubProject(name: 'p' + p, gradle: fx.gradle)
      for (int t = 0; t < nt; t++) {
        File dir = new File(work, n == 0 ? 'xml' : 'xml' + n); dir.mkdirs()
        StubTask task = new StubTask(n == 0 ? (o.path ?: ':app:testDebugUnitTest') : ':p' + p + ':testDebugUnitTest' + t, dir)
        if (o.boomConv) task.timeout.boom = true
        if (o.preExplicit != null) task.timeout.explicit = o.preExplicit
        pr.tasksList << task; fx.tasks << task; n++
      }
      fx.projects << pr
    }
    String text = (o.prelude ?: '') + '\n' + listenerText + '\n' + (o.trailing ?: '')
    Binding b = new Binding([gradle: fx.gradle, allprojects: { Closure c ->
      fx.projects.each { p -> Closure cc = (Closure) c.clone(); cc.delegate = p; cc.resolveStrategy = Closure.DELEGATE_FIRST; cc.call(p) }
      null }])
    try {
      Class sc = compile(text)
      if (o.sys != null) System.setProperty('ck.testTimeoutSeconds', o.sys.toString()) else System.clearProperty('ck.testTimeoutSeconds')
      InvokerHelper.createScript(sc, b).run()
    } catch (Throwable t) {
      StringWriter sw = new StringWriter(); t.printStackTrace(new PrintWriter(sw))
      fx.evalError = sw.toString().take(3000)
    } finally { System.clearProperty('ck.testTimeoutSeconds') }
    fx
  }
  def L(int i = 0) { tasks[i].listeners.isEmpty() ? null : tasks[i].listeners[0] }
  int callAfterTask(StubTask task, Throwable failure, boolean boom) {
    StubState st = new StubState(failure: failure, boom: boom)
    List cl = new ArrayList(gradle.taskGraph.closures)
    cl.each { ((Closure) it).call(task, st) }
    cl.size()
  }
  List listing(int i = 0) {
    List r = []
    File[] fs = tasks[i].xmlDir.listFiles()
    if (fs != null) fs.sort { it.name }.each { r << [it.name, Files.isSymbolicLink(it.toPath()) ? 'symlink' : (it.isDirectory() ? 'dir' : 'file')] }
    r
  }
  List allFiles() {
    List r = []
    work.eachFileRecurse { if (it.isFile()) r << work.toPath().relativize(it.toPath()).toString() }
    r
  }
}

class Ctx {
  Fx fx; StubTask task; def l; TestDescriptor root, suite; File out; String name
  List escapes = Collections.synchronizedList([]); Map info = [:]
  String esc(String label, Closure c) { try { c.call(); return null } catch (Throwable t) { escapes << [label, t.toString()]; return t.toString() } }
  void test(String tname, String type, List fails, Map o = [:]) {
    TestDescriptor d = Mk.desc(tname, 'com.acme.FooTest', suite, o.d ?: [:])
    TestResult r = Mk.result(type, fails, o.r ?: [:])
    esc('afterTest ' + tname) { l.afterTest(d, r) }
  }
  void rootEndOn(TestDescriptor d, String type, List fails = [], Map ro = [:]) { esc('afterSuite root (own descriptor)') { l.afterSuite(d, Mk.result(type, fails, ro)) } }
  void rootEnd(String type, List fails = [], Map ro = [:]) { esc('afterSuite root') { l.afterSuite(root, Mk.result(type, fails, ro)) } }
  void suiteEnd(String sname, String type, List fails = [], Map ro = [:], Map dop = [:]) {
    TestDescriptor d = Mk.desc(sname, sname, root, dop)
    esc('afterSuite ' + sname) { l.afterSuite(d, Mk.result(type, fails, ro)) }
  }
  void afterTask(Throwable failure, boolean boom = false) { info.afterTaskClosures = 0; esc('afterTask') { info.afterTaskClosures = fx.callAfterTask(task, failure, boom) } }
  File file() { new File(task.xmlDir, 'ck-failures.json') }
  void snap(String tag = null) {
    File f = file()
    File d = new File(out, 'snap_' + name + (tag ? '_' + tag : '') + '.json')
    if (f.isFile()) Files.copy(f.toPath(), d.toPath(), StandardCopyOption.REPLACE_EXISTING)
    else info['nosnap_' + (tag ?: 'main')] = true
  }
}

class S {
  static Map session(File out, String name, Map o, Closure body) {
    out.mkdirs()
    Mk.calls.clear()
    Fx fx = Fx.make(new File(out, name), o)
    Map r = [name: name, evalError: fx.evalError]
    if (fx.evalError != null) return r
    Ctx c = new Ctx(fx: fx, task: fx.tasks[0], l: fx.L(0), out: out, name: name)
    c.root = Mk.desc('Gradle Test Run :app:testDebugUnitTest', null, null)
    c.suite = Mk.desc('com.acme.FooTest', 'com.acme.FooTest', c.root)
    if (c.l == null) { r.noListener = true; return r }
    try { body.call(c) } catch (Throwable t) { StringWriter sw = new StringWriter(); t.printStackTrace(new PrintWriter(sw)); r.bodyError = sw.toString().take(2000) }
    r.escapes = new ArrayList(c.escapes)
    r.putAll(c.info)
    r.badCalls = new ArrayList(Mk.calls).findAll { !(it.substring(it.indexOf('.') + 1) =~ /^(get|is)/) }.unique()
    r
  }
  static List names() { S.declaredMethods.findAll { it.name.startsWith('scn_') }.collect { it.name.substring(4) }.sort() }
  static T plain(String m = 'boom') { new T(m) }
  static TestFailure ff(String m = 'boom', String d = 'detail') { Mk.fail(new T(m), 'java.lang.AssertionError', d) }

  // ---------- L1, L2, L16
  static Map scn_reg(File out) {
    Map res = [:]
    [ccTrue: [cc: true, sys: '600'], ccThrow: [cc: 'throw', sys: '600'], ccFalse: [cc: false]].each { k, o0 ->
      Map o = o0 + [projects: 2, tasksPerProject: 2]
      Fx fx = Fx.make(new File(out, k), o)
      res[k] = [evalError: fx.evalError, listeners: fx.tasks.collect { it.listeners.size() }, convCalls: fx.tasks.collect { it.timeout.log.size() },
                effective: fx.tasks.collect { it.timeout.effective?.seconds }, afterTaskClosures: fx.gradle.taskGraph.closures.size(), files: fx.allFiles(),
                ntasks: fx.tasks.size()]
    }
    res
  }
  static Object logv(Object v) { v instanceof Duration ? ((Duration) v).seconds : v.toString() }
  static Map scn_timeout(File out) {
    Map res = [:]
    [unset: null, v600: '600', v86400: '86400', v0: '0', vneg5: '-5', v86401: '86401', abc: 'abc', empty: ''].each { k, v ->
      Fx fx = Fx.make(new File(out, k), [sys: v])
      StubTask t = fx.tasks[0]
      res[k] = [evalError: fx.evalError, log: t.timeout.log.collect { [it[0], logv(it[1])] }, effective: t.timeout.effective?.seconds, listeners: t.listeners.size()]
    }
    ['exp': null, 'exp600': '600'].each { k, v ->
      Fx fx = Fx.make(new File(out, k), [sys: v, preExplicit: Duration.ofSeconds(77)])
      StubTask t = fx.tasks[0]
      res[k] = [evalError: fx.evalError, log: t.timeout.log.collect { [it[0], logv(it[1])] }, effective: t.timeout.effective?.seconds, explicit: t.timeout.explicit?.seconds]
    }
    Fx fx = Fx.make(new File(out, 'boom'), [sys: null, boomConv: true])
    res.boom = [evalError: fx.evalError, listeners: fx.tasks[0].listeners.size()]
    res
  }
  static Map scn_place(File out) {
    String pre = "allprojects { tasks.withType(org.gradle.api.tasks.testing.Test).configureEach { markA.set('A'); markB.set('B') } }"
    String post = "allprojects { tasks.withType(org.gradle.api.tasks.testing.Test).configureEach { markC.set('C') } }"
    Map res = [:]
    [ccTrue: true, ccFalse: false].each { k, cc ->
      Fx fx = Fx.make(new File(out, k), [cc: cc, prelude: pre, trailing: post, projects: 2])
      res[k] = [evalError: fx.evalError, marks: fx.tasks.collect { [it.markA.explicit, it.markB.explicit, it.markC.explicit] },
                listeners: fx.tasks.collect { it.listeners.size() }]
    }
    res
  }

  // ---------- L4 L5 L6
  static Map scn_status(File out) {
    Map res = [:]
    res.basic = session(out, 'basic', [:]) { c ->
      c.test('tOk', 'SUCCESS', []); c.test('tSkip', 'SKIPPED', [])
      c.test('tF1', 'FAILURE', [ff('boom1', 'detail 1'), ff('boom2', 'detail 2')])
      c.test('tF2', 'FAILURE', [ff('boom3', 'detail 3')])
      c.suiteEnd('FailingSuite', 'FAILURE', [ff('suiteboom', 'sd')])
      c.suiteEnd('PassSuite', 'SUCCESS', [])
      c.suiteEnd('EmptyFailSuite', 'FAILURE', [])
      c.info.listingBeforeRoot = c.fx.listing(0)
      c.rootEnd('FAILURE')
      c.info.listingAfterRoot = c.fx.listing(0)
      File f = c.file()
      if (f.exists()) {
        c.info.perm = PosixFilePermissions.toString(Files.getPosixFilePermissions(f.toPath(), LinkOption.NOFOLLOW_LINKS))
        c.info.regular = Files.isRegularFile(f.toPath(), LinkOption.NOFOLLOW_LINKS)
      }
      c.snap('a')
      c.rootEnd('FAILURE')
      c.info.listingAfterSecond = c.fx.listing(0)
      c.snap()
    }
    res.flagNoRecords = session(out, 'flagNoRecords', [:]) { c -> c.test('tOk', 'SUCCESS', []); c.rootEnd('FAILURE'); c.snap() }
    res.flagPassing = session(out, 'flagPassing', [:]) { c -> c.test('tOk', 'SUCCESS', []); c.rootEnd('SUCCESS'); c.snap() }
    res.flagRecord = session(out, 'flagRecord', [:]) { c -> c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.snap() }
    res.flagLost = session(out, 'flagLost', [:]) { c -> c.test('tF', 'FAILURE', [], [r: [failuresBoom: true]]); c.rootEnd('FAILURE'); c.snap() }
    res.flagSkipRoot = session(out, 'flagSkipRoot', [:]) { c -> c.test('tSk', 'SKIPPED', []); c.rootEnd('FAILURE'); c.snap() }
    res.roFail = session(out, 'roFail', [:]) { c ->
      c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.snap('first')
      byte[] b1 = c.file().bytes
      c.test('tG', 'FAILURE', [ff('g', 'dg')])
      c.task.xmlDir.setWritable(false)
      boolean canStillCreate = false
      try { File probe = new File(c.task.xmlDir, 'probe.tmp'); probe.createNewFile(); canStillCreate = probe.exists(); probe.delete() } catch (Throwable t) { }
      c.info.cannotInject = canStillCreate
      c.rootEnd('FAILURE')
      c.task.xmlDir.setWritable(true)
      c.info.same = Arrays.equals(b1, c.file().bytes)
      c.info.listing = c.fx.listing(0)
    }
    res.injected = session(out, 'injected', [:]) { c ->
      File obstacle = c.file(); obstacle.mkdirs(); new File(obstacle, 'keep.txt').text = 'keep'
      c.test('tF', 'FAILURE', [ff()])
      c.rootEnd('FAILURE')
      c.info.listing = c.fx.listing(0)
      c.info.obstacleIsDir = obstacle.isDirectory()
      c.info.obstacleKept = new File(obstacle, 'keep.txt').exists()
    }
    res
  }
  static Map scn_atomic(File out) {
    session(out, 'atomic', [:]) { c ->
      for (int i = 0; i < 300; i++) c.test(String.format('t%06d', i), 'FAILURE', [Mk.fail(new T('x' * 2000), 'x.E', 'd' * 500)])
      c.rootEnd('FAILURE')
      File f = c.file()
      AtomicInteger bad = new AtomicInteger(), good = new AtomicInteger(), missing = new AtomicInteger()
      AtomicBoolean stop = new AtomicBoolean(false)
      Thread poller = Thread.start {
        while (!stop.get()) {
          try {
            byte[] b = Files.readAllBytes(f.toPath())
            new JsonSlurper().parse(b)
            good.incrementAndGet()
          } catch (NoSuchFileException e) { missing.incrementAndGet() }
          catch (Throwable t) { bad.incrementAndGet() }
        }
      }
      for (int r = 0; r < 25; r++) c.rootEnd('FAILURE')
      stop.set(true); poller.join(60000)
      c.info.bad = bad.get(); c.info.good = good.get(); c.info.missing = missing.get()
      c.info.size = f.length()
    }
  }

  // ---------- L7
  static Throwable timeoutChain() { Stubs.chain([['TEE', "Execution failed for task ':app:testDebugUnitTest'."], ['GE', 'Timeout has been exceeded']]) }
  static Throwable verifChain() { Stubs.chain([['TEE', "Execution failed for task ':app:testDebugUnitTest'."], ['MVE', 'There were failing tests. See the report at: file:///x']]) }
  static Map scn_stop(File out) {
    Map res = [:]
    res.main = session(out, 'main', [:]) { c ->
      c.test('tF', 'FAILURE', [ff('boom', 'det')]); c.test('tG', 'FAILURE', [ff('boom2', 'det2')])
      c.rootEnd('FAILURE'); c.snap('first')
      c.file().text = 'UNRELATED BYTES \u00e9'
      c.afterTask(timeoutChain()); c.snap()
    }
    res.noRecordsFlag = session(out, 'noRecordsFlag', [:]) { c ->
      c.rootEnd('FAILURE'); c.snap('first'); c.afterTask(Stubs.chain([['TEE', 'x'], ['TWF', 'Failed to run Gradle Test Executor']])); c.snap()
    }
    res.noRoot = session(out, 'noRoot', [:]) { c ->
      c.test('tF', 'FAILURE', [ff()]); c.afterTask(timeoutChain()); c.info.listing = c.fx.listing(0)
    }
    res.nullFail = session(out, 'nullFail', [:]) { c ->
      c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.snap('first')
      c.file().text = 'SENTINEL'
      c.afterTask(null); c.info.after = c.file().text; c.info.listing = c.fx.listing(0)
    }
    res.boomState = session(out, 'boomState', [:]) { c ->
      c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.snap('first')
      c.afterTask(timeoutChain(), true); c.snap(); c.info.listing = c.fx.listing(0)
    }
    res.failLoc = session(out, 'failLoc', [:]) { c ->
      c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.snap('first')
      c.task.failLoc = true
      c.afterTask(timeoutChain()); c.task.failLoc = false; c.snap()
    }
    res.regThrows = session(out, 'regThrows', [regThrows: true]) { c ->
      c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.snap()
      c.info.listeners = c.task.listeners.size()
    }
    res.nextAfterTask = session(out, 'nextAfterTask', [:]) { c ->
      c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE')
      c.afterTask(null, true); c.snap('first')
      c.afterTask(timeoutChain()); c.snap()
    }
    res
  }

  // ---------- L8
  static Map scn_classify(File out) {
    Map res = [:]
    List<Throwable> keep = []
    String TEE = "Execution failed for task ':app:testDebugUnitTest'."
    String PEEM = "Process 'Gradle Test Executor 1' finished with non-zero exit value 1"
    Throwable cyc = { Stubs.chain([['X', 'a']]).with { a -> Throwable b = Stubs.chain([['X', 'b']]); a.c = b; b.c = a; a } }()
    Throwable selfc = Stubs.chain([['X', 's']]); selfc.c = selfc
    Throwable cycm = { Throwable a = Stubs.chain([['X', 'a']]); Throwable b = Stubs.chain([['GE', 'Timeout has been exceeded']]); a.c = b; b.c = a; a }()
    List links11 = (1..10).collect { ['X', 'plain ' + it] } + [['GE', 'Timeout has been exceeded']]
    List links15 = (1..14).collect { ['X', 'plain ' + it] } + [['GE', 'Timeout has been exceeded']]
    List links5 = (1..4).collect { ['X', 'plain ' + it] } + [['GE', 'Timeout has been exceeded']]
    Map chains = [
      timeout_basic: Stubs.chain([['TEE', TEE], ['GE', 'Timeout has been exceeded']]),
      timeout_suffix: Stubs.chain([['TEE', TEE], ['GE', 'Timeout has been exceeded after 20m 0s']]),
      timeout_direct: Stubs.chain([['GE', 'Timeout has been exceeded']]),
      timeout_deep_first_ok: Stubs.chain(links5),
      timeout_wrongclass: Stubs.chain([['TEE', TEE], ['X', 'Timeout has been exceeded']]),
      timeout_notprefix: Stubs.chain([['TEE', TEE], ['GE', 'Task failed: Timeout has been exceeded']]),
      timeout_otherge: Stubs.chain([['TEE', TEE], ['GE', 'boom']]),
      pe_twf_pee: Stubs.chain([['TEE', TEE], ['TWF', "Failed to run Gradle Test Executor 'Gradle Test Executor 1'."], ['PEE', PEEM]]),
      pe_twf_only: Stubs.chain([['TEE', TEE], ['TWF', 'whatever text']]),
      pe_pee_only: Stubs.chain([['TEE', TEE], ['PEE', "Process 'x' finished with non-zero exit value 137"]]),
      pe_pee_other: Stubs.chain([['TEE', TEE], ['PEE', 'Process x could not be started']]),
      pe_pee_nullmsg: Stubs.chain([['TEE', TEE], ['PEE', null]]),
      ver_mve: Stubs.chain([['TEE', TEE], ['MVE', 'There were failing tests. See the report at: file:///x']]),
      ver_mve_othermsg: Stubs.chain([['TEE', TEE], ['MVE', 'something else']]),
      ver_mve_alone: Stubs.chain([['MVE', 'There were failing tests']]),
      ver_msg_top: Stubs.chain([['X', 'There were failing tests. See the report']]),
      order_timeout_then_pe: Stubs.chain([['TEE', TEE], ['GE', 'Timeout has been exceeded'], ['TWF', 'w']]),
      order_pe_then_timeout: Stubs.chain([['TEE', TEE], ['TWF', 'w'], ['GE', 'Timeout has been exceeded']]),
      order_mve_then_pe: Stubs.chain([['TEE', TEE], ['MVE', 'There were failing tests'], ['TWF', 'w']]),
      order_pe_then_mve: Stubs.chain([['TEE', TEE], ['TWF', 'w'], ['MVE', 'There were failing tests']]),
      order_mve_then_timeout: Stubs.chain([['TEE', TEE], ['MVE', 'There were failing tests'], ['GE', 'Timeout has been exceeded']]),
      order_timeout_then_mve: Stubs.chain([['TEE', TEE], ['GE', 'Timeout has been exceeded'], ['MVE', 'There were failing tests']]),
      order_x_then_mve: Stubs.chain([['TEE', TEE], ['X', 'kaboom'], ['MVE', 'There were failing tests']]),
      other_plain: Stubs.chain([['TEE', TEE], ['X', 'kaboom']]),
      other_single: Stubs.chain([['X', 'kaboom']]),
      depth_11th: Stubs.chain(links11),
      depth_15th: Stubs.chain(links15),
      cycle_plain: cyc,
      cycle_self: selfc,
      badcause_first: Stubs.chain([['X', 'first', [badCause: true]]]),
      badcause_before_marker: Stubs.chain([['TEE', TEE, [badCause: true]], ['GE', 'Timeout has been exceeded']]),
      badmsg_timeoutclass: Stubs.chain([['TEE', TEE], ['GE', 'Timeout has been exceeded', [badMsg: true]]]),
      badmsg_before_marker: Stubs.chain([['TEE', TEE], ['X', 'x', [badMsg: true]], ['GE', 'Timeout has been exceeded']]),
      depth_12th: Stubs.chain((1..11).collect { ['X', 'plain ' + it] } + [['GE', 'Timeout has been exceeded']]),
      depth_12th_pe: Stubs.chain((1..11).collect { ['X', 'plain ' + it] } + [['TWF', 'w']]),
      depth_11th_pe: Stubs.chain((1..10).collect { ['X', 'plain ' + it] } + [['TWF', 'w']]),
      sub_timeout: Stubs.chain([['TEE', TEE], ['SUBGE', 'Timeout has been exceeded']]),
      cycle_marker: cycm,
      l8c_internal_markers: Stubs.chain([['TEE', TEE], ['LAE', 'Timeout has been exceeded: non-zero exit value 1']]),
      l8c_internal_plain: Stubs.chain([['TEE', TEE], ['ODD', 'Listener error: java.lang.NullPointerException']]),
      l8c_odd_pe_text: Stubs.chain([['ODD', 'non-zero exit value 9']]),
    ]
    chains.each { k, ex ->
      res[k] = session(out, k, [:]) { c ->
        c.test('tF', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.snap('first'); c.afterTask((Throwable) ex); c.snap()
      }
    }
    // L8b negative control: markers in the TEST exception only
    res.neg_test_markers = session(out, 'neg_test_markers', [:]) { c ->
      T raw = new T('Timeout has been exceeded and non-zero exit value 1 and There were failing tests')
      c.test('tF', 'FAILURE', [Mk.fail(raw, 'org.gradle.api.GradleException', 'Timeout has been exceeded non-zero exit value 1')])
      c.rootEnd('FAILURE'); c.snap('first'); c.afterTask(verifChain()); c.snap()
    }
    res.neg_test_markers_bare = session(out, 'neg_test_markers_bare', [:]) { c ->
      T raw = new T('Timeout has been exceeded and non-zero exit value 1')
      c.test('tF', 'FAILURE', [Mk.fail(raw, 'java.lang.AssertionError', 'Timeout has been exceeded')])
      c.rootEnd('FAILURE'); c.snap('first'); c.afterTask(Stubs.chain([['MVE', 'There were failing tests']])); c.snap()
    }
    res
  }

  // ---------- L9 L10
  static T chainT(int n, int frames) { T top = null; for (int i = n - 1; i >= 0; i--) top = new T('link' + i, top, frames); top }
  static T wide(int kids, int grand) {
    T top = new T('top'); List kidsL = []
    for (int i = 0; i < kids; i++) { T k = new T('kid' + i); List g = []; for (int j = 0; j < grand; j++) g << new T('g' + i + '_' + j); k.sups(g); kidsL << k }
    top.sups(kidsL); top
  }
  static Map scn_caps(File out) {
    Map res = [:]
    Closure one = { String name, Throwable raw, Map fo = [:] ->
      res[name] = session(out, name, [:]) { c -> c.test('tF', 'FAILURE', [Mk.fail(raw, 'x.E', 'd', fo)]); c.rootEnd('FAILURE'); c.snap() }
    }
    T a = new T('a'); T b = new T('b'); a.cz = b; b.cz = a
    one('cycle2', a)
    T s = new T('self'); s.cz = s
    one('cycleSelf', s)
    one('chain30', chainT(30, 3))
    one('chain40', chainT(40, 3))
    one('chain5', chainT(5, 3))
    one('wide421', wide(20, 20))
    one('wide21', wide(20, 0))
    one('f1025', new T('big', null, 1025))
    one('f1024', new T('big', null, 1024))
    one('f7', new T('small', null, 7))
    T fr = new T('frames', null, 0)
    fr.st = [Fr.ste('pkg.Alpha', 'run', 'Alpha.java', 42), Fr.ste('pkg.Beta', 'go', null, -1), Fr.ste('pkg.Native', 'nat', 'Native.java', -2)] as StackTraceElement[]
    one('frameFields', fr)
    StackTraceElement[] A = [Fr.ste('p.A', 'a', 'A.java', 1), Fr.ste('p.B', 'b', 'B.java', 2), Fr.ste('p.C', 'c', 'C.java', 3), Fr.ste('p.D', 'd', 'D.java', 4)]
    T outer = new T('outer', null, 0); outer.st = A
    T inner = new T('inner', null, 0); inner.st = [Fr.ste('p.X', 'x', 'X.java', 9), Fr.ste('p.Y', 'y', 'Y.java', 8), A[2], A[3]] as StackTraceElement[]
    outer.cz = inner
    T inner0 = new T('inner0', null, 0); inner0.st = [Fr.ste('p.Q', 'q', 'Q.java', 9), Fr.ste('p.R', 'r', 'R.java', 8)] as StackTraceElement[]
    outer.addSuppressed(inner0)
    one('common', outer)
    T sx = new T('sx'); T sy = new T('sy'); sx.addSuppressed(sy); sy.addSuppressed(sx)
    one('supCycle', sx)
    T sb = new T('sbroken', new T('inner'), 3); Brk.breakSuppressed(sb)
    one('supThrows', sb)
    T s21 = new T('s21').sups((0..<21).collect { new T('sup' + it) })
    one('sup21', s21)
    T s20 = new T('s20').sups((0..<20).collect { new T('sup' + it) })
    one('sup20', s20)
    // budgets
    one('budgetFailure', chainT(24, 1024))
    res.budgetTask = session(out, 'budgetTask', [:]) { c ->
      for (int i = 0; i < 5; i++) c.test('t' + i, 'FAILURE', [Mk.fail(chainT(15, 1024), 'x.E', 'd')])
      c.rootEnd('FAILURE'); c.snap()
    }
    // getters
    [g_msg: { T t -> t.badMsg = true }, g_stack: { T t -> t.badStack = true }, g_cause: { T t -> t.badCause = true },
     g_ts: { T t -> t.badTs = true }].each { k, mod ->
      res[k] = session(out, k, [:]) { c ->
        T bad = new T('badone', new T('inner'), 4); mod.call(bad)
        c.test('bad', 'FAILURE', [Mk.fail(bad, 'x.E', 'dbad')])
        c.test('good', 'FAILURE', [Mk.fail(new T('goodone', null, 4), 'x.E', 'dgood')])
        c.rootEnd('FAILURE'); c.snap()
      }
    }
    [g_dcls: [dclsBoom: true], g_dmsg: [dmsgBoom: true]].each { k, fo ->
      res[k] = session(out, k, [:]) { c ->
        c.test('bad', 'FAILURE', [Mk.fail(new T('badone', null, 4), 'x.E', 'dbad', fo)])
        c.test('good', 'FAILURE', [Mk.fail(new T('goodone', null, 4), 'x.E', 'dgood')])
        c.rootEnd('FAILURE'); c.snap()
      }
    }
    res
  }

  // ---------- L11 L15ii
  static Map scn_cap(File out) {
    Map res = [:]
    res.cap = session(out, 'cap', [:]) { c ->
      for (int i = 0; i < 2005; i++) c.test(String.format('t%06d', i), 'FAILURE', [Mk.fail(new T('m' + i), 'x.E', 'd' + i)])
      c.rootEnd('FAILURE'); c.snap()
    }
    res.cap2000 = session(out, 'cap2000', [:]) { c ->
      for (int i = 0; i < 2000; i++) c.test(String.format('t%06d', i), 'FAILURE', [Mk.fail(new T('m' + i), 'x.E', 'd' + i)])
      c.rootEnd('FAILURE'); c.snap()
    }
    res
  }

  // ---------- L12
  static Map scn_text(File out) {
    Map res = [:]
    String short1 = "a\r\nb\rc\nd \u00e9\u20ac\ud83d\ude00 end"
    String long1 = "L1\r\nL2\r \u00e9\u20ac\ud83d\ude00 " + ('x' * 9000) + "\r\ntail\r"
    res.texts = session(out, 'texts', [:]) { c ->
      T r1 = new T(short1); r1.tsSet = true; r1.tsText = "t\r\nu\rv \u00e9"
      c.test('short', 'FAILURE', [Mk.fail(r1, 'x.Cls', "p\r\nq\rr \u00e9\u20ac\ud83d\ude00")])
      T r2 = new T(long1); r2.tsSet = true; r2.tsText = long1 + 'ts'
      c.test('long', 'FAILURE', [Mk.fail(r2, 'x.Cls', long1 + 'dm')])
      T r3 = new T(null); r3.tsSet = true; r3.tsText = null
      c.test('nulls', 'FAILURE', [Mk.fail(r3, 'x.Cls', null)])
      T r4 = new T('has message')
      c.test('nodmsg', 'FAILURE', [Mk.fail(r4, 'x.Other', null)])
      c.rootEnd('FAILURE'); c.snap()
      c.info.src = [short1: short1, long1: long1]
    }
    res
  }

  // ---------- L13 L13b L13c
  static Map scn_fault(File out) {
    Map res = [:]
    Closure scenario = { String name, Closure bad ->
      res[name] = session(out, name, [:]) { c ->
        c.test('t1', 'FAILURE', [Mk.fail(new T('first'), 'x.E', 'd1')])
        bad.call(c)
        c.test('t2', 'FAILURE', [Mk.fail(new T('second'), 'x.E', 'd2')])
        c.rootEnd('FAILURE'); c.snap('a')
        c.afterTask(timeoutChain()); c.snap()
      }
    }
    scenario('base') { c -> }
    scenario('getFailures') { c -> c.test('bad', 'FAILURE', [], [r: [failuresBoom: true]]) }
    scenario('rawFailure') { c -> c.test('bad', 'FAILURE', [Mk.fail(new T('x'), 'x.E', 'd', [rawBoom: true])]) }
    scenario('nullFrame') { c -> T t = new T('nf', null, 0); t.st = [Fr.ste('p.A', 'a', 'A.java', 1), null, Fr.ste('p.B', 'b', 'B.java', 2)] as StackTraceElement[]; c.test('bad', 'FAILURE', [Mk.fail(t)]) }
    scenario('nullStackArray') { c -> T t = new T('nf', null, 0); t.st = null; c.test('bad', 'FAILURE', [Mk.fail(t)]) }
    scenario('detailsNull') { c -> c.test('bad', 'FAILURE', [Mk.fail(new T('x'), 'x.E', 'd', [detNull: true])]) }
    scenario('getMessage') { c -> T t = new T('x'); t.badMsg = true; c.test('bad', 'FAILURE', [Mk.fail(t)]) }
    scenario('getStackTrace') { c -> T t = new T('x'); t.badStack = true; c.test('bad', 'FAILURE', [Mk.fail(t)]) }
    scenario('getCause') { c -> T t = new T('x'); t.badCause = true; c.test('bad', 'FAILURE', [Mk.fail(t)]) }
    scenario('resultType') { c -> c.test('bad', 'FAILURE', [Mk.fail(new T('x'))], [r: [typeBoom: true]]) }
    scenario('descName') { c -> c.test('bad', 'FAILURE', [Mk.fail(new T('x'))], [d: [nameBoom: true]]) }
    scenario('descClass') { c -> c.test('bad', 'FAILURE', [Mk.fail(new T('x'))], [d: [clsBoom: true]]) }
    scenario('nestedSuite') { c -> c.suiteEnd('badSuite', 'FAILURE', [], [failuresBoom: true]) }
    scenario('nestedSuiteType') { c -> c.suiteEnd('badSuite2', 'FAILURE', [ff()], [typeBoom: true]) }
    scenario('rootBad') { c -> c.rootEnd('FAILURE', [], [typeBoom: true]) }
    scenario('afterTaskBad') { c -> c.afterTask(timeoutChain(), true) }
    res.lostOnly = session(out, 'lostOnly', [:]) { c ->
      c.test('bad', 'FAILURE', [], [r: [failuresBoom: true]])
      c.rootEnd('FAILURE'); c.snap()
    }
    res.rootRecover = session(out, 'rootRecover', [:]) { c ->
      c.test('t1', 'FAILURE', [Mk.fail(new T('first'), 'x.E', 'd1')])
      c.rootEnd('FAILURE', [], [typeBoom: true])
      c.snap('after_bad_root')
      c.rootEnd('FAILURE'); c.snap()
    }
    res.rootOnly = session(out, 'rootOnly', [:]) { c ->
      c.rootEnd('FAILURE', [], [typeBoom: true])
      c.info.listingAfterBadRoot = c.fx.listing(0)
      c.rootEnd('FAILURE'); c.snap()
    }
    // Correction round 3 (2026-12-24): root body made to fail WITH a record present, by two causes that do not
    // depend on a getter that a record's presence lets the body skip.
    res.rootParent = session(out, 'rootParent', [:]) { c ->
      c.test('t1', 'FAILURE', [Mk.fail(new T('first'), 'x.E', 'd1')])
      AtomicInteger n = new AtomicInteger()
      TestDescriptor badRoot = Mk.desc('Gradle Test Run :app:testDebugUnitTest', null, null, [parentCount: n])
      c.rootEndOn(badRoot, 'FAILURE')
      c.info.parentCalls = n.get()
      c.snap('after_bad')
      c.rootEnd('FAILURE'); c.snap()
    }
    res.rootWrite = session(out, 'rootWrite', [:]) { c ->
      c.test('t1', 'FAILURE', [Mk.fail(new T('first'), 'x.E', 'd1')])
      c.task.xmlDir.setWritable(false)
      boolean canStillCreate = false
      try { File probe = new File(c.task.xmlDir, 'probe.tmp'); probe.createNewFile(); canStillCreate = probe.exists(); probe.delete() } catch (Throwable t) { }
      c.info.cannotInject = canStillCreate
      c.rootEnd('FAILURE')
      c.info.fileAfterFail = c.file().exists()
      c.info.listingAfterFail = c.fx.listing(0)
      c.task.xmlDir.setWritable(true)
      c.rootEnd('FAILURE'); c.snap()
    }
    res.taskRecover = session(out, 'taskRecover', [:]) { c ->
      c.test('t1', 'FAILURE', [Mk.fail(new T('first'), 'x.E', 'd1')]); c.rootEnd('FAILURE')
      c.afterTask(timeoutChain(), true); c.snap('after_bad')
      c.afterTask(timeoutChain()); c.snap()
    }
    // L13c: all stub objects only receive getters
    res.readonly = session(out, 'readonly', [:]) { c ->
      c.test('t1', 'FAILURE', [ff()]); c.test('t2', 'SUCCESS', []); c.suiteEnd('s', 'FAILURE', [ff()]); c.rootEnd('FAILURE'); c.afterTask(timeoutChain())
    }
    res
  }

  // ---------- L14
  static TestFailure fullFail() {
    T r = new T('a' * 1000, null, 3); r.tsSet = true; r.tsText = 'b' * 1000
    Mk.fail(r, 'java.lang.AssertionError', 'c' * 1000)
  }
  static TestFailure tunedFail(int tm, int tt) {
    T r = new T('a' * tm, null, 3); r.tsSet = true; r.tsText = 'b' * tt
    Mk.fail(r, 'java.lang.AssertionError', null)
  }
  static Map runN(File out, String tag, int nFull, int tm, int tt, int later, boolean withTask) {
    session(out, tag, [:]) { c ->
      for (int i = 0; i < nFull; i++) c.test(String.format('t%06d', i), 'FAILURE', [fullFail()])
      c.test('tuned', 'FAILURE', [tunedFail(tm, tt)])
      List laterTs = []
      for (int j = 0; j < later; j++) { T r = new T('later message', null, 3); laterTs << r; c.test('later' + j, 'FAILURE', [Mk.fail(r, 'x.E', 'later detail')]) }
      c.rootEnd('FAILURE'); c.snap()
      c.info.later = laterTs.collect { [it.nMsg.get(), it.nStack.get()] }
      c.info.size = new File(out, 'snap_' + tag + '.json').length()
      if (withTask) { c.afterTask(timeoutChain()); c.snap('final'); c.info.finalSize = new File(out, 'snap_' + tag + '_final.json').length() }
    }
  }
  static Map scn_budget(File out) {
    final long B = 6000000L
    Map res = [:]
    Map ca = runN(out, 'calA', 10, 0, 0, 0, false), cb = runN(out, 'calB', 30, 0, 0, 0, false)
    if (ca.size == null || cb.size == null) return [harnessError: 'calibration run produced no file', calA: ca, calB: cb]
    long rfull = ((long) cb.size - (long) ca.size).intdiv(20)
    res.rfull = rfull; res.calSizes = [ca.size, cb.size]
    if (rfull < 500) return res + [harnessError: 'calibration: record size too small']
    long target = B - 2000
    int k = 10 + (int) ((target - (long) ca.size).intdiv(rfull))
    if (k >= 1990) return res + [harnessError: 'calibration: would need ' + k + ' records']
    long delta = target - ((long) ca.size + (k - 10) * rfull)
    long tm = Math.min(delta, 8000L), tt = delta - tm
    Map under = runN(out, 'under', k, (int) tm, (int) tt, 0, true)
    if (under.size != null && Math.abs((long) under.size - target) > 40) {
      delta = delta + (target - (long) under.size); if (delta < 0) delta = 0
      tm = Math.min(delta, 8000L); tt = delta - tm
      under = runN(out, 'under', k, (int) tm, (int) tt, 0, true)
    }
    long dOver = delta + 4000
    long tmo = Math.min(dOver, 8000L), tto = dOver - tmo
    Map over = runN(out, 'over', k, (int) tmo, (int) tto, 3, true)
    res.k = k; res.target = target; res.under = under; res.over = over; res.B = B
    res.huge = session(out, 'huge', [:]) { c ->
      String ctl = ((char) 1).toString() * 8000
      T top = new T(ctl); top.tsSet = true; top.tsText = ctl
      List kids = []
      for (int i = 0; i < 20; i++) { T kd = new T(ctl); List g = []; for (int j = 0; j < 10; j++) g << new T(ctl); kd.sups(g); kids << kd }
      top.sups(kids)
      c.test('huge', 'FAILURE', [Mk.fail(top, 'x.E', ctl)])
      c.rootEnd('FAILURE'); c.snap(); c.afterTask(timeoutChain()); c.snap('final')
      c.info.size = new File(out, 'snap_huge.json').length()
      c.info.finalSize = new File(out, 'snap_huge_final.json').length()
    }
    res
  }

  // ---------- L15 iii
  static Map scn_latch(File out) {
    session(out, 'latch', [:]) { c ->
      for (int i = 0; i < 1999; i++) c.test(String.format('t%06d', i), 'FAILURE', [Mk.fail(new T('m' + i), 'x.E', 'd' + i)])
      CountDownLatch entered = new CountDownLatch(1), release = new CountDownLatch(1)
      AtomicBoolean bDone = new AtomicBoolean(false)
      TestDescriptor dA = Mk.desc('tA', 'com.acme.FooTest', c.suite)
      TestResult rA = Mk.result('FAILURE', null, [failuresF: { -> entered.countDown(); release.await(120, TimeUnit.SECONDS); [Mk.fail(new T('A'), 'x.E', 'dA')] }])
      TestDescriptor dB = Mk.desc('tB', 'com.acme.FooTest', c.suite)
      TestResult rB = Mk.result('FAILURE', [Mk.fail(new T('B'), 'x.E', 'dB')])
      Thread ta = Thread.start { c.esc('A') { c.l.afterTest(dA, rA) } }
      boolean ok = entered.await(60, TimeUnit.SECONDS)
      Thread tb = Thread.start { c.esc('B') { c.l.afterTest(dB, rB) }; bDone.set(true) }
      Thread.sleep(3000)
      c.info.bDoneWhileABlocked = bDone.get(); c.info.entered = ok
      release.countDown()
      ta.join(120000); tb.join(120000)
      c.info.joined = (!ta.isAlive() && !tb.isAlive())
      c.rootEnd('FAILURE'); c.snap()
    }
  }
}

// ---------------- main
String listenerPath = args[0]
File base = new File(args[1])
Fx.listenerText = new File(listenerPath).getText('UTF-8')
List names = args.length > 2 ? (args as List).subList(2, args.length) : S.names()
ExecutorService ex = Executors.newCachedThreadPool({ Runnable r -> Thread t = new Thread(r); t.setDaemon(true); t } as ThreadFactory)
for (String n : names) {
  File d = new File(base, n); d.mkdirs()
  Map r
  Future f = ex.submit({ S."scn_${n}"(d) } as Callable)
  try { r = (Map) f.get(900, TimeUnit.SECONDS) }
  catch (TimeoutException e) { r = [harnessError: 'scenario timed out after 900 s (possible hang or deadlock)'] }
  catch (ExecutionException e) { StringWriter sw = new StringWriter(); e.cause.printStackTrace(new PrintWriter(sw)); r = [harnessError: sw.toString().take(3000)] }
  new File(d, 'result.json').setText(J.enc(r), 'UTF-8')
  System.err.println('scenario ' + n + ' done')
}
System.err.flush()
Runtime.getRuntime().halt(0)
'''


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


CASES = []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


# ---------------------------------------------------------------- running the JVM once
class Run:
    started = False
    error = None
    base = None
    results = {}
    log = ""
    tmp = None


def setup():
    if Run.started:
        return
    Run.started = True
    sep = os.environ.get("SEP_UNDER_TEST")
    if not sep:
        Run.error = "SEP_UNDER_TEST is not set: cannot locate the listener"
        return
    listener = os.path.join(sep, LISTENER_REL)
    if not os.path.isfile(listener):
        Run.error = "listener not found: %s" % listener
        return
    java = DEFAULT_JAVA if os.path.isfile(DEFAULT_JAVA) else None
    if java is None:
        jh = os.environ.get("JAVA_HOME")
        if jh and os.path.isfile(os.path.join(jh, "bin", "java")):
            java = os.path.join(jh, "bin", "java")
    if java is None:
        java = shutil.which("java")
    if java is None:
        Run.error = "no java found (looked at %s, JAVA_HOME, PATH)" % DEFAULT_JAVA
        return
    jars = os.environ.get("GROOVY_JARS")
    entries = []
    if jars:
        for e in jars.split(os.pathsep):
            if not e:
                continue
            if os.path.isdir(e):
                entries.append(os.path.join(e, "*"))
                if os.path.isdir(os.path.join(e, "plugins")):
                    entries.append(os.path.join(e, "plugins", "*"))
            else:
                entries.append(e)
    else:
        if not os.path.isdir(DEFAULT_LIB):
            Run.error = "Groovy/Gradle jars not found at %s and GROOVY_JARS is not set" % DEFAULT_LIB
            return
        entries = [os.path.join(DEFAULT_LIB, "*"), os.path.join(DEFAULT_LIB, "plugins", "*")]
    Run.tmp = tempfile.mkdtemp(prefix="h12-harness-")
    tools = os.path.join(Run.tmp, "tools")
    os.makedirs(tools)
    hpath = os.path.join(tools, "h12_harness.groovy")
    with open(hpath, "w", encoding="utf-8") as f:
        f.write(HARNESS_GROOVY)
    Run.base = os.path.join(Run.tmp, "obs")
    os.makedirs(Run.base)
    cmd = [java, "--add-opens", "java.base/java.lang=ALL-UNNAMED", "-Dfile.encoding=UTF-8", "-Djava.io.tmpdir=" + Run.tmp, "-cp", os.pathsep.join(entries),
           "groovy.ui.GroovyMain", hpath, listener, Run.base]

    def pre():
        os.umask(0o022)
    try:
        p = subprocess.run(cmd, cwd=Run.tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=3000, preexec_fn=pre)
        Run.log = p.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        Run.log = (e.stdout or b"").decode("utf-8", "replace") if e.stdout else ""
        Run.error = "the Groovy harness run timed out (3000 s)"
    except OSError as e:
        Run.error = "cannot start java: %s" % e
        return
    for n in os.listdir(Run.base):
        rp = os.path.join(Run.base, n, "result.json")
        if os.path.isfile(rp):
            try:
                with open(rp, encoding="utf-8") as f:
                    Run.results[n] = json.load(f)
            except Exception as e:  # noqa
                Run.results[n] = {"harnessError": "unreadable result.json: %s" % e}


def scn(name):
    setup()
    need(Run.error is None, Run.error or "")
    r = Run.results.get(name)
    need(r is not None, "scenario %r produced no result; harness log tail: %s" % (name, Run.log[-1500:]))
    need("harnessError" not in r, "scenario %r failed in the harness: %s" % (name, str(r.get("harnessError"))[:1500]))
    return r


def ses(scn_name, key=None):
    r = scn(scn_name)
    if key is not None:
        need(key in r, "scenario %r has no session %r" % (scn_name, key))
        r = r[key]
    need(r.get("evalError") is None,
         "the listener failed to evaluate against the stubs: %s" % str(r.get("evalError"))[:1500])
    need(not r.get("noListener"), "the listener registered no test listener on the stub task")
    need(r.get("bodyError") is None, "harness body error: %s" % str(r.get("bodyError"))[:1500])
    return r


def snap_path(scn_name, name, tag=None):
    return os.path.join(Run.base, scn_name, "snap_%s%s.json" % (name, "_" + tag if tag else ""))


def snap_bytes(scn_name, name, tag=None):
    p = snap_path(scn_name, name, tag)
    need(os.path.isfile(p), "no ck-failures.json was written (%s%s)" % (name, "/" + tag if tag else ""))
    with open(p, "rb") as f:
        return f.read()


def snap(scn_name, name, tag=None):
    b = snap_bytes(scn_name, name, tag)
    try:
        return json.loads(b.decode("utf-8"))
    except Exception as e:  # noqa
        raise Fail("ck-failures.json is not valid UTF-8 JSON: %s" % e)


def no_escapes(s):
    need(not s.get("escapes"), "an exception reached the caller: %s" % s.get("escapes"))


# ---------------------------------------------------------------- JSON helpers
def norm(t):
    return t.replace("\r\n", "\n").replace("\r", "\n")


def iter_nodes(n):
    if not isinstance(n, dict):
        return
    yield n
    yield from iter_nodes(n.get("cause"))
    for s in n.get("suppressed") or []:
        yield from iter_nodes(s)


def cause_path(n):
    out = []
    while isinstance(n, dict):
        out.append(n)
        need(len(out) < 10000, "cause chain does not end")
        n = n.get("cause")
    return out


def test_recs(doc):
    return {r["test"]: r for r in doc.get("records", []) if r.get("kind") == "test"}


def rec_nodes(rec):
    for f in rec.get("failures", []):
        yield from iter_nodes(f.get("top"))


def find_key(o, key):
    if isinstance(o, dict):
        if key in o:
            return True
        return any(find_key(v, key) for v in o.values())
    if isinstance(o, list):
        return any(find_key(v, key) for v in o)
    return False


def doc_ok(doc):
    need(isinstance(doc, dict), "document is not a JSON object")
    need(doc.get("v") == 2 and not isinstance(doc.get("v"), bool), "v is not 2: %r" % doc.get("v"))
    need(isinstance(doc.get("records"), list), "records is not a list")


def check_text(entry, key, whole, label):
    if whole is None:
        need(key in entry and entry[key] is None, "%s: %s must be stored as null, got %r" % (label, key, entry.get(key, "<missing>")))
        need(key + "_len" not in entry and key + "_sha" not in entry, "%s: null %s must have no _len/_sha" % (label, key))
        return
    n = norm(whole)
    need(isinstance(entry.get(key), str), "%s: %s missing or not a string: %r" % (label, key, entry.get(key, "<missing>")))
    stored = entry[key]
    need(len(stored) <= 8000, "%s: %s prefix longer than 8000 characters (%d)" % (label, key, len(stored)))
    ns = norm(stored)
    need(n.startswith(ns), "%s: stored %s is not a prefix of the LF-normalised text" % (label, key))
    if len(n) <= 8000:
        need(ns == n, "%s: a short text must be stored whole (LF-normalised)" % label)
    need(entry.get(key + "_len") == len(n.encode("utf-8")),
         "%s: %s_len %r != UTF-8 bytes of the normalised whole text %d" % (label, key, entry.get(key + "_len"), len(n.encode("utf-8"))))
    sha = entry.get(key + "_sha")
    need(isinstance(sha, str) and sha.lower() == hashlib.sha256(n.encode("utf-8")).hexdigest(),
         "%s: %s_sha is not the SHA-256 of the normalised whole text" % (label, key))


# ================================================================ cases
# ---------------------------------------------------------------- L1 L2 L2b
@case("L1: configuration-cache flag true: no listener, no default timeout, no file")
def _():
    r = ses("reg", "ccTrue")
    need(r["ntasks"] == 4, "harness built %s tasks" % r["ntasks"])
    need(r["listeners"] == [0, 0, 0, 0], "listeners registered: %s" % r["listeners"])
    need(r["convCalls"] == [0, 0, 0, 0] and r["effective"] == [None] * 4,
         "a timeout was touched: calls %s effective %s" % (r["convCalls"], r["effective"]))
    need(r["files"] == [], "files were written: %s" % r["files"])


@case("L1: configuration-cache getter throws: no listener, no default timeout, no file, nothing escapes")
def _():
    r = ses("reg", "ccThrow")
    need(r["listeners"] == [0, 0, 0, 0], "listeners registered: %s" % r["listeners"])
    need(r["convCalls"] == [0, 0, 0, 0] and r["effective"] == [None] * 4,
         "a timeout was touched: calls %s effective %s" % (r["convCalls"], r["effective"]))
    need(r["files"] == [], "files were written: %s" % r["files"])


@case("L1: with the flag true (or unreadable) no taskGraph.afterTask closure is registered either")
def _():
    for k in ("ccTrue", "ccThrow"):
        r = ses("reg", k)
        need(r["afterTaskClosures"] == 0, "%s: %d afterTask closures registered" % (k, r["afterTaskClosures"]))


@case("L2: flag false: every stub test task gets exactly one listener (2 projects, 4 tasks)")
def _():
    r = ses("reg", "ccFalse")
    need(r["listeners"] == [1, 1, 1, 1], "listeners per task: %s" % r["listeners"])


@case("L2b: flag true: the first allprojects block's effects still happen, none from the listener")
def _():
    r = ses("place", "ccTrue")
    for m in r["marks"]:
        need(m[0] == "A" and m[1] == "B", "first block's effects missing: %s" % r["marks"])
    need(r["listeners"] == [0, 0], "listeners registered with the flag true: %s" % r["listeners"])


@case("L2b: flag true: a block placed AFTER the listener still runs (no script-level early return)")
def _():
    r = ses("place", "ccTrue")
    for m in r["marks"]:
        need(m[2] == "C", "block after the listener did not run: %s" % r["marks"])


@case("L2b: flag false: both blocks' effects happen")
def _():
    r = ses("place", "ccFalse")
    for m in r["marks"]:
        need(m == ["A", "B", "C"], "marks %s" % r["marks"])
    need(r["listeners"] == [1, 1], "listeners %s" % r["listeners"])


# ---------------------------------------------------------------- L3
def _timeout_default(key, expect):
    r = ses("timeout", key)
    need(r["log"] and r["log"][-1] == ["convention", expect], "convention calls %s, wanted last %s" % (r["log"], expect))
    need(r["effective"] == expect, "effective timeout %s != %s" % (r["effective"], expect))
    need(all(op != "set" for op, _v in r["log"]), "the timeout was set, not given a convention")


def _timeout_none(key):
    r = ses("timeout", key)
    need(r["log"] == [], "a convention was set: %s" % r["log"])
    need(r["effective"] is None, "effective timeout %s" % r["effective"])


@case("L3: no property, no task timeout: convention of 1200 seconds")
def _():
    _timeout_default("unset", 1200)


@case("L3: ck.testTimeoutSeconds=600 gives 600")
def _():
    _timeout_default("v600", 600)


@case("L3: ck.testTimeoutSeconds=86400 gives 86400")
def _():
    _timeout_default("v86400", 86400)


for _k, _label in (("v0", '"0"'), ("vneg5", '"-5"'), ("v86401", '"86401"'), ("abc", '"abc"'), ("empty", '""')):
    def _mk(k=_k):
        return lambda: _timeout_none(k)
    case("L3: ck.testTimeoutSeconds=%s gives no convention" % _label)(_mk())


@case("L3: a timeout the task already holds explicitly is not replaced (property unset and 600)")
def _():
    for k in ("exp", "exp600"):
        r = ses("timeout", k)
        need(r["explicit"] == 77 and r["effective"] == 77, "%s: explicit %s effective %s" % (k, r["explicit"], r["effective"]))
        need(all(op != "set" for op, _v in r["log"]), "%s: the listener set the timeout: %s" % (k, r["log"]))


@case("L3: flag true: no timeout convention even with the property set")
def _():
    r = ses("reg", "ccTrue")
    need(r["convCalls"] == [0] * 4, "convention calls %s" % r["convCalls"])


@case("L3b: a failure to set the convention does not escape")
def _():
    r = ses("timeout", "boom")  # ses() fails when evaluation threw; reaching the next line means nothing escaped
    need(r.get("evalError") is None, "evaluation threw")


# ---------------------------------------------------------------- L4
@case("L4: nothing is written before the root afterSuite (afterTest and nested suites write no file)")
def _():
    r = ses("status", "basic")
    need(r["listingBeforeRoot"] == [], "folder before root afterSuite: %s" % r["listingBeforeRoot"])


@case("L4: after the root afterSuite ck-failures.json is a plain file with rw-r--r-- and no tmp is left")
def _():
    r = ses("status", "basic")
    need(r["listingAfterRoot"] == [["ck-failures.json", "file"]], "folder after root afterSuite: %s" % r["listingAfterRoot"])
    need(r.get("regular") is True, "not a regular file")
    need(r.get("perm") == "rw-r--r--", "permission bits %s" % r.get("perm"))
    doc_ok(snap("status", "basic", "a"))


@case("L4: a second root afterSuite replaces the file whole (same name, no leftovers)")
def _():
    r = ses("status", "basic")
    need(r["listingAfterSecond"] == [["ck-failures.json", "file"]], "folder after second root: %s" % r["listingAfterSecond"])
    a, b = snap("status", "basic", "a"), snap("status", "basic")
    need(a == b, "the second root afterSuite changed the document")


@case("L4: a reader polling while the file is rewritten never sees a partial document")
def _():
    r = ses("atomic")
    no_escapes(r)
    need(r["good"] > 0, "the poller never read the file")
    need(r["bad"] == 0, "the poller read %d unparsable (partial) versions of the file" % r["bad"])


@case("L4: injected write failure: no escape, no partial file, no tmp left")
def _():
    r = ses("status", "injected")
    no_escapes(r)
    need(r["obstacleIsDir"] and r["obstacleKept"], "the obstacle directory was touched")
    need(r["listing"] == [["ck-failures.json", "dir"]], "folder after the failed write: %s" % r["listing"])


@case("L4: a failed second write (folder not writable): earlier file unchanged, no partial file or tmp left, nothing escapes")
def _():
    r = ses("status", "roFail")
    need(not r.get("cannotInject"), "cannot inject a write failure with a read-only folder (running as root?): run the suite as a normal user")
    no_escapes(r)
    need(r["same"] is True, "the earlier ck-failures.json changed after a failed write")
    need(r["listing"] == [["ck-failures.json", "file"]], "folder after the failed write: %s" % r["listing"])


# ---------------------------------------------------------------- L5
@case("L5: document has v 2, task equal to the stub task path, complete true")
def _():
    d = snap("status", "basic")
    doc_ok(d)
    need(d.get("task") == ":app:testDebugUnitTest", "task %r" % d.get("task"))
    need(d.get("complete") is True, "complete %r" % d.get("complete"))


@case("L5: a failed test gives one record kind test with class, name and one entry per getFailures element")
def _():
    d = snap("status", "basic")
    tr = [r for r in d["records"] if r.get("kind") == "test"]
    need(sorted(r["test"] for r in tr) == ["tF1", "tF2"], "test records: %s" % [r["test"] for r in tr])
    for r in tr:
        need(r["class"] == "com.acme.FooTest", "class %r" % r["class"])
    f1 = test_recs(d)["tF1"]["failures"]
    need(len(f1) == 2, "tF1 has %d failure entries" % len(f1))
    need([f["dmsg"] for f in f1] == ["detail 1", "detail 2"], "dmsg %s" % [f.get("dmsg") for f in f1])
    need([f["dtype"] for f in f1] == ["java.lang.AssertionError"] * 2, "dtype %s" % [f.get("dtype") for f in f1])
    need([f["top"]["message"] for f in f1] == ["boom1", "boom2"], "top messages %s" % [f["top"].get("message") for f in f1])
    need(all(f["top"]["type"] == "T" for f in f1), "top types %s" % [f["top"].get("type") for f in f1])
    f2 = test_recs(d)["tF2"]["failures"]
    need(len(f2) == 1, "tF2 has %d failure entries" % len(f2))


@case("L5: passed and skipped tests give no record")
def _():
    d = snap("status", "basic")
    names = [r.get("test") for r in d["records"]]
    need("tOk" not in names and "tSkip" not in names, "records: %s" % names)


@case("L5: a failing suite below the root gives kind suite only when it has failures")
def _():
    d = snap("status", "basic")
    su = [r for r in d["records"] if r.get("kind") == "suite"]
    need(len(su) == 1, "suite records: %d (%s)" % (len(su), su))
    need(len(su[0]["failures"]) == 1, "suite record failures: %d" % len(su[0]["failures"]))
    need(all(r.get("kind") in ("test", "suite") for r in d["records"]), "unknown record kinds")


# ---------------------------------------------------------------- L6
def _flag(key, want_flag, want_complete):
    r = ses("status", key)
    no_escapes(r)
    d = snap("status", key)
    doc_ok(d)
    if want_flag:
        need(d.get("no_records_for_failed_task") is True, "flag missing/not true: %r" % d.get("no_records_for_failed_task", "<absent>"))
    else:
        need("no_records_for_failed_task" not in d, "flag present: %r" % d.get("no_records_for_failed_task"))
    if want_complete is not None:
        need(d.get("complete") is want_complete, "complete %r" % d.get("complete"))
    return d


@case("L6: root FAILURE, no record, nothing dropped: flag is true")
def _():
    d = _flag("flagNoRecords", True, True)
    need(d["records"] == [], "records not empty")


@case("L6: root FAILURE with only a skipped test: no record, nothing dropped: flag is true")
def _():
    _flag("flagSkipRoot", True, True)


@case("L6: passing root: flag absent")
def _():
    _flag("flagPassing", False, True)


@case("L6: root FAILURE with a record: flag absent")
def _():
    _flag("flagRecord", False, True)


@case("L6: root FAILURE with a dropped record (caught error): flag absent")
def _():
    _flag("flagLost", False, False)


@case("L6: root FAILURE with more than 2000 failures (drop): flag absent")
def _():
    ses("cap", "cap")
    d = snap("cap", "cap")
    need("no_records_for_failed_task" not in d, "flag present")


# ---------------------------------------------------------------- L7
def _strip_stop(d):
    d = dict(d)
    d.pop("task_stop", None)
    return d


@case("L7: the first write (root afterSuite) has no task_stop")
def _():
    ses("stop", "main")
    d = snap("stop", "main", "first")
    need("task_stop" not in d, "task_stop in the first write")


@case("L7: after afterTask with a failure the file gets task_stop by a second write, rest equal")
def _():
    r = ses("stop", "main")
    need(r.get("afterTaskClosures", 0) >= 1, "no gradle.taskGraph.afterTask closure was registered")
    no_escapes(r)
    a, b = snap("stop", "main", "first"), snap("stop", "main")
    need(b.get("task_stop") == "timeout", "task_stop %r" % b.get("task_stop", "<absent>"))
    need(_strip_stop(b) == a, "the second write differs from the first beyond task_stop")
    a2 = snap("stop", "noRecordsFlag", "first")
    b2 = snap("stop", "noRecordsFlag")
    need(a2.get("no_records_for_failed_task") is True and b2.get("no_records_for_failed_task") is True, "flag not kept")
    need(b2.get("task_stop") == "process_exit" and _strip_stop(b2) == a2, "second write differs (flag case): %s" % b2.get("task_stop"))


@case("L7: task_stop is a top-level key, never inside a record")
def _():
    ses("stop", "main")
    b = snap("stop", "main")
    need("task_stop" in b, "no task_stop key at top level")
    need(not find_key(b.get("records"), "task_stop"), "task_stop found inside the records")


@case("L7: the second write is built from memory (file replaced by unrelated bytes between hooks)")
def _():
    ses("stop", "main")
    b = snap("stop", "main")
    a = snap("stop", "main", "first")
    need(_strip_stop(b) == a and b.get("task_stop") == "timeout", "second write was influenced by the disk content")


# ---------------------------------------------------------------- L7b
@case("L7b: root afterSuite never fired: afterTask writes nothing")
def _():
    r = ses("stop", "noRoot")
    need(r.get("afterTaskClosures", 0) >= 1, "no afterTask closure registered")
    no_escapes(r)
    need(r["listing"] == [], "folder: %s" % r["listing"])


@case("L7b: state.failure null: nothing added and the file is not rewritten")
def _():
    r = ses("stop", "nullFail")
    no_escapes(r)
    need(r.get("afterTaskClosures", 0) >= 1, "no afterTask closure registered")
    need(r["after"] == "SENTINEL", "the file was rewritten")
    need(r["listing"] == [["ck-failures.json", "file"]], "folder: %s" % r["listing"])


@case("L7b: afterTask body failure (state.failure getter throws): first file stays, nothing escapes")
def _():
    r = ses("stop", "boomState")
    no_escapes(r)
    need(r.get("afterTaskClosures", 0) >= 1, "no afterTask closure registered")
    need(snap_bytes("stop", "boomState", "first") == snap_bytes("stop", "boomState"), "the file changed")
    need(r["listing"] == [["ck-failures.json", "file"]], "folder: %s" % r["listing"])


@case("L7b: afterTask write failure (output location getter throws): first file stays, nothing escapes")
def _():
    r = ses("stop", "failLoc")
    no_escapes(r)
    need(r.get("afterTaskClosures", 0) >= 1, "no afterTask closure registered")
    need(snap_bytes("stop", "failLoc", "first") == snap_bytes("stop", "failLoc"), "the file changed")


@case("L7b: a missing gradle.taskGraph.afterTask (registration throws) does not break the rest")
def _():
    r = ses("stop", "regThrows")
    no_escapes(r)
    need(r.get("listeners") == 1, "test listener not registered: %s" % r.get("listeners"))
    d = snap("stop", "regThrows")
    need([x["test"] for x in d["records"]] == ["tF"], "records %s" % d["records"])


@case("L7b: after a failed afterTask the next afterTask still works")
def _():
    r = ses("stop", "nextAfterTask")
    no_escapes(r)
    need(snap("stop", "nextAfterTask").get("task_stop") == "timeout", "task_stop missing after recovery")


# ---------------------------------------------------------------- L8
ABSENT = "<absent>"
CLASSIFY = [
    ("L8", "timeout_basic", "timeout"), ("L8", "timeout_suffix", "timeout"), ("L8", "timeout_direct", "timeout"),
    ("L8", "timeout_deep_first_ok", "timeout"),
    ("L8", "timeout_wrongclass", "other"), ("L8", "timeout_notprefix", "other"), ("L8", "timeout_otherge", "other"),
    ("L8", "pe_twf_pee", "process_exit"), ("L8", "pe_twf_only", "process_exit"), ("L8", "pe_pee_only", "process_exit"),
    ("L8", "pe_pee_other", "other"), ("L8", "pe_pee_nullmsg", "other"),
    ("L8", "ver_mve", ABSENT), ("L8", "ver_mve_othermsg", ABSENT), ("L8", "ver_mve_alone", ABSENT), ("L8", "ver_msg_top", ABSENT),
    ("L8", "order_timeout_then_pe", "timeout"), ("L8", "order_pe_then_timeout", "timeout"),
    ("L8", "order_mve_then_pe", "process_exit"), ("L8", "order_pe_then_mve", "process_exit"),
    ("L8", "order_mve_then_timeout", "timeout"), ("L8", "order_timeout_then_mve", "timeout"),
    ("L8", "order_x_then_mve", ABSENT),
    ("L8", "other_plain", "other"), ("L8", "other_single", "other"),
    ("L8", "cycle_plain", "other"), ("L8", "cycle_self", "other"),
    ("L8", "badcause_first", "other"), ("L8", "badcause_before_marker", "other"),
    ("L8", "badmsg_timeoutclass", "other"), ("L8", "badmsg_before_marker", "other"),
    ("L8", "cycle_marker", "timeout"),
    ("L8", "sub_timeout", "timeout"),
    ("L8", "depth_11th", "timeout"), ("L8", "depth_11th_pe", "process_exit"),
    ("L8b", "neg_test_markers", ABSENT), ("L8b", "neg_test_markers_bare", ABSENT),
]


def stop_value(key):
    r = ses("classify", key)
    no_escapes(r)
    need(r.get("afterTaskClosures", 0) >= 1, "no afterTask closure registered")
    d = snap("classify", key)
    v = d.get("task_stop", ABSENT)
    need(v is not None, "task_stop is null")
    return v


for _sid, _k, _want in CLASSIFY:
    def _mk(k=_k, want=_want):
        def f():
            v = stop_value(k)
            need(v == want, "task_stop %r, wanted %r" % (v, want))
        return f
    case("%s: %s -> %s" % (_sid, _k, "no task_stop key" if _want == ABSENT else _want))(_mk())


for _k in ("depth_12th", "depth_12th_pe", "depth_15th"):
    def _mk(k=_k):
        def f():
            v = stop_value(k)
            need(v in ("other", ABSENT), "marker beyond the 10-step limit was used: task_stop %r" % v)
        return f
    case("L8b: %s: marker beyond the walk limit never gives the marker's value" % _k)(_mk())


for _k in ("l8c_internal_markers", "l8c_internal_plain", "l8c_odd_pe_text"):
    def _mk(k=_k):
        def f():
            v = stop_value(k)
            need(v not in ("timeout", "process_exit"), "unrelated internal link produced %r" % v)
        return f
    case("L8c: %s: unrelated Gradle-internal link does not give timeout/process_exit" % _k)(_mk())


@case("L7c: task_stop is never null and only timeout, process_exit or other (all chains)")
def _():
    seen = 0
    for _sid, k, _w in CLASSIFY:
        v = stop_value(k)
        if v != ABSENT:
            need(v in ("timeout", "process_exit", "other"), "%s: task_stop %r" % (k, v))
            seen += 1
    need(seen > 0, "no chain produced a task_stop at all")


@case("L7c: the key is left out (not null) in the verification case")
def _():
    for k in ("ver_mve", "neg_test_markers"):
        r = ses("classify", k)
        d = snap("classify", k)
        need("task_stop" not in d, "%s: task_stop present: %r" % (k, d.get("task_stop")))
        need(r.get("afterTaskClosures", 0) >= 1, "no afterTask closure registered")


# ---------------------------------------------------------------- L9 L10
def one_top(name):
    r = ses("caps", name)
    no_escapes(r)
    d = snap("caps", name)
    doc_ok(d)
    rec = test_recs(d).get("tF")
    need(rec is not None, "no record for the failed test (records: %s)" % [x.get("test") for x in d["records"]])
    need(len(rec["failures"]) == 1, "failure entries: %d" % len(rec["failures"]))
    return d, rec, rec["failures"][0]["top"]


@case("L9: a cause cycle (a -> b -> a) terminates and the cut node is partial")
def _():
    _d, _rec, top = one_top("cycle2")
    path = cause_path(top)
    need(any(n.get("partial") is True for n in path), "no partial node on the cause path (length %d)" % len(path))


@case("L9: a self-cause terminates and the cut node is partial")
def _():
    _d, _rec, top = one_top("cycleSelf")
    path = cause_path(top)
    need(any(n.get("partial") is True for n in path), "no partial node on the cause path (length %d)" % len(path))


@case("L9: a cause chain of 30 links is cut at the depth limit and marked partial")
def _():
    _d, _rec, top = one_top("chain30")
    path = cause_path(top)
    need(len(path) < 30, "chain was not cut: %d nodes" % len(path))
    need(any(n.get("partial") is True for n in path), "no partial node")


@case("L9: a cause chain of 40 links is cut and marked partial")
def _():
    _d, _rec, top = one_top("chain40")
    path = cause_path(top)
    need(len(path) < 40, "chain was not cut: %d nodes" % len(path))
    need(any(n.get("partial") is True for n in path), "no partial node")


@case("L9: control: a chain of 5 links is kept whole and not partial")
def _():
    _d, _rec, top = one_top("chain5")
    path = cause_path(top)
    need([n.get("message") for n in path] == ["link%d" % i for i in range(5)], "messages %s" % [n.get("message") for n in path])
    need(not any(n.get("partial") for n in path), "a node is partial")


@case("L9: a failure with more than 300 nodes is cut at the node limit and marked partial")
def _():
    _d, _rec, top = one_top("wide421")
    nodes = list(iter_nodes(top))
    need(len(nodes) < 421, "nothing was cut: %d nodes" % len(nodes))
    need(any(n.get("partial") is True for n in nodes), "no partial node")


@case("L9: control: a tree of 21 nodes is kept whole and not partial")
def _():
    _d, _rec, top = one_top("wide21")
    nodes = list(iter_nodes(top))
    need(len(nodes) == 21, "%d nodes" % len(nodes))
    need(not any(n.get("partial") for n in nodes), "a node is partial")


@case("L10: a trace of 1025 frames: frames_total 1025, 1024 kept, node partial")
def _():
    _d, _rec, top = one_top("f1025")
    need(top.get("frames_total") == 1025, "frames_total %r" % top.get("frames_total"))
    need(len(top.get("frames", [])) == 1024, "frames kept %d" % len(top.get("frames", [])))
    need(top.get("partial") is True, "node not partial")


@case("L10: a trace of exactly 1024 frames: all kept, not partial")
def _():
    _d, _rec, top = one_top("f1024")
    need(top.get("frames_total") == 1024 and len(top.get("frames", [])) == 1024, "total %r kept %d" % (top.get("frames_total"), len(top.get("frames", []))))
    need(top.get("partial") is False, "partial %r" % top.get("partial"))


@case("L10: a short trace: frames_total equals the frames kept and the node is not partial")
def _():
    _d, _rec, top = one_top("f7")
    need(top.get("frames_total") == 7 and len(top["frames"]) == 7, "total %r kept %d" % (top.get("frames_total"), len(top["frames"])))
    need(top.get("partial") is False, "partial %r" % top.get("partial"))


@case("L10: frame fields c, m, f, l (line -1 unknown, -2 native)")
def _():
    _d, _rec, top = one_top("frameFields")
    fr = top["frames"]
    need(len(fr) == 3, "frames %s" % fr)
    need(fr[0] == {"c": "pkg.Alpha", "m": "run", "f": "Alpha.java", "l": 42}, "frame 0: %s" % fr[0])
    need(fr[1].get("c") == "pkg.Beta" and fr[1].get("m") == "go" and fr[1].get("l") == -1, "frame 1: %s" % fr[1])
    need(fr[2].get("c") == "pkg.Native" and fr[2].get("l") == -2, "frame 2: %s" % fr[2])


@case("L10: in_common counts the trailing frames equal to the enclosing trace; 0 for the top node")
def _():
    _d, _rec, top = one_top("common")
    need(top.get("in_common") == 0, "top in_common %r" % top.get("in_common"))
    need(top["cause"] is not None and top["cause"].get("in_common") == 2, "cause in_common %r" % (top["cause"] or {}).get("in_common"))
    need(top["suppressed"] and top["suppressed"][0].get("in_common") == 0, "suppressed in_common %r" % [s.get("in_common") for s in top["suppressed"]])


@case("L10b: 21 suppressed: suppressed_total 21, 20 kept, node partial")
def _():
    _d, _rec, top = one_top("sup21")
    need(top.get("suppressed_total") == 21, "suppressed_total %r" % top.get("suppressed_total"))
    need(len(top["suppressed"]) == 20, "kept %d" % len(top["suppressed"]))
    need(top.get("partial") is True, "node not partial")


@case("L9: a cycle through suppressed (x suppresses y, y suppresses x) terminates and a node is partial")
def _():
    _d, _rec, top = one_top("supCycle")
    nodes = list(iter_nodes(top))
    need(len(nodes) < 100, "the suppressed cycle was not cut: %d nodes" % len(nodes))
    need(any(n.get("partial") is True for n in nodes), "no partial node")


@case("L10b: a throwing getSuppressed gives partial, the other fields are written, nothing escapes")
def _():
    _d, _rec, top = one_top("supThrows")
    need(top.get("partial") is True, "node not partial")
    need(top.get("message") == "sbroken" and top.get("frames_total") == 3, "other fields missing: %s" % {k: top.get(k) for k in ("message", "frames_total")})
    need(top.get("cause") is not None and top["cause"].get("message") == "inner", "the cause was lost")


@case("L10b: control: 20 suppressed are all kept and not partial")
def _():
    _d, _rec, top = one_top("sup20")
    need(top.get("suppressed_total") == 20 and len(top["suppressed"]) == 20, "total %r kept %d" % (top.get("suppressed_total"), len(top["suppressed"])))
    need(top.get("partial") is False, "partial %r" % top.get("partial"))


def _getter_case(name, pred_bad):
    r = ses("caps", name)
    no_escapes(r)
    d = snap("caps", name)
    recs = test_recs(d)
    need("bad" in recs and "good" in recs, "records %s" % list(recs))
    bad_top = recs["bad"]["failures"][0]["top"]
    pred_bad(bad_top, recs["bad"]["failures"][0])
    for n in rec_nodes(recs["good"]):
        need(n.get("partial") is False, "the other failure became partial")
    gt = recs["good"]["failures"][0]["top"]
    need(gt.get("message") == "goodone" and gt.get("frames_total") == 4, "the other failure was damaged: %s" % {k: gt.get(k) for k in ("message", "frames_total")})


@case("L10c: throwing getMessage: node partial, other fields written, nothing escapes")
def _():
    def p(t, _f):
        need(t.get("partial") is True, "node not partial")
        need(t.get("type") == "T" and t.get("frames_total") == 4 and len(t.get("frames", [])) == 4, "other node fields missing: %s" % {k: t.get(k) for k in ("type", "frames_total")})
    _getter_case("g_msg", p)


@case("L10c: throwing getStackTrace: node partial, other fields written, nothing escapes")
def _():
    def p(t, _f):
        need(t.get("partial") is True, "node not partial")
        need(t.get("type") == "T" and t.get("message") == "badone", "other node fields missing: %s" % {k: t.get(k) for k in ("type", "message")})
    _getter_case("g_stack", p)


@case("L10c: throwing getCause: node partial, other fields written, nothing escapes")
def _():
    def p(t, _f):
        need(t.get("partial") is True, "node not partial")
        need(t.get("type") == "T" and t.get("message") == "badone" and t.get("frames_total") == 4, "other node fields missing")
    _getter_case("g_cause", p)


@case("L10c: throwing toString of the top exception: ts null and the node is NOT partial")
def _():
    def p(t, f):
        need("ts" in f and f["ts"] is None, "ts %r" % f.get("ts", "<missing>"))
        need("ts_len" not in f and "ts_sha" not in f, "null ts has _len/_sha")
        need(t.get("partial") is False, "node partial because of toString")
        need(t.get("message") == "badone", "message %r" % t.get("message"))
    _getter_case("g_ts", p)


@case("L10c: throwing details.getClassName: dtype null, record still written")
def _():
    def p(_t, f):
        need("dtype" in f and f["dtype"] is None, "dtype %r" % f.get("dtype", "<missing>"))
    _getter_case("g_dcls", p)


@case("L10c: throwing details.getMessage: dmsg null, record still written")
def _():
    def p(_t, f):
        need("dmsg" in f and f["dmsg"] is None, "dmsg %r" % f.get("dmsg", "<missing>"))
        need("dmsg_len" not in f and "dmsg_sha" not in f, "null dmsg has _len/_sha")
    _getter_case("g_dmsg", p)


def _frames_kept(rec):
    return sum(len(n.get("frames", [])) for n in rec_nodes(rec))


@case("L10d: a failure above the per-failure frame budget is kept, marked partial, frames_total stays real")
def _():
    _d, rec, top = one_top("budgetFailure")
    nodes = list(iter_nodes(top))
    need(any(n.get("partial") is True for n in nodes), "no node partial")
    need(all(n.get("frames_total") == 1024 for n in nodes if n.get("type") != "<cut>"), "frames_total is not the real count: %s" % [n.get("frames_total") for n in nodes][:30])
    need(_frames_kept(rec) < 24 * 1024, "nothing was cut: %d frames kept" % _frames_kept(rec))


@case("L10d: after the per-task frame budget is spent a later failure is kept and marked partial")
def _():
    r = ses("caps", "budgetTask")
    no_escapes(r)
    d = snap("caps", "budgetTask")
    recs = test_recs(d)
    need(sorted(recs) == ["t0", "t1", "t2", "t3", "t4"], "records %s (a record was dropped instead of marked partial)" % sorted(recs))
    need(not any(n.get("partial") for n in rec_nodes(recs["t0"])), "the first failure is partial although far below any budget")
    need(any(n.get("partial") is True for n in rec_nodes(recs["t4"])), "the last failure is not partial")
    for t in recs.values():
        need(all(n.get("frames_total") == 1024 for n in rec_nodes(t) if n.get("type") != "<cut>"), "frames_total is not the real count")
    need(sum(_frames_kept(t) for t in recs.values()) < 5 * 15 * 1024, "no frame was cut anywhere")


# ---------------------------------------------------------------- L11
@case("L11: more than 2000 failed tests: exactly the first 2000 kept intact, complete false")
def _():
    r = ses("cap", "cap")
    no_escapes(r)
    d = snap("cap", "cap")
    need(d.get("complete") is False, "complete %r" % d.get("complete"))
    names = [x.get("test") for x in d["records"]]
    want = ["t%06d" % i for i in range(2000)]
    need(len(names) == 2000, "%d records" % len(names))
    need(sorted(names) == want, "the kept records are not the first 2000 tests")
    for x in d["records"]:
        i = int(x["test"][1:])
        need(x["kind"] == "test" and x["class"] == "com.acme.FooTest" and len(x["failures"]) == 1, "record damaged: %s" % x["test"])
        f = x["failures"][0]
        need(f["dmsg"] == "d%d" % i and f["top"]["message"] == "m%d" % i, "record content damaged: %s" % x["test"])


@case("L14: a complete file with 2000 records is at most B bytes")
def _():
    ses("cap", "cap2000")
    sz = len(snap_bytes("cap", "cap2000"))
    need(snap("cap", "cap2000").get("complete") is True, "complete is not true")
    need(sz <= B, "complete file is %d bytes > B" % sz)


@case("L11: control: exactly 2000 failed tests are all kept and complete stays true")
def _():
    ses("cap", "cap2000")
    d = snap("cap", "cap2000")
    need(len(d["records"]) == 2000 and d.get("complete") is True, "%d records, complete %r" % (len(d["records"]), d.get("complete")))


# ---------------------------------------------------------------- L12
def _text_src():
    r = ses("text", "texts")
    no_escapes(r)
    d = snap("text", "texts")
    return r["src"], test_recs(d)


@case("L12: message: CR/CRLF become LF before _len and _sha; _len is UTF-8 bytes; prefix at most 8000 (short and long)")
def _():
    src, recs = _text_src()
    check_text(recs["short"]["failures"][0]["top"], "message", src["short1"], "short")
    check_text(recs["long"]["failures"][0]["top"], "message", src["long1"], "long")


@case("L12: dmsg: CR/CRLF become LF before _len and _sha; _len is UTF-8 bytes; prefix at most 8000 (short and long)")
def _():
    src, recs = _text_src()
    check_text(recs["short"]["failures"][0], "dmsg", "p\r\nq\rr \u00e9\u20ac\U0001F600", "short")
    check_text(recs["long"]["failures"][0], "dmsg", src["long1"] + "dm", "long")


@case("L12: xm is the details class name, \": \", then the details message (whole text hashed)")
def _():
    src, recs = _text_src()
    check_text(recs["short"]["failures"][0], "xm", "x.Cls: p\r\nq\rr \u00e9\u20ac\U0001F600", "short")
    check_text(recs["long"]["failures"][0], "xm", "x.Cls: " + src["long1"] + "dm", "long")


@case("L12: ts: CR/CRLF become LF before _len and _sha; _len is UTF-8 bytes; prefix at most 8000 (short and long)")
def _():
    src, recs = _text_src()
    check_text(recs["short"]["failures"][0], "ts", "t\r\nu\rv \u00e9", "short")
    check_text(recs["long"]["failures"][0], "ts", src["long1"] + "ts", "long")


@case("L12: null texts are stored as null with no _len or _sha (message, dmsg, ts)")
def _():
    _src, recs = _text_src()
    f = recs["nulls"]["failures"][0]
    check_text(f["top"], "message", None, "nulls")
    check_text(f, "dmsg", None, "nulls")
    check_text(f, "ts", None, "nulls")


@case("L12: xm is the class name alone when the details message is null")
def _():
    _src, recs = _text_src()
    check_text(recs["nulls"]["failures"][0], "xm", "x.Cls", "nulls")
    check_text(recs["nodmsg"]["failures"][0], "xm", "x.Other", "nodmsg")
    need(recs["nodmsg"]["failures"][0]["top"]["message"] == "has message", "message damaged")


# ---------------------------------------------------------------- L13 L13b L13c
FAULT_TEST_CAUSES = ["getFailures", "rawFailure", "nullFrame", "nullStackArray", "detailsNull", "getMessage",
                     "getStackTrace", "getCause", "resultType", "descName", "descClass"]
FAULT_OTHER = ["nestedSuite", "nestedSuiteType", "rootBad", "afterTaskBad"]
HARD_LOSS = ["getFailures", "resultType", "nestedSuite", "nestedSuiteType"]


def _fault_ok(k):
    r = ses("fault", k)
    no_escapes(r)
    return r


@case("L13: control run (no injected error) works and gives records t1 and t2 with task_stop")
def _():
    _fault_ok("base")
    d = snap("fault", "base", "a")
    need(sorted(test_recs(d)) == ["t1", "t2"], "records %s" % sorted(test_recs(d)))
    need(snap("fault", "base").get("task_stop") == "timeout", "task_stop missing in the control run")


for _k in FAULT_TEST_CAUSES + FAULT_OTHER:
    def _mk(k=_k):
        def f():
            _fault_ok(k)
            d = snap("fault", k, "a")
            recs = test_recs(d)
            need("t1" in recs and "t2" in recs, "the next callback did not work: records %s" % sorted(recs))
        return f
    case("L13: %s: nothing reaches the caller and the next callback still works" % _k)(_mk())


@case("L13: a failed root afterSuite does not leave the listener broken (later root writes the file)")
def _():
    _fault_ok("rootRecover")
    d = snap("fault", "rootRecover")
    need("t1" in test_recs(d), "records %s" % sorted(test_recs(d)))


@case("L13: a failed afterTask does not leave the listener broken (later afterTask writes task_stop)")
def _():
    _fault_ok("taskRecover")
    need(snap("fault", "taskRecover").get("task_stop") == "timeout", "task_stop missing after recovery")


def _unchanged_vs_base(k):
    base = test_recs(snap("fault", "base", "a"))
    d = snap("fault", k, "a")
    recs = test_recs(d)
    for t in ("t1", "t2"):
        need(t in recs and recs[t] == base[t], "record %s differs from the control run or is missing" % t)
    need("no_records_for_failed_task" not in d, "flag written")
    return d, recs


for _k in FAULT_TEST_CAUSES + FAULT_OTHER:
    def _mk(k=_k):
        def f():
            _fault_ok(k)
            d, recs = _unchanged_vs_base(k)
            if k in HARD_LOSS:
                need(d.get("complete") is False, "a record/callback was lost but complete is %r" % d.get("complete"))
            elif k in FAULT_TEST_CAUSES:
                need(d.get("complete") is False or "bad" in recs or len(recs) > 2,
                     "the failing test vanished silently (complete true, no record)")
        return f
    case("L13b: %s: loss is visible, earlier records unchanged, no flag" % _k)(_mk())


@case("L13b: the ROOT afterSuite body itself throws (result type getter): complete false, no flag, nothing escapes, next root works")
def _():
    r = ses("fault", "rootOnly")
    no_escapes(r)
    d = snap("fault", "rootOnly")
    doc_ok(d)
    need(d.get("complete") is False, "the root body was lost to a caught error but complete is %r" % d.get("complete"))
    need("no_records_for_failed_task" not in d, "flag written after a lost callback body")


def _rec_t1_kept(d):
    need([x["test"] for x in d["records"]] == ["t1"], "records %s" % [x.get("test") for x in d["records"]])
    need(d["records"][0]["failures"][0]["top"]["message"] == "first", "record damaged")


@case("L13b: root body fails on getParent with a record present: injected, nothing escapes, record kept, complete false, no flag")
def _():
    r = ses("fault", "rootParent")
    no_escapes(r)
    need(r.get("parentCalls", 0) >= 1, "the injected getParent failure was never reached (counter %r): the case proves nothing" % r.get("parentCalls"))
    d = snap("fault", "rootParent")
    doc_ok(d)
    _rec_t1_kept(d)
    need(d.get("complete") is False, "the root body was lost to a caught error but complete is %r" % d.get("complete"))
    need("no_records_for_failed_task" not in d, "flag written after a lost callback body")
    if os.path.isfile(snap_path("fault", "rootParent", "after_bad")):
        mid = snap("fault", "rootParent", "after_bad")
        need(mid.get("complete") is not True, "a file written by the failed root body claims complete true")
        need("no_records_for_failed_task" not in mid, "flag written by the failed root body")


@case("L13b: root write fails (unwritable folder) with a record present: injected, nothing escapes, record kept, complete false, no flag")
def _():
    r = ses("fault", "rootWrite")
    need(not r.get("cannotInject"), "cannot inject a write failure with a read-only folder (running as root?): run the suite as a normal user")
    no_escapes(r)
    need(r.get("fileAfterFail") is False, "the write was not prevented (a file exists after the injected failure): the case proves nothing")
    need(r.get("listingAfterFail") == [], "folder after the failed write: %s" % r.get("listingAfterFail"))
    d = snap("fault", "rootWrite")
    doc_ok(d)
    _rec_t1_kept(d)
    need(d.get("complete") is False, "the root write was lost to a caught error but complete is %r" % d.get("complete"))
    need("no_records_for_failed_task" not in d, "flag written after a lost write")


@case("L13b: the only failed test is lost: complete false, no records and NO no_records_for_failed_task flag")
def _():
    _fault_ok("lostOnly")
    d = snap("fault", "lostOnly")
    need(d.get("complete") is False, "complete %r" % d.get("complete"))
    need("no_records_for_failed_task" not in d, "flag written after a drop")


@case("L13c: the listener only reads the stub results and descriptors (getters), nothing is thrown at the stub task")
def _():
    bad = []
    for k in ["base"] + FAULT_TEST_CAUSES + FAULT_OTHER + ["readonly", "rootRecover", "taskRecover", "lostOnly", "rootParent", "rootWrite"]:
        r = ses("fault", k)
        if r.get("badCalls"):
            bad.append((k, r["badCalls"]))
        no_escapes(r)
    need(not bad, "non-getter calls on stub results/descriptors: %s" % bad)


# ---------------------------------------------------------------- L14
def _budget():
    b = scn("budget")
    need("under" in b and "over" in b and "huge" in b, "budget scenario incomplete: %s" % list(b))
    return b


@case("L14: input just under B: complete true with all records, file at most B bytes (also after the task_stop rewrite)")
def _():
    b = _budget()
    u = ses("budget", "under")
    no_escapes(u)
    d = snap("budget", "under")
    need(d.get("complete") is True, "complete %r" % d.get("complete"))
    need(len(d["records"]) == b["k"] + 1, "records %d, wanted %d" % (len(d["records"]), b["k"] + 1))
    sz = len(snap_bytes("budget", "under"))
    need(sz <= B, "complete file is %d bytes > B" % sz)
    need(abs(sz - b["target"]) < 2000, "calibration drifted: file %d bytes vs target %d" % (sz, b["target"]))
    f = snap("budget", "under", "final")
    need(f.get("task_stop") == "timeout" and f.get("complete") is True, "task_stop rewrite: %r" % f.get("task_stop"))
    need(len(snap_bytes("budget", "under", "final")) <= B + HEADER_ALLOWANCE, "rewritten file too large")


@case("L14: input just over B: complete false, flag absent, earlier records unchanged, last record not recorded")
def _():
    b = _budget()
    ses("budget", "over")
    d = snap("budget", "over")
    u = snap("budget", "under")
    need(d.get("complete") is False, "complete %r" % d.get("complete"))
    need("no_records_for_failed_task" not in d, "flag written")
    need(d["records"] == u["records"][:b["k"]], "the kept records differ from the same records of the under run (count %d, wanted %d)" % (len(d["records"]), b["k"]))


@case("L14: a file with complete false is at most B plus a header allowance and below 8 MiB (also after task_stop)")
def _():
    _budget()
    ses("budget", "over")
    for tag in (None, "final"):
        sz = len(snap_bytes("budget", "over", tag))
        need(sz <= B + HEADER_ALLOWANCE, "incomplete file %s is %d bytes (> B + allowance)" % (tag or "first", sz))
        need(sz < EIGHT_MIB, "incomplete file is %d bytes (>= 8 MiB)" % sz)


@case("L14: after exhaustion no later failure is captured and its getMessage/getStackTrace are called zero times")
def _():
    b = _budget()
    o = ses("budget", "over")
    need(o["later"] == [[0, 0], [0, 0], [0, 0]], "getMessage/getStackTrace calls of later failures: %s" % o["later"])
    d = snap("budget", "over")
    need(not any(x["test"].startswith("later") for x in d["records"]), "a later failure was recorded")
    need(len(d["records"]) == b["k"], "records %d" % len(d["records"]))


@case("L14: the file and the task_stop rewrite are written as usual after exhaustion")
def _():
    _budget()
    ses("budget", "over")
    f = snap("budget", "over", "final")
    need(f.get("task_stop") == "timeout" and f.get("complete") is False, "task_stop %r complete %r" % (f.get("task_stop"), f.get("complete")))
    need("no_records_for_failed_task" not in f, "flag written")


@case("L14: one failure above 8 MiB within the caps (300 nodes of 8000 control characters): complete false, no flag, file below 8 MiB")
def _():
    h = _budget()["huge"]
    need(h.get("evalError") is None and h.get("bodyError") is None, "harness: %s" % (h.get("evalError") or h.get("bodyError")))
    no_escapes(h)
    d = snap("budget", "huge")
    need(d.get("complete") is False, "complete %r" % d.get("complete"))
    need("no_records_for_failed_task" not in d, "flag written")
    need(h["size"] < EIGHT_MIB, "file is %d bytes (>= 8 MiB)" % h["size"])
    need(h["finalSize"] < EIGHT_MIB, "file after the task_stop rewrite is %d bytes (>= 8 MiB)" % h["finalSize"])


@case("L14b: a file that is exhausted still parses as version 2 with a records list (the reader refuses it by complete)")
def _():
    _budget()
    ses("budget", "over")
    doc_ok(snap("budget", "over"))


# ---------------------------------------------------------------- L15
@case("L15: single thread: 2005 failing calls give exactly 2000 records, complete false, the first 2000 unchanged")
def _():
    ses("cap", "cap")
    d = snap("cap", "cap")
    need(len(d["records"]) == 2000, "%d records" % len(d["records"]))
    need(d.get("complete") is False, "complete %r" % d.get("complete"))
    need(sorted(x["test"] for x in d["records"]) == ["t%06d" % i for i in range(2000)], "records are not the first 2000")


@case("L15: latch: two failures racing for the 2000th slot: exactly 2000 records (never 2001), complete false")
def _():
    r = ses("latch")
    need(r.get("entered") is True, "thread A never reached getFailures (the listener does not call it in afterTest?)")
    need(r.get("joined") is True, "the threads did not finish")
    no_escapes(r)
    d = snap("latch", "latch")
    names = sorted(x["test"] for x in d["records"])
    need(len(names) == 2000, "%d records" % len(names))
    need(d.get("complete") is False, "complete %r" % d.get("complete"))
    need(names[:1999] == ["t%06d" % i for i in range(1999)], "the earlier 1999 records changed")
    need(sum(1 for n in names if n in ("tA", "tB")) == 1, "records for A/B: %s" % [n for n in names if n in ("tA", "tB")])


@case("L15: latch: a second thread does not finish while the first is blocked inside the recording (one lock)")
def _():
    r = ses("latch")
    need(r.get("entered") is True, "thread A never reached getFailures")
    need(r.get("bDoneWhileABlocked") is False, "thread B finished while A was blocked inside the recording")


# ---------------------------------------------------------------- L16
@case("L16: the file has no line starting with import")
def _():
    sep = os.environ.get("SEP_UNDER_TEST")
    need(bool(sep), "SEP_UNDER_TEST is not set")
    p = os.path.join(sep, LISTENER_REL)
    need(os.path.isfile(p), "listener not found: %s" % p)
    with open(p, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    bad = [i + 1 for i, ln in enumerate(lines) if re.match(r"\s*import\b", ln)]
    need(not bad, "import lines at: %s" % bad)


@case("L16: the file evaluates against the Gradle API and the JDK only (compiled and run by the harness)")
def _():
    r = ses("reg", "ccFalse")
    need(r["listeners"] == [1, 1, 1, 1], "listener did not register after evaluation")


# ================================================================ main
def main():
    passed = 0
    total = len(CASES)
    for name, fn in CASES:
        try:
            fn()
            print("PASS " + name)
            passed += 1
        except Fail as e:
            print("FAIL %s :: %s" % (name, e))
        except Exception as e:  # a harness-side bug must show as a FAIL, never as a skip
            print("FAIL %s :: unexpected %s: %s" % (name, type(e).__name__, e))
    if Run.error:
        print("NOTE: %s" % Run.error)
    elif passed != total and Run.log:
        print("NOTE: harness log tail: " + Run.log[-600:].replace("\n", " | "))
    if Run.tmp and not os.environ.get("H12_KEEP_TMP"):
        shutil.rmtree(Run.tmp, ignore_errors=True)
    print("TOTAL passed %d / %d" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())

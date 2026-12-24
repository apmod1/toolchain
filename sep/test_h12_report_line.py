#!/usr/bin/env python3
"""H12 sheet 2 blind suite: the 'TEST DID NOT FINISH' report line. Standard library only.
Programs are located ONLY through SEP_UNDER_TEST (the `sep` folder)."""
import pwd, inspect, os, sys, re, json, time, shutil, hashlib, subprocess, tempfile, glob, traceback, textwrap, stat

SEP = os.environ.get("SEP_UNDER_TEST", "")
RUNNER = os.path.join(SEP, "runner", "ck_run.py")
LISTENER = os.path.join(SEP, "ckrunner", "ck-structured-failures.init.gradle")
TASK = ":app:testDebugUnitTest"
CLS = "com.example.demo.CartTest"

S_TIMEOUT = "TEST DID NOT FINISH: the tests were stopped at the time limit (20 minutes unless the project sets its own); later results are missing."
S_EXIT = "TEST DID NOT FINISH: the process running the tests ended early (for example System.exit or Runtime.halt); later results are missing."
S_GENERIC = "TEST DID NOT FINISH: the test run stopped before it ended normally; later results are missing."
S_RUNNER = "TEST DID NOT FINISH: the build was stopped at the runner's time limit; no test results were collected."
ALL_S = [S_TIMEOUT, S_EXIT, S_GENERIC, S_RUNNER]
MARK = "TEST DID NOT FINISH"
BAD_WORDS = ["killed", "hung", "listener", "recorded", "no_records"]

T = tempfile.mkdtemp(prefix="h12w2_")          # run-time temporary folder; everything is created here
_cleanup_pids = []

# ------------------------------------------------------------------ fixture helpers (XML like Gradle's, nodes as the listener writes them)
def esc_attr(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("\r", "&#13;").replace("\n", "&#10;")
def esc_text(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\r", "&#13;")
def fr(c, m, f, l): return (c, m, f, l)
RUNNER_FR = fr("org.example.runner.Runner", "run", "Runner.java", 1)
TOP_FR = [fr(CLS, "addsItem", "CartTest.kt", 12), fr("com.example.demo.Cart", "add", "Cart.kt", 30), RUNNER_FR]
def ex(type_, msg, frames, cause=None, supp=()): return {"type": type_, "msg": msg, "frames": frames, "cause": cause, "supp": list(supp)}
def common(fr_, enc):
    if enc is None: return 0
    m, n = len(fr_) - 1, len(enc) - 1
    while m >= 0 and n >= 0 and fr_[m] == enc[n]: m -= 1; n -= 1
    return len(fr_) - 1 - m
def trace(n, enc=None, indent="", cap=""):
    out = [indent + cap + n["type"] + (": " + n["msg"] if n["msg"] is not None else "")]
    c = common(n["frames"], enc); own = n["frames"][:len(n["frames"]) - c]
    out += ["%s\tat %s.%s(%s:%d)" % (indent, a, b, f, l) for a, b, f, l in own]
    if c: out.append("%s\t... %d more" % (indent, c))
    for s in n["supp"]: out.append(trace(s, n["frames"], indent + "\t", "Suppressed: "))
    if n["cause"]: out.append(trace(n["cause"], n["frames"], indent, "Caused by: "))
    return "\n".join(out)
def to_string(n): return n["type"] + (": " + n["msg"] if n["msg"] is not None else "")
def testcase(name, top, cls=CLS):
    return '<testcase name="%s" classname="%s" time="0.01"><failure message="%s" type="%s">%s\n</failure></testcase>' % (
        name, cls, esc_attr(to_string(top)), top["type"], esc_text(trace(top)))
def skipped_case(name, cls=CLS): return '<testcase name="%s" classname="%s" time="0"><skipped/></testcase>' % (name, cls)
def passed_case(name, cls=CLS): return '<testcase name="%s" classname="%s" time="0.01"/>' % (name, cls)
def xml_text(cases, failures=0, skipped=0):
    return '<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="%s" tests="%d" failures="%d" skipped="%d">%s</testsuite>' % (
        CLS, len(cases), failures, skipped, "".join(cases))
def digest(s):
    b = re.sub(r"\r\n|\r", "\n", s).encode("utf-8"); return len(b), hashlib.sha256(b).hexdigest()
def text_fields(key, s, d):
    if s is None: d[key] = None; return d
    n, h = digest(s); d[key] = re.sub(r"\r\n|\r", "\n", s)[:8000]; d[key + "_len"] = n; d[key + "_sha"] = h; return d
def node(n, enc=None, cap=300, partial=False):
    d = {"type": n["type"], "frames": [{"c": a, "m": b, "f": f, "l": l} for a, b, f, l in n["frames"][:cap]], "frames_total": len(n["frames"]),
         "in_common": common(n["frames"], enc), "suppressed_total": len(n["supp"]), "partial": partial,
         "cause": node(n["cause"], n["frames"], cap) if n["cause"] else None, "suppressed": [node(s, n["frames"], cap) for s in n["supp"]]}
    return text_fields("message", n["msg"], d)
def failure(n):
    f = {"dtype": n["type"]}; text_fields("dmsg", n["msg"], f)
    text_fields("xm", n["type"] + (": " + n["msg"] if n["msg"] is not None else ""), f)
    text_fields("ts", to_string(n), f); f["top"] = node(n); return f
def record(name, fails, kind="test", cls=CLS): return {"kind": kind, "class": cls, "test": name, "failures": fails}
def doc(records, **kw):
    d = {"v": 2, "task": TASK, "complete": True, "records": records}; d.update(kw); return d

def one_fail(msg="expected 3 but was 4", name="addsItem", cause_msg=None):
    cause = ex("java.lang.IllegalStateException", cause_msg, TOP_FR[1:]) if cause_msg is not None else None
    top = ex("java.lang.AssertionError", msg, list(TOP_FR), cause=cause)
    return top, testcase(name, top), record(name, [failure(top)])

def failing_files(extra=None, with_record=True, msg="expected 3 but was 4", cause_msg=None, **dockw):
    """XML with one failing test + a v2 file with its record; dockw go into the document (task_stop=..., etc)."""
    top, case, rec = one_fail(msg, cause_msg=cause_msg)
    d = doc([rec] if with_record else [], **dockw)
    return {"TEST-%s.xml" % CLS: xml_text([case], 1), "ck-failures.json": d}

def skipped_files(**dockw):
    """What Gradle gives after a JVM exit / halt / timeout: ONE skipped test, no failure; the file has no records."""
    return {"TEST-%s.xml" % CLS: xml_text([skipped_case("someTest")], 0, 1), "ck-failures.json": doc([], **dockw)}

def passing_files(**dockw):
    return {"TEST-%s.xml" % CLS: xml_text([passed_case("addsItem")], 0, 0), "ck-failures.json": doc([], **dockw)}

# ------------------------------------------------------------------ the runner environment (stub build of the O1 sheet)
_ENV = {}
_run_n = [0]

def _clean_env():
    e = {k: v for k, v in os.environ.items() if not (k.startswith("SEP_") or k.startswith("CK_") or k.startswith("SB_") or k.startswith("GIT_"))}
    e["HOME"] = os.path.join(T, "home"); e["GIT_CONFIG_NOSYSTEM"] = "1"; e["GIT_CONFIG_GLOBAL"] = "/dev/null"
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e

def _sh(args, env, cwd=None, timeout=300):
    return subprocess.run(args, env=env, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, text=True, errors="replace")

def _build_env():
    if not SEP or not os.path.isdir(SEP): raise AssertionError("SEP_UNDER_TEST is not set or not a folder: %r" % SEP)
    if not os.path.isfile(RUNNER): raise AssertionError("runner program missing: " + RUNNER)
    sbws = os.path.join(SEP, "sb_ws.py")
    if not os.path.isfile(sbws): raise AssertionError("workspace builder missing: " + sbws)
    if shutil.which("git") is None: raise AssertionError("tool missing: git")
    os.makedirs(os.path.join(T, "home"), exist_ok=True)
    env = _clean_env()
    repo = os.path.join(T, "repo"); os.makedirs(repo)
    files = {
        ".env.example": "K=1\n", "build.gradle.kts": "// root\n", "settings.gradle.kts": "// settings\n", "gradle.properties": "a=b\n",
        "gradle/wrapper/x.properties": "w=1\n", "gradlew": "#!/bin/sh\n", "gradlew.bat": "rem\n",
        "app/build.gradle.kts": "// app\n", "app/proguard-rules.pro": "# p\n",
        "app/src/main/java/com/example/Main.kt": "class Main { val x = \"MARKER_ONE\" }\n",
        "app/src/test/java/com/example/CartTest.kt": "class CartTest\n",
    }
    for p, c in files.items():
        fp = os.path.join(repo, p); os.makedirs(os.path.dirname(fp), exist_ok=True); open(fp, "w").write(c)
    os.chmod(os.path.join(repo, "gradlew"), 0o755)
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    for a in (["git", "init", "-q", repo], g + ["-C", repo, "add", "-A"], g + ["-C", repo, "commit", "-q", "-m", "r0"]):
        r = _sh(a, env)
        if r.returncode: raise AssertionError("fixture git failed: %s\n%s" % (a, r.stdout))
    sha = _sh(g + ["-C", repo, "rev-parse", "HEAD"], env).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", sha): raise AssertionError("fixture sha not found: " + sha)
    for d in ("manifests", "collected", "lock", "ws"): os.makedirs(os.path.join(T, d), exist_ok=True)
    git = os.path.join(repo, ".git")
    def role(name, arch, wr, extra=None):
        ws = os.path.join(T, "ws", name)
        r = {"workspace": ws, "tools": ["Read", "Write"], "read_roots": [ws], "deny": [git], "deny_write": [git], "bash_forms": [],
             "archive_paths": arch, "write_roots": wr(ws)}
        if extra: r.update(extra(ws))
        return r
    build_files = ["app/src/main", "build.gradle.kts", "settings.gradle.kts", "gradle.properties", "app/build.gradle.kts"]
    roles = {"roles": {
        "ck-test": role("ck-test", ["app/src/test"], lambda ws: [ws + "/app/src/test"], lambda ws: {
            "hidden_reads": [ws + "/app/src/test"], "new_file_roots": [ws + "/app/src/test/java/com/example/agent"],
            "modify_manifest": os.path.join(T, "manifests", "ck-test.json")}),
        "ck-code": role("ck-code", build_files, lambda ws: [ws + "/app/src/main"]),
        "ck-mutant": role("ck-mutant", build_files, lambda ws: [ws + "/mutants/MUTANTS.json"]),
    }}
    rolesfile = os.path.join(T, "roles.json"); json.dump(roles, open(rolesfile, "w"))
    env.update({"SEP_ROLES": rolesfile, "SEP_GIT_DIR": git, "SEP_MANIFESTS": os.path.join(T, "manifests"),
                "SEP_COLLECTED": os.path.join(T, "collected"), "SEP_WS_ANY_DEST": "1", "SB_LOCK_DIR": os.path.join(T, "lock")})
    cmds = {"ck-test": ["--modify", "app/src/test/java/com/example/CartTest.kt"], "ck-code": [], "ck-mutant": []}
    for rl, extra in cmds.items():
        r = _sh(["python3", "-B", sbws, "build", rl, "--rev", sha] + extra, env)
        if r.returncode: raise AssertionError("workspace build for %s failed (exit %d): %s" % (rl, r.returncode, r.stdout[-800:]))
    mdir = os.path.join(T, "ws", "ck-mutant", "mutants"); os.makedirs(mdir, exist_ok=True)
    json.dump([{"id": "M1", "description": "d", "expected_effect": "e",
                "edits": [{"file": "app/src/main/java/com/example/Main.kt", "old": "MARKER_ONE", "new": "MARKER_TWO"}]}],
              open(os.path.join(mdir, "MUTANTS.json"), "w"))
    return env

def base_env():
    if "env" not in _ENV and "err" not in _ENV:
        try: _ENV["env"] = _build_env()
        except AssertionError as e: _ENV["err"] = str(e)
        except Exception as e: _ENV["err"] = "environment build crashed: %r" % (e,)
    if "err" in _ENV: raise AssertionError("cannot build the runner environment: " + _ENV["err"])
    return dict(_ENV["env"])

STUB_SRC = '''#!%(py)s
import sys, os, json, time, subprocess
SCN = json.loads(%(scn)r)
role, cmd, cls, scratch, M = sys.argv[1:6]
base = os.path.basename(scratch.rstrip("/"))
open(os.path.join(M, "calls.log"), "a").write(json.dumps([role, cmd, cls]) + "\\n")
open(os.path.join(M, "build.marker"), "w").write("built\\n")
if SCN.get("plant"):
    pd = os.path.join(SCN["plant"]["root"], "424242"); os.makedirs(pd, exist_ok=True)
    uid = str(SCN["plant"]["uid"])
    open(os.path.join(pd, "status"), "w").write("Name:\\tjava\\nState:\\tS (sleeping)\\nPid:\\t424242\\nPPid:\\t1\\nUid:\\t%%s\\t%%s\\t%%s\\t%%s\\nGid:\\t0\\t0\\t0\\t0\\n" %% ((uid,) * 4))
    open(os.path.join(pd, "stat"), "w").write("424242 (java) S 1 424242 424242 0 -1 0 0 0 0 0 0 0 0 0 20 0 1 0 1 0 0\\n")
    open(os.path.join(pd, "cmdline"), "w").write("java\\0-Xmx1g\\0")
    open(os.path.join(pd, "comm"), "w").write("java\\n")
rd = os.path.join(M, "results", base)
if SCN.get("files"):
    os.makedirs(rd, exist_ok=True)
for name, spec in SCN.get("files", {}).items():
    path = os.path.join(rd, name)
    if spec.get("link"):
        os.symlink(spec["link"], path); continue
    data = spec["text"]
    if spec.get("pad_to"):
        data = data + " " * (spec["pad_to"] - len(data.encode("utf-8")))
    open(path, "w", encoding="utf-8").write(data)
    if spec.get("old"): os.utime(path, (946684800, 946684800))
logname = ("compile-" if cmd == "compile" or role in ("ck-code", "ck-mutant") else "build-") + base + ".log"
open(os.path.join(M, logname), "w").write(SCN.get("log", ""))
sys.exit(SCN.get("rc", 0))
'''

class Res:
    pass

def fake_proc(n):
    """Round 3 (R16): the runner sees survivors only through CK_RUN_PROC (a fake process folder) and CK_RUN_PROC_USER (a user NAME
    that exists on the machine, not a uid), with CK_RUN_WAIT=0. The folder is created EMPTY here; the STUB plants the process entry
    during the build (a run refused before the build never reaches the survivor check). ASSUMED entry layout (modelled on /proc):
    <proc>/<pid>/{status,stat,cmdline,comm}, owned by the user named in CK_RUN_PROC_USER."""
    pr = os.path.join(T, "proc%d" % n); os.makedirs(pr)
    user = pwd.getpwuid(os.getuid()).pw_name
    return {"CK_RUN_PROC": pr, "CK_RUN_PROC_USER": user, "CK_RUN_WAIT": "0"}, {"root": pr, "uid": os.getuid()}

def run_main(files=None, rc=0, log=None, role="ck-test", cmd="test", cls="CartTest", timeout="100", survivors=False, expect_called=True):
    """Runs the runner with a generated stub build. files: {name: str | dict (json) | ('link', target) | {'text','pad_to','old'}}."""
    env = base_env()
    _run_n[0] += 1; n = _run_n[0]
    M = os.path.join(T, "m%d" % n); RUNS = os.path.join(T, "runs%d" % n); os.makedirs(M); os.makedirs(RUNS)
    specs = {}
    for name, v in (files or {}).items():
        if isinstance(v, dict) and ("text" in v or "link" in v): specs[name] = v
        elif isinstance(v, (dict, list)): specs[name] = {"text": json.dumps(v)}
        else: specs[name] = {"text": v}
    if log is None: log = "BUILD SUCCESSFUL in 1s\n" if rc == 0 else "BUILD FAILED in 1s\n"
    scn = {"files": specs, "rc": rc, "log": log}
    penv = {}
    if survivors: penv, scn["plant"] = fake_proc(n)
    stub = os.path.join(T, "stub%d.py" % n)
    open(stub, "w").write(STUB_SRC % {"py": sys.executable, "scn": json.dumps(scn)}); os.chmod(stub, 0o755)
    env.update({"CK_RUN_M": M, "CK_RUN_RUNS": RUNS, "CK_RUN_STUB": stub, "CK_RUN_TIMEOUT": str(timeout)})
    env.update(penv)
    args = ["python3", "-I", "-B", RUNNER, role, cmd] + ([cls] if cls else [])
    r = Res()
    try:
        p = _sh(args, env, timeout=180); r.out, r.code = p.stdout, p.returncode
    except subprocess.TimeoutExpired:
        raise AssertionError("the runner did not finish within 180 s")
    r.M, r.RUNS = M, RUNS
    calls = os.path.join(M, "calls.log")
    r.called = os.path.exists(calls)
    r.built = os.path.exists(os.path.join(M, "build.marker"))
    if expect_called and not r.called:
        raise AssertionError("the stub build was never called (exit %s); output:\n%s" % (r.code, r.out[-600:]))
    r.lines = r.out.splitlines()
    return r

def dnf(r): return [l for l in r.lines if l.lstrip().startswith(MARK)]

def need_line(r, const):
    d = dnf(r)
    if d != [const]:
        raise AssertionError("expected exactly one TEST DID NOT FINISH line equal to %r; got %r\n--- output tail ---\n%s" % (const, d, "\n".join(r.lines[-12:])))

def need_none(r):
    d = dnf(r)
    if d: raise AssertionError("expected no TEST DID NOT FINISH line; got %r" % (d,))
    for l in r.lines:
        if l in ALL_S: raise AssertionError("a sentence is printed: " + l)

def need_clean_run(r):
    if "Traceback (most recent call last)" in r.out: raise AssertionError("runner printed a traceback:\n" + r.out[-800:])

def need_build_line(r):
    """A report was produced (a crashed runner is not a report): no traceback and a BUILD status line."""
    need_clean_run(r)
    if not any(l.startswith("BUILD") for l in r.lines): raise AssertionError("no BUILD status line: the runner produced no report:\n" + r.out[-600:])

def need_report(r, status=True):
    need_clean_run(r)
    if not any(l.startswith("BUILD") for l in r.lines): raise AssertionError("no BUILD status line in the output:\n" + r.out[-600:])
    if not any(l.startswith("TESTS:") for l in r.lines): raise AssertionError("no TESTS: status line in the output:\n" + r.out[-600:])

def record_json(r):
    c = glob.glob(os.path.join(r.RUNS, "**", "record.json"), recursive=True)
    if not c: raise AssertionError("no record.json under the runs folder")
    c.sort(key=os.path.getmtime)
    return json.load(open(c[-1]))

# ------------------------------------------------------------------ the renderer functions (exec up to the first line starting with 'def main')
_NS = {}
def renderer():
    if "ns" in _NS: return _NS["ns"]
    if "err" in _NS: raise AssertionError(_NS["err"])
    try:
        if not os.path.isfile(RUNNER): raise AssertionError("renderer program missing: " + RUNNER)
        src = open(RUNNER, encoding="utf-8").read().split("\n")
        idx = [i for i, l in enumerate(src) if l.startswith("def main")]
        if not idx: raise AssertionError("no line starting with 'def main' in ck_run.py (the load guard line is missing)")
        ns = {"__name__": "ck_run_under_test", "__file__": RUNNER}
        exec(compile("\n".join(src[:idx[0]]), RUNNER, "exec"), ns)
        for f in ("load_structured", "filter_results"):
            if f not in ns: raise AssertionError("function missing in ck_run.py: " + f)
        _check_signature(ns)                                                  # round 4: every direct call is gated, load_structured too
        _NS["ns"] = ns; return ns
    except AssertionError as e: _NS["err"] = str(e); raise
    except Exception as e: _NS["err"] = "loading ck_run.py failed: %r" % (e,); raise AssertionError(_NS["err"])

def write_results(files, old=False):
    d = os.path.join(T, "res%d" % (len(os.listdir(T)) + int(time.time() * 1000) % 100000))
    while os.path.exists(d): d += "x"
    os.makedirs(d)
    for name, v in files.items():
        p = os.path.join(d, name)
        if isinstance(v, dict) and "link" in v: os.symlink(v["link"], p); continue
        if isinstance(v, dict) and "text" in v:
            data = v["text"]
            if v.get("pad_to"): data = data + " " * (v["pad_to"] - len(data.encode()))
        elif isinstance(v, (dict, list)): data = json.dumps(v)
        else: data = v
        open(p, "w", encoding="utf-8").write(data)
        if isinstance(v, dict) and v.get("old"): os.utime(p, (946684800, 946684800))
    return d

# Round 4: names and defaults exactly as INTERFACE.md writes them (REQ = no default).
REQ = inspect.Parameter.empty
_FR_PARAMS = [("resdir", REQ), ("ws", REQ), ("guard", REQ), ("ref", REQ), ("prod_names", REQ), ("rule", None), ("paths", None),
              ("stop", None), ("expected_task", None)]
_LS_PARAMS = [("resdir", REQ), ("min_mtime", 0), ("flags", None), ("expected_task", None)]
def _check_signature(ns):
    for fn, want in (("filter_results", _FR_PARAMS), ("load_structured", _LS_PARAMS)):
        params = inspect.signature(ns[fn]).parameters.values()
        got = [(p.name, p.default) for p in params]
        if got != want:
            show = lambda sig: ", ".join(n if d is REQ else "%s=%r" % (n, d) for n, d in sig)
            raise AssertionError("signature of %s differs from INTERFACE.md: got (%s), expected (%s)" % (fn, show(got), show(want)))

def fr_render(d, stop=None, paths=None):
    """ONE call with the interface signature; no alternative arguments are tried. A TypeError is a loud FAIL."""
    ns = renderer(); ws = os.path.join(T, "wsx"); os.makedirs(ws, exist_ok=True)
    try:
        return ns["filter_results"](d, ws, None, "ref", set(), None, paths=paths, stop=stop)
    except TypeError as e:
        raise AssertionError("filter_results does not accept the INTERFACE.md call: %r" % (e,))

def structured_paths(files):
    d = write_results(files); paths = []; stop = {}
    res = fr_render(d, stop=stop, paths=paths)
    return res, paths, stop

# ------------------------------------------------------------------ case registry
CASES = []
def case(name):
    def deco(fn): CASES.append((name, fn)); return fn
    return deco
def add(name, fn): CASES.append((name, fn))

# ---- R1 / R2
@case("R1: plain failing test, no task_stop key, no flag: nothing printed")
def _():
    r = run_main(failing_files(), rc=1); need_report(r); need_none(r)

@case("R2: all tests passed (build ok), file has task_stop process_exit: nothing printed")
def _():
    for v in ("process_exit", "timeout", "other"):
        r = run_main(passing_files(task_stop=v), rc=0); need_none(r)

# ---- R3
@case("R3: L + process_exit + records with failed tests: the process_exit sentence")
def _():
    r = run_main(failing_files(task_stop="process_exit"), rc=1); need_report(r); need_line(r, S_EXIT)

@case("R3: L + process_exit + no records + flag (row 4): the process_exit sentence")
def _():
    r = run_main(skipped_files(task_stop="process_exit", no_records_for_failed_task=True), rc=1); need_line(r, S_EXIT)

# ---- R4
@case("R4: L + timeout + failed test with records: the timeout sentence")
def _():
    r = run_main(failing_files(task_stop="timeout"), rc=1); need_line(r, S_TIMEOUT)

@case("R4: L + timeout + failed 0 (no records, no flag): the timeout sentence")
def _():
    r = run_main(skipped_files(task_stop="timeout"), rc=1); need_line(r, S_TIMEOUT)

@case("R4: L + timeout + failed 0 + flag: the timeout sentence")
def _():
    r = run_main(skipped_files(task_stop="timeout", no_records_for_failed_task=True), rc=1); need_line(r, S_TIMEOUT)

# ---- R5 / R6 / R7
@case("R5: L + no task_stop key + flag + failed 0: the generic sentence")
def _():
    r = run_main(skipped_files(no_records_for_failed_task=True), rc=1); need_line(r, S_GENERIC)

@case("R6: L + task_stop other + flag + failed 0: the generic sentence")
def _():
    r = run_main(skipped_files(task_stop="other", no_records_for_failed_task=True), rc=1); need_line(r, S_GENERIC)

for _label, _val in (("string xyz", "xyz"), ("number 7", 7), ("list", ["timeout"]), ("null", None), ("empty string", ""), ("wrong case", "Timeout")):
    def _mk(val=_val):
        def f():
            r = run_main(skipped_files(task_stop=val, no_records_for_failed_task=True), rc=1); need_line(r, S_GENERIC)
        return f
    add("R6: unknown task_stop (%s) + flag + failed 0: the generic sentence" % _label, _mk())

@case("R7: task_stop other + records + failed > 0: nothing")
def _():
    r = run_main(failing_files(task_stop="other"), rc=1); need_report(r); need_none(r)

@case("R7: unknown task_stop + records + failed > 0: nothing")
def _():
    r = run_main(failing_files(task_stop="weird"), rc=1); need_none(r)

@case("R7: task_stop other + failed 0 + NO flag: nothing (no tests discovered is not an unfinished run)")
def _():
    r = run_main(skipped_files(task_stop="other"), rc=1); need_none(r)

@case("R7: unknown task_stop + failed 0 + NO flag: nothing")
def _():
    r = run_main(skipped_files(task_stop=12), rc=1); need_none(r)

# ---- R8
MARKER_BIG = "ZZ"
def _valid_timeout_failing(**kw):
    f = failing_files(task_stop="timeout", **kw); return f

def _r8_variants():
    f = _valid_timeout_failing()
    out = {}
    out["no file"] = {"TEST-%s.xml" % CLS: f["TEST-%s.xml" % CLS]}
    g = dict(f); g["ck-failures.json"] = {"text": json.dumps(doc(json.loads(json.dumps(f["ck-failures.json"]["records"])), task_stop="timeout")), "old": True}
    out["stale file"] = g
    def with_doc(**over):
        h = dict(f); d = dict(f["ck-failures.json"]); d.update(over); h["ck-failures.json"] = d; return h
    out["wrong version 3"] = with_doc(v=3)
    out["wrong version 1"] = with_doc(v=1)
    out["complete false"] = with_doc(complete=False)
    out["bad shape (records is an object)"] = with_doc(records={"a": 1})
    out["bad shape (top level is a list)"] = dict(f, **{"ck-failures.json": [f["ck-failures.json"]]})
    big = json.dumps(f["ck-failures.json"])
    out["too big"] = dict(f, **{"ck-failures.json": {"text": big, "pad_to": 8388608 + 1 + len(big)}})
    h = dict(f); h["real.json"] = f["ck-failures.json"]; h["ck-failures.json"] = {"link": "real.json"}
    out["a link"] = h
    out["unreadable XML"] = dict(f, **{"TEST-%s.xml" % CLS: "<<< not xml \x00\x01 >>>"})
    return out
for _name in list(_r8_variants().keys()):
    def _mk(name=_name):
        def f():
            r = run_main(_r8_variants()[name], rc=1); need_clean_run(r); need_none(r)
        return f
    add("R8: %s with task_stop timeout inside: nothing printed" % _name, _mk())

for _name in ("stale file", "wrong version 3", "complete false", "bad shape (records is an object)", "bad shape (top level is a list)", "a link", "too big"):
    def _mk(name=_name):
        def f():
            variant = _r8_variants()[name]
            if name == "stale file":
                spec = variant["ck-failures.json"]; d = write_results({k: v for k, v in variant.items() if k != "ck-failures.json"})
                p = os.path.join(d, "ck-failures.json"); open(p, "w").write(spec["text"])
                stop = {}; ns = renderer(); flags = {}
                data, why = ns["load_structured"](d, time.time() + 1000, flags)
                if data is not None: raise AssertionError("a file older than min_mtime was accepted")
                if "task_stop" in flags: raise AssertionError("task_stop taken from a stale file: %r" % (flags,))
                return
            d = write_results(variant); stop = {}
            fr_render(d, stop=stop, paths=[])
            if stop.get("task_stop") is not None: raise AssertionError("task_stop of a refused file was used: %r" % (stop,))
            flags = {}; renderer()["load_structured"](d, 0, flags)
            if "task_stop" in flags: raise AssertionError("flags['task_stop'] set by a refused file: %r" % (flags,))
        return f
    add("R8: refused file (%s): task_stop is never taken from it (stop / flags)" % _name, _mk())

@case("R8: load_structured reasons 'no file' and 'incomplete' differ")
def _():
    ns = renderer()
    d0 = write_results({}); d1 = write_results(dict(failing_files(complete=False)))
    a = ns["load_structured"](d0, 0, {}); b = ns["load_structured"](d1, 0, {})
    if a[0] is not None or b[0] is not None: raise AssertionError("data not None for no file / incomplete file")
    if a[1] == b[1]: raise AssertionError("same reason for no file and incomplete: %r" % (a[1],))

# ---- R9
@case("R9: load_structured sets flags['task_stop'] to timeout / process_exit / other and keeps the records")
def _():
    ns = renderer()
    for v in ("timeout", "process_exit", "other"):
        flags = {}; d = write_results(failing_files(task_stop=v))
        data, why = ns["load_structured"](d, 0, flags)
        if data is None or (CLS, "addsItem") not in data: raise AssertionError("valid file with task_stop=%r not loaded (%r)" % (v, why))
        if flags.get("task_stop") != v: raise AssertionError("flags['task_stop'] = %r for %r" % (flags.get("task_stop"), v))

BAD_VALUES = [("different string", "stop"), ("capitalised", "Timeout"), ("number", 3), ("list", ["timeout"]), ("null", None), ("empty string", ""), ("bool", True), ("object", {"a": 1})]
for _l, _v in BAD_VALUES:
    def _mk(val=_v):
        def f():
            ns = renderer(); flags = {}; d = write_results(failing_files(task_stop=val))
            data, why = ns["load_structured"](d, 0, flags)
            if data is None or (CLS, "addsItem") not in data: raise AssertionError("a bad task_stop refused the file (%r)" % (why,))
            if val is None:
                if flags.get("task_stop") not in ("unknown", None): raise AssertionError("null: flags['task_stop'] = %r" % (flags.get("task_stop"),))
            elif flags.get("task_stop") != "unknown": raise AssertionError("flags['task_stop'] = %r, expected 'unknown'" % (flags.get("task_stop"),))
        return f
    add("R9: bad task_stop (%s) is 'unknown' and the file is not refused" % _l, _mk())

@case("R9: a file without the key (and a refused file): flags has no 'task_stop'")
def _():
    ns = renderer(); flags = {}
    data, why = ns["load_structured"](write_results(failing_files()), 0, flags)
    if data is None: raise AssertionError("valid file without key refused")
    if "task_stop" in flags: raise AssertionError("key set without a task_stop in the file")

@case("R9: filter_results fills stop with the validated value and the no_records flag")
def _():
    for v, exp in (("timeout", "timeout"), ("process_exit", "process_exit"), ("other", "other"), ("zzz", "unknown"), (5, "unknown")):
        stop = {}; d = write_results(skipped_files(task_stop=v, no_records_for_failed_task=True))
        fr_render(d, stop=stop, paths=[])
        if stop.get("task_stop") != exp: raise AssertionError("stop['task_stop'] = %r for %r, expected %r" % (stop.get("task_stop"), v, exp))
        if stop.get("no_records") is not True: raise AssertionError("stop['no_records'] not True: %r" % (stop,))
    stop = {}; fr_render(write_results(failing_files()), stop=stop, paths=[])
    if "task_stop" in stop and stop["task_stop"] is not None: raise AssertionError("task_stop set without key in the file: %r" % (stop,))

@case("R9: a bad task_stop never changes the path of a failure (same lines and paths as without the key)")
def _():
    base_res, base_paths, _s = structured_paths(failing_files())
    if not base_paths or any(p["path"] != "structured" for p in base_paths): raise AssertionError("baseline fixture is not rendered on the structured path: %r" % (base_paths,))
    for _l, v in BAD_VALUES + [("timeout", "timeout"), ("other", "other")]:
        res, paths, _s = structured_paths(failing_files(task_stop=v))
        if res != base_res: raise AssertionError("lines/run/failed/skipped differ with task_stop=%r" % (v,))
        if paths != base_paths: raise AssertionError("paths differ with task_stop=%r: %r vs %r" % (v, paths, base_paths))

RAW = "RAWVAL_8f3a91"
@case("R9: the raw task_stop value is never echoed in the report")
def _():
    for v in (RAW, [RAW], {"k": RAW}, RAW + "\n" + MARK + " injected\n\x1b[31m"):
        r = run_main(skipped_files(task_stop=v, no_records_for_failed_task=True), rc=1)
        if RAW in r.out: raise AssertionError("raw value echoed in the report")
        need_line(r, S_GENERIC)
        r = run_main(failing_files(task_stop=v), rc=1)
        if RAW in r.out: raise AssertionError("raw value echoed in the report (failing test run)")
        need_none(r)

# ---- R10
for _v in ("timeout", "process_exit", "other"):
    def _mk(v=_v):
        def f():
            r = run_main(failing_files(task_stop=v), rc=1); rec = record_json(r)
            if rec.get("task_stop") != v: raise AssertionError("record.json task_stop = %r, expected %r (keys: %s)" % (rec.get("task_stop"), v, sorted(rec)))
        return f
    add("R10: record.json has task_stop == %s" % _v, _mk())

@case("R10: record.json has no task_stop key for a file without it and for a refused file")
def _():
    r = run_main(failing_files(), rc=1); rec = record_json(r)
    if "task_stop" in rec: raise AssertionError("task_stop present without key in the file: %r" % (rec["task_stop"],))
    f = failing_files(task_stop="timeout"); f["ck-failures.json"] = dict(f["ck-failures.json"], v=3)
    r = run_main(f, rc=1); rec = record_json(r)
    if "task_stop" in rec: raise AssertionError("task_stop taken from a refused file: %r" % (rec["task_stop"],))

# ---- R11 / R12 / R13 / R13b
@case("R11: timeout + flag (both would apply): only the timeout sentence, once")
def _():
    r = run_main(skipped_files(task_stop="timeout", no_records_for_failed_task=True), rc=1); need_line(r, S_TIMEOUT)

@case("R11: process_exit + flag: only the process_exit sentence, once")
def _():
    r = run_main(skipped_files(task_stop="process_exit", no_records_for_failed_task=True), rc=1); need_line(r, S_EXIT)

@case("R11: the line is byte-identical to a constant even when the fixture holds numbers, names and raw text")
def _():
    f = skipped_files(task_stop="timeout", no_records_for_failed_task=True)
    r = run_main(f, rc=1, log="BUILD FAILED in 1s\n> Task :app:testDebugUnitTest FAILED\nRAWGRADLE_71 Timeout has been exceeded\n")
    need_line(r, S_TIMEOUT)

def _many_fail_files(n=60, **dockw):
    cases, recs = [], []
    for i in range(n):
        name = "t%02d" % i
        frames = [fr(CLS, name, "CartTest.kt", 10 + k) for k in range(25)] + [RUNNER_FR]
        cause = ex("java.lang.IllegalStateException", "cause of %s" % name, frames[3:])
        top = ex("java.lang.AssertionError", "failure number %d" % i, frames, cause=cause)
        cases.append(testcase(name, top)); recs.append(record(name, [failure(top)]))
    return {"TEST-%s.xml" % CLS: xml_text(cases, n), "ck-failures.json": doc(recs, **dockw)}

for _v in ("process_exit", "timeout"):
    def _mk(v=_v):
        def f():
            noise = "".join("w: warning line %d about nothing in particular\n" % i for i in range(500)) + "BUILD FAILED in 3s\n"
            r = run_main(_many_fail_files(task_stop=v), rc=1, log=noise)
            const = S_EXIT if v == "process_exit" else S_TIMEOUT
            need_line(r, const); need_report(r)
            i = r.lines.index(const)
            st = [k for k, l in enumerate(r.lines) if l.startswith("BUILD") or l.startswith("TESTS:")]
            if min(abs(i - k) for k in st) > 2: raise AssertionError("the line is not next to a status line (line %d, status lines at %r)" % (i, st))
            if i > 0 and r.lines[i - 1].lstrip().startswith("FAIL "): raise AssertionError("the line follows a FAIL line directly (a block cut)")
            if i + 1 < len(r.lines) and re.match(r"\s*(at:|causes:|omitted frames:)", r.lines[i + 1]): raise AssertionError("the line sits before the rows of a failure block")
        return f
    add("R12: %s line survives the 160-line cap with failure blocks filling the room and a long build log" % _v, _mk())

@case("R12: failure blocks are not cut in half by the line (each FAIL line is followed by its rows)")
def _():
    r = run_main(_many_fail_files(task_stop="process_exit"), rc=1); need_line(r, S_EXIT)
    if not any(l.lstrip().startswith("FAIL ") for l in r.lines): raise AssertionError("no FAIL line in the report: the check would test nothing")
    for k, l in enumerate(r.lines):
        if l.lstrip().startswith("FAIL ") and k + 1 < len(r.lines) and r.lines[k + 1].lstrip().startswith(MARK):
            raise AssertionError("a FAIL line is directly followed by the sentence at line %d" % k)

@case("R13: no sentence contains killed / hung / listener / recorded / no_records")
def _():
    for s in ALL_S:
        for w in BAD_WORDS:
            if w in s.lower(): raise AssertionError("constant contains %r" % w)
    for v, extra in (("timeout", {}), ("process_exit", {}), ("other", {"no_records_for_failed_task": True})):
        r = run_main(skipped_files(task_stop=v, no_records_for_failed_task=True), rc=1)
        for l in dnf(r):
            for w in BAD_WORDS:
                if w in l.lower(): raise AssertionError("printed sentence contains %r: %s" % (w, l))

@case("R13: a report that prints no sentence contains none of the words (failed tests with flag and no key; plain failure; no file)")
def _():
    f = failing_files(no_records_for_failed_task=True)
    for files, rc in ((f, 1), (failing_files(), 1), ({"TEST-%s.xml" % CLS: failing_files()["TEST-%s.xml" % CLS]}, 1), (passing_files(), 0)):
        r = run_main(files, rc=rc); need_none(r)
        low = r.out.lower()
        for w in BAD_WORDS:
            if w in low: raise AssertionError("report contains %r" % w)

@case("R13b: the line is plain text: no raw text from Gradle, the XML or the JSON reaches it")
def _():
    f = failing_files(task_stop="process_exit", msg="RAWMSG_55 boom")      # the XML stays well formed: no raw ESC in it (XML 1.0)
    f["ck-failures.json"]["records"][0]["failures"][0]["ts"] = "RAWTS_77 \x1b[31m boom"   # ESC only in the JSON ...
    f["ck-failures.json"]["records"][0]["failures"][0]["ts_len"] = len(f["ck-failures.json"]["records"][0]["failures"][0]["ts"].encode())
    f["ck-failures.json"]["records"][0]["failures"][0]["ts_sha"] = hashlib.sha256(f["ck-failures.json"]["records"][0]["failures"][0]["ts"].encode()).hexdigest()
    r = run_main(f, rc=1, log="BUILD FAILED in 1s\nRAWLOG_9 \x1b[1m\n")      # ... and in the log
    need_line(r, S_EXIT)
    for l in dnf(r):
        if re.search(r"[\x00-\x08\x0b-\x1f\x7f]", l): raise AssertionError("control character in the line")
        for m in ("RAWMSG_55", "RAWTS_77", "RAWLOG_9", CLS):
            if m in l: raise AssertionError("raw text %r in the line" % m)

# ---- R14 / R15 / R16 / R17
def _check_runner_line(r):
    need_line(r, S_RUNNER)
    if "BUILD FAILED (exit 124)" not in r.lines: raise AssertionError("no 'BUILD FAILED (exit 124)' line")
    if "TESTS: run 0, failed 0, skipped 0" not in r.lines: raise AssertionError("no 'TESTS: run 0, failed 0, skipped 0' line")
    i = r.lines.index(S_RUNNER); st = [k for k, l in enumerate(r.lines) if l.startswith("BUILD") or l.startswith("TESTS:")]
    if min(abs(i - k) for k in st) > 2: raise AssertionError("the runner sentence is not next to a status line")

# Round 2: the stub itself exits 124 (what the production branch reports for a subprocess timeout); it never sleeps.
@case("R14: ck-test test <Class>, build ends with rc 124: the runner sentence once, with BUILD FAILED (exit 124) and TESTS: run 0")
def _():
    r = run_main({}, rc=124, log="> Task :app:testDebugUnitTest\n"); _check_runner_line(r)

@case("R14: ck-test test-all, build ends with rc 124: the runner sentence once")
def _():
    r = run_main({}, rc=124, cmd="test-all", cls=None, log="> Task :app:testDebugUnitTest\n"); _check_runner_line(r)

@case("R15: ck-test compile with rc 124: a report is produced and no sentence")
def _():
    r = run_main({}, rc=124, cmd="compile", cls=None, log="> Task :app:compileDebugKotlin\n"); need_build_line(r); need_none(r)

@case("R15: ck-code compile with rc 124: a report is produced and no sentence")
def _():
    r = run_main({}, role="ck-code", rc=124, cmd="compile", cls=None, log="> Task :app:compileDebugKotlin\n"); need_build_line(r); need_none(r)

@case("R15: ck-mutant compile with rc 124: a report is produced and no sentence")
def _():
    r = run_main({}, role="ck-mutant", rc=124, cmd="compile", cls="M1", log="> Task :app:compileDebugKotlin\n"); need_build_line(r); need_none(r)

for _rc in (1, 2, 137):
    def _mk(rc=_rc):
        def f():
            r = run_main({}, rc=rc, log="BUILD FAILED in 1s\n"); need_build_line(r); need_none(r)
            r = run_main({}, rc=rc, cmd="test-all", cls=None, log="BUILD FAILED in 1s\n"); need_build_line(r); need_none(r)
        return f
    add("R15: test run ending with rc %d (not 124), no result files: a report is produced and no sentence" % _rc, _mk())

def _survivor_refused(r):
    if not r.built: raise AssertionError("the build did not run (no build marker from the stub); output:\n%s" % r.out[-500:])
    if r.code != 3 or not any(l.startswith("RUNNER REFUSED") for l in r.lines):
        raise AssertionError("could not provoke the survivor refusal through CK_RUN_PROC (exit %s); output:\n%s" % (r.code, r.out[-500:]))
    need_clean_run(r)

@case("R16: processes survive the reap (fake CK_RUN_PROC; runner refuses, exit 3, RUNNER REFUSED line): no TEST DID NOT FINISH line")
def _():
    r = run_main({}, rc=0, survivors=True, log="BUILD SUCCESSFUL in 1s\n"); _survivor_refused(r); need_none(r)

@case("R16: the same with a build that ended with rc 124 and surviving processes: no TEST DID NOT FINISH line")
def _():
    r = run_main({}, rc=124, survivors=True, log="> Task\n"); _survivor_refused(r); need_none(r)

@case("R17: runner sentence is printed although a fresh valid ck-failures.json with task_stop and flag was planted")
def _():
    f = skipped_files(task_stop="process_exit", no_records_for_failed_task=True)
    r = run_main(f, rc=124, log="> Task\n"); _check_runner_line(r)

@case("R17: runner sentence is printed although a stale planted ck-failures.json exists")
def _():
    f = skipped_files(task_stop="timeout", no_records_for_failed_task=True)
    f["ck-failures.json"] = {"text": json.dumps(f["ck-failures.json"]), "old": True}
    r = run_main(f, rc=124, log="> Task\n"); _check_runner_line(r)

# ---- R18
@case("R18: the listener's timeout constant (1200, optional L suffix or underscores) and the renderer's constant agree (text pin on the listener)")
def _():
    if not os.path.isfile(LISTENER): raise AssertionError("listener program missing: " + LISTENER)
    src = open(LISTENER, encoding="utf-8").read()
    lits = re.findall(r"(?<![\w.])1_?200_?[lL]?(?![\w.])", src)
    if not lits: raise AssertionError("no literal 1200 (also 1200L, 1_200, 1_200L) in the listener source (default test timeout, seconds)")
    ns = renderer()
    ints = [k for k, v in ns.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and v == 1200 and not k.startswith("__")]
    if not ints: raise AssertionError("the renderer has no module-level number equal to 1200")
    if len(ints) != 1: raise AssertionError("the renderer has more than one module-level number equal to 1200: %r (expected exactly one)" % (ints,))
    if not any(isinstance(v, str) and v == S_TIMEOUT for v in ns.values()): raise AssertionError("the renderer has no constant equal to the timeout sentence")
    if "20 minutes" not in S_TIMEOUT or 1200 // 60 != 20: raise AssertionError("sentence and figure disagree")

# ---- R19
@case("R19: OLD listener file (v2, no task_stop), no flag, failed tests: nothing, no error")
def _():
    r = run_main(failing_files(), rc=1); need_clean_run(r); need_report(r); need_none(r)

@case("R19: OLD listener file with the flag and failed 0: the generic sentence")
def _():
    r = run_main(skipped_files(no_records_for_failed_task=True), rc=1); need_clean_run(r); need_line(r, S_GENERIC)

@case("R19: OLD listener file, failed 0, no flag: nothing")
def _():
    r = run_main(skipped_files(), rc=1); need_clean_run(r); need_none(r)

# ---- R20
@case("R20: a valid file with task_stop loads: same records as without it")
def _():
    ns = renderer(); a, _w = ns["load_structured"](write_results(failing_files()), 0, {})
    for v in ("timeout", "process_exit", "other", "bogus"):
        b, why = ns["load_structured"](write_results(failing_files(task_stop=v)), 0, {})
        if b is None: raise AssertionError("file with task_stop=%r refused: %r" % (v, why))
        if b != a: raise AssertionError("records differ with task_stop=%r" % (v,))

@case("R20: the key changes nothing else: lines, counts and paths identical with and without it")
def _():
    base = structured_paths(failing_files())
    for v in ("timeout", "process_exit", "other", "bogus"):
        res = structured_paths(failing_files(task_stop=v))
        if res[0] != base[0] or res[1] != base[1]: raise AssertionError("rendering differs with task_stop=%r" % (v,))

# ---- R21
for _v in (3, 1, 4):
    def _mk(v=_v):
        def f():
            files = failing_files(task_stop="process_exit"); files["ck-failures.json"] = dict(files["ck-failures.json"], v=v)
            ns = renderer(); flags = {}
            data, why = ns["load_structured"](write_results(files), 0, flags)
            if data is not None: raise AssertionError("file with v=%r accepted" % (v,))
            if "task_stop" in flags: raise AssertionError("task_stop taken from v=%r file" % (v,))
            res, paths, stop = structured_paths(files)
            if not paths or any(p["path"] != "text" for p in paths): raise AssertionError("not the whole run on the text path: %r" % (paths,))
            r = run_main(files, rc=1); need_none(r)
        return f
    add("R21: file with v == %r is refused: whole run on the text path, no sentence" % _v, _mk())

# ---- R22
@case("R22: failed tests reported before the JVM died (records, no flag, process_exit): the process_exit sentence")
def _():
    r = run_main(failing_files(task_stop="process_exit"), rc=1); need_line(r, S_EXIT)

@case("R22: the same run WITHOUT the key (old listener): nothing")
def _():
    r = run_main(failing_files(), rc=1); need_none(r)

# ---- R23   (covers: no sentence; and that the text is treated like any other failure text: same FAIL-line count and same
#               'withheld' marker as a control with neutral text. Whether the text is shown or withheld depends on the redaction lists of the harness; not asserted.)
def _fail_lines(r): return [l for l in r.lines if l.lstrip().startswith("FAIL ")]
for _ph in ("Timeout has been exceeded", "non-zero exit value", "TEST DID NOT FINISH", "System.exit"):
    def _mk(ph=_ph):
        def f():
            ctrl = run_main(failing_files(msg="boom neutral here"), rc=1); need_report(ctrl)
            if not _fail_lines(ctrl): raise AssertionError("control run printed no FAIL line")
            withheld = "redaction lists unavailable" in ctrl.out
            msg = "boom: %s here" % ph
            for kw in ({"msg": msg}, {"cause_msg": msg}):
                r = run_main(failing_files(**kw), rc=1)
                need_report(r)
                if not _fail_lines(r): raise AssertionError("no FAIL line printed; the fixture was not reported")
                if [l for l in r.lines if l in ALL_S or l.lstrip().startswith(MARK)]: raise AssertionError("a sentence is printed for plain failure text (%s)" % (list(kw),))
                if len(_fail_lines(r)) != len(_fail_lines(ctrl)): raise AssertionError("different number of FAIL lines than the control")
                if ("redaction lists unavailable" in r.out) != withheld: raise AssertionError("withheld/shown differs from the control")
        return f
    add("R23: plain failing test whose message / cause contains %r: no sentence, treated like neutral text (shown-or-withheld branch not asserted)" % _ph, _mk())

@case("R23: failure text 'TEST DID NOT FINISH' in the XML only (text path, no JSON): a FAIL line and no sentence line")
def _():
    top, case_, rec = one_fail("x TEST DID NOT FINISH y Timeout has been exceeded non-zero exit value System.exit")
    r = run_main({"TEST-%s.xml" % CLS: xml_text([case_], 1)}, rc=1); need_report(r)
    if not _fail_lines(r): raise AssertionError("no FAIL line: the text path did not report the failure")
    if [l for l in r.lines if l in ALL_S or l.lstrip().startswith(MARK)]: raise AssertionError("a sentence is printed")

# ---- R24
@case("R24: the existing test_ck_structured.py (unchanged except the seven pins of R24_PINS.md) passes as a regression gate")
def _():
    p = os.path.join(SEP, "test_ck_structured.py")
    if not os.path.isfile(p): raise AssertionError("regression suite missing: " + p)
    env = _clean_env(); os.makedirs(env["HOME"], exist_ok=True); env["SEP_UNDER_TEST"] = SEP   # the only SEP_* the suite itself sets
    r = subprocess.run([sys.executable, "-I", "-B", p], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=900, cwd=T)
    if r.returncode != 0: raise AssertionError("existing suite exit %d:\n%s" % (r.returncode, "\n".join(r.stdout.splitlines()[-15:])))

# ------------------------------------------------------------------ driver
def main():
    # Round 3 hermetic rule: the in-process renderer cases must not see the caller's SEP_* / CK_* / SB_* either.
    clean = _clean_env(); os.makedirs(clean["HOME"], exist_ok=True)
    os.environ.clear(); os.environ.update(clean)                              # SEP_UNDER_TEST was already read into SEP
    ok = 0
    for name, fn in CASES:
        try:
            fn(); print("PASS " + name); ok += 1
        except AssertionError as e:
            print("FAIL %s -- %s" % (name, str(e).replace("\n", "\n    ")))
        except Exception as e:
            print("FAIL %s -- unexpected %s: %s" % (name, type(e).__name__, "".join(traceback.format_exc().splitlines()[-3:])))
    print("TOTAL passed %d / %d" % (ok, len(CASES)))
    shutil.rmtree(T, ignore_errors=True)
    return 0 if ok == len(CASES) else 1

if __name__ == "__main__":
    sys.exit(main())

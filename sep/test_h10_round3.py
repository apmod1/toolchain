#!/usr/bin/env python3
"""H10 round 3: targeted tests (chosen from reading the code, NOT blind) for the fixed report rows
(at / causes / omitted frames) and for two surviving mutants.

Written from SHEET.md, SPEC.md (revision 2) and AMENDMENTS_R3.md. Standard library only.
Programs are located only through SEP_UNDER_TEST and SEP_BASELINE. Self-contained.
"""
import atexit
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile

# ----------------------------------------------------------------------------
# [TEXT] strings (one constant each)
# ----------------------------------------------------------------------------
WITHHELD = "‹withheld›"
WITHHELD_SUFFIX = "[‹withheld›]"
UNREADABLE = "RESULTS UNREADABLE (this run does not count)"
INTERNAL = "‹internal›"

FIXED_NAMES = ("initializationError", "classMethod")

# ----------------------------------------------------------------------------
# characters (SPEC "Terms" plus tab)
# ----------------------------------------------------------------------------
CONTROLS = ([chr(i) for i in range(0, 9)] + [chr(i) for i in range(10, 32)]
            + [chr(127)] + [chr(i) for i in range(128, 160)] + [" ", " "])
BAD = frozenset(CONTROLS + ["\t"])
# what a well-formed XML 1.0 file can carry
XML_CHARS = (["\t", "\n", "\r", "\x7f"] + [chr(i) for i in range(128, 160)]
             + [" ", " "])
XML_INLINE = [c for c in XML_CHARS if c not in "\r\n"]


def flat(text, keep=""):
    """The harmless twin: every covered character becomes one space."""
    return "".join(" " if c in BAD and c not in keep else c for c in text)


# ----------------------------------------------------------------------------
# sandbox
# ----------------------------------------------------------------------------
ROOT = os.path.realpath(tempfile.mkdtemp(prefix="h10deep-"))


def force_rmtree(path):
    if not os.path.isdir(path):
        return
    for base, dirs, _files in os.walk(path):
        for d in dirs:
            full = os.path.join(base, d)
            if not os.path.islink(full):
                try:
                    os.chmod(full, 0o700)
                except OSError:
                    pass
    shutil.rmtree(path, ignore_errors=True)


atexit.register(force_rmtree, ROOT)

REPO = os.path.join(ROOT, "repo")
WSDIR = os.path.join(ROOT, "ws")
MANIFESTS = os.path.join(ROOT, "manifests")
COLLECTED = os.path.join(ROOT, "collected")
MDIR = os.path.join(ROOT, "m")
RUNS = os.path.join(ROOT, "runs")
LOCKS = os.path.join(ROOT, "locks")
HOME = os.path.join(ROOT, "home")
ROLES = os.path.join(ROOT, "roles.json")
STUB = os.path.join(ROOT, "stub.py")
SCENARIO = os.path.join(ROOT, "scenario.json")
CALLED = os.path.join(ROOT, "stub-called")

for _d in (REPO, WSDIR, MANIFESTS, COLLECTED, MDIR, RUNS, LOCKS, HOME):
    os.makedirs(_d, exist_ok=True)

AG = "app/src/test/java/com/example/agent/"
TD = "app/src/test/java/com/example/"
PKG = "com.example.agent."


class CannotRun(Exception):
    pass


def make_env():
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("SEP_", "CK_", "SB_", "GIT_"))}
    env.update({
        "SEP_ROLES": ROLES,
        "SEP_GIT_DIR": os.path.join(REPO, ".git"),
        "SEP_MANIFESTS": MANIFESTS,
        "SEP_COLLECTED": COLLECTED,
        "SEP_WS_ANY_DEST": "1",
        "CK_RUN_M": MDIR,
        "CK_RUN_RUNS": RUNS,
        "SB_LOCK_DIR": LOCKS,
        "CK_RUN_STUB": STUB,
        "PYTHONDONTWRITEBYTECODE": "1",
        "HOME": HOME,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
    })
    return env


def sh(argv, cwd=None, timeout=60):
    proc = subprocess.Popen(argv, cwd=cwd or ROOT, env=make_env(), stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            proc.communicate(timeout=5)
        except Exception:
            pass
        raise CannotRun("timeout after %ss" % timeout)
    return (proc.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"))


STUB_SOURCE = r'''
import json, os, sys
role, cmd, cls, scratch, m = sys.argv[1:6]
with open(@SCENARIO@, encoding="utf-8") as fh:
    sc = json.load(fh)
base = os.path.basename(scratch.rstrip("/"))
name = ("compile-%s.log" if cmd == "compile" else "build-%s.log") % base
status = "BUILD FAILED" if sc["failed"] else "BUILD SUCCESSFUL"
body = "".join(d.replace("{S}", scratch) + "\n" for d in sc["diags"])
with open(os.path.join(m, name), "wb") as fh:
    fh.write((body + status + "\n").encode("utf-8"))
if cmd != "compile":
    out = os.path.join(m, "results", base)
    os.makedirs(out, exist_ok=True)
    for fname, text in sc["results"].items():
        with open(os.path.join(out, fname), "wb") as fh:
            fh.write(text.encode("utf-8"))
open(@CALLED@, "w").close()
sys.exit(1 if sc["failed"] else 0)
'''


def write_stub():
    src = STUB_SOURCE.replace("@SCENARIO@", repr(SCENARIO)).replace("@CALLED@", repr(CALLED))
    with open(STUB, "w", encoding="utf-8") as fh:
        fh.write("#!%s\n%s" % (sys.executable, src))
    os.chmod(STUB, 0o755)


# ----------------------------------------------------------------------------
# result XML
# ----------------------------------------------------------------------------
def esc(text, attr):
    out = []
    for c in text:
        if c == "&":
            out.append("&amp;")
        elif c == "<":
            out.append("&lt;")
        elif c == ">":
            out.append("&gt;")
        elif attr and c == '"':
            out.append("&quot;")
        elif c == "\n" and not attr:
            out.append(c)
        elif c in BAD:
            out.append("&#%d;" % ord(c))
        else:
            out.append(c)
    return "".join(out)


def tc(cls=PKG + "Probe", name="works", msg="plain", body=None, kind="failure"):
    """One test case. msg=None: no message attribute. body='' : empty element."""
    if body is None:
        body = "java.lang.AssertionError: %s" % ("" if msg is None else msg)
    return {"cls": cls, "name": name, "msg": msg, "body": body, "kind": kind}


def suite_xml(cases, suite="com.example.agent.Probe", extra=""):
    parts = ['<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="%s" tests="%d">\n'
             % (esc(suite, True), len(cases))]
    for c in cases:
        parts.append('<testcase name="%s" classname="%s">' % (esc(c["name"], True),
                                                              esc(c["cls"], True)))
        attr = "" if c["msg"] is None else ' message="%s"' % esc(c["msg"], True)
        if c["kind"] == "skipped":
            parts.append("<skipped%s/>" % attr)
        else:
            parts.append("<%s%s>%s</%s>" % (c["kind"], attr, esc(c["body"], False), c["kind"]))
        parts.append("</testcase>\n")
    parts.append(extra + "</testsuite>\n")
    return "".join(parts)


# ----------------------------------------------------------------------------
# fixture repository
# ----------------------------------------------------------------------------
def W(*words):
    return "".join("// %s\n" % w for w in words)


REPO_FILES = {
    "build.gradle.kts": "// ZqRootGradle\n",
    "settings.gradle.kts": "// ZqSettingsGradle\n",
    "gradle.properties": "# ZqProps\n",
    "gradlew": "#!/bin/sh\n",
    "app/build.gradle.kts": "// ZqAppGradle\n",
    "app/src/main/java/com/example/fx/Small.kt":
        "package com.example.fx\n// ZqMainOnly\nclass Small { fun ping(): Int = 1 }\n",
    # listed with --modify: these count
    TD + "listed/Upper.KT": W("ZqExtUpperKT"),
    TD + "listed/Mixed.Kt": W("ZqExtMixedKt"),
    TD + "listed/Script.Kts": W("ZqExtMixedKts"),
    TD + "listed/plain.kts": W("ZqExtPlainKts"),
    TD + "listed/Caps.JAVA": W("ZqExtUpperJava"),
    TD + "listed/Low.java": W("ZqExtLowJava"),
    "app/src/test/resources/Res.kt": W("ZqResourceKt"),
    "app/src/test/kotlin/com/example/Other.kt": W("ZqKotlinDir"),
    TD + "listed/Pre.kt": W("ZqListedPre", "ZqWillBeRemoved"),
    # listed with --modify: wrong kind of file, these do not count
    "app/src/test/resources/names.txt": "ZqResTxt\n`Zres tick name`\n",
    "app/src/test/resources/data.json": '{"ZqResJson": 1}\n',
    TD + "listed/notes.md": "ZqExtMd\n",
    TD + "listed/old.kt.bak": "ZqExtBak\n",
    TD + "listed/x.ktx": "ZqExtKtx\n",
    TD + "listed/fookt": "ZqExtNoDot\n",
    TD + "listed/y.kt.txt": "ZqExtKtTxt\n",
    TD + "listed/build.gradle": "ZqExtGradle\n",
    # never listed: hidden
    TD + "listed/Pre.kts": W("ZqPrefixSibling"),
    TD + "hidden/SecretTest.kt":
        "package com.example.hidden\nclass ZqHiddenClass { fun ZqHiddenTest() {}\n"
        " fun `Zhidden tick name`() {} }\n// ZqHiddenInner\n",
    TD + "agentx/Near.kt": W("ZqAgentPrefixDir"),
    TD + "agent_helpers.kt": W("ZqAgentPrefixFile"),
    # deny path cases
    TD + "denyzone/Denied.kt": W("ZqDeniedListed"),
}

LISTED_GOOD = [p for p in REPO_FILES if p.endswith(("Upper.KT", "Mixed.Kt", "Script.Kts",
                                                    "plain.kts", "Caps.JAVA", "Low.java",
                                                    "resources/Res.kt", "Other.kt",
                                                    "listed/Pre.kt"))]
LISTED_BAD = ["app/src/test/resources/names.txt", "app/src/test/resources/data.json",
              TD + "listed/notes.md", TD + "listed/old.kt.bak", TD + "listed/x.ktx",
              TD + "listed/fookt", TD + "listed/y.kt.txt", TD + "listed/build.gradle"]

_FIXTURE = {}


def git(*args):
    rc, out, err = sh(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                       "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"] + list(args),
                      cwd=REPO, timeout=30)
    if rc != 0:
        raise CannotRun("git %s: %s" % (args[0], err[-300:]))
    return out.strip()


def put(base, rel, content):
    path = os.path.join(base, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.isfile(path):
        os.chmod(path, 0o600)
    with open(path, "wb") as fh:
        fh.write(content if isinstance(content, bytes) else content.encode("utf-8"))


def revision(size):
    if "error" in _FIXTURE:
        raise CannotRun(_FIXTURE["error"])
    if not _FIXTURE:
        try:
            write_stub()
            git("init", "-q")
            for rel, content in REPO_FILES.items():
                put(REPO, rel, content)
            git("add", "-A", "-f")
            git("commit", "-q", "-m", "small")
            small = git("rev-parse", "HEAD")
            facade = ["package com.example.fx", "class VaultFacade {"]
            facade += ["    fun publicOp%02d(x: Int): Int = x" % i for i in range(22)]
            facade += ["    private fun hiddenStep%02d(x: Int): Int = x" % i for i in range(24)]
            facade += ["}", ""]
            put(REPO, "app/src/main/java/com/example/fx/VaultFacade.kt", "\n".join(facade))
            git("add", "-A", "-f")
            git("commit", "-q", "-m", "large")
            _FIXTURE.update(small=small, large=git("rev-parse", "HEAD"))
        except Exception as exc:
            _FIXTURE["error"] = "fixture setup failed: %s" % exc
            raise CannotRun(_FIXTURE["error"])
    return _FIXTURE[size]


def ws_of(role):
    return os.path.join(WSDIR, role)


def write_roles(deny_rel):
    roles = {}
    ws = ws_of("ck-test")
    common = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew",
              "app/build.gradle.kts"]
    roles["ck-test"] = {
        "workspace": ws,
        "archive_paths": common + ["app/src/test"],
        "tools": ["Read", "Write"],
        "read_roots": [ws],
        "write_roots": [os.path.join(ws, "app/src/test")],
        "deny": [os.path.join(ws, d) for d in deny_rel],
        "deny_write": [],
        "bash_forms": [],
        "hidden_reads": [os.path.join(ws, "app/src/test")],
        "new_file_roots": [os.path.join(ws, "app/src/test/java/com/example/agent")],
        "modify_manifest": os.path.join(MANIFESTS, "ck-test.json"),
    }
    for name, writable in (("ck-code", "app/src/main"), ("ck-mutant", "mutants/MUTANTS.json")):
        w = ws_of(name)
        roles[name] = {
            "workspace": w,
            "archive_paths": common + ["app/src/main"],
            "tools": ["Read", "Write"],
            "read_roots": [w],
            "write_roots": [os.path.join(w, writable)],
            "deny": [],
            "deny_write": [],
            "bash_forms": [],
        }
    with open(ROLES, "w", encoding="utf-8") as fh:
        json.dump({"roles": roles}, fh)


def program_dir(var):
    value = os.environ.get(var)
    if not value:
        raise CannotRun("%s is not set" % var)
    value = os.path.abspath(value)
    if not os.path.isdir(value):
        raise CannotRun("%s is not a folder" % var)
    return value


PROBE_SOURCE = "package com.example.agent\nclass Probe { fun works() {} }\n"


class Report:
    def __init__(self, rc, out, err, run_dirs):
        self.rc, self.out, self.err, self.run_dirs = rc, out, err, run_dirs
        self.lines = out.split("\n")
        if self.lines and self.lines[-1] == "":
            self.lines.pop()

    def fails(self):
        return [x for x in self.lines if x.startswith("  FAIL ")]

    def norm(self):
        text = re.sub(r"ck-(?:test|code|mutant)-\d{8}T\d{6}Z(?:-\d+)?", "RUNID", self.out)
        return re.sub(r"@ [0-9a-f]{12}", "@ REV", text)

    def raw_results(self):
        data = []
        for d in self.run_dirs:
            res = os.path.join(d, "results")
            if os.path.isdir(res):
                for name in os.listdir(res):
                    with open(os.path.join(res, name), "rb") as fh:
                        data.append(fh.read().decode("utf-8", "replace"))
        return "".join(data)


def execute(prog="SEP_UNDER_TEST", role="ck-test", cmd="test", cls="Probe", size="large",
            modify=(), files=None, cases=None, results=None, diags=(), failed=None, deny=(),
            present=()):
    """Fresh workspace, build, add agent files, run once."""
    progdir = program_dir(prog)
    rev = revision(size)
    force_rmtree(ws_of(role))
    write_roles(deny)
    build = [sys.executable, "-I", os.path.join(progdir, "sb_ws.py"), "build", role,
             "--rev", rev]
    for m in modify:
        build += ["--modify", m]
    build.append("--force")
    rc, out, err = sh(build, timeout=90)
    if rc != 0:
        raise CannotRun("build exit %d: %s" % (rc, (err or out)[-300:]))
    agent_files = {}
    if role == "ck-test":
        agent_files[AG + "Probe.kt"] = PROBE_SOURCE
    agent_files.update(files or {})
    for rel, content in agent_files.items():
        put(ws_of(role), rel, content)
    absent = [p for p in present if not os.path.isfile(os.path.join(ws_of(role), p))]
    if absent:
        raise CannotRun("fixture files are not in the workspace: %r" % absent[:5])
    if cases is None:
        cases = [tc()]
    if results is None:
        results = {"TEST-com.example.agent.Probe.xml": suite_xml(cases)}
    if failed is None:
        failed = cmd != "compile" or bool(diags)
    with open(SCENARIO, "w", encoding="utf-8") as fh:
        json.dump({"results": results, "diags": list(diags), "failed": failed}, fh)
    if os.path.exists(CALLED):
        os.remove(CALLED)
    before = set(os.listdir(RUNS))
    argv = [sys.executable, "-I", os.path.join(progdir, "runner", "ck_run.py"), role, cmd]
    if cmd == "test" or (role == "ck-mutant" and cmd == "compile"):
        argv.append(cls)
    rc, out, err = sh(argv, timeout=120)
    new = [os.path.join(RUNS, d) for d in set(os.listdir(RUNS)) - before]
    if "Traceback (most recent call last)" in err + out:
        raise CannotRun("traceback: %s" % (err or out)[-400:])
    # whether ck-mutant "check" calls the build stub is not specified
    if rc not in (0, 1) or (cmd != "check" and not os.path.exists(CALLED)):
        raise CannotRun("run did not happen: exit %d: %s" % (rc, (out + err)[-300:]))
    return Report(rc, out, err, new)


class Lazy:
    def __init__(self, fn):
        self.fn, self.done, self.value, self.error = fn, False, None, None

    def __call__(self):
        if not self.done:
            self.done = True
            try:
                self.value = self.fn()
            except Exception as exc:
                self.error = "%s: %s" % (type(exc).__name__, exc)
        if self.error:
            raise CannotRun(self.error)
        return self.value


def run_of(**kw):
    return Lazy(lambda: execute(**kw))


# ----------------------------------------------------------------------------
# case bookkeeping
# ----------------------------------------------------------------------------
PASSED = 0
TOTAL = 0


def safe(text):
    return text.encode("ascii", "backslashreplace").decode("ascii")


def case(label, fn):
    global PASSED, TOTAL
    TOTAL += 1
    try:
        fn()
    except Exception as exc:
        reason = ascii("%s: %s" % (type(exc).__name__, exc))
        print("FAIL %s -- %s" % (safe(label), reason[:3000]), flush=True)
        return
    PASSED += 1
    print("PASS %s" % safe(label), flush=True)


def need(cond, why):
    if not cond:
        raise AssertionError(why)


def happened(rep, failed_count, skipped=0):
    tests = [x for x in rep.lines if x.startswith("TESTS:")]
    # whether "run" includes skipped tests is not specified: accept either
    wanted = ["TESTS: run %d, failed %d, skipped %d" % (run, failed_count, skipped)
              for run in (failed_count + skipped, failed_count)]
    need(len(tests) == 1 and tests[0] in wanted,
         "TESTS lines %r, wanted %r; head %r" % (tests, wanted[0], rep.lines[:4]))
    need(len(rep.fails()) == failed_count,
         "%d FAIL lines, wanted %d" % (len(rep.fails()), failed_count))
    need(rep.rc == 1, "exit %d, wanted 1" % rep.rc)


def no_rejections(rep):
    need(rep.lines and "; 0 rejected change(s) ignored" in rep.lines[0],
         "cannot judge: a fixture file was rejected: %r" % rep.lines[:6])



def clean_lines(rep):
    for line in rep.lines:
        hit = sorted({hex(ord(c)) for c in line if c in BAD})
        need(not hit, "characters %s in line %r" % (hit, line[:200]))


# ----------------------------------------------------------------------------
# name batches
# ----------------------------------------------------------------------------
W_ = WITHHELD
WS_ = WITHHELD_SUFFIX


def shown(label, name):
    """probe: head shown"""
    return (label, PKG + "Probe", name, "Probe", name)


def hidden(label, name):
    return (label, PKG + "Probe", name, "Probe", W_)


def cshown(label, cls):
    return (label, PKG + cls, "works", cls, "works")


def chidden(label, cls):
    return (label, PKG + cls, "works", W_, "works")


def both(tag, text, visible):
    """The same text as test part and as class part."""
    if visible:
        return [shown("%s [test part]" % tag, text), cshown("%s [class part]" % tag, text)]
    return [hidden("%s [test part]" % tag, text), chidden("%s [class part]" % tag, text)]


def name_batch(title, probes, rejected_ok=False, witness=(), present=(), **kw):
    """witness: words written in this batch's own sources. They must be shown in the same run,
    or no case of the batch passes, so an absence check cannot pass on a missing source.
    present: workspace paths that must exist for the absence checks to mean anything
    (files the agent writes through files= are added automatically)."""
    absence = any(WITHHELD in p[3] + p[4] for p in probes)
    sourced = bool(kw.get("files") or kw.get("modify"))
    unguarded = absence and sourced and not witness
    witnesses = [shown("control: source witness %s" % w[:40], w) for w in witness]
    all_probes = ([("control: Probe > works", PKG + "Probe", "works", "Probe", "works")]
                  + witnesses + probes)
    cases = [tc(cls=p[1], name=p[2], msg="mark %03d" % i) for i, p in enumerate(all_probes)]
    assert len(cases) <= 110, title
    needed = list(present) + list(kw.get("files") or {})
    rep = run_of(cases=cases, present=needed, **kw)

    def line_for(r, i):
        found = [x for x in r.fails() if x.endswith(": mark %03d" % i)]
        return found[0] if len(found) == 1 else r.fails()[i]

    def check(i):
        need(not unguarded, "test bug: batch has absence checks and no source witness")
        r = rep()
        happened(r, len(cases))
        if not rejected_ok:
            no_rejections(r)
        for j in list(range(1 + len(witnesses))) + [i]:
            p = all_probes[j]
            want = "  FAIL %s > %s: " % (p[3], p[4])
            got = line_for(r, j)
            need(got.startswith(want), "wanted prefix %r, got %r%s" % (
                want, got[:260],
                (" ; header: %r" % r.lines[:8]) if rejected_ok else ""))

    for i, p in enumerate(all_probes):
        if p[0].startswith("control: "):
            label = "control: %s: %s" % (title, p[0][len("control: "):])
        else:
            label = "%s: %s" % (title, p[0])
        case(label, lambda i=i: check(i))
    return rep

# ============================================================================
# round 3: new row format [TEXT] (AMENDMENTS_R3 item 11); each prefix in one constant
# ============================================================================
ROW_AT = "      at: "
ROW_CAUSES = "      causes: "
ROW_OMIT = "      omitted frames: "
ROW_NONE = "-"
AT_SEP = ", "
CAUSE_SEP = " | "
MORE_FMT = " (+%d more)"

TOP = "java.lang.AssertionError: "
HIDDEN_FILE = "SecretTest.kt"          # in the workspace, not readable by ck-test
FAKE_NAMES = ["ZqCap%02d" % i for i in range(40)]


def vis(n, who="works"):
    return "\tat com.example.agent.Probe.%s(Probe.kt:%d)" % (who, n)


def hid(n):
    return "\tat com.example.hidden.ZqHiddenClass.ZqHiddenTest(%s:%d)" % (HIDDEN_FILE, n)


def cause(text, typ="com.example.fx.Boom"):
    return "Caused by: %s: %s" % (typ, text)


def indentation_ok(rep):
    """SPEC 15 first sentence and AMENDMENTS_R3 11: FAIL has 2 spaces, the three rows 6."""
    for line in rep.out.splitlines():
        if line.lstrip().startswith("FAIL "):
            need(line.startswith("  FAIL "), "FAIL indentation: %r" % line)
        for prefix in (ROW_AT, ROW_CAUSES, ROW_OMIT):
            if line.lstrip().startswith(prefix.lstrip()):
                need(line.startswith(prefix), "row indentation: %r" % line)


def fail_blocks(rep):
    """For each FAIL line: the lines that follow it up to the next line not indented by 6."""
    out, current = [], None
    for line in rep.lines:
        if line.startswith("  FAIL "):
            current = []
            out.append(current)
        elif current is not None and line.startswith("      "):
            current.append(line)
        else:
            current = None
    return out


def shape(block, where=""):
    need(len(block) == 3 and block[0].startswith(ROW_AT) and block[1].startswith(ROW_CAUSES)
         and block[2].startswith(ROW_OMIT),
         "%s: rows after FAIL are not exactly at/causes/omitted: %r" % (where, block))
    at = block[0][len(ROW_AT):]
    more = 0
    m = re.match(r"^(.*?)\s\(\+(\d+) more\)$", at)
    if m:
        at, more = m.group(1), int(m.group(2))
    frames = [] if at == ROW_NONE else at.split(AT_SEP)
    cs = block[1][len(ROW_CAUSES):]
    causes = [] if cs == ROW_NONE else cs.split(CAUSE_SEP)
    om = block[2][len(ROW_OMIT):]
    need(om.isdigit(), "omitted count is not a number: %r" % block[2])
    return frames, more, causes, int(om)


def spec(name, msg=None, rest=(), body=None, at=None, causes=None, omitted=0, more=0,
         at_has=None, no=(), no_at=(), twin=True, n_causes=None):
    """One failure. msg: message attribute; trace = body, or msg + LF + rest lines."""
    if body is None:
        body = msg + "".join("\n" + x for x in rest)
    return dict(name=name, msg=msg, body=body, at=at, causes=causes, omitted=omitted, more=more,
                at_has=at_has, no=no, no_at=no_at, twin=twin, n_causes=n_causes)


CONTROL_SPEC = dict(name="control: Probe > works, no frames, no causes", msg=TOP + "plain",
                    body=TOP + "plain", at=[], causes=[], omitted=0, more=0, at_has=None, no=(),
                    no_at=(), twin=True, n_causes=None)


def to_case(sp):
    return tc(msg=sp["msg"], body=sp["body"])


def twin_case(sp):
    """Every line-breaking character of the message becomes one space (its copy at the start of
    the trace too); the genuine lines after the copy keep their line feeds."""
    m, b = sp["msg"], sp["body"]
    if b.startswith(m):
        return tc(msg=flat(m), body=flat(m) + flat(b[len(m):], keep="\n"))
    return tc(msg=flat(m), body=flat(b, keep="\n"))


def check_spec(rep, idx, sp, total):
    happened(rep, total)
    no_rejections(rep)
    blocks_ = fail_blocks(rep)
    need(len(blocks_) == total, "%d FAIL blocks, wanted %d: %r" % (len(blocks_), total,
                                                                  rep.lines[:40]))
    b = blocks_[idx]
    frames, more, causes, omitted = shape(b, sp["name"])
    where = "rows %r" % b
    if sp["at"] is not None:
        need(frames == sp["at"] and more == sp["more"],
             "frames %r (+%d more), wanted %r (+%d more); %s"
             % (frames, more, sp["at"], sp["more"], where))
    if sp["at_has"]:
        for f in sp["at_has"]:
            need(f in frames, "visible frame %r missing from the at row; %s" % (f, where))
    if sp["causes"] is not None:
        need(len(causes) == len(sp["causes"]),
             "%d cause entries, wanted %d; %s" % (len(causes), len(sp["causes"]), where))
        for entry, token in zip(causes, sp["causes"]):
            need(token in entry, "cause entry %r lacks %r; %s" % (entry, token, where))
    if sp["n_causes"] is not None:
        need(len(causes) == sp["n_causes"], "%d cause entries, wanted %d; %s"
             % (len(causes), sp["n_causes"], where))
    if sp["omitted"] is not None:
        need(omitted == sp["omitted"], "omitted frames %d, wanted %d; %s"
             % (omitted, sp["omitted"], where))
    text = "\n".join(b)
    for tok in sp["no"]:
        need(tok not in text, "%r must not appear in the three rows; %s" % (tok, where))
    for tok in sp["no_at"]:
        need(tok not in b[0], "%r must not appear in the at row; %s" % (tok, where))


def rows_group(title, specs, **kw):
    """One run holding the control and all specs; a case per spec; a twin comparison per
    spec that has twin=True (the twin has every line-breaking character replaced by one space,
    so the line breaks are in the same places)."""
    allspecs = [CONTROL_SPEC] + specs
    total = len(allspecs)
    real = run_of(cases=[to_case(s) for s in allspecs], **kw)
    harmless = run_of(cases=[twin_case(s) for s in allspecs], **kw)

    def row_check(i):
        r = real()
        for j in (0, i):
            check_spec(r, j, allspecs[j], total)
        indentation_ok(r)
        clean_lines(r)

    def twin_check(i):
        r, h = real(), harmless()
        happened(h, total)
        need(len(r.out.splitlines()) == len(h.out.splitlines()),
             "splitlines %d vs harmless %d; report %r"
             % (len(r.out.splitlines()), len(h.out.splitlines()), fail_blocks(r)[i]))
        need(len(r.lines) == len(h.lines), "LF lines %d vs %d" % (len(r.lines), len(h.lines)))
        rid = lambda rows: [re.sub(r"ck-test-\d{8}T\d{6}Z(?:-\d+)?", "RUNID", x) for x in rows]
        need(rid(fail_blocks(r)[i]) == rid(fail_blocks(h)[i]),
             "rows differ from the harmless twin: %r vs %r" % (fail_blocks(r)[i],
                                                               fail_blocks(h)[i]))
        # SPEC 15 plus AMENDMENTS_R3 10: a genuine visible frame still prints
        need(any("Probe.kt:" in f for f in shape(fail_blocks(r)[i])[0]) or
             "Probe.kt:" not in allspecs[i]["body"],
             "no genuine visible frame printed: %r" % fail_blocks(r)[i])

    case("control: %s: control failure has the three rows with nothing" % title,
         lambda: row_check(0))
    for i, sp in enumerate(allspecs):
        if i == 0:
            continue
        case("rows: %s: %s" % (title, sp["name"]), lambda i=i: row_check(i))
        if sp["twin"]:
            case("S15 line count and rows equal the harmless twin: %s: %s" % (title, sp["name"]),
                 lambda i=i: twin_check(i))
    return real, harmless


# ---- case 1: top message with a continuation shaped like cause, visible frame, hidden frame
def shaped(sep, order="cvh"):
    parts = {"c": cause("fakecause", "com.example.fx.Forged"),
             "v": vis(77, "fake"), "h": hid(88)}
    return TOP + "top1" + "".join(sep + parts[k] for k in order)


GENUINE = [vis(5), hid(9), cause("realcause")]
G_EXP = dict(at=["Probe.kt:5"], causes=["realcause"], omitted=1,
             no=["fakecause", "Probe.kt:77", "SecretTest.kt:88"])
rows_group("case 1 message continuation (LF)", [
    spec("cause, visible frame, hidden frame", shaped("\n"), GENUINE, **G_EXP),
    spec("hidden frame, visible frame, cause", shaped("\n", "hvc"), GENUINE, **G_EXP),
    spec("visible frame only in the message", shaped("\n", "v"), GENUINE, **G_EXP),
    spec("hidden frame only in the message", shaped("\n", "h"), GENUINE, **G_EXP),
])

# ---- case 2: line ends as character references in the attribute
rows_group("case 2 message continuation (CRLF and CR)", [
    spec("CRLF (&#13;&#10;) in message and trace", shaped("\r\n"), GENUINE, **G_EXP),
    spec("lone CR (&#13;) in message and trace", shaped("\r"), GENUINE, **G_EXP),
    spec("mixed CRLF, CR, LF in message and trace",
         TOP + "top1\r\n" + cause("fakecause", "com.example.fx.Forged") + "\r" + vis(77, "fake")
         + "\n" + hid(88), GENUINE, **G_EXP),
])
# the trace copy uses another kind of line end than the attribute (AMENDMENTS_R3 13)
rows_group("case 2 message and trace use different line ends", [
    spec("message CRLF, trace LF", shaped("\r\n"), twin=False,
         body=shaped("\n") + "\n" + "\n".join(GENUINE), **G_EXP),
    spec("message CR, trace LF", shaped("\r"), twin=False,
         body=shaped("\n") + "\n" + "\n".join(GENUINE), **G_EXP),
    spec("message CR, trace CRLF", shaped("\r"), twin=False,
         body=shaped("\r\n") + "\n" + "\n".join(GENUINE), **G_EXP),
    spec("message LF, trace CR", shaped("\n"), twin=False,
         body=shaped("\r") + "\n" + "\n".join(GENUINE), **G_EXP),
])

# ---- case 3: the trace does not contain the message verbatim: nothing is skipped
rows_group("case 3 trace without the message", [
    spec("frame between the message lines",
         msg=TOP + "alpha\n" + cause("topcause", "com.example.fx.A"), twin=False,
         body=TOP + "alpha\n" + vis(5) + "\n" + cause("topcause", "com.example.fx.A") + "\n"
         + hid(9),
         at=["Probe.kt:5"], causes=["topcause"], omitted=1),
    spec("other exception type, frame-shaped message line is a real frame",
         msg=TOP + "x\n" + vis(41, "m"), twin=False,
         body="java.lang.IllegalStateException: x\n" + vis(41, "m") + "\n" + vis(5),
         at=["Probe.kt:41", "Probe.kt:5"], causes=[], omitted=0),
    spec("trace holds a shortened message",
         msg=TOP + "y\n" + cause("truncabc", "com.example.fx.A"), twin=False,
         body=TOP + "y\n" + cause("truncab", "com.example.fx.A") + "\n" + vis(5),
         at=["Probe.kt:5"], causes=["truncab"], omitted=0),
    spec("trace of an unrelated text with hidden frame",
         msg=TOP + "zeta", twin=False,
         body="java.lang.IllegalStateException: other\n" + hid(3) + "\n" + vis(5),
         at=["Probe.kt:5"], causes=[], omitted=1),
])

# ---- case 4: nested causes
INNER_MULTI = ("Caused by: com.example.fx.Inner: head\u2028" + cause("f2", "com.example.fx.Fake")
               + "\u0085" + vis(99, "fake") + "\u2028" + hid(98))
rows_group("case 4 nested causes", [
    spec("nested cause repeats the top message", TOP + "topmsg",
         [vis(5), "Caused by: " + TOP + "topmsg", hid(9)],
         at=["Probe.kt:5"], causes=["topmsg"], omitted=1),
    spec("nested cause repeats a multi-line top message",
         TOP + "tfirst\n" + cause("ffirst", "com.example.fx.F"),
         [vis(5), "Caused by: " + TOP + "tfirst", cause("ffirst", "com.example.fx.F"), hid(9)],
         at=["Probe.kt:5"], causes=["tfirst"], omitted=1, twin=False),
    spec("nested message with U+2028 and U+0085 holding cause- and frame-shaped text",
         TOP + "m4", [vis(5), INNER_MULTI, hid(9)],
         at=["Probe.kt:5"], causes=None, n_causes=1, omitted=1, no_at=["Probe.kt:99", "SecretTest.kt:98"]),
    spec("nested message with LF lines and U+2028 / U+0085 inside them",
         TOP + "m4",
         [vis(5), "Caused by: com.example.fx.Inner: head\u2028tail",
          cause("f1\u0085more", "com.example.fx.Fake"), vis(99, "fake") + "\u2028x",
          hid(98) + "\u0085y", hid(9)],
         at_has=["Probe.kt:5"], omitted=1),
    spec("top message holds U+2028 and U+0085 shaped text",
         TOP + "top\u2028" + cause("fakecause", "com.example.fx.Forged") + "\u0085" + vis(77, "fake")
         + "\u2028" + hid(88),
         [vis(5), hid(9), cause("realcause")], **G_EXP),
])

# ---- case 5: every genuine frame is visible: the omitted count is exactly 0
HID_LINES = [hid(1), hid(2), hid(3)]
rows_group("case 5 genuine frames all visible", [
    spec("hidden-frame lines in the message (LF)", TOP + "m5\n" + "\n".join(HID_LINES),
         [vis(5), vis(6)], at=["Probe.kt:5", "Probe.kt:6"], causes=[], omitted=0),
    spec("hidden-frame lines in the message (CRLF)", TOP + "m5\r\n" + "\r\n".join(HID_LINES),
         [vis(5), vis(6)], at=["Probe.kt:5", "Probe.kt:6"], causes=[], omitted=0),
    spec("hidden-frame lines in the message (CR)", TOP + "m5\r" + "\r".join(HID_LINES),
         [vis(5), vis(6)], at=["Probe.kt:5", "Probe.kt:6"], causes=[], omitted=0),
    spec("hidden-frame lines in the message, one line with U+2028",
         TOP + "m5\u2028" + "\u2028".join(HID_LINES), [vis(5), vis(6)],
         at=["Probe.kt:5", "Probe.kt:6"], causes=[], omitted=0),
    spec("hidden-frame text inside a genuine cause message",
         TOP + "m5", [vis(5), vis(6), "Caused by: com.example.fx.Inner: head\u2028" + hid(7)
                      + "\u0085" + hid(8)],
         at=["Probe.kt:5", "Probe.kt:6"], causes=None, n_causes=1, omitted=0),
    spec("no hidden frame anywhere", TOP + "m5", [vis(5), vis(6)],
         at=["Probe.kt:5", "Probe.kt:6"], causes=[], omitted=0),
])

# ---- case 6: row presence and order
many = [vis(i) for i in range(1, 14)]
rows_group("case 6 rows", [
    spec("zero frames, zero causes", TOP + "m6", [], at=[], causes=[], omitted=0),
    spec("empty trace", TOP + "m6", body="", at=[], causes=[], omitted=0, twin=False),
    spec("frames only", TOP + "m6", [vis(5), vis(6)], at=["Probe.kt:5", "Probe.kt:6"],
         causes=[], omitted=0),
    spec("causes only", TOP + "m6", [cause("onlycause")], at=[], causes=["onlycause"], omitted=0),
    spec("hidden frames only", TOP + "m6", [hid(1), hid(2)], at=[], causes=[], omitted=2),
    spec("failure one of several: 2 visible, 1 hidden, no cause", TOP + "m6a",
         [vis(1), hid(2), vis(3)], at=["Probe.kt:1", "Probe.kt:3"], causes=[], omitted=1),
    spec("failure two of several: 3 hidden, 2 causes", TOP + "m6b",
         [hid(1), hid(2), hid(3), cause("causeone"), cause("causetwo")], at=[], causes=["causeone", "causetwo"],
         omitted=3),
    spec("failure three of several: 1 visible, 4 causes", TOP + "m6c",
         [vis(7), cause("causeone"), cause("causetwo"), cause("causethree"), cause("causefour")],
         at=["Probe.kt:7"], n_causes=3, omitted=0),
    spec("exactly 10 frames", TOP + "m6d", many[:10], at=["Probe.kt:%d" % i for i in range(1, 11)],
         causes=[], omitted=0),
    spec("11 frames", TOP + "m6e", many[:11], at=["Probe.kt:%d" % i for i in range(1, 11)],
         more=1, causes=[], omitted=0),
    spec("13 visible frames, 2 hidden among them", TOP + "m6f",
         many[:4] + [hid(1)] + many[4:9] + [hid(2)] + many[9:],
         at=["Probe.kt:%d" % i for i in range(1, 11)], more=3, causes=[], omitted=2),
])


def cap_case(label, extra_files, strict):
    cases = [tc()] + [tc(name=FAKE_NAMES[i], msg=TOP + "cap%02d" % i,
                         body=TOP + "cap%02d\n%s\n%s" % (i, vis(5 + i), cause("cc%02d" % i)))
                      for i in range(34)]
    src = "package com.example.agent\n" + "".join("// %s\n" % n for n in FAKE_NAMES)
    files = {AG + "Caps.kt": src}
    files.update(extra_files)
    rep = run_of(cases=cases, files=files, size="large")

    def check(strict):
        r = rep()
        need(r.rc == 1, "exit %d" % r.rc)
        if extra_files:
            need(any(x.startswith("  rejected:") for x in r.lines),
                 "no rejected lines, the case did not run as built: %r" % r.lines[:4])
        tests = [x for x in r.lines if x.startswith("TESTS:")]
        need(len(tests) == 1 and "failed 35" in tests[0], "TESTS lines %r" % tests)
        bl = fail_blocks(r)
        fl = r.fails()
        need(len(bl) == len(fl) and fl, "FAIL lines %d, blocks %d (owner: failure blocks are never "
             "crowded out by other lines)" % (len(fl), len(bl)))
        for i, b in enumerate(bl):
            shape(b, "failure %d" % i)
        printed = sum(len(b) + 1 for b in bl)
        need(printed <= 120, "%d FAIL/row lines printed, cap is 120" % printed)
        names = ["Probe > works"] + ["Probe > %s" % n for n in FAKE_NAMES[:34]]
        for i, line in enumerate(fl):
            need(line.startswith("  FAIL %s: " % names[i]),
                 "failure %d is %r, wanted %r (order)" % (i, line[:60], names[i]))
        if strict:
            need(len(fl) == 30, "%d FAIL lines, wanted 30 (30 x 4 = 120)" % len(fl))
            need(printed == 120, "printed %d lines" % printed)
        # the last block is complete and is a genuine one
        if bl:
            last = shape(bl[-1], "last")
            need(len(fl) < 2 or last[0] != [] and "Probe.kt:" in "".join(last[0]),
                 "last block frames %r" % (last,))

    case("rows: case 6 cap (%s): 35 failures print complete blocks in order" % label,
         lambda: check(strict))
    return rep


cap_case("plain", {}, True)
rej = {TD + "elsewhere/r%03d.kt" % i: "//\n" for i in range(200)}
_cap2 = cap_case("with 200 rejected files", rej, False)


def cap_rejected():
    r = _cap2()
    need(any(x.startswith("  rejected:") for x in r.lines), "no rejected lines: %r" % r.lines[:5])
    tests = [x for x in r.lines if x.startswith("TESTS:")]
    need(len(tests) == 1, "TESTS lines %r" % tests)


case("rows: case 6 cap: 160-line total cap keeps TESTS and whole blocks", cap_rejected)

# more than 30 failures with a varying number of lines before TESTS: every printed block is
# complete, the first failure is printed, TESTS is there once, order holds (checked in cap_case)
for _n in (40, 41, 42, 43, 44, 100):
    cap_case("%d rejected files" % _n,
             {TD + "elsewhere/q%03d.kt" % i: "//\n" for i in range(_n)}, False)

# ---- message attribute "<type>: text", trace starts with the text after the prefix
# (owner-approved description of real failures such as org.junit.internal.ArrayComparisonFailure).
# The expected rows follow the owner's wish "no fake cause text from the message" [PROPOSED reading].
ACF = "org.junit.internal.ArrayComparisonFailure: "


def no_prefix(name, text, rest, **kw):
    return spec(name, msg=ACF + text, body=text + "".join("\n" + x for x in rest), **kw)


FK = "top\n" + cause("fakeone", "com.example.fx.Forged") + "\n" + vis(77, "fake") + "\n" + hid(88)
rows_group("message with type prefix, trace without it", [
    no_prefix("cause-, visible- and hidden-frame-shaped continuation (LF)", FK,
              [vis(5), hid(9), cause("realcause")], twin=False,
              at=["Probe.kt:5"], causes=["realcause"], omitted=1, no=["fakeone", "Probe.kt:77"]),
    no_prefix("same with CRLF line ends", FK.replace("\n", "\r\n"),
              [vis(5), hid(9), cause("realcause")], twin=False,
              at=["Probe.kt:5"], causes=["realcause"], omitted=1, no=["fakeone", "Probe.kt:77"]),
    no_prefix("five cause-shaped lines do not displace three genuine causes",
              "top\n" + "\n".join(
                  cause("fake" + "abcde"[i], "com.example.fx.Fk" + "abcde"[i]) for i in range(5)),
              [vis(5), cause("realone", "com.example.fx.A"), cause("realtwo", "com.example.fx.B"),
               cause("realthree", "com.example.fx.C")], twin=False,
              at=["Probe.kt:5"], causes=["realone", "realtwo", "realthree"], omitted=0,
              no=["fake"]),
])

# ---- nested copy of the top message (reviewer decision, not the owner's words): the continuation
# of a verbatim copy after "Caused by: " or "Caused by: <type>: " gives no frame, cause or omitted
# count; the Caused by line itself stays one cause. Copy forms: attribute as is, or without its
# leading "<type>: ".
LINES = "\n"
INNER = "com.example.fx.Inner: "
SHAPED = (cause("fakeone", "com.example.fx.Forged") + "\n" + vis(77, "fake") + "\n" + hid(88))
M_PLAIN = TOP + "top\n" + SHAPED
M_WRAP = INNER + "wrapped\n" + SHAPED
ND = dict(at=["Probe.kt:5"], omitted=1, no=["fakeone"], no_at=["Probe.kt:77"], twin=False)


def nested(name, msg, first, nested_line, causes, **kw):
    """trace = first copy of the message, a genuine frame, the nested cause, a genuine hidden frame"""
    return spec(name, msg=msg, body=first + "\n" + vis(5) + "\n" + nested_line + "\n" + hid(9),
                causes=causes, **dict(ND, **kw))


rows_group("nested copy of the top message", [
    nested("nested cause repeats the message as is", M_PLAIN, M_PLAIN, "Caused by: " + M_PLAIN,
           ["top"]),
    nested("nested cause with a type, then the message as is", M_PLAIN, M_PLAIN,
           "Caused by: com.example.fx.W: " + M_PLAIN, ["top"]),
    nested("wrapper exception: message is the cause's type: message", M_WRAP, M_WRAP,
           "Caused by: " + M_WRAP, ["wrapped"]),
    nested("wrapper: nested cause type, then the message without its type", M_WRAP, M_WRAP,
           "Caused by: " + INNER + M_WRAP[len(INNER):], ["wrapped"]),
    nested("attribute with a type prefix, trace and nested copy without it",
           ACF + "top\n" + SHAPED, "top\n" + SHAPED, "Caused by: com.example.fx.W: top\n" + SHAPED,
           ["top"]),
    nested("same with CRLF line ends", M_PLAIN.replace("\n", "\r\n"),
           M_PLAIN.replace("\n", "\r\n"), "Caused by: " + M_PLAIN.replace("\n", "\r\n"),
           ["top"]),
    nested("same with CR line ends", M_PLAIN.replace("\n", "\r"), M_PLAIN.replace("\n", "\r"),
           "Caused by: " + M_PLAIN.replace("\n", "\r"), ["top"]),
    # not a verbatim copy: handled as before, the continuation lines count
    spec("nested text that is not a verbatim copy: its lines count",
         msg=M_PLAIN, twin=False,
         body=M_PLAIN + "\n" + vis(5) + "\n" + "Caused by: " + M_PLAIN.replace("top", "topX", 1)
         + "\n" + hid(9),
         at=["Probe.kt:5", "Probe.kt:77"], n_causes=2, omitted=2),
])

# ---- item 13 / 7: cause-shaped text in the top message does not displace genuine causes
FAKE_CAUSES = [cause("fake" + "abcde"[i], "com.example.fx.Fk" + "abcde"[i]) for i in range(5)]
REAL3 = [vis(5), cause("realone", "com.example.fx.A"), cause("realtwo", "com.example.fx.B"),
         cause("realthree", "com.example.fx.C")]
E13 = dict(at=["Probe.kt:5"], causes=["realone", "realtwo", "realthree"], omitted=0, no=["fake"])
rows_group("amendment 13 cause-shaped top message", [
    spec("five cause-shaped lines (LF)", TOP + "top\n" + "\n".join(FAKE_CAUSES), REAL3, **E13),
    spec("five cause-shaped lines (CRLF)", TOP + "top\r\n" + "\r\n".join(FAKE_CAUSES), REAL3,
         **E13),
    spec("five cause-shaped lines (CR)", TOP + "top\r" + "\r".join(FAKE_CAUSES), REAL3, **E13),
    spec("five cause-shaped lines (one line, U+2028)", TOP + "top\u2028" + "\u2028".join(FAKE_CAUSES),
         REAL3, **E13),
    spec("five cause-shaped lines, message CRLF but trace LF", TOP + "top\r\n"
         + "\r\n".join(FAKE_CAUSES), twin=False,
         body=TOP + "top\n" + "\n".join(FAKE_CAUSES) + "\n" + "\n".join(REAL3), **E13),
    spec("no genuine cause: all slots stay empty", TOP + "top\n" + "\n".join(FAKE_CAUSES),
         [vis(5)], at=["Probe.kt:5"], causes=[], omitted=0, no=["fake"]),
])

# ============================================================================
# surviving mutants (must PASS on 9543e08: no dependence on the new rows)
# ============================================================================
DOLLAR_KT = ('package com.example.agent\n'
             'class ZqDollarOuter { val s = "$" }\n'
             '// lone $ and ZqDollarInner here\n')
name_batch("mutant: readable source with a lone $", [
    cshown("control: a word of the source is a class", "ZqDollarOuter"),
    chidden("class part 'Outer$' (empty last piece)", "ZqDollarOuter$"),
    chidden("class part '$' alone", "$"),
    chidden("class part '$$'", "$$"),
    chidden("class part '$Outer' (empty first piece)", "$ZqDollarOuter"),
    chidden("class part 'Outer$$Inner' (empty middle piece)", "ZqDollarOuter$$ZqDollarInner"),
    shown("control: test part word", "ZqDollarInner"),
    hidden("test part '$' alone (empty head is not a name)", "$"),
    hidden("test part 'Outer$'", "ZqDollarOuter$"),
    ("test part '[3]' has an empty head, suffix shown", PKG + "Probe", "[3]", "Probe",
     W_ + "[3]"),
    ("test part '$[3]' head withheld, suffix shown", PKG + "Probe", "$[3]", "Probe",
     W_ + "[3]"),
], files={AG + "Dollar.kt": DOLLAR_KT}, witness=["ZqDollarOuter", "ZqDollarInner"])

# non-public dotted type followed by a separator character instead of a space
SEPS = [("tab", "\t"), ("carriage return", "\r"), ("U+2028", "\u2028"), ("U+0085", "\x85"),
        ("space", " ")]
TYPES = ["com.example.fx.hiddenStep03", "com.example.fx.ZqNotPublicType",
         "com.example.fx.VaultFacade.hiddenStep04"]
FRAME5 = "\n" + vis(5)


def fail_chunks(rep):
    out, cur = [], None
    for line in rep.lines:
        if line.startswith("  FAIL "):
            cur = [line]
            out.append(cur)
        elif cur is not None and line.startswith("      "):
            cur.append(line)
        else:
            cur = None
    return out


def sep_group(size, typ):
    short = typ.split(".", 3)[-1]
    real_c = [tc(msg="%s:%stext" % (typ, c), body="%s:%stext%s" % (typ, c, FRAME5))
              for _n, c in SEPS]
    harm_c = [tc(msg="%s: text" % typ, body="%s: text%s" % (typ, FRAME5)) for _n, c in SEPS]
    real_r = run_of(cases=real_c, size=size)
    harm_r = run_of(cases=harm_c, size=size)

    def one(i):
        r, h = real_r(), harm_r()
        happened(r, len(SEPS))
        happened(h, len(SEPS))
        need("Probe.kt:5" in r.out, "genuine visible frame not printed: %r" % r.lines[:12])
        a, b = fail_chunks(r)[i], fail_chunks(h)[i]
        need(a[0] == b[0], "FAIL line %r differs from the space form %r" % (a[0], b[0]))
        token = typ.split(".")[-1]
        if token.startswith("hiddenStep"):
            need(token in r.raw_results(), "token not in the unfiltered XML")
            need(token not in r.out, "denied name printed: %r"
                 % [x for x in r.lines if token in x][:3])

    def whole():
        r, h = real_r(), harm_r()
        happened(r, len(SEPS))
        x, y = r.norm().split("\n"), h.norm().split("\n")
        need(len(r.out.splitlines()) == len(h.out.splitlines()), "splitlines differ")
        clean_lines(r)
        diff = [(p, q) for p, q in zip(x, y) if p != q]
        need(len(x) == len(y) and not diff,
             "report differs from the space form (real, harmless): %r" % ((diff[:3] or (x, y)),))

    for i, (cname, _c) in enumerate(SEPS):
        case("mutant: %s fixture, type %s: separator %s is treated as a space (FAIL line)"
             % (size, short, cname), lambda i=i: one(i))
    case("mutant: %s fixture, type %s: whole report equals the space form" % (size, short),
         whole)


for size in ("large", "small"):
    for typ in TYPES:
        sep_group(size, typ)

print("TOTAL passed %d / %d" % (PASSED, TOTAL))
sys.exit(0 if PASSED == TOTAL else 1)

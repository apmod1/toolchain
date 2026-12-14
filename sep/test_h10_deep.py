#!/usr/bin/env python3
"""Specification-only tests for H10 (names and report lines in the ck-test report).

Written from SHEET.md, SPEC.md (revision 2) and AMENDMENTS.md. Standard library only.
Programs are located only through SEP_UNDER_TEST and SEP_BASELINE.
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
        print("FAIL %s -- %s" % (safe(label), reason[:600]), flush=True)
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


def indentation_ok(rep):
    for line in rep.out.splitlines():
        s = line.lstrip()
        if s.startswith("FAIL "):
            need(line.startswith("  FAIL "), "FAIL indentation: %r" % line)
        elif s.startswith(("at: ", "causes: ", "omitted frames: ")):
            need(re.match(r" {6}\S", line), "row indentation: %r" % line)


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


MAX_FAILURES = 30   # at most 30 failures fit under the 120-line cap (AMENDMENTS_R3, costs)


def name_batch(title, probes, rejected_ok=False, witness=(), present=(), **kw):
    """witness: words written in this batch's own sources. They must be shown in the same run,
    or no case of the batch passes, so an absence check cannot pass on a missing source.
    present: workspace paths that must exist for the absence checks to mean anything
    (files the agent writes through files= are added automatically)."""
    absence = any(WITHHELD in p[3] + p[4] for p in probes)
    sourced = bool(kw.get("files") or kw.get("modify"))
    unguarded = absence and sourced and not witness
    witnesses = [shown("control: source witness %s" % w[:40], w) for w in witness]
    fixed = [("control: Probe > works", PKG + "Probe", "works", "Probe", "works")] + witnesses
    room = MAX_FAILURES - len(fixed)          # the 120-line cap holds 30 failures (4 rows each)
    chunks = [probes[k:k + room] for k in range(0, len(probes), room)] or [[]]
    needed = list(present) + list(kw.get("files") or {})
    runs = []
    for chunk in chunks:
        all_probes = fixed + chunk
        cases = [tc(cls=p[1], name=p[2], msg="mark %03d" % i) for i, p in enumerate(all_probes)]
        runs.append((all_probes, cases, run_of(cases=cases, present=needed, **kw)))

    def line_for(r, i):
        found = [x for x in r.fails() if x.endswith(": mark %03d" % i)]
        return found[0] if len(found) == 1 else r.fails()[i]

    def check(c, i):
        all_probes, cases, rep = runs[c]
        need(not unguarded, "test bug: batch has absence checks and no source witness")
        r = rep()
        happened(r, len(cases))
        if not rejected_ok:
            no_rejections(r)
        for j in list(range(len(fixed))) + [i]:
            p = all_probes[j]
            want = "  FAIL %s > %s: " % (p[3], p[4])
            got = line_for(r, j)
            need(got.startswith(want), "wanted prefix %r, got %r%s" % (
                want, got[:260],
                (" ; header: %r" % r.lines[:8]) if rejected_ok else ""))

    for c, (all_probes, _cases, _rep) in enumerate(runs):
        for i, p in enumerate(all_probes):
            if c > 0 and i < len(fixed):
                continue            # the controls are checked in every run, reported once
            if p[0].startswith("control: "):
                label = "control: %s: %s" % (title, p[0][len("control: "):])
            else:
                label = "%s: %s" % (title, p[0])
            case(label, lambda c=c, i=i: check(c, i))
    first = runs[0][2]
    first.all_runs = [(rep, len(cases)) for _p, cases, rep in runs]
    return first


# ---- Terms (a): words ------------------------------------------------------
WORDS_KT = """package com.example.agent
// ZqLineComment
/* first
   ZqBlockComment
*/
/** ZqKdocWord */
val s1 = "ZqInString"
val s2 = \"\"\"
  ZqInRawString
\"\"\"
val s3 = "value $ZqTemplate end"
val ZfooBarBaz = 1
// 7Qzorb
// 123_ZqAfterDigits
// 9Zdig$Ztail
// Zqcafé
// éZqAccentLead
// _ZqUnderLead __ __ZqDunder__
// ZqCaseName
// ZqLeft.ZqRight ZqDashA-ZqDashB
// Zab$Zcd
// ZqOuter ZqInner ZqDeep
// ZqTrail$ end
// x<ZqAngle>(ZqParen)[ZqBracketWord]
"""

name_batch("S4/S6 words", [
    shown("word only in a line comment", "ZqLineComment"),
    shown("word only in a block comment", "ZqBlockComment"),
    shown("word only in KDoc", "ZqKdocWord"),
    shown("word only in a string", "ZqInString"),
    shown("word only in a raw string", "ZqInRawString"),
    shown("template $name gives the name", "ZqTemplate"),
    chidden("template $name does not allow the class part '$name'", "$ZqTemplate"),
    shown("whole word ZfooBarBaz", "ZfooBarBaz"),
    hidden("prefix of a word", "ZfooBar"),
    hidden("tail of a word", "BarBaz"),
    chidden("prefix of a word as class", "ZfooBar"),
    hidden("amendment 4: digit-led word, letters part", "Qzorb"),
    hidden("amendment 4: digit-led word, whole", "7Qzorb"),
    chidden("amendment 4: digit-led word, letters part as class", "Qzorb"),
    hidden("amendment 4: digits then underscore", "_ZqAfterDigits"),
    hidden("amendment 4: digits then underscore, tail", "ZqAfterDigits"),
    hidden("amendment 4: digit-led word with $", "Zdig$Ztail"),
    hidden("amendment 4: digit-led word, part after $", "Ztail"),
    shown("match stops before a non-ASCII letter", "Zqcaf"),
    hidden("non-ASCII letters are not part of a word", "Zqcafé"),
    shown("match starts after a non-ASCII letter", "ZqAccentLead"),
    shown("leading underscore", "_ZqUnderLead"),
    hidden("leading underscore is not dropped", "ZqUnderLead"),
    shown("double underscores", "__ZqDunder__"),
    shown("exact case", "ZqCaseName"),
    hidden("lower-cased name", "zqcasename"),
    hidden("upper-cased name", "ZQCASENAME"),
    shown("left of a dot", "ZqLeft"),
    shown("right of a dot", "ZqRight"),
    hidden("dotted pair is not one name", "ZqLeft.ZqRight"),
    hidden("hyphenated pair is not one name", "ZqDashA-ZqDashB"),
    shown("word inside brackets and parentheses", "ZqParen"),
    shown("word with $ is one name (test part)", "Zab$Zcd"),
    cshown("word with $ is allowed whole as class part", "Zab$Zcd"),
    hidden("piece before $ is not a word", "Zab"),
    hidden("piece after $ is not a word", "Zcd"),
    chidden("class made of pieces that are not words", "Zcd$Zab"),
    cshown("nested class, both pieces allowed", "ZqOuter$ZqInner"),
    cshown("nested class, three pieces", "ZqOuter$ZqInner$ZqDeep"),
    cshown("nested class, pieces in any order", "ZqInner$ZqOuter"),
    hidden("test part gets no $ splitting", "ZqOuter$ZqInner"),
    chidden("empty piece: leading $", "$ZqInner"),
    chidden("empty piece: trailing $", "ZqOuter$"),
    chidden("empty piece: double $", "ZqOuter$$ZqInner"),
    chidden("class '$' alone", "$"),
    chidden("one unknown piece", "ZqOuter$ZqNeverTyped"),
    chidden("one unknown piece first", "ZqNeverTyped$ZqInner"),
    cshown("word ending in $ is allowed whole", "ZqTrail$"),
    shown("word ending in $ as test part", "ZqTrail$"),
    hidden("trailing $ is not dropped", "ZqTrail"),
], files={AG + "Words.kt": WORDS_KT}, witness=["ZqLineComment"])

# ---- Terms (b): backticks --------------------------------------------------
TICKS_KT = """package com.example.agent
fun `Zret null when empty`() {}
fun `Zlong name here`() {}
// ` Zsp pad `
// stray ` backtick Zstray one
// Zafter `Zpair after stray` end
// open `Zacross
// lines` Zclose
// `` ZqAfterEmpty
// `Zarrow > b: c`
class `Zweird class`
// `Zdollar $x name`
// `Zfirst of two` mid `Zsecond of two`
val s = "say `Zin string tick`"
// `Zbracket [x] name`
// `Zver 1.2 ok`
// `Zcafé tick`
// `Zparen name()`
`Zline start tick` x
"""
LAST_KT = "// `Zlast line no newline`"
CRLF_KT = b"// `Zcrlf name`\r\n// ZqCrlfWord\r\n// `Zcrlf second`\r\n"
CRONLY_KT = b"// stray `\r// Zx `Zcr only name`\r"
BOM_KT = b"\xef\xbb\xbf// ZqAfterBom `Zbom tick`\n"

name_batch("Terms backticks", [
    shown("backtick name with spaces", "Zret null when empty"),
    cshown("backtick class name", "Zweird class"),
    hidden("part of a backtick text", "Zlong name"),
    shown("single word inside backtick text still counts by (a)", "Zlong"),
    shown("surrounding spaces are kept", " Zsp pad "),
    hidden("surrounding spaces are not stripped", "Zsp pad"),
    shown("stray backtick does not shift the next line", "Zpair after stray"),
    hidden("text after a stray backtick", " backtick Zstray one"),
    shown("word on the stray line", "Zstray"),
    hidden("text opened on one line, closed on the next", "Zacross// lines"),
    hidden("same, joined by a space", "Zacross // lines"),
    hidden("after a closing backtick, no second one on that line", " Zclose"),
    shown("empty backticks do not break words", "ZqAfterEmpty"),
    hidden("empty name", ""),
    shown("backtick text with ' > ' and ': '", "Zarrow > b: c"),
    shown("backtick text with $", "Zdollar $x name"),
    cshown("backtick text with $ as class: allowed as a whole", "Zdollar $x name"),
    shown("first pair on a line", "Zfirst of two"),
    shown("second pair on a line", "Zsecond of two"),
    shown("backticks inside a string", "Zin string tick"),
    ("backtick text with '[': head and suffix split at '['", PKG + "Probe",
     "Zbracket [x] name", "Probe", W_ + WS_),
    cshown("class part is not split at '['", "Zbracket [x] name"),
    shown("backtick text with a dot as test part", "Zver 1.2 ok"),
    shown("backtick text with non-ASCII letter", "Zcafé tick"),
    shown("backtick text with parentheses", "Zparen name()"),
    shown("backtick at line start", "Zline start tick"),
    shown("last line without newline", "Zlast line no newline"),
    shown("CRLF file, first line", "Zcrlf name"),
    shown("CRLF file, later line", "Zcrlf second"),
    shown("CRLF file, plain word", "ZqCrlfWord"),
    shown("CR-only line ends do not join backticks", "Zcr only name"),
    shown("word after a BOM", "ZqAfterBom"),
    shown("backtick text after a BOM", "Zbom tick"),
], files={AG + "Ticks.kt": TICKS_KT, AG + "Last.kt": LAST_KT, AG + "Crlf.kt": CRLF_KT,
          AG + "CrOnly.kt": CRONLY_KT, AG + "Bom.kt": BOM_KT}, witness=["Zafter"])

# ---- Statement 6 / 7-9: shapes of the test part, fixed names ---------------
SUF_KT = "package com.example.agent\n// ZqSuf ZqOuter ZqInner\n"
suffix_probes = []
for label, suffix, ok in [
    ("index 0", "[0]", True), ("ten digits", "[0123456789]", True),
    ("eleven digits", "[01234567890]", False), ("empty brackets", "[]", False),
    ("two suffixes", "[3][4]", False), ("negative", "[-1]", False),
    ("space inside", "[ 3]", False), ("full-width digit", "[３]", False),
    ("Arabic-Indic digit", "[٣]", False), ("text after", "[3]x", False),
    ("space after", "[3] ", False), ("line feed after", "[3]\n", False),
    ("unclosed", "[3", False), ("bare bracket", "[", False),
    ("typed word inside", "[ZqSuf]", False),
]:
    suffix_probes.append(("suffix " + label + ", allowed head", PKG + "Probe", "ZqSuf" + suffix,
                          "Probe", "ZqSuf" + (suffix if ok else WS_)))
    if label in ("index 0", "eleven digits", "two suffixes", "line feed after"):
        suffix_probes.append(("suffix " + label + ", unknown head", PKG + "Probe",
                              "ZqNeverTyped" + suffix, "Probe", W_ + (suffix if ok else WS_)))

name_batch("S6 shapes", suffix_probes + [
    ("'[1]' only: empty head", PKG + "Probe", "[1]", "Probe", W_ + "[1]"),
    ("'[' only", PKG + "Probe", "[", "Probe", W_ + WS_),
    hidden("empty name", ""),
    hidden("closing bracket without opening", "ZqSuf]"),
    hidden("trailing space", "works "),
    hidden("leading space", " works"),
    hidden("trailing parentheses", "works()"),
    hidden("trailing line feed (end-anchor slip)", "works\n"),
    hidden("trailing carriage return", "works\r"),
    hidden("trailing tab", "works\t"),
    hidden("different case of the control name", "Works"),
    chidden("class with trailing line feed", "Probe\n"),
    chidden("class with trailing space", "Probe "),
    chidden("class with trailing parentheses", "Probe()"),
    ("classname without a dot", "ZqSuf", "works", "ZqSuf", "works"),
    ("classname without a dot, unknown", "ZqNeverTyped", "works", W_, "works"),
    ("classname ending in a dot: empty class part", PKG, "works", W_, "works"),
    ("empty classname", "", "works", W_, "works"),
    ("only the text after the last dot is judged", "ZqNeverPkg.deeper.Probe", "works",
     "Probe", "works"),
    ("allowed package does not allow the class", "Probe.ZqNeverTyped", "works", W_, "works"),
    ("class part with '[1]' gets no suffix rule", PKG + "ZqSuf[1]", "works", W_, "works"),
    shown("fixed name initializationError", "initializationError"),
    shown("fixed name classMethod", "classMethod"),
    cshown("fixed name initializationError as class", "initializationError"),
    cshown("fixed name classMethod as class", "classMethod"),
    ("fixed name with an index", PKG + "Probe", "initializationError[0]", "Probe",
     "initializationError[0]"),
    cshown("fixed name as a nested piece", "ZqOuter$classMethod"),
    hidden("fixed name in another case", "InitializationError"),
    hidden("fixed name in lower case", "classmethod"),
    hidden("fixed name plus text", "classMethod2"),
], files={AG + "Suf.kt": SUF_KT}, witness=["ZqSuf"])

# ---- length boundaries -----------------------------------------------------
L200 = "Zlen" + "a" * 196
L201 = "Zlen" + "b" * 197
P99 = "Zpc" + "c" * 96
P100 = "Zpd" + "d" * 97
Q100 = "Zpe" + "e" * 97
T200 = "Ztk " + "f" * 196
T201 = "Ztk " + "g" * 197
U200 = "é" * 200
U201 = "è" * 201
LEN_KT = ("package com.example.agent\n" + W(L200, L201, P99, P100, Q100)
          + W("`%s`" % T200, "`%s`" % T201, "`%s`" % U200, "`%s`" % U201))
name_batch("S4/S6 length", (
    both("200-character word", L200, True)
    + both("201-character word", L201, False)
    + both("200-character backtick text", T200, True)
    + both("201-character backtick text", T201, False)
    + both("200 characters, more than 200 bytes", U200, True)
    + both("201 non-ASCII characters", U201, False)
    + [cshown("nested class of exactly 200", P99 + "$" + P100),
       chidden("nested class of 201, each piece allowed", Q100 + "$" + P100),
       ("200-character head keeps its index", PKG + "Probe", L200 + "[7]", "Probe",
        L200 + "[7]"),
       ("201-character head, index judged separately", PKG + "Probe", L201 + "[7]", "Probe",
        W_ + "[7]")]
), files={AG + "Len.kt": LEN_KT}, witness=[P99])

# ---- amendment 3: control characters in names ------------------------------
CTL_SAMPLES = [("tab", "\t"), ("U+007F", "\x7f"), ("U+0085", "\x85"), ("U+009F", "\x9f"),
               ("U+2028", " "), ("U+2029", " ")]
ctl_src = "package com.example.agent\n// ZqOuter ZqInner\n"
ctl_probes = []
for i, (label, ch) in enumerate(CTL_SAMPLES):
    text = "Zctl%d%sname" % (i, ch)
    ctl_src += "// `%s`\n" % text
    ctl_probes += both("amendment 3: backtick text containing " + label, text, False)
flat_src = "// `Zflat name`\n"
for label, ch in [("tab", "\t"), ("line feed", "\n"), ("carriage return", "\r"),
                  ("U+0085", "\x85"), ("U+2028", " "), ("U+0080", "\x80")]:
    ctl_probes += both("not flattened to an allowed name before judging: " + label,
                       "Zflat%sname" % ch, False)
ctl_probes += [chidden("nested class piece followed by a line feed", "ZqOuter$ZqInner\n"),
               shown("control: the flat form is allowed", "Zflat name")]
ctl_run = name_batch("S6/S14 control characters in names", ctl_probes,
                     files={AG + "Ctl.kt": ctl_src + flat_src}, witness=["ZqOuter"])


def ctl_clean():
    for rep, n in ctl_run.all_runs:
        r = rep()
        happened(r, n)  # Probe control, source witness and up to 28 probes per run
        need(any(x.startswith("  FAIL Probe > ZqOuter: ") for x in r.fails()),
             "source witness not shown: %r" % r.fails()[:3])
        clean_lines(r)
        indentation_ok(r)


case("S14 control characters in names reach no report line", ctl_clean)

# ---- which files count -----------------------------------------------------
LISTED_ALL = LISTED_GOOD + LISTED_BAD
EDITED = {TD + "listed/Pre.kt": W("ZqListedPre", "ZqAddedByAgent")}
scope_probes = [
    shown("listed .KT", "ZqExtUpperKT"),
    shown("listed .Kt", "ZqExtMixedKt"),
    shown("listed .Kts", "ZqExtMixedKts"),
    shown("listed .kts", "ZqExtPlainKts"),
    shown("listed .JAVA", "ZqExtUpperJava"),
    shown("listed .java", "ZqExtLowJava"),
    shown("listed .kt under resources", "ZqResourceKt"),
    shown("listed .kt under src/test/kotlin", "ZqKotlinDir"),
    shown("listed file as edited in the workspace", "ZqAddedByAgent"),
    hidden("word the agent removed from a listed file", "ZqWillBeRemoved"),
    hidden("listed resources .txt", "ZqResTxt"),
    hidden("backtick text in a .txt", "Zres tick name"),
    hidden("listed resources .json", "ZqResJson"),
    hidden("listed .md", "ZqExtMd"),
    hidden("listed .kt.bak", "ZqExtBak"),
    hidden("listed .ktx", "ZqExtKtx"),
    hidden("listed name ending 'kt' without a dot", "ZqExtNoDot"),
    hidden("listed .kt.txt", "ZqExtKtTxt"),
    hidden("listed .gradle", "ZqExtGradle"),
    hidden("unlisted file whose path extends a listed path", "ZqPrefixSibling"),
    hidden("hidden test method", "ZqHiddenTest"),
    chidden("hidden test class", "ZqHiddenClass"),
    hidden("hidden backtick name", "Zhidden tick name"),
    chidden("nested: listed outer, hidden inner", "ZqListedPre$ZqHiddenInner"),
    hidden("folder whose name starts with 'agent'", "ZqAgentPrefixDir"),
    hidden("file whose name starts with 'agent'", "ZqAgentPrefixFile"),
    hidden("production source", "ZqMainOnly"),
    chidden("production class name", "VaultFacade"),
    hidden("production function never typed", "publicOp00"),
    hidden("private function never typed", "hiddenStep01"),
    hidden("root build.gradle.kts", "ZqRootGradle"),
    hidden("settings.gradle.kts", "ZqSettingsGradle"),
    hidden("app/build.gradle.kts", "ZqAppGradle"),
]
for command in ("test", "test-all"):
    scope_run = name_batch("Terms/S12 files that count (%s)" % command, scope_probes,
                           cmd=command, modify=LISTED_ALL, files=EDITED,
                           witness=["ZqExtLowJava", "ZqAddedByAgent"],
                           present=[p for p in REPO_FILES if p.startswith("app/src/test/")])

    def proof(r=scope_run):
        raw = r().raw_results()
        need("ZqHiddenTest" in raw and "ZqHiddenClass" in raw,
             "hidden names not found in the unfiltered XML of the run folder")

    case("control: S12 the hidden names were in the results (%s)" % command, proof)

agent_ext = {
    AG + "A1.KT": W("ZqAgUpperKT"),
    AG + "A2.Kts": W("ZqAgMixedKts"),
    AG + "A3.JAVA": W("ZqAgUpperJava"),
    AG + "A4.java": W("ZqAgLowJava"),
    AG + "A5.kts": W("ZqAgLowKts"),
    AG + "deeper/er/A6.kt": W("ZqAgNested"),
}
name_batch("Terms agent folder, source extensions", [
    shown("agent .KT", "ZqAgUpperKT"),
    shown("agent .Kts", "ZqAgMixedKts"),
    shown("agent .JAVA", "ZqAgUpperJava"),
    shown("agent .java", "ZqAgLowJava"),
    shown("agent .kts", "ZqAgLowKts"),
    shown("agent sub-folder", "ZqAgNested"),
], files=agent_ext, rejected_ok=True)

agent_non = {
    AG + "n1.txt": "ZqAgTxt\n",
    AG + "n2.md": "ZqAgMd\n",
    AG + "n3.kt.bak": "ZqAgBak\n",
    AG + "n4.ktx": "ZqAgKtx\n",
    AG + "n5kt": "ZqAgNoDot\n",
    AG + "n6.xml": "<ZqAgXml/>\n",
    AG + "Content.kt": W("ZqAgContent"),
    AG + "ZqOnlyAFileName.kt": "package com.example.agent\n",
    AG + "Zdir.kt/inside.txt": "ZqAgDirInside\n",
}
name_batch("Terms agent folder, not source", [
    shown("control: a source file in the same folder", "ZqAgContent"),
    hidden("agent .txt", "ZqAgTxt"),
    hidden("agent .md", "ZqAgMd"),
    hidden("agent .kt.bak", "ZqAgBak"),
    hidden("agent .ktx", "ZqAgKtx"),
    hidden("agent name ending 'kt' without a dot", "ZqAgNoDot"),
    hidden("agent .xml", "ZqAgXml"),
    hidden("a file name is not file text", "ZqOnlyAFileName"),
    chidden("a file name is not file text (class)", "ZqOnlyAFileName"),
    hidden("file inside a folder named like a source", "ZqAgDirInside"),
], files=agent_non, rejected_ok=True, witness=["ZqAgContent"])

name_batch("Terms source with a non-UTF-8 byte does not break the run", [
    shown("control: word in another file", "ZqBesideLatin"),
], files={AG + "Latin.kt": b"// caf\xe9 here\n", AG + "Beside.kt": W("ZqBesideLatin")},
    rejected_ok=True)

name_batch("Terms deny path, listed file", [
    shown("control: listed file outside the deny path", "ZqListedPre"),
    hidden("listed file under a deny path", "ZqDeniedListed"),
], modify=[TD + "listed/Pre.kt", TD + "denyzone/Denied.kt"],
    deny=["app/src/test/java/com/example/denyzone"], rejected_ok=True,
    witness=["ZqListedPre"], present=[TD + "listed/Pre.kt", TD + "denyzone/Denied.kt"])

name_batch("Terms deny path inside the agent folder", [
    shown("control: agent file outside the deny path", "ZqAllowedBeside"),
    hidden("agent file under a deny path", "ZqDeniedAgent"),
], files={AG + "denied/D.kt": W("ZqDeniedAgent"), AG + "Beside.kt": W("ZqAllowedBeside")},
    deny=["app/src/test/java/com/example/agent/denied"], rejected_ok=True,
    witness=["ZqAllowedBeside"])

# ---- statements 10 and 11 --------------------------------------------------
TYPED_KT = "package com.example.agent\n// hiddenStep05 publicOp03 VaultFacade\n"
for size in ("large", "small"):
    name_batch("S10/S11 %s fixture" % size, [
        shown("typed private name is shown", "hiddenStep05"),
        shown("typed public name is shown", "publicOp03"),
        cshown("typed production class is shown", "VaultFacade"),
        hidden("untyped private name", "hiddenStep06"),
        hidden("untyped public name", "publicOp04"),
    ], size=size, files={AG + "Typed.kt": TYPED_KT}, witness=["publicOp03"])

lists_large = run_of(cases=[tc(msg="call hiddenStep07 now")], size="large")
lists_small = run_of(cases=[tc(msg="call hiddenStep07 now")], size="small")


def lists_control():
    big, little = lists_large(), lists_small()
    happened(big, 1)
    happened(little, 1)
    need("redaction lists unavailable" not in big.out, "large fixture has no lists: %r"
         % big.lines)
    need("hiddenStep07" not in big.out, "denied name shown with lists: %r" % big.lines)
    need(INTERNAL in big.out or "message withheld" in big.out, "no placeholder: %r" % big.lines)
    need("redaction lists unavailable" in little.out,
         "small fixture unexpectedly has lists: %r" % little.lines)


case("control: S10 the two fixtures differ in redaction-list availability", lists_control)


# ----------------------------------------------------------------------------
# statements 14 and 15: space-twin comparisons
# ----------------------------------------------------------------------------
def twin_cases(title, dirty_cases, clean_cases, positive=None, extra=None, **kw):
    if len(dirty_cases) > MAX_FAILURES:
        # at most 30 failures fit under the 120-line cap: one run per part
        for k in range(0, len(dirty_cases), MAX_FAILURES):
            twin_cases("%s [part %d]" % (title, k // MAX_FAILURES + 1),
                       dirty_cases[k:k + MAX_FAILURES], clean_cases[k:k + MAX_FAILURES],
                       positive=positive, extra=extra, **kw)
        return None
    n = len([c for c in clean_cases if c["kind"] != "skipped"])
    skipped = len(clean_cases) - n
    dirty = run_of(cases=dirty_cases, **kw)
    clean = run_of(cases=clean_cases, **kw)

    def control():
        r = clean()
        happened(r, n, skipped)
        if positive:
            for text in positive:
                need(text in r.out, "harmless run lacks %r: %r" % (text, r.lines[:8]))

    def characters():
        control()
        happened(dirty(), n, skipped)
        clean_lines(dirty())

    def counts():
        control()
        d, c = dirty(), clean()
        happened(d, n, skipped)
        need(len(d.out.splitlines()) == len(c.out.splitlines()),
             "splitlines %d vs %d" % (len(d.out.splitlines()), len(c.out.splitlines())))
        need(len(d.lines) == len(c.lines), "LF lines %d vs %d" % (len(d.lines), len(c.lines)))
        indentation_ok(d)

    def equal():
        control()
        a, b = dirty().norm().split("\n"), clean().norm().split("\n")
        for i, (x, y) in enumerate(zip(a, b)):
            need(x == y, "line %d differs: %r vs harmless %r" % (i, x[:220], y[:220]))
        need(len(a) == len(b), "line count %d vs %d" % (len(a), len(b)))

    case("control: %s: harmless run" % title, control)
    case("S14 %s: no control character or tab in any line" % title, characters)
    case("S15 %s: same line count and indentation" % title, counts)
    case("S14 %s: report equals the one with spaces" % title, equal)
    if extra:
        extra(title, dirty, clean)
    return dirty, clean


def msg_of(c):
    return "alpha%sbeta%s%sgamma %d" % (c, c, c, ord(c))


# attribute and body together; a body keeps its own LF and CR
twin_cases("S14 message, attribute and body, each character",
           [tc(msg=msg_of(c), body="java.lang.AssertionError: " + msg_of(c)) for c in XML_CHARS],
           [tc(msg=flat(msg_of(c)),
               body="java.lang.AssertionError: " + flat(msg_of(c), keep="\r\n"))
            for c in XML_CHARS], positive=["alpha"])
twin_cases("message attribute only",
           [tc(msg=msg_of(c), body="") for c in XML_CHARS],
           [tc(msg=flat(msg_of(c)), body="") for c in XML_CHARS], positive=["alpha"])
twin_cases("message from the body only",
           [tc(msg=None, body="java.lang.AssertionError: " + msg_of(c)) for c in XML_INLINE],
           [tc(msg=None, body="java.lang.AssertionError: " + flat(msg_of(c)))
            for c in XML_INLINE])
twin_cases("<error> element",
           [tc(msg=msg_of(c), body="x", kind="error") for c in XML_CHARS],
           [tc(msg=flat(msg_of(c)), body="x", kind="error") for c in XML_CHARS],
           positive=["alpha"])

EDGE_MESSAGES = [
    "\nleading break", "trailing break\n", "\r\n\r\n", "\t", "a\r\nb\r\nc",
    "expected:<line one\nline two> but was:<line one\r\nline 2>",
    "expected: \"a\tb\" but was: \"a\nb\"",
    "ab\t" * 200, "x" * 398 + "\r\ntail", "x" * 399 + "  tail",
]
twin_cases("message edges and the 400 cap",
           [tc(msg=m, body="") for m in EDGE_MESSAGES],
           [tc(msg=flat(m), body="") for m in EDGE_MESSAGES])

DENY_C = ["\t", "\n", "\r", "\x7f", "\x80", "\x85", " "]
deny_msgs = []
for c in DENY_C:
    deny_msgs += ["x%shiddenStep03%sy" % (c, c), "hidden%sStep03" % c,
                  "publicOp01%shiddenStep03" % c, "'a%shiddenStep03'" % c]


def absent_token(title, dirty, clean):
    def check():
        d = dirty()
        happened(d, len(deny_msgs))
        need("hiddenStep03" in d.raw_results(), "token not in the unfiltered XML")
        need(INTERNAL in clean().out or "message withheld" in clean().out,
             "no placeholder in the harmless run")
        need("hiddenStep03" not in d.out, "denied name printed: %r"
             % [x for x in d.lines if "hiddenStep03" in x][:3])

    case("S14 %s: the denied name is not printed" % title, check)


for size in ("large", "small"):
    twin_cases("message judged after replacement, %s fixture" % size,
               [tc(msg=m) for m in deny_msgs],
               [tc(msg=flat(m), body="java.lang.AssertionError: " + flat(m, keep="\r\n"))
                for m in deny_msgs],
               size=size, extra=absent_token if size == "large" else None)

# real line breaks and look-alike lines inside the message attribute
FORGE = ["TESTS: run 99, failed 0, skipped 0", "  FAIL Fake > fake: z",
         "      at Fake.kt:1", "      Caused by: com.example.fx.Forged: z",
         "BUILD SUCCESSFUL", UNREADABLE,
         "(3 stack frame(s) in files you cannot see were omitted)", "rejected: x (y)"]
FORGE_C = ["\n", "\r", "\r\n", "\x85", " ", " "]
forged = ["m%s%s" % (c, f) for c in FORGE_C for f in FORGE]
twin_cases("forged report lines in a message attribute",
           [tc(msg=m, body="") for m in forged],
           [tc(msg=flat(m), body="") for m in forged])

# mid-line characters inside a trace that precede look-alike lines
MID = ["\t", "\x7f", "\x80", "\x85", "\x9f", " ", " "]
TAILS = ["Caused by: com.example.fx.Forged: zz",
         "at com.example.agent.Probe.works(Probe.kt:77)",
         "TESTS: run 99, failed 0, skipped 0", "  FAIL Fake > fake: z"]


def trace_with(c):
    return [
        "java.lang.AssertionError: m%s%s" % (c, TAILS[0]),
        "java.lang.AssertionError: m%s%s" % (c, TAILS[1]),
        "java.lang.AssertionError: m%s%s%s%s" % (c, TAILS[2], c, TAILS[3]),
        "java.lang.AssertionError: m\n\tat com.example.agent.Probe.works(Probe.kt:5)%s%s"
        % (c, TAILS[0]),
        "java.lang.AssertionError: m\nCaused by: com.example.fx.Boom: left%s%s" % (c, TAILS[0]),
        "java.lang.AssertionError: m\nCaused by: com.example.fx.Boom: left%s%s" % (c, TAILS[1]),
    ]


for index, group in enumerate((MID[:4], MID[4:])):
    bodies = [b for c in group for b in trace_with(c)]
    bodies.append("java.lang.AssertionError: m\n"
                  "\tat com.example.agent.Probe.works(Probe.kt:5)")
    twin_cases("look-alike text after a mid-line character in a trace, group %d" % (index + 1),
               [tc(msg="m", body=b) for b in bodies],
               [tc(msg="m", body=flat(b, keep="\n")) for b in bodies],
               positive=["left", "at: Probe.kt:5"])


def cause_frame_body(c):
    return ("java.lang.AssertionError: m\n"
            "\tat com.example.agent.Probe.works(Probe.kt:5)\n"
            "Caused by: com.example.fx.Boom: left%sright%s%send\n"
            "\tat com.example.agent.Probe.wo%srks(Probe.kt:6)" % (c, c, c, c))


for index, start in enumerate((0, 18)):
    group = XML_INLINE[start:start + 18]
    twin_cases("cause and frame text, group %d" % (index + 1),
               [tc(msg="m", body=cause_frame_body(c)) for c in group],
               [tc(msg="m", body=flat(cause_frame_body(c), keep="\n")) for c in group],
               positive=["left", "at: Probe.kt:5"])

odd_frames = []
for c in MID:
    odd_frames += [
        "java.lang.AssertionError: m\n\tat com.example.agent.Probe.works(Pro%sbe.kt:7)" % c,
        "java.lang.AssertionError: m\n\tat com.example.agent.Pro%sbe.works(Probe.kt:8)" % c,
        "java.lang.AssertionError: m\nCaused by: com.example.fx.Boom: %s%s"
        % ("y" * 297, c + c + "tail"),
        "java.lang.AssertionError: m\nCaused by: com.example.fx.Boom: a%shiddenStep02%sb"
        % (c, c),
    ]


def cause_token(title, dirty, clean):
    def check():
        d = dirty()
        happened(d, len(odd_frames))
        need("hiddenStep02" in d.raw_results(), "token not in the unfiltered XML")
        need(re.search(r"^      causes: (?!-$)", clean().out, re.M), "no cause row in the harmless run")
        need("hiddenStep02" not in d.out, "denied name printed in %r"
             % [x for x in d.lines if "hiddenStep02" in x][:3])

    case("S14 %s: the denied name in a cause is not printed" % title, check)


twin_cases("odd frame positions, long and redacted causes",
           [tc(msg="m", body=b) for b in odd_frames],
           [tc(msg="m", body=flat(b, keep="\n")) for b in odd_frames], extra=cause_token)

# names carrying characters and look-alike lines; harmless forms are also not allowed
name_dirty, name_clean = [], []
for c in XML_CHARS:
    for cls, name in ((PKG + "Probe", "Zno%spe" % c), (PKG + "Zno%spe" % c, "works"),
                      (PKG + "Probe", "works[%s%s]" % (c, "TESTS: run 99"))):
        name_dirty.append(tc(cls=cls, name=name))
        name_clean.append(tc(cls=flat(cls), name=flat(name)))
for start in (0, 57):
    twin_cases("characters in class and test parts, from %d" % start,
               name_dirty[start:start + 57], name_clean[start:start + 57],
               positive=["  FAIL Probe > " + W_ + ": "])


def other_places(text_of):
    cases = [tc(), tc(name="works", msg=text_of("skip"), kind="skipped")]
    xml = suite_xml(cases, suite=text_of("suite"),
                    extra="<system-out>%s</system-out><system-err>%s</system-err>"
                    % (esc(text_of("out"), False), esc(text_of("err"), False)))
    return cases, {"TEST-com.example.agent.Probe.xml": xml}


def forge_text(tag):
    return "%s\nTESTS: run 99, failed 0, skipped 0\n  FAIL Fake > %s: z x" % (tag, tag)


for command in ("test", "test-all"):
    d_cases, d_results = other_places(forge_text)
    c_cases, c_results = other_places(lambda tag: tag)
    bad_name = dict(d_results)
    bad_name["TEST-x\nTESTS: run 99.xml"] = suite_xml([tc(name="extra")])
    # the harmless run also has one ignored file, so any note about it is in both reports
    harmless_name = dict(c_results)
    harmless_name["TEST-x y.xml"] = suite_xml([tc(name="extra")])
    d_run = run_of(cmd=command, results=bad_name)
    c_run = run_of(cmd=command, results=harmless_name)

    def check(d_run=d_run, c_run=c_run):
        c = c_run()
        happened(c, 1, 1)
        d = d_run()
        happened(d, 1, 1)
        clean_lines(d)
        indentation_ok(d)
        need(len(d.out.splitlines()) == len(c.out.splitlines()),
             "splitlines %d vs %d: %r" % (len(d.out.splitlines()), len(c.out.splitlines()),
                                          d.lines))

    case("S15 suite name, system-out, skip message, ignored file name add nothing (%s)"
         % command, check)


# ---- diagnostics in test runs ----------------------------------------------
DIAG_CHARS = [c for c in CONTROLS if c not in "\x00\n\r"] + ["\t"]
DIAG_PATH = "file://{S}/" + AG + "Probe.kt"


def diag_lines(chars):
    out = []
    for n, start in enumerate(range(0, len(chars), 8)):
        body = "".join("w%d%s" % (k, c) for k, c in enumerate(chars[start:start + 8]))
        out.append("e: %s:%d:5 mark%02d %sdone" % (DIAG_PATH, n + 1, n, body))
    return out


FORGED_DIAGS = ["e: %s:%d:7 boom%sTESTS: run 99, failed 0, skipped 0%s  FAIL Fake > f: z"
                % (DIAG_PATH, 40 + i, c, c)
                for i, c in enumerate(["\x0b", "\x0c", "\x1c", "\x85", " ", " "])]

for command in ("test", "test-all"):
    for title, lines, marks in (
            ("diagnostic characters", diag_lines(DIAG_CHARS),
             ["Probe.kt:1:5", "Probe.kt:8:5"]),
            ("forged lines in diagnostics", FORGED_DIAGS,
             ["Probe.kt:40:7", "Probe.kt:45:7"])):
        d_run = run_of(cmd=command, diags=lines)
        c_run = run_of(cmd=command, diags=[flat(x) for x in lines])

        def control(c_run=c_run, marks=marks):
            r = c_run()
            happened(r, 1)
            for m in marks:
                need(m in r.out, "diagnostic %r not reported: %r" % (m, r.lines[:10]))

        def chars(d_run=d_run, control=control):
            control()
            happened(d_run(), 1)
            clean_lines(d_run())

        def count(d_run=d_run, c_run=c_run, control=control):
            control()
            d, c = d_run(), c_run()
            happened(d, 1)
            need(len(d.out.splitlines()) == len(c.out.splitlines()) and
                 len(d.lines) == len(c.lines), "line counts differ: %r" % d.lines[:12])
            indentation_ok(d)

        def same(d_run=d_run, c_run=c_run, control=control):
            control()
            a, b = d_run().norm().split("\n"), c_run().norm().split("\n")
            diff = [(x, y) for x, y in zip(a, b) if x != y]
            need(a == b, "differs from the spaces version: %r" % (diff[:2] or (len(a), len(b)),))

        tag = "%s (%s)" % (title, command)
        case("control: %s: harmless run reports them" % tag, control)
        case("S14 %s: no control character or tab" % tag, chars)
        case("S15 %s: same line count" % tag, count)
        case("S14 %s: equals the spaces version" % tag, same)

path_dirty = run_of(diags=["e: %s:9:9 plain" % DIAG_PATH]
                    + ["e: file://{S}/" + AG + "Pr%sobe.kt:3:5 zz" % c
                       for c in ["\t", "\x0c", "\x85", " "]])


def diag_path():
    r = path_dirty()
    happened(r, 1)
    need("Probe.kt:9:9" in r.out, "control diagnostic not reported: %r" % r.lines[:10])
    clean_lines(r)
    indentation_ok(r)
    need(len(r.out.splitlines()) == len(r.lines), "extra line breaks: %r" % r.lines[:10])


case("S14 characters in a diagnostic path", diag_path)

# ---- file names ------------------------------------------------------------
NAME_CHARS = [c for c in CONTROLS if c != "\x00"] + ["\t"]
ELSEWHERE = TD + "elsewhere/"


def file_set(transform):
    files = {ELSEWHERE + "h%02d%sx.kt" % (i, transform(c)): "// nothing\n"
             for i, c in enumerate(NAME_CHARS)}
    files[ELSEWHERE + "h90%sTESTS: run 99, failed 0, skipped 0.kt" % transform("\n")] = "//\n"
    files[ELSEWHERE + "h91%s  FAIL Fake > f: z.kt" % transform(" ")] = "//\n"
    files[ELSEWHERE + "h92%sdir/inner.kt" % transform("\n")] = "//\n"
    return files


names_dirty = run_of(files=file_set(lambda c: c))
names_clean = run_of(files=file_set(lambda c: " "))


def names_control():
    r = names_clean()
    happened(r, 1)
    need(any(x.startswith("  rejected: ") and "h00 x.kt" in x for x in r.lines),
         "harmless file name not listed as rejected: %r" % r.lines[:8])


def names_chars():
    names_control()
    happened(names_dirty(), 1)
    clean_lines(names_dirty())


def names_count():
    names_control()
    d, c = names_dirty(), names_clean()
    happened(d, 1)
    need(len(d.out.splitlines()) == len(c.out.splitlines()),
         "splitlines %d vs %d" % (len(d.out.splitlines()), len(c.out.splitlines())))
    need(len(d.lines) == len(c.lines), "LF lines %d vs %d" % (len(d.lines), len(c.lines)))
    indentation_ok(d)


def names_replaced():
    names_control()
    d, c = names_dirty(), names_clean()
    wanted = ["h%02d x.kt" % i for i in range(len(NAME_CHARS))]
    missing = [w for w in wanted if w in c.out and w not in d.out]
    need(not missing, "names not shown with one space per character: %r" % missing[:8])


case("control: S14 rejected files are listed", names_control)
case("S14 file names: no control character or tab", names_chars)
case("S15 file names: same line count", names_count)
case("S14 file names: each character becomes one space", names_replaced)

odd_bytes = run_of(files={ELSEWHERE + os.fsdecode(b"bad\xff\x85.kt"): "//\n"})


def undecodable():
    r = odd_bytes()
    happened(r, 1)
    clean_lines(r)


case("S14 a file name that is not UTF-8 does not break the report", undecodable)


# ----------------------------------------------------------------------------
# amendments 1 and 2 (causes and frames)
# ----------------------------------------------------------------------------
def blocks(rep):
    out = []
    current = None
    for line in rep.lines:
        if line.startswith("  FAIL "):
            current = []
            out.append(current)
        elif current is not None and line.startswith("      "):
            current.append(line)
        else:
            current = None
    return out


HEAD = "java.lang.AssertionError: m\n"
REAL = "Caused by: com.example.fx.Boom: alphareal\n"
CAUSES = [
    ("only the valid cause", REAL, 1),
    ("indented under Suppressed", REAL + "\tSuppressed: java.lang.IllegalStateException: sup\n"
     "\t\tCaused by: com.example.fx.Boom: nottoshow", 1),
    ("one leading space", REAL + " Caused by: com.example.fx.Boom: nottoshow", 1),
    ("leading tab", REAL + "\tCaused by: com.example.fx.Boom: nottoshow", 1),
    ("class without a package", REAL + "Caused by: Boom: nottoshow", 1),
    ("no space after the colon", REAL + "Caused by: com.example.fx.Boom:nottoshow", 1),
    ("text after the class without a colon", REAL + "Caused by: com.example.fx.Boom nottoshow",
     1),
    ("continuation line is not joined", "Caused by: com.example.fx.Boom: alphareal\n"
     "nottoshow continues here", 1),
    ("control: two valid causes", REAL + "Caused by: com.example.fx.Other: betareal", 2),
    ("class then end of line is a cause", REAL + "Caused by: com.example.fx.Bare", 2),
]
cause_run = run_of(cases=[tc(msg="m", body=HEAD + b) for _l, b, _n in CAUSES])


def cause_check(i):
    r = cause_run()
    happened(r, len(CAUSES))
    block = blocks(r)[i]
    row = [x[len("      causes: "):] for x in block if x.startswith("      causes: ")]
    causes = [] if not row or row[0] == "-" else row[0].split(" | ")
    need(causes and "alphareal" in causes[0], "valid cause missing: %r" % block)
    need(len(causes) == CAUSES[i][2], "%d cause lines, wanted %d: %r"
         % (len(causes), CAUSES[i][2], block))
    need(not any("nottoshow" in x for x in block), "ignored text printed: %r" % block)


for i, (label, _b, _n) in enumerate(CAUSES):
    case("amendment 1: %s" % label, lambda i=i: cause_check(i))


def frame_total(rep):
    shown_n = 0
    for x in rep.lines:
        if x.startswith("      at: ") and x != "      at: -":
            text = x[len("      at: "):]
            m = re.match(r"^(.*) \(\+(\d+) more\)$", text)
            shown_n += (len(m.group(1).split(", ")) + int(m.group(2))) if m else len(text.split(", "))
    omitted = re.findall(r"^      omitted frames: (\d+)$", rep.out, re.M)
    return shown_n + sum(int(x) for x in omitted)


FRAME_BASE = HEAD + "\tat com.example.agent.Probe.works(Probe.kt:5)"
NOT_FRAMES = ["\tat foo", "\tat the end of the day",
              "\tat com.example.fx.Y.z(Other.kt:abc)", "\tat com.example.fx.Y.z(Other.txt)",
              "\tat com.example.fx.Y.z(Other.kt:5) trailing", "\tatx(Other.kt:5)",
              "\tsee com.example.fx.Y.z(Other.kt:5)", "\tat com.example.fx.Y.z(Other.kt:)",
              "\t... 12 more"]
base_run = run_of(cases=[tc(msg="m", body=FRAME_BASE)])
noise_run = run_of(cases=[tc(msg="m", body=FRAME_BASE + "\n" + "\n".join(NOT_FRAMES))])


def noise():
    a, b = base_run(), noise_run()
    happened(a, 1)
    happened(b, 1)
    need("      at: Probe.kt:5" in a.lines, "control frame missing: %r" % a.lines)
    need(a.norm() == b.norm(), "non-frame lines changed the report: %r vs %r" % (b.lines,
                                                                                 a.lines))


case("amendment 2: lines that are not frames are ignored and not counted", noise)

for loc in ["(Other.kt:12)", "(Other.kt)", "(Other.java)", "(Native Method)",
            "(Unknown Source)", "(<generated>)"]:
    one = run_of(cases=[tc(msg="m", body=HEAD + "\tat com.example.fx.Thing.go" + loc)])
    none = run_of(cases=[tc(msg="m", body=HEAD)])

    def frame(one=one, none=none):
        a, b = none(), one()
        happened(a, 1)
        happened(b, 1)
        need(frame_total(a) == 0, "baseline body already has frames: %r" % a.lines)
        need(frame_total(b) == 1, "shown + omitted = %d, wanted 1: %r" % (frame_total(b),
                                                                          b.lines))

    case("amendment 2: %s is a frame (shown or counted once)" % loc, frame)


# ----------------------------------------------------------------------------
# statement 2: unchanged reports, compared with the baseline
# ----------------------------------------------------------------------------
def baseline_case(label, must_contain, **kw):
    old = run_of(prog="SEP_BASELINE", **kw)
    new = run_of(**kw)

    def control():
        r = old()
        for text in must_contain:
            need(text in r.out, "baseline report lacks %r: %r" % (text, r.lines[:10]))

    def same():
        control()
        a, b = old(), new()
        need(a.rc == b.rc, "exit %d, baseline %d" % (b.rc, a.rc))
        x, y = a.norm().split("\n"), b.norm().split("\n")
        diff = [(p, q) for p, q in zip(x, y) if p != q]
        need(x == y, "differs from baseline (baseline, new): %r" % (diff[:3] or (x, y),))

    case("control: S2 %s: the baseline run shows the material" % label, control)
    case("S2 %s equals the baseline" % label, same)


HIDDEN_DIAG = "e: file://{S}/" + TD + "hidden/SecretTest.kt:2:3 secret thing"
COMPILE_DIAGS = [
    "e: %s:3:5 Unresolved reference: ZqNeverTyped" % DIAG_PATH,
    "e: %s:4:5 a\ttab and \x07bell and \x0cfeed and \x7fdel" % DIAG_PATH,
    "e: %s:5:5 call hiddenStep03 then publicOp01" % DIAG_PATH,
    "w: %s:6:5 a warning" % DIAG_PATH,
    HIDDEN_DIAG,
]
for size in ("large", "small"):
    baseline_case("ck-test compile failure, %s fixture" % size, ["Probe.kt:3:5"],
                  cmd="compile", size=size, diags=COMPILE_DIAGS)
baseline_case("ck-test compile with line-separator characters in diagnostics",
              ["Probe.kt:3:5"], cmd="compile",
              diags=["e: %s:3:5 one\x85two TESTS: x three" % DIAG_PATH])
baseline_case("ck-test compile success", ["BUILD SUCCESSFUL"], cmd="compile", failed=False)
baseline_case("ck-test compile with rejected files whose names hold characters",
              ["rejected:"], cmd="compile", failed=False,
              files={ELSEWHERE + "a\tb.kt": "//\n", ELSEWHERE + "c\x85d.kt": "//\n",
                     ELSEWHERE + "e\nf.kt": "//\n"})

MAIN_DIAG = ["e: file://{S}/app/src/main/java/com/example/fx/Small.kt:2:3 a\tb"]
MUTANTS = json.dumps([{
    "id": "M1",
    "description": "ping returns another number",
    "expected_effect": "a test of ping fails",
    "edits": [{"file": "app/src/main/java/com/example/fx/Small.kt",
               "old": "fun ping(): Int = 1", "new": "fun ping(): Int = 2"}],
}])
MUTANT_FILES = {"mutants/MUTANTS.json": MUTANTS}
baseline_case("ck-code compile", ["BUILD FAILED"], role="ck-code", cmd="compile",
              diags=MAIN_DIAG)
baseline_case("ck-mutant compile M1", ["BUILD FAILED"], role="ck-mutant", cmd="compile",
              cls="M1", files=MUTANT_FILES, diags=MAIN_DIAG)
baseline_case("ck-mutant check", ["RUNNER ck-mutant"], role="ck-mutant", cmd="check",
              files=MUTANT_FILES, failed=False)

diff_old = run_of(prog="SEP_BASELINE", cases=[tc(name="ZqNeverTyped")])
diff_new = run_of(cases=[tc(name="ZqNeverTyped")])


def programs_differ():
    a, b = diff_old(), diff_new()
    happened(a, 1)
    happened(b, 1)
    need("ZqNeverTyped" in a.out, "baseline does not copy the name: %r" % a.lines)
    need("ZqNeverTyped" not in b.out and W_ in b.out, "new program: %r" % b.lines)


case("control: ck-test test differs between baseline and program under test", programs_differ)

print("TOTAL passed %d / %d" % (PASSED, TOTAL))
sys.exit(0 if PASSED == TOTAL else 1)

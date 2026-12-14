#!/usr/bin/env python3
"""H10 round 3, gap tests: cases for what the CI mutation run of round 3 showed no test covers.

  1. a nested cause whose message is longer than 300 characters (mutant cause_len_400);
  2. a lone CR in a diagnostic message of a test run (mutant diag_not_flat);
  3. the copy matcher treats CR, CRLF and LF as one line end (AMENDMENTS_R3 items 13 and 17;
     mutant C_plain_escape).

Self-contained copy of the fixture code of test_h10_round3.py. Standard library only.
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
            inner = c["raw_body"] if c.get("raw_body") is not None else esc(c["body"], False)
            parts.append("<%s%s>%s</%s>" % (c["kind"], attr, inner, c["kind"]))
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


CAP = 300                       # AMENDMENTS_R3 item 11: each entry of the causes row is cut at 300 characters
CTYPE = "java.lang.IllegalStateException"      # a type the redaction keeps; the entry is "<type>: <message>"
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def pattern(n):
    """n characters of plain lower case words (nothing the redaction replaces), a position marker every
    10 characters, so a cut at 299, 300, 301 or 400 shows."""
    out = []
    for i in range(0, n, 10):
        k = i // 10
        out.append("%s%s-" % (LETTERS[k // 676 % 26] + LETTERS[k // 26 % 26] + LETTERS[k % 26], "kkkkkk"))
    return "".join(out)[:n]


# ============================================================================
# 1. a nested cause whose message is longer than 300 characters
# ============================================================================
LONG_SIZES = [200, 266, 267, 268, 300, 301, 500, 5000]   # 266..268: the whole entry has 299, 300, 301 characters


def long_cause_specs():
    out = []
    for n in LONG_SIZES:
        text = pattern(n)
        full = CTYPE + ": " + text
        body = TOP + "top\n" + vis(5) + "\n" + "Caused by: " + full + "\n" + hid(9)
        out.append(dict(name="message of %d characters" % n, n=n, full=full,
                        tc=tc(msg=TOP + "top", body=body)))
    return out


LONG = long_cause_specs()
CTL = tc(msg=TOP + "plain", body=TOP + "plain")
long_run = run_of(cases=[CTL] + [s["tc"] for s in LONG])


def long_check(i):
    r = long_run()
    total = 1 + len(LONG)
    happened(r, total)
    no_rejections(r)
    blocks = fail_blocks(r)
    need(len(blocks) == total, "%d FAIL blocks, wanted %d: %r" % (len(blocks), total, r.lines[:30]))
    s = LONG[i]
    frames, _more, causes, omitted = shape(blocks[i + 1], s["name"])
    need(frames == ["Probe.kt:5"], "frames %r, wanted ['Probe.kt:5']: %r" % (frames, blocks[i + 1]))
    need(omitted == 1, "omitted frames %d, wanted 1: %r" % (omitted, blocks[i + 1]))
    need(len(causes) == 1, "%d cause entries, wanted 1: %r" % (len(causes), blocks[i + 1][1][:120]))
    want = s["full"][:CAP]
    got = causes[0]
    need(got == want,
         "cause entry has %d characters, wanted %d; got ...%r, wanted ...%r"
         % (len(got), len(want), got[-40:], want[-40:]))
    c0 = shape(blocks[0], "control")
    need(c0[0] == [] and c0[2] == [] and c0[3] == 0, "control rows not empty: %r" % blocks[0])


for i, s in enumerate(LONG):
    case("cause length: a nested cause with a message of %d characters: its entry has %d characters"
         % (s["n"], min(len(s["full"]), CAP)), lambda i=i: long_check(i))


# ============================================================================
# 2. a lone CR in a diagnostic message of a test run
# ============================================================================
DIAG_PATH = "file://{S}/" + AG + "Probe.kt"
PROD_PATH = "file://{S}/app/src/main/java/com/example/fx/Small.kt"
FORGED = "e: %s:41:7 forgedtail" % DIAG_PATH               # shaped like a diagnostic of a test file
FORGED_W = "w: %s:42:8 forgedwarn" % DIAG_PATH
FORGED_PROD = "e: %s:43:9 forgedmain" % PROD_PATH            # shaped like one of a file the agent cannot see
FIRST_E = "e: %s:3:5 firstpart" % DIAG_PATH
FIRST_W = "w: %s:3:5 firstpart" % DIAG_PATH


def diag_specs():
    """name, log lines (a line may hold CR / U+2028 / ...), twin lines (that character a space), kind:
    'one' = one log line, so exactly one diagnostic line;  'two' = a genuine line feed, so two."""
    out = []
    for first, fname in ((FIRST_E, "e:"), (FIRST_W, "w:")):
        for forged, gname in ((FORGED, "e: test file"), (FORGED_W, "w: test file")):
            out.append(("%s then CR then %s" % (fname, gname), [first + "\r" + forged],
                        [first + " " + forged], "one"))
    out += [
        ("e: lone CR, then a forged line of a file the agent cannot see",
         [FIRST_E + "\r" + FORGED_PROD], [FIRST_E + " " + FORGED_PROD], "one"),
        ("e: CR directly after the location, forged text after it",
         ["e: %s:3:5 \r%s" % (DIAG_PATH, FORGED)], ["e: %s:3:5  %s" % (DIAG_PATH, FORGED)], "one"),
        ("e: two lone CR, two forged lines",
         [FIRST_E + "\r" + FORGED + "\r" + FORGED_W],
         [FIRST_E + " " + FORGED + " " + FORGED_W], "one"),
        ("e: CR CR (a doubled lone CR) then a forged line",
         [FIRST_E + "\r\r" + FORGED], [FIRST_E + "  " + FORGED], "one"),
        ("e: CR then a forged line, in a log whose other lines are normal",
         ["e: %s:1:1 beforeline" % DIAG_PATH, FIRST_E + "\r" + FORGED,
          "w: %s:9:9 afterline" % DIAG_PATH],
         ["e: %s:1:1 beforeline" % DIAG_PATH, FIRST_E + " " + FORGED,
          "w: %s:9:9 afterline" % DIAG_PATH], "one"),
        ("e: U+2028 then a forged line", [FIRST_E + " " + FORGED],
         [FIRST_E + " " + FORGED], "one"),
        ("w: U+2028 then a forged line", [FIRST_W + " " + FORGED_W],
         [FIRST_W + " " + FORGED_W], "one"),
        ("e: U+0085 then a forged line", [FIRST_E + "\x85" + FORGED],
         [FIRST_E + " " + FORGED], "one"),
        ("e: CR LF then a forged line is two genuine log lines (a line feed ends a line)",
         [FIRST_E + "\r\n" + FORGED], [FIRST_E + "\n" + FORGED], "two"),
        ("e: LF then a forged line is two genuine log lines (control)",
         [FIRST_E + "\n" + FORGED], [FIRST_E + "\n" + FORGED], "two"),
        ("w: CR LF then a forged line is two genuine log lines",
         [FIRST_W + "\r\n" + FORGED_W], [FIRST_W + "\n" + FORGED_W], "two"),
    ]
    return out


def diag_lines_of(rep):
    return [x for x in rep.out.splitlines() if re.match(r"  (error|warning) ", x)]


DIAG_RUNS = {}


def diag_check(cmd, name, lines, twin, kind):
    if (cmd, name) not in DIAG_RUNS:
        DIAG_RUNS[(cmd, name)] = (run_of(cmd=cmd, diags=lines), run_of(cmd=cmd, diags=twin))
    real, harmless = DIAG_RUNS[(cmd, name)]
    r, h = real(), harmless()
    happened(r, 1)
    happened(h, 1)
    no_rejections(r)
    clean_lines(r)
    got = diag_lines_of(r)
    # positive: the genuine first diagnostic is reported (its message may be shown or withheld by the redaction)
    need(got and re.match(r"  (error|warning) app/src/test/java/com/example/agent/Probe\.kt:(3:5|1:1) ", got[0]),
         "the genuine diagnostic is not reported first: %r" % r.lines[:10])
    # the forged locations never start a diagnostic line, whatever the message shows
    bad = [x for x in got if re.match(r"  (error|warning) \S*Probe\.kt:4[123]:\d+ ", x)]
    if kind == "one":
        need(not bad, "a second diagnostic line begins with a forged location: %r" % bad)
        need(len(got) == len(lines), "%d diagnostic lines, wanted %d (one per log line): %r"
             % (len(got), len(lines), r.lines[:12]))
    else:
        need(len(got) == 2 and len(bad) == 1, "%d diagnostic lines (forged %d), wanted 2 genuine log lines: %r"
             % (len(got), len(bad), r.lines[:12]))
    # the whole report equals the one for the same log with the character replaced by a space
    # (a genuine line feed for the CRLF forms), and has as many lines
    need(len(r.out.splitlines()) == len(h.out.splitlines()),
         "splitlines %d vs %d for the harmless form" % (len(r.out.splitlines()), len(h.out.splitlines())))
    need(r.norm() == h.norm(), "report differs from the harmless form:\n%r\n%r" % (r.lines[:12], h.lines[:12]))


for cmd in ("test", "test-all"):
    for k, spec_ in enumerate(diag_specs()):
        if cmd == "test-all" and k not in (0, 8, 13):    # test-all shares the code path: a few cases only
            continue
        case("diagnostics (%s): %s" % (cmd, spec_[0]),
             lambda cmd=cmd, spec_=spec_: diag_check(cmd, *spec_))


# ============================================================================
# 3. the copy matcher treats CR, CRLF and LF as the same line end (AMENDMENTS_R3 items 13 and 17)
# ============================================================================
# Line ends in the message attribute (character references: the attribute keeps them) and in the
# trace. A literal CR or CRLF inside element text is turned into LF by the XML parser, so a CR that must
# reach the renderer is written as &#13;. The "literal" forms are what a real Gradle file looks like.
ENDS = {"LF": "\n", "CR": "\r", "CRLF": "\r\n"}
LIT = {"literal CRLF": "\r\n", "literal CR": "\r"}
COPY_LINES = [TOP + "topone", cause("fakecause", "com.example.fx.Forged"), vis(77, "fake"), hid(88)]
GENUINE_TAIL = [vis(5), hid(9), cause("realcause")]
NO_FAKE = ["fakecause", "Probe.kt:77", "SecretTest.kt:88", "Forged"]


def raw_join(lines, sep):
    return sep.join(esc(x, False) for x in lines)


def trace_of(lines, kind, tail_lines):
    """(body, raw_body or None). kind: a key of ENDS (character references in the trace) or LIT (raw characters)."""
    tail = "".join("\n" + x for x in tail_lines)
    if kind in ENDS:
        return ENDS[kind].join(lines) + tail, None
    return None, raw_join(lines, LIT[kind]) + esc(tail, False)


def mk(msg, body, raw):
    t = tc(msg=msg, body=body if body is not None else "")
    if raw is not None:
        t["raw_body"] = raw
    return t


def line_end_specs_top():
    out = []
    for a, aend in ENDS.items():
        for t in list(ENDS) + list(LIT):
            msg = aend.join(COPY_LINES)
            body, raw = trace_of(COPY_LINES, t, GENUINE_TAIL)
            twin = tc(msg=flat(msg), body=flat(msg) + "".join("\n" + x for x in GENUINE_TAIL))
            out.append(dict(name="message %s, trace %s" % (a, t), tc=mk(msg, body, raw), twin=twin))
    return out


def rows_check_top(run, harmless, specs, i):
    r, h = run(), harmless()
    total = len(specs) + 1
    happened(r, total)
    happened(h, total)
    no_rejections(r)
    clean_lines(r)
    indentation_ok(r)
    blocks, hblocks = fail_blocks(r), fail_blocks(h)
    need(len(blocks) == total and len(hblocks) == total, "FAIL blocks %d / %d, wanted %d" % (len(blocks), len(hblocks), total))
    b = blocks[i + 1]
    frames, more, causes, omitted = shape(b, specs[i]["name"])
    # positive: the genuine visible frame, the genuine hidden frame and the genuine cause
    need(frames == ["Probe.kt:5"] and more == 0, "frames %r (+%d), wanted ['Probe.kt:5']; rows %r" % (frames, more, b))
    need(omitted == 1, "omitted frames %d, wanted 1 (the genuine hidden one); rows %r" % (omitted, b))
    need(len(causes) == 1 and "realcause" in causes[0], "causes %r, wanted just the genuine one; rows %r" % (causes, b))
    text = "\n".join(b)
    for tok in NO_FAKE:
        need(tok not in text, "%r from the message shows in the rows: %r" % (tok, b))
    # S15: the report has the same lines as the harmless form
    need(len(r.out.splitlines()) == len(h.out.splitlines()),
         "splitlines %d vs harmless %d" % (len(r.out.splitlines()), len(h.out.splitlines())))
    rid = lambda rows: [re.sub(r"ck-test-\d{8}T\d{6}Z(?:-\d+)?", "RUNID", x) for x in rows]
    need(rid(b) == rid(hblocks[i + 1]), "rows differ from the harmless form: %r vs %r" % (b, hblocks[i + 1]))
    f = [x for x in r.lines if x.startswith("  FAIL ")]
    g = [x for x in h.lines if x.startswith("  FAIL ")]
    need(rid([f[i + 1]]) == rid([g[i + 1]]), "FAIL line %r differs from the harmless form %r" % (f[i + 1], g[i + 1]))


def line_end_group(title, specs):
    cases = [CTL] + [s["tc"] for s in specs]
    twins = [CTL] + [s["twin"] for s in specs]
    run = run_of(cases=cases)
    harmless = run_of(cases=twins)
    for i, s in enumerate(specs):
        case("line ends: %s: %s: no fake cause or frame, genuine ones print, report equals the harmless form"
             % (title, s["name"]), lambda i=i: rows_check_top(run, harmless, specs, i))
    case("line ends: %s: whole report has the lines of the harmless form" % title,
         lambda: need(len(run().out.splitlines()) == len(harmless().out.splitlines()), "splitlines differ"))


TOP_SPECS = line_end_specs_top()
line_end_group("top-message copy", TOP_SPECS)


# NOTE: the "literal CRLF" / "literal CR" trace forms above are, after XML parsing, the same trace as "LF" (the parser turns
# a literal CR or CRLF in element text into LF). They are kept on purpose as the shape of a real Gradle result file, but they
# are exact duplicates of the "trace LF" cases as far as the renderer can tell; the kill power lies in the other forms.

# ---- the verbatim nested copy: "Caused by: <copy>" (or "Caused by: <type>: <copy>") inside the trace
NEST_TAIL = [cause("realcause")]
NEST_ENTRY = "java.lang.AssertionError: topone"
NEST_ENTRY_TYPED = INTERNAL + " type: topone"            # the nested cause shows the FIRST line of the copy only


def line_end_specs_nested():
    out = []

    def add(name, aend, first_end, nested_end, typed=False):
        msg = aend.join(COPY_LINES)
        first = first_end.join(COPY_LINES)
        nested_lines = list(COPY_LINES)
        if typed:                                    # the copy without the attribute's own "<type>: "
            msg = "java.lang.AssertionError: " + aend.join([COPY_LINES[0][len(TOP):]] + COPY_LINES[1:])
            first = "java.lang.AssertionError: " + first_end.join([COPY_LINES[0][len(TOP):]] + COPY_LINES[1:])
        copy = nested_end.join([COPY_LINES[0][len(TOP):]] + COPY_LINES[1:]) if typed else nested_end.join(COPY_LINES)
        head = "Caused by: com.example.fx.Wrap: " if typed else "Caused by: "
        body = first + "\n" + vis(5) + "\n" + head + copy + "\n" + hid(9) + "\n" + "\n".join(NEST_TAIL)
        twin_msg = flat(msg)
        twin_body = twin_msg + "\n" + vis(5) + "\n" + head + flat(copy) + "\n" + hid(9) + "\n" + "\n".join(NEST_TAIL)
        out.append(dict(name=name, tc=tc(msg=msg, body=body), twin=tc(msg=twin_msg, body=twin_body),
                        typed=typed))

    for a, aend in ENDS.items():
        for t, tend in ENDS.items():
            add("message %s, both copies %s" % (a, t), aend, tend, tend)
    add("message CRLF, first copy LF, nested copy CR", ENDS["CRLF"], ENDS["LF"], ENDS["CR"])
    add("message LF, first copy CRLF, nested copy LF", ENDS["LF"], ENDS["CRLF"], ENDS["LF"])
    add("message CR, first copy CR, nested copy CRLF", ENDS["CR"], ENDS["CR"], ENDS["CRLF"])
    for a, t in (("CRLF", "LF"), ("LF", "CRLF"), ("CR", "LF"), ("LF", "CR")):
        add("message %s, both copies %s, nested cause typed (Caused by: <type>: <copy>)" % (a, t),
            ENDS[a], ENDS[t], ENDS[t], typed=True)
    return out


def rows_check_nested(run, harmless, specs, i):
    r, h = run(), harmless()
    total = len(specs) + 1
    happened(r, total)
    happened(h, total)
    no_rejections(r)
    clean_lines(r)
    indentation_ok(r)
    blocks = fail_blocks(r)
    need(len(blocks) == total, "FAIL blocks %d, wanted %d" % (len(blocks), total))
    b = blocks[i + 1]
    frames, more, causes, omitted = shape(b, specs[i]["name"])
    need(frames == ["Probe.kt:5"] and more == 0, "frames %r (+%d), wanted ['Probe.kt:5']; rows %r" % (frames, more, b))
    need(omitted == 1, "omitted frames %d, wanted 1 (the genuine hidden one); rows %r" % (omitted, b))
    need(len(causes) == 2, "%d cause entries, wanted 2 (the nested copy and the genuine one); rows %r" % (len(causes), b))
    want = NEST_ENTRY_TYPED if specs[i]["typed"] else NEST_ENTRY
    need(causes[0] == want, "nested cause entry %r, wanted %r (first line of the copy)" % (causes[0], want))
    need("realcause" in causes[1], "second cause %r lacks realcause" % causes[1])
    text = "\n".join(b)
    for tok in NO_FAKE:
        need(tok not in text, "%r from the message shows in the rows: %r" % (tok, b))
    need(len(r.out.splitlines()) == len(h.out.splitlines()),
         "splitlines %d vs harmless %d" % (len(r.out.splitlines()), len(h.out.splitlines())))
    hb = fail_blocks(h)[i + 1]
    need(shape(hb)[0] == frames and shape(hb)[3] == omitted, "at / omitted rows differ from the harmless form: %r vs %r" % (b, hb))


def nested_group(title, specs):
    run = run_of(cases=[CTL] + [s["tc"] for s in specs])
    harmless = run_of(cases=[CTL] + [s["twin"] for s in specs])
    for i, s in enumerate(specs):
        case("line ends: %s: %s: no fake cause or frame, genuine ones print, line count equals the harmless form"
             % (title, s["name"]), lambda i=i: rows_check_nested(run, harmless, specs, i))


NEST_SPECS = line_end_specs_nested()
nested_group("verbatim nested copy", NEST_SPECS)


# ============================================================================
# 1b. several nested causes: every entry is cut at 300 characters on its own (not the whole row, not only the first)
# ============================================================================
def entry_of(typ, n, shift):
    """What the causes row must hold for one nested cause: the first 300 characters of '<type>: <message>' (message of n characters)."""
    return (typ + ": " + pattern(n + shift)[shift:])[:CAP]


MULTI = [
    ("two causes of 500 and 700 characters", [500, 700]),
    ("three causes of 400, 600 and 5000 characters", [400, 600, 5000]),
    ("short first cause (50 characters), long second (500)", [50, 500]),
    ("long first cause (500), short second (50), long third (900)", [500, 50, 900]),
    ("three causes, all of 300 characters", [300, 300, 300]),
]


def multi_tc(sizes):
    lines = [TOP + "top", vis(5)]
    for k, n in enumerate(sizes):
        lines.append("Caused by: %s: %s" % (CTYPE, pattern(n + 40 * (k + 1))[40 * (k + 1):]))
    lines.append(hid(9))
    return tc(msg=TOP + "top", body="\n".join(lines))


multi_run = run_of(cases=[CTL] + [multi_tc(sz) for _t, sz in MULTI])


def multi_check(i):
    r = multi_run()
    total = 1 + len(MULTI)
    happened(r, total)
    no_rejections(r)
    blocks = fail_blocks(r)
    need(len(blocks) == total, "%d FAIL blocks, wanted %d" % (len(blocks), total))
    title, sizes = MULTI[i]
    frames, _more, causes, omitted = shape(blocks[i + 1], title)
    need(frames == ["Probe.kt:5"] and omitted == 1, "frames %r / omitted %d: %r" % (frames, omitted, blocks[i + 1]))
    need(len(causes) == len(sizes), "%d cause entries, wanted %d: %r" % (len(causes), len(sizes), blocks[i + 1][1][:200]))
    for k, n in enumerate(sizes):
        want = entry_of(CTYPE, n, 40 * (k + 1))
        need(causes[k] == want, "entry %d (message of %d characters) has %d characters, wanted %d; got ...%r, wanted ...%r"
             % (k + 1, n, len(causes[k]), len(want), causes[k][-30:], want[-30:]))


for i, (t, _sz) in enumerate(MULTI):
    case("cause length: several nested causes: %s: every entry is cut at 300 on its own" % t, lambda i=i: multi_check(i))

# ============================================================================
# 2. the cut at 300 comes AFTER the redaction
# ============================================================================
# The redaction replaces every identifier-shaped token (camelCase, underscore, letters mixed with digits) that is not in the
# signature sheet by "‹internal›" (10 characters), up to 3 tokens (a fourth withholds the whole message). Observed on the
# baseline run: a token of 11 to 20 characters becomes 10, so the redacted entry is shorter than the raw text and the first 300
# characters of the REDACTED text reach further into the message than the first 300 characters of the raw one. A renderer that
# cuts first and redacts afterwards shows fewer than 300 characters (or a different tail).
TOK_A, TOK_B, TOK_C = "zqCamelAlphaToken", "zq_snake_beta_token", "zqGammaDelta2Token"      # 17, 19 and 18 characters
WORDS = pattern(700)


def redacted_entry(raw_message):
    text = raw_message
    for tok in (TOK_A, TOK_B, TOK_C):
        text = text.replace(tok, INTERNAL)
    return (CTYPE + ": " + text)[:CAP]


RED_MSGS = [
    ("three tokens at the start, 700 more characters", " ".join([TOK_A, TOK_B, TOK_C]) + " " + WORDS),
    ("one token near the start, one after 700 characters", "head " + TOK_A + " mid " + WORDS + " " + TOK_B),
    ("tokens spread over the first 300 characters", pattern(80) + " " + TOK_A + " " + pattern(80) + " " + TOK_C + " " + pattern(200) + " " + TOK_B + " " + pattern(300)),
]
red_run = run_of(cases=[CTL] + [tc(msg=TOP + "top", body="\n".join([TOP + "top", vis(5), "Caused by: %s: %s" % (CTYPE, m), hid(9)]))
                               for _t, m in RED_MSGS])


def red_check(i):
    r = red_run()
    total = 1 + len(RED_MSGS)
    happened(r, total)
    no_rejections(r)
    blocks = fail_blocks(r)
    need(len(blocks) == total, "%d FAIL blocks, wanted %d" % (len(blocks), total))
    title, msg = RED_MSGS[i]
    frames, _more, causes, omitted = shape(blocks[i + 1], title)
    need(frames == ["Probe.kt:5"] and omitted == 1, "frames %r / omitted %d: %r" % (frames, omitted, blocks[i + 1]))
    need(len(causes) == 1, "%d cause entries, wanted 1: %r" % (len(causes), blocks[i + 1][1][:200]))
    want = redacted_entry(msg)
    need(INTERNAL in causes[0], "no token was redacted (test premise): %r" % causes[0][:120])
    need(len(want) == CAP, "test bug: expected entry has %d characters" % len(want))
    need(causes[0] == want, "entry has %d characters, wanted the first 300 of the redacted text (%d); got ...%r, wanted ...%r"
         % (len(causes[0]), len(want), causes[0][-40:], want[-40:]))


for i, (t, _m) in enumerate(RED_MSGS):
    case("cause length: redaction comes before the cut: %s" % t, lambda i=i: red_check(i))

# ============================================================================
# 3. a nested copy that starts without a "<type>: ", after "Caused by: "
# ============================================================================
# A top message with no "<type>: " in front of it, whose first line is a bare dotted name: the line "Caused by: <name>" is a cause
# line (CAUSE_RE accepts a bare type at the end of a line) with no ": " after the type, so only the untyped start can match the
# copy. (With a plain text such as "expected x" the line "Caused by: expected x" is not a cause line at all, because CAUSE_RE needs
# a dotted type; nothing is skipped there and the form is equivalent to no copy rule, so it is not tested.)
BARE = "com.example.fx.Wrap"
BARE_LINES = [BARE, cause("fakecause", "com.example.fx.Forged"), vis(77, "fake"), hid(88)]
# Lone-CR line ends are left out on purpose: there "Caused by: <bare name>" and the next copy line share one LF-line, so the
# line no longer ends right after the type, CAUSE_RE does not take it for a cause line and no nested cause entry is shown at all
# (nothing fake leaks either). Whether that is intended is an open question for the owner (see NOTES_H10_GAPS.md).
BARE_SPECS = [("LF", "\n"), ("CRLF", "\r\n")]


def bare_tc(end):
    copy = end.join(BARE_LINES)
    body = copy + "\n" + vis(5) + "\n" + "Caused by: " + copy + "\n" + hid(9) + "\n" + cause("realcause")
    return tc(msg=copy, body=body)


bare_run = run_of(cases=[CTL] + [bare_tc(e) for _n, e in BARE_SPECS])


def bare_check(i):
    r = bare_run()
    total = 1 + len(BARE_SPECS)
    happened(r, total)
    no_rejections(r)
    blocks = fail_blocks(r)
    need(len(blocks) == total, "%d FAIL blocks, wanted %d" % (len(blocks), total))
    frames, more, causes, omitted = shape(blocks[i + 1], BARE_SPECS[i][0])
    b = blocks[i + 1]
    need(frames == ["Probe.kt:5"] and more == 0, "frames %r, wanted ['Probe.kt:5']; rows %r" % (frames, b))
    need(omitted == 1, "omitted frames %d, wanted 1; rows %r" % (omitted, b))
    need(len(causes) == 2 and INTERNAL in causes[0] and "realcause" in causes[1],
         "causes %r, wanted the nested copy's first line and the genuine cause; rows %r" % (causes, b))
    for tok in NO_FAKE:
        need(tok not in "\n".join(b), "%r from the message shows in the rows: %r" % (tok, b))


for i, (n, _e) in enumerate(BARE_SPECS):
    case("line ends: nested copy of a message without a type prefix (bare dotted name first), line ends %s: copy skipped" % n,
         lambda i=i: bare_check(i))

print("TOTAL passed %d / %d" % (PASSED, TOTAL))
sys.exit(0 if PASSED == TOTAL else 1)

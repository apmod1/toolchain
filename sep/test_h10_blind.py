#!/usr/bin/env python3
"""Black-box tests for H10 (names in the ck-test report), written from SHEET.md and SPEC.md only.

Usage: SEP_UNDER_TEST=<folder with sb_ws.py and runner/ck_run.py> python3 test_h10_blind.py

Output: one PASS/FAIL line per case, then "TOTAL passed N / M". Exit 1 on any failure.
Cases named "control: ..." check the fixture itself; a red control means the other
results that depend on it cannot be trusted. All names here are synthetic.
"""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import traceback
from collections import Counter

# Texts marked [TEXT] in the spec (proposals the owner may still change).
WITHHELD_NAME = "‹withheld›"
WITHHELD_SUFFIX = "[‹withheld›]"
UNREADABLE_LINE = "RESULTS UNREADABLE (this run does not count)"

# Texts stated by the sheet.
INTERNAL_TOKEN = "‹internal›"
MSG_WITHHELD_REF = "message withheld (ref "
MSG_NO_LISTS = "message withheld (redaction lists unavailable)"

TIMEOUT = 180
PKG = "com.example.agent."
PROBE = PKG + "Probe"
AGENT = "app/src/test/java/com/example/agent"
LISTED = "app/src/test/java/com/example/ListedTest.kt"
HIDDEN = "app/src/test/java/com/example/HiddenQzTest.kt"
OUTSIDE = "app/src/test/java/com/example"  # test folder the role may not create files in

LONG_OK = "Q" + "a" * 199          # 200 characters
LONG_BAD = "Q" + "b" * 200         # 201 characters
LONG_TICK_OK = "qz " + "c" * 197   # 200 characters
LONG_TICK_BAD = "qz " + "d" * 198  # 201 characters
HALF_A = "Qe" + "e" * 118          # 120 characters
HALF_B = "Qf" + "f" * 118          # 120 characters

PROBE_SOURCE = """package com.example.agent

import org.junit.Test

// qzCommentName hiddenStep00 publicOp01
class Probe {
    @Test fun works() {}
    @Test fun `returns null when empty`() {}
    val s = "qzStringName"
}
class Outer { class Inner }
class QzAllowedSuite
// %s
// %s
// `%s`
// `%s`
// %s
// %s
// `qz split across
// qz second half`
// 9qzlives
// qzPassingName qzSkippedName
""" % (LONG_OK, LONG_BAD, LONG_TICK_OK, LONG_TICK_BAD, HALF_A, HALF_B)

LISTED_SOURCE = """package com.example

class QzListedSuite {
    fun qzListedMethod() {}
}
"""

HIDDEN_SOURCE = """package com.example

// qzHiddenWord
class QzHiddenSuite {
    fun qzHiddenMethod() {}
    fun `qz hidden sentence`() {}
}
"""


class Failure(Exception):
    pass


def check(cond, msg):
    if not cond:
        raise Failure(msg)


def short(text, n=900):
    r = ascii(text)
    return r if len(r) <= n else r[:n] + "...(cut)"


# ---------------------------------------------------------------- XML and stub

def esc(text):
    out = []
    for ch in text:
        o = ord(ch)
        if ch in "&<>\"'" or o < 32 or o >= 127:
            out.append("&#%d;" % o)
        else:
            out.append(ch)
    return "".join(out)


def tc(classname, name, kind="failure", message="qzmsg plain", body=None):
    head = '<testcase name="%s" classname="%s"' % (esc(name), esc(classname))
    if kind == "pass":
        return head + "/>"
    if kind == "skip":
        return head + "><skipped/></testcase>"
    if body is None:
        body = ("java.lang.AssertionError: %s\n"
                "\tat com.example.agent.Probe.works(Probe.kt:5)\n" % message)
    return '%s><%s message="%s">%s</%s></testcase>' % (head, kind, esc(message), esc(body), kind)


def suite(*cases, name=PROBE):
    failed = sum(1 for c in cases if "<failure" in c or "<error" in c)
    return '<testsuite name="%s" tests="%d" failures="%d">%s</testsuite>\n' % (
        esc(name), len(cases), failed, "".join(cases))


CONTROL = tc(PROBE, "works")
F_PROBE = "TEST-com.example.agent.Probe.xml"

STUB = r'''#!%(python)s
import json, os, sys
PLAN = %(plan)r
RECORD = %(record)r
role, cmd, cls, scratch, m = sys.argv[1:6]
with open(PLAN, encoding="utf-8") as f:
    plan = json.load(f)
with open(RECORD, "a", encoding="utf-8") as f:
    f.write(json.dumps(sys.argv[1:]) + "\n")
base = os.path.basename(scratch.rstrip("/"))
ok = plan["success"]
log = os.path.join(m, ("compile-" if cmd == "compile" else "build-") + base + ".log")
with open(log, "w", encoding="utf-8") as f:
    f.write("BUILD SUCCESSFUL\n" if ok else "BUILD FAILED\n")
if cmd != "compile":
    d = os.path.join(m, "results", base)
    os.makedirs(d, exist_ok=True)
    for name, content in plan["files"]:
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(content)
    for name, content in plan.get("links", []):
        target = os.path.join(m, "linktarget-" + base + "-" + name)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        os.symlink(target, os.path.join(d, name))
    for name, content in plan.get("big", []):
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(content)
            f.write("<!--" + "x" * (5 * 1024 * 1024 + 10) + "-->")
sys.exit(0 if ok else 1)
'''


# ---------------------------------------------------------------- fixture

class Run:
    def __init__(self, rc, out, err, run_dir, argv):
        self.rc, self.out, self.err, self.run_dir, self.argv = rc, out, err, run_dir, argv

    @property
    def lines(self):
        parts = self.out.split("\n")
        if parts and parts[-1] == "":
            parts.pop()
        return parts

    def tests_lines(self):
        # Checked under both ways of splitting, so a hidden line break cannot forge one.
        return [x for x in self.out.splitlines() if x.startswith("TESTS:")]

    def fail_lines(self):
        return [x for x in self.lines if x.startswith("  FAIL ")]

    def pairs(self):
        found = []
        for line in self.fail_lines():
            cls, _, tail = line[len("  FAIL "):].partition(" > ")
            found.append((cls, tail.partition(": ")[0]))
        return found

    def show(self):
        return "exit=%s stdout=%s stderr=%s" % (self.rc, short(self.out), short(self.err, 400))


def norm(text):
    return re.sub(r"ck-(test|code|mutant)-\d{8}T\d{6}Z(-\d+)?", "RUNID", text)


class World:
    """One throwaway repo, roles.json, stub and set of state folders."""

    def __init__(self, base, label, sut, large=True, deny_agent_sub=False):
        self.root = os.path.join(base, label)
        self.sut = sut
        os.makedirs(self.root)
        self.dir = {}
        for key in ("repo", "manifests", "collected", "m", "runs", "lock", "home", "tmp"):
            self.dir[key] = os.path.join(self.root, key)
            os.makedirs(self.dir[key])
        self.ws = {r: os.path.join(self.root, "ws-" + r) for r in ("ck-test", "ck-code", "ck-mutant")}
        self.built = set()
        self.plan = os.path.join(self.root, "plan.json")
        self.record = os.path.join(self.root, "record.jsonl")
        self.stub = os.path.join(self.root, "stub.py")
        with open(self.stub, "w", encoding="utf-8") as f:
            f.write(STUB % {"python": sys.executable, "plan": self.plan, "record": self.record})
        os.chmod(self.stub, 0o755)

        roles_path = os.path.join(self.root, "roles.json")
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("SEP_", "CK_", "SB_", "GIT_", "PYTHON"))}
        env.update({
            "SEP_ROLES": roles_path,
            "SEP_GIT_DIR": os.path.join(self.dir["repo"], ".git"),
            "SEP_MANIFESTS": self.dir["manifests"],
            "SEP_COLLECTED": self.dir["collected"],
            "SEP_WS_ANY_DEST": "1",
            "CK_RUN_M": self.dir["m"],
            "CK_RUN_RUNS": self.dir["runs"],
            "SB_LOCK_DIR": self.dir["lock"],
            "CK_RUN_STUB": self.stub,
            "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": self.dir["home"],
            "TMPDIR": self.dir["tmp"],
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
        })
        self.env = env
        self._make_repo(large)
        self._make_roles(roles_path, deny_agent_sub)
        self.build("ck-test", ["--modify", LISTED])
        self.write(AGENT + "/Probe.kt", PROBE_SOURCE)

    def _git(self, *args):
        p = subprocess.run(["git", "-C", self.dir["repo"], "-c", "user.name=fx",
                            "-c", "user.email=fx@example.invalid", "-c", "commit.gpgsign=false",
                            *args], env=self.env, capture_output=True, timeout=TIMEOUT)
        check(p.returncode == 0, "fixture git %s failed: %s" % (args[0], short(p.stderr)))
        return p.stdout.decode().strip()

    def _make_repo(self, large):
        if large:
            body = "".join("    fun publicOp%02d(x: Int): Int = x\n" % i for i in range(22))
            body += "".join("    private fun hiddenStep%02d(x: Int): Int = x\n" % i for i in range(24))
            main = "package com.example.fx\n\nclass VaultFacade {\n%s}\n" % body
        else:
            main = "package com.example.fx\n\nclass VaultFacade {\n    fun publicOp00(x: Int): Int = x\n}\n"
        files = {
            "build.gradle.kts": "// fixture\n",
            "settings.gradle.kts": "// fixture\n",
            "gradle.properties": "# fixture\n",
            "gradlew": "#!/bin/sh\nexit 1\n",
            "app/build.gradle.kts": "// fixture\n",
            "app/src/main/java/com/example/fx/VaultFacade.kt": main,
            LISTED: LISTED_SOURCE,
            HIDDEN: HIDDEN_SOURCE,
        }
        for rel, text in files.items():
            path = os.path.join(self.dir["repo"], rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        os.chmod(os.path.join(self.dir["repo"], "gradlew"), 0o755)
        self._git("init", "-q")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", "fixture")
        self.rev = self._git("rev-parse", "HEAD")

    def _make_roles(self, roles_path, deny_agent_sub):
        common = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew",
                  "app/build.gradle.kts"]
        ws = self.ws["ck-test"]
        deny = [ws + "/app/src/main"]
        if deny_agent_sub:
            deny.append(ws + "/" + AGENT + "/denied")
        roles = {"ck-test": {
            "workspace": ws,
            "archive_paths": common + ["app/src/test"],
            "tools": ["Read", "Write"],
            "read_roots": [ws],
            "write_roots": [ws + "/app/src/test"],
            "deny": deny,
            "deny_write": [],
            "bash_forms": [],
            "hidden_reads": [ws + "/app/src/test"],
            "new_file_roots": [ws + "/" + AGENT],
            "modify_manifest": os.path.join(self.dir["manifests"], "ck-test.json"),
        }}
        for role in ("ck-code", "ck-mutant"):
            w = self.ws[role]
            roles[role] = {
                "workspace": w,
                "archive_paths": common + ["app/src/main"],
                "tools": ["Read", "Write"],
                "read_roots": [w],
                "write_roots": [w + "/app/src/main"],
                "deny": [w + "/app/src/test"],
                "deny_write": [],
                "bash_forms": [],
            }
        roles["ck-mutant"]["write_roots"] = [self.ws["ck-mutant"] + "/mutants/MUTANTS.json"]
        with open(roles_path, "w", encoding="utf-8") as f:
            json.dump({"roles": roles}, f, indent=1)

    def _program(self, rel, *args):
        # -B: -I ignores PYTHONDONTWRITEBYTECODE, and nothing may be written next to the programs.
        return subprocess.run([sys.executable, "-I", "-B", os.path.join(self.sut, rel), *args],
                              env=self.env, cwd=self.root, capture_output=True, timeout=TIMEOUT,
                              stdin=subprocess.DEVNULL)

    def build(self, role, extra=()):
        if role in self.built:
            return
        p = self._program("sb_ws.py", "build", role, "--rev", self.rev, *extra)
        check(p.returncode == 0, "fixture: sb_ws.py build %s exit %d: %s %s"
              % (role, p.returncode, short(p.stdout, 400), short(p.stderr, 600)))
        check(os.path.isdir(self.ws[role]), "fixture: build made no workspace for " + role)
        self.built.add(role)

    def write(self, rel, text, role="ck-test"):
        path = os.path.join(self.ws[role], rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def _record_count(self):
        try:
            with open(self.record, encoding="utf-8") as f:
                return sum(1 for _ in f)
        except FileNotFoundError:
            return 0

    def run(self, files=(), cmd=("test", "Probe"), success=False, role="ck-test",
            links=(), big=(), need_stub=True):
        with open(self.plan, "w", encoding="utf-8") as f:
            json.dump({"success": success, "files": list(files), "links": list(links),
                       "big": list(big)}, f)
        before_runs = set(os.listdir(self.dir["runs"]))
        before = self._record_count()
        p = self._program("runner/ck_run.py", role, *cmd)
        new = sorted(set(os.listdir(self.dir["runs"])) - before_runs)
        run_dir = os.path.join(self.dir["runs"], new[0]) if len(new) == 1 else None
        r = Run(p.returncode, p.stdout.decode("utf-8", "replace"),
                p.stderr.decode("utf-8", "replace"), run_dir, cmd)
        check("Traceback" not in r.err and "Traceback" not in r.out, "traceback: " + r.show())
        if need_stub:
            check(self._record_count() == before + 1, "the stub did not run once: " + r.show())
        return r


def ran(r, run=None, failed=None, skipped=0, nfail=None, rc=1):
    """Proof that the run happened and counted."""
    check(r.rc == rc, "exit status %s, expected %d: %s" % (r.rc, rc, r.show()))
    check(r.out.startswith("RUNNER "), "no RUNNER header: " + r.show())
    t = r.tests_lines()
    check(len(t) == 1, "expected exactly one TESTS: line, got %d: %s" % (len(t), r.show()))
    if run is not None:
        want = "TESTS: run %d, failed %d, skipped %d" % (run, failed, skipped)
        check(t[0] == want, "TESTS line %s, expected %r: %s" % (short(t[0]), want, r.show()))
    if nfail is not None:
        check(len(r.fail_lines()) == nfail, "expected %d FAIL lines, got %d: %s"
              % (nfail, len(r.fail_lines()), r.show()))


# ---------------------------------------------------------------- world cache

BASE = None
SUT = None
_worlds = {}


def world(label="large"):
    options = {"large": {}, "small": {"large": False}, "ext": {}, "deny": {"deny_agent_sub": True},
               "files": {}, "flood": {}, "other": {}}[label]
    if label not in _worlds:
        try:
            _worlds[label] = World(BASE, label, SUT, **options)
        except Exception as e:  # remembered, so each dependent case reports it
            _worlds[label] = Failure("fixture world %r unavailable: %s" % (label, e))
    if isinstance(_worlds[label], Exception):
        raise _worlds[label]
    return _worlds[label]


# ---------------------------------------------------------------- cases

CASES = []


def add(label, fn):
    CASES.append((label, fn))


def case(label):
    def deco(fn):
        add(label, fn)
        return fn
    return deco


def name_check(classname, testname, exp_class, exp_test, absent=(), label="large", cmd=("test", "Probe")):
    """The case under test next to the Probe > works control, in the same run."""
    w = world(label)
    r = w.run([(F_PROBE, suite(CONTROL, tc(classname, testname)))], cmd=cmd)
    ran(r, 2, 2, 0, 2)
    want = Counter([("Probe", "works"), (exp_class, exp_test)])
    check(Counter(r.pairs()) == want, "FAIL line names %s, expected %s: %s"
          % (short(r.pairs()), short(sorted(want.elements())), r.show()))
    for token in absent:
        check(token not in r.out and token not in r.err, "text %s appears: %s" % (short(token), r.show()))
    return r


def names(title, classname, testname, exp_class, exp_test, absent=(), **kw):
    add(title, lambda: name_check(classname, testname, exp_class, exp_test, absent, **kw))


W, WS = WITHHELD_NAME, WITHHELD_SUFFIX


@case("control: fixture runs and Probe > works is reported for test")
def _():
    r = world().run([(F_PROBE, suite(CONTROL))])
    ran(r, 1, 1, 0, 1)
    check(r.pairs() == [("Probe", "works")], r.show())


@case("control: large fixture has redaction lists (plain message is shown)")
def _():
    r = world().run([(F_PROBE, suite(tc(PROBE, "works", message="alpha beta")))])
    ran(r, 1, 1, 0, 1)
    check("alpha beta" in r.fail_lines()[0] and MSG_NO_LISTS not in r.out, r.show())


@case("control: small fixture has no redaction lists")
def _():
    r = world("small").run([(F_PROBE, suite(CONTROL))])
    ran(r, 1, 1, 0, 1)
    check(MSG_NO_LISTS in r.out, r.show())


# Statement 1
@case("S1 rules apply to every result file under test")
def _():
    r = world().run([(F_PROBE, suite(CONTROL)),
                     ("TEST-second.xml", suite(tc(PKG + "QzzOne", "qzzFirst"))),
                     ("TEST-third.xml", suite(tc(PKG + "QzzTwo", "qzzSecond")))])
    ran(r, 3, 3, 0, 3)
    check(Counter(r.pairs()) == Counter({("Probe", "works"): 1, (W, W): 2}), r.show())


names("S1 rules apply under test-all", PKG + "QzzOne", "qzzFirst", W, W,
      ("QzzOne", "qzzFirst"), cmd=("test-all",))


@case("S1 an <error> testcase follows the same rules")
def _():
    r = world().run([(F_PROBE, suite(CONTROL, tc(PKG + "QzzErr", "qzzErrName", kind="error")))])
    ran(r, 2, 2, 0, 2)
    check(Counter(r.pairs()) == Counter([("Probe", "works"), (W, W)]), r.show())


# Statement 2
MUTANT_ID = "M1"
MUTANTS = [{
    "id": MUTANT_ID,
    "description": "synthetic off-by-one",
    "expected_effect": "publicOp00 returns one more than its input",
    "edits": [{"file": "app/src/main/java/com/example/fx/VaultFacade.kt",
               "old": "fun publicOp00(x: Int): Int = x",
               "new": "fun publicOp00(x: Int): Int = x + 1"}],
}]


def other_role(role, cmd):
    """Neither role has a test command, so only its compile report can be exercised."""
    w = world("other")
    w.build(role)
    if role == "ck-mutant":
        w.write("mutants/MUTANTS.json", json.dumps(MUTANTS, indent=1), role=role)
    r = w.run(cmd=cmd, success=True, role=role)  # also checks that the stub ran exactly once
    with open(w.record, encoding="utf-8") as f:
        argv = json.loads(f.read().splitlines()[-1])
    check(argv[:2] == [role, "compile"], "stub argv %s: %s" % (short(argv), r.show()))
    check(r.rc == 0 and r.out.strip(), "no successful report: " + r.show())
    check(not r.tests_lines() and not r.fail_lines() and UNREADABLE_LINE not in r.out, r.show())
    check(W not in r.out and WS not in r.out, "withheld text for %s: %s" % (role, r.show()))


add("S2 ck-code compile report has no H10 texts or test lines",
    lambda: other_role("ck-code", ("compile",)))
add("S2 ck-mutant compile report has no H10 texts or test lines",
    lambda: other_role("ck-mutant", ("compile", MUTANT_ID)))


@case("S2 compile report has no test lines")
def _():
    r = world().run(cmd=("compile",), success=True)
    check(r.rc == 0 and r.out.startswith("RUNNER ") and "BUILD SUCCESSFUL" in r.out, r.show())
    check(not r.tests_lines() and not r.fail_lines() and UNREADABLE_LINE not in r.out, r.show())


# Statements 3 and 19
@case("S3 names of passing and skipped tests are not printed")
def _():
    r = world().run([(F_PROBE, suite(CONTROL, tc(PROBE, "qzPassingName", kind="pass"),
                                     tc(PROBE, "qzSkippedName", kind="skip")))])
    ran(r, nfail=1)
    check(re.fullmatch(r"TESTS: run [23], failed 1, skipped 1", r.tests_lines()[0]), r.show())
    check(r.pairs() == [("Probe", "works")], r.show())
    check("qzPassingName" not in r.out and "qzSkippedName" not in r.out, r.show())


# Statements 4 and 5
names("S4 allowed class part is shown", PKG + "QzAllowedSuite", "works", "QzAllowedSuite", "works")
names("S4 only the text after the last dot is the class part", "qzzpkg.deeper.QzAllowedSuite", "works",
      "QzAllowedSuite", "works", ("qzzpkg",))
names("S4 classname without a dot", "QzAllowedSuite", "works", "QzAllowedSuite", "works")
names("S4 nested Outer$Inner is shown", PKG + "Outer$Inner", "works", "Outer$Inner", "works")
names("S4 class part from a --modify file is shown", "com.example.QzListedSuite", "qzListedMethod",
      "QzListedSuite", "qzListedMethod")
names("S4 class part of 200 characters is shown", PKG + LONG_OK, "works", LONG_OK, "works")
names("S5 class part of 201 characters is withheld", PKG + LONG_BAD, "works", W, "works", (LONG_BAD,))
names("S5 nested class part over 200 characters is withheld", PKG + HALF_A + "$" + HALF_B, "works",
      W, "works", (HALF_A, HALF_B))
names("S5 unknown class part is withheld", PKG + "QzzUnknownCls", "works", W, "works", ("QzzUnknownCls",))
names("S5 nested with one unknown piece is withheld", PKG + "Outer$QzzNoPiece", "works", W, "works",
      ("QzzNoPiece", "Outer$"))
for _bad in ("Outer$", "$Inner", "Outer$$Inner"):
    names("S5 nested with an empty piece is withheld: " + _bad, PKG + _bad, "works", W, "works", (_bad,))

# Statement 6
names("S6 head from a comment is shown", PROBE, "qzCommentName", "Probe", "qzCommentName")
names("S6 head from a string is shown", PROBE, "qzStringName", "Probe", "qzStringName")
names("S6 backtick name is shown", PROBE, "returns null when empty", "Probe", "returns null when empty")
names("S6 head of 200 characters is shown", PROBE, LONG_OK, "Probe", LONG_OK)
names("S6 backtick head of 200 characters is shown", PROBE, LONG_TICK_OK, "Probe", LONG_TICK_OK)
names("S6 head of 201 characters is withheld", PROBE, LONG_BAD, "Probe", W, (LONG_BAD,))
names("S6 backtick head of 201 characters is withheld", PROBE, LONG_TICK_BAD, "Probe", W, (LONG_TICK_BAD,))
names("S6 unknown head is withheld", PROBE, "qzzUnknownName", "Probe", W, ("qzzUnknownName",))
names("S6 unknown sentence is withheld", PROBE, "qzz never typed words", "Probe", W,
      ("qzz never typed",))
names("S6 part of an identifier is withheld", PROBE, "qzCommentNam", "Probe", W)
names("S6 other letter case is withheld", PROBE, "QZCOMMENTNAME", "Probe", W, ("QZCOMMENTNAME",))
names("S6 two allowed words outside backticks are withheld together", PROBE, "works works", "Probe", W,
      ("works works",))
names("S6 digit-led word is not one name", PROBE, "9qzlives", "Probe", W, ("9qzlives",))
names("S6 text split over two lines between backticks is withheld", PROBE,
      "qz split across", "Probe", W, ("qz split across",))
names("S6 empty head is withheld", PROBE, "", "Probe", W)
names("S6 empty head before an index is withheld", PROBE, "[0]", "Probe", W + "[0]")
names("S6 fixed name initializationError is shown", PROBE, "initializationError",
      "Probe", "initializationError")
names("S6 fixed name classMethod is shown", PROBE, "classMethod", "Probe", "classMethod")
names("S6 head from a --modify file is shown", PROBE, "qzListedMethod", "Probe", "qzListedMethod")

# Statements 7 and 8
for _sfx in ("[0]", "[7]", "[007]", "[1234567890]"):
    names("S7 index suffix shown: " + _sfx, PROBE, "works" + _sfx, "Probe", "works" + _sfx)
for _desc, _sfx in (
        ("empty brackets", "[]"), ("11 digits", "[12345678901]"), ("text", "[qzzParam]"),
        ("allowed word", "[qzCommentName]"), ("space before digit", "[ 1]"), ("negative", "[-1]"),
        ("Arabic-Indic digit", "[١]"), ("fullwidth digit", "[１]"),
        ("superscript digit", "[²]"), ("unclosed", "[1"), ("two groups", "[1][2]"),
        ("trailing text", "[1] qzzTail"), ("trailing line feed", "[1]\n"),
        ("index and label", "[1: qzzLabel]")):
    names("S8 suffix withheld: " + _desc, PROBE, "works" + _sfx, "Probe", "works" + WS,
          (_sfx.rstrip("\n"),) if len(_sfx.rstrip("\n")) > 3 else ())

# Statement 9
names("S9 withheld head keeps an index suffix", PROBE, "qzzUnknownName[3]", "Probe", W + "[3]",
      ("qzzUnknownName",))
names("S9 shown head with a withheld suffix", PROBE, "qzCommentName[qzzParam]",
      "Probe", "qzCommentName" + WS, ("qzzParam",))
names("S9 head and suffix both withheld", PROBE, "qzzUnknownName[qzzParam]", "Probe", W + WS,
      ("qzzUnknownName", "qzzParam"))
names("S9 withheld class does not affect the test part", PKG + "QzzUnknownCls", "works[2]", W, "works[2]",
      ("QzzUnknownCls",))

# Statement 10
for _lab in ("large", "small"):
    names("S10 allowed names shown (%s fixture)" % _lab, PKG + "Outer$Inner", "qzCommentName[4]",
          "Outer$Inner", "qzCommentName[4]", label=_lab)
    names("S10 unknown names withheld (%s fixture)" % _lab, PKG + "QzzUnknownCls", "qzzUnknownName[qzzParam]",
          W, W + WS, ("QzzUnknownCls", "qzzUnknownName", "qzzParam"), label=_lab)

# Statement 11
names("S11 typed private production name is shown", PROBE, "hiddenStep00", "Probe", "hiddenStep00")
names("S11 typed sheet name is shown", PROBE, "publicOp01", "Probe", "publicOp01")
names("S11 untyped private production name is withheld", PROBE, "hiddenStep07", "Probe", W,
      ("hiddenStep07",))
names("S11 untyped sheet name is withheld", PROBE, "publicOp07", "Probe", W, ("publicOp07",))
names("S11 untyped production class name is withheld", "com.example.fx.VaultFacade", "works", W, "works",
      ("VaultFacade",))


# Statement 12
def hidden_check(classname, testname, exp_class, exp_test, tokens, cmd):
    w = world()
    with open(os.path.join(w.ws["ck-test"], HIDDEN), "rb") as f:
        check(b"qzHiddenMethod" in f.read(), "fixture: hidden file is not in the workspace")
    r = name_check(classname, testname, exp_class, exp_test, tokens, cmd=cmd)
    check(r.run_dir is not None, "no single new run folder: " + r.show())
    with open(os.path.join(r.run_dir, "results", F_PROBE), encoding="utf-8") as f:
        xml = f.read()
    check(all(esc(t) in xml for t in tokens), "unfiltered XML lacks the hidden name (case did not run)")


for _cmd in (("test", "Probe"), ("test-all",)):
    add("S12 names of a hidden test file are withheld (%s)" % _cmd[0],
        lambda c=_cmd: hidden_check("com.example.QzHiddenSuite", "qzHiddenMethod", W, W,
                                    ("QzHiddenSuite", "qzHiddenMethod"), c))
    add("S12 comment word and backtick name of a hidden file are withheld (%s)" % _cmd[0],
        lambda c=_cmd: hidden_check(PKG + "qzHiddenWord", "qz hidden sentence", W, W,
                                    ("qzHiddenWord", "qz hidden sentence"), c))
names("S12 nested allowed$hidden is withheld", "com.example.QzListedSuite$QzHiddenSuite", "works",
      W, "works", ("QzHiddenSuite",))


@case("S12 name only in a new file outside the agent folder is withheld")
def _():
    w = world("files")
    path = w.write(OUTSIDE + "/Stray.kt", "// qzStrayName\n")
    try:
        name_check(PROBE, "qzStrayName", "Probe", W, ("qzStrayName",), label="files")
    finally:
        os.remove(path)


@case("control: S12 agent-folder file is read in the deny fixture")
def _():
    w = world("deny")
    w.write(AGENT + "/More.kt", "// qzOpenName\n")
    w.write(AGENT + "/denied/Secret.kt", "// qzDeniedName\n")
    name_check(PROBE, "qzOpenName", "Probe", "qzOpenName", label="deny")


@case("S12 (Terms) a file under a deny path is not a readable source")
def _():
    w = world("deny")
    w.write(AGENT + "/denied/Secret.kt", "// qzDeniedName\n")
    name_check(PROBE, "qzDeniedName", "Probe", W, ("qzDeniedName",), label="deny")


def ext_check(rel, token, shown):
    w = world("ext")
    w.write(rel, "// %s\n" % token)
    name_check(PROBE, token, "Probe", token if shown else W, () if shown else (token,), label="ext")


for _i, _ext in enumerate(("kt", "java", "kts", "KT", "Java", "KtS")):
    add("S6 (Terms) names from a .%s agent file are shown" % _ext,
        lambda i=_i, e=_ext: ext_check("%s/Extra%d.%s" % (AGENT, i, e), "qzExtName%d" % i, True))
add("S6 (Terms) names from a nested agent subfolder are shown",
    lambda: ext_check(AGENT + "/sub/Deep.kt", "qzDeepName", True))
for _i, _ext in enumerate(("txt", "md", "ktx", "kt.bak")):
    add("S6 (Terms) names from a .%s file are withheld" % _ext,
        lambda i=_i, e=_ext: ext_check("%s/Other%d.%s" % (AGENT, i, e), "qzNonSource%d" % i, False))


@case("S6 (Terms) a name the agent adds to a --modify file is shown")
def _():
    w = world("ext")
    w.write(LISTED, LISTED_SOURCE + "// qzAddedToListed\n")
    name_check(PROBE, "qzAddedToListed", "Probe", "qzAddedToListed", label="ext")


# Statements 13, 14, 15
FORGED = "TESTS: run 99, failed 0, skipped 0"
BAD_ORDINALS = set(range(0, 9)) | set(range(9, 32)) | set(range(127, 160)) | {0x2028, 0x2029}
BAD_ORDINALS.discard(10)  # line feeds only end lines; a stray one shows up in the line count
XML_CHARS = [("tab", "\t"), ("line feed", "\n"), ("carriage return", "\r"), ("CR LF", "\r\n"),
             ("U+007F", "\x7f"), ("U+0080", "\x80"), ("U+0085", "\x85"), ("U+009F", "\x9f"),
             ("all C1", "".join(map(chr, range(0x80, 0xA0)))),
             ("U+2028", " "), ("U+2029", " ")]


def no_bad_chars(r):
    for n, line in enumerate(r.out.split("\n"), 1):
        bad = sorted({"U+%04X" % ord(c) for c in line if ord(c) in BAD_ORDINALS})
        check(not bad, "report line %d has %s: %s" % (n, ",".join(bad), short(line)))


def indented(r):
    for line in r.out.splitlines():
        s = line.lstrip()
        if s.startswith("FAIL "):
            check(line.startswith("  FAIL "), "bad FAIL indent: " + short(line))
        if s.startswith(("at: ", "causes: ", "omitted frames: ")):
            check(re.match(r" {6}\S", line), "bad at/causes/omitted indent: " + short(line))


def one_forged_free_tests_line(r, want):
    check(r.tests_lines() == [want], "TESTS lines %s, expected [%r]: %s"
          % (short(r.tests_lines()), want, r.show()))


_injected = {}


def inject_run(sep, where):
    """where: which result-text positions get sep. Others stay plain. Cached per input."""
    if (sep, where) in _injected:
        return _injected[(sep, where)]

    def s(position, a, b):
        return a + (sep if position in where else " ") + b
    message = s("message", "alpha", "beta") + s("message", "", FORGED) + s("message", "", "  FAIL x > y: z")
    body = ("java.lang.AssertionError: boom\n"
            "\tat com.example.agent.Probe.works(Probe.kt:5)\n"
            "Caused by: java.lang.IllegalStateException: " + s("cause", "gamma", "delta") + "\n"
            "\tat com.example.agent.Probe.works(Probe.kt:6)\n")
    cases = [CONTROL,
             tc(s("class", PKG + "qzzk", FORGED), "works", message="qzmsg plain"),
             tc(PROBE, s("name", "qzzn", FORGED)),
             tc(PROBE, s("name", "works[1", FORGED + "]")),
             tc(PROBE, "works[2]", message=message),
             tc(PROBE, "works[3]", message="boom", body=body)]
    _injected[(sep, where)] = world().run([(F_PROBE, suite(*cases))])
    return _injected[(sep, where)]


POSITIONS = ("class", "name", "message", "cause")


def harmless(width):
    # Each bad character becomes one space, so the harmless twin uses `width` spaces.
    return inject_run(" " * width, POSITIONS)


@case("control: injection run with harmless text has TESTS, FAIL, at and Caused by lines")
def _():
    r = harmless(1)
    ran(r, 6, 6, 0, 6)
    check(any(x.startswith("      at: ") and x != "      at: -" for x in r.lines), "no at row: " + r.show())
    check(any(x.startswith("      causes: ") and x != "      causes: -" for x in r.lines), "no causes row: " + r.show())
    check(any("alpha beta" in x for x in r.fail_lines()), "plain message not shown: " + r.show())


def char_case(ch, position, stmt):
    r = inject_run(ch, (position,))
    if stmt == 13:
        one_forged_free_tests_line(r, "TESTS: run 6, failed 6, skipped 0")
        ran(r, 6, 6, 0, 6)
    elif stmt == 14:
        ran(r, nfail=6)
        no_bad_chars(r)
    else:
        base = harmless(len(ch))
        ran(base, 6, 6, 0, 6)
        check(len(r.out.splitlines()) == len(base.out.splitlines()),
              "%d lines by splitlines, harmless run has %d: %s"
              % (len(r.out.splitlines()), len(base.out.splitlines()), r.show()))
        indented(r)


for _desc, _ch in XML_CHARS:
    for _pos in POSITIONS:
        for _stmt in (13, 14, 15):
            add("S%d %s in result %s" % (_stmt, _desc, _pos),
                lambda c=_ch, p=_pos, s=_stmt: char_case(c, p, s))


def message_equivalence(ch):
    def one(message):
        r = world().run([(F_PROBE, suite(tc(PROBE, "works", message=message)))])
        ran(r, 1, 1, 0, 1)
        return norm(r.fail_lines()[0]), r
    want, _r = one("alpha" + " " * len(ch) + "beta")
    got, r = one("alpha" + ch + "beta")
    check(got == want, "FAIL line %s, with spaces it is %s: %s" % (short(got), short(want), r.show()))


for _desc, _ch in XML_CHARS:
    add("S14 %s in a message becomes one space per character, before cleaning" % _desc,
        lambda c=_ch: message_equivalence(c))


@case("S14 a private name next to a control character in a message is still hidden")
def _():
    r = world().run([(F_PROBE, suite(CONTROL, tc(PROBE, "works[1]",
                                                 message="boom\x85hiddenStep05 now")))])
    ran(r, 2, 2, 0, 2)
    no_bad_chars(r)
    check("hiddenStep05" not in r.out, r.show())


FILE_CHARS = ["\x01", "\x08", "\t", "\n", "\x0b", "\x0c", "\r", "\x1c", "\x1d", "\x1e", "\x1f",
              "\x7f", "\x85", "\x9f", " ", " "]
_file_runs = None


def file_runs():
    """(harmless run, hostile run): new files outside the agent folder, shown as rejected."""
    global _file_runs
    if _file_runs is None:
        w = world("files")

        def one(hostile):
            made = []
            try:
                for i, ch in enumerate(FILE_CHARS):
                    made.append(w.write("%s/qzfile%02dA%sB.kt" % (OUTSIDE, i, ch if hostile else " "), "//\n"))
                sep = "\n" if hostile else " "
                made.append(w.write("%s/qzforge%s%s%s.kt" % (OUTSIDE, sep, FORGED, sep), "//\n"))
                return w.run([(F_PROBE, suite(CONTROL))])
            finally:
                for p in made:
                    os.remove(p)
        _file_runs = (one(False), one(True))
    return _file_runs


@case("control: new files outside the agent folder appear as rejected: lines")
def _():
    base, _h = file_runs()
    ran(base, 1, 1, 0, 1)
    listed = [x for x in base.lines if x.startswith("  rejected: ") and "qz" in x]
    check(len(listed) == len(FILE_CHARS) + 1, "%d rejected lines: %s" % (len(listed), base.show()))


@case("S13 a file name cannot forge a TESTS: line")
def _():
    base, r = file_runs()
    check("qzforge" in r.out, "forging file not reported, case did not run: " + r.show())
    one_forged_free_tests_line(r, "TESTS: run 1, failed 1, skipped 0")


@case("S14 file names in rejected: lines have controls replaced by one space")
def _():
    base, r = file_runs()
    ran(r, 1, 1, 0, 1)
    no_bad_chars(r)
    missing = ["U+%04X" % ord(c) for i, c in enumerate(FILE_CHARS)
               if "qzfile%02dA B.kt" % i not in r.out]
    check(not missing, "not shown with one space for %s: %s" % (missing, r.show()))


@case("S15 hostile file names do not change the line count")
def _():
    base, r = file_runs()
    ran(base, 1, 1, 0, 1)
    check("qzfile00A" in r.out, "case did not run: " + r.show())
    check(len(r.out.splitlines()) == len(base.out.splitlines()),
          "%d lines, harmless %d: %s" % (len(r.out.splitlines()), len(base.out.splitlines()), r.show()))


@case("S13 200 rejected changes do not remove the TESTS: line")
def _():
    w = world("flood")
    for i in range(200):
        w.write("%s/QzFlood%03d.kt" % (OUTSIDE, i), "//\n")
    r = w.run([(F_PROBE, suite(CONTROL))])
    m = re.search(r"(\d+) rejected change", r.out)
    check(m and int(m.group(1)) >= 200, "fixture: fewer than 200 rejected changes: " + r.show())
    one_forged_free_tests_line(r, "TESTS: run 1, failed 1, skipped 0")


def many(classname, testname, n=200):
    return world().run([(F_PROBE, suite(*[tc(classname, testname) for _i in range(n)]))])


@case("S13 many failures do not remove the TESTS: line; existing caps hold")
def _():
    r = many(PROBE, "works")
    one_forged_free_tests_line(r, "TESTS: run 200, failed 200, skipped 0")
    ran(r)
    detail = [x for x in r.lines if x.startswith(("  FAIL ", "      at: ", "      causes: ", "      omitted frames: "))]
    check(0 < len(detail) <= 120 and len(r.lines) <= 160,
          "%d detail lines, %d lines" % (len(detail), len(r.lines)))


@case("S19 withholding does not change the number of FAIL lines under the cap")
def _():
    a = many(PROBE, "works")
    b = many(PKG + "QzzUnknownCls", "qzzUnknownName")
    ran(a, 200, 200, 0)
    ran(b, 200, 200, 0)
    check(a.fail_lines() and len(a.fail_lines()) == len(b.fail_lines()),
          "%d allowed vs %d withheld" % (len(a.fail_lines()), len(b.fail_lines())))
    check("QzzUnknownCls" not in b.out and "qzzUnknownName" not in b.out, b.show())


@case("S19 withholding keeps counts, FAIL lines and exit status")
def _():
    def one(cls, name):
        return world().run([(F_PROBE, suite(CONTROL, tc(cls, name), tc(cls, name, kind="error"),
                                            tc(cls, name, kind="pass"), tc(cls, name, kind="skip")))])
    a = one(PROBE, "qzCommentName")
    b = one(PKG + "QzzUnknownCls", "qzzUnknownName")
    ran(a, nfail=3)
    ran(b, nfail=3)
    check(a.tests_lines() == b.tests_lines() and ", failed 3, skipped 1" in b.tests_lines()[0],
          "%s vs %s" % (a.tests_lines(), b.tests_lines()))
    check(b.pairs().count((W, W)) == 2 and "qzzUnknownName" not in b.out, b.show())


# Statement 16
@case("S16 the same result files give the same report")
def _():
    files = [(F_PROBE, suite(CONTROL)),
             ("TEST-b.xml", suite(tc(PKG + "QzzUnknownCls", "qzzUnknownName[qzzParam]"))),
             ("TEST-a.xml", suite(tc(PKG + "QzAllowedSuite", "qzCommentName[1]", message="alpha beta")))]
    first = world().run(files)
    second = world().run(list(reversed(files)))  # same files, written in the other order
    ran(first, 3, 3, 0, 3)
    check(norm(first.out) == norm(second.out), "reports differ: %s / %s" % (short(first.out), short(second.out)))


# Statement 17
GOOD = suite(CONTROL, tc(PKG + "QzzUnknownCls", "qzzUnknownName"))
MALFORMED = {
    "C0 control reference": '<testsuite name="x"><testcase name="qzzBroken&#7;" classname="x.Y"/></testsuite>',
    "truncated mid-tag": '<testsuite name="x"><testcase name="qzzBroken" classn',
    "empty file": "",
}
LEAKS = (r"Traceback", r"ParseError", r"not well-formed", r"unclosed token", r"no element found",
         r"invalid character", r"\bline \d", r"\bcolumn\b", r"\.xml\b", r"results/", r"qzzBroken")


def unreadable(bad_name, content, cmd, success):
    w = world()
    r = w.run([(F_PROBE, GOOD), (bad_name, content)], cmd=cmd, success=success)
    rc = 0 if success else 1
    check(r.rc == rc, "exit %s, expected %d: %s" % (r.rc, rc, r.show()))
    check(r.out.startswith("RUNNER ") and ("BUILD SUCCESSFUL" if success else "BUILD FAILED") in r.out,
          "run did not happen: " + r.show())
    check(r.lines.count(UNREADABLE_LINE) == 1, "unreadable line missing: " + r.show())
    for line in r.out.splitlines():
        check(not line.startswith("TESTS:"), "TESTS line present: " + r.show())
        check(not line.lstrip().startswith(("FAIL ", "at ", "at: ", "Caused by:", "causes: ", "omitted frames: ")), "detail line present: " + r.show())
    both = r.out + "\n" + r.err
    for pat in LEAKS + (re.escape(BASE),):
        check(not re.search(pat, both), "parser or path text matches %r: %s" % (pat, r.show()))


@case("control: S17 the good file alone is counted")
def _():
    r = world().run([(F_PROBE, GOOD)])
    ran(r, 2, 2, 0, 2)
    check(UNREADABLE_LINE not in r.out, r.show())


for _desc, _content in MALFORMED.items():
    for _cmd in (("test", "Probe"), ("test-all",)):
        add("S17 %s, build failed (%s)" % (_desc, _cmd[0]),
            lambda x=_content, c=_cmd: unreadable("TEST-zlast.xml", x, c, False))
    add("S17 %s, build successful, bad file sorts first" % _desc,
        lambda x=_content: unreadable("TEST-0first.xml", x, ("test", "Probe"), True))


# Statement 18
def ignored(**kw):
    extra = kw.pop("files", [])
    r = world().run([(F_PROBE, suite(CONTROL))] + extra, **kw)
    ran(r, 1, 1, 0, 1)
    check(r.pairs() == [("Probe", "works")] and UNREADABLE_LINE not in r.out, r.show())


BROKEN = MALFORMED["truncated mid-tag"]
EXTRA_GOOD = suite(tc(PKG + "QzzIgnored", "qzzIgnoredName"))
add("S18 malformed file with a space in its name is ignored",
    lambda: ignored(files=[("TEST-bad name.xml", BROKEN)]))
add("S18 malformed file not named TEST-*.xml is ignored",
    lambda: ignored(files=[("other.xml", BROKEN)]))
add("S18 valid file with a rule-breaking name is not counted",
    lambda: ignored(files=[("TEST-bad name.xml", EXTRA_GOOD)]))
add("S18 linked result file is ignored", lambda: ignored(links=[("TEST-link.xml", BROKEN)]))
add("S18 oversize result file is ignored", lambda: ignored(big=[("TEST-big.xml", EXTRA_GOOD)]))


# Statement 20
@case("S20 a private name in a message is still redacted or the message withheld")
def _():
    r = world().run([(F_PROBE, suite(CONTROL, tc(PROBE, "works[1]", message="boom hiddenStep03 now")))])
    ran(r, 2, 2, 0, 2)
    check("hiddenStep03" not in r.out, r.show())
    line = [x for x in r.fail_lines() if "works[1]" in x]
    check(len(line) == 1 and (INTERNAL_TOKEN in line[0] or MSG_WITHHELD_REF in line[0]), r.show())


@case("S20 visible frame and Caused by are printed; hidden-file frame is omitted")
def _():
    body = ("java.lang.AssertionError: boom\n"
            "\tat com.example.QzHiddenSuite.qzHiddenMethod(HiddenQzTest.kt:6)\n"
            "\tat com.example.agent.Probe.works(Probe.kt:5)\n"
            "Caused by: java.lang.IllegalStateException: gamma delta\n")
    r = world().run([(F_PROBE, suite(tc(PROBE, "works", message="boom", body=body)))])
    ran(r, 1, 1, 0, 1)
    check("      at: Probe.kt:5" in r.lines, r.show())
    check(any(x.startswith("      causes: ") and x != "      causes: -" for x in r.lines), r.show())
    check("HiddenQzTest" not in r.out, r.show())


# Statement 21
@case("S21 the run folder keeps the unfiltered XML byte for byte")
def _():
    xml = suite(CONTROL, tc(PKG + "QzzUnknownCls", "qzzUnknownName[qzzParam]", message="a\x85b"))
    r = world().run([(F_PROBE, xml)])
    ran(r, 2, 2, 0, 2)
    check(r.run_dir is not None, "no single new run folder")
    with open(os.path.join(r.run_dir, "results", F_PROBE), "rb") as f:
        check(f.read() == xml.encode("utf-8"), "XML in the run folder differs")


# Statement 22
@case("S22 test <hidden class> reports like test <missing class>")
def _():
    def one(name):
        r = world().run(cmd=("test", name), success=False, need_stub=False)
        check(r.out.startswith("RUNNER ") or r.rc == 3, "no report: " + r.show())
        return r.rc, norm(r.out).replace(name, "CLASS"), norm(r.err).replace(name, "CLASS")
    a = one("QzHiddenSuite")
    b = one("QzNoSuchSuite")
    check(a == b, "differ: %s / %s" % (short(a), short(b)))


# ---------------------------------------------------------------- main

def remove_tree(path):
    for dirpath, dirnames, _files in os.walk(path):
        for d in [dirpath] + [os.path.join(dirpath, x) for x in dirnames]:
            if not os.path.islink(d):
                try:
                    os.chmod(d, os.stat(d).st_mode | stat.S_IRWXU)
                except OSError:
                    pass
    shutil.rmtree(path, ignore_errors=True)
    if os.path.exists(path):
        print("WARNING: could not remove " + path)


def main():
    global BASE, SUT
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except AttributeError:
        pass
    sut = os.environ.get("SEP_UNDER_TEST")
    setup_error = None
    if not sut:
        setup_error = "SEP_UNDER_TEST is not set"
    else:
        SUT = os.path.abspath(sut)
        for rel in ("sb_ws.py", "runner/ck_run.py"):
            if not os.path.isfile(os.path.join(SUT, rel)):
                setup_error = "SEP_UNDER_TEST has no " + rel
    passed = 0
    BASE = os.path.realpath(tempfile.mkdtemp(prefix="h10blind-"))
    try:
        for label, fn in CASES:
            try:
                check(setup_error is None, setup_error)
                fn()
            except Failure as e:
                print("FAIL %s -- %s" % (label, str(e).replace("\n", " ")), flush=True)
            except Exception as e:
                where = traceback.extract_tb(e.__traceback__)[-1]
                print("FAIL %s -- test could not run: %s (test line %s)"
                      % (label, short("%s: %s" % (type(e).__name__, e)), where.lineno), flush=True)
            else:
                passed += 1
                print("PASS " + label, flush=True)
    finally:
        remove_tree(BASE)
    print("TOTAL passed %d / %d" % (passed, len(CASES)))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())

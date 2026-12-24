#!/usr/bin/env python3
"""H12 sheet 4: H10 compatibility on the TEXT, RECORD and MIXED paths, path invariants, copy-over, task check.

Blind suite (written from SHEET.md, INTERFACE.md, CONTRACT.md and the H10 documents only).
Programs are located ONLY through SEP_UNDER_TEST (the `sep` folder). Python 3 standard library only.
Every case prints PASS or FAIL and a name that starts with the statement id of the sheet; the last line is
`TOTAL passed X / Y`; the exit code is 0 only when every case passed. Nothing is skipped silently.
"""
import base64
import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

SEP = os.environ.get("SEP_UNDER_TEST", "")
PY = sys.executable or "python3"
CLS = "com.example.agent.Probe"
HID_CLS = "com.example.HiddenSuite"
TASK = ":app:testDebugUnitTest"
LIMIT = 8388608          # 8 MiB, owner-approved (INTERFACE.md)
JSON_NAME = "ck-failures.json"
DENIED = "hiddenStep"    # stem of the denied (private) function names hiddenStep00..23 of the fixture VaultFacade


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


# ------------------------------------------------------------------ the case registry
CASES = []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


# ------------------------------------------------------------------ fixture model (XML like Gradle's, trace like printStackTrace)
def esc_attr(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            .replace("\r", "&#13;").replace("\n", "&#10;").replace("\t", "&#9;"))


def esc_text(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\r", "&#13;")


def fr(c, m, f, l):
    return (c, m, f, l)


def vf(l, m="works"):
    """A frame in the agent's own readable file Probe.kt."""
    return fr(CLS, m, "Probe.kt", l)


def hf(l):
    """A frame in HiddenSuite.kt: exists in the workspace, the role cannot read it."""
    return fr(HID_CLS, "hid", "HiddenSuite.kt", l)


def ex(type_, msg, frames, cause=None, supp=()):
    return {"type": type_, "msg": msg, "frames": list(frames), "cause": cause, "supp": list(supp)}


def common(frs, enc):
    if enc is None:
        return 0
    m, n = len(frs) - 1, len(enc) - 1
    while m >= 0 and n >= 0 and frs[m] == enc[n]:
        m -= 1
        n -= 1
    return len(frs) - 1 - m


def frame_txt(c, m, f, l):
    if l == -2:
        loc = "Native Method"
    elif l < 0:
        loc = f
    else:
        loc = "%s:%d" % (f, l)
    return "%s.%s(%s)" % (c, m, loc)


def to_string(n):
    return n["type"] + (": " + n["msg"] if n["msg"] is not None else "")


def trace(n, enc=None, indent="", cap=""):
    out = [indent + cap + to_string(n)]
    c = common(n["frames"], enc)
    own = n["frames"][:len(n["frames"]) - c]
    out += ["%s\tat %s" % (indent, frame_txt(*f)) for f in own]
    if c:
        out.append("%s\t... %d more" % (indent, c))
    for s in n["supp"]:
        out.append(trace(s, n["frames"], indent + "\t", "Suppressed: "))
    if n["cause"]:
        out.append(trace(n["cause"], n["frames"], indent, "Caused by: "))
    return "\n".join(out)


def testcase_xml(name, top, cls=CLS, msg_attr=None, body=None, type_attr=None):
    m = to_string(top) if msg_attr is None else msg_attr
    return ('<testcase name="%s" classname="%s" time="0.01"><failure message="%s" type="%s">%s\n</failure></testcase>'
            % (esc_attr(name), cls, esc_attr(m), type_attr or top["type"], esc_text(trace(top) if body is None else body)))


def suite_xml(cls, cases):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="%s" tests="%d" failures="%d">%s</testsuite>\n'
            % (cls, len(cases), len(cases), "".join(cases)))


def norm_lf(s):
    return re.sub(r"\r\n|\r", "\n", s)


def digest(s):
    b = norm_lf(s).encode("utf-8")
    return len(b), hashlib.sha256(b).hexdigest()


def text_fields(key, s, d):
    if s is None:
        d[key] = None
        return d
    n, h = digest(s)
    d[key] = norm_lf(s)[:8000]
    d[key + "_len"] = n
    d[key + "_sha"] = h
    return d


def jnode(n, enc=None, partial=False, frames_total=None, keep=None):
    frs = n["frames"] if keep is None else n["frames"][:keep]
    d = {"type": n["type"],
         "frames": [{"c": a, "m": b, "f": f, "l": l} for a, b, f, l in frs],
         "frames_total": len(n["frames"]) if frames_total is None else frames_total,
         "in_common": common(n["frames"], enc), "suppressed_total": len(n["supp"]), "partial": partial,
         "cause": jnode(n["cause"], n["frames"]) if n["cause"] else None,
         "suppressed": [jnode(s, n["frames"]) for s in n["supp"]]}
    return text_fields("message", n["msg"], d)


def jfailure(n, dtype=None, dmsg="same", ts=True, xm=True, **kw):
    f = {"dtype": dtype or n["type"]}
    dm = n["msg"] if dmsg == "same" else dmsg
    text_fields("dmsg", dm, f)
    text_fields("xm", (f["dtype"] + (": " + dm if dm is not None else "")) if xm is True else xm, f)
    text_fields("ts", to_string(n) if ts is True else ts, f)
    f["top"] = jnode(n, **kw)
    return f


def jrecord(name, fails, kind="test", cls=CLS):
    return {"kind": kind, "class": cls, "test": name, "failures": fails}


def jdoc(records, **kw):
    d = {"v": 2, "task": TASK, "complete": True, "records": records}
    d.update(kw)
    return d


class Fx:
    """One failed test: the model for the XML (x) and the model for the record (j, default the same)."""

    def __init__(self, name, x, j=None, cls=CLS, kind="test", fkw=None, xml_kw=None):
        self.name, self.x, self.j, self.cls, self.kind = name, x, (x if j is None else j), cls, kind
        self.fkw = fkw or {}
        self.xml_kw = xml_kw or {}

    def xml(self):
        return testcase_xml(self.name, self.x, self.cls, **self.xml_kw)

    def rec(self):
        return jrecord(self.name, [jfailure(self.j, **self.fkw)], kind=self.kind, cls=self.cls)


def xml_files(fxs):
    by = {}
    for f in fxs:
        by.setdefault(f.cls, []).append(f.xml())
    return {"TEST-%s.xml" % cls: suite_xml(cls, cs) for cls, cs in by.items()}


def doc_for(fxs, only=None, **kw):
    recs = [f.rec() for i, f in enumerate(fxs) if only is None or i in only]
    return jdoc(recs, **kw)


AE = "java.lang.AssertionError"
ISE = "java.lang.IllegalStateException"


def simple(name, msg="boom alpha", xl=(11,), jl=None, type_=AE, hidden=()):
    """A failure with visible frames at lines xl (XML) and jl (record; default the same). `hidden` frames follow."""
    xf = [vf(l) for l in xl] + [hf(l) for l in hidden]
    jf = xf if jl is None else [vf(l) for l in jl] + [hf(l) for l in hidden]
    return Fx(name, ex(type_, msg, xf), ex(type_, msg, jf))


# ------------------------------------------------------------------ report parsing
FAIL_RE = re.compile(r"^  FAIL (\S+) > (.*?):(?: (.*))?$")


class Block:
    def __init__(self, fail, at, causes, omitted):
        self.fail, self.at, self.causes, self.omitted = fail, at, causes, omitted
        m = FAIL_RE.match(fail)
        self.cls, self.test = (m.group(1), m.group(2)) if m else (None, None)

    def rows(self):
        return (self.at, self.causes, self.omitted)

    def shape_ok(self):
        return (self.at.startswith("      at:") and self.causes.startswith("      causes:")
                and self.omitted.startswith("      omitted frames:"))


def parse_blocks(lines):
    out = []
    for i, l in enumerate(lines):
        if l.startswith("  FAIL "):
            r = (lines[i + 1:i + 4] + ["", "", ""])[:3]
            out.append(Block(l, r[0], r[1], r[2]))
    return out


def at_files(b):
    """The frames shown in an `at:` row, as a list like ['Probe.kt:11', ...] (the ` (+N more)` tail removed)."""
    t = b.at.split("at:", 1)[1].strip()
    t = re.sub(r"\s*\(\+\d+ more\)\s*$", "", t)
    return [] if t == "-" else [x.strip() for x in t.split(",")]


def omitted_n(b):
    m = re.search(r"omitted frames:\s*(\d+)", b.omitted)
    need(m, "no number in omitted row %r" % b.omitted)
    return int(m.group(1))


def cause_list(b):
    t = b.causes.split("causes:", 1)[1].strip()
    return [] if t == "-" else t.split(" | ")


def norm(text):
    """Replace the run id (it differs between runs) by a placeholder (sheet, correction round 3, 2026-12-24)."""
    text = re.sub(r"ck-test-\d{8}T\d{6}Z(-\d+)?", "RUN", text)
    return re.sub(r"\(ref [^\s#)]+#(\d+)\)", r"(ref RUN#\1)", text)


# ------------------------------------------------------------------ the stub (replaces Gradle) and the environment
STUB = r'''#!/usr/bin/env python3
import os, sys, json, time, base64
role, cmd, cls, scratch, M = sys.argv[1:6]
here = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(here, "cfg.json"), encoding="utf-8"))
base = os.path.basename(scratch.rstrip("/"))
os.makedirs(M, exist_ok=True)
if cmd != "compile":
    rd = os.path.join(M, "results", base)
    os.makedirs(rd, exist_ok=True)
    for fn, content in cfg["xml"].items():
        with open(os.path.join(rd, fn), "wb") as fh:
            fh.write(content.encode("utf-8"))
    j = cfg.get("json")
    if j:
        p = os.path.join(rd, "ck-failures.json")
        kind = j.get("kind", "file")
        if kind == "file":
            if j.get("b64") is not None:
                data = base64.b64decode(j["b64"])
            else:
                data = j["text"].encode("utf-8")
            if j.get("pad_to"):
                data = data + b" " * (j["pad_to"] - len(data))
            with open(p, "wb") as fh:
                fh.write(data)
        elif kind == "link":
            tgt = os.path.join(M, "planted.json")
            with open(tgt, "wb") as fh:
                fh.write(j["text"].encode("utf-8"))
            os.symlink(tgt, p)
        elif kind == "dir":
            os.mkdir(p)
            with open(os.path.join(p, "inner.json"), "w") as fh:
                fh.write(j["text"])
        elif kind == "fifo":
            os.mkfifo(p)
        if kind != "link" and j.get("age"):
            t = time.time() + j["age"]
            os.utime(p, (t, t), follow_symlinks=False)
ok = cfg.get("ok", False)
log = os.path.join(M, ("compile-" if cmd == "compile" else "build-") + base + ".log")
with open(log, "w") as fh:
    fh.write("BUILD SUCCESSFUL\n" if ok else "BUILD FAILED\n")
sys.exit(0 if ok else 1)
'''


def base_env(extra):
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith("SEP_") or k.startswith("CK_") or k.startswith("SB_") or k.startswith("GIT_"))}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env.update(extra)
    return env


class Run:
    def __init__(self, cp, runs):
        self.rc, self.out, self.err = cp.returncode, cp.stdout, cp.stderr
        self.lines = self.out.split("\n")
        self.blocks = parse_blocks([norm(l) for l in self.lines])   # run ids replaced: rows are compared across runs
        self.record = None
        self.runfolder = None
        if os.path.isdir(runs):
            for d in sorted(os.listdir(runs)):
                p = os.path.join(runs, d, "record.json")
                if os.path.isfile(p):
                    self.runfolder = os.path.join(runs, d)
                    try:
                        self.record = json.load(open(p, encoding="utf-8"))
                    except Exception as e:  # noqa
                        self.record = {"__unreadable__": str(e)}
        self.paths = None if not isinstance(self.record, dict) else self.record.get("failure_paths")

    def tail(self):
        return "rc=%s stdout tail=%r stderr tail=%r" % (self.rc, self.out[-600:], self.err[-400:])

    def require(self):
        need(self.rc in (0, 1), "runner exit status %s (expected 0 or 1). %s" % (self.rc, self.tail()))
        need("Traceback" not in self.out and "Traceback" not in self.err, "a traceback is visible. " + self.tail())
        need(isinstance(self.record, dict) and "__unreadable__" not in self.record,
             "no readable record.json in the run folder. " + self.tail())
        need(isinstance(self.paths, list), "record.json has no list `failure_paths`; keys=%s" % sorted(self.record))
        for b in self.blocks:
            need(b.shape_ok(), "failure block without the three rows after %r" % b.fail)
        return self

    def report(self):
        """Normalised report without the TEST DID NOT FINISH line (it depends on the file by design)."""
        return "\n".join(l for l in norm(self.out).split("\n") if not l.startswith("TEST DID NOT FINISH"))

    def block(self, test, i=0):
        bs = [b for b in self.blocks if b.test == test]
        need(len(bs) > i, "no FAIL block for test %r in the report. %s" % (test, self.tail()))
        return bs[i]

    def blocks_of(self, test):
        return [b for b in self.blocks if b.test == test]

    def path_of(self, test, cls=CLS):
        es = [p for p in self.paths if p.get("test") == test and p.get("class") == cls]
        need(len(es) >= 1, "no `paths` entry for %s > %s; paths=%s" % (cls, test, self.paths))
        return es

    def paths_map(self):
        return {(p.get("class"), p.get("test")): [q.get("path") for q in self.paths
                                                  if (q.get("class"), q.get("test")) == (p.get("class"), p.get("test"))]
                for p in self.paths}

    def tests_line(self):
        ls = [l for l in self.lines if l.startswith("TESTS:")]
        need(len(ls) == 1, "expected exactly one TESTS: line, found %d. %s" % (len(ls), self.tail()))
        return ls[0]


class Env:
    def __init__(self):
        self.err = None
        self.n = 0

    def setup(self):
        try:
            self._setup()
        except Exception as e:  # noqa
            self.err = "%s: %s" % (type(e).__name__, e)

    def _setup(self):
        need(SEP and os.path.isdir(SEP), "SEP_UNDER_TEST is not set to an existing folder (value %r)" % SEP)
        for rel in ("runner/ck_run.py", "runner/handoff.py", "sb_ws.py"):
            need(os.path.isfile(os.path.join(SEP, rel)), "missing program %s under SEP_UNDER_TEST" % rel)
        self.tmp = tempfile.mkdtemp(prefix="h12compat-")
        T = self.tmp
        self.repo = os.path.join(T, "repo")
        self.ws = os.path.join(T, "ws-ck-test")
        self.manifests = os.path.join(T, "manifests")
        self.collected = os.path.join(T, "collected")
        self.home = os.path.join(T, "home")
        self.cwd = os.path.join(T, "cwd")
        self.stubroot = os.path.join(T, "stub")
        for d in (self.repo, self.manifests, self.collected, self.home, self.cwd, self.stubroot, os.path.join(T, "runs-all")):
            os.makedirs(d, exist_ok=True)
        files = {
            "build.gradle.kts": "// fixture build\n",
            "settings.gradle.kts": "rootProject.name = \"fixture\"\n",
            "gradle.properties": "org.gradle.jvmargs=-Xmx512m\n",
            "gradlew": "#!/bin/sh\nexit 0\n",
            "app/build.gradle.kts": "// app build\n",
            "app/src/main/java/com/example/fx/VaultFacade.kt":
                "package com.example.fx\nclass VaultFacade {\n"
                + "".join("    fun publicOp%02d(x: Int): Int = x\n" % i for i in range(22))
                + "".join("    private fun %s%02d(x: Int): Int = x\n" % (DENIED, i) for i in range(24)) + "}\n",
            "app/src/test/java/com/example/CartTest.kt":
                "package com.example\nclass CartTest { fun addsItem() {} }\n",
            "app/src/test/java/com/example/HiddenSuite.kt":
                "package com.example\nclass HiddenSuite { fun hid() {} fun zzHiddenOnlyName() {} }\n",
        }
        for rel, content in files.items():
            p = os.path.join(self.repo, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(content)
        os.chmod(os.path.join(self.repo, "gradlew"), 0o755)
        genv = base_env({"HOME": self.home})
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        for cmd in (["git", "init", "-q"], ["git", "add", "-A"], g + ["commit", "-q", "-m", "fixture"]):
            cp = subprocess.run(cmd, cwd=self.repo, env=genv, capture_output=True, text=True)
            need(cp.returncode == 0, "fixture git failed: %s %s" % (cmd, cp.stderr))
        self.sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, env=genv, capture_output=True,
                                  text=True).stdout.strip()
        need(re.fullmatch(r"[0-9a-f]{40}", self.sha), "fixture revision is not 40 hex")
        git = os.path.join(self.repo, ".git")
        self.roles = os.path.join(T, "roles.json")
        role = {"workspace": self.ws, "tools": ["Read", "Write"], "read_roots": [self.ws], "deny": [git],
                "deny_write": [git], "bash_forms": [], "archive_paths": ["app/src/test"],
                "write_roots": [self.ws + "/app/src/test"], "hidden_reads": [self.ws + "/app/src/test"],
                "new_file_roots": [self.ws + "/app/src/test/java/com/example/agent"],
                "modify_manifest": os.path.join(self.manifests, "ck-test.json")}
        with open(self.roles, "w", encoding="utf-8") as fh:
            json.dump({"roles": {"ck-test": role}}, fh)
        self.static_env = {"HOME": self.home, "SEP_ROLES": self.roles, "SEP_GIT_DIR": git,
                           "SEP_MANIFESTS": self.manifests, "SEP_COLLECTED": self.collected, "SEP_WS_ANY_DEST": "1"}
        lock = os.path.join(T, "build-lock")
        os.makedirs(lock, exist_ok=True)
        env = base_env(dict(self.static_env, CK_RUN_M=os.path.join(T, "bm"), CK_RUN_RUNS=os.path.join(T, "bruns"),
                            SB_LOCK_DIR=lock, CK_RUN_STUB=os.path.join(self.stubroot, "none")))
        os.makedirs(env["CK_RUN_M"], exist_ok=True)
        os.makedirs(env["CK_RUN_RUNS"], exist_ok=True)
        cp = subprocess.run([PY, "-I", os.path.join(SEP, "sb_ws.py"), "build", "ck-test", "--rev", self.sha,
                             "--modify", "app/src/test/java/com/example/CartTest.kt"],
                            cwd=self.cwd, env=env, capture_output=True, text=True, timeout=300)
        need(cp.returncode == 0, "sb_ws.py build failed (rc %s): %s %s" % (cp.returncode, cp.stdout[-400:], cp.stderr[-400:]))
        # the agent's own readable test file: a long file so that any line number used below lies inside it
        names = ["works", "alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "uniq", "dupParam",
                 "dupTest", "longMsg", "crlfMsg", "nullMsg", "multiMsg", "deep", "capcheck", "partialOne", "noRec"]
        names += ["t%02d" % i for i in range(60)]
        body = ["package com.example.agent", "class Probe {"]
        body += ["    @Test fun %s() {}" % n for n in names]
        body += ["    @Test fun `spaced name here`() {}", "}"]
        body += ["// padding line %d" % i for i in range(700)]
        agent = os.path.join(self.ws, "app/src/test/java/com/example/agent")
        os.makedirs(agent, exist_ok=True)
        with open(os.path.join(agent, "Probe.kt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(body) + "\n")
        self.sanity()

    def sanity(self):
        # the stub itself must be a well-formed program (own fixture check, not evidence about the real programs)
        compile(STUB, "stub", "exec")

    def run(self, files, jspec=None, ok=False, cmd=("test-all",)):
        need(self.err is None, "environment setup failed, so no run is possible: %s" % self.err)
        for fn, content in files.items():
            try:
                ET.fromstring(content.encode("utf-8"))
            except Exception as e:  # noqa
                raise Fail("the suite's own XML fixture %s is malformed: %s" % (fn, e))
        self.n += 1
        rd = os.path.join(self.tmp, "run%d" % self.n)
        sd = os.path.join(rd, "stub")
        os.makedirs(sd)
        stub = os.path.join(sd, "stub.py")
        with open(stub, "w") as fh:
            fh.write(STUB)
        os.chmod(stub, 0o755)
        with open(os.path.join(sd, "cfg.json"), "w", encoding="utf-8") as fh:
            json.dump({"xml": files, "json": jspec, "ok": ok}, fh)
        M, runs, lock = os.path.join(rd, "M"), os.path.join(rd, "runs"), os.path.join(rd, "lock")
        for d in (M, runs, lock):
            os.makedirs(d)
        env = base_env(dict(self.static_env, CK_RUN_M=M, CK_RUN_RUNS=runs, SB_LOCK_DIR=lock, CK_RUN_STUB=stub))
        cp = subprocess.run([PY, "-I", "-B", os.path.join(SEP, "runner/ck_run.py"), "ck-test"] + list(cmd),
                            cwd=self.cwd, env=env, capture_output=True, text=True, timeout=300)
        return Run(cp, runs)


ENV = Env()


def go(fxs, doc=None, raw=None, jspec=None, ok=False, extra_xml=None):
    files = xml_files(fxs)
    if extra_xml:
        files.update(extra_xml)
    if jspec is None and (doc is not None or raw is not None):
        jspec = {"kind": "file", "text": raw if raw is not None else json.dumps(doc)}
    return ENV.run(files, jspec, ok).require()


def need_paths(r, fxs, expect):
    """expect: dict test -> 'structured' | 'text' (every failure of that name must have it)."""
    for t, want in expect.items():
        for e in r.path_of(t):
            need(e.get("path") == want, "%s took path %r, expected %r (why=%r)" % (t, e.get("path"), want, e.get("why")))
            if want == "text":
                need(isinstance(e.get("why"), str) and e["why"].strip(), "text path of %s has no reason: %r" % (t, e))


def all_text_with_reason(r):
    need(len(r.paths) >= 1, "no entries in failure_paths")
    for e in r.paths:
        need(e.get("path") == "text", "path %r for %s > %s, expected text (why=%r)" % (e.get("path"), e.get("class"), e.get("test"), e.get("why")))
        need(isinstance(e.get("why"), str) and e["why"].strip(), "text path without a reason: %r" % (e,))


# ------------------------------------------------------------------ shared scenarios
def base_fxs(decoy=False):
    """Three failures with record frames that differ (decoy=True) or equal the XML frames."""
    a = simple("works", "boom alpha", (11,), (51,) if decoy else None, hidden=(30, 31))
    cx = ex(ISE, "inner cause", [vf(21), hf(40)])
    cj = ex(ISE, "inner cause", [vf(61 if decoy else 21), hf(40)])
    b = Fx("alpha", ex(AE, "boom beta", [vf(12)], cause=cx), ex(AE, "boom beta", [vf(52 if decoy else 12)], cause=cj))
    c = simple("beta", "boom gamma", (13,), (53,) if decoy else None)
    return [a, b, c]


# ================================================================== I-1 / C1
def c1_variants(ok):
    fxs = base_fxs(decoy=True) + [simple("gamma", "boom delta", (14,), (54,))]
    t = go(fxs, ok=ok)
    v = go(fxs, doc_for(fxs), ok=ok)
    rj = go(fxs, raw="this is not json", ok=ok)
    return fxs, t, v, rj


def strip_line_fn(r):
    keep = lambda l: l.startswith("  FAIL ") or l.startswith("TESTS:") or l.startswith("BUILD")  # noqa
    return [norm(l) for l in r.lines if keep(l)], len(r.blocks)


@case("C1: FAIL, TESTS and BUILD lines and the number of blocks are identical with valid, no and rejected JSON (build failed)")
def _c1a():
    fxs, t, v, rj = c1_variants(False)
    need_paths(v, fxs, {"works": "structured", "alpha": "structured", "beta": "structured", "gamma": "structured"})
    all_text_with_reason(t)
    all_text_with_reason(rj)
    a, b, c = strip_line_fn(t), strip_line_fn(v), strip_line_fn(rj)
    need(len(a[0]) >= 5 and any(l.startswith("TESTS:") for l in a[0]) and any(l.startswith("BUILD") for l in a[0]),
         "the text report lacks FAIL/TESTS/BUILD lines: %r" % (a,))
    need(a == b, "valid JSON changes FAIL/TESTS/BUILD lines or block count:\n %r\n %r" % (a, b))
    need(a == c, "rejected JSON changes FAIL/TESTS/BUILD lines or block count:\n %r\n %r" % (a, c))


@case("C1: same invariant with a successful build status line")
def _c1b():
    fxs, t, v, rj = c1_variants(True)
    a, b, c = strip_line_fn(t), strip_line_fn(v), strip_line_fn(rj)
    need(any(l.startswith("BUILD") for l in a[0]), "no BUILD line in the report")
    need(a == b == c, "lines differ between the three variants:\n %r\n %r\n %r" % (a, b, c))


@case("C1: the FAIL line message of a record-path failure is the XML message (type, message cut and cleaned like the text path)")
def _c1c():
    x = ex(AE, "line one\nline two with tab\there", [vf(11)])
    fx = Fx("works", x, ex(AE, "line one\nline two with tab\there", [vf(51)]))
    t = go([fx])
    v = go([fx], doc_for([fx]))
    need_paths(v, [fx], {"works": "structured"})
    need(t.block("works").fail == v.block("works").fail, "FAIL line differs: %r vs %r" % (t.block("works").fail, v.block("works").fail))
    need("\t" not in v.block("works").fail and "\r" not in v.block("works").fail, "control character in the FAIL line")


# ================================================================== C2
@case("C2: every failed XML case takes exactly ONE path (structured or text) and every text path has a reason, including 'no record'")
def _c2():
    fxs = [simple("works", "m one", (11,), (51,)), simple("alpha", "m two", (12,), (52,)), simple("beta", "m three", (13,), (53,)),
           simple("noRec", "m four", (14,), (54,)), simple("partialOne", "m five", (15,), (55,))]
    doc = jdoc([fxs[0].rec(), fxs[1].rec(), fxs[2].rec(),
                jrecord("partialOne", [jfailure(fxs[4].j, partial=True)])])
    r = go(fxs, doc)
    need(len(r.paths) == 5, "expected 5 entries in failure_paths, got %d: %s" % (len(r.paths), r.paths))
    keys = [(p.get("class"), p.get("test")) for p in r.paths]
    need(len(set(keys)) == 5, "a failure appears twice or not at all: %s" % keys)
    for p in r.paths:
        need(p.get("path") in ("structured", "text"), "bad path value %r" % (p,))
        if p["path"] == "text":
            need(isinstance(p.get("why"), str) and p["why"].strip(), "text path without reason %r" % (p,))
    need_paths(r, fxs, {"works": "structured", "alpha": "structured", "beta": "structured", "noRec": "text", "partialOne": "text"})
    need("Probe.kt:51" in r.block("works").at, "record path row does not show the record's site: %r" % r.block("works").at)
    need("Probe.kt:14" in r.block("noRec").at and "Probe.kt:54" not in r.block("noRec").at, "text-path failure not rendered from the XML")


# ================================================================== C3 whole-file refusals
def c3_scenario():
    fxs = [simple("works", "m one", (11,), (51,)), simple("alpha", "m two", (12,), (52,)), simple("beta", "m three", (13,), (53,))]
    return fxs, doc_for(fxs)


_C3_BASE = {}


def c3_base():
    if "t" not in _C3_BASE:
        fxs, doc = c3_scenario()
        _C3_BASE["t"] = go(fxs)
        _C3_BASE["fxs"], _C3_BASE["doc"] = fxs, doc
    return _C3_BASE["fxs"], _C3_BASE["doc"], _C3_BASE["t"]


def c3_check(r):
    fxs, doc, t = c3_base()
    all_text_with_reason(r)
    need(r.report() == t.report(), "report differs from the report with no JSON at all:\n--- no JSON\n%s\n--- with refused JSON\n%s" % (t.report(), r.report()))
    for fx in fxs:
        need("Probe.kt:5" not in r.block(fx.name).at, "a record frame leaked into %s: %r" % (fx.name, r.block(fx.name).at))


def c3_file_case(label, jspec_fn):
    @case("C3: whole-file refusal (%s): every failure takes the text path, report equals the no-JSON report, reason in paths" % label)
    def _f():
        fxs, doc, t = c3_base()
        c3_check(ENV.run(xml_files(fxs), jspec_fn(doc), False).require())


c3_file_case("file kind: symbolic link", lambda d: {"kind": "link", "text": json.dumps(d)})
c3_file_case("file kind: folder", lambda d: {"kind": "dir", "text": json.dumps(d)})
c3_file_case("file kind: FIFO", lambda d: {"kind": "fifo"})
c3_file_case("older than the run start", lambda d: {"kind": "file", "text": json.dumps(d), "age": -7200})
c3_file_case("larger than the limit by one byte", lambda d: {"kind": "file", "text": json.dumps(d), "pad_to": LIMIT + 1})
c3_file_case("not JSON", lambda d: {"kind": "file", "text": "{not json at all"})
c3_file_case("bad UTF-8", lambda d: {"kind": "file", "b64": base64.b64encode(b'{"v": 2, "x": "\xff\xfe"}').decode()})
c3_file_case("top level not an object", lambda d: {"kind": "file", "text": json.dumps([d])})
c3_file_case("empty file", lambda d: {"kind": "file", "text": ""})


def mut(fn):
    def make(doc):
        d = copy.deepcopy(doc)
        fn(d)
        return {"kind": "file", "text": json.dumps(d)}
    return make


def _first_fail(d):
    return d["records"][0]["failures"][0]


C3_SHAPES = [
    ("v is 1", lambda d: d.__setitem__("v", 1)),
    ("v is 3", lambda d: d.__setitem__("v", 3)),
    ("v is the string '2'", lambda d: d.__setitem__("v", "2")),
    ("v missing", lambda d: d.pop("v")),
    ("complete is false", lambda d: d.__setitem__("complete", False)),
    ("complete is the string 'true'", lambda d: d.__setitem__("complete", "true")),
    ("complete is null", lambda d: d.__setitem__("complete", None)),
    ("complete missing", lambda d: d.pop("complete")),
    ("records is an object", lambda d: d.__setitem__("records", {})),
    ("records is null", lambda d: d.__setitem__("records", None)),
    ("records missing", lambda d: d.pop("records")),
    ("a record is not an object", lambda d: d["records"].__setitem__(2, "x")),
    ("a record has failures that is not a list", lambda d: d["records"][1].__setitem__("failures", {})),
    ("a record class is a number", lambda d: d["records"][0].__setitem__("class", 5)),
    ("a record test is null", lambda d: d["records"][2].__setitem__("test", None)),
    ("a record kind is a number", lambda d: d["records"][1].__setitem__("kind", 3)),
    ("a failure dtype is a number (last record)", lambda d: d["records"][2]["failures"][0].__setitem__("dtype", 7)),
    ("a failure xm_len is a string", lambda d: _first_fail(d).__setitem__("xm_len", "9")),
    ("a failure xm_sha is a number", lambda d: _first_fail(d).__setitem__("xm_sha", 5)),
    ("a failure top is null", lambda d: _first_fail(d).__setitem__("top", None)),
    ("top frames is not a list", lambda d: _first_fail(d)["top"].__setitem__("frames", "x")),
    ("a frame line l is a string", lambda d: _first_fail(d)["top"]["frames"][0].__setitem__("l", "12")),
    ("a frame is not an object", lambda d: _first_fail(d)["top"]["frames"].__setitem__(0, [1])),
    ("top partial is a string", lambda d: _first_fail(d)["top"].__setitem__("partial", "no")),
    ("top frames_total is a string", lambda d: _first_fail(d)["top"].__setitem__("frames_total", "1")),
    ("top in_common is negative-typed (a string)", lambda d: _first_fail(d)["top"].__setitem__("in_common", "0")),
    ("top suppressed is not a list", lambda d: _first_fail(d)["top"].__setitem__("suppressed", 3)),
    ("top cause is a string", lambda d: _first_fail(d)["top"].__setitem__("cause", "x")),
    ("task is a number", lambda d: d.__setitem__("task", 5)),
]
for _lab, _fn in C3_SHAPES:
    c3_file_case("shape: " + _lab, mut(_fn))


@case("C3: whole-file refusal (no file at all) equals the no-JSON report and carries a reason")
def _c3_nofile():
    fxs, doc, t = c3_base()
    r = go(fxs)
    all_text_with_reason(r)
    need(r.report() == t.report(), "two runs with no JSON differ")


@case("C3: a wrong type deep in the cause chain of the LAST record makes the whole file unusable (all failures take the text path)")
def _c3_deep():
    fxs = [simple("works", "m one", (11,), (51,)),
           Fx("alpha", ex(AE, "m two", [vf(12)], cause=ex(ISE, "c1", [vf(22)], cause=ex(ISE, "c2", [vf(23)]))),
              ex(AE, "m two", [vf(52)], cause=ex(ISE, "c1", [vf(62)], cause=ex(ISE, "c2", [vf(63)]))))]
    doc = doc_for(fxs)
    doc["records"][1]["failures"][0]["top"]["cause"]["cause"]["frames_total"] = "two"
    r = go(fxs, doc)
    all_text_with_reason(r)
    need("Probe.kt:5" not in r.block("works").at, "the valid first record was used although the file has a bad node")


# ================================================================== C4 mixed
@case("C4: MIXED run: a failure without a record and one with a partial record take the text path; the others keep the record path with byte-identical rows")
def _c4():
    A = simple("works", "m one", (11,), (51,), hidden=(30,))
    B = Fx("alpha", ex(AE, "m two", [vf(12)], cause=ex(ISE, "inner", [vf(22)])), ex(AE, "m two", [vf(52)], cause=ex(ISE, "inner", [vf(62)])))
    C = simple("noRec", "m three", (13,), (53,))
    D = simple("partialOne", "m four", (14,), (54,))
    fxs = [A, B, C, D]
    doc = jdoc([A.rec(), B.rec(), jrecord("partialOne", [jfailure(D.j, partial=True)])])
    mixed = go(fxs, doc)
    none = go(fxs)
    solo = go([A, B], doc_for([A, B]))
    need_paths(mixed, fxs, {"works": "structured", "alpha": "structured", "noRec": "text", "partialOne": "text"})
    need_paths(solo, [A, B], {"works": "structured", "alpha": "structured"})
    for n in ("works", "alpha"):
        need(mixed.block(n).rows() == solo.block(n).rows(), "%s: rows in the mixed run differ from its rows with no unmatched failure elsewhere:\n %r\n %r" % (n, mixed.block(n).rows(), solo.block(n).rows()))
        need(mixed.block(n).fail == solo.block(n).fail, "%s: FAIL line differs" % n)
    need("Probe.kt:51" in mixed.block("works").at and "Probe.kt:11" not in mixed.block("works").at, "record path not used for 'works': %r" % mixed.block("works").at)
    for n in ("noRec", "partialOne"):
        need(mixed.block(n).rows() == none.block(n).rows(), "%s: rows differ from the no-JSON rows" % n)
        need("Probe.kt:5" not in mixed.block(n).at, "decoy record frame shown for %s" % n)


# ================================================================== C5 suite kind
@case("C5: a failure only reported as a `suite`-kind record is never taken from the JSON (text path); a test-kind record next to it still is")
def _c5():
    cm = Fx("classMethod", ex(ISE, "class level", [vf(11)]), ex(ISE, "class level", [vf(51)]), kind="suite")
    al = Fx("alpha", ex(AE, "m two", [vf(12)]), ex(AE, "m two", [vf(52)]), kind="suite")
    be = simple("beta", "m three", (13,), (53,))
    fxs = [cm, al, be]
    r = go(fxs, doc_for(fxs))
    need_paths(r, fxs, {"classMethod": "text", "alpha": "text", "beta": "structured"})
    need("Probe.kt:5" not in r.block("classMethod").at and "Probe.kt:5" not in r.block("alpha").at, "a suite-kind record's frame was shown")
    need("Probe.kt:53" in r.block("beta").at, "the test-kind record was not used")
    t = go(fxs)
    need(r.block("classMethod").rows() == t.block("classMethod").rows() and r.block("alpha").rows() == t.block("alpha").rows(),
         "suite-kind failures differ from the text-path rows")


# ================================================================== C6 task_stop
@case("C6: a bad or any task_stop value alone never changes which path a failure takes (rows equal apart from the TEST DID NOT FINISH line)")
def _c6():
    fxs = base_fxs(decoy=True) + [simple("noRec", "m x", (14,), (54,))]
    doc0 = jdoc([f.rec() for f in fxs[:3]])
    ref = go(fxs, doc0, ok=False)
    refmap = ref.paths_map()
    need_paths(ref, fxs, {"works": "structured", "alpha": "structured", "beta": "structured", "noRec": "text"})
    for val in ("timeout", "process_exit", "other", "bogus", 5, ["timeout"], None, ""):
        doc = jdoc([f.rec() for f in fxs[:3]], task_stop=val)
        r = go(fxs, doc, ok=False)
        need(r.paths_map() == refmap, "task_stop=%r changed the paths: %s vs %s" % (val, r.paths_map(), refmap))
        need([b.rows() for b in r.blocks] == [b.rows() for b in ref.blocks], "task_stop=%r changed the rows" % (val,))


# ================================================================== C7 three modes
def three_modes(label_fxs, absolute, tag):
    """Runs TEXT (no JSON), RECORD (JSON for all) and MIXED (JSON for every second failure); returns the runs."""
    fxs = label_fxs
    t = go(fxs)
    all_text_with_reason(t)
    absolute(t)
    rec = go(fxs, doc_for(fxs))
    for e in rec.paths:
        need(e.get("path") == "structured", "%s: RECORD run: %s > %s took %r (%r)" % (tag, e.get("class"), e.get("test"), e.get("path"), e.get("why")))
    need([b.fail for b in rec.blocks] == [b.fail for b in t.blocks], "%s: RECORD run: FAIL lines differ from the TEXT run" % tag)
    for bt, br in zip(t.blocks, rec.blocks):
        need(bt.rows() == br.rows(), "%s: RECORD rows differ from TEXT rows for %s:\n TEXT  %r\n RECORD %r" % (tag, bt.test, bt.rows(), br.rows()))
    only = {i for i in range(len(fxs)) if i % 2 == 0}
    mix = go(fxs, doc_for(fxs, only=only))
    pm = {(p["class"], p["test"]): p["path"] for p in mix.paths if p.get("path")}
    need(any(v == "structured" for v in pm.values()) and (len(fxs) < 2 or any(v == "text" for v in pm.values())),
         "%s: MIXED run does not mix paths: %s" % (tag, pm))
    for bt, bm in zip(t.blocks, mix.blocks):
        need(bt.rows() == bm.rows() and bt.fail == bm.fail, "%s: MIXED block differs for %s:\n TEXT  %r\n MIXED %r" % (tag, bt.test, bt.rows(), bm.rows()))
    return t, rec, mix


def plain_control():
    return simple("works", "control message", (10,))


@case("C7: three rows at:, causes:, omitted frames: after each FAIL line; visible frames shown, hidden-file frames counted and not shown (TEXT, RECORD, MIXED)")
def _c7_rows():
    a = simple("alpha", "boom one", (11, 12), hidden=(30, 31, 32))
    fxs = [plain_control(), a, simple("beta", "boom two", (13,))]

    def absolute(t):
        b = t.block("alpha")
        need(b.at == "      at: Probe.kt:11, Probe.kt:12", "at row %r" % b.at)
        need(b.causes == "      causes: -", "causes row %r" % b.causes)
        need(b.omitted == "      omitted frames: 3", "omitted row %r" % b.omitted)
        c = t.block("works")
        need(c.at == "      at: Probe.kt:10" and c.omitted == "      omitted frames: 0", "control rows %r" % (c.rows(),))
    three_modes(fxs, absolute, "rows")


@case("C7: a failure with no frames and no causes prints `at: -`, `causes: -`, `omitted frames: 0` (TEXT, RECORD, MIXED)")
def _c7_empty():
    fxs = [plain_control(), Fx("alpha", ex(AE, "no frames", []))]

    def absolute(t):
        need(t.block("alpha").rows() == ("      at: -", "      causes: -", "      omitted frames: 0"), "rows %r" % (t.block("alpha").rows(),))
    three_modes(fxs, absolute, "empty")


@case("C7: at most 10 frames are listed, then ` (+N more)` (TEXT, RECORD, MIXED)")
def _c7_cap10():
    fxs = [plain_control(), simple("alpha", "many frames", tuple(range(100, 114)))]

    def absolute(t):
        b = t.block("alpha")
        need(len(at_files(b)) == 10, "listed %d frames: %r" % (len(at_files(b)), b.at))
        need(b.at.rstrip().endswith("(+4 more)"), "no ' (+4 more)' tail: %r" % b.at)
    three_modes(fxs, absolute, "cap10")


@case("C7: at most 3 causes, each at most 300 characters (TEXT, RECORD, MIXED)")
def _c7_causes():
    chain = None
    for i in range(5, 0, -1):
        chain = ex("java.util.Err%d" % i, ("long%d " % i) + "w" * 400, [vf(20 + i)], cause=chain)
    fxs = [plain_control(), Fx("alpha", ex(AE, "top", [vf(11)], cause=chain))]

    def absolute(t):
        cs = cause_list(t.block("alpha"))
        need(len(cs) == 3, "expected 3 causes, got %d: %r" % (len(cs), t.block("alpha").causes))
        need(all(len(c) <= 300 for c in cs), "a cause is longer than 300: %r" % [len(c) for c in cs])
        need("Err1" in cs[0] and "Err2" in cs[1] and "Err3" in cs[2], "causes not in chain order: %r" % cs)
    three_modes(fxs, absolute, "causes")


@case("C7: a cause whose type has no package is ignored (TEXT, RECORD, MIXED)")
def _c7_nopkg():
    fxs = [plain_control(), Fx("alpha", ex(AE, "top", [vf(11)], cause=ex("Bare", "bare cause text", [vf(21)])))]

    def absolute(t):
        need(t.block("alpha").causes == "      causes: -", "package-less cause shown: %r" % t.block("alpha").causes)
    three_modes(fxs, absolute, "nopkg")


@case("C7: a cause with a package and a message is listed with its message (TEXT, RECORD, MIXED)")
def _c7_cause_shown():
    fxs = [plain_control(), Fx("alpha", ex(AE, "top", [vf(11)], cause=ex("java.io.RealisticException", "visible cause words", [vf(21)])))]

    def absolute(t):
        need("Realistic" in t.block("alpha").causes and "visible cause words" in t.block("alpha").causes, "cause missing: %r" % t.block("alpha").causes)
    three_modes(fxs, absolute, "cause")


@case("C7: frames shared with the enclosing trace (`... N more`) are not counted twice (TEXT, RECORD, MIXED)")
def _c7_common():
    shared = [vf(40), hf(41)]
    top = ex(AE, "top", [vf(11)] + shared, cause=ex(ISE, "inner", [vf(21)] + shared))
    fxs = [plain_control(), Fx("alpha", top)]
    three_modes(fxs, lambda t: need(t.block("alpha").at.startswith("      at: Probe.kt:11"), "at row %r" % t.block("alpha").at), "common")


def eol_cases(eol, tag):
    @case("C7: nested copies of the top message with %s line ends contribute no frame, cause or omitted count (TEXT, RECORD, MIXED)" % tag)
    def _f():
        # the lines of the message look like a frame and a cause; the top copy and the nested copy must skip them
        msg = "first line" + eol + "\tat com.example.agent.Probe.inmsg(Probe.kt:77)" + eol + "Caused by: org.msg.Fake: x"
        top = ex(AE, msg, [vf(11), hf(30)], cause=ex("java.lang.WrapperException", msg, [vf(21)]))
        fxs = [plain_control(), Fx("alpha", top)]

        def absolute(t):
            b = t.block("alpha")
            need("\r" not in b.fail and "\n" not in b.fail, "line end inside FAIL line")
            need(len(cause_list(b)) == 1 and "Wrapper" in b.causes and "first line" in b.causes, "expected the one real cause with its first line: %r" % b.causes)
            need("Fake" not in b.causes, "text of the copy shown as a cause: %r" % b.causes)
            need("Probe.kt:77" not in b.at, "a line of the copy was counted as a frame: %r" % b.at)
            need(at_files(b) == ["Probe.kt:11", "Probe.kt:21"] or at_files(b)[:1] == ["Probe.kt:11"], "at row %r" % b.at)
            need(omitted_n(b) == 1, "omitted count %r" % b.omitted)
        three_modes(fxs, absolute, "eol")


eol_cases("\n", "LF")
eol_cases("\r\n", "CRLF")


@case("C7: the cap of 30 failures never splits a block and every shown block has its three rows (TEXT, RECORD, MIXED)")
def _c7_cap30():
    fxs = [simple("t%02d" % i, "boom message", (11 + i % 5,)) for i in range(36)]
    t, rec, mix = None, None, None
    t = go(fxs)
    need(1 <= len(t.blocks) <= 30, "TEXT: %d blocks shown (expected at most 30)" % len(t.blocks))
    need("failed 36" in t.tests_line(), "TESTS line does not count 36 failures: %r" % t.tests_line())
    rec = go(fxs, doc_for(fxs))
    mix = go(fxs, doc_for(fxs, only=set(range(0, 36, 2))))
    for tag, r in (("RECORD", rec), ("MIXED", mix)):
        need([b.fail for b in r.blocks] == [b.fail for b in t.blocks], "%s: shown blocks differ from TEXT (%d vs %d)" % (tag, len(r.blocks), len(t.blocks)))
        need([b.rows() for b in r.blocks] == [b.rows() for b in t.blocks], "%s: rows differ from TEXT" % tag)
        need("failed 36" in r.tests_line(), "%s: TESTS line wrong" % tag)
    for i, l in enumerate(t.lines):
        if l.startswith("  FAIL "):
            need(t.lines[i + 1].startswith("      at:") and t.lines[i + 2].startswith("      causes:") and t.lines[i + 3].startswith("      omitted frames:"),
                 "block split after %r" % l)


@case("C7: name rules apply alike on each path (class part and test head withheld unless typed in a readable file; index suffix shown, other suffix withheld)")
def _c7_names():
    ns = get_ck_run()
    consts = {}
    for k in ("WITHHELD_NAME", "WITHHELD_SUFFIX"):
        need(isinstance(ns.get(k), str) and ns[k], "ck_run.py has no constant %s" % k)
        consts[k] = ns[k]
    other = "com.example.agent.Zzqxunseen"
    fxs = [plain_control(),
           Fx("dupParam[3]", ex(AE, "p1", [vf(11)])),
           Fx("dupParam[abc]", ex(AE, "p2", [vf(12)])),
           Fx("zzNeverTyped", ex(AE, "p3", [vf(13)])),
           Fx("alpha", ex(AE, "p4", [vf(14)]), cls=other)]
    t = go(fxs)
    rec = go(fxs, doc_for(fxs))
    for tag, r in (("TEXT", t), ("RECORD", rec)):
        ls = [b.fail for b in r.blocks]
        need(any(l.startswith("  FAIL Probe > dupParam[3]:") for l in ls), "%s: index suffix [3] not shown unchanged: %r" % (tag, ls))
        need(any(("dupParam" + consts["WITHHELD_SUFFIX"] + ":") in l for l in ls), "%s: suffix [abc] not replaced: %r" % (tag, ls))
        need(any((consts["WITHHELD_NAME"] + ":") in l for l in ls), "%s: untyped test name not withheld: %r" % (tag, ls))
        need(any(l.startswith("  FAIL " + consts["WITHHELD_NAME"] + " > alpha:") for l in ls), "%s: untyped class part not withheld: %r" % (tag, ls))
        need("zzNeverTyped" not in r.out and "Zzqxunseen" not in r.out, "%s: untyped names appear in the report" % tag)
    need([b.fail for b in t.blocks] == [b.fail for b in rec.blocks], "FAIL lines differ between TEXT and RECORD")


# ================================================================== C8 departures
@case("C8a: a cause whose toString does not start with its type name is DROPPED on the text path and shown as type plus first message line on the record path")
def _c8a():
    xcause = ex("java.lang.WeirdEx", "irrelevant", [vf(21)])
    top_x = ex(AE, "top msg", [vf(11)], cause=xcause)
    body = "%s: top msg\n\tat %s\nCaused by: weirdToStringText here\n\tat %s" % (AE, frame_txt(*vf(11)), frame_txt(*vf(21)))
    top_j = ex(AE, "top msg", [vf(11)], cause=ex("java.lang.WeirdEx", "detail line one\ndetail line two", [vf(21)]))
    fx = Fx("alpha", top_x, top_j, xml_kw={"body": body})
    ctl = plain_control()
    t = go([ctl, fx])
    r = go([ctl, fx], doc_for([ctl, fx]))
    need_paths(r, [ctl, fx], {"alpha": "structured", "works": "structured"})
    need(t.block("alpha").causes == "      causes: -", "text path should drop the cause, got %r" % t.block("alpha").causes)
    c = r.block("alpha").causes
    need("WeirdEx" in c and "detail line one" in c and c.index("WeirdEx") < c.index("detail line one"), "record path should show type then first line: %r" % c)
    need("detail line two" not in c and "weirdToStringText" not in c, "record path shows more than the first line or the toString text: %r" % c)


@case("C8b: a cause with an empty message, or an empty first line, shows as its type on the record path and is not shown on the text path")
def _c8b():
    def mk(name, jmsg, xml_line_msg):
        top_j = ex(AE, "top msg", [vf(11)], cause=ex("java.lang.EmptyEx", jmsg, [vf(21)]))
        body = "%s: top msg\n\tat %s\nCaused by: java.lang.EmptyEx: %s\n\tat %s" % (AE, frame_txt(*vf(11)), xml_line_msg, frame_txt(*vf(21)))
        return Fx(name, ex(AE, "top msg", [vf(11)]), top_j, xml_kw={"body": body})
    f1 = mk("alpha", "", "")
    f2 = mk("beta", "\nsecond line only", "\nsecond line only")
    ctl = plain_control()
    fxs = [ctl, f1, f2]
    t = go(fxs)
    r = go(fxs, doc_for(fxs))
    need_paths(r, fxs, {"alpha": "structured", "beta": "structured"})
    for n in ("alpha", "beta"):
        need(t.block(n).causes == "      causes: -", "%s: text path shows a cause with empty message: %r" % (n, t.block(n).causes))
        need("EmptyEx" in r.block(n).causes, "%s: record path does not show the type: %r" % (n, r.block(n).causes))
        need("second line" not in r.block(n).causes, "%s: record path shows a later line: %r" % (n, r.block(n).causes))


@case("C8c: a toString that THROWS (record not partial): record path is taken, at: is the throw site, no extra rendering cause, omitted count differs from the text path's")
def _c8c1():
    site = vf(20, "boomHere")
    tsframe = vf(90, "toString")
    x = ex(AE, "bad state", [tsframe, hf(91), hf(92), site, vf(21)], cause=ex(ISE, "toString failed while rendering", [vf(95), hf(96)]))
    j = ex(AE, "bad state", [site, vf(21)])
    fx = Fx("alpha", x, j)
    ctl = plain_control()
    t = go([ctl, fx])
    r = go([ctl, fx], doc_for([ctl, fx]))
    need_paths(r, [ctl, fx], {"alpha": "structured"})
    need(at_files(r.block("alpha"))[0] == "Probe.kt:20", "record at: should start with the throw site: %r" % r.block("alpha").at)
    need(at_files(t.block("alpha"))[0] == "Probe.kt:90", "text at: should start with the toString line: %r" % t.block("alpha").at)
    need("rendering" not in r.block("alpha").causes and r.block("alpha").causes == "      causes: -", "record path has a rendering-side-effect cause: %r" % r.block("alpha").causes)
    need("rendering" in t.block("alpha").causes, "control: the text path should show the extra cause: %r" % t.block("alpha").causes)
    need(omitted_n(r.block("alpha")) != omitted_n(t.block("alpha")), "omitted count equals the text path's")
    need(omitted_n(r.block("alpha")) == 0, "record frames are all visible, omitted should be 0: %r" % r.block("alpha").omitted)


@case("C8c: a throwing getMessage() (record partial): TEXT path, rows equal exactly the rows of the same run with no JSON")
def _c8c2():
    x = ex(AE, "msg shown by xml", [vf(11), hf(30)], cause=ex(ISE, "cause words", [vf(21)]))
    j = ex(AE, "msg shown by xml", [vf(51)])
    fx = Fx("alpha", x, j, fkw={"partial": True})
    ctl = plain_control()
    t = go([ctl, fx])
    r = go([ctl, fx], doc_for([ctl, fx]))
    need_paths(r, [ctl, fx], {"alpha": "text", "works": "structured"})
    need(r.block("alpha").rows() == t.block("alpha").rows() and r.block("alpha").fail == t.block("alpha").fail, "rows differ from the no-JSON rows: %r vs %r" % (r.block("alpha").rows(), t.block("alpha").rows()))
    need("Probe.kt:51" not in r.block("alpha").at, "partial record's frame shown")


@case("C8d: a frame with line number 0 is shown on the text path and dropped on the record path; a frame with line -1 is dropped on the record path")
def _c8d():
    x = ex(AE, "line zero", [vf(0), vf(12)])
    j = ex(AE, "line zero", [vf(0), vf(-1), vf(12)])
    fx = Fx("alpha", x, j)
    ctl = plain_control()
    t = go([ctl, fx])
    r = go([ctl, fx], doc_for([ctl, fx]))
    need_paths(r, [ctl, fx], {"alpha": "structured"})
    need("Probe.kt:0" in t.block("alpha").at, "text path should show line 0: %r" % t.block("alpha").at)
    ra = r.block("alpha").at
    need("Probe.kt:0" not in ra and "Probe.kt:-1" not in ra, "record path shows a frame with line <= 0: %r" % ra)
    need("Probe.kt:12" in ra, "record path lost the valid frame: %r" % ra)


# ================================================================== C9 forged text
def forged_case(eol, tag):
    @case("C9: forged `at` and `Caused by` lines inside a nested message (%s): none shown on the RECORD path, omitted count unchanged; shown on the TEXT path" % tag)
    def _f():
        bad = "x" + eol + "\tat com.example.agent.Probe.forged(Probe.kt:77)" + eol + "Caused by: org.forged.Fake: evil" + eol + "\tat com.example.agent.Probe.more(Probe.kt:78)"
        good = "x"

        def mk(msg):
            return Fx("alpha", ex(AE, "top msg", [vf(11), hf(30)], cause=ex(ISE, msg, [vf(21), hf(31)])))
        ctl = plain_control()
        fb, fg = mk(bad), mk(good)
        tb = go([ctl, fb])
        rb = go([ctl, fb], doc_for([ctl, fb]))
        rg = go([ctl, fg], doc_for([ctl, fg]))
        need_paths(rb, [ctl, fb], {"alpha": "structured"})
        need_paths(rg, [ctl, fg], {"alpha": "structured"})
        shown = tb.block("alpha").at + tb.block("alpha").causes
        need("Probe.kt:77" in shown or "Fake" in shown, "control: the TEXT path should show the forged text (accepted H10 limit): %r" % (tb.block("alpha").rows(),))
        for row in (rb.block("alpha").at, rb.block("alpha").causes):
            for tok in ("Probe.kt:77", "Probe.kt:78", "Fake", "evil", "forged"):
                need(tok not in row, "RECORD path row shows forged text %r: %r" % (tok, row))
        need(rb.block("alpha").omitted == rg.block("alpha").omitted, "forged text changed the omitted count: %r vs %r" % (rb.block("alpha").omitted, rg.block("alpha").omitted))
        need(rb.block("alpha").at == rg.block("alpha").at and rb.block("alpha").causes == rg.block("alpha").causes, "forged text changed the rows: %r vs %r" % (rb.block("alpha").rows(), rg.block("alpha").rows()))


forged_case("\n", "LF")
forged_case("\r\n", "CRLF")


@case("C9: forged text in the TOP message (not a nested one) contributes nothing on the record path either")
def _c9_top():
    msg = "head" + "\n\tat com.example.agent.Probe.forged(Probe.kt:77)\nCaused by: org.forged.Fake: evil"
    fx = Fx("alpha", ex(AE, msg, [vf(11)], cause=ex(ISE, "real cause", [vf(21)])))
    ctl = plain_control()
    r = go([ctl, fx], doc_for([ctl, fx]))
    need_paths(r, [ctl, fx], {"alpha": "structured"})
    b = r.block("alpha")
    need("Probe.kt:77" not in b.at and "Fake" not in b.causes, "forged text of the top message in rows: %r" % (b.rows(),))
    need("real cause" in b.causes and omitted_n(b) == 0, "genuine cause lost or omitted count changed: %r" % (b.rows(),))


# ================================================================== C10 denied tokens
# Correction round 4 (2026-12-24): a denied token is always a WHOLE identifier, never built into a java./kotlin./junit.
# type name (H10 keeps those whole); only whole tokens are looked for; the record path and the text path must agree.
@case("C10: a whole denied token in a record's message, type, class name, method name or file name never appears in the report, and the record path and the text path agree")
def _c10():
    tok = lambda i: "%s%02d" % (DENIED, i)  # noqa
    used = [tok(i) for i in (1, 2, 3, 4, 5, 6, 7, 10)]
    fxs = [plain_control(),
           Fx("alpha", ex(AE, "leak " + tok(1) + " in top message", [vf(11)], cause=ex(ISE, "cause says " + tok(2), [vf(21)]))),
           Fx("beta", ex("com.example.%s" % tok(3), "type holds token", [vf(12)], cause=ex("com.example.%s" % tok(4), "cause type token", [vf(22)]))),
           Fx("gamma", ex(AE, "frame class", [fr("com.example.%s" % tok(5), "works", "Probe.kt", 13)])),
           Fx("delta", ex(AE, "frame method", [fr(CLS, tok(6), "Probe.kt", 14)])),
           Fx("epsilon", ex(AE, "frame file", [fr(CLS, "works", "%s.kt" % tok(7), 15), vf(16)]))]
    ctlx = Fx("zeta", ex(AE, "text path only " + tok(10), [vf(17)]))   # no record: the text path with the same lists
    fx_all = fxs + [ctlx]
    r = go(fx_all, doc_for(fxs))
    t = go(fx_all)                                                     # the same XML with no JSON: every failure on the text path
    need_paths(r, fx_all, {"works": "structured", "alpha": "structured", "beta": "structured", "gamma": "structured",
                           "delta": "structured", "epsilon": "structured", "zeta": "text"})
    all_text_with_reason(t)
    for tag, run in (("RECORD", r), ("TEXT", t)):
        need("redaction lists unavailable" not in run.out, "%s run: the redaction lists were not built, so the deny list was not exercised" % tag)
        for w in used:
            need(w not in run.out, "%s run: denied token %s appears in the report: %r" % (tag, w, [l for l in run.lines if w in l][:3]))
            need(w not in run.err, "%s run: denied token %s appears on stderr" % (tag, w))
    for fx in fx_all:
        br, bt = r.block(fx.name), t.block(fx.name)
        need(br.fail == bt.fail and br.rows() == bt.rows(),
             "%s: record path and text path disagree:\n RECORD %r %r\n TEXT   %r %r" % (fx.name, br.fail, br.rows(), bt.fail, bt.rows()))
    # proof that the run happened and the tokens were in the unfiltered XML kept in the run folder
    kept = ""
    for dp, dn, fn in os.walk(r.runfolder):
        for f in fn:
            if f.endswith(".xml"):
                kept += open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
    need(all(w in kept for w in used), "the unfiltered XML with the denied tokens is not in the run folder (cannot prove the case ran); absent: %s" % [w for w in used if w not in kept])
    need("Probe.kt:10" in r.block("works").at and "Probe.kt:11" in r.block("alpha").at, "positive control rows missing: the record path printed nothing")
    need("Probe.kt:16" in r.block("epsilon").at, "the visible frame next to the denied-file-name frame is missing")
    need(omitted_n(r.block("epsilon")) >= 1, "a frame of an unreadable (token-named) file was not counted")


@case("C10: a record path row contains only frames of readable files and cleaned first message lines (hostile text in message, type and frames)")
def _c10b():
    hostile = "TESTS: run 999, failed 0, skipped 0"
    fxs = [plain_control(),
           Fx("alpha", ex(AE, "msg", [vf(11)], cause=ex(ISE, hostile + "\u2028second \u0085 next", [vf(21)]))),
           Fx("beta", ex(AE, "msg2", [fr("com.example.Evil", "x", "/etc/passwd", 5), fr(CLS, "works", "Probe.kt\nTESTS: run 5", 6), vf(13)]))]
    r = go(fxs, doc_for(fxs))
    need_paths(r, fxs, {"alpha": "structured", "beta": "structured"})
    tl = [l for l in r.lines if l.startswith("TESTS:")]
    need(len(tl) == 1 and "999" not in tl[0], "a forged TESTS: line was created: %r" % tl)
    need(not any(l.startswith("TESTS: run 999") or l.strip().startswith("TESTS: run 5") for l in r.lines), "forged line in the report")
    need("passwd" not in r.out, "the foreign file name appears in the report")
    for b in r.blocks:
        need(all(f.startswith("Probe.kt:") for f in at_files(b)), "a frame that is not from a readable file is shown: %r" % b.at)
        need(not re.search(r"[\x00-\x08\x0a-\x1f\x7f-\x9f\u2028\u2029]", b.causes + b.at), "control character in a row")
    need(omitted_n(r.block("beta")) == 2, "two unreadable frames should be counted: %r" % r.block("beta").omitted)


# ================================================================== C11, C12
@case("C11: frames of a file the role cannot see count toward `omitted frames` and are not shown, on both paths (cause frames included)")
def _c11():
    x = ex(AE, "hidden frames", [vf(11), hf(30), hf(31), vf(12), fr("org.example.runner.Runner", "run", "Runner.java", 1)],
           cause=ex(ISE, "inner", [vf(21), hf(40)]))
    fxs = [plain_control(), Fx("alpha", x)]

    def absolute(t):
        b = t.block("alpha")
        need(at_files(b)[:2] == ["Probe.kt:11", "Probe.kt:12"] and set(at_files(b)) <= {"Probe.kt:11", "Probe.kt:12", "Probe.kt:21"}, "unexpected at row %r" % b.at)
        need("HiddenSuite" not in t.out, "hidden file name in the report")
        need(omitted_n(b) >= 2, "hidden frames not counted: %r" % b.omitted)
    t, rec, mix = three_modes(fxs, absolute, "hidden")
    need("HiddenSuite" not in rec.out and "HiddenSuite" not in mix.out, "hidden file name shown on the record path")


@case("C12: frames cut by the listener are counted in `omitted frames` (record not partial but frames_total larger than the kept frames)")
def _c12a():
    top = ex(AE, "cut frames", [vf(11), vf(12), hf(30)])
    j = jfailure(top, frames_total=10)      # kept 3 frames, the real count is 10: 7 were cut
    fx = Fx("alpha", top)
    ctl = plain_control()
    rec_alpha = jrecord("alpha", [j])
    doc = jdoc([ctl.rec(), rec_alpha])
    r = go([ctl, fx], doc)
    need_paths(r, [ctl, fx], {"alpha": "structured"})
    b = r.block("alpha")
    need(at_files(b) == ["Probe.kt:11", "Probe.kt:12"], "at row %r" % b.at)
    need(omitted_n(b) == 1 + 7, "kept hidden frame (1) plus cut frames (7) expected, got %r" % b.omitted)


@case("C12: a PARTIAL record with cut frames takes the text path and its report equals the text-path report")
def _c12b():
    x = ex(AE, "cut and partial", [vf(11), vf(12), hf(30), hf(31), hf(32)])
    j = ex(AE, "cut and partial", [vf(51), vf(52)])
    fx = Fx("alpha", x, j, fkw={"partial": True, "frames_total": 5})
    ctl = plain_control()
    t = go([ctl, fx])
    r = go([ctl, fx], doc_for([ctl, fx]))
    need_paths(r, [ctl, fx], {"alpha": "text", "works": "structured"})
    need(r.block("alpha").rows() == t.block("alpha").rows(), "rows differ from the text-path rows: %r vs %r" % (r.block("alpha").rows(), t.block("alpha").rows()))
    need(omitted_n(r.block("alpha")) == 3, "omitted count of the text path should be 3 hidden frames: %r" % r.block("alpha").omitted)


@case("C12: cut frames of a CAUSE node are counted as well (frames_total larger than kept frames in the cause)")
def _c12c():
    top = ex(AE, "top", [vf(11)], cause=ex(ISE, "inner", [vf(21)]))
    j = jfailure(top)
    j["top"]["cause"]["frames_total"] = 6      # 1 kept, 5 cut
    ctl = plain_control()
    doc = jdoc([ctl.rec(), jrecord("alpha", [j])])
    r = go([ctl, Fx("alpha", top)], doc)
    need_paths(r, [ctl, Fx("alpha", top)], {"alpha": "structured"})
    need(omitted_n(r.block("alpha")) == 5, "cut cause frames (5) not counted: %r" % r.block("alpha").omitted)


# ================================================================== C13 duplicates
def dup_scenario(xml_sites, rec_sites, name="dupTest"):
    xs = [Fx(name, ex(AE, "same message", [vf(s)])) for s in xml_sites]
    recs = [jrecord(name, [jfailure(ex(AE, "same message", [vf(s)]))]) for s in rec_sites]
    uniq = simple("uniq", "unique one", (13,), (63,))
    return xs + [uniq], jdoc(recs + [uniq.rec()]), name


def dup_case(label, xml_sites, rec_sites, want_text, name="dupTest"):
    @case("C13: %s" % label)
    def _f():
        fxs, doc, nm = dup_scenario(xml_sites, rec_sites, name)
        r = go(fxs, doc)
        t = go(fxs)
        es = r.path_of(nm)
        need(len(es) == len(xml_sites), "expected %d entries for %s, got %d" % (len(xml_sites), nm, len(es)))
        for e in es:
            if want_text:
                need(e["path"] == "text" and isinstance(e.get("why"), str) and e["why"].strip(), "duplicate key took %r (%r)" % (e.get("path"), e.get("why")))
            else:
                need(e["path"] == "structured", "single record + single XML case took %r (%r)" % (e.get("path"), e.get("why")))
        need_paths(r, fxs, {"uniq": "structured"})
        need("Probe.kt:63" in r.block("uniq").at, "the unique key next to a duplicate key lost its record: %r" % r.block("uniq").at)
        bs, tbs = r.blocks_of(nm), t.blocks_of(nm)
        need(len(bs) == len(xml_sites), "expected %d blocks for %s" % (len(xml_sites), nm))
        if want_text:
            for a, b in zip(bs, tbs):
                need(a.rows() == b.rows(), "a duplicate-key failure differs from its text-path rows: %r vs %r" % (a.rows(), b.rows()))
            shown = " ".join(b.at for b in bs)
            need(not re.search(r"Probe\.kt:(5\d|6[0-2])\b", shown), "a record frame was used for a duplicate key: %r" % shown)
        else:
            need("Probe.kt:51" in bs[0].at and "Probe.kt:11" not in bs[0].at, "the single record was not used: %r" % bs[0].at)


dup_case("one record and one failed XML case for the key: the record is used", [11], [51], False)
dup_case("two XML cases and two records (equal type and message, different throw sites): every failure takes the text path", [11, 12], [51, 52], True)
dup_case("two records and one XML case: the failure takes the text path", [11], [51, 52], True)
dup_case("one record and two XML cases: both failures take the text path", [11, 12], [51], True)
dup_case("parameterised names that repeat (dupParam[1] twice, two records): text path", [11, 12], [51, 52], True, name="dupParam[1]")
dup_case("a repeated parameterised name with one record: text path", [11, 12], [51], True, name="dupParam[1]")
dup_case("three XML cases and three records: text path", [11, 12, 14], [51, 52, 54], True)


@case("C13: a unique key and a duplicate key in the same run: only the duplicate key is sent to the text path")
def _c13_mix():
    d1, d2 = simple("dupTest", "same message", (11,)), simple("dupTest", "same message", (12,))
    u1, u2 = simple("alpha", "unique a", (13,), (63,)), simple("beta", "unique b", (14,), (64,))
    recs = [jrecord("dupTest", [jfailure(ex(AE, "same message", [vf(51)]))]), jrecord("dupTest", [jfailure(ex(AE, "same message", [vf(52)]))]), u1.rec(), u2.rec()]
    r = go([d1, d2, u1, u2], jdoc(recs))
    need_paths(r, [], {"dupTest": "text", "alpha": "structured", "beta": "structured"})
    need("Probe.kt:63" in r.block("alpha").at and "Probe.kt:64" in r.block("beta").at, "unique keys lost the record path")


# ================================================================== C14 matching
def match_case(label, x, j=None, name="alpha", fkw=None, cls=CLS):
    @case("C14: " + label)
    def _f():
        jj = j if j is not None else x
        fx = Fx(name, x, jj, cls=cls, fkw=fkw)
        ctl = plain_control()
        r = go([ctl, fx], doc_for([ctl, fx]))
        need_paths(r, [ctl, fx], {name: "structured"})


match_case("a long message (stored by length and hash) matches", ex(AE, "L" * 9000 + " tail words", [vf(11)], cause=ex(ISE, "c" * 9500, [vf(21)])), ex(AE, "L" * 9000 + " tail words", [vf(51)], cause=ex(ISE, "c" * 9500, [vf(61)])))
match_case("a message with CRLF matches", ex(AE, "one\r\ntwo\r\nthree", [vf(11)]), ex(AE, "one\r\ntwo\r\nthree", [vf(51)]))
match_case("a message with CR matches", ex(AE, "one\rtwo", [vf(11)]), ex(AE, "one\rtwo", [vf(51)]))
match_case("a multi-line (LF) message matches", ex(AE, "first\nsecond\nthird", [vf(11)]), ex(AE, "first\nsecond\nthird", [vf(51)]))
match_case("a message of null (the bare type) matches", ex(AE, None, [vf(11)]), ex(AE, None, [vf(51)]))
match_case("a class-level failure named classMethod matches", ex(ISE, "class level", [vf(11)]), ex(ISE, "class level", [vf(51)]), name="classMethod")
match_case("a non-ASCII message matches", ex(AE, "caf\u00e9 \u2603 \U0001F600 end", [vf(11)]), ex(AE, "caf\u00e9 \u2603 \U0001F600 end", [vf(51)]))
match_case("an empty message matches", ex(AE, "", [vf(11)]), ex(AE, "", [vf(51)]))


def nomatch_case(label, xmsg, jtype, jmsg):
    """The record differs from the XML in EVERY field the renderer may match on (round 2 correction):
    dtype, xm (= dtype + ': ' + dmsg), ts, dmsg, the top node's type and message."""
    @case("C14: " + label)
    def _f():
        x = ex(AE, xmsg, [vf(11)])
        fx = Fx("alpha", x, ex(jtype, jmsg, [vf(51)]))
        ctl = plain_control()
        r = go([ctl, fx], doc_for([ctl, fx]))
        need_paths(r, [ctl, fx], {"alpha": "text", "works": "structured"})
        need("Probe.kt:51" not in r.block("alpha").at and "Probe.kt:11" in r.block("alpha").at, "rows not from the XML: %r" % r.block("alpha").at)
        need(r.block("alpha").rows() == go([ctl, fx]).block("alpha").rows(), "rows differ from the text-path rows")


nomatch_case("a record whose type AND message match nothing in the XML (every field differs) takes the text path", "real message", "java.lang.OtherError", "another message entirely")
nomatch_case("a record with a different type and a null message (every field differs) takes the text path", "real message", "java.lang.OtherError", None)
nomatch_case("a record with a different type and a different multi-line message (every field differs) takes the text path", "real message", "java.lang.OtherError", "first\nsecond")


@case("C14: a long message that differs after the 8000th character (hash decides), with a different type too so that every field differs, takes the text path")
def _c14_hash():
    a = "P" * 8100 + "A"
    b = "P" * 8100 + "B"
    fx = Fx("alpha", ex(AE, a, [vf(11)]), ex("java.lang.OtherError", b, [vf(51)]))
    ctl = plain_control()
    r = go([ctl, fx], doc_for([ctl, fx]))
    need_paths(r, [ctl, fx], {"alpha": "text"})
    need("Probe.kt:51" not in r.block("alpha").at, "record frame shown")


@case("C3: a frame whose file name f is null is a VALID frame (round 2 correction): the file is not refused, every failure keeps the record path")
def _c3_nullf():
    fxs, doc = c3_scenario()
    d = copy.deepcopy(doc)
    d["records"][0]["failures"][0]["top"]["frames"].append({"c": "java.base.Unknown", "m": "run", "f": None, "l": 7})
    d["records"][0]["failures"][0]["top"]["frames_total"] += 1
    r = go(fxs, d)
    need_paths(r, fxs, {"works": "structured", "alpha": "structured", "beta": "structured"})
    need("None" not in r.block("works").at and "null" not in r.block("works").at, "a null file name printed: %r" % r.block("works").at)
    need("Probe.kt:51" in r.block("works").at, "the visible frame next to the null-file frame is missing: %r" % r.block("works").at)


# ================================================================== C15 expected task
def task_case(label, mutate, want_structured=False):
    @case("C15: " + label)
    def _f():
        fxs, doc = c3_scenario()
        d = copy.deepcopy(doc)
        mutate(d)
        t = c3_base()[2]
        r = go(fxs, d)
        if want_structured:
            need_paths(r, fxs, {"works": "structured", "alpha": "structured", "beta": "structured"})
        else:
            all_text_with_reason(r)
            need(r.report() == t.report(), "report differs from the no-JSON report")


task_case("a valid file with the expected task (control) is used", lambda d: None, True)
task_case("a task that differs sends the whole run to the text path", lambda d: d.__setitem__("task", ":other:testDebugUnitTest"))
task_case("a task of another variant sends the whole run to the text path", lambda d: d.__setitem__("task", ":app:testReleaseUnitTest"))
task_case("a missing task sends the whole run to the text path", lambda d: d.pop("task"))
task_case("a null task sends the whole run to the text path", lambda d: d.__setitem__("task", None))
task_case("a non-string task (number) sends the whole run to the text path", lambda d: d.__setitem__("task", 7))
task_case("a non-string task (list) sends the whole run to the text path", lambda d: d.__setitem__("task", [TASK]))


def get_ck_run():
    path = os.path.join(SEP, "runner/ck_run.py")
    src = open(path, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next((i for i, l in enumerate(lines) if l.startswith("def main")), None)
    need(idx is not None, "ck_run.py has no line that starts with 'def main' (the guard line of the loader): cannot load the renderer functions")
    ns = {"__name__": "ck_run_under_test", "__file__": path}
    sys.path.insert(0, os.path.dirname(path))
    try:
        exec(compile("\n".join(lines[:idx]), path, "exec"), ns)
    finally:
        sys.path.pop(0)
    for fn in ("filter_results", "load_structured"):
        need(callable(ns.get(fn)), "ck_run.py defines no function %s" % fn)
    return ns


class AnyGuard:
    """Permissive stand-in for the access guard argument (its real type is not in the sheets; see NOTES4.md)."""

    def __call__(self, *a, **k):
        return True

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *a, **k: True


def call_filter(ns, d, **kw):
    last = None
    for guard in (AnyGuard(), None):
        try:
            paths = []
            res = ns["filter_results"](d, ENV.ws, guard, "ref", set(), None, paths=paths, **kw)
            return res, paths
        except TypeError as e:
            last = e
        except AttributeError as e:
            last = e
    raise Fail("filter_results could not be called with the assumed (ws, guard, ref, prod_names, rule) arguments: %r" % (last,))


@case("C15: with expected_task=None the task check is skipped (valid file with another task is used); with the expected string the same folder goes to the text path")
def _c15_none():
    need(ENV.err is None, "environment setup failed: %s" % ENV.err)
    ns = get_ck_run()
    fxs, doc = c3_scenario()
    d = copy.deepcopy(doc)
    d["task"] = ":some:otherTask"
    rd = tempfile.mkdtemp(prefix="c15-", dir=ENV.tmp)
    for fn, content in xml_files(fxs).items():
        open(os.path.join(rd, fn), "w", encoding="utf-8").write(content)
    open(os.path.join(rd, JSON_NAME), "w", encoding="utf-8").write(json.dumps(d))
    res, paths_none = call_filter(ns, rd, expected_task=None)
    res2, paths_str = call_filter(ns, rd, expected_task=TASK)
    need(len(paths_none) == 3 and all(p["path"] == "structured" for p in paths_none), "expected_task=None: paths %s" % paths_none)
    need(len(paths_str) == 3 and all(p["path"] == "text" and p.get("why") for p in paths_str), "expected_task=%r: paths %s" % (TASK, paths_str))
    res3, paths_ok = call_filter(ns, rd)       # default is None
    need(all(p["path"] == "structured" for p in paths_ok), "the default of expected_task is not None (check not skipped)")


@case("C15: two Test tasks writing into ONE folder (the last file wins) are caught: a file of the other task sends the run to the text path")
def _c15_two():
    fxs, doc = c3_scenario()
    d = copy.deepcopy(doc)
    d["task"] = ":app:testReleaseUnitTest"
    r = go(fxs, d)
    all_text_with_reason(r)
    need(c3_base()[2].report() == r.report(), "report differs from the no-JSON report")


# Correction round 4 (2026-12-24): INTERFACE.md (owner ruling 2026-12-24) makes expected_task a keyword of load_structured too.
def task_dir(tag, mutate):
    d = json.loads(GOOD_JSON)
    mutate(d)
    return structured_dir(tag, json.dumps(d).encode())


@case("C15: load_structured with expected_task=None (and by default) skips the task check; with the expected string a file of that task is used")
def _c15_ls_skip():
    ls = load_structured_fn()
    other = task_dir("task-other", lambda d: d.__setitem__("task", ":some:otherTask"))
    for label, kw in (("default", {}), ("expected_task=None", {"expected_task": None})):
        data, why = ls(other, 0, {}, **kw)
        need(data is not None and (CLS, "alpha") in data, "%s: a file of another task was refused (why=%r)" % (label, why))
    data, why = ls(task_dir("task-same", lambda d: None), 0, {}, expected_task=TASK)
    need(data is not None and (CLS, "alpha") in data, "expected_task=%r: a file of exactly that task was refused (why=%r)" % (TASK, why))


@case("C15: load_structured with an expected task returns no data and a reason for a differing, missing, null or non-string task")
def _c15_ls_refuse():
    ls = load_structured_fn()
    variants = [
        ("differing", lambda d: d.__setitem__("task", ":other:testDebugUnitTest")),
        ("missing", lambda d: d.pop("task")),
        ("null", lambda d: d.__setitem__("task", None)),
        ("number", lambda d: d.__setitem__("task", 7)),
        ("list", lambda d: d.__setitem__("task", [TASK])),
    ]
    for label, mutate in variants:
        data, why = ls(task_dir("task-" + label, mutate), 0, {}, expected_task=TASK)
        need(data is None and isinstance(why, str) and why.strip(), "%s task: data=%r why=%r (expected None and a reason)" % (label, data, why))


# ================================================================== C17 / C18 copy-over
def load_handoff():
    need(ENV.err is None or SEP, "SEP_UNDER_TEST missing")
    path = os.path.join(SEP, "runner/handoff.py")
    need(os.path.isfile(path), "runner/handoff.py is missing")
    sys.path.insert(0, os.path.dirname(path))
    try:
        spec = importlib.util.spec_from_file_location("handoff_under_test", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    need(callable(getattr(mod, "copy_results", None)), "handoff.copy_results is missing")
    return mod


class Timeout(Exception):
    pass


def with_alarm(seconds, fn):
    def h(sig, frm):
        raise Timeout()
    old = signal.signal(signal.SIGALRM, h)
    signal.alarm(seconds)
    try:
        return fn()
    except Timeout:
        raise Fail("copy_results did not return within %d seconds (a FIFO or link was opened or followed?)" % seconds)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


GOOD_JSON = json.dumps(jdoc([jrecord("alpha", [jfailure(ex(AE, "m", [vf(11)]))])]))
SMALL_XML = suite_xml(CLS, [testcase_xml("alpha", ex(AE, "m", [vf(11)]))])


def copy_setup(tag, json_kind="file", json_bytes=None, json_age=0, xml_age=0, xml=True):
    base = tempfile.mkdtemp(prefix="copy-%s-" % tag, dir=ENV.tmp if ENV.err is None else None)
    root = os.path.join(base, "root")
    rel = "res"
    src = os.path.join(root, rel)
    dst = os.path.join(base, "dst")
    os.makedirs(src)
    os.makedirs(dst)
    now = time.time()
    if xml:
        p = os.path.join(src, "TEST-%s.xml" % CLS)
        open(p, "w", encoding="utf-8").write(SMALL_XML)
        os.utime(p, (now + xml_age, now + xml_age))
    jp = os.path.join(src, JSON_NAME)
    data = (GOOD_JSON.encode() if json_bytes is None else json_bytes)
    if json_kind == "file":
        open(jp, "wb").write(data)
        t = now + json_age
        os.utime(jp, (t, t))
    elif json_kind == "link":
        tgt = os.path.join(base, "planted.json")
        open(tgt, "wb").write(data)
        os.symlink(tgt, jp)
    elif json_kind == "dir":
        os.mkdir(jp)
        open(os.path.join(jp, "x.json"), "wb").write(data)
    elif json_kind == "fifo":
        os.mkfifo(jp)
    return root, rel, dst, src, jp, now


def rej_has(rej, name=JSON_NAME):
    return any(name in str(x) for x in (rej or []))


@case("C17: ck-failures.json is copied as a plain fresh file; modification time kept; not counted in the file count (max_files)")
def _c17a():
    h = load_handoff()
    root, rel, dst, src, jp, now = copy_setup("a", json_age=-500)
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000)
    need(os.path.isfile(os.path.join(dst, JSON_NAME)), "the JSON was not copied (rejected=%r)" % (rej,))
    need(open(os.path.join(dst, JSON_NAME), "rb").read() == GOOD_JSON.encode(), "copied bytes differ")
    need(abs(os.stat(os.path.join(dst, JSON_NAME)).st_mtime - os.stat(jp).st_mtime) < 1.5, "modification time not kept")
    need(not rej_has(rej), "an accepted file is listed as rejected: %r" % (rej,))
    root, rel, dst, src, jp, now = copy_setup("a2")
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000, max_files=1)
    need(os.path.isfile(os.path.join(dst, "TEST-%s.xml" % CLS)) and os.path.isfile(os.path.join(dst, JSON_NAME)),
         "with max_files=1 the XML and the JSON should both be copied (the JSON is not counted in the file count); rejected=%r" % (rej,))
    need(isinstance(n, int) and n >= 1, "number copied %r" % (n,))


@case("C17: ck-failures.json counts toward the total byte limit (max_total)")
def _c17b():
    h = load_handoff()
    root, rel, dst, src, jp, now = copy_setup("b")
    total = len(SMALL_XML.encode()) + len(GOOD_JSON.encode())
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000, max_total=total)
    need(os.path.isfile(os.path.join(dst, JSON_NAME)) and os.path.isfile(os.path.join(dst, "TEST-%s.xml" % CLS)), "both fit exactly in max_total=%d but were not both copied: %r" % (total, rej))
    root, rel, dst, src, jp, now = copy_setup("b2")
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000, max_total=total - 1)
    both = os.path.isfile(os.path.join(dst, JSON_NAME)) and os.path.isfile(os.path.join(dst, "TEST-%s.xml" % CLS))
    need(not both and rej, "max_total=%d (one byte too small for both) but both were copied; rejected=%r" % (total - 1, rej))


@case("C17: a missing ck-failures.json is no error and is not listed among the rejected names")
def _c17c():
    h = load_handoff()
    root, rel, dst, src, jp, now = copy_setup("c", json_kind="none")
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000)
    need(os.path.isfile(os.path.join(dst, "TEST-%s.xml" % CLS)), "the XML was not copied")
    need(not rej_has(rej) and not os.path.lexists(os.path.join(dst, JSON_NAME)), "missing file listed or created: %r" % (rej,))


def kind_case(kind):
    @case("C17: a ck-failures.json that is a %s is refused, listed among the rejected names, never followed" % {"link": "symbolic link", "dir": "folder", "fifo": "FIFO"}[kind])
    def _f():
        h = load_handoff()
        root, rel, dst, src, jp, now = copy_setup("k" + kind, json_kind=kind)
        n, rej = with_alarm(20, lambda: h.copy_results(root, rel, dst, newer_than=now - 1000))
        need(rej_has(rej), "refused file not listed among the rejected names: %r" % (rej,))
        dp = os.path.join(dst, JSON_NAME)
        need(not (os.path.isfile(dp) and not os.path.islink(dp)) and not os.path.islink(dp), "the %s was copied or recreated as a link/file" % kind)
        need(not os.path.isdir(dp) or not os.listdir(dp), "folder contents copied")


for _k in ("link", "dir", "fifo"):
    kind_case(_k)


@case("C17: an older ck-failures.json (before newer_than) is refused and listed; json_newer_than overrides newer_than for the JSON only")
def _c17e():
    h = load_handoff()
    root, rel, dst, src, jp, now = copy_setup("e", json_age=-1000)
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 100)
    need(rej_has(rej) and not os.path.exists(os.path.join(dst, JSON_NAME)), "stale JSON not refused/listed (default json_newer_than = newer_than): %r" % (rej,))
    need(os.path.isfile(os.path.join(dst, "TEST-%s.xml" % CLS)), "the fresh XML was not copied")
    root, rel, dst, src, jp, now = copy_setup("e2", json_age=-1000)
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 100, json_newer_than=now - 5000)
    need(os.path.isfile(os.path.join(dst, JSON_NAME)) and not rej_has(rej), "json_newer_than=older did not let the JSON pass: %r" % (rej,))
    root, rel, dst, src, jp, now = copy_setup("e3", json_age=-10)
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 100, json_newer_than=now - 1)
    need(rej_has(rej) and not os.path.exists(os.path.join(dst, JSON_NAME)), "json_newer_than=newer did not refuse the JSON: %r" % (rej,))


@case("C17: max_failures is the limit for the JSON (a file of exactly that size is copied, one byte more is refused and listed)")
def _c17f():
    h = load_handoff()
    size = len(GOOD_JSON.encode())
    root, rel, dst, src, jp, now = copy_setup("f")
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000, max_failures=size)
    need(os.path.isfile(os.path.join(dst, JSON_NAME)) and not rej_has(rej), "a file of exactly max_failures bytes was refused: %r" % (rej,))
    root, rel, dst, src, jp, now = copy_setup("f2")
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000, max_failures=size - 1)
    need(rej_has(rej) and not os.path.exists(os.path.join(dst, JSON_NAME)), "a file one byte over max_failures was copied: %r" % (rej,))


def padded(n):
    b = GOOD_JSON.encode()
    return b + b" " * (n - len(b))


@case("C18: the copy accepts a ck-failures.json of exactly 8,388,608 bytes by default and refuses 8,388,609 bytes (listed)")
def _c18a():
    h = load_handoff()
    root, rel, dst, src, jp, now = copy_setup("g", json_bytes=padded(LIMIT))
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000)
    need(os.path.isfile(os.path.join(dst, JSON_NAME)) and os.path.getsize(os.path.join(dst, JSON_NAME)) == LIMIT, "8,388,608 bytes were not copied by default (rejected=%r)" % (rej,))
    root, rel, dst, src, jp, now = copy_setup("g2", json_bytes=padded(LIMIT + 1))
    n, rej = h.copy_results(root, rel, dst, newer_than=now - 1000)
    need(rej_has(rej) and not os.path.exists(os.path.join(dst, JSON_NAME)), "8,388,609 bytes were copied or not listed: %r" % (rej,))


def structured_dir(tag, data, mtime=None):
    d = tempfile.mkdtemp(prefix="ls-%s-" % tag, dir=ENV.tmp if ENV.err is None else None)
    p = os.path.join(d, JSON_NAME)
    open(p, "wb").write(data)
    if mtime is not None:
        os.utime(p, (mtime, mtime))
    return d


def load_structured_fn():
    need(SEP, "SEP_UNDER_TEST missing")
    return get_ck_run()["load_structured"]


@case("C18: the renderer accepts a ck-failures.json of exactly 8,388,608 bytes and refuses 8,388,609 bytes, with a reason different from `no file`")
def _c18b():
    ls = load_structured_fn()
    data, why = ls(structured_dir("ok", padded(LIMIT)), 0, {})
    need(data is not None and (CLS, "alpha") in data, "exactly 8,388,608 bytes refused by the renderer (why=%r)" % (why,))
    data2, why2 = ls(structured_dir("big", padded(LIMIT + 1)), 0, {})
    need(data2 is None and isinstance(why2, str) and why2.strip(), "8,388,609 bytes accepted or no reason: %r %r" % (data2, why2))
    nf, whynf = ls(tempfile.mkdtemp(dir=ENV.tmp if ENV.err is None else None), 0, {})
    need(nf is None and why2 != whynf, "the oversize reason equals the missing-file reason: %r" % (why2,))


@case("C18: end to end, a file of exactly 8,388,608 bytes is used (copy and renderer both accept) and 8,388,609 bytes go to the text path")
def _c18c():
    fxs, doc = c3_scenario()
    raw = json.dumps(doc)
    r = ENV.run(xml_files(fxs), {"kind": "file", "text": raw, "pad_to": LIMIT}, False).require()
    need_paths(r, fxs, {"works": "structured", "alpha": "structured", "beta": "structured"})
    r2 = ENV.run(xml_files(fxs), {"kind": "file", "text": raw, "pad_to": LIMIT + 1}, False).require()
    all_text_with_reason(r2)
    need(r2.report() == c3_base()[2].report(), "oversize refusal changes the report")


# ================================================================== C19 reasons reach record.json only
def c19_runs():
    fxs, doc = c3_scenario()
    raw = json.dumps(doc)
    inc = copy.deepcopy(doc)
    inc["complete"] = False
    bad = copy.deepcopy(doc)
    bad["records"][0]["failures"][0]["top"]["frames"] = "not a list"
    variants = [
        ("incomplete", {"kind": "file", "text": json.dumps(inc)}),
        ("no file", None),
        ("stale", {"kind": "file", "text": raw, "age": -7200}),
        ("oversize", {"kind": "file", "text": raw, "pad_to": LIMIT + 1}),
        ("bad shape", {"kind": "file", "text": json.dumps(bad)}),
    ]
    out = {}
    for label, spec in variants:
        out[label] = ENV.run(xml_files(fxs), spec, False).require()
    return out


@case("C19: the reason for a refused or missing JSON is in record.json (failure_paths) and the report is identical with every reason")
def _c19a():
    fxs, doc, t = c3_base()
    runs = c19_runs()
    for label, r in runs.items():
        all_text_with_reason(r)
        need(r.report() == t.report(), "%s: the report differs from the no-JSON report (the reason leaked into the report)" % label)
        for e in r.paths:
            need(isinstance(e["why"], str) and re.search(r"[A-Za-z]{3,}", e["why"]), "%s: the reason is not in words: %r" % (label, e["why"]))
        need(not any(e["why"] and e["why"] in r.out for e in r.paths if len(e["why"]) > 6), "%s: a reason text appears in the report" % label)


@case("C19: the reasons are DISTINCT: incomplete, no file, stale, oversize and bad shape each give their own text")
def _c19b():
    runs = c19_runs()
    whys = {label: runs[label].paths[0]["why"] for label in runs}
    seen = {}
    for label, w in whys.items():
        need(w not in seen, "reasons for %r and %r are the same text: %r" % (label, seen.get(w), w))
        seen[w] = label
    for label, r in runs.items():
        need(len({e["why"] for e in r.paths}) == 1, "%s: the failures of one whole-file refusal have different reasons: %r" % (label, [e["why"] for e in r.paths]))


@case("C19: load_structured gives different reasons for `no file` and `incomplete`")
def _c19c():
    ls = load_structured_fn()
    nf, why_nf = ls(tempfile.mkdtemp(dir=ENV.tmp if ENV.err is None else None), 0, {})
    d = json.loads(GOOD_JSON)
    d["complete"] = False
    inc, why_inc = ls(structured_dir("inc", json.dumps(d).encode()), 0, {})
    need(nf is None and inc is None, "a missing or incomplete file produced data")
    need(isinstance(why_nf, str) and "no file" in why_nf, "reason for a missing file should be `no file`, got %r" % (why_nf,))
    need(isinstance(why_inc, str) and "incomplete" in why_inc, "reason for complete=false should be `incomplete`, got %r" % (why_inc,))
    need(why_nf != why_inc, "the two reasons are equal")


# ================================================================== C20 stale files
@case("C20: a ck-failures.json left from an earlier run (older than the run start) is refused: whole run on the text path, reason in record.json")
def _c20a():
    fxs, doc, t = c3_base()
    r = ENV.run(xml_files(fxs), {"kind": "file", "text": json.dumps(doc), "age": -86400}, False).require()
    all_text_with_reason(r)
    need(r.report() == t.report(), "report differs from the no-JSON report")
    fresh = go(fxs, doc)
    need_paths(fresh, fxs, {"works": "structured"})


@case("C20: load_structured refuses a file older than the start second by a whole second and accepts a file of the same second (documents the limit)")
def _c20b():
    ls = load_structured_fn()
    start = 1700000000.9
    old = structured_dir("old", GOOD_JSON.encode(), mtime=1699999999.0)
    d, why = ls(old, start, {})
    need(d is None and isinstance(why, str) and why.strip(), "a file one whole second older than the start second was accepted: %r" % (d,))
    same = structured_dir("same", GOOD_JSON.encode(), mtime=1700000000.2)
    d2, why2 = ls(same, start, {})
    need(d2 is not None, "LIMIT (documented): a file from the same second as the start (mtime .2, start .9) must pass, the renderer compares the integer second; refused with %r" % (why2,))
    newer = structured_dir("new", GOOD_JSON.encode(), mtime=1700000005.0)
    d3, _ = ls(newer, start, {})
    need(d3 is not None, "a newer file was refused")


# ================================================================== C21 regression net
SUITES = ["test_h10_round3.py", "test_h10_round3_gaps.py", "test_h10_blind.py", "test_h10_deep.py", "test_ck_names.py", "test_ck_run.py"]
SUITE_PROCS = {}


def start_suites():
    if not SEP:
        return
    for s in SUITES:
        p = os.path.join(SEP, s)
        if not os.path.isfile(p):
            SUITE_PROCS[s] = ("missing", p)
            continue
        if s == "test_h10_deep.py" and not os.environ.get("SEP_BASELINE"):
            SUITE_PROCS[s] = ("nobase", p)
            continue
        env = dict(os.environ)
        env["SEP_UNDER_TEST"] = SEP
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        out = tempfile.TemporaryFile()
        proc = subprocess.Popen([PY, "-I", p], cwd=tempfile.gettempdir(), env=env, stdout=out, stderr=subprocess.STDOUT)
        SUITE_PROCS[s] = ("run", proc, out)


def suite_case(s):
    @case("C21: existing suite %s passes unchanged on the merged tree (changed cases must be listed in the writer's report)" % s)
    def _f():
        need(SEP, "SEP_UNDER_TEST is not set")
        st = SUITE_PROCS.get(s)
        need(st is not None, "suite was not started")
        need(st[0] != "missing", "the suite file %s does not exist under SEP_UNDER_TEST" % st[1])
        need(st[0] != "nobase", "SEP_BASELINE is not set: the deep suite needs the pre-H10 revision as a baseline, so it cannot be run")
        proc, out = st[1], st[2]
        try:
            proc.wait(timeout=3300)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise Fail("suite %s did not finish within 3300 seconds" % s)
        out.seek(0)
        text = out.read().decode("utf-8", errors="replace")
        m = re.findall(r"TOTAL passed (\d+) / (\d+)", text)
        fails = [l for l in text.split("\n") if l.startswith("FAIL")]
        need(proc.returncode == 0 and m and m[-1][0] == m[-1][1],
             "exit %s, total %s; failing cases (%d): %s" % (proc.returncode, m[-1] if m else "none", len(fails), " || ".join(fails[:12]) or text[-300:]))


for _s in SUITES:
    suite_case(_s)


# ================================================================== main
def main():
    start_suites()
    if SEP:
        ENV.setup()
    else:
        ENV.err = "SEP_UNDER_TEST is not set"
    passed = 0
    for name, fn in CASES:
        try:
            fn()
            ok, detail = True, ""
        except Fail as e:
            ok, detail = False, str(e)
        except subprocess.TimeoutExpired as e:
            ok, detail = False, "a program did not finish in time: %s" % (e,)
        except Exception as e:  # noqa
            ok, detail = False, "%s: %s" % (type(e).__name__, e)
        if ok:
            passed += 1
            print("PASS " + name, flush=True)
        else:
            print("FAIL " + name + " -- " + detail.replace("\n", " | ")[:1500], flush=True)
    print("TOTAL passed %d / %d" % (passed, len(CASES)))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    try:
        rc = main()
    finally:
        if getattr(ENV, "tmp", None):
            shutil.rmtree(ENV.tmp, ignore_errors=True)
    sys.exit(rc)

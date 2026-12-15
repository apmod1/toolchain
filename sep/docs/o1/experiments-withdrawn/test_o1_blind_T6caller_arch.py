#!/usr/bin/env python3
"""Blind black-box suite for item O1 (the ck-test tree is reduced to a keep list).

Written from SHEET.md (revision 5) only. The programs under test are located through
SEP_UNDER_TEST (the `sep` folder). Python 3 standard library only. Temporary folders only.

Output: one line per case, `PASS <name>` or `FAIL <name> :: <detail>`, then `TOTAL passed N / M`.
Exit status 0 only if every case passed. If SEP_UNDER_TEST is unset (or not a usable sep folder)
every case fails with the text CannotRun.
"""

import atexit
import base64
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    line = "%s %s" % ("PASS" if ok else "FAIL", name)
    if not ok and detail:
        line += " :: " + " ".join(str(detail).split())[:700]
    print(line, flush=True)
    return bool(ok)


def finish():
    passed = sum(RESULTS)
    print("TOTAL passed %d / %d" % (passed, len(RESULTS)), flush=True)
    sys.exit(0 if RESULTS and passed == len(RESULTS) else 1)


# --------------------------------------------------------------------------------------------
# Locating the programs under test
# --------------------------------------------------------------------------------------------

CANNOT = None
SUT = ""
_raw = os.environ.get("SEP_UNDER_TEST")
if not _raw:
    CANNOT = "CannotRun: SEP_UNDER_TEST is not set"
else:
    SUT = os.path.abspath(_raw)
    if not os.path.isfile(os.path.join(SUT, "sb_ws.py")) \
            or not os.path.isfile(os.path.join(SUT, "runner", "ck_run.py")):
        CANNOT = "CannotRun: SEP_UNDER_TEST=%s has no sb_ws.py or runner/ck_run.py" % SUT
SB_WS = os.path.join(SUT, "sb_ws.py")
CK_RUN = os.path.join(SUT, "runner", "ck_run.py")

TMP = os.path.realpath(tempfile.mkdtemp(prefix="o1blind-"))


def make_writable(top):
    if os.path.islink(top) or not os.path.exists(top):
        return
    for root, dirs, files in os.walk(top):
        for path in [root] + [os.path.join(root, n) for n in dirs + files]:
            if not os.path.islink(path):
                try:
                    os.chmod(path, os.stat(path).st_mode | stat.S_IRUSR | stat.S_IWUSR
                             | (stat.S_IXUSR if os.path.isdir(path) else 0))
                except OSError:
                    pass


def cleanup():
    make_writable(TMP)
    shutil.rmtree(TMP, ignore_errors=True)


atexit.register(cleanup)


def p(*parts):
    return os.path.join(TMP, *parts)


REPO = p("repo")
ROLES_FILE = p("roles.json")
MANIFESTS = p("manifests")
COLLECTED = p("collected")
M = p("m")
RUNS = p("runs")
LOCKS = p("locks")
RECORDS = p("records")
STUB = p("stub.py")
HOME = p("home")
WSDIR = p("ws")
WS = {r: os.path.join(WSDIR, r) for r in ("ck-test", "ck-code", "ck-mutant")}
MANIFEST = os.path.join(MANIFESTS, "ck-test.json")
SCRATCH_ROOT = os.path.join(M, "ck-run")

# --------------------------------------------------------------------------------------------
# Generic helpers (patterns copied from the H8 reference suite)
# --------------------------------------------------------------------------------------------


def write(path, data, mode=None):
    if isinstance(data, str):
        data = data.encode()
    parent = os.path.dirname(path)
    probe = parent
    while not os.path.exists(probe):
        probe = os.path.dirname(probe)
    os.chmod(probe, os.stat(probe).st_mode | stat.S_IWUSR | stat.S_IXUSR)
    os.makedirs(parent, exist_ok=True)
    os.chmod(parent, os.stat(parent).st_mode | stat.S_IWUSR | stat.S_IXUSR)
    if os.path.islink(path):
        os.unlink(path)
    elif os.path.exists(path):
        os.chmod(path, os.stat(path).st_mode | stat.S_IWUSR)
    with open(path, "wb") as handle:
        handle.write(data)
    if mode is not None:
        os.chmod(path, mode)


def read(path):
    try:
        with open(path, errors="replace") as handle:
            return handle.read()
    except OSError as error:
        return "<unreadable %s>" % error


def remove_any(path):
    parent = os.path.dirname(path)
    if os.path.isdir(parent):
        os.chmod(parent, os.stat(parent).st_mode | stat.S_IWUSR | stat.S_IXUSR)
    if os.path.islink(path) or os.path.isfile(path):
        os.unlink(path)
    elif os.path.isdir(path):
        make_writable(path)
        shutil.rmtree(path)


def tail(text, n=500):
    return " ".join(str(text).split())[-n:]


def child_env():
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("SEP_", "CK_", "SB_", "GIT_"))}
    env.update({
        "HOME": HOME,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "SEP_ROLES": ROLES_FILE,
        "SEP_GIT_DIR": os.path.join(REPO, ".git"),
        "SEP_MANIFESTS": MANIFESTS,
        "SEP_COLLECTED": COLLECTED,
        "SEP_WS_ANY_DEST": "1",
        "CK_RUN_M": M,
        "CK_RUN_RUNS": RUNS,
        "SB_LOCK_DIR": LOCKS,
        "CK_RUN_STUB": STUB,
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    return env


def call(argv, cwd=None):
    try:
        done = subprocess.run(argv, cwd=cwd or TMP, env=child_env(), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, errors="replace", timeout=240)
    except subprocess.TimeoutExpired:
        return 124, "", "<timeout>"
    return done.returncode, done.stdout, done.stderr


def git(*args):
    code, out, err = call(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false"] + list(args), cwd=REPO)
    if code != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), tail(out + err)))
    return out.strip()


# --------------------------------------------------------------------------------------------
# The stub: records what exists under <scratch> during the call
# --------------------------------------------------------------------------------------------

STUB_SOURCE = r'''
import base64, json, os, stat, sys

RECORDS = __RECORDS__
role, cmd, cls, scratch, m = sys.argv[1:6]
files, dirs = {}, []
root_mode = stat.S_IMODE(os.stat(scratch).st_mode)
for root, subdirs, names in os.walk(scratch, followlinks=False):
    rel_root = os.path.relpath(root, scratch)
    for d in subdirs:
        full = os.path.join(root, d)
        rel = os.path.normpath(os.path.join(rel_root, d))
        if os.path.islink(full):
            files[rel] = {"link": os.readlink(full), "mode": stat.S_IMODE(os.lstat(full).st_mode), "b64": None}
        else:
            dirs.append(rel)
    for n in names:
        full = os.path.join(root, n)
        rel = os.path.normpath(os.path.join(rel_root, n))
        entry = {"link": None, "mode": stat.S_IMODE(os.lstat(full).st_mode), "b64": None}
        if os.path.islink(full):
            entry["link"] = os.readlink(full)
        else:
            try:
                with open(full, "rb") as h:
                    entry["b64"] = base64.b64encode(h.read(2000000)).decode()
            except OSError:
                pass
        files[rel] = entry

number = len(os.listdir(RECORDS))
with open(os.path.join(RECORDS, "rec-%04d.json" % number), "w") as h:
    json.dump({"role": role, "cmd": cmd, "cls": cls, "scratch": scratch, "m": m,
               "root_mode": root_mode, "files": files, "dirs": dirs}, h)

base = os.path.basename(os.path.normpath(scratch))
log = os.path.join(m, ("compile-%s.log" if cmd == "compile" else "build-%s.log") % base)
with open(log, "w") as h:
    h.write("BUILD SUCCESSFUL\n")
if cmd != "compile":
    name = cls if cls not in ("-", "") else "AllTests"
    name = name.strip("*").split(".")[-1]
    out = os.path.join(m, "results", base)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "TEST-com.example.%s.xml" % name), "w") as h:
        h.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<testsuite name="com.example.%s" tests="1" failures="0" errors="0" skipped="0" time="0.001">'
                '<testcase name="works" classname="com.example.%s" time="0.001"/></testsuite>\n' % (name, name))
sys.exit(0)
'''


def records():
    try:
        return sorted(os.listdir(RECORDS))
    except OSError:
        return []


def scratch_entries():
    try:
        return sorted(os.listdir(SCRATCH_ROOT))
    except OSError:
        return []


# --------------------------------------------------------------------------------------------
# Fixture contents
# --------------------------------------------------------------------------------------------


def doc(path):
    return ("// MARK_%s %s\n" % (re.sub(r"\W", "_", path).upper(), path)).encode()


LISTED = "app/src/test/java/com/example/ListedTest.kt"
LISTED2 = "app/src/test/java/com/example/ListedPlainTest.java"
UNLISTED = "app/src/test/java/com/example/UnlistedTest.kt"
UNLISTED2 = "app/src/test/java/com/example/deep/UnlistedJavaTest.java"
TEST_RES = ["app/src/test/resources/data.txt", "app/src/test/resources/nested/more.json"]
AGENT_NEW = "app/src/test/java/com/example/agent/AgentNewTest.kt"
AGENT_LISTED = b"// MARK_AGENT_CHANGED_LISTED class ListedTest\n"
AGENT_NEW_BYTES = b"package com.example.agent\n// MARK_AGENT_NEW_FILE\nclass AgentNewTest\r\n"

KEPT_ROOT = [".env.example", "build.gradle.kts", "settings.gradle.kts", "gradle.properties",
             "gradle/wrapper/x.properties", "gradlew", "gradlew.bat", "app/build.gradle.kts",
             "app/proguard-rules.pro"]
KEPT_MAIN = ["app/src/main/java/com/example/Calc.kt", "app/src/main/AndroidManifest.xml",
             "app/src/main/res/x.txt", "app/src/main/debug/X.kt", "app/src/main/res/blob.bin"]
EXTRAS = ["README.md", "docs/a.md", "public/x/spec.md", "scripts/x.py", ".github/w.yml", ".gitignore",
          "metadata.json", ".editorconfig", "extra/y.txt", "app/.gitignore", "app/extra/x.txt"]
ANDROID_TEST = "app/src/androidTest/java/com/example/I.kt"
TRAPS = ["gradle-extra/a.txt", "gradlew.sh", ".env.example.bak", "app/build.gradle.kts.bak",
         "app/proguard-rules.pro.bak", "settings.gradle.kts.bak", "gradle.properties.orig"]
CALC = "app/src/main/java/com/example/Calc.kt"

KEEP_EXACT = {".env.example", "build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradle",
              "gradlew", "gradlew.bat", "app/build.gradle.kts", "app/proguard-rules.pro",
              "app/src/main", "app/src/test"}
KEEP_PREFIX = ("gradle/", "app/src/main/", "app/src/test/")


def is_kept(rel):
    return rel in KEEP_EXACT or rel.startswith(KEEP_PREFIX)


def plain(v):
    return v[1] if isinstance(v, tuple) and v[0] == "exec" else v


def is_link(v):
    return isinstance(v, tuple) and v[0] == "link"


def base_files():
    f = {}
    for rel in (KEPT_ROOT + KEPT_MAIN + [LISTED, LISTED2, UNLISTED, UNLISTED2] + TEST_RES
                + EXTRAS + [ANDROID_TEST] + TRAPS):
        f[rel] = doc(rel)
    f[CALC] = b"package com.example\nclass Calc { fun add(a: Int, b: Int) = a + b } // MARK_CALC\n"
    f["gradlew"] = ("exec", b"#!/bin/sh\nexit 0\n")
    f["app/src/main/res/blob.bin"] = bytes(range(256)) + b"MARK_BLOB\r\n"
    return f


def without(files, *rels):
    out = dict(files)
    for rel in rels:
        out.pop(rel, None)
    return out


def add(files, extra):
    out = dict(files)
    for rel, v in extra.items():
        out[rel] = doc(rel) if v is None else v
    return out


def ancestors(rel):
    parts = rel.split("/")
    return ["/".join(parts[:i]) for i in range(1, len(parts))]


def expected_tree(files, listed):
    exp = {}
    for rel, v in files.items():
        if is_link(v) or not is_kept(rel):
            continue
        if rel.startswith("app/src/test/") and rel.endswith((".kt", ".java")) and rel not in listed:
            continue
        exp[rel] = plain(v)
    return exp


def make_rev(files):
    if not os.path.isdir(os.path.join(REPO, ".git")):
        os.makedirs(REPO, exist_ok=True)
        git("init", "-q")
    for name in os.listdir(REPO):
        if name != ".git":
            remove_any(os.path.join(REPO, name))
    for rel, v in files.items():
        path = os.path.join(REPO, rel)
        if is_link(v):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            os.symlink(v[1], path)
        elif isinstance(v, tuple) and v[0] == "exec":
            write(path, v[1], 0o755)
        else:
            write(path, v)
    git("add", "-A", "-f")
    git("commit", "-q", "--allow-empty", "-m", "fixture %d" % len(RESULTS))
    return git("rev-parse", "HEAD")


def role_config():
    git_dir = os.path.join(REPO, ".git")
    build_files = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew",
                   "app/build.gradle.kts"]
    roles = {}
    for name, ws in WS.items():
        role = {"workspace": ws, "tools": ["Read", "Write"], "read_roots": [ws],
                "deny": [git_dir], "deny_write": [git_dir], "bash_forms": []}
        if name == "ck-test":
            role["archive_paths"] = ["app/src/test", "README.md", "build.gradle.kts"]
            role["write_roots"] = [os.path.join(ws, "app/src/test")]
            role["hidden_reads"] = [os.path.join(ws, "app/src/test")]
            role["new_file_roots"] = [os.path.join(ws, "app/src/test/java/com/example/agent")]
            role["modify_manifest"] = MANIFEST
        else:
            role["archive_paths"] = ["app/src/main"] + build_files
            role["write_roots"] = [os.path.join(ws, "app/src/main" if name == "ck-code"
                                                else "mutants/MUTANTS.json")]
        roles[name] = role
    return {"roles": roles}


MUTANT_ID = "M1"
MUTANTS = [{"id": MUTANT_ID, "description": "flip add", "expected_effect": "sum is wrong",
            "edits": [{"file": CALC, "old": "a + b", "new": "a - b"}]}]


class Prep:
    def __init__(self, rev=None, error=None):
        self.rev, self.error = rev, error


class Run:
    def __init__(self, code=None, stdout="", stderr="", new=(), left=(), error=None):
        self.code, self.stdout, self.stderr = code, stdout, stderr
        self.out = stdout + stderr
        self.new, self.left, self.error = list(new), list(left), error


def setup_dirs():
    for directory in (MANIFESTS, COLLECTED, M, RUNS, LOCKS, RECORDS, HOME, WSDIR, REPO):
        os.makedirs(directory, exist_ok=True)
    write(STUB, "#!%s\n" % sys.executable + STUB_SOURCE.replace("__RECORDS__", repr(RECORDS)), 0o755)
    write(ROLES_FILE, json.dumps(role_config(), indent=2))


def prep(files, modify=(), roles=("ck-test",)):
    if CANNOT:
        return Prep(error=CANNOT)
    try:
        rev = make_rev(files)
    except (RuntimeError, OSError) as error:
        return Prep(error="fixture could not be built: %s" % tail(error))
    for role in WS:
        remove_any(WS[role])
    for name in os.listdir(MANIFESTS):
        remove_any(os.path.join(MANIFESTS, name))
    for role in roles:
        argv = [sys.executable, "-B", SB_WS, "build", role, "--rev", rev]
        if role == "ck-test":
            for path in modify:
                argv += ["--modify", path]
        code, out, err = call(argv)
        if code != 0:
            return Prep(error="prep failed: sb_ws build %s exited %s: %s" % (role, code, tail(out + err)))
    if "ck-mutant" in roles:
        try:
            write(os.path.join(WS["ck-mutant"], "mutants", "MUTANTS.json"), json.dumps(MUTANTS, indent=2))
        except OSError as error:
            return Prep(error="prep failed: cannot write MUTANTS.json: %s" % error)
    return Prep(rev=rev)


def agent_write(prep_obj, rel, data):
    if prep_obj.error:
        return
    try:
        write(os.path.join(WS["ck-test"], rel), data)
    except OSError as error:
        prep_obj.error = "prep failed: agent write %s: %s" % (rel, error)


def execute(prep_obj, argv_full):
    if prep_obj.error:
        return Run(error=prep_obj.error)
    before = set(records())
    left_before = set(scratch_entries())
    code, out, err = call(argv_full)
    new = []
    for n in records():
        if n not in before:
            try:
                new.append(json.loads(read(os.path.join(RECORDS, n))))
            except ValueError:
                new.append({"role": "?", "files": {}, "dirs": [], "root_mode": None, "scratch": ""})
    left = [n for n in scratch_entries() if n not in left_before]
    return Run(code, out, err, new, left)


def runner(prep_obj, *args):
    return execute(prep_obj, [sys.executable, "-I", "-B", CK_RUN] + list(args))


def digest_tree(top):
    out = {}
    if not os.path.lexists(top):
        return out
    for root, dirs, files in os.walk(top):
        for n in sorted(dirs + files):
            full = os.path.join(root, n)
            rel = os.path.relpath(full, top)
            try:
                st = os.lstat(full)
                if stat.S_ISLNK(st.st_mode):
                    out[rel] = ("l", os.readlink(full))
                elif stat.S_ISDIR(st.st_mode):
                    out[rel] = ("d", stat.S_IMODE(st.st_mode))
                else:
                    with open(full, "rb") as h:
                        out[rel] = ("f", stat.S_IMODE(st.st_mode), hashlib.sha1(h.read()).hexdigest())
            except OSError as error:
                out[rel] = ("err", str(error))
    return out


def state_digest():
    return {"repo": digest_tree(REPO), "ws": digest_tree(WSDIR), "manifests": digest_tree(MANIFESTS)}


def digest_diff(a, b):
    diffs = []
    for part in a:
        for key in sorted(set(a[part]) | set(b[part])):
            if a[part].get(key) != b[part].get(key):
                diffs.append("%s:%s" % (part, key))
    return diffs


def snapshot_ws():
    saved = p("snapshot")
    make_writable(saved)
    shutil.rmtree(saved, ignore_errors=True)
    shutil.copytree(WS["ck-test"], saved, symlinks=True)
    return saved


def restore_ws(saved):
    if saved is None:
        return
    remove_any(WS["ck-test"])
    shutil.copytree(saved, WS["ck-test"], symlinks=True)


# --------------------------------------------------------------------------------------------
# Assertions over a run
# --------------------------------------------------------------------------------------------


def chk(name, run, fn):
    if run is None or run.error:
        check(name, False, run.error if run is not None else "no run")
        return False
    try:
        res = fn(run)
    except Exception as error:  # an assertion helper must never take the suite down
        check(name, False, "assertion helper raised %r" % (error,))
        return False
    ok, detail = res if isinstance(res, tuple) else (res, "")
    return check(name, ok, detail)


def ran(r, role="ck-test"):
    ok = r.code == 0 and len(r.new) == 1 and r.new[0].get("role") == role
    return ok, "exit=%s stub_runs=%d roles=%s output=%s" % (
        r.code, len(r.new), [n.get("role") for n in r.new], tail(r.out))


def fbytes(rec, rel):
    entry = rec["files"].get(rel)
    if entry is None or entry.get("b64") is None or entry.get("link") is not None:
        return None
    return base64.b64decode(entry["b64"])


def compare(rec, files, exp, skip_bytes=()):
    present = rec["files"]
    missing = sorted(q for q in exp if q not in present)
    wrong = sorted(q for q in exp if q in present and q not in skip_bytes and fbytes(rec, q) != exp[q])
    rev_paths = set(files)
    for rel in list(files):
        rev_paths.update(ancestors(rel))
    allowed = set(exp) | {"app/src/test"}
    for rel in list(exp):
        allowed.update(ancestors(rel))
    actual = (set(present) | set(rec["dirs"])) - {"."}
    extra = sorted(q for q in actual if q in rev_paths and q not in allowed)
    return missing, wrong, extra


def empty_dirs(rec, allowed_empty=("app/src/test",)):
    entries = set(rec["files"])
    bad = []
    for d in rec["dirs"]:
        if d == "." or d in allowed_empty:
            continue
        if not any(f.startswith(d + "/") for f in entries):
            bad.append(d)
    return sorted(bad)


def alive(r, files, exp, role="ck-test", skip_bytes=()):
    """Problems that would make an absence assertion vacuous."""
    ok, detail = ran(r, role)
    if not ok:
        return ["run did not happen normally: " + detail]
    missing, wrong, _ = compare(r.new[0], files, exp, skip_bytes)
    probs = []
    if missing:
        probs.append("kept files missing: %s" % missing[:6])
    if wrong:
        probs.append("kept files with wrong bytes: %s" % wrong[:6])
    return probs


def refusal_line(r):
    for line in r.out.splitlines():
        if line.startswith("RUNNER REFUSED:"):
            return line
    return None


def refused(r, names=()):
    probs = []
    if r.code != 3:
        probs.append("exit %s (want 3)" % r.code)
    line = refusal_line(r)
    if line is None:
        probs.append("no output line starting RUNNER REFUSED:")
    else:
        for n in names:
            if n not in line:
                probs.append("refusal line does not name %r: %r" % (n, line[:200]))
    if r.new:
        probs.append("stub was called %d time(s)" % len(r.new))
    if r.left:
        probs.append("scratch folder left under CK_RUN_M/ck-run: %s" % r.left)
    return (not probs), "; ".join(probs) + " | output=" + tail(r.out, 300)


def three(cls="ListedTest"):
    return [("compile", ["ck-test", "compile"]),
            ("test", ["ck-test", "test", cls]),
            ("test-all", ["ck-test", "test-all"])]


R0OK = {}


def gated(key, result):
    if not R0OK.get(key):
        return False, "control failed or not run: R0 did not run normally for %s, so this result proves nothing" % key
    return result


def tree_cases(tag, argv, r, files, exp, role="ck-test", skip_bytes=()):
    lab = " ".join(argv)
    chk("%s: %s starts the stub once and exits 0" % (tag, lab), r, lambda x: ran(x, role))

    def t2(x):
        ok, d = ran(x, role)
        if not ok:
            return False, d
        missing, wrong, _ = compare(x.new[0], files, exp, skip_bytes)
        return not missing and not wrong, "missing=%s wrong_bytes=%s" % (missing[:8], wrong[:8])
    chk("%s: %s every kept file present with the revision's bytes (T2)" % (tag, lab), r, t2)

    def t1(x):
        probs = alive(x, files, exp, role, skip_bytes)
        _, _, extra = compare(x.new[0], files, exp, skip_bytes) if x.new else ([], [], [])
        if extra:
            probs.append("revision paths outside the keep list present: %s" % extra[:10])
        return not probs, "; ".join(probs)
    chk("%s: %s no revision path outside the keep list in the tree (T1; run proven by kept files)"
        % (tag, lab), r, t1)

    def t4(x):
        probs = alive(x, files, exp, role, skip_bytes)
        bad = empty_dirs(x.new[0]) if x.new else []
        if bad:
            probs.append("empty folders: %s" % bad[:10])
        return not probs, "; ".join(probs)
    chk("%s: %s no empty folder (T4; run proven by kept files)" % (tag, lab), r, t4)


def absent_paths(r, files, exp, paths, role="ck-test"):
    probs = alive(r, files, exp, role)
    tree = (set(r.new[0]["files"]) | set(r.new[0]["dirs"])) if r.new else set()
    found = [q for q in paths if q in tree or any(t.startswith(q + "/") for t in tree)]
    if found:
        probs.append("present but must be absent: %s" % found)
    return not probs, "; ".join(probs)


# --------------------------------------------------------------------------------------------
# The cases
# --------------------------------------------------------------------------------------------

RUN_R0 = {}
EXP_R0 = {}

HARNESS = '''import sys, os
sys.path.insert(0, %r); sys.path.insert(0, %r)
import sb_ws
%s
import ck_run
sys.argv = %r
ck_run.main()
'''


def harness_run(p_obj, exc, argv):
    patch = ("_orig = sb_ws.archive_into\n"
             "def _boom(*a, **k):\n"
             "    if sys._getframe(1).f_globals.get('__name__') == 'ck_run': raise %s\n"
             "    return _orig(*a, **k)\n"
             "sb_ws.archive_into = _boom" % exc) if exc else ""
    code = HARNESS % (os.path.join(SUT, "runner"), SUT, patch, ["ck_run.py"] + argv)
    return execute(p_obj, [sys.executable, "-I", "-B", "-c", code])


def section_r0():
    files = base_files()
    listed = [LISTED, LISTED2]
    p0 = prep(files, listed, roles=("ck-test", "ck-code", "ck-mutant"))
    agent_write(p0, LISTED, AGENT_LISTED)
    agent_write(p0, AGENT_NEW, AGENT_NEW_BYTES)
    saved = snapshot_ws() if not p0.error else None
    exp = expected_tree(files, listed)
    exp[LISTED] = AGENT_LISTED
    exp[AGENT_NEW] = AGENT_NEW_BYTES
    runs = {}
    EXP_R0.update(exp)

    for key, argv in three("ListedTest"):
        lab = " ".join(argv)
        pre = state_digest() if not p0.error else None
        r = runner(p0, *argv)
        post = state_digest() if not p0.error else None
        runs[key] = r
        RUN_R0[key] = r
        R0OK[key] = bool(not r.error and ran(r)[0] and not compare(r.new[0], files, exp)[0])
        tag = "R0"
        tree_cases(tag, argv, r, files, exp)
        chk("R0 control: %s the scratch root lives under CK_RUN_M/ck-run (so the 'no scratch folder remains' "
            "checks are meaningful)" % lab, r,
            lambda x: (bool(x.new) and os.path.realpath(x.new[0]["scratch"]).startswith(
                os.path.realpath(SCRATCH_ROOT) + os.sep), "scratch=%s" % (x.new[0]["scratch"] if x.new else None)))
        chk("T1 %s: the listed prefix traps of the fixture are absent" % lab, r,
            lambda x: absent_paths(x, files, exp, TRAPS))
        chk("T1 %s: documents, dot files, unknown folders and scripts outside the list are absent" % lab, r,
            lambda x: absent_paths(x, files, exp, EXTRAS))
        chk("T1 %s: app/src/androidTest is absent (file and folder), control: the run proceeded normally" % lab, r,
            lambda x: absent_paths(x, files, exp, ["app/src/androidTest"]))
        chk("T1 %s: unlisted test sources are absent, control: listed tests and resources present" % lab, r,
            lambda x: absent_paths(x, files, exp, [UNLISTED, UNLISTED2]))

        def nested(x):
            ok, d = ran(x)
            if not ok:
                return False, d
            bad = [q for q in ("app/src/main/debug/X.kt", "app/src/main/res/x.txt")
                   if fbytes(x.new[0], q) != files[q]]
            return not bad, "missing or wrong: %s" % bad
        chk("T1 %s: nested unknown folders below main/ are kept (main/debug/X.kt, main/res/x.txt)" % lab, r, nested)

        def t3(x):
            ok, d = ran(x)
            if not ok:
                return False, d
            rec = x.new[0]
            bad = []
            if fbytes(rec, LISTED) != AGENT_LISTED:
                bad.append("changed listed test has not the agent's bytes")
            if fbytes(rec, AGENT_NEW) != AGENT_NEW_BYTES:
                bad.append("new agent file missing or has other bytes")
            if fbytes(rec, LISTED2) != files[LISTED2]:
                bad.append("untouched listed test lost its revision bytes")
            return not bad, "; ".join(bad)
        chk("T3 %s: agent's new file and changed listed test are present with the agent's bytes" % lab, r, t3)

        def test_res(x):
            ok, d = ran(x)
            if not ok:
                return False, d
            bad = [q for q in TEST_RES if fbytes(x.new[0], q) != files[q]]
            return not bad, "non-source test resources missing or wrong: %s" % bad
        chk("T1/T2 %s: non-source files under app/src/test stay with revision bytes" % lab, r, test_res)

        def exec_bit(x):
            ok, d = ran(x)
            if not ok:
                return False, d
            entry = x.new[0]["files"].get("gradlew")
            if entry is None:
                return False, "gradlew missing"
            return bool(entry["mode"] & stat.S_IXUSR), "gradlew mode=%o" % entry["mode"]
        chk("%s: a kept gradlew keeps its executable bit" % lab, r, exec_bit)
        chk("%s: scratch root mode as the stub sees it is exactly 0o2770" % lab, r,
            lambda x: (bool(x.new) and x.new[0]["root_mode"] == 0o2770,
                       "mode=%s" % (oct(x.new[0]["root_mode"]) if x.new and x.new[0]["root_mode"] is not None else None)))
        if not p0.error:
            diffs = digest_diff(pre, post)
            check("%s: the fixture repository, the workspaces and the manifests are unchanged by the run" % lab,
                  not diffs and not r.error, "changed: %s" % diffs[:8])
        else:
            check("%s: the fixture repository, the workspaces and the manifests are unchanged by the run" % lab,
                  False, p0.error)
        if not p0.error:
            restore_ws(saved)

    # T7: another role's archive_paths does not matter.
    base_rec = runs["compile"].new[0] if (runs["compile"].new and not runs["compile"].error) else None

    def sig(rec):
        return ({k: (v["b64"], v["link"]) for k, v in rec["files"].items()}, sorted(rec["dirs"]))
    original_roles = read(ROLES_FILE) if not CANNOT else ""
    variants = [
        ("ck-code archive_paths gains docs, README.md and extra", {"ck-code": ["app/src/main", "README.md", "docs", "extra"]}),
        ("ck-mutant archive_paths reduced to app/src/main", {"ck-mutant": ["app/src/main"]}),
        ("ck-code and ck-mutant archive_paths replaced by scripts and public",
         {"ck-code": ["scripts", "public"], "ck-mutant": ["scripts", "public"]}),
    ]
    for desc, change in variants:
        r = Run(error=p0.error or (None if base_rec else "baseline run missing"))
        if not r.error:
            cfg = json.loads(original_roles)
            for role, paths in change.items():
                cfg["roles"][role]["archive_paths"] = paths
            write(ROLES_FILE, json.dumps(cfg, indent=2))
            changed = json.loads(read(ROLES_FILE))
            really = all(changed["roles"][k]["archive_paths"] == v for k, v in change.items())
            r = runner(p0, "ck-test", "compile")
            write(ROLES_FILE, original_roles)
            restore_ws(saved)
            if not really:
                r = Run(error="control failed: the roles file was not changed")
        chk("T7 (guard): %s, the ck-test tree is identical to the baseline run [control: the baseline R0 "
            "compile run exists and its tree holds the kept files]" % desc, r,
            lambda x: ((ran(x)[0] and not compare(x.new[0], files, exp)[0] and sig(x.new[0]) == sig(base_rec)),
                       ran(x)[1] + " same_tree=%s" % (sig(x.new[0]) == sig(base_rec) if x.new else None)))

    # T6: in-process harness.
    for key, argv in three("ListedTest"):
        ctrl = harness_run(p0, None, ["ck-test"] + argv[1:]) if not p0.error else Run(error=p0.error)
        if not p0.error:
            restore_ws(saved)
        ctrl_ok = bool(not ctrl.error and ran(ctrl)[0] and "Traceback" not in ctrl.stderr)
        chk("T6 control: the same harness WITHOUT the patch runs ck-test %s normally (stub called, exit 0, "
            "no Traceback)" % " ".join(argv[1:]), ctrl,
            lambda x: (ran(x)[0] and "Traceback" not in x.stderr, ran(x)[1] + " stderr=" + tail(x.stderr, 300)))
        for exc in ('RuntimeError("x")', "SystemExit(2)"):
            r = harness_run(p0, exc, argv) if not p0.error else Run(error=p0.error)
            if not p0.error:
                restore_ws(saved)

            def t6(x, key=key):
                if not ctrl_ok:
                    return False, "control failed: the unpatched harness did not run normally"
                probs = []
                if x.code != 3:
                    probs.append("exit %s (want 3)" % x.code)
                if not any(l.startswith("RUNNER REFUSED:") for l in x.stdout.splitlines()):
                    probs.append("stdout has no line starting RUNNER REFUSED:")
                if x.new:
                    probs.append("stub was called")
                if x.left:
                    probs.append("scratch folder remains: %s" % x.left)
                if "Traceback" in x.stderr:
                    probs.append("Traceback on stderr")
                return not probs, "; ".join(probs) + " | stdout=%s stderr=%s" % (tail(x.stdout, 200), tail(x.stderr, 300))
            chk("T6: archive_into raising %s makes ck-test %s refused (exit 3, RUNNER REFUSED: on stdout, stub "
                "never called, no scratch folder, no Traceback) [control: the same harness without the patch "
                "runs normally]" % (exc, " ".join(argv[1:])), r, t6)

    # T5: ck-code and ck-mutant keep their extras and have no app/src/test.
    full_keep = {k: plain(v) for k, v in files.items() if not k.startswith("app/src/test/")
                 and not k.startswith("app/src/androidTest/") and k not in TRAPS}
    for role, argv in (("ck-code", ["ck-code", "compile"]), ("ck-mutant", ["ck-mutant", "compile", MUTANT_ID])):
        pre = state_digest() if not p0.error else None
        r = runner(p0, *argv)
        post = state_digest() if not p0.error else None
        lab = " ".join(argv)
        skip = (CALC,) if role == "ck-mutant" else ()
        chk("T5 %s: the stub is called once for the role and the run exits 0" % lab, r, lambda x: ran(x, role))

        def t5(x, skip=skip, role=role):
            ok, d = ran(x, role)
            if not ok:
                return False, d
            rec = x.new[0]
            bad = [q for q in full_keep if q not in rec["files"]
                   or (q not in skip and fbytes(rec, q) != full_keep[q])]
            return not bad, "missing or wrong: %s" % bad[:10]
        chk("T5 %s: the tree still has the top-level and app/ extras (documents included) and the kept files "
            "[control: run proven by the stub record]" % lab, r, t5)

        def t5b(x, role=role):
            ok, d = ran(x, role)
            if not ok:
                return False, d
            rec = x.new[0]
            found = [q for q in list(rec["files"]) + rec["dirs"]
                     if q == "app/src/test" or q.startswith("app/src/test/")]
            return not found, "test paths present: %s" % found[:6]
        chk("T5 %s: no app/src/test in the tree [control: run proven by the stub record]" % lab, r, t5b)
        if not p0.error:
            diffs = digest_diff(pre, post)
            check("T5 %s: repository, workspaces and manifests unchanged by the run" % lab,
                  not diffs and not r.error, "changed: %s" % diffs[:8])
        else:
            check("T5 %s: repository, workspaces and manifests unchanged by the run" % lab, False, p0.error)
    return files


def refusal_group(tag, files, names=(), modify=None, cls="ListedTest", control="R0 runs normally"):
    listed = [LISTED, LISTED2] if modify is None else modify
    p_ = prep(files, listed)
    for key, argv in three(cls):
        r = runner(p_, *argv)
        chk("%s: %s refused (exit 3, RUNNER REFUSED: line, stub never called, no scratch folder) [control: %s]"
            % (tag, " ".join(argv), control), r, lambda x, key=key: gated(key, refused(x, names)))
    return p_


def section_t2b(r0):
    # keep-list entry missing from the revision
    f = without(r0, "gradlew.bat")
    listed = [LISTED, LISTED2]
    p_ = prep(f, listed)
    exp = expected_tree(f, listed)
    for key, argv in three("ListedTest"):
        r = runner(p_, *argv)
        tree_cases("T2b no gradlew.bat in the revision [control: R0 has it and runs]", argv, r, f, exp)
        chk("T2b no gradlew.bat in the revision: %s gradlew.bat absent and the run proceeds" % " ".join(argv), r,
            lambda x: absent_paths(x, f, exp, ["gradlew.bat"]))

    # several keep-list entries missing, including the whole gradle folder
    sparse = {"build.gradle.kts": doc("build.gradle.kts"), CALC: doc(CALC), "README.md": doc("README.md"),
              "gradlew.sh": doc("gradlew.sh"), "docs/a.md": doc("docs/a.md")}
    p_ = prep(sparse, [])
    exp = expected_tree(sparse, [])
    for key, argv in three("AnyTest"):
        r = runner(p_, *argv)
        tree_cases("T2b sparse revision [control: R0]", argv, r, sparse, exp)
        chk("T2b sparse revision: %s no placeholder for absent entries (gradle folder, gradlew.bat, .env.example)"
            % " ".join(argv), r,
            lambda x: absent_paths(x, sparse, exp, ["gradle", "gradlew.bat", ".env.example", "gradlew",
                                                    "gradle.properties"]))

    # NO keep-list entry: refused, exit 3. Control: the same fixture plus one kept file.
    nokeep = {"README.md": doc("README.md"), "docs/a.md": doc("docs/a.md"), "app/extra/x.txt": doc("app/extra/x.txt"),
              "gradlew.sh": doc("gradlew.sh"), ".env.example.bak": doc(".env.example.bak"),
              "gradle-extra/a.txt": doc("gradle-extra/a.txt"), "scripts/x.py": doc("scripts/x.py")}
    onekeep = dict(nokeep)
    onekeep[".env.example"] = doc(".env.example")
    pc = prep(onekeep, [])
    ctrl = {}
    for key, argv in three("AnyTest"):
        r = runner(pc, *argv)
        ctrl[key] = bool(not r.error and ran(r)[0] and set(r.new[0]["files"]) == {".env.example"})
        chk("T2b control: the fixture plus one kept file (.env.example) runs %s and the tree is exactly that file"
            % " ".join(argv), r,
            lambda x: (ran(x)[0] and set(x.new[0]["files"]) == {".env.example"},
                       ran(x)[1] + " files=%s" % sorted(x.new[0]["files"])[:8] if x.new else ran(x)[1]))
    pn = prep(nokeep, [])
    for key, argv in three("AnyTest"):
        r = runner(pn, *argv)
        chk("T2b no keep-list entry in the revision: %s refused (exit 3, RUNNER REFUSED:, not 2, no scratch "
            "folder, stub never called) [control: same fixture plus .env.example runs normally]" % " ".join(argv),
            r, lambda x, key=key: ((ctrl.get(key), "control failed") if not ctrl.get(key) else refused(x)))


def section_t3b(r0):
    f = {k: v for k, v in r0.items() if (is_kept(k) and not k.startswith("app/src/test/")) or k in EXTRAS}
    agent = "app/src/test/java/com/example/agent/OnlyAgentTest.kt"
    data = b"package com.example.agent\n// MARK_ONLY_AGENT\nclass OnlyAgentTest\n"
    p_ = prep(f, [])
    agent_write(p_, agent, data)
    exp = expected_tree(f, [])
    exp[agent] = data
    allowed = {"app/src/test"} | set(ancestors(agent)) | {"app/src/test/java/com/example/agent"}
    for key, argv in three("OnlyAgentTest"):
        r = runner(p_, *argv)
        lab = " ".join(argv)
        tree_cases("T3 empty overlay parent (no app/src/test in R1)", argv, r, f, exp)

        def only(x):
            ok, d = ran(x)
            if not ok:
                return False, d
            rec = x.new[0]
            under = sorted(q for q in rec["files"] if q.startswith("app/src/test/"))
            dirs = sorted(q for q in rec["dirs"] if q.startswith("app/src/test") and q not in allowed)
            probs = []
            if under != [agent]:
                probs.append("files under app/src/test: %s" % under)
            if fbytes(rec, agent) != data:
                probs.append("agent file bytes differ")
            if dirs:
                probs.append("unexpected folders under app/src/test: %s" % dirs)
            return not probs, "; ".join(probs)
        chk("T3 R1 has no app/src/test: %s the stub sees exactly the agent's file with its bytes and nothing "
            "else below app/src/test [control: kept main and build files present]" % lab, r,
            lambda x: (only(x)[0] and not alive(x, f, exp), only(x)[1] + "; ".join(alive(x, f, exp))))

    # T4: app/src/test has no file left after pruning
    f2 = {k: v for k, v in r0.items() if is_kept(k) and not k.startswith("app/src/test/")}
    f2["app/src/test/java/com/example/OnlySourceTest.kt"] = doc("only")
    p_ = prep(f2, [])
    exp = expected_tree(f2, [])
    for key, argv in three("OnlySourceTest"):
        r = runner(p_, *argv)
        tree_cases("T4 only an unlisted test source under app/src/test (folder app/src/test itself may remain)",
                   argv, r, f2, exp)


def section_t8(r0):
    listed = [LISTED, LISTED2]
    for desc, extra in (
            ("symlink to a file inside app/src/main", {"app/src/main/link": ("link", "java/com/example/Calc.kt")}),
            ("symlink to a folder inside app/src/main", {"app/src/main/dlink": ("link", "java")}),
            ("symlink inside gradle/wrapper", {"gradle/wrapper/lnk": ("link", "x.properties")})):
        refusal_group("T8 " + desc, add(r0, extra), control="R0, the same fixture without the symlink, runs normally")
    # outside the list
    f = add(r0, {"docs/link": ("link", "a.md"), "scripts/dirlink": ("link", "../docs")})
    p_ = prep(f, listed)
    exp = expected_tree(f, listed)
    for key, argv in three("ListedTest"):
        r = runner(p_, *argv)
        tree_cases("T8 tracked symlinks outside the list (docs/link, scripts/dirlink) do not refuse "
                   "[control: R0 without them runs]", argv, r, f, exp)
        chk("T8 symlink outside the list: %s docs/link and scripts/dirlink are absent from the tree" % " ".join(argv),
            r, lambda x: absent_paths(x, f, exp, ["docs/link", "scripts/dirlink"]))


def section_t9(r0):
    listed = [LISTED, LISTED2]
    # (a) and (d)
    fa = add(r0, {"app/src/debug/AndroidManifest.xml": None, "app/src/debug/java/com/example/D.kt": None})
    pa = prep(fa, listed, roles=("ck-test", "ck-code", "ck-mutant"))
    for key, argv in three("ListedTest"):
        r = runner(pa, *argv)
        chk("T9a app/src/debug present: %s refused, line names debug, stub never called, no scratch folder "
            "[control: R0 without app/src/debug runs normally]" % " ".join(argv), r,
            lambda x, key=key: gated(key, refused(x, ("debug",))))
    full_keep = {k: plain(v) for k, v in fa.items() if not k.startswith("app/src/test/")
                 and not k.startswith("app/src/androidTest/") and k not in TRAPS}
    for role, argv in (("ck-code", ["ck-code", "compile"]), ("ck-mutant", ["ck-mutant", "compile", MUTANT_ID])):
        r = runner(pa, *argv)
        skip = (CALC,) if role == "ck-mutant" else ()

        def t9d(x, role=role, skip=skip):
            ok, d = ran(x, role)
            if not ok:
                return False, d
            rec = x.new[0]
            bad = [q for q in full_keep if q not in rec["files"]
                   or (q not in skip and fbytes(rec, q) != full_keep[q])]
            tests = [q for q in list(rec["files"]) + rec["dirs"] if q == "app/src/test" or q.startswith("app/src/test/")]
            return (not bad and not tests), "missing/wrong=%s test paths=%s" % (bad[:8], tests[:4])
        chk("T9d %s on the app/src/debug revision is NOT refused and its tree is unchanged (debug files, extras, "
            "no app/src/test) [control: ck-test is refused on this very revision, see T9a]" % " ".join(argv), r, t9d)

    # (b) other variant folders
    variants = {
        "release": ["app/src/release/java/com/example/Rel.kt", "app/src/release/res/rel.txt"],
        "ciDebug": ["app/src/ciDebug/java/com/example/Ci.kt", "app/src/ciDebug/res/ci.txt"],
        "testDebug": ["app/src/testDebug/java/com/example/DebugOnlyTest.kt", "app/src/testDebug/resources/debug.txt"],
        "sharedTest": ["app/src/sharedTest/java/com/example/Shared.kt", "app/src/sharedTest/res/shared.txt"],
    }
    for name, paths in variants.items():
        f = add(r0, {q: None for q in paths})
        refusal_group("T9b app/src/%s present" % name, f, names=(name,),
                      control="R0 without that folder runs normally")

    # (c) controls
    f = without(r0, ANDROID_TEST)
    p_ = prep(f, listed)
    exp = expected_tree(f, listed)
    for key, argv in three("ListedTest"):
        r = runner(p_, *argv)
        tree_cases("T9c CONTROL app/src holds only main and test", argv, r, f, exp)
    for key, argv in three("ListedTest"):
        chk("T9c CONTROL app/src holds main, test and androidTest (R0): %s runs normally and app/src/androidTest "
            "is absent" % " ".join(argv), RUN_R0.get(key),
            lambda x: absent_paths(x, r0, EXP_R0, ["app/src/androidTest"]))

    # (e) exactly one entry
    for desc, extra in (
            ("a single file in app/src/debug", {"app/src/debug/AndroidManifest.xml": None}),
            ("a tracked plain file app/src/.gitignore", {"app/src/.gitignore": None}),
            ("a tracked plain file app/src/notes.txt", {"app/src/notes.txt": None})):
        refusal_group("T9e " + desc, add(r0, extra),
                      control="R0 without it, and the 'inside main/ and test/' revision, run normally")
    y = "app/src/test/release/Y.kt"
    f = add(r0, {"app/src/main/.gitkeep": b"", y: None, "app/src/test/release/Z.txt": None})
    lst = listed + [y]
    p_ = prep(f, lst)
    exp = expected_tree(f, lst)
    for key, argv in three("ListedTest"):
        r = runner(p_, *argv)
        tree_cases("T9e CONTROL dot-file and nested folders INSIDE main/ and test/ (main/.gitkeep, main/debug/X.kt, "
                   "test/release/Y.kt listed, test/release/Z.txt) do not refuse and are kept", argv, r, f, exp)

        def kept(x):
            ok, d = ran(x)
            if not ok:
                return False, d
            bad = [q for q in ("app/src/main/.gitkeep", "app/src/main/debug/X.kt", y, "app/src/test/release/Z.txt")
                   if q not in x.new[0]["files"]]
            return not bad, "missing: %s" % bad
        chk("T9e CONTROL %s: .gitkeep, main/debug/X.kt, test/release/Y.kt and Z.txt are present" % " ".join(argv),
            r, kept)


def section_t10(r0):
    listed = [LISTED, LISTED2]
    new = ["app/src/main/kotlin/com/example/src/testutil/P.kt", "app/src/main/kotlin/com/example/src/test/Q.kt",
           "app/src/main/java/com/example/src/testdata/data.txt", "gradle/src/testdata/G.txt",
           "app/src/test/src/testsupport/R.txt"]
    hidden = "app/src/test/java/com/example/Hidden10Test.kt"
    f = add(r0, {q: None for q in new + [hidden]})
    p_ = prep(f, listed)
    exp = expected_tree(f, listed)
    for key, argv in three("ListedTest"):
        r = runner(p_, *argv)
        lab = " ".join(argv)
        tree_cases("T10 R10 (folder names src/test*, src/testutil, src/testdata, test/src/testsupport inside kept "
                   "folders)", argv, r, f, exp)

        def present(x):
            ok, d = ran(x)
            if not ok:
                return False, d
            bad = [q for q in new if fbytes(x.new[0], q) != f[q]]
            return not bad, "missing or wrong bytes: %s" % bad
        chk("T10 %s: P.kt, Q.kt, data.txt, G.txt and R.txt are PRESENT with the revision's bytes" % lab, r, present)
        chk("T10 CONTROL %s: an unlisted test SOURCE (Hidden10Test.kt) and app/src/androidTest are still absent, "
            "and the folder-name files above are present" % lab, r,
            lambda x: ((absent_paths(x, f, exp, [hidden, "app/src/androidTest"])[0]
                        and present(x)[0]),
                       absent_paths(x, f, exp, [hidden, "app/src/androidTest"])[1] + present(x)[1]))


def main():
    if not CANNOT:
        setup_dirs()
    r0 = base_files()
    section_r0()
    section_t2b(r0)
    section_t3b(r0)
    section_t8(r0)
    section_t9(r0)
    section_t10(r0)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # a broken fixture must never look like success
        import traceback
        traceback.print_exc()
        check("harness: completed without an exception", False, repr(error))
    finish()

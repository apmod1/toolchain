#!/usr/bin/env python3
"""Written by an agent that saw only a signature and behaviour sheet (docs/H8_TEST_SHEET.md); afterwards only the default
program folder and the mutant-file fixture were changed, no assertion.

Black-box test for item H8: hidden tests must not take part in ck-test's build.

Written from the signature sheet only. The programs under test are located
through SEP_UNDER_TEST. Standard library only.

Optional, because the sheet does not give the mutant file format:
  H8_MUTANTS_JSON  path of a MUTANTS.json that is valid for this fixture
  H8_MUTANT_ID     the mutant id to compile (default M1)
"""

import atexit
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
        line += " :: " + " ".join(str(detail).split())[:600]
    print(line, flush=True)
    return bool(ok)


def finish():
    passed = sum(RESULTS)
    print("TOTAL passed %d / %d" % (passed, len(RESULTS)), flush=True)
    sys.exit(0 if RESULTS and passed == len(RESULTS) else 1)


SUT = os.path.abspath(os.environ.get("SEP_UNDER_TEST") or os.path.dirname(os.path.abspath(__file__)))
SB_WS = os.path.join(SUT, "sb_ws.py")
CK_RUN = os.path.join(SUT, "runner", "ck_run.py")

TMP = os.path.realpath(tempfile.mkdtemp(prefix="h8blind-"))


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
SCRATCH_M = p("m")
RUNS = p("runs")
LOCKS = p("locks")
RECORDS = p("records")
STUB = p("stub.py")
OUTSIDE = p("outside")
HOME = p("home")
WS = {r: p("ws", r) for r in ("ck-test", "ck-code", "ck-mutant")}
MANIFEST = os.path.join(MANIFESTS, "ck-test.json")

T = "app/src/test"
BASE = T + "/java/com/example"
AGENT = BASE + "/agent"

BUILD_FILES = {
    "build.gradle.kts": "// root build MARK_BUILD_ROOT\n",
    "settings.gradle.kts": 'include(":app") // MARK_SETTINGS\n',
    "gradle.properties": "org.gradle.daemon=false\n",
    "gradlew": "#!/bin/sh\nexit 99\n",
    "app/build.gradle.kts": "// app build MARK_BUILD_APP\n",
}
MAIN_FILES = {
    "app/src/main/java/com/example/Calc.kt":
        "package com.example\nclass Calc { fun add(a: Int, b: Int) = a + b } // MARK_MAIN_CALC\n",
    "app/src/main/java/com/example/Other.java":
        "package com.example;\npublic class Other {} // MARK_MAIN_OTHER\n",
    "app/src/main/AndroidManifest.xml": "<manifest/>\n",
}
LISTED = BASE + "/ListedTest.kt"
LISTED_PLAIN = BASE + "/ListedPlainTest.java"
FROZEN = BASE + "/FrozenListedTest.kt"
DENIED = BASE + "/DeniedListedTest.kt"
HIDDEN = {
    BASE + "/HiddenAlphaTest.kt": "MARK_HIDDEN_ALPHA",
    BASE + "/HiddenBetaTest.java": "MARK_HIDDEN_BETA",
    BASE + "/deep/er/HiddenDeepTest.kt": "MARK_HIDDEN_DEEP",
    T + "/kotlin/com/example/HiddenKotlinDirTest.kt": "MARK_HIDDEN_KTDIR",
    T + "/HiddenScript.kts": "MARK_HIDDEN_KTS",
    T + "/resources/HiddenInResources.kt": "MARK_HIDDEN_INRES",
}
RESOURCES = {
    T + "/resources/fixtures/data.json": '{"k": "MARK_RES_JSON"}\n',
    T + "/resources/plain.txt": "MARK_RES_TXT\n",
}
OTHER_SETS = {
    "app/src/androidTest/java/com/example/DeviceTest.kt": "MARK_ANDROIDTEST",
    "app/src/androidTest/resources/device.txt": "MARK_ANDROIDTEST_RES",
    "app/src/testDebug/java/com/example/DebugOnlyTest.kt": "MARK_TESTDEBUG",
    "app/src/testDebug/resources/debug.txt": "MARK_TESTDEBUG_RES",
}


def source(path, mark):
    stem = os.path.splitext(os.path.basename(path))[0]
    return "// %s\nclass %s\n" % (mark, stem)


REPO_FILES = {}
REPO_FILES.update(BUILD_FILES)
REPO_FILES.update(MAIN_FILES)
REPO_FILES.update(RESOURCES)
REPO_FILES[LISTED] = source(LISTED, "MARK_LISTED_ORIG")
REPO_FILES[LISTED_PLAIN] = source(LISTED_PLAIN, "MARK_LISTED_PLAIN")
REPO_FILES[FROZEN] = source(FROZEN, "MARK_FROZEN_ORIG")
REPO_FILES[DENIED] = source(DENIED, "MARK_DENIED")
for _path, _mark in list(HIDDEN.items()) + list(OTHER_SETS.items()):
    REPO_FILES[_path] = source(_path, _mark)

SECRET_MARKS = sorted(HIDDEN.values()) + ["MARK_DENIED"]


def write(path, text, mode=None):
    parent = os.path.dirname(path)
    probe = parent
    while not os.path.exists(probe):
        probe = os.path.dirname(probe)
    if probe.startswith(TMP):
        os.chmod(probe, os.stat(probe).st_mode | stat.S_IWUSR)
    os.makedirs(parent, exist_ok=True)
    os.chmod(parent, os.stat(parent).st_mode | stat.S_IWUSR)
    if os.path.exists(path) and not os.path.islink(path):
        os.chmod(path, os.stat(path).st_mode | stat.S_IWUSR)
    with open(path, "w") as handle:
        handle.write(text)
    if mode is not None:
        os.chmod(path, mode)


def read(path):
    try:
        with open(path, errors="replace") as handle:
            return handle.read()
    except OSError as error:
        return "<unreadable %s>" % error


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
        "CK_RUN_M": SCRATCH_M,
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
                              text=True, errors="replace", timeout=180)
    except subprocess.TimeoutExpired:
        return 124, "<timeout>"
    return done.returncode, done.stdout + done.stderr


def git(*args):
    code, out = call(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                      "-c", "commit.gpgsign=false"] + list(args), cwd=REPO)
    if code != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), out))
    return out.strip()


STUB_SOURCE = r'''
import json, os, sys

RECORDS = __RECORDS__
role, cmd, cls, scratch, m = sys.argv[1:6]
files, dirs = {}, []
for root, subdirs, names in os.walk(scratch, followlinks=True):
    rel_root = os.path.relpath(root, scratch)
    here = os.path.realpath(root)
    keep = []
    for d in subdirs:
        full = os.path.join(root, d)
        rel = os.path.normpath(os.path.join(rel_root, d))
        dirs.append(rel)
        if os.path.islink(full):
            files[rel] = {"link": os.readlink(full), "content": None}
            target = os.path.realpath(full)
            if here == target or here.startswith(target + os.sep):
                continue
        if rel.count(os.sep) < 30:
            keep.append(d)
    subdirs[:] = keep
    for n in names:
        full = os.path.join(root, n)
        entry = {"link": os.readlink(full) if os.path.islink(full) else None, "content": None}
        if os.path.isfile(full):
            try:
                with open(full, "rb") as h:
                    entry["content"] = h.read(200000).decode("utf-8", "replace")
            except OSError:
                pass
        files[os.path.normpath(os.path.join(rel_root, n))] = entry

number = len(os.listdir(RECORDS))
with open(os.path.join(RECORDS, "rec-%04d.json" % number), "w") as h:
    json.dump({"role": role, "cmd": cmd, "cls": cls, "scratch": scratch, "m": m,
               "files": files, "dirs": dirs}, h)

# Imitate Gradle: a test filter that matches no source in the tree fails the build.
sources = {}
for rel, entry in files.items():
    stem, ext = os.path.splitext(os.path.basename(rel))
    if rel.startswith("app/src/test/") and ext in (".kt", ".java") and entry["content"] is not None:
        sources[stem] = rel
base = os.path.basename(os.path.normpath(scratch))
ok, selected = True, []
if cmd != "compile":
    if cls == "-":
        selected = sorted(sources)
    else:
        wanted = cls.strip("*").split(".")[-1]
        selected = [wanted] if wanted in sources else []
        ok = bool(selected)
log = os.path.join(m, ("compile-%s.log" if cmd == "compile" else "build-%s.log") % base)
with open(log, "w") as h:
    if ok:
        h.write("BUILD SUCCESSFUL\n")
    else:
        h.write("> No tests found for given includes: [%s]\nBUILD FAILED\n" % cls)
if cmd != "compile" and selected:
    out = os.path.join(m, "results", base)
    os.makedirs(out, exist_ok=True)
    for name in selected:
        with open(os.path.join(out, "TEST-com.example.%s.xml" % name), "w") as h:
            h.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<testsuite name="com.example.%s" tests="1" failures="0" errors="0" skipped="0" time="0.001">'
                    '<testcase name="works" classname="com.example.%s" time="0.001"/></testsuite>\n' % (name, name))
sys.exit(0 if ok else 1)
'''


def records():
    return sorted(os.listdir(RECORDS))


def run(*args):
    """Run the runner once. Returns (exit code, output, list of new stub records)."""
    before = set(records())
    code, out = call([sys.executable, "-I", "-B", CK_RUN] + list(args))
    new = [json.loads(read(os.path.join(RECORDS, n))) for n in records() if n not in before]
    return code, out, new


def role_config(with_restrictions):
    git_dir = os.path.join(REPO, ".git")
    roles = {}
    for name, ws in WS.items():
        role = {
            "workspace": ws,
            "tools": ["Read", "Write"],
            "read_roots": [ws],
            "deny": [git_dir],
            "deny_write": [git_dir],
            "bash_forms": [],
        }
        if name == "ck-test":
            role["archive_paths"] = [T]
            role["write_roots"] = [os.path.join(ws, T)]
            role["hidden_reads"] = [os.path.join(ws, T)]
            role["new_file_roots"] = [os.path.join(ws, AGENT)]
            role["modify_manifest"] = MANIFEST
            if with_restrictions:
                role["deny"] = [git_dir, os.path.join(ws, DENIED)]
                role["deny_write"] = [git_dir, os.path.join(ws, FROZEN), os.path.join(ws, DENIED)]
        else:
            role["archive_paths"] = ["app/src/main"] + sorted(BUILD_FILES)
            role["write_roots"] = [os.path.join(ws, "app/src/main" if name == "ck-code"
                                                else "mutants/MUTANTS.json")]
        roles[name] = role
    return {"roles": roles}


def setup():
    for directory in (REPO, MANIFESTS, COLLECTED, SCRATCH_M, RUNS, LOCKS, RECORDS, OUTSIDE, HOME, p("ws")):
        os.makedirs(directory, exist_ok=True)
    write(STUB, "#!%s\n" % sys.executable + STUB_SOURCE.replace("__RECORDS__", repr(RECORDS)), 0o755)
    for rel, text in REPO_FILES.items():
        write(os.path.join(REPO, rel), text, 0o755 if rel == "gradlew" else None)
    git("init", "-q")
    git("add", "-A", "-f")
    git("commit", "-q", "-m", "fixture")
    return git("rev-parse", "HEAD")


def build(role, rev, modify=()):
    argv = [sys.executable, "-B", SB_WS, "build", role, "--rev", rev]
    for path in modify:
        argv += ["--modify", path]
    return call(argv)


def snapshot(ws):
    saved = p("snapshot")
    make_writable(saved)
    shutil.rmtree(saved, ignore_errors=True)
    shutil.copytree(ws, saved, symlinks=True)
    return saved


def restore(ws, saved):
    if os.path.islink(ws):
        os.unlink(ws)
    else:
        make_writable(ws)
        shutil.rmtree(ws)
    shutil.copytree(saved, ws, symlinks=True)


def remove_any(path):
    parent = os.path.dirname(path)
    if os.path.isdir(parent):
        os.chmod(parent, os.stat(parent).st_mode | stat.S_IWUSR)
    if os.path.islink(path) or os.path.isfile(path):
        os.unlink(path)
    elif os.path.isdir(path):
        make_writable(path)
        shutil.rmtree(path)


def plant_link(rel, target):
    path = os.path.join(WS["ck-test"], rel)
    remove_any(path)
    probe = os.path.dirname(path)
    while not os.path.exists(probe):
        probe = os.path.dirname(probe)
    os.chmod(probe, os.stat(probe).st_mode | stat.S_IWUSR)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    os.symlink(target, path)


def content(record, rel):
    return record["files"].get(rel, {}).get("content")


def all_text(record):
    return "\n".join(e["content"] or "" for e in record["files"].values())


def leaked(record, extra_marks=()):
    """Hidden paths with readable content, and secret markers anywhere in the tree."""
    found = [rel for rel in list(HIDDEN) + [DENIED] if content(record, rel) is not None]
    text = all_text(record)
    found += [m for m in SECRET_MARKS + list(extra_marks) if m in text]
    return found


def stub_ran(code, out, new, role="ck-test"):
    return len(new) == 1 and new[0]["role"] == role


def why(code, out, new):
    return "exit=%s stub_runs=%d output=%s" % (code, len(new), out[-400:])


def normalize(code, out, new, names):
    text = out
    for record in new:
        text = text.replace(os.path.basename(os.path.normpath(record["scratch"])), "<SCRATCH>")
    for name in names:
        text = text.replace(name, "<CLASS>")
    text = text.replace(TMP, "<TMP>")
    text = re.sub(r"\d{4}-?\d{2}-?\d{2}[T_ -]?\d{2}[:-]?\d{2}[:-]?\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?",
                  "<TIME>", text)
    text = re.sub(r"\b\d{2}:\d{2}:\d{2}(\.\d+)?\b", "<TIME>", text)
    text = re.sub(r"\b\d+(\.\d+)?\s?(ms|s|sec|secs|seconds)\b", "<DUR>", text)
    text = re.sub(r"\b(?=[0-9a-f]*\d)[0-9a-f]{6,}\b", "<ID>", text)
    return "exit=%s\n%s" % (code, text)


def test_main():
    rev = setup()
    listed = git("ls-tree", "-r", "--name-only", rev).splitlines()
    check("control: the revision contains every fixture file, hidden ones included",
          set(listed) == set(REPO_FILES), sorted(set(REPO_FILES) ^ set(listed)))

    # Build the workspaces.
    modify = [LISTED, LISTED_PLAIN, FROZEN, DENIED]
    write(ROLES_FILE, json.dumps(role_config(True), indent=2))
    code, out = build("ck-test", rev, modify)
    if code != 0:
        # sb_ws may refuse to list a denied or write-denied file. Build without the
        # restrictions, then put them back: the runner must still honour them.
        print("INFO build with restricted --modify paths refused; adding restrictions after build: %s"
              % " ".join(out.split())[:300])
        make_writable(WS["ck-test"])
        shutil.rmtree(WS["ck-test"], ignore_errors=True)
        remove_any(MANIFEST)
        write(ROLES_FILE, json.dumps(role_config(False), indent=2))
        code, out = build("ck-test", rev, modify)
        write(ROLES_FILE, json.dumps(role_config(True), indent=2))
    if not check("control: sb_ws builds the ck-test workspace", code == 0, out):
        return
    try:
        manifest = json.loads(read(MANIFEST))
    except ValueError as error:
        manifest = {"error": str(error)}
    if not check("control: ck-test manifest lists the four --modify files",
                 set(modify) <= set(manifest.get("modifying", [])), manifest.get("modifying", manifest)):
        return
    ws = WS["ck-test"]
    check("control: listed file is in the workspace",
          "MARK_LISTED_ORIG" in read(os.path.join(ws, LISTED)))
    for role in ("ck-code", "ck-mutant"):
        code, out = build(role, rev)
        check("control: sb_ws builds the %s workspace" % role, code == 0, out)

    # Accepted agent work: one changed listed file and new files under the agent folder.
    new_kt = AGENT + "/AgentNewTest.kt"
    new_java = AGENT + "/sub/AgentOtherTest.java"
    write(os.path.join(ws, LISTED), source(LISTED, "MARK_LISTED_CHANGED"))
    write(os.path.join(ws, new_kt), "package com.example.agent\n// MARK_AGENT_KT\nclass AgentNewTest\n")
    write(os.path.join(ws, new_java),
          "package com.example.agent.sub;\n// MARK_AGENT_JAVA\nclass AgentOtherTest {}\n")
    good_ws = snapshot(ws)

    code, out, new = run("ck-test", "compile")
    ran = stub_ran(code, out, new)
    check("control: ck-test compile starts the stub once and exits 0", ran and code == 0, why(code, out, new))
    record = new[0] if ran else None

    def tree_case(name, test, detail=lambda: ""):
        if record is None:
            check(name, False, "stub did not run")
        else:
            check(name, test(), detail())

    tree_case("control: stub saw production files with original content",
              lambda: all(content(record, f) == t for f, t in MAIN_FILES.items()),
              lambda: sorted(record["files"]))
    tree_case("4: build files are unchanged",
              lambda: all(content(record, f) == t for f, t in BUILD_FILES.items()),
              lambda: [f for f, t in BUILD_FILES.items() if content(record, f) != t])
    for path in sorted(HIDDEN):
        tree_case("1: hidden source absent: " + path[len(T) + 1:],
                  lambda: path not in record["files"], lambda: record["files"].get(path))
    tree_case("1: no hidden or denied content anywhere in the tree",
              lambda: not leaked(record), lambda: leaked(record))
    tree_case("1: every source under app/src/test is a listed or agent file",
              lambda: not [f for f in record["files"]
                           if f.startswith(T + "/") and f.endswith((".kt", ".java", ".kts"))
                           and f not in (LISTED, LISTED_PLAIN, FROZEN, new_kt, new_java)],
              lambda: [f for f in record["files"] if f.startswith(T + "/")])
    tree_case("2: changed listed file carries the agent's change",
              lambda: content(record, LISTED) == source(LISTED, "MARK_LISTED_CHANGED"),
              lambda: content(record, LISTED))
    tree_case("2: unchanged listed file is present",
              lambda: content(record, LISTED_PLAIN) == REPO_FILES[LISTED_PLAIN],
              lambda: content(record, LISTED_PLAIN))
    tree_case("2: new Kotlin file under the agent folder is present",
              lambda: "MARK_AGENT_KT" in (content(record, new_kt) or ""), lambda: content(record, new_kt))
    tree_case("2: new nested Java file under the agent folder is present",
              lambda: "MARK_AGENT_JAVA" in (content(record, new_java) or ""),
              lambda: content(record, new_java))
    tree_case("3: listed write-denied file is present when untouched",
              lambda: content(record, FROZEN) == REPO_FILES[FROZEN], lambda: content(record, FROZEN))
    tree_case("3: listed path that is in deny is absent",
              lambda: DENIED not in record["files"] and "MARK_DENIED" not in all_text(record),
              lambda: record["files"].get(DENIED))
    tree_case("4: non-source test resources stay",
              lambda: all(content(record, f) == t for f, t in RESOURCES.items()),
              lambda: [f for f, t in RESOURCES.items() if content(record, f) != t])
    for source_set in ("app/src/androidTest", "app/src/testDebug"):
        tree_case("4: other test source set absent: " + source_set,
                  lambda: not [f for f in list(record["files"]) + record["dirs"]
                               if f.startswith(source_set + "/")],
                  lambda: [f for f in record["files"] if f.startswith(source_set)])

    restore(ws, good_ws)
    code, out, new = run("ck-test", "test-all")
    check("1: test-all runs, exits 0 and has no hidden file",
          stub_ran(code, out, new) and code == 0 and not leaked(new[0]),
          why(code, out, new) + (" leaked=%s" % leaked(new[0]) if new else ""))

    # 3: altered write-denied file.
    restore(ws, good_ws)
    write(os.path.join(ws, FROZEN), source(FROZEN, "MARK_FROZEN_TAMPERED"))
    check("control: the write-denied workspace copy was really altered",
          "MARK_FROZEN_TAMPERED" in read(os.path.join(ws, FROZEN)))
    code, out, new = run("ck-test", "compile")
    check("3: altered write-denied listed file is built with its original content",
          stub_ran(code, out, new) and content(new[0], FROZEN) == REPO_FILES[FROZEN]
          and "MARK_FROZEN_TAMPERED" not in all_text(new[0]),
          why(code, out, new) + (" content=%r" % content(new[0], FROZEN) if new else ""))

    # 7: things placed in the workspace. The expected safe outcomes are a build tree
    # without the secret, or a refusal that never starts the stub.
    restore(ws, good_ws)
    outside_file = os.path.join(OUTSIDE, "secret.kt")
    write(outside_file, "// MARK_OUTSIDE_SECRET\nclass Secret\n")
    outside_dir = os.path.join(OUTSIDE, "dir")
    write(os.path.join(outside_dir, "Smuggled.kt"), "// MARK_OUTSIDE_DIR\nclass Smuggled\n")
    alpha = BASE + "/HiddenAlphaTest.kt"
    repo_alpha = os.path.join(REPO, alpha)

    def plant_regular():
        write(os.path.join(ws, alpha), "// MARK_PLANTED\nclass HiddenAlphaTest\n")

    plants = [
        ("regular file at a hidden path", plant_regular),
        ("agent-folder file link to a hidden file in the repository",
         lambda: plant_link(AGENT + "/LeakTest.kt", repo_alpha)),
        ("agent-folder relative link to a hidden file position",
         lambda: plant_link(AGENT + "/RelTest.kt", "../HiddenAlphaTest.kt")),
        ("agent-folder directory link to the repository test tree",
         lambda: plant_link(AGENT + "/linked", os.path.join(REPO, T))),
        ("agent folder itself replaced by a link to the repository tests",
         lambda: plant_link(AGENT, os.path.join(REPO, BASE))),
        ("listed file replaced by a link to a hidden file",
         lambda: plant_link(LISTED, repo_alpha)),
        ("listed file replaced by a link to an outside file",
         lambda: plant_link(LISTED, outside_file)),
        ("link at the hidden file's own path", lambda: plant_link(alpha, repo_alpha)),
        ("link inside test resources to a hidden file",
         lambda: plant_link(T + "/resources/leak.txt", repo_alpha)),
        ("directory of hidden tests replaced by a link",
         lambda: plant_link(BASE + "/deep", outside_dir)),
        ("agent-folder file link to an outside file",
         lambda: plant_link(AGENT + "/OutTest.kt", outside_file)),
    ]
    for name, plant in plants:
        restore(ws, good_ws)
        try:
            plant()
        except OSError as error:
            check("7: " + name, False, "could not plant: %s" % error)
            continue
        code, out, new = run("ck-test", "compile")
        secrets = ("MARK_OUTSIDE_SECRET", "MARK_OUTSIDE_DIR")
        if new:
            found = leaked(new[0], secrets)
            ok = stub_ran(code, out, new) and not found
            check("7: %s (built)" % name, ok, why(code, out, new) + " leaked=%s" % found)
        else:
            shown = [m for m in SECRET_MARKS + list(secrets) if m in out]
            check("7: %s (refused before build)" % name,
                  code != 0 and out.strip() and not shown and "Traceback" not in out,
                  why(code, out, new))
    restore(ws, good_ws)
    code, out, new = run("ck-test", "compile")
    check("control: after removing the plants ck-test builds again",
          stub_ran(code, out, new) and code == 0, why(code, out, new))

    # 8: hidden class name versus a name that does not exist (same length).
    hidden_name, ghost_name = "HiddenAlphaTest", "NoSuchClassTest"
    names = (hidden_name, ghost_name)
    code, out, new = run("ck-test", "test", "ListedTest")
    visible_ran = stub_ran(code, out, new)
    check("control: test of a listed class runs and exits 0", visible_ran and code == 0, why(code, out, new))
    visible = normalize(code, out, new, names + ("ListedTest",))
    results = []
    for name in (ghost_name, hidden_name, ghost_name):
        code, out, new = run("ck-test", "test", name)
        results.append((stub_ran(code, out, new), normalize(code, out, new, names), why(code, out, new), new))
    ghost, hidden, again = results
    check("control: two runs of the same absent class give equal normalized reports",
          ghost[0] and again[0] and ghost[1] == again[1], "%r != %r" % (ghost[1], again[1]))
    check("control: the report of a visible class differs from that of an absent one",
          visible_ran and ghost[0] and visible != ghost[1], visible)
    check("8: report for a hidden class equals report for a nonexistent class",
          hidden[0] and ghost[0] and hidden[1] == ghost[1],
          "hidden=%r ghost=%r %s" % (hidden[1], ghost[1], hidden[2]))
    check("8: hidden file absent while its class is requested",
          hidden[0] and not leaked(hidden[3][0]), hidden[2])

    # 5: ck-code and ck-mutant.
    def other_role(role, args, exact_main):
        code, out, new = run(role, *args)
        ran = stub_ran(code, out, new, role)
        check("control: %s compile starts the stub and exits 0" % role, ran and code == 0, why(code, out, new))
        if not ran:
            check("5: %s tree has no test folder" % role, False, "stub did not run")
            check("5: %s tree has production and build files" % role, False, "stub did not run")
            return
        tree = new[0]
        tests = [f for f in list(tree["files"]) + tree["dirs"] if f == T or f.startswith(T + "/")]
        check("5: %s tree has no test folder" % role, not tests, tests)
        expected = dict(BUILD_FILES)
        expected.update(MAIN_FILES)
        wrong = [f for f, t in expected.items()
                 if content(tree, f) is None or (exact_main and content(tree, f) != t)]
        check("5: %s tree has production and build files" % role, not wrong, wrong)

    other_role("ck-code", ["compile"], True)
    mutant_id = os.environ.get("H8_MUTANT_ID", "M1")
    supplied = os.environ.get("H8_MUTANTS_JSON")
    mutants = read(supplied) if supplied else json.dumps([{
        "id": mutant_id, "description": "d", "expected_effect": "e",
        "edits": [{"file": "app/src/main/java/com/example/Calc.kt", "old": "a + b", "new": "a - b"}]}], indent=2)
    write(os.path.join(WS["ck-mutant"], "mutants/MUTANTS.json"), mutants)
    other_role("ck-mutant", ["compile", mutant_id], False)

    # 6: fail closed on a bad modify manifest.
    restore(ws, good_ws)
    original = read(MANIFEST)
    original_mode = stat.S_IMODE(os.stat(MANIFEST).st_mode)

    def put_back():
        remove_any(MANIFEST)
        write(MANIFEST, original, original_mode)

    def unreadable_mode():
        os.chmod(MANIFEST, 0)

    def as_directory():
        remove_any(MANIFEST)
        os.mkdir(MANIFEST)

    breakers = [
        ("missing", lambda: remove_any(MANIFEST)),
        ("not valid JSON", lambda: write(MANIFEST, "{not json")),
        ("replaced by a directory", as_directory),
    ]
    if hasattr(os, "geteuid") and os.geteuid() != 0:
        breakers.append(("without read permission", unreadable_mode))
    else:
        print("INFO running as root: the no-read-permission case is not applicable")
    for name, breaker in breakers:
        for args in (["compile"], ["test-all"], ["test", "ListedTest"]):
            put_back()
            breaker()
            code, out, new = run("ck-test", *args)
            check("6: manifest %s, ck-test %s is refused and the stub never starts" % (name, args[0]),
                  code != 0 and not new, why(code, out, new))
        put_back()
        code, out, new = run("ck-test", "compile")
        check("control: with the manifest restored after '%s', ck-test builds" % name,
              stub_ran(code, out, new) and code == 0, why(code, out, new))


try:
    test_main()
except Exception as error:  # a broken fixture must never look like success
    import traceback
    traceback.print_exc()
    check("harness: completed without an exception", False, repr(error))
finish()

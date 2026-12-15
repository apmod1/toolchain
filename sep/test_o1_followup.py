#!/usr/bin/env python3
"""O1 follow-up checks (2026-12-15): the owner's review of `prepare_tree` (T6 gap and four small items).

TARGETED, NOT BLIND: written by the coordinator AFTER the code, from the owner's review text (docs/O1_SPEC.md, T6 item 5, and the
"O1 code review, minor items" section of docs/REVIEW_AND_STATUS.md). The blind suite for O1 is test_o1_blind.py.

In-process: imports the runner under test (folder SEP_UNDER_TEST, default: the folder of this file) and drives `check_source_sets`,
`prepare_tree` and `archive_into` on temporary git repositories. Writes only into temporary folders. Output: PASS/FAIL lines and
`TOTAL passed N / M`; exit 1 on any failure.
"""
import contextlib, io, os, shutil, subprocess, sys, tempfile

SUT = os.environ.get("SEP_UNDER_TEST") or os.path.dirname(os.path.abspath(__file__))
RESULTS = []
TMPS = []


def case(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " :: " + str(detail)[:400]), flush=True)


def mk(files):
    d = tempfile.mkdtemp(prefix="o1fu_repo_"); TMPS.append(d)
    g = ["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(g[:3] + ["init", "-q"], check=True, env=dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1"))
    for rel, body in files.items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f: f.write(body)
    env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(g + ["add", "-A", "-f"], check=True, env=env)
    subprocess.run(g + ["commit", "-q", "-m", "x"], check=True, env=env)
    return d, subprocess.check_output(g + ["rev-parse", "HEAD"], text=True, env=env).strip()


def load(repo):
    """Fresh import of sb_ws and ck_run bound to this fixture repository and to temporary run areas."""
    m = tempfile.mkdtemp(prefix="o1fu_m_"); TMPS.append(m)
    for k in [k for k in os.environ if k.startswith(("SEP_", "CK_", "SB_", "GIT_"))]: del os.environ[k]
    os.environ.update(SEP_GIT_DIR=repo + "/.git", CK_RUN_M=m, CK_RUN_RUNS=m + "/runs", SB_LOCK_DIR=m + "/lock",
                      GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1")
    for mod in ("sb_ws", "ck_run"): sys.modules.pop(mod, None)
    import sb_ws, ck_run
    return sb_ws, ck_run, m


def tree(root):
    return sorted(os.path.relpath(os.path.join(a, f), root) for a, _, fs in os.walk(root) for f in fs)


def refusal(fn, *a):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            fn(*a)
        return "returned", out.getvalue()
    except SystemExit as e:
        return e.code, out.getvalue()
    except BaseException as e:
        return "%s: %s" % (type(e).__name__, e), out.getvalue()


def line(out):
    return [l for l in out.splitlines() if l.startswith("RUNNER REFUSED:")][:1]


def scratch_left(m):
    d = os.path.join(m, "ck-run")
    return os.listdir(d) if os.path.isdir(d) else []


def main():
    if not os.path.isfile(os.path.join(SUT, "runner", "ck_run.py")):
        case("CannotRun: no runner/ck_run.py under SEP_UNDER_TEST=%s" % SUT, False)
        return
    sys.path[:0] = [SUT + "/runner", SUT]

    # review item 1: a tracked REGULAR FILE named like a kept folder is not extracted; real folders still are
    repo, rev = mk({"gradle": "file", "build.gradle.kts": "b", "app/src/main": "file", "app/src/test": "file"})
    sb, ck, m = load(repo); dest = tempfile.mkdtemp(prefix="o1fu_dest_"); TMPS.append(dest)
    sb.archive_into(rev, list(ck.KEEP_TEST), dest)
    case("item 1: files named gradle, app/src/main and app/src/test are not extracted; the build file is", tree(dest) == ["build.gradle.kts"], tree(dest))

    repo, rev = mk({"gradle/wrapper/x.properties": "w", "app/src/main/K.kt": "k", "app/src/test/T.kt": "t", "gradlew": "g", "README.md": "r",
                    "gradle-extra/a.txt": "e", "app/src/testdata/d.txt": "d", "gradlew.sh": "s"})
    sb, ck, m = load(repo); dest = tempfile.mkdtemp(prefix="o1fu_dest_"); TMPS.append(dest)
    sb.archive_into(rev, list(ck.KEEP_TEST), dest)
    want = ["app/src/main/K.kt", "app/src/test/T.kt", "gradle/wrapper/x.properties", "gradlew"]
    case("item 1 control: real folders are extracted, README and prefix traps (gradle-extra, testdata, gradlew.sh) are not", tree(dest) == want, tree(dest))

    # review item 2: `--` before the pathspec of the ls-tree call in check_source_sets
    repo, rev = mk({"app/src/main/K.kt": "k"})
    sb, ck, m = load(repo); seen = []
    real = sb.git
    sb.git = lambda *a, **k: (seen.append(a), real(*a, **k))[1]
    ck.check_source_sets(rev)
    ok = bool(seen) and "--" in seen[0] and seen[0].index("--") < seen[0].index("app/src/")
    case("item 2: check_source_sets passes `--` before the pathspec (and accepts a revision with only main)", ok, seen)

    # review item 3: every offending entry is named (sorted), at most 10, then a count
    repo, rev = mk({"app/src/main/K.kt": "k", "app/src/debug/a.txt": "a", "app/src/release/b.txt": "b", "app/src/.gitignore": "x"})
    sb, ck, m = load(repo); code, out = refusal(ck.check_source_sets, rev)
    l = (line(out) or [""])[0]
    case("item 3: T9 exits 3 and names every offending entry (debug, release and the plain file)", code == 3 and all(n in l for n in ("app/src/debug", "app/src/release", "app/src/.gitignore")), (code, l))
    case("item 3: the offending entries are named in sorted order", l.find("app/src/.gitignore") < l.find("app/src/debug") < l.find("app/src/release"), l)
    repo, rev = mk({"app/src/main/K.kt": "k", **{"app/src/v%02d/f.txt" % i: "x" for i in range(13)}})
    sb, ck, m = load(repo); code, out = refusal(ck.check_source_sets, rev); l = (line(out) or [""])[0]
    case("item 3: with 13 offending entries ten are named and `(+3 more)` follows", code == 3 and "app/src/v09" in l and "app/src/v10" not in l and "(+3 more)" in l, l)
    repo, rev = mk({"app/src/main/K.kt": "k", "app/src/test/T.kt": "t", "app/src/androidTest/A.kt": "a"})
    sb, ck, m = load(repo); code, out = refusal(ck.check_source_sets, rev)
    case("item 3 control: main, test and androidTest do not refuse", code == "returned" and not line(out), (code, out))

    # review item 4: escapes above U+FFFF are exact (\U%08x), the line stays one line
    repo, rev = mk({"app/src/main/K.kt": "k", "app/src/ci\U000e0001Debug/c.txt": "c"})
    sb, ck, m = load(repo); code, out = refusal(ck.check_source_sets, rev); l = (line(out) or [""])[0]
    case("item 4: a code point above U+FFFF is escaped as \\U000e0001 and not printed raw", code == 3 and "\\U000e0001" in l and "\U000e0001" not in out, repr(l))
    case("item 4: the whole refusal is one line", len(out.strip().splitlines()) == 1, repr(out))
    case("item 4: printable() keeps the older escapes (\\u2028, \\x07)", ck.printable("a b\x07") == "a\\u2028b\\x07", ck.printable("a b\x07"))

    # T6 follow-up: ANY error after the archive step refuses for ck-test; ck-code and ck-mutant are unchanged (T5)
    def drive(role, breaker):
        repo, rev = mk({"build.gradle.kts": "b", "app/src/main/K.kt": "k"})
        sb, ck, m = load(repo)
        ck.prune_for_test_role = lambda scratch, rule: None
        accepted = [("A", "app/src/test/java/com/example/agent/T.kt", None)]
        real_chown, real_chmod, real_cb = os.chown, os.chmod, getattr(sb, "checked_bytes", None)
        if breaker == "chown": os.chown = lambda *a, **k: (_ for _ in ()).throw(OSError("boom /secret/path"))
        if breaker == "overlay": sb.checked_bytes = lambda ws, rel: (_ for _ in ()).throw(SystemExit(2))
        if breaker == "chmod": os.chmod = lambda *a, **k: (_ for _ in ()).throw(PermissionError("nope /secret/path"))
        if breaker == "none": sb.checked_bytes = lambda ws, rel: b"x"
        try:
            code, out = refusal(ck.prepare_tree, role, "/nonexistent-ws", rev, accepted, m, {"workspace": "/x"})
        finally:
            os.chown = real_chown; os.chmod = real_chmod
            if real_cb: sb.checked_bytes = real_cb
        return code, out, scratch_left(m)

    for breaker, etype in (("chown", "OSError"), ("chmod", "PermissionError"), ("overlay", "SystemExit")):
        code, out, left = drive("ck-test", breaker)
        l = (line(out) or [""])[0]
        case("T6: ck-test, failure in the %s step: exit 3, a RUNNER REFUSED line with only the type %s, no scratch folder left" % (breaker, etype),
             code == 3 and etype in l and "/secret/path" not in out and not left, (code, l, left))
    code, out, left = drive("ck-test", "none")
    case("T6 control: ck-test with nothing broken returns normally, prints no refusal and keeps exactly one scratch folder", code == "returned" and not line(out) and len(left) == 1, (code, out, left))
    for breaker in ("chown", "overlay"):
        code, out, left = drive("ck-code", breaker)
        case("T5: ck-code, failure in the %s step is NOT turned into a refusal (as before O1)" % breaker, "RUNNER REFUSED" not in out and code != 3, (code, out))


try:
    main()
finally:
    for d in TMPS: shutil.rmtree(d, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(RESULTS), len(RESULTS)))
sys.exit(0 if RESULTS and all(RESULTS) else 1)

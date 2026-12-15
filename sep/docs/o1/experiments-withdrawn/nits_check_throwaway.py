import os, sys, subprocess, tempfile, io, contextlib, shutil
def mk(files):
    d = tempfile.mkdtemp(); g = ["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(g[:3] + ["init", "-q"], check=True)
    for rel, body in files.items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(body)
    subprocess.run(g + ["add", "-A", "-f"], check=True); subprocess.run(g + ["commit", "-q", "-m", "x"], check=True)
    return d, subprocess.check_output(g + ["rev-parse", "HEAD"], text=True).strip()
sys.path[:0] = ["/home/vboxuser/toolchain/sep", "/home/vboxuser/toolchain/sep/runner"]
def load(repo):
    os.environ.update(SEP_GIT_DIR=repo + "/.git", CK_RUN_M=tempfile.mkdtemp(), CK_RUN_RUNS=tempfile.mkdtemp(), SB_LOCK_DIR=tempfile.mkdtemp(), GIT_CONFIG_GLOBAL="/dev/null", PYTHONDONTWRITEBYTECODE="1")
    for m in ("sb_ws", "ck_run"): sys.modules.pop(m, None)
    import sb_ws, ck_run; return sb_ws, ck_run
def tree(root): return sorted(os.path.relpath(os.path.join(a, f), root) for a, _, fs in os.walk(root) for f in fs)
# A: file named gradle / app/src/main / app/src/test, plus a normal build file
repo, rev = mk({"gradle": "i am a file", "build.gradle.kts": "b", "app/src/main": "also a file", "app/src/test": "also a file"})
sb, ck = load(repo); dest = tempfile.mkdtemp()
try: sb.archive_into(rev, list(ck.KEEP_TEST), dest); print("A tree:", tree(dest))
except SystemExit as e: print("A SystemExit", e)
# B: normal directories still extracted
repo, rev = mk({"gradle/wrapper/x.properties": "w", "app/src/main/K.kt": "k", "app/src/test/T.kt": "t", "gradlew": "g", "README.md": "r", "gradle-extra/a.txt": "e", "app/src/testdata/d.txt": "d"})
sb, ck = load(repo); dest = tempfile.mkdtemp(); sb.archive_into(rev, list(ck.KEEP_TEST), dest); print("B tree:", tree(dest))
# C: several variant folders, one with a non-BMP control character name
repo, rev = mk({"app/src/main/K.kt": "k", "app/src/debug/a.txt": "a", "app/src/release/b.txt": "b", "app/src/ci\U000e0001Debug/c.txt": "c", "app/src/.gitignore": "x"})
sb, ck = load(repo); out = io.StringIO()
try:
    with contextlib.redirect_stdout(out): ck.check_source_sets(rev)
except SystemExit as e: print("C exit", e.code); print(out.getvalue().strip())
# D: more than 10 offending entries
repo, rev = mk({"app/src/main/K.kt": "k", **{"app/src/v%02d/f.txt" % i: "x" for i in range(13)}})
sb, ck = load(repo); out = io.StringIO()
try:
    with contextlib.redirect_stdout(out): ck.check_source_sets(rev)
except SystemExit as e: print("D exit", e.code); print(out.getvalue().strip())

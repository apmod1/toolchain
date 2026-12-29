#!/usr/bin/env python3
"""Offline tests for the hand-off from the build user to the owner (review items H1, H2, H4, H5).
Plays the attacker with symlinks, a FIFO and oversized files in temp folders. No sudo, no Gradle, no build disk.
SAFETY: the wrapper's --reap path (kill -KILL -1) is NEVER executed here; it is only checked as text.
Env HANDOFF_DIR points at a folder holding handoff.py (the mutation runs use it)."""
import os, shutil, subprocess, sys, tempfile, time

SEP = os.path.dirname(os.path.abspath(__file__)); TOOL = os.path.dirname(SEP)
sys.dont_write_bytecode = True
sys.path.insert(0, os.environ.get("HANDOFF_DIR", SEP + "/runner"))
res = []
# S6-Q17 (rules H1 and H4 of SHEET_6_LIMITS.md): the condition and the note of a case are callables, called under the guard of that case. Set-up and
# calls of the code under test stand in `with step():`. If a step raises, every case up to the next step is a FAIL that names the exception.
failed_step = [None]
def raised(e): return "%s: %s" % (type(e).__name__, str(e)[:300])
class step:
    """more=True: the step uses results of the step before it, so an exception of that one still counts. No case may stand inside a step."""
    def __init__(self, more=False): self.more = more
    def __enter__(self):
        if not self.more: failed_step[0] = None
    def __exit__(self, kind, e, tb):
        if not isinstance(e, (Exception, SystemExit)): return False      # nothing raised, or KeyboardInterrupt
        if failed_step[0] is None: failed_step[0] = "the step at line %d raised %s" % (tb.tb_lineno, raised(e))
        return True
def case(name, ok, note=lambda: ""):
    passed, why = False, failed_step[0]
    if why is None:
        try: passed = bool(ok())
        except (Exception, SystemExit) as e: why = "raised " + raised(e)
    if not passed and why is None:
        try: why = str(note())[-300:]
        except (Exception, SystemExit) as e: why = "the note raised " + raised(e)
    res.append(passed); print("PASS  " + name if passed else "FAIL  %s -- %s" % (name, "\n    ".join(why.splitlines())))
def w(path, text="x\n"):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w").write(text); return path
def read(p): return open(p).read() if os.path.exists(p) else None
TMP = tempfile.mkdtemp(prefix="handoff_t_")
REL = "out/app/test-results/testDebugUnitTest"

class Unusable:                  # stands for a handoff.py that cannot be imported: every use raises the reason, so every case runs and fails by name
    def __init__(self, e): self.__dict__["e"] = e
    def __getattr__(self, name): raise self.__dict__["e"]
try:
    import handoff as H
except (Exception, SystemExit) as e:
    H = Unusable(e); case("handoff module imports", lambda: False, lambda: raised(e))

if H:
    def tree(n):
        m = "%s/%s" % (TMP, n); os.makedirs(m + "/" + REL); return m
    with step():
        secret = w(TMP + "/owner_secret.xml", "OWNER-SECRET\n")
        m = tree("a"); d = m + "/" + REL
        w(d + "/TEST-good.xml", "<ok/>"); os.symlink(secret, d + "/TEST-link.xml"); os.mkfifo(d + "/TEST-fifo.xml")
        w(d + "/TEST-big.xml", "y" * 2000); w(d + "/.bashrc", "echo pwned\n"); w(d + "/other.xml"); os.makedirs(d + "/TEST-dir.xml")
        got, bad = H.copy_results(m, REL, m + "/dst", max_file=1000)
        names = sorted(os.listdir(m + "/dst"))
    case("only the plain, small TEST-*.xml is copied", lambda: got == 1 and names == ["TEST-good.xml"], lambda: (got, names))
    case("a symlinked result file is rejected", lambda: "TEST-link.xml" in bad, lambda: bad)
    case("a FIFO is rejected without hanging", lambda: "TEST-fifo.xml" in bad, lambda: bad)
    case("an oversized file is rejected", lambda: "TEST-big.xml" in bad, lambda: bad)
    with step():
        m = tree("b"); d = m + "/" + REL
        for i in range(5): w("%s/TEST-%d.xml" % (d, i), "z" * 100)
        got, bad = H.copy_results(m, REL, m + "/dst", max_files=3)
    case("the file count is capped", lambda: got == 3 and len(bad) == 2, lambda: (got, bad))
    with step(more=True): got, bad = H.copy_results(m, REL, m + "/dst2", max_total=250)
    case("the total size is capped", lambda: got == 2 and len(bad) == 3, lambda: (got, bad))
    # symlinked directory components: out/app, and the last component
    with step():
        outside = TMP + "/outside"; w(outside + "/test-results/testDebugUnitTest/TEST-owner.xml", "OWNER-SECRET")
        m = TMP + "/c"; os.makedirs(m + "/out"); os.symlink(outside, m + "/out/app")
        got, _ = H.copy_results(m, REL, m + "/dst")
    case("a symlinked middle folder (out/app) is not followed", lambda: got == 0 and not os.path.exists(m + "/dst/TEST-owner.xml"))
    with step():
        m = TMP + "/d"; os.makedirs(m + "/out/app/test-results"); os.symlink(outside + "/test-results/testDebugUnitTest", m + "/" + REL)
        got, _ = H.copy_results(m, REL, m + "/dst")
    case("a symlinked last folder is not followed", lambda: got == 0 and not os.path.exists(m + "/dst/TEST-owner.xml"))
    # a planted destination
    with step():
        m = tree("e"); w(m + "/" + REL + "/TEST-good.xml", "<ok/>"); victim = TMP + "/victim"; w(victim + "/keep", "keep")
        os.symlink(victim, m + "/dst")
        got, _ = H.copy_results(m, REL, m + "/dst")
    case("a symlinked destination is replaced, its target untouched", lambda: sorted(os.listdir(victim)) == ["keep"] and not os.path.islink(m + "/dst") and got == 1)
    with step():
        m = tree("f"); old = w(m + "/" + REL + "/TEST-old.xml"); os.utime(old, (1000, 1000)); w(m + "/" + REL + "/TEST-new.xml")
        got, bad = H.copy_results(m, REL, m + "/dst", newer_than=time.time() - 60)
    case("a result older than the run is rejected", lambda: got == 1 and "TEST-old.xml" in bad, lambda: (got, bad))
    # H12: ck-failures.json travels with the XML files (regular file, no links, size cap, freshness, never fatal when absent)
    JN = "ck-failures.json"
    with step():
        m = tree("j1"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); w(d + "/" + JN, '{"v":2}'); os.utime(d + "/" + JN, (2000000000, 2000000000)); w(d + "/.ck-failures.json.tmp", "half")
        got, bad = H.copy_results(m, REL, m + "/dst")
    case("ck-failures.json: copied next to the XML, the XML count and the rejected list are unchanged; the temp name is not copied",
         lambda: got == 1 and bad == [] and sorted(os.listdir(m + "/dst")) == ["TEST-a.xml", JN] and read(m + "/dst/" + JN) == '{"v":2}', lambda: (got, bad, os.listdir(m + "/dst")))
    case("ck-failures.json: the copy keeps the file's modification time (the reader checks freshness again)", lambda: int(os.stat(m + "/dst/" + JN).st_mtime) == 2000000000, lambda: os.stat(m + "/dst/" + JN).st_mtime)
    case("ck-failures.json: the copy is not group or world writable", lambda: not (os.stat(m + "/dst/" + JN).st_mode & 0o022))
    with step():
        m = tree("j2"); w(m + "/" + REL + "/TEST-a.xml", "<ok/>")
        got, bad = H.copy_results(m, REL, m + "/dst")
    case("ck-failures.json: absent is no error and nothing is listed as rejected", lambda: got == 1 and bad == [] and os.listdir(m + "/dst") == ["TEST-a.xml"], lambda: (got, bad))
    with step():
        m = tree("j3"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); os.symlink(secret, d + "/" + JN)
        got, bad = H.copy_results(m, REL, m + "/dst")
    case("ck-failures.json: a symlink is rejected and not followed", lambda: bad == [JN] and not os.path.exists(m + "/dst/" + JN) and got == 1, lambda: (got, bad))
    with step():
        m = tree("j4"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); os.mkfifo(d + "/" + JN)
        got, bad = H.copy_results(m, REL, m + "/dst")
    case("ck-failures.json: a FIFO is rejected without hanging", lambda: bad == [JN] and not os.path.exists(m + "/dst/" + JN), lambda: (got, bad))
    with step():
        m = tree("j5"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); os.makedirs(d + "/" + JN)
        got, bad = H.copy_results(m, REL, m + "/dst")
    case("ck-failures.json: a folder of that name is rejected", lambda: bad == [JN] and not os.path.exists(m + "/dst/" + JN), lambda: (got, bad))
    with step():
        m = tree("j6"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); w(d + "/" + JN, "z" * 500)
        got, bad = H.copy_results(m, REL, m + "/dst", max_failures=100)
    case("ck-failures.json: over the size cap is rejected (the XML cap does not apply to it)", lambda: bad == [JN] and not os.path.exists(m + "/dst/" + JN), lambda: (got, bad))
    with step(more=True): got, bad = H.copy_results(m, REL, m + "/dst2", max_file=100)
    case("ck-failures.json: the XML size cap is not the cap of the JSON", lambda: bad == [] and os.path.exists(m + "/dst2/" + JN), lambda: (got, bad))
    with step():
        m = tree("j7"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); w(d + "/" + JN, "{}"); os.utime(d + "/" + JN, (1000, 1000))
        got, bad = H.copy_results(m, REL, m + "/dst", newer_than=time.time() - 60)
    case("ck-failures.json: older than the run (newer_than, like the XML files) is rejected, the fresh XML is copied", lambda: got == 1 and bad == [JN] and not os.path.exists(m + "/dst/" + JN), lambda: (got, bad))
    with step(more=True): got, bad = H.copy_results(m, REL, m + "/dst2", newer_than=0, json_newer_than=time.time() - 60)
    case("ck-failures.json: json_newer_than sets its own bound", lambda: bad == [JN] and got == 1, lambda: (got, bad))
    with step():
        m = tree("j8"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); os.utime(d + "/TEST-a.xml", (1000, 1000)); w(d + "/" + JN, "{}")
        got, bad = H.copy_results(m, REL, m + "/dst", newer_than=time.time() - 60, json_newer_than=0)
    case("ck-failures.json: the bounds are independent (a fresh JSON next to an old XML is copied)", lambda: got == 0 and bad == ["TEST-a.xml"] and os.path.exists(m + "/dst/" + JN), lambda: (got, bad))
    with step():
        m = tree("j9"); d = m + "/" + REL; w(d + "/TEST-a.xml", "x" * 100); w(d + "/" + JN, "y" * 100)
        got, bad = H.copy_results(m, REL, m + "/dst", max_total=150)
    case("ck-failures.json: it counts in the total size cap", lambda: got == 1 and bad == [JN], lambda: (got, bad))
    with step():
        m = tree("j10"); d = m + "/" + REL; w(d + "/" + JN, "{}")
        got, bad = H.copy_results(m, REL, m + "/dst", max_files=0)
    case("ck-failures.json: not counted in the file count (a full XML count does not drop it)", lambda: got == 0 and bad == [] and os.path.exists(m + "/dst/" + JN), lambda: (got, bad))
    with step():
        m = tree("j11"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); w(d + "/" + JN, '{"v":2}')
        p = subprocess.run([sys.executable, "-I", SEP + "/runner/handoff.py", "results", m, REL, m + "/dstcli", "0"], capture_output=True, text=True, timeout=30)
    case("ck-failures.json: the command line used by sb_build.sh copies it too", lambda: p.returncode == 0 and sorted(os.listdir(m + "/dstcli")) == ["TEST-a.xml", JN], lambda: p.stdout + p.stderr)
    with step():
        m = TMP + "/j12"; os.makedirs(m + "/out")
        got, bad = H.copy_results(m, REL, m + "/dst")
    case("ck-failures.json: a missing results folder is still no failure", lambda: (got, bad) == (0, []), lambda: (got, bad))
    # H12 spec R2 / Q6b (owner approved 2026-12-25, one more pin of R24_PINS.md): the copy limit of ck-failures.json is the SAME 8 MiB as the renderer's limit
    with step(): pass      # the next case does not use the step above
    case("ck-failures.json: the default copy limit is 8 MiB = 8,388,608 bytes (the renderer's limit is the same number, spec R2)", lambda: H.MAX_FAILURES == 8 * 1024 * 1024 == 8388608, lambda: H.MAX_FAILURES)

    # N11: if the modification time cannot be set the copy is removed and the name is listed as rejected
    with step():
        m = tree("j13"); d = m + "/" + REL; w(d + "/TEST-a.xml", "<ok/>"); w(d + "/" + JN, "{}")
        real_utime = os.utime
        def failing_utime(*a, **k): raise OSError("no utime")
        os.utime = failing_utime
        try: got, bad = H.copy_results(m, REL, m + "/dst")
        finally: os.utime = real_utime
    case("ck-failures.json: when its time cannot be set the copy is removed and the name is listed as rejected", lambda: bad == [JN] and not os.path.exists(m + "/dst/" + JN) and got == 1, lambda: (got, bad, os.listdir(m + "/dst")))

    # single files (build logs)
    with step(): m = TMP + "/g"; w(m + "/build-x.log", "BUILD SUCCESSFUL\n")
    case("a plain log is copied", lambda: H.copy_file(m, "build-x.log", m + "/c.log") is True and read(m + "/c.log") == "BUILD SUCCESSFUL\n")
    with step(more=True): os.symlink(secret, m + "/build-y.log")
    case("a symlinked log is not copied", lambda: H.copy_file(m, "build-y.log", m + "/d.log") is False and not os.path.exists(m + "/d.log"))
    # surviving processes, from a fake /proc
    with step():
        import pwd
        me = pwd.getpwuid(os.getuid()).pw_name; proc = TMP + "/proc"
        w(proc + "/41/status", "Name:\tsleep\nUid:\t%d\t%d\t%d\t%d\n" % ((os.getuid(),) * 4))
        w(proc + "/42/status", "Name:\tother\nUid:\t99999\t99999\t99999\t99999\n"); w(proc + "/self/status", "Uid:\t%d\t0\t0\t0\n" % os.getuid())
    case("runner_pids finds only that user's processes", lambda: H.runner_pids(me, proc) == [41], lambda: H.runner_pids(me, proc))
    case("runner_pids of an unknown user is empty", lambda: H.runner_pids("no_such_user_zz", proc) == [])

# --- the shell scripts, with a fake HOME and a fake sudo: planted symlinks must not be written through
def script_env(name):
    home = "%s/home_%s" % (TMP, name); m = "%s/M_%s" % (TMP, name); wt = "%s/wt_%s/ckrun-test-%s" % (TMP, name, name)
    for p in (wt, m, home + "/bin", home + "/toolchain/sep/runner"): os.makedirs(p, exist_ok=True)
    shutil.copy(TOOL + "/sb_lock.sh", home + "/toolchain/sb_lock.sh"); w(home + "/toolchain/env.sh", "")
    if os.path.exists(SEP + "/runner/handoff.py"): shutil.copy(SEP + "/runner/handoff.py", home + "/toolchain/sep/runner/handoff.py")
    w(home + "/bin/sudo", "#!/bin/sh\necho BUILD-OUTPUT\n"); os.chmod(home + "/bin/sudo", 0o755)
    env = dict(os.environ, HOME=home, M=m, SB_LOCK_DIR=home + "/lock", PATH=home + "/bin:" + os.environ["PATH"])
    return env, m, wt
def sh(script, wt, env): return subprocess.run(["bash", TOOL + "/" + script, wt], env=env, capture_output=True, text=True, timeout=60)

for script, prefix in (("sb_build.sh", "build"), ("sb_compile.sh", "compile"), ("sb_compile_tests.sh", "compile")):
    with step():
        env, m, wt = script_env(script[:-3])
        log = "%s/%s-%s.log" % (m, prefix, os.path.basename(wt))
        target = w(env["HOME"] + "/startup_file", "original\n"); os.symlink(target, log)
        p = sh(script, wt, env)
    case("%s: a planted log symlink is not written through" % script, lambda: read(target) == "original\n", lambda: read(target))
    case("%s: the log is still produced as a plain file" % script, lambda: not os.path.islink(log) and "BUILD-OUTPUT" in (read(log) or ""), lambda: p.stdout + p.stderr)

with step():
    env, m, wt = script_env("res")
    d = m + "/" + REL; name = os.path.basename(wt)
    w(env["HOME"] + "/bin/sudo", "#!/bin/sh\nmkdir -p %s\necho '<ok/>' > %s/TEST-a.xml\nln -s %s/startup_file %s/TEST-link.xml\necho x > %s/.bashrc\n" % (d, d, env["HOME"], d, d))
    w(env["HOME"] + "/startup_file", "OWNER\n")
    sh("sb_build.sh", wt, env)
    out = sorted(os.listdir(m + "/results/" + name)) if os.path.isdir(m + "/results/" + name) else None
case("sb_build.sh copies only plain TEST-*.xml results", lambda: out == ["TEST-a.xml"], lambda: out)

with step():
    env, m, wt = script_env("lnk")
    victim = TMP + "/victim2"; w(victim + "/test-results/keep", "keep"); os.makedirs(m + "/out"); os.symlink(victim, m + "/out/app")
    p = sh("sb_build.sh", wt, env)
case("sb_build.sh refuses a symlinked out/app and deletes nothing behind it", lambda: p.returncode != 0 and os.path.exists(victim + "/test-results/keep"), lambda: p.stdout + p.stderr)

# --- the shared lock: a script given the parent's descriptor does not block on it; a bogus descriptor is not trusted
import fcntl
def lock_try(extra, fds):
    env, m, wt = script_env("lk%d" % len(res))
    os.makedirs(env["SB_LOCK_DIR"], mode=0o700, exist_ok=True)
    held = os.open(env["SB_LOCK_DIR"] + "/lock", os.O_WRONLY | os.O_CREAT, 0o600); fcntl.flock(held, fcntl.LOCK_EX)
    other = os.open(wt, os.O_RDONLY)
    n = {"parent": held, "bogus": other, "none": None}[extra]
    if n is not None: env["SB_LOCK_FD"] = str(n)
    try:
        subprocess.run(["bash", TOOL + "/sb_compile.sh", wt], env=env, capture_output=True, timeout=5, pass_fds=(held, other)); return "ran"
    except subprocess.TimeoutExpired:
        return "waited"
    finally:
        os.close(held); os.close(other)
with step(): pass      # the next case does not use the step above
case("lock: with the parent's descriptor the script runs", lambda: lock_try("parent", 1) == "ran")
case("lock: without it the script waits", lambda: lock_try("none", 1) == "waited")
case("lock: a descriptor of another file is not trusted", lambda: lock_try("bogus", 1) == "waited")

with step(): env, m, wt = script_env("keep"); old = w(m + "/" + REL + "/TEST-prev.xml"); sh("sb_build.sh", wt, env)
case("sb_build.sh itself deletes nothing under out/app (the wrapper does, as ckrunner)", lambda: os.path.exists(old))

# --- the wrapper's scratch-folder check (copy with BUILD pointed at a temp folder)
B = TMP + "/wb"
with step(): os.makedirs(B + "/ck-run/good"); os.makedirs(B + "/ck-run/good/nested"); os.makedirs(B + "/elsewhere"); os.symlink(B + "/elsewhere", B + "/ck-run/link")
with step(more=True):
    src = open(SEP + "/ckrunner/ck-run-gradle").read()
    wr = w(B + "/wrapper", src.replace("BUILD=/media/temp_storage/strongbox-build", "BUILD=" + B)); os.chmod(wr, 0o755)
    w(B + "/ck-run/good/gradlew", "#!/bin/sh\necho RAN umask=$(umask)\n"); os.chmod(B + "/ck-run/good/gradlew", 0o755)
    def wrap(s): return subprocess.run(["bash", "-c", 'umask 022; exec bash "$0" "$1" :app:compileDebugKotlin', wr, s], capture_output=True, text=True, timeout=30)
    p = wrap(B + "/ck-run/good")
    stale = w(B + "/out/app/test-results/old.xml")
    def wrap_task(t): return subprocess.run(["bash", wr, B + "/ck-run/good", t], capture_output=True, text=True, timeout=30)
    wrap_task(":app:compileDebugKotlin"); kept = os.path.exists(stale); wrap_task(":app:testDebugUnitTest")
case("wrapper: old results are removed before a test run only", lambda: kept and not os.path.exists(stale))
case("wrapper: a real scratch folder runs, with group-writable umask", lambda: p.returncode == 0 and "RAN umask=0002" in p.stdout, lambda: p.stdout + p.stderr)
with step(): a = w(B + "/ck-run/good/gradlew", "#!/bin/sh\necho ARGS \"$@\"\n"); p = wrap(B + "/ck-run/good")
case("wrapper: turns the configuration cache off (its folder is mode 700, so the scratch tree could not be deleted)", lambda: "--no-configuration-cache" in p.stdout, lambda: p.stdout + p.stderr)
for label, s in (("'..' escape", B + "/ck-run/../elsewhere"), ("symlink", B + "/ck-run/link"), ("nested folder", B + "/ck-run/good/nested"), ("the ck-run folder itself", B + "/ck-run/")):
    with step(): p = wrap(s)
    case("wrapper: refuses %s" % label, lambda: p.returncode == 2 and "refused" in p.stderr, lambda: "%s %s" % (p.returncode, p.stderr))
with step(): reap = src[src.find('"--reap"'):] if '"--reap"' in src else ""
case("wrapper (text only): --reap checks the user is ckrunner BEFORE kill -KILL -1", lambda: reap and 0 < reap.find('= ckrunner ]') < reap.find("kill -KILL -1"))

shutil.rmtree(TMP, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

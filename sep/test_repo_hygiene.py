#!/usr/bin/env python3
"""Repository hygiene (review item K): nothing that .gitignore excludes may be tracked, logs and run output stay out of git, the test suites do not
create temp folders inside the repository, and the build lock lives in an owner-only folder. Offline. Prints one line per case and a total."""
import glob, os, re, subprocess, sys, tempfile, shutil
SEP = os.path.dirname(os.path.abspath(__file__)); TC = os.path.dirname(SEP); res = []
def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-92s expect=%s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, **k)

tracked_ignored = sh("git", "-C", TC, "ls-files", "-ci", "--exclude-standard").stdout.split()
case("no tracked file matches a .gitignore rule", "none", "none" if not tracked_ignored else "TRACKED: %r" % tracked_ignored[:6])
for pat in ("sep/hook.log", "sep/role_flags.log", "sep/role_hook.log"):
    case("%s is ignored" % pat, "yes", "yes" if sh("git", "-C", TC, "check-ignore", "-q", pat).returncode == 0 else "no")
case("collected agent output and review copies (sep/collected/) are ignored", "yes", "yes" if sh("git", "-C", TC, "check-ignore", "-q", "sep/collected/ck-spec-X/SPEC_FOR_AGENTS.md") .returncode == 0 else "no")
case("run output (sep/runs/) is ignored", "yes", "yes" if sh("git", "-C", TC, "check-ignore", "-q", "sep/runs/x/record.json").returncode == 0 else "no")

# the suites must not write into the repository: no mkdtemp(dir=<the test's own folder>)
bad = []
for f in glob.glob(SEP + "/**/test_*.py", recursive=True):
    for n, l in enumerate(open(f, errors="replace"), 1):
        if re.search(r"mkdtemp\([^)]*dir\s*=\s*HERE", l) or re.search(r"TemporaryDirectory\([^)]*dir\s*=\s*HERE", l): bad.append("%s:%d" % (os.path.relpath(f, SEP), n))
case("no test creates a temp folder inside the repository (dir=HERE)", "none", "none" if not bad else "FOUND: %r" % bad)

# the build lock: one shared helper, an owner-only folder, never /tmp, never a symlink followed
for s in ("sb_build.sh", "sb_compile.sh", "sb_compile_tests.sh"):
    t = open(os.path.join(TC, s)).read()
    case("%s does not use a lock file in /tmp" % s, "yes", "yes" if "/tmp/sb_build.lock" not in t else "no")
    case("%s takes the lock through the shared helper" % s, "yes", "yes" if "sb_lock.sh" in t else "no")
LOCKSH = os.path.join(TC, "sb_lock.sh")
case("the shared lock helper exists", "yes", "yes" if os.path.isfile(LOCKSH) else "no")
if os.path.isfile(LOCKSH):
    T = tempfile.mkdtemp(prefix="sblock_"); env = dict(os.environ, SB_LOCK_DIR=T + "/locks")
    # exclusive: while one process holds it a second one blocks (timeout), and gets it once the first is gone
    a = subprocess.Popen(["bash", "-c", ". '%s'; sleep 3" % LOCKSH], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    import time; time.sleep(0.8)
    b = sh("bash", "-c", ". '%s'; echo got" % LOCKSH, env=env, timeout=None) if False else None
    try:
        b = subprocess.run(["bash", "-c", ". '%s'; echo got" % LOCKSH], env=env, capture_output=True, text=True, timeout=1)
        got = "NOT BLOCKED"
    except subprocess.TimeoutExpired: got = "blocked"
    case("the lock is exclusive: a second holder blocks while the first runs", "blocked", got)
    a.wait(); b = subprocess.run(["bash", "-c", ". '%s'; echo got" % LOCKSH], env=env, capture_output=True, text=True, timeout=10)
    case("... and acquires it after the first one exits", "yes", "yes" if "got" in b.stdout else "no: " + b.stderr[-120:])
    st = os.stat(T + "/locks")
    case("the lock folder is owner-only (mode 700, owned by me)", "yes", "yes" if (st.st_mode & 0o777) == 0o700 and st.st_uid == os.getuid() else "no: %o" % (st.st_mode & 0o777))
    victim = T + "/victim.txt"; open(victim, "w").write("precious\n"); os.remove(T + "/locks/lock") if os.path.exists(T + "/locks/lock") else None
    os.symlink(victim, T + "/locks/lock")
    r = subprocess.run(["bash", "-c", ". '%s'; echo got" % LOCKSH], env=env, capture_output=True, text=True, timeout=10)
    case("a symlink planted as the lock file is refused and its target is NOT truncated", "yes", "yes" if r.returncode != 0 and "got" not in r.stdout and open(victim).read() == "precious\n" else "no: rc=%s victim=%r" % (r.returncode, open(victim).read()))
    # the lock file is opened for append: an existing file's content is never truncated
    T2 = tempfile.mkdtemp(prefix="sblock2_"); os.makedirs(T2 + "/locks", mode=0o700); open(T2 + "/locks/lock", "w").write("keep me\n")
    r = subprocess.run(["bash", "-c", ". '%s'; echo got" % LOCKSH], env=dict(os.environ, SB_LOCK_DIR=T2 + "/locks"), capture_output=True, text=True, timeout=10)
    case("an existing lock file is not truncated", "yes", "yes" if "got" in r.stdout and open(T2 + "/locks/lock").read() == "keep me\n" else "no: %r" % open(T2 + "/locks/lock").read())
    # a folder that is wide open is tightened to 700
    T3 = tempfile.mkdtemp(prefix="sblock3_"); os.makedirs(T3 + "/locks"); os.chmod(T3 + "/locks", 0o755)
    r = subprocess.run(["bash", "-c", ". '%s'; echo got" % LOCKSH], env=dict(os.environ, SB_LOCK_DIR=T3 + "/locks"), capture_output=True, text=True, timeout=10)
    case("a pre-existing wide-open lock folder is tightened to mode 700", "yes", "yes" if "got" in r.stdout and (os.stat(T3 + "/locks").st_mode & 0o777) == 0o700 else "no: %o" % (os.stat(T3 + "/locks").st_mode & 0o777))
    # a folder that is not mine (here /usr) or is a symlink to one of mine is refused, and nothing is created in it
    r = subprocess.run(["bash", "-c", ". '%s'; echo got" % LOCKSH], env=dict(os.environ, SB_LOCK_DIR="/usr"), capture_output=True, text=True, timeout=10)
    case("a lock folder owned by someone else (/usr) is refused", "yes", "yes" if r.returncode != 0 and "got" not in r.stdout and not os.path.exists("/usr/lock") else "no: rc=%s" % r.returncode)
    os.makedirs(T3 + "/real", mode=0o700); os.symlink(T3 + "/real", T3 + "/linkdir")
    r = subprocess.run(["bash", "-c", ". '%s'; echo got" % LOCKSH], env=dict(os.environ, SB_LOCK_DIR=T3 + "/linkdir"), capture_output=True, text=True, timeout=10)
    case("a lock folder that is a symlink is refused", "yes", "yes" if r.returncode != 0 and "got" not in r.stdout and not os.path.exists(T3 + "/real/lock") else "no: rc=%s" % r.returncode)
    shutil.rmtree(T2, ignore_errors=True); shutil.rmtree(T3, ignore_errors=True)
    shutil.rmtree(T, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

#!/usr/bin/env python3
"""Offline tests for sandbox/ck-sandbox-run (the root wrapper) and the CK_SANDBOX switch. No sudo, no systemd, no build disk:
a COPY of the wrapper gets its constants rewritten to temp folders and the current user, and systemd-run/systemctl are stubs.
Env SANDBOX_SRC points at another toolchain root (the mutation run uses it)."""
import getpass, grp, os, re, shutil, signal, subprocess, sys, tempfile, time

SEP = os.path.dirname(os.path.abspath(__file__)); TOOL = os.environ.get("SANDBOX_SRC") or os.path.dirname(SEP)
WRAPPER = TOOL + "/sep/sandbox/ck-sandbox-run"
TMP = tempfile.mkdtemp(prefix="sbx_t_"); res = []
ME = getpass.getuser(); GRP = grp.getgrgid(os.getgid()).gr_name
def case(name, ok, note=""):
    res.append(bool(ok)); print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else "  " + str(note)[-300:]))
def w(path, text="x\n", mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w").write(text)
    if mode: os.chmod(path, mode)
    return path
def read(p): return open(p).read() if os.path.exists(p) else ""

M = TMP + "/M"; STATE = TMP + "/state"; OPT = TMP + "/opt"; CALLS = TMP + "/calls"
for d in (M + "/ck-run", M + "/results", STATE, OPT): os.makedirs(d)
if os.path.exists(TOOL + "/sep/runner/handoff.py"): shutil.copy(TOOL + "/sep/runner/handoff.py", OPT + "/handoff.py")
secret = w(TMP + "/root_secret", "ROOT-SECRET\n")
# the stub "unit": records its arguments, writes results (one real, one link to a secret) into the bound out folder, may sleep
w(TMP + "/systemd-run", """#!/bin/bash
echo "RUN $*" >> %(calls)s
out=""; for a in "$@"; do case "$a" in BindPaths=*:%(m)s/out) out="${a#BindPaths=}"; out="${out%%:*}";; esac; done
mkdir -p "$out/app/test-results/testDebugUnitTest"
echo '<ok/>' > "$out/app/test-results/testDebugUnitTest/TEST-a.xml"
ln -s %(secret)s "$out/app/test-results/testDebugUnitTest/TEST-link.xml"
echo BUILD-OUTPUT
[ -z "${STUB_SLEEP:-}" ] && [ ! -e %(calls)s.sleep ] || sleep 20
""" % {"calls": CALLS, "m": M, "secret": secret}, 0o755)
w(TMP + "/systemctl", "#!/bin/bash\necho \"CTL $*\" >> %s\n" % CALLS, 0o755)

CONST = {"M": M, "STATE": STATE, "OPT": OPT, "LOCK": TMP + "/lock", "OWNER": ME, "RUSER": ME, "RGROUP": GRP, "NEED_UID": str(os.getuid()),
         "SYSTEMD_RUN": TMP + "/systemd-run", "SYSTEMCTL": TMP + "/systemctl", "MIN_FREE_KB": "1000", "DEADLINE": "60"}
def build_wrapper(**over):
    src = read(WRAPPER)
    for k, v in dict(CONST, **over).items():
        src, n = re.subn(r"(?m)^%s=.*$" % k, "%s=%s" % (k, v), src)
        if n != 1 and src: raise SystemExit("constant %s found %d times" % (k, n))
    return w(TMP + "/wrapper", src, 0o755)

def scratch(name="ckrun-test-abcd1234"):
    p = M + "/ck-run/" + name; os.makedirs(p, exist_ok=True); return p
def run(args, env=None, **over):
    if os.path.exists(CALLS): os.remove(CALLS)
    return subprocess.run(["bash", build_wrapper(**over)] + args, capture_output=True, text=True, timeout=60, env=dict(os.environ, **(env or {})))

if not os.path.exists(WRAPPER):
    case("the wrapper exists", False, WRAPPER)
else:
    T = ":app:testDebugUnitTest"; C = ":app:compileDebugKotlin"; s = scratch()
    p = run([s, T, "--tests", "*.FooTest", "--no-daemon", "--console=plain"])
    calls = read(CALLS)
    case("a valid test run succeeds and passes the unit's output through", p.returncode == 0 and "BUILD-OUTPUT" in p.stdout, p.stdout + p.stderr)
    for flag in ("PrivateNetwork=yes", "PrivateTmp=yes", "ProtectSystem=strict", "ProtectHome=yes", "ProtectProc=invisible", "NoNewPrivileges=yes",
                 "CapabilityBoundingSet=", "TemporaryFileSystem=/media:ro", "RuntimeMaxSec=", "--offline", "--no-build-cache", "--no-configuration-cache",
                 "--uid=" + ME, OPT + "/init.gradle", "*.FooTest"):
        case("the unit is started with %s" % flag.replace(TMP, "<tmp>"), flag in calls, calls)
    out = M + "/results/" + os.path.basename(s)
    case("results: only the plain XML is copied, the linked one is not followed", os.path.isdir(out) and sorted(os.listdir(out)) == ["TEST-a.xml"], os.listdir(out) if os.path.isdir(out) else p.stderr)
    case("per-run state is removed afterwards", os.listdir(STATE) == [], os.listdir(STATE))
    shutil.rmtree(out, ignore_errors=True); run([s, C])
    case("a compile run copies no results", not os.path.exists(out))
    for label, args in (("a caller init script", [s, C, "-I", secret]), ("an unknown flag", [s, C, "--scan"]), ("an unknown task", [s, ":app:assembleDebug"]),
                        ("no task", [s]), ("a bad --tests pattern", [s, T, "--tests", "x;y"])):
        p = run(args)
        case("refused: %s" % label, p.returncode == 2 and "RUN " not in read(CALLS), p.stderr)
    nested = scratch("ckrun-test-abcd1234/ckrun-test-efgh5678"); os.symlink(TMP, M + "/ck-run/ckrun-test-link0000"); odd = scratch("other")
    for label, path in (("'..' escape", M + "/ck-run/../ck-run/ckrun-test-abcd1234"), ("a symlink", M + "/ck-run/ckrun-test-link0000"),
                        ("a nested folder", nested), ("a name mkdtemp does not produce", odd), ("a folder elsewhere", TMP)):
        p = run([path, C])
        case("refused scratch: %s" % label, p.returncode == 2 and "RUN " not in read(CALLS), p.stderr)
    p = run([s, C], OWNER="somebody_else")
    case("refused scratch: not owned by the owner", p.returncode == 2 and "RUN " not in read(CALLS), p.stderr)
    p = run([s, C], NEED_UID="4242")
    case("refused: not run as the required user", p.returncode == 2 and "RUN " not in read(CALLS), p.stderr)
    p = run([s, C], MIN_FREE_KB="999999999999")
    case("refused: not enough free space", p.returncode == 1 and "RUN " not in read(CALLS) and "free" in p.stderr, p.stderr)
    os.makedirs(STATE + "/run-orphan00/gradle-home"); run([s, C])
    case("an orphaned run folder is removed and old units are stopped first", os.listdir(STATE) == [] and read(CALLS).find("CTL stop") >= 0 and read(CALLS).find("CTL stop") < read(CALLS).find("RUN "), read(CALLS))
    import fcntl
    held = os.open(TMP + "/lock", os.O_WRONLY | os.O_CREAT, 0o600); fcntl.flock(held, fcntl.LOCK_EX)
    try:
        subprocess.run(["bash", build_wrapper(), s, C], capture_output=True, timeout=5); got = "ran"
    except subprocess.TimeoutExpired:
        got = "waited"
    os.close(held)
    case("a second wrapper waits for the lock", got == "waited", got)
    # TERM while the unit runs: the unit is stopped and the state removed
    if os.path.exists(CALLS): os.remove(CALLS)
    w(CALLS + ".sleep"); wr = build_wrapper()
    pr = subprocess.Popen(["bash", wr, s, C], stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    for _ in range(100):
        if "RUN " in read(CALLS): break
        time.sleep(0.1)
    started = read(CALLS).count("CTL stop"); pr.send_signal(signal.SIGTERM)
    try: pr.wait(timeout=10); finished = True
    except subprocess.TimeoutExpired: finished = False
    case("TERM: the wrapper stops the unit, cleans up and exits non-zero", finished and pr.returncode != 0 and read(CALLS).count("CTL stop") > started and os.listdir(STATE) == [], (finished, pr.returncode, read(CALLS)[-200:], os.listdir(STATE)))
    try: os.killpg(pr.pid, signal.SIGKILL)
    except ProcessLookupError: pass
    p = run([s, C], env={"STUB_SLEEP": "1"}, DEADLINE="2")
    case("the wrapper's own deadline stops the unit and fails", p.returncode != 0 and read(CALLS).count("CTL stop") >= 2, (p.returncode, read(CALLS)[-200:]))
    os.remove(CALLS + ".sleep")
    p = run(["--reap"])
    case("--reap stops the units (text of the kill is checked, the stub user's processes are not killed)", p.returncode == 0 and "CTL stop" in read(CALLS), p.stderr)

# --- the switch in the build scripts
def script_env(name, sandbox):
    home = "%s/home_%s" % (TMP, name); m = "%s/M_%s" % (TMP, name); wt = "%s/wt_%s/ckrun-test-%s" % (TMP, name, "zzzz0000")
    for p in (wt, m + "/results", home + "/bin", home + "/toolchain/sep/runner"): os.makedirs(p, exist_ok=True)
    shutil.copy(TOOL + "/sb_lock.sh", home + "/toolchain/sb_lock.sh"); w(home + "/toolchain/env.sh", "")
    shutil.copy(TOOL + "/sep/runner/handoff.py", home + "/toolchain/sep/runner/handoff.py")
    w(home + "/bin/sudo", "#!/bin/sh\necho \"SUDO $*\"\n", 0o755)
    env = dict(os.environ, HOME=home, M=m, SB_LOCK_DIR=home + "/lock", PATH=home + "/bin:" + os.environ["PATH"])
    env.pop("CK_SANDBOX", None)
    if sandbox: env["CK_SANDBOX"] = "1"
    return env, m, wt
for script, prefix, task in (("sb_build.sh", "build", ":app:testDebugUnitTest"), ("sb_compile.sh", "compile", ":app:compileDebugKotlin"),
                             ("sb_compile_tests.sh", "compile", ":app:compileDebugUnitTestKotlin")):
    for sandbox in (False, True):
        env, m, wt = script_env(script[:-3] + str(int(sandbox)), sandbox)
        subprocess.run(["bash", TOOL + "/" + script, wt], env=env, capture_output=True, text=True, timeout=60)
        line = read("%s/%s-%s.log" % (m, prefix, os.path.basename(wt)))
        if sandbox:
            case("%s with CK_SANDBOX=1 calls the sandbox wrapper, with no caller init script" % script,
                 "/usr/local/bin/ck-sandbox-run " + wt in line and task in line and " -I " not in line and "-u ckrunner" not in line, line)
        else:
            case("%s without the switch still uses the old wrapper" % script, "-u ckrunner /usr/local/bin/ck-run-gradle" in line, line)
env, m, wt = script_env("keepres", True); kept = w(m + "/results/" + os.path.basename(wt) + "/TEST-w.xml")
subprocess.run(["bash", TOOL + "/sb_build.sh", wt], env=env, capture_output=True, text=True, timeout=60)
case("sb_build.sh with CK_SANDBOX=1 leaves the wrapper's results alone", os.path.exists(kept))

# --- the runner asks the matching wrapper to reap, and waits longer than the sandbox's own limits
DRV = """
import sys, subprocess
sys.path.insert(0, %r); sys.path.insert(0, %r)
import ck_run
seen = []
ck_run.subprocess.run = lambda cmd, **kw: seen.append(cmd)
ck_run.handoff.runner_pids = lambda *a: []
ck_run.runner_clear()
print(" ".join(seen[0]), "| timeout", ck_run.TIMEOUT)
"""
for flag, want in (("1", "sudo -n /usr/local/bin/ck-sandbox-run --reap | timeout 6000"), ("0", "sudo -n -u ckrunner /usr/local/bin/ck-run-gradle --reap | timeout 1800")):
    env = dict(os.environ, CK_SANDBOX=flag); env.pop("CK_RUN_STUB", None); env.pop("CK_RUN_TIMEOUT", None)
    p = subprocess.run([sys.executable, "-I", "-B", "-c", DRV % (TOOL + "/sep/runner", TOOL + "/sep")], capture_output=True, text=True, env=env, timeout=60)
    case("runner with CK_SANDBOX=%s reaps through the matching wrapper" % flag, p.stdout.strip() == want, p.stdout + p.stderr[-200:])

shutil.rmtree(TMP, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

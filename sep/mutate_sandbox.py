#!/usr/bin/env python3
"""Mutation check for the sandbox wrapper and switch: breaks a scratch COPY one way at a time; test_sandbox.py must fail."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = "sep/sandbox/ck-sandbox-run"
M = [("network left on", W, "-p PrivateNetwork=yes ", ""), ("host files visible", W, "-p ProtectHome=yes ", ""),
     ("media not hidden", W, "-p TemporaryFileSystem=/media:ro ", ""), ("online allowed", W, "--offline --no-daemon", "--no-daemon"),
     ("any argument", W, '*) refuse "argument not allowed: $a";;', '*) ARGS+=("$a");;'),
     ("no path check", W, ' && [ "$(dirname -- "$SCRATCH")" = "$M/ck-run" ] && [ "$(realpath -e -- "$SCRATCH")" = "$SCRATCH" ]', ""),
     ("any folder name", W, ' && [[ "$(basename -- "$SCRATCH")" =~ ^ckrun-(test|code|mutant)-[A-Za-z0-9_]{8}$ ]]', ""),
     ("any folder owner", W, ' && [ "$(stat -c %U -- "$SCRATCH")" = "$OWNER" ]', ""),
     ("any caller", W, '[ "$(id -u)" = "$NEED_UID" ] || refuse "must run as root"', "true"),
     ("no lock", W, "exec 8>>\"$LOCK\"; flock 8;", ":;"), ("no free space check", W, '-ge "$MIN_FREE_KB" ]', '-ge 0 ]'),
     ("orphans kept", W, 'rm -rf -- "$STATE"/run-*', ":"), ("state kept", W, '  [ -z "$R" ] || rm -rf -- "$R"\n', ""),
     ("unit not stopped on exit", W, '  [ -z "$UNIT" ] || "$SYSTEMCTL" stop "$UNIT.service" >/dev/null 2>&1 || true   # the unit is gone before its folders are\n', ""),
     ("no signal trap", W, "trap 'exit 143' TERM INT HUP\n", "trap '' TERM INT HUP\n"),
     ("no wrapper deadline", W, '( sleep "$DEADLINE" && kill -TERM $$ )', '( true )'),
     ("results copied with cp", W, 'python3 -I "$OPT/handoff.py" results "$R" out/app/test-results/testDebugUnitTest "$dst" 0 >&2', 'rm -rf "$dst"; cp -r "$R/out/app/test-results/testDebugUnitTest" "$dst"'),
     ("switch ignored (build)", "sb_build.sh", 'if [ "${CK_SANDBOX:-0}" = 1 ]; then', 'if false; then'),
     ("switch always on (compile)", "sb_compile.sh", 'if [ "${CK_SANDBOX:-0}" = 1 ]; then', 'if true; then'),
     ("results overwritten", "sb_build.sh", '[ "${CK_SANDBOX:-0}" = 1 ] || python3', 'python3'),
     ("old reaper in sandbox mode", "sep/runner/ck_run.py", 'if SANDBOX else ["sudo", "-n", "-u"', 'if False else ["sudo", "-n", "-u"')]
killed = 0
for name, f, old, new in M:
    d = tempfile.mkdtemp(prefix="mutsbx_")
    shutil.copytree(SRC + "/sep", d + "/sep", ignore=shutil.ignore_patterns("collected", "runs", "__pycache__"))
    for s in ("sb_build.sh", "sb_compile.sh", "sb_compile_tests.sh", "sb_lock.sh"): shutil.copy(SRC + "/" + s, d + "/" + s)
    t = open(d + "/" + f).read()
    if t.count(old) != 1: print("NOT APPLIED %s (%d)" % (name, t.count(old))); continue
    open(d + "/" + f, "w").write(t.replace(old, new))
    try:
        r = subprocess.run([sys.executable, "-B", d + "/sep/test_sandbox.py"], capture_output=True, text=True, env=dict(os.environ, SANDBOX_SRC=d), timeout=200)
        ok = r.returncode != 0
    except subprocess.TimeoutExpired:
        ok = True
    killed += ok; print("%-28s %s" % (name, "KILLED" if ok else "SURVIVED"))
    shutil.rmtree(d, ignore_errors=True)
print("killed %d / %d" % (killed, len(M))); sys.exit(0 if killed == len(M) else 1)

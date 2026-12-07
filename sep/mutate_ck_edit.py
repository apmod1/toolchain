#!/usr/bin/env python3
"""Mutation check: each fault is applied to a scratch copy and test_ck_edit.py must fail.

An unmutated copy, built the same way, must pass first. A mutant is caught only if the suite runs to its TOTAL line with a failed case;
a crash or timeout of the suite is reported as ERROR and is not a catch. A mutant that does not compile stops the run."""
import os, re, shutil, signal, subprocess, sys, tempfile
SEP = os.path.dirname(os.path.abspath(__file__))
S, H = "ck_edit_server.py", "role_hook.py"
M = [("server: read check instead of write", S, "check_path(role, path, True)", "check_path(role, path, False)"),
     ("server: no path check", S, "    if not ok:\n        raise Refused", "    if False:\n        raise Refused"),
     ("server: hard links allowed", S, " or st.st_nlink != 1", ""),
     ("server: non-regular allowed", S, "not stat.S_ISREG(st.st_mode) or ", ""),
     ("server: repeated allowed", S, "if data.find(old, at + 1) >= 0:", "if False:"),
     ("server: overlap not counted", S, "data.find(old, at + 1)", "data.find(old, at + len(old))"),
     ("server: missing allowed", S, "if at < 0:", "if False:"),
     ("server: empty/same allowed", S, 'if old == "" or old == new:', "if False:"),
     ("server: no truncate", S, "        f.truncate()\n", ""),
     ("server: no output size cap", S, "if len(out) > MAX_BYTES:", "if False:"),
     ("server: no input size cap", S, "if st.st_size > MAX_BYTES:", "if False:"),
     ("server: input cap refuses exactly the cap", S, "st.st_size > MAX_BYTES", "st.st_size >= MAX_BYTES"),
     ("server: input cap allows one over", S, "st.st_size > MAX_BYTES", "st.st_size > MAX_BYTES + 1"),
     ("server: output cap refuses exactly the cap", S, "len(out) > MAX_BYTES", "len(out) >= MAX_BYTES"),
     ("server: output cap allows one over", S, "len(out) > MAX_BYTES", "len(out) > MAX_BYTES + 1"),
     ("server: MAX_BYTES one lower", S, "MAX_BYTES = 2_000_000", "MAX_BYTES = 1_999_999"),
     ("server: MAX_BYTES one higher", S, "MAX_BYTES = 2_000_000", "MAX_BYTES = 2_000_001"),
     ("server: output cap counts characters", S, "len(out) > MAX_BYTES", 'len(out.decode("utf-8", "replace")) > MAX_BYTES'),
     ("server: creates files", S, "os.O_RDWR |", "os.O_CREAT | os.O_RDWR |"),
     ("server: starts for any role", S, " or sys.argv[1] not in role_hook.load()[\"roles\"]", ""),
     ("hook: tool has no rule", H, '               "mcp__ckedit__edit": "file_path"}', "               }"),
     ("hook: write rule weakened to read", H, "return (*check_path(role, p, True), p)", "return (*check_path(role, p, False), p)")]
def build(d, f=None, old=None, new=None):          # the control and every mutant are built here
    os.mkdir(d)
    for x in (S, H, "roles.json", "test_ck_edit.py"): shutil.copy(os.path.join(SEP, x), d)
    if f:
        s = open(os.path.join(d, f)).read(); assert s.count(old) == 1, old
        s = s.replace(old, new)
        compile(s, f, "exec")                      # a mutant that does not compile would "fail" cases and pass for a catch
        with open(os.path.join(d, f), "w") as out: out.write(s)
def run(d):
    """(exit code, passed, total, last stderr line); passed and total are None unless the suite printed its TOTAL line."""
    try: p = subprocess.run([sys.executable, d + "/test_ck_edit.py"], capture_output=True, text=True, errors="replace", timeout=300,
                            env=dict(os.environ, TMPDIR=TMPD))
    except subprocess.TimeoutExpired: return None, None, None, "timeout"
    t = re.search(r"^TOTAL passed (\d+) / (\d+)$", p.stdout, re.M)
    last = (p.stderr.strip().splitlines() or [""])[-1][:200]
    return (p.returncode, int(t[1]), int(t[2]), last) if t else (p.returncode, None, None, last)

def stop(n, _): signal.signal(n, signal.SIG_IGN); sys.exit(128 + n)      # exit through the finally below; a repeat must not cut it short
for n in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
    if signal.getsignal(n) != signal.SIG_IGN: signal.signal(n, stop)
BASE = tempfile.mkdtemp(prefix="mutckedit_")        # everything this run creates, including the suite's ckedit_* folders
try:
    TMPD = BASE + "/tmp"; os.mkdir(TMPD)            # must exist, or tempfile silently falls back to /tmp
    build(BASE + "/control")
    rc, passed, total, err = run(BASE + "/control")
    if rc != 0 or not total or passed != total:
        sys.exit("ABORT: the unmutated copy is not green (exit %s, passed %s / %s) %s" % (rc, passed, total, err))
    print("control green %d / %d" % (passed, total), flush=True)
    caught = 0
    for i, (name, f, old, new) in enumerate(M):
        d = "%s/m%d" % (BASE, i); build(d, f, old, new)
        rc, passed, total, err = run(d)
        verdict = "ERROR   " if rc not in (0, 1) or total is None else "caught  " if rc == 1 and passed < total else "SURVIVED"
        caught += verdict == "caught  "
        print("%s %s%s" % (verdict, name, " (exit %s: %s)" % (rc, err) if verdict == "ERROR   " else ""), flush=True)
        shutil.rmtree(d)
finally:
    shutil.rmtree(BASE, ignore_errors=True)
    if os.path.exists(BASE): print("WARNING: could not remove " + BASE, file=sys.stderr)
print("mutants caught %d / %d" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)

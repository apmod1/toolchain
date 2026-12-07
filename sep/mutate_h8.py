#!/usr/bin/env python3
"""Mutation check for H8: one fault at a time in a COPY of runner/ck_run.py; test_h8_blind.py, test_h7_ab.py or test_ck_run.py must fail.
An unmutated copy must pass all three first. A judge counts only if it reaches its TOTAL line with a failed case."""
import os, re, shutil, signal, subprocess, sys, tempfile
SEP = os.path.dirname(os.path.abspath(__file__))
JUDGES = ("test_h8_blind.py", "test_h7_ab.py", "test_ck_run.py")
M = [("pruning skipped", 'if role == "ck-test":                               # H8', 'if False:                                           # H8'),
     ("write rule instead of read rule", "role_hook.check_path(rule, there, False)[0]", "role_hook.check_path(rule, there, True)[0]"),
     ("workspace link guard removed", "os.path.realpath(there) != os.path.join(real_ws, rel) or ", ""),
     ("other source sets kept", "                shutil.rmtree(p); dirs.remove(d)\n", "                pass\n"),
     ("resources pruned too", "            if not f.lower().endswith(TEST_SOURCE_EXT): continue\n", ""),
     ("extension check case-sensitive", "if not f.lower().endswith(TEST_SOURCE_EXT)", "if not f.endswith(TEST_SOURCE_EXT)"),
     ("empty hidden folders kept", "        if dp != top and not os.listdir(dp): os.rmdir(dp)", "        pass"),
     ("modify manifest not checked up front", "            role_hook.modifying_set(rule)\n", "            pass\n"),
     ("foreign manifest accepted", 'raise ValueError("modify_manifest is not the manifest of this workspace")', "pass"),
     ("foreign workspace accepted", 'raise ValueError("the workspace of the manifest is not the configured one")', "pass"),
     ("prune error swallowed", "            refuse_read_rule(e)\n    import grp", "            os.makedirs(scratch, exist_ok=True)\n    import grp"),
     ("hidden file names show frames", 'production_basenames(man["rev"]), rule)', 'production_basenames(man["rev"]))'),
     ("hidden names count as typed", "typed = typed_tokens(ws, rule) if guard", "typed = typed_tokens(ws) if guard"),
     ("helper ignores the rule", "            if rule is None or (", "            if True or (")]

def build(d, old=None, new=None):
    shutil.copytree(SEP, d, ignore=shutil.ignore_patterns("collected", "runs", "__pycache__", "*.log"))
    if old is None: return
    p = d + "/runner/ck_run.py"; s = open(p).read(); assert s.count(old) == 1, old
    s = s.replace(old, new); compile(s, p, "exec")
    with open(p, "w") as f: f.write(s)

def judge(d, name):
    """'pass', 'fail' (ran to the end with a failed case) or 'error'."""
    env = dict(os.environ, TMPDIR=TMPD, SEP_UNDER_TEST=d, H7_SEP=d)
    try: p = subprocess.run([sys.executable, "-B", d + "/" + name], capture_output=True, text=True, errors="replace", timeout=600, env=env)
    except subprocess.TimeoutExpired: return "error"
    t = re.search(r"^TOTAL passed (\d+) / (\d+)$", p.stdout, re.M)
    if not t: return "error"
    if p.returncode == 0 and t[1] == t[2]: return "pass"
    return "fail" if p.returncode == 1 and int(t[1]) < int(t[2]) else "error"

def stop(n, _): signal.signal(n, signal.SIG_IGN); sys.exit(128 + n)
for n in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
    if signal.getsignal(n) != signal.SIG_IGN: signal.signal(n, stop)
BASE = tempfile.mkdtemp(prefix="muth8_")
try:
    TMPD = BASE + "/tmp"; os.mkdir(TMPD)
    build(BASE + "/control")
    for j in JUDGES:
        if judge(BASE + "/control", j) != "pass": sys.exit("ABORT: %s is not green on the unmutated copy" % j)
    print("control green: %s" % ", ".join(JUDGES), flush=True)
    caught = 0
    for i, (name, old, new) in enumerate(M):
        d = "%s/m%d" % (BASE, i); build(d, old, new); verdict, by = "SURVIVED", ""
        for j in JUDGES:
            r = judge(d, j)
            if r == "fail": verdict, by = "caught", j; break
            if r == "error": verdict, by = "ERROR", j
        caught += verdict == "caught"; print("%-9s %-40s %s" % (verdict, name, by), flush=True)
        shutil.rmtree(d, ignore_errors=True)
finally:
    shutil.rmtree(BASE, ignore_errors=True)
print("mutants caught %d / %d" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)

#!/usr/bin/env python3
"""Mutation check for the ckedit fixes: each mutant is applied to a scratch copy of the FIXED server and BOTH suites run on it
(test_ck_edit.py, the old suite, and test_ck_edit_fixes.py, the new blind suite). Owner ruling 2026-12-18: both suites per mutant.

Mutants come from MUTANTS.json (the blind designer's list, archived in docs/ckedit/mutants/). Nothing here touches the live, root-owned server
or the real roles.json: the server under test is a COPY made in a scratch folder, role_hook.py and roles.json are copied (read only).

Verdicts per mutant: caught-new (only the new suite fails), caught-old (only the old suite fails), caught-both, SURVIVED (both green), ERROR
(a suite crashed or timed out: not a catch). The control (unmutated copy) must pass both suites in full, or the run aborts.
A mutant whose anchor does not occur exactly once, or that does not compile, stops the run.

Usage: python3 -I mutate_ck_edit_fixes.py [--only M02,M20] [--expect-new N]    (run from anywhere; the defaults below are relative to this file)
Environment: CKFIX_SERVER_DIR (folder with the fixed ck_edit_server.py; default: this folder, which holds the installed fixed server), CKFIX_SEP
(folder with role_hook.py, roles.json, test_ck_edit.py; default: this folder), CKFIX_MUTANTS (default docs/ckedit/mutants/MUTANTS.json),
CKFIX_NEW_SUITE (default test_ck_edit_fixes.py in this folder; 60 cases).
Adapted 2026-12-18 from the work-folder version that produced runs 1 to 4 (`docs/ckedit/runs/`): only the default paths and the default case count changed."""
import json, os, re, shutil, signal, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_DIR = os.path.abspath(os.environ.get("CKFIX_SERVER_DIR", HERE))
SEP = os.path.abspath(os.environ.get("CKFIX_SEP", HERE))
MUTANTS = os.path.abspath(os.environ.get("CKFIX_MUTANTS", HERE + "/docs/ckedit/mutants/MUTANTS.json"))
NEW_SUITE = os.path.abspath(os.environ.get("CKFIX_NEW_SUITE", HERE + "/test_ck_edit_fixes.py"))
OLD_SUITE = SEP + "/test_ck_edit.py"
SERVER = "ck_edit_server.py"
EXPECT_NEW = 60       # number of cases in the new suite; the control aborts if it differs. Changed on purpose, not by the run, with --expect-new N
if "--expect-new" in sys.argv:        # (amendment 1 adds cases: the owner-approved count is passed here and recorded in the run file)
    EXPECT_NEW = int(sys.argv[sys.argv.index("--expect-new") + 1])
only = None
if "--only" in sys.argv:
    only = set(sys.argv[sys.argv.index("--only") + 1].split(","))

def build(d, old=None, new=None):
    os.mkdir(d)
    shutil.copy(os.path.join(SERVER_DIR, SERVER), d)
    for x in ("role_hook.py", "roles.json"): shutil.copy(os.path.join(SEP, x), d)
    shutil.copy(OLD_SUITE, d); shutil.copy(NEW_SUITE, os.path.join(d, "test_ck_edit_fixes.py"))     # the copy is always run under this name
    if old is not None:
        p = os.path.join(d, SERVER); s = open(p).read()
        assert s.count(old) == 1, "anchor count %d: %r" % (s.count(old), old[:60])
        s = s.replace(old, new)
        compile(s, SERVER, "exec")                    # a mutant that does not compile would fail cases and pass for a catch
        with open(p, "w") as out: out.write(s)

def run(d, suite, extra_env):
    """(exit code, passed, total, last stderr line); passed and total are None unless the suite printed its TOTAL line."""
    try:
        p = subprocess.run([sys.executable, d + "/" + suite], capture_output=True, text=True, errors="replace", timeout=300,
                           env=dict(os.environ, TMPDIR=TMPD, **extra_env), cwd=d)
    except subprocess.TimeoutExpired:
        return None, None, None, "timeout", []
    t = re.search(r"^TOTAL passed (\d+) / (\d+)$", p.stdout, re.M)
    last = (p.stderr.strip().splitlines() or [""])[-1][:200]
    failed = [x.split(" :: ")[0].strip() for x in re.findall(r"^FAIL\s+(.+)$", p.stdout, re.M)]
    return (p.returncode, int(t[1]), int(t[2]), last, failed) if t else (p.returncode, None, None, last, failed)

def both(d):
    old = run(d, "test_ck_edit.py", {})
    new = run(d, "test_ck_edit_fixes.py", {"SEP_UNDER_TEST": d})
    return old, new

def stop(n, _): signal.signal(n, signal.SIG_IGN); sys.exit(128 + n)
for n in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
    if signal.getsignal(n) != signal.SIG_IGN: signal.signal(n, stop)

mut = json.load(open(MUTANTS))
if only: mut = [m for m in mut if m["id"] in only]
BASE = tempfile.mkdtemp(prefix="mutckfix_")
TMPD = BASE + "/tmp"
counts = {"caught-new": 0, "caught-old": 0, "caught-both": 0, "SURVIVED": 0, "ERROR": 0}
try:
    os.mkdir(TMPD)
    build(BASE + "/control")
    old, new = both(BASE + "/control")
    print("control: old suite %s, new suite %s" % (old[:3], new[:3]), flush=True)
    for r in (old, new):
        if r[0] != 0 or not r[2] or r[1] != r[2]:
            sys.exit("ABORT: the unmutated copy is not green (exit %s, passed %s / %s) %s" % (r[0], r[1], r[2], r[3]))
    if old[2] != 89 or new[2] != EXPECT_NEW:
        sys.exit("ABORT: unexpected case counts (old %s, new %s); expected 89 and %d" % (old[2], new[2], EXPECT_NEW))
    print("control green: old 89 / 89, new %d / %d" % (EXPECT_NEW, EXPECT_NEW), flush=True)
    for m in mut:
        d = "%s/%s" % (BASE, m["id"]); build(d, m["old"], m["new"])
        old, new = both(d)
        bad = [r for r in (old, new) if r[0] not in (0, 1) or r[2] is None]
        oc, nc = old[0] == 1 and old[1] < old[2], new[0] == 1 and new[1] < new[2]
        v = "ERROR" if bad else "caught-both" if oc and nc else "caught-new" if nc else "caught-old" if oc else "SURVIVED"
        counts[v] += 1
        detail = ""
        if bad: detail = " (old exit %s %s; new exit %s %s)" % (old[0], old[3], new[0], new[3])
        else:
            if nc: detail += " new fails: " + ",".join(new[4][:4]) + (" +%d" % (len(new[4]) - 4) if len(new[4]) > 4 else "")
            if oc: detail += " old fails: " + "; ".join(old[4][:4]) + (" +%d" % (len(old[4]) - 4) if len(old[4]) > 4 else "")
        print("%-12s %s %s [old %s/%s, new %s/%s]%s" % (v, m["id"], m["name"], old[1], old[2], new[1], new[2], detail), flush=True)
        shutil.rmtree(d)
finally:
    shutil.rmtree(BASE, ignore_errors=True)
    if os.path.exists(BASE): print("WARNING: could not remove " + BASE, file=sys.stderr)
print("summary: " + ", ".join("%s %d" % kv for kv in counts.items()) + " of %d" % len(mut))
sys.exit(0 if counts["SURVIVED"] == 0 and counts["ERROR"] == 0 else 1)

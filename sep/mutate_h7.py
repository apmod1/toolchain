#!/usr/bin/env python3
"""Mutation check for H7: breaks a COPY of the collector or the hook one way at a time; test_h7_ab.py must fail.
usage: mutate_h7.py [hook file]   (default: role_hook.py next to this script)"""
import os, shutil, subprocess, sys, tempfile
SEP = os.path.dirname(os.path.abspath(__file__)); HOOK = sys.argv[1] if len(sys.argv) > 1 else SEP + "/role_hook.py"
M = [("collector: existence check back", "sb_ws.py", "if within(rel, hidden) and not (", 'if kind == "modified" and within(rel, hidden) and not ('),
     ("collector: deny list answers first", "sb_ws.py", '            if within(rel, hidden) and not', '            if within(rel, dn): why = "path is denied for this role"\n            elif within(rel, hidden) and not'),
     ("collector: any folder", "sb_ws.py", "not (within(rel, new_roots) or rel in listed):", "not (True or rel in listed):"),
     ("build refusal removed", "sb_ws.py", "        if any(held):\n", "        if False:\n"),
     ("hook: existence check back", "HOOK", "        if not (listed or own):", "        if os.path.exists(real) and not (listed or own):"),
     ("hook: deny list answers first", "HOOK", '    real = rp(path)\n    if role.get("hidden_reads")', '    real = rp(path)\n    if under(real, [rp(d) for d in role.get("deny", [])]): return False, "denied for this role: %s" % path\n    if role.get("hidden_reads")'),
     ("hook: any folder", "HOOK", "        own = under(real, [rp(n) for n in role.get(\"new_file_roots\", [])])\n", "        own = True\n"),
     ("hook: own folder unreadable", "HOOK", "        listed = real in modifying_set(role)\n", "        listed = real in modifying_set(role)\n        if not write and not listed: return False, \"no: %s\" % path\n")]
control = subprocess.run([sys.executable, "-B", SEP + "/test_h7_ab.py"], capture_output=True, text=True, timeout=300)
if control.returncode: sys.exit("ABORT: the unmutated suite is not green, so no mutant result would mean anything")
killed = 0
for name, target, old, new in M:
    d = tempfile.mkdtemp(prefix="muth7_")
    shutil.copytree(SEP, d + "/sep", ignore=shutil.ignore_patterns("collected", "runs", "__pycache__", "role_hook.py"))
    hook = d + "/role_hook.py"; shutil.copyfile(HOOK, hook); shutil.copyfile(HOOK, d + "/sep/role_hook.py")
    f = hook if target == "HOOK" else d + "/sep/" + target
    s = open(f).read()
    if s.count(old) != 1: print("NOT APPLIED %s (%d)" % (name, s.count(old))); continue
    open(f, "w").write(s.replace(old, new))
    r = subprocess.run([sys.executable, "-B", SEP + "/test_h7_ab.py"], capture_output=True, text=True, timeout=300, env=dict(os.environ, H7_SEP=d + "/sep", H7_HOOK=hook))
    killed += r.returncode != 0; print("%-38s %s" % (name, "KILLED" if r.returncode else "SURVIVED"))
    shutil.rmtree(d, ignore_errors=True)
print("killed %d / %d" % (killed, len(M))); sys.exit(0 if killed == len(M) else 1)

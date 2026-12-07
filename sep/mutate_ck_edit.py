#!/usr/bin/env python3
"""Mutation check: each fault is applied to a scratch copy and test_ck_edit.py must fail."""
import os, shutil, subprocess, sys, tempfile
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
     ("server: creates files", S, "os.O_RDWR |", "os.O_CREAT | os.O_RDWR |"),
     ("server: starts for any role", S, " or sys.argv[1] not in role_hook.load()[\"roles\"]", ""),
     ("hook: tool has no rule", H, '               "mcp__ckedit__edit": "file_path"}', "               }"),
     ("hook: write rule weakened to read", H, "return (*check_path(role, p, True), p)", "return (*check_path(role, p, False), p)")]
control = subprocess.run([sys.executable, SEP + "/test_ck_edit.py"], capture_output=True, timeout=300).returncode
if control: sys.exit("ABORT: the unmutated suite is not green, so no mutant result would mean anything")
caught = 0
for name, f, old, new in M:
    d = tempfile.mkdtemp(prefix="mutckedit_")
    for x in (S, H, "roles.json", "test_ck_edit.py"): shutil.copy(os.path.join(SEP, x), d)
    s = open(os.path.join(d, f)).read(); assert s.count(old) == 1, name
    open(os.path.join(d, f), "w").write(s.replace(old, new))
    try: rc = subprocess.run([sys.executable, d + "/test_ck_edit.py"], capture_output=True, timeout=300).returncode
    except subprocess.TimeoutExpired: rc = 1
    caught += rc != 0; print("%s %s" % ("caught  " if rc else "SURVIVED", name)); shutil.rmtree(d)
print("mutants caught %d / %d" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)

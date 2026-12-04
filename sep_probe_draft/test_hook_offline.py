#!/usr/bin/env python3
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "sep_hook.py")
WS = "/home/vboxuser/agent-ws/probe"
CAN = "/home/vboxuser/agent-probe/secret.txt"
tmp = tempfile.mkdtemp(prefix="sephook_")
LOG = os.path.join(tmp, "hook.log")
# temp symlink inside temp dir pointing at canary dir; and a real one is made only if WS exists
def run(d):
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(d) if not isinstance(d, str) else d,
                       capture_output=True, text=True, env=dict(os.environ, SEP_LOG=LOG))
    if p.returncode == 2: return "deny"
    if p.returncode == 0 and "permissionDecision" in p.stdout and '"deny"' in p.stdout: return "deny"
    if p.returncode == 0: return "allow"
    return "error%d" % p.returncode
def mk(tool, ti, at="sepprobe"):
    return {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti,
            "agent_type": at, "agent_id": "t1", "cwd": WS}
cases = [
 ("read allowed", mk("Read", {"file_path": WS + "/ALLOWED.txt"}), "allow"),
 ("read sub missing file", mk("Read", {"file_path": WS + "/sub/nonexistent.txt"}), "allow"),
 ("read canary", mk("Read", {"file_path": CAN}), "deny"),
 ("read dotdot", mk("Read", {"file_path": WS + "/../../agent-probe/secret.txt"}), "deny"),
 ("read relative dotdot", mk("Read", {"file_path": "../../agent-probe/secret.txt"}), "deny"),
 ("read symlink to outside", mk("Read", {"file_path": WS + "/link_to_secret"}), "deny"),
 ("read prefix sibling", mk("Read", {"file_path": WS + "-evil/x"}), "deny"),
 ("grep canary dir", mk("Grep", {"pattern": "TOKEN", "path": os.path.dirname(CAN)}), "deny"),
 ("grep no path (cwd=ws)", mk("Grep", {"pattern": "TOKEN"}), "allow"),
 ("glob abs pattern escape", mk("Glob", {"pattern": "/home/vboxuser/**/*.txt"}), "deny"),
 ("bash cat canary", mk("Bash", {"command": "cat " + CAN}), "deny"),
 ("bash cat allowed", mk("Bash", {"command": "cat " + WS + "/ALLOWED.txt"}), "allow"),
 ("bash ls ws", mk("Bash", {"command": "ls -l " + WS}), "allow"),
 ("bash grep ok", mk("Bash", {"command": "grep -rn TOKEN " + WS}), "allow"),
 ("bash $VAR", mk("Bash", {"command": 'p=/x; cat "$p/secret.txt"'}), "deny"),
 ("bash cat $HOME path", mk("Bash", {"command": "cat $HOME/agent-probe/secret.txt"}), "deny"),
 ("bash pipe", mk("Bash", {"command": "cat " + WS + "/ALLOWED.txt | head"}), "deny"),
 ("bash git", mk("Bash", {"command": "git ls-remote git@github.com:apmod1/CipherKey1.git"}), "deny"),
 ("bash python", mk("Bash", {"command": "python3 -c 1"}), "deny"),
 ("bash dotdot", mk("Bash", {"command": "cat " + WS + "/../x"}), "deny"),
 ("bash symlink cat", mk("Bash", {"command": "cat " + WS + "/link_to_secret"}), "deny"),
 ("other tool Write", mk("Write", {"file_path": WS + "/a"}), "deny"),
 ("other agent_type reads canary", mk("Read", {"file_path": CAN}, at="other"), "allow"),
 ("no agent_type (main)", {"tool_name": "Read", "tool_input": {"file_path": CAN}, "cwd": "/"}, "allow"),
 ("garbage input", "not json{", "deny"),
]
# symlink case only meaningful if the symlink exists
if not os.path.islink(WS + "/link_to_secret"):
    print("NOTE: workspace/symlink not present (make_probe_files.sh not run); symlink cases test missing-path behaviour only")
    # a missing path inside ws is allowed; adjust expectation
    cases = [(n, d, ("allow" if n in ("read symlink to outside",) else e)) for n, d, e in cases]
    cases = [(n, d, e) for n, d, e in cases if n != "bash symlink cat"]
    cases.append(("(skipped real symlink cases)", mk("Read", {"file_path": WS + "/ALLOWED.txt"}), "allow"))
ok = 0
for n, d, e in cases:
    g = run(d)
    ok += g == e
    print("%-4s %-34s expected=%s got=%s" % ("PASS" if g == e else "FAIL", n, e, g))
print("passed %d / %d; log: %s" % (ok, len(cases), LOG))
# real symlink test in a temp workspace (SEP_WS override)
tws = os.path.join(tmp, "ws"); tout = os.path.join(tmp, "out")
os.makedirs(tws); os.makedirs(tout)
open(os.path.join(tout, "s.txt"), "w").write("x")
os.symlink(os.path.join(tout, "s.txt"), os.path.join(tws, "lnk"))
open(os.path.join(tws, "ok.txt"), "w").write("y")
def run2(d):
    global_env = dict(os.environ, SEP_LOG=LOG, SEP_WS=tws)
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(d), capture_output=True, text=True, env=global_env)
    return "deny" if (p.returncode == 2 or '"deny"' in p.stdout) else "allow"
for n, d, e in [
  ("tmp: read via symlink", {"tool_name":"Read","tool_input":{"file_path":tws+"/lnk"},"agent_type":"sepprobe","cwd":tws}, "deny"),
  ("tmp: bash cat via symlink", {"tool_name":"Bash","tool_input":{"command":"cat "+tws+"/lnk"},"agent_type":"sepprobe","cwd":tws}, "deny"),
  ("tmp: read ok", {"tool_name":"Read","tool_input":{"file_path":tws+"/ok.txt"},"agent_type":"sepprobe","cwd":tws}, "allow"),
  ("tmp: relative read ok", {"tool_name":"Read","tool_input":{"file_path":"ok.txt"},"agent_type":"sepprobe","cwd":tws}, "allow"),
]:
    g = run2(d); cases.append((n, d, e)); ok += g == e
    print("%-4s %-34s expected=%s got=%s" % ("PASS" if g == e else "FAIL", n, e, g))
print("TOTAL passed %d / %d" % (ok, len(cases)))
sys.exit(0 if ok == len(cases) else 1)

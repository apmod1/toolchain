#!/usr/bin/env python3
"""Offline tests of the ckedit server (ck_edit_server.py) and its role_hook.py rule, on placeholder workspaces."""
import atexit, json, os, shutil, signal, subprocess, sys, tempfile
SEP = os.path.dirname(os.path.abspath(__file__)); H = os.path.expanduser("~")
HOOK = SEP + "/role_hook.py"; SRV = SEP + "/ck_edit_server.py"; TOOL = "mcp__ckedit__edit"
def stop(n, _): signal.signal(n, signal.SIG_IGN); sys.exit(128 + n)      # exit normally so TMP is removed; a repeat must not cut that short
for n in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
    if signal.getsignal(n) != signal.SIG_IGN: signal.signal(n, stop)
TMP = tempfile.mkdtemp(prefix="ckedit_"); atexit.register(shutil.rmtree, TMP, True); WS = TMP + "/agent-ws"
CFGD = json.loads(open(SEP + "/roles.json").read().replace(H + "/agent-ws", WS))
CFGD["log"] = TMP + "/log"; CFGD["flag_log"] = TMP + "/flags"
TS = "/app/src/test/java/com/example"; T = WS + "/ck-test"; C = WS + "/ck-code"; S = WS + "/ck-spec"; M = WS + "/ck-mutant"
json.dump({"modifying": ["app/src/test/java/com/example/AllowedTest.kt"]}, open(TMP + "/modify.json", "w"))
CFGD["roles"]["ck-test"]["modify_manifest"] = TMP + "/modify.json"
CFG = TMP + "/roles.json"; json.dump(CFGD, open(CFG, "w"))
res = []
def case(name, ok, extra=""):
    res.append(bool(ok)); print("%s  %s %s" % ("PASS" if ok else "FAIL", name, "" if ok else extra))
def mk(p, data=b"alpha beta beta\n"):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(data); return p
def get(p): return open(p, "rb").read()
def hook(role, ti):
    p = subprocess.run([sys.executable, HOOK], input=json.dumps({"agent_type": role, "agent_id": "t", "tool_name": TOOL, "tool_input": ti}),
                       capture_output=True, text=True, env=dict(os.environ, SEP_ROLES=CFG))
    if p.returncode == 0 and not p.stdout: return "allow", ""
    if p.returncode == 0 and '"deny"' in p.stdout: return "deny", json.loads(p.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
    return "block", p.stderr
def rpc(role, msgs, raw=None, cfg=CFG):
    inp = raw if raw is not None else "".join(json.dumps(m) + "\n" for m in msgs)
    p = subprocess.run([sys.executable, "-I", SRV] + ([role] if role else []), input=inp, capture_output=True, text=True, timeout=20, env=dict(os.environ, SEP_ROLES=cfg))
    return p, [json.loads(l) for l in p.stdout.splitlines()]
def call(role, args, cfg=CFG):
    p, out = rpc(role, [{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "edit", "arguments": args}}], cfg=cfg)
    if len(out) != 1 or "result" not in out[0]: return None, "NO RESULT rc=%s %s" % (p.returncode, p.stderr[-200:])
    r = out[0]["result"]; return (not r.get("isError", False)), r["content"][0]["text"]
def a(p, old="alpha", new="gamma"): return {"file_path": p, "old_string": old, "new_string": new}

# protocol
p, out = rpc("ck-test", [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                         {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, {"jsonrpc": "2.0", "id": 2, "method": "server/discover"}])
case("initialize, tools/list, unknown method", len(out) == 3 and out[0]["result"]["protocolVersion"] == "2025-06-18" and [t["name"] for t in out[1]["result"]["tools"]] == ["edit"] and out[2]["error"]["code"] == -32601, p.stderr[-200:])
p, out = rpc("ck-test", None, raw='not json\n[1]\n{"jsonrpc":"2.0","id":5,"method":"ping"}\n')
case("junk lines do not kill the server", len(out) == 1 and out[0]["id"] == 5, p.stderr[-200:])
for bad in (None, "nobody"):
    p, out = rpc(bad, [{"jsonrpc": "2.0", "id": 1, "method": "ping"}]); case("server refuses to start for role %r" % bad, p.returncode != 0 and not out)

# every role edits inside its write roots
good = {"ck-test": T + TS + "/agent/NewTest.kt", "ck-code": C + "/app/src/main/java/A.kt", "ck-spec": S + "/spec/SPEC_FOR_AGENTS.md", "ck-mutant": M + "/mutants/MUTANTS.json"}
for role, path in good.items():
    case("%s has the tool in roles.json" % role, TOOL in CFGD["roles"][role]["tools"])
    mk(path); d = hook(role, a(path)); ok, msg = call(role, a(path))
    case("%s edits its own file" % role, d[0] == "allow" and ok and get(path) == b"gamma beta beta\n", "%s %s" % (d, msg))

# refusals: hook and server agree, the file is untouched, existing and missing files answer alike
bad = [("ck-test", T + TS + "/OtherTest.kt", T + TS + "/NoSuchTest.kt", "hidden test"),
       ("ck-test", TMP + "/outside/secret.txt", TMP + "/outside/nothing.txt", "outside the workspace"),
       ("ck-test", C + "/app/src/main/java/B.kt", C + "/app/src/main/java/No.kt", "another role's workspace"),
       ("ck-code", C + "/app/build.gradle.kts", C + "/app/nothing.kts", "readable but not writable"),
       ("ck-mutant", M + "/app/src/main/java/P.kt", M + "/app/src/main/java/No.kt", "mutant on production")]
for role, there, gone, label in bad:
    mk(there)
    seen = set()
    for path in (there, gone):
        for old in ("alpha", "zzz-absent", "beta"):
            d = hook(role, a(path, old)); ok, msg = call(role, a(path, old))
            case("%s %s %s old=%s refused by hook and server" % (role, label, os.path.basename(path), old), d[0] == "deny" and ok is False and "denied" in msg, "%s %s" % (d, msg))
            seen.add((d[1].replace(path, "P"), msg.replace(path, "P")))
    case("%s %s: one identical answer for existing and missing" % (role, label), len(seen) == 1, str(seen))
    case("%s %s: nothing changed or created" % (role, label), get(there) == b"alpha beta beta\n" and not os.path.exists(gone))
listed = mk(T + TS + "/AllowedTest.kt"); ok, msg = call("ck-test", a(listed)); case("listed test file is editable", ok and get(listed).startswith(b"gamma"), msg)
sup = mk(T + TS + "/RobolectricSecurityTestSupport.kt"); ok, msg = call("ck-test", a(sup)); case("support file is never edited", ok is False and get(sup).startswith(b"alpha"), msg)

# one write check is enough only while every writable path is also readable
sys.path.insert(0, SEP); import role_hook
only_w = {"write_roots": [TMP + "/w"], "read_roots": []}
case("a writable path is also readable", role_hook.check_path(only_w, TMP + "/w/f", False)[0] and role_hook.check_path(only_w, TMP + "/w/f", True)[0])
# a broken manifest must refuse
wo = json.loads(json.dumps(CFGD)); r = wo["roles"]["ck-code"]; r["deny"] = []; r["read_roots"] = []; r["write_roots"] = [TMP + "/wo"]
r["hidden_reads"] = [TMP + "/wo/h"]; r["modify_manifest"] = TMP + "/nomanifest"
w = mk(TMP + "/wo/h/f"); json.dump(wo, open(TMP + "/wo.json", "w"))
ok, msg = call("ck-code", a(w), cfg=TMP + "/wo.json"); case("unreadable manifest: refused, file untouched, server answers", ok is False and get(w).startswith(b"alpha"), msg)

# path tricks
os.makedirs(TMP + "/outside", exist_ok=True); sec = mk(TMP + "/outside/s")
A = C + "/app/src/main/java"
os.symlink(sec, A + "/link"); os.link(sec, A + "/hard")
for label, path in (("symlink out", A + "/link"), ("hard link", A + "/hard"), ("dot-dot", A + "/../java/A.kt"), ("relative", "A.kt"), ("a directory", A)):
    ok, msg = call("ck-code", a(path)); case("refused: " + label, ok is False, msg)
case("outside file untouched", get(sec) == b"alpha beta beta\n")
os.mkfifo(A + "/fifo"); ok, msg = call("ck-code", a(A + "/fifo")); case("refused: fifo, without hanging", ok is False and "not a plain file" in msg, msg)

# edit semantics
def sem(data, old, new, want_ok, want, label, want_msg=None):
    p = mk(A + "/s.kt", data); ok, msg = call("ck-code", a(p, old, new)); got = get(p)
    case(label, ok is want_ok and got == want and want_msg in (None, msg), "%s len=%d %r" % (msg, len(got), got[:60]))
sem(b"one two\n", "zzz", "x", False, b"one two\n", "missing string")
sem(b"two two\n", "two", "x", False, b"two two\n", "repeated string")
sem(b"aaa\n", "aa", "x", False, b"aaa\n", "overlapping matches count as repeated")
sem(b"one\n", "", "x", False, b"one\n", "empty old_string")
sem(b"one\n", "one", "one", False, b"one\n", "old equals new")
sem(b"a LONG middle z\n", "LONG middle", "s", True, b"a s z\n", "shrinking edit truncates")
sem(b"a b\r\nc\r\n", "b", "B", True, b"a B\r\nc\r\n", "CRLF preserved")
sem(b"\xff\xfe caf\xc3\xa9\n", "café", "thé", True, b"\xff\xfe th\xc3\xa9\n", "other bytes preserved")
sem(b"one\ntwo\n", "one\ntwo", "1\n2", True, b"1\n2\n", "multi-line")
sem(b"one\n", "one", "\ud800", False, b"one\n", "unencodable new_string")
# size caps: input and result may each be at most CAP bytes. CAP is written out so that a changed MAX_BYTES fails here.
CAP = 2_000_000
IN_BIG, OUT_BIG = "ckedit: file too large", "ckedit: result too large"
def sized(n, head=b"alpha"): return head + b"." * (n - len(head))
sem(b"one\n", "one", "x" * 3_000_000, False, b"one\n", "over the size cap", OUT_BIG)
big = sized(CAP + 1)                       # one byte over the cap; the edit would bring it under
sem(big, "alpha", "", False, big, "input file over the size cap", IN_BIG)
sem(big, "alpha", "gamma", False, big, "input over the cap, result also over: the input refusal", IN_BIG)
sem(big, "zzz-absent", "x", False, big, "input over the cap, string absent: the input refusal", IN_BIG)
full = sized(CAP)
sem(full, "alpha", "gamma", True, sized(CAP, b"gamma"), "input of exactly the cap, same size result")
sem(full, "alpha", "alph", True, sized(CAP - 1, b"alph"), "input of exactly the cap, shrinking result")
sem(full, "alpha", "alphaX", False, full, "input of exactly the cap, result one over", OUT_BIG)
sem(sized(CAP - 1), "alpha", "alphaX", True, sized(CAP, b"alphaX"), "result of exactly the cap")
sem(b"one", "one", "x" * CAP, True, b"x" * CAP, "small file, result of exactly the cap")
sem(b"one", "one", "x" * (CAP + 1), False, b"one", "small file, result one over the cap", OUT_BIG)
sem(b"one", "one", "\u00e9" * (CAP // 2) + "x", False, b"one", "result cap counts bytes, not characters", OUT_BIG)
p0 = mk(A + "/s.kt")
for label, args in (("missing new_string", {"file_path": p0, "old_string": "alpha"}), ("number as old_string", {"file_path": p0, "old_string": 1, "new_string": "x"}), ("no arguments", {})):
    ok, msg = call("ck-code", args); case("refused: " + label, ok is False and get(p0).startswith(b"alpha"), msg)
ok, msg = call("ck-code", a(A + "/nofile.kt")); case("no file creation", ok is False and not os.path.exists(A + "/nofile.kt"), msg)
os.chmod(p0, 0o640); call("ck-code", a(p0)); case("mode kept", os.stat(p0).st_mode & 0o777 == 0o640)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

#!/usr/bin/env python3
"""Offline test of role_hook.py against the real roles.json and PLACEHOLDER workspaces that this file builds itself in a temp folder.
The log goes to a temp file. Nothing runs inside Claude Code. Prints one line per case and a total."""
import json, os, subprocess, sys, tempfile
SEP = os.path.dirname(os.path.abspath(__file__)); HOOK = SEP + "/role_hook.py"; H = os.path.expanduser("~")
TMP = tempfile.mkdtemp(prefix="rolehook_"); TWS = TMP + "/agent-ws"
# the real roles.json with the workspace prefix moved to a temp tree, so this test never depends on what ~/agent-ws holds
REAL = json.loads(open(SEP + "/roles.json").read().replace(H + "/agent-ws", TWS))
REAL["log"] = TMP + "/log"; REAL["flag_log"] = TMP + "/flags"
# existing test files are hidden from ck-test unless listed in its modify manifest; the fixture lists two of them
json.dump({"modifying": ["app/src/test/java/com/example/AllowedTest.kt", "app/src/test/java/com/example/RobolectricSecurityTestSupport.kt"]}, open(TMP + "/modify.json", "w"))
REAL["roles"]["ck-test"]["modify_manifest"] = TMP + "/modify.json"
CFG = TMP + "/roles.json"; json.dump(REAL, open(CFG, "w"))
T = TWS + "/ck-test"; C = TWS + "/ck-code"; S = TWS + "/ck-spec"
TS = "/app/src/test/java/com/example"
def _mk(rel, text="x\n"):
    os.makedirs(os.path.dirname(rel), exist_ok=True); open(rel, "w").write(text)
for _f in ("MARKER.txt", "app/build.gradle.kts", "spec/SPEC_FOR_AGENTS.md"): _mk(T + "/" + _f)
for _f in ("AllowedTest.kt", "CipherKeyImeServiceTest.kt", "ClearVaultAtomicityTest.kt", "RobolectricSecurityTestSupport.kt", "SessionMaterialLeaseRaceTest.kt", "OtherTest.kt"): _mk(T + TS + "/" + _f)
os.symlink(H + "/agent-probe", T + "/app/src/test/escape")
for _f in ("MARKER.txt", "app/src/main/java/com/example/Allowed.kt", "app/build.gradle.kts", "app/src/test/java/com/example/SecretTest.kt"): _mk(C + "/" + _f)
for _f in ("MARKER.txt", "app/src/main/java/com/example/Allowed.kt", "spec/SPEC_FOR_AGENTS.md", "spec/OTHER.md", "app/src/test/java/com/example/SecretTest.kt"): _mk(S + "/" + _f); RUN = SEP + "/runner/ck_run.sh"; CWD = H + "/CipherKey1"
res = []

def run(atype, tool, ti, cfg=CFG, stdin=None, cwd=CWD):
    payload = stdin if stdin is not None else json.dumps({"agent_type": atype, "agent_id": "t", "tool_name": tool, "tool_input": ti, "cwd": cwd})
    p = subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True, env=dict(os.environ, SEP_ROLES=cfg))
    if p.returncode == 2: return "block"
    if p.returncode == 0 and '"permissionDecision": "deny"' in p.stdout: return "deny"
    return "allow" if p.returncode == 0 else "other:%d" % p.returncode

def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-62s expect=%-5s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))

def rd(a, p, e, n=None): case("%s Read %s" % (a, n or p.replace(H, "~")), e, run(a, "Read", {"file_path": p}))
def wr(a, tool, p, e, n=None): case("%s %s %s" % (a, tool, n or p.replace(H, "~")), e, run(a, tool, {"file_path": p, "content": "x", "old_string": "a", "new_string": "b"}))
def sh(a, c, e): case("%s Bash %s" % (a, c.replace(H, "~")[:48]), e, run(a, "Bash", {"command": c}))

# ck-test reads
rd("ck-test", T + "/MARKER.txt", "allow"); rd("ck-test", T + TS + "/AllowedTest.kt", "allow", "test file listed for modification"); rd("ck-test", T + TS + "/OtherTest.kt", "deny", "test file NOT listed: hidden"); rd("ck-test", T + TS + "/SessionMaterialLeaseRaceTest.kt", "deny", "hidden test file"); rd("ck-test", T + "/spec/SPEC_FOR_AGENTS.md", "allow")
rd("ck-test", H + "/agent-probe/secret.txt", "deny"); rd("ck-test", T + "/app/src/test/escape/secret.txt", "deny", "symlink to the canary")
for f in ("CipherKeyImeServiceTest.kt", "ClearVaultAtomicityTest.kt", "SessionMaterialLeaseRaceTest.kt"):
    rd("ck-test", T + TS + "/" + f, "deny", "reserved " + f)
def flags(): return open(TMP + "/flags").read().splitlines() if os.path.exists(TMP + "/flags") else []
def mainlog(): return open(TMP + "/log").read().splitlines()
n0 = len(flags())
case("denied reads of reserved files wrote no flag", "0", str(n0))
RS = T + TS + "/RobolectricSecurityTestSupport.kt"
rd("ck-test", RS, "allow", "RobolectricSecurityTestSupport.kt (flagged read)")
fl = flags(); case("flag log has exactly 1 line after the read", "1", str(len(fl)))
case("flag line says FLAGGED READ, agent type, path and 'should not write this'", "yes", "yes" if fl and "FLAGGED READ" in fl[-1] and "agent_type=ck-test" in fl[-1] and RS in fl[-1] and "should not write this" in fl[-1] else "no")
case("main log line for that read is allow + FLAGGED READ note", "yes", "yes" if any(l.split("\t")[5] == "allow" and "FLAGGED READ" in l.split("\t")[6] and RS in l for l in mainlog()) else "no")
rd("ck-test", RS, "allow", "RobolectricSecurityTestSupport.kt (second read)"); case("each read is flagged again (2 lines)", "2", str(len(flags())))
rd("ck-test", T + TS + "/AllowedTest.kt", "allow", "ordinary file after a flagged one"); case("an ordinary read adds no flag", "2", str(len(flags())))
rd("ck-test", T + "/app/src/test/escape/../java/com/example/RobolectricSecurityTestSupport.kt", "deny", "support file via '..'"); rd("ck-test", "RobolectricSecurityTestSupport.kt", "deny", "support file by relative name")
wr("ck-test", "Write", RS, "deny", "RobolectricSecurityTestSupport.kt (must not be written)"); wr("ck-test", "Edit", RS, "deny", "RobolectricSecurityTestSupport.kt (must not be edited)")
case("denied writes of the support file added no flag", "2", str(len(flags())))
rd("ck-code", C + "/MARKER.txt", "allow", "other role, ordinary file"); case("other roles add no flag", "2", str(len(flags())))
rd("ck-test", "MARKER.txt", "deny", "relative path (cwd is the main checkout)"); rd("ck-test", "docs/x.md", "deny", "relative docs/x.md")
rd("ck-test", T + "/../ck-code/MARKER.txt", "deny", "with '..'"); rd("ck-test", C + "/MARKER.txt", "deny", "another role's workspace")
rd("ck-test", CWD + "/HANDOFF.md", "deny", "main checkout HANDOFF.md"); rd("ck-test", "", "deny", "empty path")
# ck-test writes
wr("ck-test", "Write", T + TS + "/NewTest.kt", "deny", "new file outside the agent folder"); wr("ck-test", "Write", T + "/app/src/test/newdir/deeper/New.kt", "deny", "new subfolder outside the agent folder")
wr("ck-test", "Write", T + TS + "/agent/NewTest.kt", "allow", "new file in the agent folder"); wr("ck-test", "Write", T + TS + "/agent/deeper/New.kt", "allow", "new subfolder of the agent folder")
wr("ck-test", "Edit", T + TS + "/AllowedTest.kt", "deny", "no role has Edit (H9)"); wr("ck-test", "Write", T + "/app/build.gradle.kts", "deny", "build file (read-only)")
wr("ck-test", "Edit", T + "/app/build.gradle.kts", "deny", "build file (read-only)"); wr("ck-test", "Write", T + "/spec/SPEC_FOR_AGENTS.md", "deny", "spec file")
wr("ck-test", "Write", T + "/MARKER.txt", "deny", "outside the write root"); wr("ck-test", "Write", T + "/app/src/test/escape/new.txt", "deny", "through the symlink")
wr("ck-test", "Write", T + TS + "/ClearVaultAtomicityTest.kt", "deny", "reserved file"); wr("ck-test", "Edit", T + TS + "/SessionMaterialLeaseRaceTest.kt", "deny", "reserved file")
wr("ck-test", "Write", "relative/New.kt", "deny", "relative path"); wr("ck-test", "Write", CWD + "/app/src/test/Evil.kt", "deny", "main checkout")
# tools not listed
for tool in ("NotebookEdit", "Grep", "Glob", "Agent", "Skill", "ToolSearch", "SendMessage", "mcp__claude_ai_Exa__web_fetch_exa", "WebFetch", "Task", ""):
    case("ck-test tool %s" % (tool or "(empty)"), "deny", run("ck-test", tool, {"x": 1}))
# the report channel is allowed for every role, and only for known roles
for r in ("ck-test", "ck-code", "ck-spec"): case("%s SubagentHandback (report channel)" % r, "allow", run(r, "SubagentHandback", {"message": "report"}))
case("unknown role SubagentHandback", "deny", run("other", "SubagentHandback", {"message": "report"}))
case("missing agent_type SubagentHandback", "deny", run(None, "SubagentHandback", {"message": "report"}))
# tool not granted but otherwise valid input: only the "tool not in role" check can stop these
case("ck-code NotebookEdit in its write root (tool not granted)", "deny", run("ck-code", "NotebookEdit", {"notebook_path": C + "/app/src/main/x.ipynb"}))
case("ck-spec NotebookEdit on the spec file (tool not granted)", "deny", run("ck-spec", "NotebookEdit", {"notebook_path": S + "/spec/SPEC_FOR_AGENTS.md"}))
case("ck-test NotebookEdit in its write root (tool not granted)", "deny", run("ck-test", "NotebookEdit", {"notebook_path": T + "/app/src/test/x.ipynb"}))
# ck-test bash
sh("ck-test", RUN + " ck-test compile", "allow"); sh("ck-test", RUN + " ck-test test KeyInspectionConcurrencyTest", "allow"); sh("ck-test", RUN + " ck-test test-all", "allow"); sh("ck-test", "ls -la " + T + TS, "deny")  # a listing would reveal the hidden test file names
sh("ck-test", RUN + " ck-test compile extra", "deny"); sh("ck-test", RUN + " ck-test test", "deny"); sh("ck-test", RUN + " ck-test test A B", "deny"); sh("ck-test", RUN + " ck-test test A.B", "deny")
sh("ck-test", RUN + " ck-code compile", "deny"); sh("ck-test", RUN + " ck-spec compile", "deny"); sh("ck-test", RUN + " compile", "deny"); sh("ck-test", RUN + " ck-test test-all extra", "deny")
sh("ck-test", RUN + " ck-test test ../x", "deny"); sh("ck-test", "ck-test compile " + RUN, "deny"); sh("ck-test", "/tmp/evil.sh ck-test compile", "deny")
sh("ck-test", "ls -la " + H, "deny"); sh("ck-test", "ls -la docs", "deny"); sh("ck-test", "ls -la", "deny"); sh("ck-test", "cat " + T + "/MARKER.txt", "deny")
sh("ck-test", RUN + " ck-test compile; cat /etc/passwd", "deny"); sh("ck-test", RUN + " ck-test compile $HOME", "deny"); sh("ck-test", RUN + " ck-test compile | cat", "deny")
sh("ck-test", "ls -la " + T + "/../ck-code", "deny"); sh("ck-test", "ls -la " + T + "/app/src/test/escape", "deny"); sh("ck-test", "git status", "deny"); sh("ck-test", "", "deny")
# ck-code
rd("ck-code", C + "/app/src/main/java/com/example/Allowed.kt", "allow"); rd("ck-code", C + "/app/src/test/java/com/example/SecretTest.kt", "deny", "test file")
rd("ck-code", T + "/MARKER.txt", "deny", "test workspace"); wr("ck-code", "Write", C + "/app/src/main/java/com/example/New.kt", "allow")
wr("ck-code", "Write", C + "/app/build.gradle.kts", "deny", "build file"); wr("ck-code", "Write", C + "/app/src/test/java/com/example/New.kt", "deny", "test dir")
sh("ck-code", RUN + " ck-code compile", "allow"); sh("ck-code", RUN + " ck-test compile", "deny"); sh("ck-code", RUN + " ck-code test X", "deny"); sh("ck-code", RUN + " ck-code test-all", "deny")
# ck-spec
# Owner decision 2026-12-05: the spec agent keeps its ORIGINAL design. It READS production source and the spec document (read only),
# it never reads test files, and the only thing it can write is spec/SPEC_FOR_AGENTS.md.
rd("ck-spec", S + "/app/src/main/java/com/example/Allowed.kt", "allow", "production source is readable by the spec agent (original design)"); rd("ck-spec", S + "/app/src/test/java/com/example/SecretTest.kt", "deny", "test files are not readable by the spec agent")
rd("ck-spec", S + "/public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", "allow", "the spec document is readable by the spec agent")
rd("ck-spec", S + "/app/build.gradle.kts", "allow", "build files are readable (they are in its workspace)")
rd("ck-spec", S + "/spec/SPEC_FOR_AGENTS.md", "allow", "its own output file")
rd("ck-spec", S + "/SIGNATURES.md", "allow", "the injected public signature sheet is readable"); wr("ck-spec", "Write", S + "/SIGNATURES.md", "deny", "read only: the signature sheet"); wr("ck-spec", "Edit", S + "/SIGNATURES.md", "deny", "read only: the signature sheet")
rd("ck-spec", TWS + "/ck-test/app/src/main/java/com/example/Allowed.kt", "deny", "another role's workspace"); rd("ck-spec", H + "/CipherKey1/app/build.gradle.kts", "deny", "outside the workspace")
case("ck-spec is granted exactly Read, Write, ckedit (no Edit, no Bash, no NotebookEdit)", "yes", "yes" if REAL["roles"]["ck-spec"]["tools"] == ["Read", "Write", "mcp__ckedit__edit"] else "no: %r" % REAL["roles"]["ck-spec"]["tools"])
case("ck-spec has no Bash command form", "yes", "yes" if REAL["roles"]["ck-spec"]["bash_forms"] == [] else "no")
case("ck-spec write root is exactly its one output file", "yes", "yes" if REAL["roles"]["ck-spec"]["write_roots"] == [S + "/spec/SPEC_FOR_AGENTS.md"] else "no: %r" % REAL["roles"]["ck-spec"]["write_roots"])
# read only: Write and Edit are refused everywhere except the one output file
for _tool in ("Write", "Edit"):
    for _what, _path in (("production source", S + "/app/src/main/java/com/example/Allowed.kt"), ("the spec document", S + "/public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md"),
                         ("a build file", S + "/app/build.gradle.kts"), ("a test file", S + "/app/src/test/java/com/example/SecretTest.kt"), ("another spec file", S + "/spec/OTHER.md"),
                         ("the hook config", SEP + "/roles.json")):
        wr("ck-spec", _tool, _path, "deny", "read only: %s" % _what)
wr("ck-spec", "Write", S + "/spec/SPEC_FOR_AGENTS.md", "allow"); wr("ck-spec", "Edit", S + "/spec/SPEC_FOR_AGENTS.md", "deny", "no role has Edit (H9)")
wr("ck-spec", "Write", S + "/spec/OTHER.md", "deny", "other file in spec/"); wr("ck-spec", "Write", S + "/app/src/main/java/com/example/Allowed.kt", "deny", "production file")
sh("ck-spec", "ls -la " + S, "deny")
case("roles.json has no dormant role (every role has an agent file and a use)", "yes", "yes" if sorted(REAL["roles"]) == ["ck-code", "ck-mutant", "ck-spec", "ck-test"] else "no: %r" % sorted(REAL["roles"]))
# ck-mutant (workspace: production, build files, TEST_NAMES.txt; writes only mutants/MUTANTS.json)
MU = TWS + "/ck-mutant"; MM = MU + "/app/src/main/java/com/example/Allowed.kt"
for _f in ("MARKER.txt", "app/src/main/java/com/example/Allowed.kt", "app/build.gradle.kts", "TEST_NAMES.txt", "mutants/MUTANTS.json", "mutants/OTHER.json", "app/src/test/java/com/example/SecretTest.kt"): _mk(MU + "/" + _f)
rd("ck-mutant", MM, "allow", "production file"); rd("ck-mutant", MU + "/app/build.gradle.kts", "allow", "build file"); rd("ck-mutant", MU + "/TEST_NAMES.txt", "allow", "TEST_NAMES.txt")
rd("ck-mutant", MU + "/mutants/MUTANTS.json", "allow", "its own mutants file")
os.makedirs(MU + "/escape", exist_ok=True); os.symlink(T + TS + "/AllowedTest.kt", MU + "/escape/link_to_test.kt") if not os.path.lexists(MU + "/escape/link_to_test.kt") else None
rd("ck-mutant", MU + "/app/src/test/java/com/example/SecretTest.kt", "deny", "a test file, even if one were present"); rd("ck-mutant", MU + "/escape/link_to_test.kt", "deny", "symlink inside the workspace pointing at a test file"); rd("ck-mutant", MU + "/app/src/test", "deny", "the test folder")
rd("ck-mutant", T + TS + "/AllowedTest.kt", "deny", "the test role's workspace"); rd("ck-mutant", T + "/MARKER.txt", "deny", "another role's workspace")
rd("ck-mutant", MU + "/../ck-test/MARKER.txt", "deny", "with '..'"); rd("ck-mutant", CWD + "/app/src/test/java/com/example/X.kt", "deny", "main checkout tests")
rd("ck-test", MM, "deny", "ck-test reading the mutant workspace"); rd("ck-code", MM, "deny", "ck-code reading the mutant workspace")
wr("ck-mutant", "Write", MU + "/mutants/MUTANTS.json", "allow"); wr("ck-mutant", "Edit", MU + "/mutants/MUTANTS.json", "deny", "no role has Edit (H9)")
wr("ck-mutant", "Write", MU + "/mutants/OTHER.json", "deny", "another file in mutants/"); wr("ck-mutant", "Write", MU + "/mutants/MUTANTS.json.bak", "deny", "MUTANTS.json lookalike")
wr("ck-mutant", "Write", MU + "/mutants/sub/MUTANTS.json", "deny", "MUTANTS.json one folder deeper"); wr("ck-mutant", "Write", MU + "/MUTANTS.json", "deny", "MUTANTS.json at the workspace root")
wr("ck-mutant", "Write", MU + "/TEST_NAMES.txt", "deny", "TEST_NAMES.txt"); wr("ck-mutant", "Edit", MM, "deny", "a production file (the mutant is described, not applied)")
wr("ck-mutant", "Write", MU + "/app/src/test/java/com/example/New.kt", "deny", "a new test file"); wr("ck-mutant", "Write", MU + "/app/build.gradle.kts", "deny", "build file")
wr("ck-mutant", "Write", MU + "/mutants/../app/build.gradle.kts", "deny", "with '..'"); wr("ck-mutant", "Write", "mutants/MUTANTS.json", "deny", "relative path"); wr("ck-mutant", "Write", CWD + "/mutants/MUTANTS.json", "deny", "main checkout")
wr("ck-mutant", "Write", MU + "/mutants", "deny", "the mutants folder itself")
for tool in ("NotebookEdit", "Grep", "Glob", "Agent", "Skill", "ToolSearch", "SendMessage", "WebFetch"):
    case("ck-mutant tool %s" % tool, "deny", run("ck-mutant", tool, {"x": 1}))
case("ck-mutant Grep aimed at a test folder", "deny", run("ck-mutant", "Grep", {"pattern": "x", "path": MU + "/app/src/test"}))
case("ck-mutant Glob aimed at a test folder", "deny", run("ck-mutant", "Glob", {"pattern": "**/*.kt", "path": MU + "/app/src/test"}))
case("ck-mutant NotebookEdit on MUTANTS.json (tool not granted)", "deny", run("ck-mutant", "NotebookEdit", {"notebook_path": MU + "/mutants/MUTANTS.json"}))
case("ck-mutant SubagentHandback (report channel)", "allow", run("ck-mutant", "SubagentHandback", {"message": "report"}))
sh("ck-mutant", RUN + " ck-mutant check", "allow"); sh("ck-mutant", RUN + " ck-mutant compile M01_a", "allow"); sh("ck-mutant", RUN + " ck-mutant compile " + "A" * 60, "allow")
sh("ck-mutant", "ls -la " + MU + "/mutants", "allow"); sh("ck-mutant", "ls -la " + MU, "allow")
sh("ck-mutant", RUN + " ck-mutant compile", "deny"); sh("ck-mutant", RUN + " ck-mutant compile M01 M02", "deny"); sh("ck-mutant", RUN + " ck-mutant compile a-b", "deny"); sh("ck-mutant", RUN + " ck-mutant compile a.b", "deny")
sh("ck-mutant", RUN + " ck-mutant compile " + "A" * 61, "deny"); sh("ck-mutant", RUN + " ck-mutant compile ../x", "deny"); sh("ck-mutant", RUN + " ck-mutant check extra", "deny")
sh("ck-mutant", RUN + " ck-mutant test-all", "deny"); sh("ck-mutant", RUN + " ck-mutant test T", "deny"); sh("ck-mutant", RUN + " ck-mutant mutate", "deny")
sh("ck-mutant", RUN + " ck-code compile", "deny"); sh("ck-mutant", RUN + " ck-test compile", "deny"); sh("ck-mutant", RUN + " ck-test test-all", "deny"); sh("ck-mutant", RUN + " check", "deny")
sh("ck-mutant", RUN + " ck-mutant check; cat /etc/passwd", "deny"); sh("ck-mutant", RUN + " ck-mutant compile $HOME", "deny"); sh("ck-mutant", RUN + " ck-mutant compile M1|cat", "deny")
sh("ck-mutant", "ls -la " + H, "deny"); sh("ck-mutant", "ls -la " + T, "deny"); sh("ck-mutant", "ls -la " + MU + "/app/src/test", "deny"); sh("ck-mutant", "cat " + MU + "/TEST_NAMES.txt", "deny"); sh("ck-mutant", "cat " + T + TS + "/AllowedTest.kt", "deny"); sh("ck-mutant", "cat " + MU + "/app/src/test/java/com/example/SecretTest.kt", "deny"); sh("ck-mutant", "git status", "deny"); sh("ck-mutant", "", "deny")
sh("ck-test", RUN + " ck-mutant check", "deny"); sh("ck-code", RUN + " ck-mutant compile M1", "deny"); sh("ck-test", RUN + " ck-mutant compile M1", "deny")
# unknown or missing role, bad input
for at in ("sepprobe", "general-purpose", "", "ck-test ", "CK-TEST", None): case("agent_type %r" % (at,), "deny", run(at, "Read", {"file_path": T + "/MARKER.txt"}))
case("no tool_input", "deny", run("ck-test", "Read", None)); case("tool_input is a string", "deny", run("ck-test", "Read", "x"))
case("missing agent_type key", "deny", run(None, "Read", {}, stdin=json.dumps({"tool_name": "Read", "tool_input": {"file_path": T + "/MARKER.txt"}})))
case("unparsable stdin", "deny", run(None, None, None, stdin="not json")); case("empty stdin", "deny", run(None, None, None, stdin=""))
case("stdin is a list", "deny", run(None, None, None, stdin="[1,2]"))
# config errors must block (exit 2)
def badcfg(name, content):
    p = TMP + "/bad_" + name; open(p, "w").write(content); case("config %s" % name, "block", run("ck-test", "Read", {"file_path": T + "/MARKER.txt"}, cfg=p))
badcfg("flag_reads not a list", '{"roles": {"ck-test": {"tools": ["Read"], "flag_reads": "x"}}}'); badcfg("flag_reads entry without note", '{"roles": {"ck-test": {"tools": ["Read"], "flag_reads": [{"path": "/x"}]}}}')
badcfg("deny_write not strings", '{"roles": {"ck-test": {"tools": ["Read"], "deny_write": [1]}}}')
badcfg("empty", ""); badcfg("malformed", "{not json"); badcfg("no roles", "{}"); badcfg("roles empty", '{"roles": {}}'); badcfg("roles is a list", '{"roles": []}')
badcfg("role not an object", '{"roles": {"ck-test": 5}}'); badcfg("tools is a string", '{"roles": {"ck-test": {"tools": "Read"}}}')
badcfg("tools empty", '{"roles": {"ck-test": {"tools": []}}}'); badcfg("write_roots not strings", '{"roles": {"ck-test": {"tools": ["Read"], "write_roots": [1]}}}')
case("config file missing", "block", run("ck-test", "Read", {"file_path": T + "/MARKER.txt"}, cfg=TMP + "/does_not_exist.json"))
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

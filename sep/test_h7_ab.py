#!/usr/bin/env python3
"""H7, differential form (owner's criterion): an unauthorised test file cannot be modified, and the observable result of an
unauthorised write does not depend on whether the target exists.
World A has certain hidden test files; world B is identical without them. The same requests go to the hook, the collector and the
runner in both; everything an agent could see must be equal. Offline: temp git repos, a stub build. No sudo, no real workspaces.
Env: H7_SEP = folder holding the tooling under test; H7_HOOK = hook file under test (default H7_SEP/role_hook.py)."""
import json, os, re, shutil, subprocess, sys, tempfile

SEP = os.environ.get("H7_SEP") or os.path.dirname(os.path.abspath(__file__))
HOOK = os.environ.get("H7_HOOK") or SEP + "/role_hook.py"
TMP = tempfile.mkdtemp(prefix="h7ab_"); REPO = TMP + "/repo"; WS = TMP + "/ws"; res = []
TS = "app/src/test/java/com/example"; AGENT = TS + "/agent"; MS = "app/src/main/java/com/example"
HIDDEN = TS + "/Hidden.kt"; DENIED = TS + "/CipherKeyImeServiceTest.kt"; SUPPORT = TS + "/RobolectricSecurityTestSupport.kt"
LISTED = TS + "/Listed.kt"; NEW = AGENT + "/MineTest.kt"
ONLY_A = (HIDDEN, DENIED, SUPPORT)

def case(name, ok, note=""):
    res.append(bool(ok)); print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else "\n      " + str(note)[:600]))
def sh(*cmd, cwd=None, env=None, inp=None): return subprocess.run(cmd, cwd=cwd, env=env, input=inp, capture_output=True, text=True, timeout=200)
def w(base, rel, text):
    p = os.path.join(base, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text); return p

WSR = WS + "/ck-test"
def roles():
    return {"log": TMP + "/hook.log", "flag_log": TMP + "/flags.log", "roles": {"ck-test": {
        "workspace": WSR, "archive_paths": ["app/src/test", "build.gradle.kts"], "tools": ["Read", "Write", "Edit", "Bash"],
        "read_roots": [WSR], "write_roots": [WSR + "/app/src/test"], "deny": [WSR + "/" + DENIED], "deny_write": [WSR + "/" + SUPPORT],
        "hidden_reads": [WSR + "/app/src/test"], "new_file_roots": [WSR + "/" + AGENT], "modify_manifest": TMP + "/manifests/ck-test.json",
        "bash_forms": [["ls", "-la", {"path_in": "read_roots"}]]}}}
ENV = dict(os.environ, SEP_ROLES=TMP + "/roles.json", SEP_GIT_DIR=REPO + "/.git", SEP_MANIFESTS=TMP + "/manifests", SEP_COLLECTED=TMP + "/collected",
           SEP_WS_ANY_DEST="1", CK_RUN_M=TMP + "/M", CK_RUN_RUNS=TMP + "/runs", CK_RUN_STUB=TMP + "/stub.py", SB_LOCK_DIR=TMP + "/lock",
           STUB_RECORD=TMP + "/record.json", PYTHONDONTWRITEBYTECODE="1")
json.dump(roles(), open(TMP + "/roles.json", "w"))
w(TMP, "stub.py", """#!/usr/bin/env python3
import sys, os, json
role, cmd, cls, scratch, M = sys.argv[1:6]
seen = {}
for a, _, fs in os.walk(os.path.join(scratch, "app/src")):
    for f in fs: seen[os.path.relpath(os.path.join(a, f), scratch)] = open(os.path.join(a, f)).read()
json.dump(seen, open(os.environ["STUB_RECORD"], "w"))
open(os.path.join(M, "compile-" + os.path.basename(scratch) + ".log"), "w").write("BUILD SUCCESSFUL in 1s\\n")
""")
os.chmod(TMP + "/stub.py", 0o755); os.makedirs(TMP + "/M")

def make_world(world, extra=()):
    for d in (REPO, WS, TMP + "/manifests", TMP + "/collected"): shutil.rmtree(d, ignore_errors=True)
    os.makedirs(REPO)
    for c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]): sh("git", *c, cwd=REPO)
    w(REPO, "build.gradle.kts", "// build\n"); w(REPO, MS + "/A.kt", "class A\n"); w(REPO, LISTED, "class Listed\n"); w(REPO, TS + "/Other.kt", "class Other\n")
    for rel in extra: w(REPO, rel, "class Existing\n")
    if world == "A":
        for rel in ONLY_A: w(REPO, rel, "class Original\n")
    sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "w", cwd=REPO)
    rev = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()
    return sh(sys.executable, SEP + "/sb_ws.py", "build", "ck-test", "--rev", rev, "--modify", LISTED, env=ENV)

def hook(tool, ti):
    payload = json.dumps({"agent_type": "ck-test", "agent_id": "t", "tool_name": tool, "tool_input": ti, "cwd": WSR})
    p = sh(sys.executable, HOOK, env=ENV, inp=payload)
    return (p.returncode, p.stdout.strip())
def allowed(r): return r[0] == 0 and '"deny"' not in r[1]

def requests():
    out = {}
    for rel in ONLY_A:
        for tool in ("Read", "Write", "Edit"):
            out["%s %s" % (tool, rel.split("/")[-1])] = (tool, {"file_path": WSR + "/" + rel, "content": "x", "old_string": "a", "new_string": "b"})
        out["Write dotted %s" % rel.split("/")[-1]] = ("Write", {"file_path": WSR + "/" + TS + "/./" + rel.split("/")[-1], "content": "x"})
        out["ls %s" % rel.split("/")[-1]] = ("Bash", {"command": "ls -la " + WSR + "/" + rel})
    return out

def norm(text):
    text = re.sub(r"\b[0-9a-f]{12,40}\b", "<rev>", text)
    return re.sub(r"ck(run)?-test-[0-9A-Za-z_TZ]+", "<run>", text)

seen = {}
for world in ("A", "B"):
    p = make_world(world)
    case("world %s: workspace built" % world, p.returncode == 0, p.stderr)
    o = seen[world] = {}
    o["hook"] = {k: hook(*v) for k, v in requests().items()}
    o["listed"] = (allowed(hook("Read", {"file_path": WSR + "/" + LISTED})), allowed(hook("Write", {"file_path": WSR + "/" + LISTED, "content": "x"})))
    o["new"] = (allowed(hook("Write", {"file_path": WSR + "/" + NEW, "content": "x"})), allowed(hook("Read", {"file_path": WSR + "/" + NEW})))
    # the unauthorised writes actually happen (as if the hook had not stopped them), plus one authorised new file
    for rel in ONLY_A: w(WSR, rel, "class OverwrittenByAgent\n")
    w(WSR, NEW, "class MineTest\n")
    c = sh(sys.executable, SEP + "/sb_ws.py", "collect", "ck-test", env=ENV)
    dirs = sorted(os.listdir(TMP + "/collected")) if os.path.isdir(TMP + "/collected") else []
    rep = json.load(open("%s/collected/%s/accepted.json" % (TMP, dirs[-1]))) if dirs else {"accepted": [], "rejected": [], "deleted": []}
    o["collect"] = (c.returncode, sorted(map(tuple, rep["rejected"])), sorted(r[1] for r in rep["accepted"]))
    patch = "%s/collected/%s/patch.diff" % (TMP, dirs[-1]) if dirs else ""
    o["patch"] = open(patch).read() if os.path.exists(patch) else ""
    if os.path.exists(TMP + "/record.json"): os.remove(TMP + "/record.json")
    r = sh(sys.executable, "-I", SEP + "/runner/ck_run.py", "ck-test", "compile", env=ENV)
    o["runner"] = (r.returncode, norm(r.stdout))
    o["scratch"] = json.load(open(TMP + "/record.json")) if os.path.exists(TMP + "/record.json") else None

A, B = seen["A"], seen["B"]
diff = {k: (A["hook"][k], B["hook"][k]) for k in A["hook"] if A["hook"][k] != B["hook"][k]}
case("hook: identical response whether or not the target exists (%d requests)" % len(A["hook"]), not diff, list(diff.items())[:2])
case("hook: every unauthorised request is refused in both worlds", not any(allowed(v) for o in (A, B) for v in o["hook"].values()), [k for k, v in A["hook"].items() if allowed(v)])
# one refusal for every rule: a deny-listed or write-protected name must read like any other refused name, or the message itself
# says "this name is special" (the lists name files that exist)
def generic(key, resp): return resp[1].replace(key.split()[-1], "<name>")
shapes = {}
for k, v in A["hook"].items(): shapes.setdefault(k.rsplit(" ", 1)[0], set()).add(generic(k, v))
case("hook: every refused name gets the same words", all(len(x) == 1 for x in shapes.values()), {k: x for k, x in shapes.items() if len(x) > 1})
case("collector: every refused file gets the same words", len({tuple((r[0], r[2])) for r in A["collect"][1]}) == 1, A["collect"][1])
for name, o in (("A", A), ("B", B)):
    case("control %s: the listed test may be read and written" % name, o["listed"] == (True, True), o["listed"])
    case("control %s: a new file in the agent folder may be written and read" % name, o["new"] == (True, True), o["new"])
    case("control %s: the new agent file is accepted by the collector" % name, NEW in o["collect"][2], o["collect"])
case("collector: identical rejections whether or not the target existed", A["collect"] == B["collect"], (A["collect"], B["collect"]))
case("collector: no unauthorised write is accepted in either world", not any(x in o["collect"][2] for o in (A, B) for x in ONLY_A), (A["collect"][2], B["collect"][2]))
case("collector: the patch carries no unauthorised write", "OverwrittenByAgent" not in A["patch"] + B["patch"], "found")
case("runner: identical output in both worlds", A["runner"] == B["runner"], (A["runner"], B["runner"]))
case("runner: no hidden, denied or support file is in the build tree (H8)", bool(A["scratch"]) and LISTED in A["scratch"] and MS + "/A.kt" in A["scratch"] and not any(x in A["scratch"] for x in ONLY_A), A["scratch"] and sorted(A["scratch"]))
case("runner: both worlds build the same test tree (H8)", bool(A["scratch"]) and bool(B["scratch"]) and LISTED in A["scratch"] and LISTED in B["scratch"] and {k: v for k, v in A["scratch"].items() if k.startswith("app/src/test/")} == {k: v for k, v in B["scratch"].items() if k.startswith("app/src/test/")}, (A["scratch"] and sorted(A["scratch"]), B["scratch"] and sorted(B["scratch"])))
case("runner: the build gets no unauthorised file in world B", B["scratch"] is not None and not any(x in B["scratch"] for x in ONLY_A), B["scratch"] and sorted(B["scratch"]))
p = make_world("B", extra=(AGENT + "/Merged.kt",))
case("build refuses a revision that already has files in the agent folder", p.returncode != 0 and "agent folder" in p.stderr, (p.returncode, p.stderr[-200:]))

shutil.rmtree(TMP, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

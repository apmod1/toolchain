#!/usr/bin/env python3
"""Offline test of sb_ws.py on a throw-away git repository and temp directories. Nothing touches ~/agent-ws, the manifests
directory, or the CipherKey repository. Prints one line per case and a total."""
import json, os, subprocess, sys, tempfile, shutil, glob

SEP = os.path.dirname(os.path.abspath(__file__)); TOOL = SEP + "/sb_ws.py"
TMP = tempfile.mkdtemp(prefix="sbws_test_"); REPO = TMP + "/repo"; WS = TMP + "/ws"; res = []

def sh(*cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)

def wfile(base, rel, text="x\n", mode="w"):
    p = os.path.join(base, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, mode).write(text); return p

# ---- fixture repository
os.makedirs(REPO); sh("git", "init", "-q", cwd=REPO); sh("git", "config", "user.email", "t@t", cwd=REPO); sh("git", "config", "user.name", "t", cwd=REPO)
TS = "app/src/test/java/com/example"
for rel in ("build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradle/wrapper/w.properties", "gradlew", "app/build.gradle.kts",
            "app/src/main/java/com/example/A.kt", TS + "/T.kt", TS + "/CipherKeyImeServiceTest.kt", TS + "/RobolectricSecurityTestSupport.kt",
            "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", "docs/History.md", "README.md", "HANDOFF.md"):
    wfile(REPO, rel, "// %s\nline2\n" % rel)
sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "base", cwd=REPO)
REV = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()

def roles(ws):
    def r(name, wr, deny, dw, ap):
        return {"workspace": ws + "/" + name, "archive_paths": ap, "tools": ["Read"], "read_roots": [ws + "/" + name],
                "write_roots": [ws + "/" + name + "/" + x for x in wr], "deny": [ws + "/" + name + "/" + x for x in deny],
                "deny_write": [ws + "/" + name + "/" + x for x in dw], "bash_forms": []}
    B = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradle", "gradlew", "app/build.gradle.kts"]
    return {"roles": {"ck-test": r("ck-test", ["app/src/test"], [TS + "/CipherKeyImeServiceTest.kt"], [TS + "/RobolectricSecurityTestSupport.kt"], ["app/src/test"] + B),
                      "ck-code": r("ck-code", ["app/src/main"], ["app/src/test"], [], ["app/src/main"] + B),
                      "ck-spec": r("ck-spec", ["spec/SPEC_FOR_AGENTS.md"], ["app/src/test"], [], ["app/src/main", "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md"] + B)}}

CFG = TMP + "/roles.json"; json.dump(roles(WS), open(CFG, "w"))
ENV = dict(os.environ, SEP_ROLES=CFG, SEP_GIT_DIR=REPO + "/.git", SEP_MANIFESTS=TMP + "/manifests", SEP_COLLECTED=TMP + "/collected", SEP_WS_ANY_DEST="1", PYTHONDONTWRITEBYTECODE="1")

def tool(*args): return sh(sys.executable, TOOL, *args, env=ENV)

def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-74s expect=%s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))

def files(d): return sorted(os.path.relpath(os.path.join(a, f), d) for a, _, fs in os.walk(d) for f in fs)
def has(d, rel): return os.path.exists(os.path.join(d, rel))
def last_report(role):
    ds = sorted(glob.glob(TMP + "/collected/%s-*" % role)); return json.load(open(ds[-1] + "/accepted.json")), ds[-1]

# ---- build
for role in ("ck-test", "ck-code", "ck-spec"):
    p = tool("build", role, "--rev", REV); case("build %s succeeds" % role, "0", str(p.returncode))
T, C, S = WS + "/ck-test", WS + "/ck-code", WS + "/ck-spec"
case("test ws has the test sources", "yes", "yes" if has(T, TS + "/T.kt") and has(T, "app/build.gradle.kts") else "no")
case("test ws has NO production, docs, README, HANDOFF, spec, .git", "none", "none" if not any(has(T, x) for x in ("app/src/main", "docs", "README.md", "HANDOFF.md", ".git", "public")) else "LEAK")
case("code ws has production and build files", "yes", "yes" if has(C, "app/src/main/java/com/example/A.kt") and has(C, "gradlew") else "no")
case("code ws has NO tests, docs, README, spec, .git", "none", "none" if not any(has(C, x) for x in ("app/src/test", "docs", "README.md", "public", ".git")) else "LEAK")
case("spec ws has production and the tracked spec", "yes", "yes" if has(S, "app/src/main") and has(S, "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md") else "no")
case("spec ws has NO tests, docs, README, HANDOFF, .git", "none", "none" if not any(has(S, x) for x in ("app/src/test", "docs", "README.md", "HANDOFF.md", ".git")) else "LEAK")
m = json.load(open(TMP + "/manifests/ck-test.json"))
case("manifest records the full revision and every file", "yes", "yes" if m["rev"] == REV and len(m["files"]) == len(files(T)) else "no")
case("manifest lies outside every workspace", "yes", "yes" if not os.path.realpath(TMP + "/manifests").startswith(WS) else "no")
case("manifest hash of a file is its sha256", "yes", "yes" if m["files"][TS + "/T.kt"] == __import__("hashlib").sha256(open(T + "/" + TS + "/T.kt", "rb").read()).hexdigest() else "no")
p = tool("build", "ck-test", "--rev", REV); case("rebuild into a non-empty dest is refused", "2", str(p.returncode))
wfile(T, "junk.txt"); p = tool("build", "ck-test", "--rev", REV, "--force"); case("--force refuses to delete an unknown file", "2", str(p.returncode))
case("the unknown file is kept after the refusal", "kept", "kept" if has(T, "junk.txt") else "LOST")
p = tool("build", "ck-test", "--rev", REV, "--force", "--discard-uncollected"); case("--force --discard-uncollected empties and rebuilds", "0", str(p.returncode))
case("after --discard-uncollected the junk file is gone", "gone", "gone" if not has(T, "junk.txt") else "STILL THERE")
env2 = dict(ENV); env2.pop("SEP_WS_ANY_DEST")
p = sh(sys.executable, TOOL, "build", "ck-test", "--rev", REV, "--dest", TMP + "/elsewhere", env=env2); case("dest outside ~/agent-ws is refused", "2", str(p.returncode))
p = sh(sys.executable, TOOL, "build", "ck-test", "--rev", REV, "--dest", "/home/vboxuser/CipherKey1/x", env=env2); case("dest inside the main checkout is refused", "2", str(p.returncode))
p = tool("build", "ck-test", "--rev", "no-such-rev"); case("unknown revision is refused", "2", str(p.returncode))
p = tool("build", "nope", "--rev", REV); case("unknown role is refused", "2", str(p.returncode))
# symlink in the repository
os.symlink("/etc/passwd", REPO + "/" + TS + "/evil_link"); sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "link", cwd=REPO)
REV2 = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()
p = tool("build", "ck-test", "--rev", REV2, "--force"); case("a symlink in the archive makes the build fail", "2", str(p.returncode))
p = tool("build", "ck-test", "--rev", REV, "--force"); case("rebuild at the clean revision", "0", str(p.returncode))
# injected file
inj = wfile(TMP, "gen/SIGNATURES.md", "# signatures\n"); p = tool("build", "ck-test", "--rev", REV, "--force", "--inject", inj + "=SIGNATURES.md")
case("--inject copies the file and records it", "yes", "yes" if p.returncode == 0 and has(T, "SIGNATURES.md") and "SIGNATURES.md" in json.load(open(TMP + "/manifests/ck-test.json"))["injected"] else "no")
p = tool("build", "ck-test", "--rev", REV, "--force", "--inject", inj + "=../x"); case("--inject with '..' is refused", "2", str(p.returncode))
p = tool("build", "ck-test", "--rev", REV, "--force", "--inject", inj + "=SIGNATURES.md")

# ---- collect, test role
p = tool("collect", "ck-test"); case("no changes: exit 0, nothing accepted", "0", str(p.returncode)); rep, d = last_report("ck-test")
case("no changes: empty patch", "0", str(len(open(d + "/patch.diff").read())))
open(T + "/" + TS + "/T.kt", "a").write("// added by the test agent\n")
wfile(T, "app/src/test/newdir/Deep/New.kt", "class New\n")
p = tool("collect", "ck-test", "--check-against", REPO); rep, d = last_report("ck-test")
case("allowed edit and allowed new file are accepted", "2", str(len(rep["accepted"]))); case("... and nothing is rejected (exit 0)", "0", str(p.returncode))
case("the patch passes git apply --check on the base worktree", "yes", "yes" if "git apply --check" in p.stdout and "OK" in p.stdout else "no")
shutil.rmtree(TMP + "/applied", ignore_errors=True); sh("git", "clone", "-q", REPO, TMP + "/applied"); sh("git", "checkout", "-q", REV, cwd=TMP + "/applied")
q = sh("git", "apply", d + "/patch.diff", cwd=TMP + "/applied")
case("the patch really applies and gives the agent's files", "yes", "yes" if q.returncode == 0 and open(TMP + "/applied/app/src/test/newdir/Deep/New.kt").read() == "class New\n" and open(TMP + "/applied/" + TS + "/T.kt").read().endswith("// added by the test agent\n") else "no")
open(T + "/app/build.gradle.kts", "a").write("// tampered\n"); wfile(T, "app/src/main/Evil.kt"); wfile(T, "docs/x.md")
open(T + "/" + TS + "/CipherKeyImeServiceTest.kt", "a").write("//x\n"); open(T + "/" + TS + "/RobolectricSecurityTestSupport.kt", "a").write("//x\n")
open(T + "/SIGNATURES.md", "a").write("tamper\n"); wfile(T, "app/src/test/bin.dat", "a\0b", "w"); wfile(T, "app/src/test/big.txt", "x" * (1024 * 1024 + 1))
open(T + "/app/src/test/bad.txt", "wb").write(b"\xff\xfe\xfa"); os.symlink("/etc/passwd", T + "/app/src/test/lnk")
os.remove(T + "/" + TS + "/T.kt") if False else None
p = tool("collect", "ck-test"); rep, d = last_report("ck-test"); rej = {x[1]: x[2] for x in rep["rejected"]}
case("exit 1 when anything is rejected", "1", str(p.returncode))
for rel, why in (("app/build.gradle.kts", "outside"), ("app/src/main/Evil.kt", "outside"), ("docs/x.md", "outside"), (TS + "/CipherKeyImeServiceTest.kt", "denied"),
                 (TS + "/RobolectricSecurityTestSupport.kt", "denied"), ("SIGNATURES.md", "outside"), ("app/src/test/bin.dat", "binary"), ("app/src/test/big.txt", "1 MiB"),
                 ("app/src/test/bad.txt", "UTF-8"), ("app/src/test/lnk", "symlink")):
    case("rejected: %s (%s)" % (rel, why), "yes", "yes" if rel in rej and why in rej[rel] else "no (%s)" % rej.get(rel))
patch = open(d + "/patch.diff").read()
case("none of the rejected files is in the patch", "none", "none" if not any(rel in patch for rel in rej) else "LEAK")
case("accepted files are still in the patch", "yes", "yes" if "New.kt" in patch and "T.kt" in patch else "no")
os.remove(T + "/" + TS + "/T.kt"); p = tool("collect", "ck-test"); rep, d = last_report("ck-test")
case("a deletion is listed", "yes", "yes" if TS + "/T.kt" in rep["deleted"] else "no"); case("a deletion is never in the patch", "yes", "yes" if "deleted file" not in open(d + "/patch.diff").read() else "no")
# check-against protected
p = tool("collect", "ck-test", "--check-against", "/home/vboxuser/CipherKey1"); case("--check-against the main checkout is refused", "2", str(p.returncode))
# ---- collect, code and spec roles
wfile(C, "app/src/main/java/com/example/B.kt", "class B\n"); wfile(C, "app/src/test/X.kt"); p = tool("collect", "ck-code"); rep, d = last_report("ck-code")
rej = {x[1] for x in rep["rejected"]}; case("code role: new main file accepted, test file rejected", "yes", "yes" if [x[1] for x in rep["accepted"]] == ["app/src/main/java/com/example/B.kt"] and "app/src/test/X.kt" in rej else "no")
wfile(S, "spec/SPEC_FOR_AGENTS.md", "# spec\n"); wfile(S, "spec/OTHER.md"); p = tool("collect", "ck-spec"); rep, d = last_report("ck-spec")
case("spec role: only the one spec file accepted", "yes", "yes" if [x[1] for x in rep["accepted"]] == ["spec/SPEC_FOR_AGENTS.md"] and "spec/OTHER.md" in {x[1] for x in rep["rejected"]} else "no")
# ---- baseline comes from git, not from the workspace
os.remove(TMP + "/manifests/ck-code.json"); p = tool("collect", "ck-code"); case("collect without a manifest is refused", "2", str(p.returncode))
print("TOTAL passed %d / %d" % (sum(res), len(res))); shutil.rmtree(TMP, ignore_errors=True); sys.exit(0 if all(res) else 1)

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

GREEK = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta", "Iota", "Kappa", "Lambda", "Mu", "Nu", "Xi", "Omicron", "Pi", "Rho", "Sigma", "Tau", "Upsilon"]
BASE_NAMES = ["hiddenQuokkaMarker"] + ["hiddenName%s" % g for g in GREEK]
def vault_kt(names):
    """A production file whose private names the real gen_forbidden turns into a forbidden list (20+ entries clears the size gate)."""
    return ('package com.example\n\nclass Vault(private val engineHandleTop: Int, val label: String = "x") {\n'
            + "".join("    private val %s: Int = %d\n" % (n, i) for i, n in enumerate(names))
            + "    fun open(): Int = 1\n    private fun wipeScratchBuffers() {}\n}\n")
DOC_FIXTURE = "# Security plan\n\n## 0. Executive decision\n\n### Invariants\n\n| ID | Required invariant |\n| --- | --- |\n| S1 - Authorized wipe | text |\n| S2 - Secure lock | text |\n"
DOC_FIXTURE = DOC_FIXTURE.replace("S1 - ", "S1 \u2014 ").replace("S2 - ", "S2 \u2014 ")
README_FIXTURE = "# CipherKey\n\n## High-Level Overview\n\n### 2. Cryptographic Engine\n"
REVIEW_FIXTURE = "# CipherKey security review\n\n### B1 - Authorized wipe only\n\n## 4. Lock hierarchy\n"
HISTORY_FIXTURE = "# CipherKey security review record\n\n## 9. Test evidence\n\n### Mutation checks\n"
VALID_SPEC = ("# SPEC FOR AGENTS\n\n## com.example.Vault\n- [R01] Opening the vault returns one. (cite: SIG com.example.Vault.open; SPEC S1)\n\n"
              "## General\n- [R02] A lock invalidates earlier requests. (cite: SPEC S2)\n- [R03] Only the code shows that open returns one today. (cite: OBSERVED)\n")
def mkrepo(path, names, with_main=True, doc_name="CipherKey_Security_Spec_B1-B6.md", extra_docs=(), review_name="SECURITY_REVIEW_B1-B6.md"):
    """A throw-away repository with the usual build files and tests, and (optionally) the Vault.kt above. Returns the commit SHA."""
    os.makedirs(path); sh("git", "init", "-q", cwd=path); sh("git", "config", "user.email", "t@t", cwd=path); sh("git", "config", "user.name", "t", cwd=path)
    for rel in ("build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradle/wrapper/w.properties", "gradlew", "app/build.gradle.kts", "app/src/test/java/com/example/T.kt"):
        wfile(path, rel, "// %s\nline2\n" % rel)
    if with_main: wfile(path, "app/src/main/java/com/example/Vault.kt", vault_kt(names))
    if doc_name: wfile(path, "public/assets/aistudio/" + doc_name, DOC_FIXTURE)
    for extra in extra_docs: wfile(path, "public/assets/aistudio/" + extra, DOC_FIXTURE)
    wfile(path, "README.md", README_FIXTURE); wfile(path, "docs/SECURITY_REVIEW_HISTORY_B1-B6.md", HISTORY_FIXTURE)
    if review_name: wfile(path, "docs/" + review_name, REVIEW_FIXTURE)
    sh("git", "add", "-A", cwd=path); sh("git", "commit", "-qm", "base", cwd=path)
    return sh("git", "rev-parse", "HEAD", cwd=path).stdout.strip()

# ---- fixture repository
os.makedirs(REPO); sh("git", "init", "-q", cwd=REPO); sh("git", "config", "user.email", "t@t", cwd=REPO); sh("git", "config", "user.name", "t", cwd=REPO)
TS = "app/src/test/java/com/example"
for rel in ("build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradle/wrapper/w.properties", "gradlew", "app/build.gradle.kts",
            "app/src/main/java/com/example/A.kt", TS + "/T.kt", TS + "/CipherKeyImeServiceTest.kt", TS + "/RobolectricSecurityTestSupport.kt",
            "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", "docs/History.md", "README.md", "HANDOFF.md"):
    wfile(REPO, rel, "// %s\nline2\n" % rel)
wfile(REPO, "app/src/main/java/com/example/Vault.kt", vault_kt(BASE_NAMES))     # lets the real generators build lists above the size gates
wfile(REPO, "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", DOC_FIXTURE)   # a security spec with citable ids (S1, S2)
wfile(REPO, "README.md", README_FIXTURE); wfile(REPO, "docs/SECURITY_REVIEW_B1-B6.md", REVIEW_FIXTURE); wfile(REPO, "docs/SECURITY_REVIEW_HISTORY_B1-B6.md", HISTORY_FIXTURE)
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
                      "ck-spec": r("ck-spec", ["spec/SPEC_FOR_AGENTS.md"], ["app/src/test"], [], ["app/src/main", "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", "README.md", "docs/SECURITY_REVIEW_B1-B6.md", "docs/SECURITY_REVIEW_HISTORY_B1-B6.md"] + B)}}

CFG = TMP + "/roles.json"; json.dump(roles(WS), open(CFG, "w"))
ENV = dict(os.environ, SEP_ROLES=CFG, SEP_GIT_DIR=REPO + "/.git", SEP_MANIFESTS=TMP + "/manifests", SEP_COLLECTED=TMP + "/collected", SEP_WS_ANY_DEST="1", PYTHONDONTWRITEBYTECODE="1")

def tool(*args): return sh(sys.executable, TOOL, *args, env=ENV)

def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-74s expect=%s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))

def files(d): return sorted(os.path.relpath(os.path.join(a, f), d) for a, _, fs in os.walk(d) for f in fs)
def has(d, rel): return os.path.exists(os.path.join(d, rel))
def acc_json(d):
    """accepted.json of a collect run; a collect that crashed before writing it becomes a failing case, not a crashed test script."""
    pth = (d or "") + "/accepted.json"
    return json.load(open(pth)) if d and os.path.exists(pth) else {"accepted": [["?", "<collect wrote no report>"]], "rejected": [], "deleted": []}
def last_report(role):
    ds = sorted(glob.glob(TMP + "/collected/%s-*" % role)); return acc_json(ds[-1]), ds[-1]

# ---- build
for role in ("ck-test", "ck-code", "ck-spec"):
    p = tool("build", role, "--rev", REV); case("build %s succeeds" % role, "0", str(p.returncode))
T, C, S = WS + "/ck-test", WS + "/ck-code", WS + "/ck-spec"
case("test ws has the test sources", "yes", "yes" if has(T, TS + "/T.kt") and has(T, "app/build.gradle.kts") else "no")
case("test ws has NO production, docs, README, HANDOFF, spec, .git", "none", "none" if not any(has(T, x) for x in ("app/src/main", "docs", "README.md", "HANDOFF.md", ".git", "public")) else "LEAK")
case("code ws has production and build files", "yes", "yes" if has(C, "app/src/main/java/com/example/A.kt") and has(C, "gradlew") else "no")
case("code ws has NO tests, docs, README, spec, .git", "none", "none" if not any(has(C, x) for x in ("app/src/test", "docs", "README.md", "public", ".git")) else "LEAK")
case("spec ws has production and the tracked spec", "yes", "yes" if has(S, "app/src/main") and has(S, "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md") else "no")
# Owner decision 2026-12-05: the spec agent also gets README.md and the two security review documents (rules cite them). Everything else stays out.
case("spec ws has NO tests, other docs, HANDOFF, .git", "none", "none" if not any(has(S, x) for x in ("app/src/test", "docs/History.md", "HANDOFF.md", ".git")) else "LEAK")
case("spec ws has README and the security review documents (citable)", "yes", "yes" if has(S, "README.md") and has(S, "docs/SECURITY_REVIEW_B1-B6.md") and has(S, "docs/SECURITY_REVIEW_HISTORY_B1-B6.md") else "no")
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
wfile(S, "spec/SPEC_FOR_AGENTS.md", VALID_SPEC); wfile(S, "spec/OTHER.md"); p = tool("collect", "ck-spec"); rep, d = last_report("ck-spec")
case("spec role: only the one spec file accepted", "yes", "yes" if [x[1] for x in rep["accepted"]] == ["spec/SPEC_FOR_AGENTS.md"] and "spec/OTHER.md" in {x[1] for x in rep["rejected"]} else "no")
# ---- baseline comes from git, not from the workspace
os.remove(TMP + "/manifests/ck-code.json"); p = tool("collect", "ck-code"); case("collect without a manifest is refused", "2", str(p.returncode))

# ======================================================================================================================
# Item G: a file injected into the ck-test workspace (the spec agent's output travels this way) must pass the leak check
# against the forbidden list of the build's own revision, with the REAL generators. Fail closed. Only ck-test is gated.
# ======================================================================================================================
import hashlib
GD = TMP + "/g"; os.makedirs(GD)
def sha_b(b): return hashlib.sha256(b).hexdigest()
def tree(d): return hashlib.sha256(json.dumps(sorted((os.path.relpath(os.path.join(a, f), d), sha_b(open(os.path.join(a, f), "rb").read())) for a, _, fs in os.walk(d) for f in fs)).encode()).hexdigest() if os.path.isdir(d) else "absent"
def genv(repo, mans, collected=None, roles=None): return dict(ENV, SEP_GIT_DIR=repo + "/.git", SEP_MANIFESTS=mans, SEP_COLLECTED=collected or (GD + "/collected"), **({"SEP_ROLES": roles} if roles else {}))
def gtool(repo, mans, *args): return sh(sys.executable, TOOL, *args, env=genv(repo, mans))
PATCH_DRIVER = r"""
import sys
sys.path.insert(0, %(sep)r); sys.path.insert(0, %(sep)r + "/runner")
import redact
%(patch)s
import sb_ws
sys.argv = ["sb_ws.py"] + %(args)r
sb_ws.main()
"""
def gpatched(repo, mans, patch, *args):
    """Runs sb_ws.main() with one redact primitive replaced (the gate must use redact.build_lists / redact.leak_hit, so the runner and the gate cannot drift apart)."""
    return sh(sys.executable, "-I", "-c", PATCH_DRIVER % {"sep": SEP, "patch": patch, "args": list(args)}, env=genv(repo, mans))
def lin(name, text, mode="w"): return wfile(GD, "in/" + name, text, mode)
LEAKS = {"backtick span": "Use `hiddenQuokkaMarker` to open it.\n", "fenced block": "```kotlin\nval x = hiddenQuokkaMarker\n```\n",
         "qualified name": "See Vault.hiddenQuokkaMarker for details.\n", "call form": "Call hiddenQuokkaMarker(1) first.\n", "plain prose": "The hiddenQuokkaMarker field matters.\n"}
CLEAN = "# spec\nOpen the vault and read the label.\n"
clean_f = lin("clean.md", CLEAN); leaky_f = lin("leaky.md", LEAKS["backtick span"])

# --- scope: ck-test only, and the only delivery route into ck-test is --inject
RR = json.load(open(SEP + "/roles.json"))["roles"]
case("G: real roles.json: ck-test archive holds no spec/ or public/ path (inject is the only route)", "yes",
     "yes" if not any(x.startswith(("spec", "public")) for x in RR["ck-test"]["archive_paths"]) else "no: %r" % RR["ck-test"]["archive_paths"])

# --- 3, 1, 2: clean inject works; leaky inject is refused and leaves everything as it was
M1 = GD + "/m1"; D1 = GD + "/w1/ck-test"
p = gtool(REPO, M1, "build", "ck-test", "--rev", REV, "--dest", D1, "--inject", clean_f + "=spec/NOTES.md")
man = json.load(open(M1 + "/ck-test.json")) if os.path.exists(M1 + "/ck-test.json") else {}
case("G3: clean inject succeeds", "0", str(p.returncode))
case("G3: the injected file is in the workspace and its manifest hash is the sha256 of those bytes", "yes",
     "yes" if has(D1, "spec/NOTES.md") and man.get("injected", {}).get("spec/NOTES.md") == sha_b(open(D1 + "/spec/NOTES.md", "rb").read()) == sha_b(CLEAN.encode()) else "no")
H1 = tree(D1); MB1 = open(M1 + "/ck-test.json").read()
p = gtool(REPO, M1, "build", "ck-test", "--rev", REV, "--dest", D1, "--force", "--inject", leaky_f + "=spec/NOTES.md")
case("G1: leaky inject is refused (non-zero exit)", "yes", "yes" if p.returncode != 0 else "no: accepted")
case("G1: the refusal names the leak gate", "yes", "yes" if "leak" in (p.stderr + p.stdout).lower() else "no: " + (p.stderr + p.stdout)[-160:])
case("G2: refusal touches nothing: workspace tree unchanged", "same", "same" if tree(D1) == H1 else "CHANGED")
case("G2: refusal touches nothing: manifest unchanged", "same", "same" if open(M1 + "/ck-test.json").read() == MB1 else "CHANGED")
case("G2: the leaky bytes are not in the workspace", "absent", "absent" if "hiddenQuokkaMarker" not in "".join(open(os.path.join(a, f), errors="replace").read() for a, _, fs in os.walk(D1) for f in fs) else "PRESENT")

# --- 4: markdown shapes
for label, text in LEAKS.items():
    fp = lin("leak_%s.md" % label.replace(" ", "_"), text)
    p = gtool(REPO, GD + "/m4", "build", "ck-test", "--rev", REV, "--dest", GD + "/w4/ck-test", "--force", "--discard-uncollected", "--inject", fp + "=SPEC.md")
    case("G4: private name in a %s is refused" % label, "refused", "refused" if p.returncode != 0 and not has(GD + "/w4/ck-test", "SPEC.md") else "ACCEPTED")

# --- 9: not text
bad = lin("bad.bin", b"\xff\xfe\xfa\x00", "wb") if False else None
open(GD + "/in/bad.bin", "wb").write(b"\xff\xfe\xfa binary")
p = gtool(REPO, GD + "/m9", "build", "ck-test", "--rev", REV, "--dest", GD + "/w9/ck-test", "--inject", GD + "/in/bad.bin=SPEC.md")
case("G9: a non-UTF-8 file injected into ck-test is refused", "refused", "refused" if p.returncode != 0 and not has(GD + "/w9/ck-test", "SPEC.md") else "ACCEPTED")

# --- 6: all or nothing
H1 = tree(D1); MB1 = open(M1 + "/ck-test.json").read()
p = gtool(REPO, M1, "build", "ck-test", "--rev", REV, "--dest", D1, "--force", "--inject", clean_f + "=CLEAN_ONE.md", "--inject", leaky_f + "=LEAKY_TWO.md")
case("G6: one clean plus one leaky inject: the whole build is refused", "yes", "yes" if p.returncode != 0 else "no")
case("G6: neither file was written, tree and manifest unchanged", "same", "same" if tree(D1) == H1 and open(M1 + "/ck-test.json").read() == MB1 and not has(D1, "CLEAN_ONE.md") else "CHANGED")

# --- 5: fail closed whenever the list cannot be trusted. A clean file must be refused too.
TINY = mkrepo(GD + "/tiny", ["onlyThree", "privOne", "privTwo"]); tiny_sha = sh("git", "rev-parse", "HEAD", cwd=GD + "/tiny").stdout.strip()
p = gtool(GD + "/tiny", GD + "/m5a", "build", "ck-test", "--rev", tiny_sha, "--dest", GD + "/w5a/ck-test", "--inject", clean_f + "=SPEC.md")
case("G5: forbidden list below the size gate: even a CLEAN file is refused", "refused", "refused" if p.returncode != 0 and not has(GD + "/w5a/ck-test", "SPEC.md") else "ACCEPTED")
NOMAIN = mkrepo(GD + "/nomain", [], with_main=False)
p = gtool(GD + "/nomain", GD + "/m5b", "build", "ck-test", "--rev", NOMAIN, "--dest", GD + "/w5b/ck-test", "--inject", clean_f + "=SPEC.md")
case("G5: no production source at the revision (generators give nothing): CLEAN file refused", "refused", "refused" if p.returncode != 0 and not has(GD + "/w5b/ck-test", "SPEC.md") else "ACCEPTED")
H5 = tree(D1)
p = gpatched(REPO, M1, "def _boom(*a, **k): raise redact.GuardError('forced')\nredact.build_lists = _boom", "build", "ck-test", "--rev", REV, "--dest", D1, "--force", "--inject", clean_f + "=SPEC.md")
case("G5: list generation raises: CLEAN file refused, workspace untouched", "refused", "refused" if p.returncode != 0 and tree(D1) == H5 else "ACCEPTED/CHANGED")
p = gpatched(REPO, M1, "redact.leak_hit = lambda text, work: True", "build", "ck-test", "--rev", REV, "--dest", D1, "--force", "--inject", clean_f + "=SPEC.md")
case("G5: leakcheck reports a hit: refused, workspace untouched", "refused", "refused" if p.returncode != 0 and tree(D1) == H5 else "ACCEPTED/CHANGED")
p = gpatched(REPO, M1, "def _crash(*a, **k): raise OSError('leakcheck cannot run')\nredact.leak_hit = _crash", "build", "ck-test", "--rev", REV, "--dest", D1, "--force", "--inject", clean_f + "=SPEC.md")
case("G5: leakcheck cannot run: refused (not counted as 0 hits), workspace untouched", "refused", "refused" if p.returncode != 0 and tree(D1) == H5 else "ACCEPTED/CHANGED")

# --- 7: the list belongs to the build's own revision, and a moving ref is resolved once
RV = mkrepo(GD + "/rev", BASE_NAMES + ["onlyInRevA"]); SHA_A = RV
wfile(GD + "/rev", "app/src/main/java/com/example/Vault.kt", vault_kt(BASE_NAMES + ["onlyInRevB"])); sh("git", "add", "-A", cwd=GD + "/rev"); sh("git", "commit", "-qm", "b", cwd=GD + "/rev")
SHA_B = sh("git", "rev-parse", "HEAD", cwd=GD + "/rev").stdout.strip(); sh("git", "branch", "moving", SHA_A, cwd=GD + "/rev")
fa, fb = lin("only_a.md", "The onlyInRevA thing.\n"), lin("only_b.md", "The onlyInRevB thing.\n")
def ok(rev, f, tag, dest="w7", mans="m7"):
    p = gtool(GD + "/rev", GD + "/" + mans, "build", "ck-test", "--rev", rev, "--dest", GD + "/" + dest + tag + "/ck-test", "--inject", f + "=SPEC.md"); return p.returncode == 0
case("G7: a name private at A and gone at B is refused at A", "refused", "refused" if not ok(SHA_A, fa, "a1") else "ACCEPTED")
case("G7: ... and accepted at B (B's own list is used)", "accepted", "accepted" if ok(SHA_B, fa, "b1") else "REFUSED")
case("G7: a name private only at B is refused at B", "refused", "refused" if not ok(SHA_B, fb, "b2") else "ACCEPTED")
case("G7: ... and accepted at A", "accepted", "accepted" if ok(SHA_A, fb, "a2") else "REFUSED")
pm = gtool(GD + "/rev", GD + "/m7r", "build", "ck-test", "--rev", "moving", "--dest", GD + "/w7r/ck-test", "--inject", fb + "=SPEC.md")
mr = json.load(open(GD + "/m7r/ck-test.json")) if os.path.exists(GD + "/m7r/ck-test.json") else {}
case("G7: a branch name is resolved to the full SHA once; the list is that revision's, not HEAD's", "yes",
     "yes" if pm.returncode == 0 and mr.get("rev") == SHA_A else "no: rc=%s rev=%s" % (pm.returncode, mr.get("rev")))

# --- 8: scope. The forbidden list protects the TEST side; the code and spec sides legitimately see private names.
p = gtool(REPO, GD + "/m8", "build", "ck-code", "--rev", REV, "--dest", GD + "/w8/ck-code", "--inject", leaky_f + "=NOTES.md")
case("G8: scope pin: the same leaky file injected into ck-code is NOT gated", "accepted", "accepted" if p.returncode == 0 and has(GD + "/w8/ck-code", "NOTES.md") else "REFUSED")
p = gtool(REPO, GD + "/m8s", "build", "ck-spec", "--rev", REV, "--dest", GD + "/w8/ck-spec", "--inject", leaky_f + "=NOTES.md")
case("G8: scope pin: ... and into ck-spec", "accepted", "accepted" if p.returncode == 0 and has(GD + "/w8/ck-spec", "NOTES.md") else "REFUSED")

# --- collect: earliest feedback, ck-spec only (the one role whose output reaches the test side)
MS = GD + "/m10"; DS = GD + "/w10/ck-spec"; COL = GD + "/col10"
gtool(REPO, MS, "build", "ck-spec", "--rev", REV, "--dest", DS)
wfile(DS, "spec/SPEC_FOR_AGENTS.md", LEAKS["backtick span"]); p = sh(sys.executable, TOOL, "collect", "ck-spec", env=genv(REPO, MS, COL))
rep = acc_json(sorted(glob.glob(COL + "/ck-spec-*"))[-1]); pd = sorted(glob.glob(COL + "/ck-spec-*"))[-1]
case("G10: collect ck-spec: a spec file with a private name is REJECTED with a leak reason, exit 1", "yes",
     "yes" if p.returncode == 1 and any(x[1] == "spec/SPEC_FOR_AGENTS.md" and "leak" in x[2].lower() for x in rep["rejected"]) else "no: rc=%s %r" % (p.returncode, rep["rejected"]))
case("G10: the private name is not in the collected patch", "absent", "absent" if "hiddenQuokkaMarker" not in open(pd + "/patch.diff").read() else "LEAKED")
wfile(DS, "spec/SPEC_FOR_AGENTS.md", VALID_SPEC); p = sh(sys.executable, TOOL, "collect", "ck-spec", env=genv(REPO, MS, COL))
rep = acc_json(sorted(glob.glob(COL + "/ck-spec-*"))[-1])
case("G10: a clean spec file is still accepted", "yes", "yes" if p.returncode == 0 and [x[1] for x in rep["accepted"]] == ["spec/SPEC_FOR_AGENTS.md"] else "no")
MC = GD + "/m11"; DC = GD + "/w11/ck-code"
gtool(REPO, MC, "build", "ck-code", "--rev", REV, "--dest", DC)
wfile(DC, "app/src/main/java/com/example/New.kt", "val hiddenQuokkaMarker = 1\n"); p = sh(sys.executable, TOOL, "collect", "ck-code", env=genv(REPO, MC, COL))
rep = acc_json(sorted(glob.glob(COL + "/ck-code-*"))[-1])
case("G10: scope pin: a ck-code change that names private things is still accepted", "yes", "yes" if p.returncode == 0 and [x[1] for x in rep["accepted"]] == ["app/src/main/java/com/example/New.kt"] else "no")


# --- the gaps the independent reviewer listed: cleanup of the work folder, collect fail-closed, symlink source
TT = GD + "/tmpx"; os.makedirs(TT)
def leftovers(): return glob.glob(TT + "/sbws_leak_*")
def genv_t(repo, mans): e = genv(repo, mans); e["TMPDIR"] = TT; return e      # TMPDIR is the standard tempfile location, not a new gate override
gtool_t = lambda repo, mans, *args: sh(sys.executable, TOOL, *args, env=genv_t(repo, mans))
gtool_t(REPO, GD + "/m12a", "build", "ck-test", "--rev", REV, "--dest", GD + "/w12a/ck-test", "--inject", clean_f + "=S.md")
case("G11: the leak-list work folder is removed after a successful gated build", "none", "none" if not leftovers() else "LEFT %r" % leftovers())
gtool_t(REPO, GD + "/m12b", "build", "ck-test", "--rev", REV, "--dest", GD + "/w12b/ck-test", "--inject", leaky_f + "=S.md")
case("G11: ... and after a refused (leaky) build", "none", "none" if not leftovers() else "LEFT %r" % leftovers())
sh(sys.executable, "-I", "-c", PATCH_DRIVER % {"sep": SEP, "patch": "def _crash(*a, **k): raise OSError('x')\nredact.leak_hit = _crash", "args": ["build", "ck-test", "--rev", REV, "--dest", GD + "/w12c/ck-test", "--inject", clean_f + "=S.md"]}, env=genv_t(REPO, GD + "/m12c"))
case("G11: ... and when leakcheck crashes", "none", "none" if not leftovers() else "LEFT %r" % leftovers())
os.symlink(clean_f, GD + "/in/link.md")
p = gtool(REPO, GD + "/m12d", "build", "ck-test", "--rev", REV, "--dest", GD + "/w12d/ck-test", "--inject", GD + "/in/link.md=S.md")
case("G12: a symlink as the inject source is refused", "refused", "refused" if p.returncode != 0 and not has(GD + "/w12d/ck-test", "S.md") else "ACCEPTED")
# collect, ck-spec: fail closed when the lists cannot be built or leakcheck cannot run, and the cleanup holds there too
def collect_patched(patch, tag):
    mans = GD + "/m13" + tag; dest = GD + "/w13" + tag + "/ck-spec"
    gtool(REPO, mans, "build", "ck-spec", "--rev", REV, "--dest", dest); wfile(dest, "spec/SPEC_FOR_AGENTS.md", VALID_SPEC)
    code = PATCH_DRIVER % {"sep": SEP, "patch": patch, "args": ["collect", "ck-spec"]}
    p = sh(sys.executable, "-I", "-c", code, env=genv_t(REPO, mans)); col = GD + "/collected"
    d = sorted(glob.glob(col + "/ck-spec-*"))[-1]; return p, acc_json(d), (open(d + "/patch.diff").read() if os.path.exists(d + "/patch.diff") else "")
for tag, patch, what in (("a", "def _boom(*a, **k): raise redact.GuardError('forced')\nredact.build_lists = _boom", "the lists cannot be built"),
                         ("b", "def _crash(*a, **k): raise OSError('x')\nredact.leak_hit = _crash", "leakcheck cannot run")):
    p, rep, pat = collect_patched(patch, tag)
    case("G13: collect ck-spec when %s: the CLEAN spec file is rejected (fail closed), exit 1" % what, "yes",
         "yes" if p.returncode == 1 and rep["accepted"] == [] and any(x[1] == "spec/SPEC_FOR_AGENTS.md" and "leak" in x[2].lower() for x in rep["rejected"]) and "SPEC FOR AGENTS" not in pat else "no: rc=%s %r" % (p.returncode, rep))
case("G13: the collect work folder is removed too", "none", "none" if not leftovers() else "LEFT %r" % leftovers())


# --- check-then-copy race: the bytes that were CHECKED are the bytes that get written and hashed (the source is read once)
race_src = lin("race.md", CLEAN)
swap = "def _swap(text, work):\n    open(%r, 'w').write(%r)\n    return False\nredact.leak_hit = _swap" % (race_src, LEAKS["backtick span"])
p = gpatched(REPO, GD + "/m14", swap, "build", "ck-test", "--rev", REV, "--dest", GD + "/w14/ck-test", "--inject", race_src + "=SPEC.md")
mr = json.load(open(GD + "/m14/ck-test.json")) if os.path.exists(GD + "/m14/ck-test.json") else {"injected": {}}
case("G14: the source is swapped for a leaky file right after the check: the workspace still gets the CHECKED bytes", "yes",
     "yes" if p.returncode == 0 and open(GD + "/w14/ck-test/SPEC.md").read() == CLEAN and mr["injected"].get("SPEC.md") == sha_b(CLEAN.encode()) else "no: rc=%s file=%r" % (p.returncode, open(GD + "/w14/ck-test/SPEC.md").read() if has(GD + "/w14/ck-test", "SPEC.md") else None))


# ======================================================================================================================
# Spec channel, layers 1-4: fixed structure, citations, allow-list vocabulary, overlap (spec_gate.py) at collect AND at inject, plus
# the owner-review step: the spec file is injected into ck-test only with --spec-approved <sha256 of the bytes the owner read>.
# ======================================================================================================================
SPEC_REL = "spec/SPEC_FOR_AGENTS.md"
def spec_collect(valid_text, tag, repo=None, rev=None, dest_root=None):
    repo = repo or REPO; rev = rev or REV
    mans = GD + "/ms" + tag; dest = GD + "/ws" + tag + "/ck-spec"; col = GD + "/cols" + tag
    b = gtool(repo, mans, "build", "ck-spec", "--rev", rev, "--dest", dest); wfile(dest, SPEC_REL, valid_text)
    p = sh(sys.executable, TOOL, "collect", "ck-spec", env=genv(repo, mans, col)); ds = sorted(glob.glob(col + "/ck-spec-*"))
    d = ds[-1] if ds else None
    return p, acc_json(d) if d else None, d
def reasons(rep): return " | ".join(x[2] for x in rep["rejected"]) if rep else ""
p, rep, d = spec_collect(VALID_SPEC, "1")
case("S1: a valid structured spec is accepted at collect", "yes", "yes" if p.returncode == 0 and [x[1] for x in rep["accepted"]] == [SPEC_REL] else "no: rc=%s %r" % (p.returncode, rep and rep["rejected"]))
review = open(d + "/review.txt").read() if d and os.path.exists(d + "/review.txt") else ""
case("S2: a review packet is written next to the report", "yes", "yes" if "REVIEW REQUIRED" in review and sha_b(VALID_SPEC.encode()) in review else "no: %r" % review[:120])
case("S2: the packet lists the OBSERVED rules and the rule count", "yes", "yes" if "R03" in review and "OBSERVED" in review and "rules: 3" in review else "no: %r" % review[:300])
case("S2: the reviewed file is copied into the collected folder, byte for byte", "yes", "yes" if d and os.path.exists(d + "/SPEC_FOR_AGENTS.md") and open(d + "/SPEC_FOR_AGENTS.md").read() == VALID_SPEC else "no")
case("S2: collect prints the review requirement and the hash", "yes", "yes" if "REVIEW REQUIRED" in p.stdout and sha_b(VALID_SPEC.encode()) in p.stdout else "no: " + p.stdout[-200:])
for tag, text, needle, what in (
    ("2", "# spec\nOpen the vault and read the label.\n", "spec", "free prose instead of the fixed structure"),
    ("3", VALID_SPEC.replace("SPEC S1", "SPEC S99"), "S99", "a citation to an id the security spec does not have"),
    ("4", VALID_SPEC.replace("Opening the vault returns one.", "Opening the vault calls unlistedHelperName."), "unlistedHelperName", "a name outside the vocabulary"),
    ("5", VALID_SPEC.replace("Opening the vault returns one.", "Opening the vault returns one."+" "+"The vault wipes scratchBuffers"), "vocabulary", "a private-style name"),
    ("6", VALID_SPEC.replace("(cite: OBSERVED)", "(cite: )"), "not a rule", "a rule with no citation")):
    p, rep, d = spec_collect(text, tag)
    case("S3: collect rejects %s, exit 1, nothing in the patch" % what, "yes",
         "yes" if p.returncode == 1 and rep["accepted"] == [] and needle in reasons(rep) and (d is None or "SPEC FOR AGENTS" not in open(d + "/patch.diff").read()) else "no: rc=%s %r" % (p.returncode, rep and rep["rejected"]))
LONGRUN = "wipeScratchBuffers"
case("S3: a rejected spec writes no review packet", "yes", "yes" if not os.path.exists(d + "/review.txt") else "no")

# --- inject of the spec file into ck-test: gate + approval hash
APPR = sha_b(VALID_SPEC.encode()); spec_f = lin("SPEC_FOR_AGENTS.md", VALID_SPEC)
MI = GD + "/mi"; DI = GD + "/wi/ck-test"
gtool(REPO, MI, "build", "ck-test", "--rev", REV, "--dest", DI)
H0, MB0 = tree(DI), open(MI + "/ck-test.json").read()
def spec_inject(f, *extra, repo=None, rev=None, mans=None, dest=None):
    return gtool(repo or REPO, mans or MI, "build", "ck-test", "--rev", rev or REV, "--dest", dest or DI, "--force", "--inject", f + "=" + SPEC_REL, *extra)
p = spec_inject(spec_f)
case("S4: injecting the spec file without --spec-approved is refused", "refused", "refused" if p.returncode != 0 and "approv" in (p.stderr + p.stdout).lower() else "ACCEPTED/no hint")
case("S4: a REFUSAL does not hand out the hash (collect prints it with the command; the real control is the owner reading the file)", "yes", "yes" if APPR not in (p.stderr + p.stdout) else "PRINTED")
case("S4: ... and touches nothing", "same", "same" if tree(DI) == H0 and open(MI + "/ck-test.json").read() == MB0 else "CHANGED")
p = spec_inject(spec_f, "--spec-approved", "0" * 64)
case("S4: a wrong approval hash is refused, nothing touched", "refused", "refused" if p.returncode != 0 and tree(DI) == H0 else "ACCEPTED/CHANGED")
p = spec_inject(spec_f, "--spec-approved", APPR)
case("S5: the right hash and a valid spec: accepted, and the bytes are the approved bytes", "yes", "yes" if p.returncode == 0 and open(DI + "/" + SPEC_REL).read() == VALID_SPEC else "no: " + (p.stderr + p.stdout)[-200:])
tampered = lin("tampered.md", VALID_SPEC.replace("returns one", "returns two"))
H1, MB1 = tree(DI), open(MI + "/ck-test.json").read()
p = spec_inject(tampered, "--spec-approved", APPR)
case("S5: a file changed after the owner read it (hash mismatch) is refused, nothing touched", "refused", "refused" if p.returncode != 0 and tree(DI) == H1 and open(MI + "/ck-test.json").read() == MB1 else "ACCEPTED/CHANGED")
badf = lin("badspec.md", "# spec\nprose only\n"); p = spec_inject(badf, "--spec-approved", sha_b(open(badf, "rb").read()))
case("S5: an approved hash does not bypass the structure gate", "refused", "refused" if p.returncode != 0 and tree(DI) == H1 else "ACCEPTED/CHANGED")
leakspec = lin("leakspec.md", VALID_SPEC.replace("Opening the vault returns one.", "Opening reads hiddenQuokkaMarker.")); p = spec_inject(leakspec, "--spec-approved", sha_b(open(leakspec, "rb").read()))
case("S5: an approved hash does not bypass the leak gate", "refused", "refused" if p.returncode != 0 and tree(DI) == H1 else "ACCEPTED/CHANGED")
other = lin("OTHER_SIG.md", CLEAN); p = gtool(REPO, GD + "/mi2", "build", "ck-test", "--rev", REV, "--dest", GD + "/wi2/ck-test", "--inject", other + "=SIGNATURES.md")
case("S6: other injected files (the signature sheet) need no approval hash and no spec structure", "accepted", "accepted" if p.returncode == 0 else "REFUSED")
p = gtool(REPO, GD + "/mi3", "build", "ck-code", "--rev", REV, "--dest", GD + "/wi3/ck-code", "--inject", spec_f + "=" + SPEC_REL)
case("S6: scope pin: the same path injected into ck-code needs no approval", "accepted", "accepted" if p.returncode == 0 else "REFUSED")

# --- the specification document is configurable: a rename keeps working, a missing or ambiguous one fails closed (collect and inject)
REN = mkrepo(GD + "/ren", BASE_NAMES, doc_name="CipherKey_Security_Spec_B1-B7.md"); REN = sh("git", "rev-parse", "HEAD", cwd=GD + "/ren").stdout.strip()
RENDOC = "public/assets/aistudio/CipherKey_Security_Spec_B1-B7.md"
roles_old = json.load(open(CFG)); roles_new = json.loads(json.dumps(roles_old)); roles_new["roles"]["ck-spec"]["archive_paths"] = roles_old["roles"]["ck-spec"]["archive_paths"] + [RENDOC]
json.dump(roles_new, open(GD + "/roles_renamed.json", "w"))
# renamed document, roles.json NOT yet updated: the build must refuse (the spec agent would silently lose the document)
p = sh(sys.executable, TOOL, "build", "ck-spec", "--rev", REN, "--dest", GD + "/wren0/ck-spec", env=genv(GD + "/ren", GD + "/mren0"))
case("S7: security spec renamed but ck-spec's archive_paths still name the old path: the build REFUSES", "refused",
     "refused" if p.returncode != 0 and not has(GD + "/wren0/ck-spec", RENDOC) and "roles.json" in (p.stderr + p.stdout) and "spec_policy" in (p.stderr + p.stdout) else "ACCEPTED/no hint: " + (p.stderr + p.stdout)[-160:])
case("S7: ... and the refusal built nothing", "none", "none" if not os.path.exists(GD + "/wren0/ck-spec") or not os.listdir(GD + "/wren0/ck-spec") else "BUILT")
# roles.json updated: the document is in the workspace
p = sh(sys.executable, TOOL, "build", "ck-spec", "--rev", REN, "--dest", GD + "/wren1/ck-spec", env=genv(GD + "/ren", GD + "/mren1", roles=GD + "/roles_renamed.json"))
case("S7: with archive_paths updated, the renamed document IS in the spec agent's workspace", "yes", "yes" if p.returncode == 0 and has(GD + "/wren1/ck-spec", RENDOC) else "no: " + (p.stderr + p.stdout)[-160:])
# collect and inject keep working after a rename (roles updated)
def spec_collect_r(valid_text, tag, repo, rev, roles):
    mans = GD + "/ms" + tag; dest = GD + "/ws" + tag + "/ck-spec"; col = GD + "/cols" + tag
    sh(sys.executable, TOOL, "build", "ck-spec", "--rev", rev, "--dest", dest, env=genv(repo, mans, roles=roles)); wfile(dest, SPEC_REL, valid_text)
    p = sh(sys.executable, TOOL, "collect", "ck-spec", env=genv(repo, mans, col, roles=roles)); ds = sorted(glob.glob(col + "/ck-spec-*"))
    return p, acc_json(ds[-1]) if ds else None, (ds[-1] if ds else None)
p, rep, d = spec_collect_r(VALID_SPEC, "7", GD + "/ren", REN, GD + "/roles_renamed.json")
case("S7: after a rename of the security spec the single glob match still resolves (collect)", "yes", "yes" if p.returncode == 0 and rep["accepted"] else "no: %r" % (rep and rep["rejected"]))
p = spec_inject(spec_f, "--spec-approved", APPR, repo=GD + "/ren", rev=REN, mans=GD + "/mi7", dest=GD + "/wi7/ck-test")
case("S7: ... and at inject", "accepted", "accepted" if p.returncode == 0 else "REFUSED: " + (p.stderr + p.stdout)[-160:])
NODOC = mkrepo(GD + "/nodoc", BASE_NAMES, doc_name=None); NODOC = sh("git", "rev-parse", "HEAD", cwd=GD + "/nodoc").stdout.strip()
p = sh(sys.executable, TOOL, "build", "ck-spec", "--rev", NODOC, "--dest", GD + "/wnodoc/ck-spec", env=genv(GD + "/nodoc", GD + "/mnodoc"))
case("S8: no security spec document at the revision: the ck-spec BUILD refuses, pointing at the policy", "refused", "refused" if p.returncode != 0 and "spec_policy" in (p.stderr + p.stdout) and not os.path.exists(GD + "/wnodoc/ck-spec") else "ACCEPTED/no hint: " + (p.stderr + p.stdout)[-160:])
# collect's own fail-closed path: the document cannot be resolved at collect time (forced), so even a valid spec is rejected and nothing is reviewable
mans = GD + "/ms8c"; dest = GD + "/ws8c/ck-spec"; col = GD + "/cols8c"
gtool(REPO, mans, "build", "ck-spec", "--rev", REV, "--dest", dest); wfile(dest, SPEC_REL, VALID_SPEC)
boom = "import spec_gate\ndef _nodoc(*a, **k): raise spec_gate.GateError('document missing: update sep/spec_policy.json')\nspec_gate.resolve_documents = _nodoc"
p = sh(sys.executable, "-I", "-c", PATCH_DRIVER % {"sep": SEP, "patch": boom, "args": ["collect", "ck-spec"]}, env=genv(REPO, mans, col)); ds = sorted(glob.glob(col + "/ck-spec-*")); rep = acc_json(ds[-1]) if ds else None
case("S8: collect when the document cannot be resolved: the valid spec is REJECTED (fail closed), no review packet", "yes",
     "yes" if p.returncode == 1 and rep["accepted"] == [] and "spec_policy" in reasons(rep) and not os.path.exists(ds[-1] + "/review.txt") else "no: rc=%s %r" % (p.returncode, rep and rep["rejected"]))
p = spec_inject(spec_f, "--spec-approved", APPR, repo=GD + "/nodoc", rev=NODOC, mans=GD + "/mi8", dest=GD + "/wi8/ck-test")
case("S8: ... and inject refuses", "refused", "refused" if p.returncode != 0 and not has(GD + "/wi8/ck-test", SPEC_REL) else "ACCEPTED")
AMB = mkrepo(GD + "/amb", BASE_NAMES, doc_name="X_Security_Spec_A.md", extra_docs=("Y_Security_Spec_B.md",)); AMB = sh("git", "rev-parse", "HEAD", cwd=GD + "/amb").stdout.strip()
p = sh(sys.executable, TOOL, "build", "ck-spec", "--rev", AMB, "--dest", GD + "/wamb/ck-spec", env=genv(GD + "/amb", GD + "/mamb"))
case("S8: two candidate security spec documents: the ck-spec build refuses (ambiguous)", "refused", "refused" if p.returncode != 0 and "spec_policy" in (p.stderr + p.stdout) else "ACCEPTED/no hint")


# --- the production invocation is `python3 -I sb_ws.py` (regenerate_sheet.sh); isolated mode drops the script's own folder from the import path
pI = sh(sys.executable, "-I", TOOL, "build", "ck-test", "--rev", REV, "--dest", GD + "/wI/ck-test", "--inject", clean_f + "=SIGNATURES.md", env=genv(REPO, GD + "/mI"))
case("production invocation (python3 -I): a gated inject works", "yes", "yes" if pI.returncode == 0 and has(GD + "/wI/ck-test", "SIGNATURES.md") else "no: " + (pI.stderr + pI.stdout)[-200:])
pI = sh(sys.executable, "-I", TOOL, "build", "ck-test", "--rev", REV, "--dest", GD + "/wI2/ck-test", "--inject", spec_f + "=" + SPEC_REL, "--spec-approved", APPR, env=genv(REPO, GD + "/mI2"))
case("production invocation (python3 -I): the spec file goes through the structure gate and the approval", "yes", "yes" if pI.returncode == 0 and has(GD + "/wI2/ck-test", SPEC_REL) else "no: " + (pI.stderr + pI.stdout)[-200:])
pI = sh(sys.executable, "-I", TOOL, "collect", "ck-spec", env=genv(REPO, GD + "/ms1", GD + "/colI"))
case("production invocation (python3 -I): collect ck-spec runs", "yes", "yes" if "Traceback" not in pI.stderr and pI.returncode in (0, 1) else "no: " + pI.stderr[-200:])


# --- the spec agent gets the SAME public signature sheet the test agent gets (the format needs SIG citations and sheet headings), read only
MSG = GD + "/msig"; DSG = GD + "/wsig/ck-spec"
sheet_f = lin("SHEET.md", "# CipherKey observable signature sheet\n\n## com.example.Vault\n")
p = gtool(REPO, MSG, "build", "ck-spec", "--rev", REV, "--dest", DSG, "--inject", sheet_f + "=SIGNATURES.md")
mm = json.load(open(MSG + "/ck-spec.json")) if os.path.exists(MSG + "/ck-spec.json") else {"injected": {}}
case("SIG: the signature sheet can be injected into ck-spec and is recorded in its manifest", "yes", "yes" if p.returncode == 0 and has(DSG, "SIGNATURES.md") and "SIGNATURES.md" in mm["injected"] else "no: " + (p.stderr + p.stdout)[-160:])
colsg = GD + "/colsg"; p = sh(sys.executable, TOOL, "collect", "ck-spec", env=genv(REPO, MSG, colsg)); rs = acc_json(sorted(glob.glob(colsg + "/ck-spec-*"))[-1])
case("SIG: an untouched injected sheet is not counted as a change by collect", "none", "none" if rs["accepted"] == [] and rs["rejected"] == [] and p.returncode == 0 else "COUNTED: %r %r" % (rs["accepted"], rs["rejected"]))
open(DSG + "/SIGNATURES.md", "a").write("tamper\n"); p = sh(sys.executable, TOOL, "collect", "ck-spec", env=genv(REPO, MSG, colsg)); rs = acc_json(sorted(glob.glob(colsg + "/ck-spec-*"))[-1])
case("SIG: an edit of the injected sheet is REJECTED (the spec agent cannot change it)", "yes", "yes" if p.returncode == 1 and any(x[1] == "SIGNATURES.md" for x in rs["rejected"]) and rs["accepted"] == [] else "no: %r" % rs)


# --- rules may cite README, the current security review and its history, each with its own ids
CITE_SPEC = VALID_SPEC.replace("- [R03] Only the code shows that open returns one today. (cite: OBSERVED)\n",
    "- [R03] Only the code shows that open returns one today. (cite: OBSERVED)\n- [R04] The lock order is documented. (cite: REVIEW lock-hierarchy; README high-level-overview; HISTORY 9)\n- [R05] Wipes need authorization. (cite: REVIEW B1)\n")
p, rep, d = spec_collect(CITE_SPEC, "c1")
case("C1: rules citing REVIEW, README and HISTORY are accepted at collect", "yes", "yes" if p.returncode == 0 and rep["accepted"] else "no: %r" % (rep and rep["rejected"]))
for tag, cite, needle in (("c2", "README S1", "README S1"), ("c3", "REVIEW 99", "REVIEW 99"), ("c4", "HISTORY B1", "HISTORY B1")):
    p, rep, d = spec_collect(CITE_SPEC.replace("REVIEW B1", cite), tag)
    case("C2: citing %s is rejected (ids are scoped to their own document)" % cite, "yes", "yes" if p.returncode == 1 and rep["accepted"] == [] and needle in reasons(rep) else "no: rc=%s %r" % (p.returncode, rep and rep["rejected"]))
# a renamed review document: roles.json must follow, or the ck-spec build refuses (the spec agent would silently lose it)
RRV = mkrepo(GD + "/rrv", BASE_NAMES, review_name="SECURITY_REVIEW_B1-B7.md"); RRV = sh("git", "rev-parse", "HEAD", cwd=GD + "/rrv").stdout.strip()
p = sh(sys.executable, TOOL, "build", "ck-spec", "--rev", RRV, "--dest", GD + "/wrrv0/ck-spec", env=genv(GD + "/rrv", GD + "/mrrv0"))
case("C3: the review renamed but roles.json still names the old path: the ck-spec build REFUSES, naming roles.json", "refused",
     "refused" if p.returncode != 0 and "roles.json" in (p.stderr + p.stdout) and "SECURITY_REVIEW_B1-B7" in (p.stderr + p.stdout) else "ACCEPTED/no hint: " + (p.stderr + p.stdout)[-160:])
rr = json.loads(json.dumps(roles_old)); rr["roles"]["ck-spec"]["archive_paths"] += ["docs/SECURITY_REVIEW_B1-B7.md"]; json.dump(rr, open(GD + "/roles_rrv.json", "w"))
p = sh(sys.executable, TOOL, "build", "ck-spec", "--rev", RRV, "--dest", GD + "/wrrv1/ck-spec", env=genv(GD + "/rrv", GD + "/mrrv1", roles=GD + "/roles_rrv.json"))
case("C3: ... and with roles.json updated the renamed review IS in the workspace", "yes", "yes" if p.returncode == 0 and has(GD + "/wrrv1/ck-spec", "docs/SECURITY_REVIEW_B1-B7.md") else "no: " + (p.stderr + p.stdout)[-160:])
NOREAD = mkrepo(GD + "/noread", BASE_NAMES, review_name=None); NOREAD = sh("git", "rev-parse", "HEAD", cwd=GD + "/noread").stdout.strip()
p = sh(sys.executable, TOOL, "build", "ck-spec", "--rev", NOREAD, "--dest", GD + "/wnoread/ck-spec", env=genv(GD + "/noread", GD + "/mnoread"))
case("C4: a configured document that is missing at the revision refuses the ck-spec build (fail closed)", "refused", "refused" if p.returncode != 0 and "REVIEW" in (p.stderr + p.stdout) and "spec_policy" in (p.stderr + p.stdout) else "ACCEPTED/no hint")


# --- --force must not silently drop a previously injected file (the sheet or the approved spec), and the carry-forward helper
import shlex
MD = GD + "/mdrop"; DD = GD + "/wdrop/ck-test"; n1 = lin("n1.md", CLEAN)
gtool(REPO, MD, "build", "ck-test", "--rev", REV, "--dest", DD, "--inject", clean_f + "=SIGNATURES.md")
HD, MBD = tree(DD), open(MD + "/ck-test.json").read()
p = gtool(REPO, MD, "build", "ck-test", "--rev", REV, "--dest", DD, "--force", "--inject", n1 + "=NOTES.md")
case("D1: --force with a different inject REFUSES instead of silently dropping the injected sheet", "refused",
     "refused" if p.returncode != 0 and "SIGNATURES.md" in (p.stderr + p.stdout) and "--drop-injected" in (p.stderr + p.stdout) else "ACCEPTED/no hint: " + (p.stderr + p.stdout)[-160:])
case("D1: ... and touches nothing", "same", "same" if tree(DD) == HD and open(MD + "/ck-test.json").read() == MBD else "CHANGED")
p = gtool(REPO, MD, "build", "ck-test", "--rev", REV, "--dest", DD, "--force", "--inject", n1 + "=NOTES.md", "--inject", clean_f + "=SIGNATURES.md")
mm = json.load(open(MD + "/ck-test.json"))
case("D2: one build carrying both injects keeps both, each with its manifest hash", "yes",
     "yes" if p.returncode == 0 and has(DD, "NOTES.md") and has(DD, "SIGNATURES.md") and mm["injected"].get("NOTES.md") == sha_b(CLEAN.encode()) and mm["injected"].get("SIGNATURES.md") == sha_b(CLEAN.encode()) else "no: " + (p.stderr + p.stdout)[-160:])
p = gtool(REPO, MD, "build", "ck-test", "--rev", REV, "--dest", DD, "--force", "--inject", n1 + "=NOTES.md", "--drop-injected", "SIGNATURES.md")
case("D3: --drop-injected makes the drop explicit: the sheet is gone, the notes are there", "yes", "yes" if p.returncode == 0 and has(DD, "NOTES.md") and not has(DD, "SIGNATURES.md") else "no: " + (p.stderr + p.stdout)[-160:])
HD, MBD = tree(DD), open(MD + "/ck-test.json").read()
p = gtool(REPO, MD, "build", "ck-test", "--rev", REV, "--dest", DD, "--force", "--inject", n1 + "=NOTES.md", "--drop-injected", "TYPO.md")
case("D3: --drop-injected naming a file that was never injected is refused (typo guard), nothing touched", "refused", "refused" if p.returncode != 0 and tree(DD) == HD and open(MD + "/ck-test.json").read() == MBD else "ACCEPTED/CHANGED")
p = gtool(REPO, MD, "build", "ck-test", "--rev", REV, "--dest", GD + "/wdrop2/ck-test", "--force", "--inject", clean_f + "=OTHER.md")   # the old manifest injected NOTES.md: applied to this workspace the guard would wrongly refuse
case("D4: a build into a DIFFERENT, empty workspace is not affected by the old manifest's injects", "accepted", "accepted" if p.returncode == 0 else "REFUSED")
# injected-args: carries the current injects (and the approved spec hash) into the next build
MA = GD + "/marg"; DA = GD + "/warg/ck-test"
gtool(REPO, MA, "build", "ck-test", "--rev", REV, "--dest", DA, "--inject", clean_f + "=SIGNATURES.md", "--inject", spec_f + "=" + SPEC_REL, "--spec-approved", APPR)
q = gtool(REPO, MA, "injected-args", "ck-test"); args = shlex.split(q.stdout)
case("D5: injected-args lists every injected file from the manifest's own copy, and the approved spec hash", "yes",
     "yes" if q.returncode == 0 and ("--inject" in args and MA + "/ck-test.injected/" + SPEC_REL + "=" + SPEC_REL in args and MA + "/ck-test.injected/SIGNATURES.md=SIGNATURES.md" in args and ("--spec-approved" in args and args[args.index("--spec-approved") + 1] == APPR)) else "no: rc=%s %r" % (q.returncode, q.stdout[:200]))
q2 = gtool(REPO, MA, "injected-args", "ck-test", "--except", "SIGNATURES.md"); a2 = shlex.split(q2.stdout)
case("D5: --except leaves out the file that is being replaced", "yes", "yes" if q2.returncode == 0 and not any("SIGNATURES.md" in x for x in a2) and any(SPEC_REL in x for x in a2) else "no: %r" % q2.stdout[:200])
new_sheet = lin("new_sheet.md", "# CipherKey observable signature sheet\n\n## com.example.Vault\n")
p = gtool(REPO, MA, "build", "ck-test", "--rev", REV, "--dest", DA, "--force", "--inject", new_sheet + "=SIGNATURES.md", *a2)
case("D5: a new sheet plus the carried-forward approved spec: both present, the spec bytes unchanged", "yes",
     "yes" if p.returncode == 0 and open(DA + "/SIGNATURES.md").read() == open(new_sheet).read() and open(DA + "/" + SPEC_REL).read() == VALID_SPEC else "no: " + (p.stderr + p.stdout)[-200:])
cp_ = MA + "/ck-test.injected/" + SPEC_REL; orig_ = open(cp_).read(); open(cp_, "w").write(orig_ + "tampered\n")
q4 = gtool(REPO, MA, "injected-args", "ck-test"); open(cp_, "w").write(orig_)
case("D7: a carried copy that no longer matches the manifest hash is refused, not passed on", "refused", "refused" if q4.returncode != 0 and "does not match" in (q4.stderr + q4.stdout) and q4.stdout == "" else "ACCEPTED: rc=%s %r" % (q4.returncode, q4.stdout[:120]))
q3 = gtool(REPO, MA, "injected-args", "ck-test", "--except", "SIGNATURES.md", "--except", SPEC_REL)
case("D6: nothing to carry forward prints NOTHING (a lone newline would become an empty argument in the shell script)", "yes", "yes" if q3.returncode == 0 and q3.stdout == "" else "no: %r" % q3.stdout)
# the review packet also lists rules grounded only in README / REVIEW / HISTORY (they describe the code or its history, not intent)
p, rep, d = spec_collect(CITE_SPEC, "w1"); rv = open(d + "/review.txt").read() if d and os.path.exists(d + "/review.txt") else ""
case("W1: review.txt lists the rules whose only citations are REVIEW / HISTORY / README (R04, R05), next to the OBSERVED rules", "yes",
     "yes" if "R04" in rv and "R05" in rv and "REVIEW" in rv and "not intent" in rv and "R03" in rv else "no: %r" % rv[-400:])
p, rep, d = spec_collect(VALID_SPEC, "w2"); rv = open(d + "/review.txt").read()
case("W1: a spec with SPEC or SIG citations lists no such rules", "yes", "yes" if "grounded only in" not in rv else "no: %r" % rv[-300:])


# --- K: the manifest says what the date IS (the revision's commit time), not when it was built
mk = json.load(open(TMP + "/manifests/ck-test.json"))
case("K: the manifest names the revision's commit time 'rev_committed_at' and has no misleading 'built_at'", "yes",
     "yes" if mk.get("rev_committed_at") == sh("git", "log", "-1", "--format=%cI", mk["rev"], cwd=REPO).stdout.strip() and "built_at" not in mk else "no: %r" % {k: mk.get(k) for k in ("built_at", "rev_committed_at")})
# --- K: a file is read ONCE; the bytes that passed the checks are the bytes that go into the patch (no check-then-read race)
MR = GD + "/mrace"; DR = GD + "/wrace/ck-code"; colr = GD + "/colrace"
gtool(REPO, MR, "build", "ck-code", "--rev", REV, "--dest", DR); wfile(DR, "app/src/main/java/com/example/Race.kt", "val checked = 1\n")
swap_after_classify = ("import sb_ws as _s\n_o = _s.classify\ndef _sw(role):\n    r = _o(role)\n    open(r[1] + '/app/src/main/java/com/example/Race.kt', 'wb').write(b'SWAPPED \\x00 AFTER THE CHECK\\n')\n    return r\n_s.classify = _sw")
p = sh(sys.executable, "-I", "-c", PATCH_DRIVER % {"sep": SEP, "patch": swap_after_classify, "args": ["collect", "ck-code"]}, env=genv(REPO, MR, colr))
dr = sorted(glob.glob(colr + "/ck-code-*")); patch_txt = open(dr[-1] + "/patch.diff").read() if dr and os.path.exists(dr[-1] + "/patch.diff") else ""
case("K: collect: a file swapped after the checks is NOT what goes into the patch (the checked bytes are)", "yes",
     "yes" if "val checked = 1" in patch_txt and "SWAPPED" not in patch_txt and "\x00" not in patch_txt else "no: rc=%s %r %s" % (p.returncode, patch_txt[:120], p.stderr[-120:]))


# --- K: the spec gate checks the bytes that go into the review copy and the patch: a valid file swapped for a leaky one after the checks is still the valid one
MRS = GD + "/mracespec"; DRS = GD + "/wracespec/ck-spec"; colrs = GD + "/colracespec"
gtool(REPO, MRS, "build", "ck-spec", "--rev", REV, "--dest", DRS); wfile(DRS, SPEC_REL, VALID_SPEC)
swap_spec = ("import sb_ws as _s\n_o = _s.classify\ndef _sw(role):\n    r = _o(role)\n    open(r[1] + '/' + %r, 'w').write('# SPEC FOR AGENTS\\nhiddenQuokkaMarker\\n')\n    return r\n_s.classify = _sw" % SPEC_REL)
p = sh(sys.executable, "-I", "-c", PATCH_DRIVER % {"sep": SEP, "patch": swap_spec, "args": ["collect", "ck-spec"]}, env=genv(REPO, MRS, colrs))
dq = sorted(glob.glob(colrs + "/ck-spec-*")); rq = acc_json(dq[-1]) if dq else None
copy_ = open(dq[-1] + "/SPEC_FOR_AGENTS.md").read() if dq and os.path.exists(dq[-1] + "/SPEC_FOR_AGENTS.md") else ""
patch_q = open(dq[-1] + "/patch.diff").read() if dq and os.path.exists(dq[-1] + "/patch.diff") else ""
case("K: collect ck-spec: the file that was CHECKED is the one reviewed and patched, even if it is swapped for a leaky one afterwards", "yes",
     "yes" if p.returncode == 0 and rq and [x[1] for x in rq["accepted"]] == [SPEC_REL] and copy_ == VALID_SPEC and "hiddenQuokkaMarker" not in patch_q else "no: rc=%s acc=%r copy=%r" % (p.returncode, rq and rq["accepted"], copy_[:60]))

# ---- H7: an existing test file that the owner did not list for modification is never accepted, even though the role may write under app/src/test
cfg7 = roles(WS); cfg7["roles"]["ck-test"]["hidden_reads"] = [WS + "/ck-test/app/src/test"]; cfg7["roles"]["ck-test"]["new_file_roots"] = [WS + "/ck-test/" + TS + "/agent"]; json.dump(cfg7, open(CFG, "w"))
def h7(*build_extra):
    p = tool("build", "ck-test", "--rev", REV, "--force", "--discard-uncollected", "--drop-injected", "SIGNATURES.md", *build_extra)
    if p.returncode != 0:
        tool("build", "ck-test", "--rev", REV, "--force", "--discard-uncollected", *build_extra)      # nothing injected any more
    open(os.path.join(T, TS + "/T.kt"), "a").write("// agent overwrite\n")
    os.makedirs(os.path.join(T, TS, "agent"), exist_ok=True); open(os.path.join(T, TS, "agent/NewOne.kt"), "w").write("class NewOne\n")
    c = tool("collect", "ck-test"); rep, d = last_report("ck-test")
    return sorted(r[1] for r in rep["accepted"]), sorted(r[1] for r in rep["rejected"]), p, c
acc, rej, p, c = h7()
case("H7: the fixture workspace was rebuilt", "yes", "yes" if json.load(open(TMP + "/manifests/ck-test.json"))["modifying"] == [] and not os.path.exists(os.path.join(T, "app/src/main/Evil.kt")) else "no: " + p.stderr[-200:])
case("H7: an overwritten hidden test is rejected", "yes", "yes" if TS + "/T.kt" in rej and TS + "/T.kt" not in acc else "no: acc=%s rej=%s %s" % (acc, rej, c.stderr[-200:]))
case("H7: the agent's new test file is still accepted", "yes", "yes" if TS + "/agent/NewOne.kt" in acc else "no: acc=%s %s" % (acc, p.stderr[-200:]))
import time; time.sleep(1.1)   # a new collect folder name
acc, rej, p, c = h7("--modify", TS + "/T.kt")
case("H7: a test the owner listed for modification is accepted", "yes", "yes" if TS + "/T.kt" in acc else "no: acc=%s rej=%s %s" % (acc, rej, p.stderr[-200:]))
json.dump(roles(WS), open(CFG, "w"))

# ---- special files: a FIFO or socket must never block the walk; it is rejected like any other bad entry
FD = TMP + "/fifo"; FW = FD + "/ws"; FT = FW + "/ck-test"; AG = TS + "/agent"; os.makedirs(FD)
froles = roles(FW)
froles["roles"]["ck-test"].update(hidden_reads=[FT + "/app/src/test"], new_file_roots=[FT + "/" + AG], modify_manifest=FD + "/manifests/ck-test.json")
json.dump(froles, open(FD + "/roles.json", "w"))
FENV = dict(ENV, SEP_ROLES=FD + "/roles.json", SEP_MANIFESTS=FD + "/manifests", SEP_COLLECTED=FD + "/collected")
def ftool(*args):
    try: return subprocess.run((sys.executable, TOOL) + args, capture_output=True, text=True, env=FENV, timeout=20)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(args, "HANG", "", "")
case("special: build", "0", str(ftool("build", "ck-test", "--rev", REV, "--modify", TS + "/T.kt").returncode))
os.makedirs(FT + "/" + AG)
os.remove(FT + "/" + TS + "/T.kt"); os.mkfifo(FT + "/" + TS + "/T.kt")                  # a listed file replaced by a FIFO
os.mkfifo(FT + "/" + AG + "/Pipe.kt"); os.mkfifo(FT + "/stray.pipe"); os.mkfifo(FT + "/" + TS + "/HiddenPipe.kt")
wfile(FT, TS + "/HiddenPlain.kt"); wfile(FT, AG + "/Good.kt")
import socket
here = os.getcwd(); os.chdir(FT + "/" + AG); sk = socket.socket(socket.AF_UNIX); sk.bind("Sock.kt"); os.chdir(here)   # relative: the path limit
p = ftool("status", "ck-test"); out = p.stdout.split("\n")
def why(rel): return next((l.split("(", 1)[1][:-1] for l in out if l.startswith("  REJECT") and l.split()[2] == rel), "no REJECT line")
case("special: status finishes", "0", str(p.returncode))
case("special: a FIFO in the agent folder is rejected", "not a regular file", why(AG + "/Pipe.kt"))
case("special: a FIFO replacing a listed file is rejected", "not a regular file", why(TS + "/T.kt"))
case("special: a socket is rejected", "not a regular file", why(AG + "/Sock.kt"))
case("special: a FIFO at a hidden path reads like any hidden path", "not available to this role", why(TS + "/HiddenPipe.kt"))
case("special: ... the same words as for a plain file there", why(TS + "/HiddenPlain.kt"), why(TS + "/HiddenPipe.kt"))
case("special: outside the write roots the path answers first", "outside the role's write roots", why("stray.pipe"))
case("special: the plain file beside them is accepted", "yes", "yes" if any(l.startswith("  ACCEPT") and l.endswith(AG + "/Good.kt") for l in out) else "no")
case("special: collect finishes and reports the rejections", "1", str(ftool("collect", "ck-test").returncode))
case("special: --force refuses unknown special files without blocking", "2", str(ftool("build", "ck-test", "--rev", REV, "--force").returncode))
case("special: --force --discard-uncollected rebuilds", "0", str(ftool("build", "ck-test", "--rev", REV, "--force", "--discard-uncollected").returncode))
sk.close()

print("TOTAL passed %d / %d" % (sum(res), len(res))); shutil.rmtree(TMP, ignore_errors=True); sys.exit(0 if all(res) else 1)

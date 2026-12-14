#!/usr/bin/env python3
"""Offline test of runner/ck_run.py with a STUB in place of Gradle (CK_RUN_STUB), on a throw-away git repo and temp dirs.
The stub records what the scratch tree looked like and writes a fake Gradle log and result XML containing leaks that the
filter must remove. Nothing touches ~/agent-ws, the real manifests, the build disk or the CipherKey repository."""
import json, os, re, subprocess, sys, tempfile, shutil, hashlib, glob

SEP = os.path.dirname(os.path.abspath(__file__)); RUNNER = SEP + "/runner/ck_run.py"
TMP = tempfile.mkdtemp(prefix="ckrun_test_"); REPO = TMP + "/repo"; WS = TMP + "/ws"; Mdir = TMP + "/M"; res = []
os.makedirs(Mdir)

def sh(*cmd, cwd=None, env=None): return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
def wfile(base, rel, text="x\n"):
    p = os.path.join(base, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text); return p
def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-76s expect=%s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))

TS = "app/src/test/java/com/example"; MS = "app/src/main/java/com/example"
os.makedirs(REPO); sh("git", "init", "-q", cwd=REPO); sh("git", "config", "user.email", "t@t", cwd=REPO); sh("git", "config", "user.name", "t", cwd=REPO)
for rel in ("build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew", "app/build.gradle.kts", MS + "/A.kt", TS + "/T.kt",
            TS + "/CipherKeyImeServiceTest.kt", "docs/History.md", "README.md", "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md",
            "docs/SECURITY_REVIEW_B1-B6.md", "docs/SECURITY_REVIEW_HISTORY_B1-B6.md"):   # the spec agent's cited documents (sb_ws refuses a ck-spec build without them)
    wfile(REPO, rel, "// %s\n" % rel)
MUT = MS + "/Mut.kt"; OTH = MS + "/Other.kt"
wfile(REPO, MUT, "fun f() = 1\nval dup = 2\nval dup2 = 2\nfun g() = 1 + 1\n"); wfile(REPO, OTH, "class Other\nval k = 5\nval aaa = 1\n")
sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "base", cwd=REPO); REV = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()

def roles(ws):
    def r(name, wr, deny, ap):
        return {"workspace": ws + "/" + name, "archive_paths": ap, "tools": ["Read"], "read_roots": [ws + "/" + name], "write_roots": [ws + "/" + name + "/" + x for x in wr],
                "deny": [ws + "/" + name + "/" + x for x in deny], "deny_write": [], "bash_forms": []}
    B = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew", "app/build.gradle.kts"]
    return {"roles": {"ck-test": r("ck-test", ["app/src/test"], [TS + "/CipherKeyImeServiceTest.kt"], ["app/src/test"] + B), "ck-code": r("ck-code", ["app/src/main"], ["app/src/test"], ["app/src/main"] + B),
                      "ck-mutant": r("ck-mutant", ["mutants/MUTANTS.json"], ["app/src/test"], ["app/src/main"] + B),
                      "ck-spec": r("ck-spec", ["spec/SPEC_FOR_AGENTS.md"], [], ["app/src/main", "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", "README.md", "docs/SECURITY_REVIEW_B1-B6.md", "docs/SECURITY_REVIEW_HISTORY_B1-B6.md"] + B)}}
CFG = TMP + "/roles.json"; json.dump(roles(WS), open(CFG, "w"))

# the stub: records the scratch tree, writes a fake log and fake result XML with leaks the filter must remove
STUB = TMP + "/stub.py"
STUB_SRC = r"""#!/usr/bin/env python3
import sys, os, json, glob
role, cmd, cls, scratch, M = sys.argv[1:6]
name = os.path.basename(scratch); rec = {"role": role, "cmd": cmd, "cls": cls}
rec["files"] = sorted(os.path.relpath(os.path.join(a, f), scratch) for a, _, fs in os.walk(scratch) for f in fs)
tpath = os.path.join(scratch, "@TS@/T.kt")
rec["T"] = open(tpath).read() if os.path.exists(tpath) else None
mp = os.path.join(scratch, "@MS@/Mut.kt"); rec["Mut"] = open(mp).read() if os.path.exists(mp) else None
rec["build"] = open(os.path.join(scratch, "app/build.gradle.kts")).read()
rec["dirs"] = sorted(os.path.relpath(os.path.join(a, d), scratch) for a, ds, _ in os.walk(scratch) for d in ds)
rec["guard_dirs_during_build"] = sorted(glob.glob(os.path.join(M, "ckguard_*")))   # the redaction lists must not exist while the separated build runs
rec["scratch_mode"] = oct(os.stat(scratch).st_mode & 0o7777)
json.dump(rec, open(os.environ["STUB_RECORD"], "w"))
if os.environ.get("STUB_BY_CLASS"):    # H8: behave like Gradle's *.<Class> filter: a result only when that class's source is in the tree
    found = glob.glob(os.path.join(scratch, "app/src/test", "**", cls + ".kt"), recursive=True)
    open(os.path.join(M, "build-" + name + ".log"), "w").write("BUILD SUCCESSFUL in 3s\n" if found else "BUILD FAILED in 3s\n")
    if found:
        d = os.path.join(M, "results", name); os.makedirs(d, exist_ok=True)
        open(d + "/TEST-com.example." + cls + ".xml", "w").write('<testsuite tests="1" failures="1"><testcase name="revealingMethodName" classname="com.example.' + cls + '"><failure message="m"/></testcase></testsuite>')
    sys.exit(0 if found else 1)
mode = os.environ.get("STUB_MODE", "fail")
log = []
if mode == "fail":
    log += ["e: file://" + scratch + "/@TS@/T.kt:12:5 Cannot access 'secretField': it is private in 'SecureVaultRepository'",
            "e: file://" + scratch + "/@MS@/A.kt:3:1 production problem mentionsPrivateName",
            "e: " + scratch + "/@TS@/T.kt:20:1 Unresolved reference 'foo'",
            "e: " + scratch + "/@TS@/T.kt:30:1 Type mismatch: inferred type is SecureVaultRepository but Foo was expected",
            "e: " + scratch + "/@TS@/T.kt:40:1 Unresolved reference 'sneakyword'", "BUILD FAILED in 3s"]
    if os.environ.get("STUB_EXTRA"):       # the real-lists cases at the end of test_ck_run.py
        log[-1:-1] = ["e: " + scratch + "/@TS@/T.kt:50:1 Unresolved reference 'publicOp03'",
                      "e: " + scratch + "/@TS@/T.kt:51:1 Unresolved reference 'hiddenStep03'",
                      "e: " + scratch + "/@TS@/T.kt:52:1 Unresolved reference 'laterPublicOp'"]
else:
    log += ["BUILD SUCCESSFUL in 3s"]
logname = ("compile-" if cmd == "compile" else "build-") + name + ".log"
open(os.path.join(M, logname), "w").write("\n".join(log) + "\n")
if role == "ck-mutant" and mode == "fail":     # the production diagnostic comes after the leaky test diagnostics already in the log
    open(os.path.join(M, "compile-" + name + ".log"), "a").write("e: file://" + scratch + "/@MS@/A.kt:3:1 main-source error\n")
if role == "ck-code" and mode == "fail":
    open(os.path.join(M, "compile-" + name + ".log"), "w").write("e: file://" + scratch + "/@MS@/A.kt:3:1 main-source error\nBUILD FAILED\n")
if cmd != "compile":
    d = os.path.join(M, "results", name); os.makedirs(d, exist_ok=True)
    xml = '<?xml version="1.0"?><testsuite name="com.example.T" tests="2" failures="FAILS">' \
          '<testcase name="passes" classname="com.example.T" time="0.1"/>' \
          '<testcase name="breaks" classname="com.example.T" time="0.1"><failure message="expected:&lt;1&gt; but was:&lt;2&gt;" type="java.lang.AssertionError">' \
          'java.lang.AssertionError: expected:&lt;1&gt; but was:&lt;2&gt;\n' \
          '\tat com.example.SecureVaultRepository.privateWork(SecureVaultRepository.kt:777)\n' \
          '\tat com.example.T.breaks(T.kt:42)\n' \
          '\tat org.junit.Assert.fail(Assert.java:89)\n' \
          'Caused by: java.lang.IllegalStateException: Failed to persist telemetry\n' \
          'Caused by: java.lang.RuntimeException: sneakyword escaped\n' \
          '\tat com.example.StrongBoxKeyStoreManager.recordProtectionStatus(StrongBoxKeyStoreManager.kt:401)\n' \
          '</failure><system-out>SECRET-PRODUCTION-LOG-LINE</system-out></testcase></testsuite>'
    open(d + "/TEST-com.example.T.xml", "w").write(xml.replace("FAILS", "1" if mode == "fail" else "0"))
if os.environ.get("STUB_PLANT") and cmd != "compile":   # H1: a result "file" that is really a link to an owner file
    os.symlink(os.environ["STUB_PLANT"], os.path.join(M, "results", name, "TEST-zz.xml"))
sys.exit(1 if mode == "fail" else 0)
"""
open(STUB, "w").write(STUB_SRC.replace("@TS@", TS).replace("@MS@", MS))
os.chmod(STUB, 0o755)

ENV0 = dict(os.environ, SEP_ROLES=CFG, SEP_GIT_DIR=REPO + "/.git", SEP_MANIFESTS=TMP + "/manifests", SEP_COLLECTED=TMP + "/collected", SEP_WS_ANY_DEST="1",
            CK_RUN_M=Mdir, CK_RUN_RUNS=TMP + "/runs", SB_LOCK_DIR=TMP + "/lock", CK_RUN_STUB=STUB, STUB_RECORD=TMP + "/record.json", PYTHONDONTWRITEBYTECODE="1")
def tool(*a, **kw): return sh(sys.executable, SEP + "/sb_ws.py", *a, env=ENV0)
def run(*a, mode="fail"): return sh(sys.executable, "-I", RUNNER, *a, env=dict(ENV0, STUB_MODE=mode))   # -I: the production invocation (ck_run.sh)
LISTS_DENY = ["SecureVaultRepository", "secretField", "recordProtectionStatus", "StrongBoxKeyStoreManager", "telemetry"] + ["denyFiller%02d" % i for i in range(20)]
LISTS_DRIVER = r"""
import sys, os, json
sys.path.insert(0, %(runner)r); sys.path.insert(0, %(sep)r)
import redact
DENY = %(deny)r
def fake_build_lists(rev, git_dir, work):                      # stands in for the generators, which the small fixture cannot satisfy (review item Advisor 5)
    open(os.path.join(work, "forbidden.json"), "w").write(json.dumps({"tokens": [{"token": t} for t in DENY + ["sneakyword"]]}))   # leakcheck runs for real on this; "sneakyword" is forbidden but NOT in the deny set, so only leakcheck can stop it
    return {"T", "Foo", "expected", "but", "was", "Type", "mismatch", "inferred", "type", "is", "Unresolved", "reference"}, {"com.example.T"}, set(DENY)
redact.build_lists = fake_build_lists
import ck_run
sys.argv = ["ck_run.py"] + %(args)r
ck_run.main()
"""
def run_lists(*a, mode="fail"):
    """The production main() with real-shaped redaction lists: the success path of the redaction wiring (compile diagnostics and test results)."""
    code = LISTS_DRIVER % {"runner": os.path.dirname(RUNNER), "sep": SEP, "deny": LISTS_DENY, "args": list(a)}
    return sh(sys.executable, "-I", "-c", code, env=dict(ENV0, STUB_MODE=mode))
for r in ("ck-test", "ck-code", "ck-spec", "ck-mutant"): assert tool("build", r, "--rev", REV).returncode == 0

def tree_hash(d): return hashlib.sha256(json.dumps(sorted((os.path.relpath(os.path.join(a, f), d), hashlib.sha256(open(os.path.join(a, f), "rb").read()).hexdigest()) for a, _, fs in os.walk(d) for f in fs)).encode()).hexdigest()
head0 = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout; refs0 = sh("git", "for-each-ref", cwd=REPO).stdout; ws0 = tree_hash(WS + "/ck-test")

# --- argument validation
for args, name in ((["ck-test", "test", "A.B"], "class with a dot"), (["ck-test", "test", "A B"], "class with a space"), (["ck-test", "test"], "test without a class"),
                   (["ck-test", "test", "../x"], "class '../x'"), (["ck-code", "test", "T"], "ck-code test"), (["ck-spec", "compile"], "ck-spec"), (["ck-test", "compile", "x"], "compile with an extra arg"),
                   (["nobody", "compile"], "unknown role"), ([], "no args"), (["ck-test", "mutate", "T"], "mutate")):
    case("refused: %s" % name, "2", str(run(*args).returncode))

# --- ck-test: the agent's change is overlaid, rejected changes are not
wfile(WS + "/ck-test", TS + "/T.kt", "// agent edit\nclass T { fun breaks() {} }\n"); wfile(WS + "/ck-test", TS + "/New.kt", "class New\n")
open(WS + "/ck-test/app/build.gradle.kts", "a").write("// tamper\n"); open(WS + "/ck-test/" + TS + "/CipherKeyImeServiceTest.kt", "a").write("// tamper\n")
p = run("ck-test", "test", "T"); rec = json.load(open(TMP + "/record.json")); out = p.stdout
case("ck-test: build failed -> exit 1", "1", str(p.returncode))
case("the redaction work folder (full forbidden list) does not exist while the separated build runs", "none", "none" if rec["guard_dirs_during_build"] == [] else "EXISTS: %r" % rec["guard_dirs_during_build"])
case("scratch tree holds the production code", "yes", "yes" if MS + "/A.kt" in rec["files"] else "no")
case("scratch tree has no .git", "yes", "yes" if not any(f.startswith(".git") for f in rec["files"]) else "no")
case("the agent's accepted edit is in the scratch tree", "yes", "yes" if rec["T"] and "agent edit" in rec["T"] and TS + "/New.kt" in rec["files"] else "no")
case("a tampered build file is NOT applied (scratch has the git version)", "yes", "yes" if "tamper" not in rec["build"] else "no")
case("a tampered reserved test file is NOT applied and, being reserved, is not in the build tree (H8)", "yes", "yes" if "tamper" not in open(TMP + "/record.json").read() and TS + "/CipherKeyImeServiceTest.kt" not in rec["files"] and TS + "/T.kt" in rec["files"] and MS + "/A.kt" in rec["files"] else "no")
case("the output names the 2 rejected changes", "2", str(out.count("  rejected: ")))
# Item E (spec change, for owner sign-off): test-file diagnostic MESSAGES are now redacted like test-result messages, and withheld when the
# lists cannot be built (this fixture is too small to build them). Old expectations asserted the unredacted message ("member is not accessible" via
# mask() only, and "Unresolved reference 'foo'" verbatim). The masking and pass-through behaviour with real lists is covered in test_ck_diag.py.
case("output: test-file diagnostic location is shown, message withheld (fail closed, lists too small)", "yes", "yes" if "app/src/test/java/com/example/T.kt:12:5 message withheld (redaction lists unavailable)" in out and "secretField" not in out and "SecureVaultRepository'" not in out else "no")
case("output: unresolved reference in a test file is withheld too (fail closed)", "yes", "yes" if "app/src/test/java/com/example/T.kt:20:1 message withheld (redaction lists unavailable)" in out and "Unresolved reference" not in out else "no")
for leak in ("secretField", "SecureVaultRepository", "StrongBoxKeyStoreManager", "A.kt", "mentionsPrivateName", "SECRET-PRODUCTION-LOG-LINE", "777", ":401", "Assert.java", "scratch", "ckrun-"):
    case("output has no leak: %s" % leak, "absent", "absent" if leak not in out else "LEAKED")
case("output says 1 diagnostic in files you cannot see was omitted", "yes", "yes" if "1 diagnostic(s) in files you cannot see were omitted" in out else "no")
# The stub fixture repo is too small to build redaction lists, so the runner must FAIL CLOSED: the message is withheld.
case("output: failing test name is shown, message withheld (fail closed, lists too small)", "yes", "yes" if "FAIL T > breaks: message withheld (redaction lists unavailable)" in out and "expected:<1>" not in out else "no")
case("output: the test-file frame is kept", "yes", "yes" if "at: T.kt:42" in out else "no")
case("output: 3 frames from other files omitted", "yes", "yes" if "omitted frames: 3" in out else "no")
case("output: cause message withheld too (fail closed)", "yes", "yes" if "causes: message withheld" in out and "Failed to persist telemetry" not in out else "no")
case("output: counts", "yes", "yes" if "TESTS: run 2, failed 1, skipped 0" in out else "no")
case("scratch tree is deleted afterwards", "none", "none" if not glob.glob(Mdir + "/ck-run/*") else "LEFT")
case("no log or results folder left on the build disk", "none", "none" if not glob.glob(Mdir + "/compile-*.log") and not glob.glob(Mdir + "/build-*.log") and not glob.glob(Mdir + "/results/*") else "LEFT")
rd = sorted(glob.glob(TMP + "/runs/ck-test-*")); case("raw run record saved outside the agent's reach", "yes", "yes" if rd and os.path.exists(rd[-1] + "/record.json") and glob.glob(rd[-1] + "/results/*.xml") else "no")
case("the raw copy keeps the unfiltered XML (coordinator only)", "yes", "yes" if "SECRET-PRODUCTION-LOG-LINE" in open(glob.glob(rd[-1] + "/results/*.xml")[0]).read() else "no")
case("the workspace was not modified by the run", "yes", "yes" if tree_hash(WS + "/ck-test") != ws0 else "no (only our own edits)")
p = run("ck-test", "test", "T", mode="pass"); case("passing run -> exit 0", "0", str(p.returncode))
case("passing run reports SUCCESSFUL", "yes", "yes" if "BUILD SUCCESSFUL" in p.stdout else "no")
p = run("ck-test", "compile"); rec = json.load(open(TMP + "/record.json")); case("compile: the redaction work folder does not exist while the separated build runs", "none", "none" if rec["guard_dirs_during_build"] == [] else "EXISTS")
case("compile: failure shows only test-file diagnostics, no test counts", "yes", "yes" if "TESTS:" not in p.stdout and "A.kt" not in p.stdout and "app/src/test/java/com/example/T.kt:12:5" in p.stdout else "no")
case("14 compile: with no redaction lists (small fixture) the test diagnostic text is withheld, its location is shown", "yes", "yes" if "app/src/test/java/com/example/T.kt:20:1 message withheld (redaction lists unavailable)" in p.stdout and "Unresolved reference" not in p.stdout and "secretField" not in p.stdout else "no")
case("14 compile: the runner says the lists were unavailable", "yes", "yes" if "(redaction lists unavailable:" in p.stdout else "no")
case("14 compile: no redaction work folder is left on the build disk", "none", "none" if not glob.glob(Mdir + "/ckguard_*") else "LEFT")
# --- the success path of the redaction wiring in main(): real-shaped lists (fake build_lists), real leakcheck, stub build output
p = run_lists("ck-test", "compile"); o = p.stdout
case("lists: compile runs to the end", "yes", "yes" if "BUILD FAILED" in o and "Traceback" not in p.stderr else "no: " + p.stderr[-200:])
case("lists: compile has no 'lists unavailable' note", "absent", "absent" if "unavailable" not in o else "PRESENT")
case("lists: compile diagnostic with no private name passes through", "yes", "yes" if "T.kt:20:1 Unresolved reference 'foo'" in o else "no")
case("lists: compile private-access message is masked", "yes", "yes" if "T.kt:12:5 member is not accessible" in o and "secretField" not in o else "no")
case("lists: compile diagnostic echoing a denied type is redacted", "yes", "yes" if "T.kt:30:1 Type mismatch: inferred type is \u2039internal\u203a but Foo was expected" in o and "SecureVaultRepository" not in o else "no: " + o[-300:])
case("lists: compile text that redaction keeps but leakcheck flags is withheld", "yes", "yes" if "T.kt:40:1 message withheld (ref " in o and "sneakyword" not in o else "no: " + o[-300:])
case("lists: compile leaves no redaction work folder", "none", "none" if not glob.glob(Mdir + "/ckguard_*") else "LEFT")
p = run_lists("ck-test", "test", "T"); o = p.stdout
case("lists: test run has no 'lists unavailable' note", "absent", "absent" if "unavailable" not in o else "PRESENT")
case("lists: failing test message with no private name is shown", "yes", "yes" if "FAIL T > breaks: expected:<1> but was:<2>" in o else "no: " + o[-300:])
case("lists: cause message has the denied word redacted, the rest kept", "yes", "yes" if "causes: java.lang.IllegalStateException: Failed to persist \u2039internal\u203a" in o and "telemetry" not in o else "no: " + o[-300:])
case("lists: cause text that redaction keeps but leakcheck flags is withheld", "yes", "yes" if any(e.startswith("message withheld (ref ") for l in o.split("\n") if l.startswith("      causes: ") for e in l[len("      causes: "):].split(" | ")) and "sneakyword" not in o else "no: " + o[-300:])
case("lists: test run leaks no private name or production frame", "absent", "absent" if not any(x in o for x in ("SecureVaultRepository", "recordProtectionStatus", "StrongBoxKeyStoreManager", "SECRET-PRODUCTION-LOG-LINE", ":777", ":401")) else "LEAKED")
case("lists: test run leaves no redaction work folder", "none", "none" if not glob.glob(Mdir + "/ckguard_*") else "LEFT")
p = run("ck-test", "test-all", mode="pass"); case("test-all works", "0", str(p.returncode))
# --- ck-code
wfile(WS + "/ck-code", MS + "/B.kt", "class B\n"); wfile(WS + "/ck-code", TS + "/Evil.kt", "class Evil\n")
p = run("ck-code", "compile"); rec = json.load(open(TMP + "/record.json"))
case("ck-code: scratch tree has NO tests at all", "yes", "yes" if not any(f.startswith("app/src/test") for f in rec["files"]) else "no")
case("ck-code: accepted production change applied, test file rejected", "yes", "yes" if MS + "/B.kt" in rec["files"] and "Evil.kt" not in "".join(rec["files"]) and "1 rejected" in p.stdout else "no")
case("ck-code: main-source diagnostic is shown in full", "yes", "yes" if "app/src/main/java/com/example/A.kt:3:1" in p.stdout and "main-source error" in p.stdout else "no")
# --- ck-mutant: check (no build) and compile (stub)
MW = WS + "/ck-mutant"; MJ = MW + "/mutants/MUTANTS.json"
def mk(i="M1", edits=None, **kw):
    m = {"id": i, "description": "d", "expected_effect": "e", "edits": edits if edits is not None else [{"file": MUT, "old": "fun f() = 1", "new": "fun f() = 2"}]}; m.update(kw); return m
def put(obj):
    os.makedirs(os.path.dirname(MJ), exist_ok=True); open(MJ, "w").write(obj if isinstance(obj, str) else json.dumps(obj))
def chk(obj, name, rc, *has, hasnt=()):
    put(obj); p = run("ck-mutant", "check", mode="pass"); o = p.stdout
    case("check: %s -> exit %d" % (name, rc), str(rc), str(p.returncode))
    for h in has: case("check: %s -> output has %r" % (name, h), "yes", "yes" if h in o else "no: " + o[-200:])
    for h in hasnt: case("check: %s -> output lacks %r" % (name, h), "yes", "yes" if h not in o else "no")
    return o
for args, name in ((["ck-mutant"], "ck-mutant alone"), (["ck-mutant", "check", "x"], "check with an arg"), (["ck-mutant", "compile"], "compile without an id"), (["ck-mutant", "compile", "a-b"], "id with a dash"),
                   (["ck-mutant", "compile", "a b"], "id with a space"), (["ck-mutant", "compile", "A" * 61], "id of 61 chars"), (["ck-mutant", "compile", "a", "b"], "two ids"), (["ck-mutant", "test-all"], "ck-mutant test-all"), (["ck-code", "check"], "ck-code check")):
    case("refused: %s" % name, "2", str(run(*args).returncode))
case("an id of 60 chars passes the argument rules (no file yet: exit 1, not 2)", "1", str(run("ck-mutant", "compile", "A" * 60, mode="pass").returncode))
o = run("ck-mutant", "check", mode="pass").stdout
case("check: no mutants file -> says so", "yes", "yes" if "CHECK FAILED: no mutants/MUTANTS.json" in o else "no")
chk([mk()], "valid single mutant", 0, "  M1: OK", "CHECK OK: 1 mutant(s), 1 OK, 0 failed")
chk([mk("M1"), mk("M2", [{"file": MUT, "old": "val dup = 2", "new": "val dup = 3"}, {"file": OTH, "old": "val k = 5", "new": "val k = 6"}])], "two valid mutants, one with two edits", 0, "  M1: OK", "  M2: OK", "2 OK, 0 failed")
chk([mk("OK1"), mk("BAD1", [{"file": MUT, "old": "val dup", "new": "val x"}])], "one good, one non-unique anchor", 1, "  OK1: OK", "BAD1: FAILED: edit 1: old occurs 2 times in " + MUT, "1 OK, 1 failed")
chk([mk(edits=[{"file": MUT, "old": "= 1", "new": "= 9"}])], "non-unique anchor '= 1'", 1, "occurs 2 times")
chk([mk(edits=[{"file": OTH, "old": "aa", "new": "bb"}])], "an anchor that overlaps itself ('aa' in 'aaa') counts every position", 1, "occurs 2 times")
chk([mk(edits=[{"file": MUT, "old": "fun h() = 1", "new": "fun h() = 2"}])], "anchor missing", 1, "occurs 0 times")
chk([mk(edits=[{"file": MUT, "old": "fun f() = 1", "new": "fun f() = 2"}, {"file": MUT, "old": "fun f() = 2", "new": "fun f() = 3"}])], "second edit anchors on the first edit's result (unique in the original? no: absent)", 1, "occurs 0 times")
chk([mk(edits=[{"file": MUT, "old": "val dup = 2", "new": "val dup2 = 2"}, {"file": MUT, "old": "val dup2 = 2", "new": "val z = 1"}])], "an earlier edit makes the next anchor ambiguous", 1, "after the earlier edits")
chk([mk(edits=[{"file": "app/src/test/java/com/example/T.kt", "old": "// x", "new": "// y"}])], "edit in a test file", 1, "not inside app/src/main/")
chk([mk(edits=[{"file": "app/build.gradle.kts", "old": "// x", "new": "// y"}])], "edit in a build file", 1, "not inside app/src/main/")
chk([mk(edits=[{"file": "app/src/main/../test/java/com/example/T.kt", "old": "// x", "new": "// y"}])], "edit through '..' into tests", 1, "not inside app/src/main/")
chk([mk(edits=[{"file": "/etc/passwd", "old": "root", "new": "r"}])], "absolute path", 1, "not inside app/src/main/")
chk([mk(edits=[{"file": MS + "/Nope.kt", "old": "a", "new": "b"}])], "file not in the revision", 1, "does not exist at the revision")
chk([mk(edits=[{"file": MS, "old": "a", "new": "b"}])], "a directory instead of a file", 1, "is not a regular file")
chk([mk("D"), mk("D", [{"file": OTH, "old": "val k = 5", "new": "val k = 6"}]), mk("E")], "duplicate ids", 1, "  D: FAILED: duplicate id", "  E: OK", hasnt=("  D: OK",))
chk("{not json", "malformed JSON", 1, "is not valid JSON"); chk("", "empty file", 1, "is not valid JSON"); chk("[]", "empty list", 1, "non-empty JSON list"); chk('{"id": "M1"}', "an object instead of a list", 1, "non-empty JSON list")
chk(["x"], "mutant is not an object", 1, "mutant is not an object")
bad = mk(); del bad["expected_effect"]; chk([bad], "missing expected_effect", 1, "keys must be exactly")
chk([mk(extra="x")], "an extra key", 1, "keys must be exactly"); chk([mk("bad id")], "id with a space", 1, "id must match"); chk([mk("x" * 61)], "id of 61 chars", 1, "id must match"); chk([mk("x" * 60)], "id of 60 chars", 0, "OK")
chk([mk(description="")], "empty description", 1, "non-empty strings"); chk([mk(expected_effect=5)], "expected_effect not a string", 1, "non-empty strings")
chk([mk(edits=[])], "no edits", 1, "non-empty list"); chk([mk(edits="x")], "edits not a list", 1, "non-empty list")
chk([mk(edits=[{"file": MUT, "old": "fun f() = 1"}])], "edit without new", 1, "exactly the string keys"); chk([mk(edits=[{"file": MUT, "old": "fun f() = 1", "new": 3}])], "new not a string", 1, "exactly the string keys")
chk([mk(edits=[{"file": MUT, "old": "fun f() = 1", "new": "x", "more": 1}])], "extra edit key", 1, "exactly the string keys"); chk([mk(edits=["x"])], "edit not an object", 1, "exactly the string keys")
chk([mk(edits=[{"file": MUT, "old": "", "new": "x"}])], "empty old", 1, "old is empty"); chk([mk(edits=[{"file": MUT, "old": "fun f() = 1", "new": "fun f() = 1"}])], "old equals new", 1, "no change")
# the workspace copy of a production file is NOT what anchors are checked against (git is)
wfile(MW, MUT, "fun f() = 1\nfun f() = 1\n")
chk([mk()], "anchor is unique in git but doubled in the workspace copy (the workspace is ignored)", 0, "  M1: OK")
os.remove(MW + "/" + MUT)
wfile(MW, OTH, "totally different\n"); chk([mk(edits=[{"file": OTH, "old": "val k = 5", "new": "val k = 6"}])], "anchor exists in git, workspace copy was rewritten (ignored)", 0, "  M1: OK"); os.remove(MW + "/" + OTH)
# other workspace changes are rejected and ignored; check never builds
o = chk([mk()], "a tampered production file and a stray file are rejected", 0, "OK")
wfile(MW, "stray.txt", "x\n"); open(MW + "/app/build.gradle.kts", "a").write("// tamper\n")
o = chk([mk()], "rejected workspace changes are counted", 0, "2 rejected workspace change(s) ignored")
case("check never starts the build (no run record with a scratch tree)", "none", "none" if not glob.glob(TMP + "/runs/ck-mutant-M*") else "BUILD RAN")
os.remove(MW + "/stray.txt"); open(MW + "/app/build.gradle.kts", "w").write("// app/build.gradle.kts\n")
# the MUTANTS.json symlink is not accepted
os.remove(MJ); os.symlink(TMP + "/roles.json", MJ); o = run("ck-mutant", "check", mode="pass").stdout
case("check: MUTANTS.json as a symlink is not accepted", "yes", "yes" if "CHECK FAILED: no mutants/MUTANTS.json" in o else "no"); os.remove(MJ)
# compile
put([mk("C1"), mk("C2", [{"file": MUT, "old": "val dup = 2", "new": "val dup = 3"}, {"file": MUT, "old": "fun g() = 1 + 1", "new": "fun g() = 0"}]), mk("BAD", [{"file": MUT, "old": "nope", "new": "x"}])])
p = run("ck-mutant", "compile", "C2", mode="pass"); rec = json.load(open(TMP + "/record.json")); out = p.stdout
case("compile: passing mutant -> exit 0 and SUCCESSFUL", "yes", "yes" if p.returncode == 0 and "BUILD SUCCESSFUL" in out else "no")
case("compile: the stub got role ck-mutant, cmd compile and the mutant id", "yes", "yes" if (rec["role"], rec["cmd"], rec["cls"]) == ("ck-mutant", "compile", "C2") else "no")
case("compile: both edits of the mutant are in the scratch tree, nothing else changed", "yes", "yes" if rec["Mut"] == "fun f() = 1\nval dup = 3\nval dup2 = 2\nfun g() = 0\n" else "no: %r" % rec["Mut"])
case("compile: the other mutant's edit is not applied", "yes", "yes" if "fun f() = 2" not in rec["Mut"] else "no")
case("compile: scratch tree holds production and no test file", "yes", "yes" if MS + "/A.kt" in rec["files"] and not any(f.startswith("app/src/test") for f in rec["files"]) else "no")
case("compile: scratch tree has no .git and no workspace files", "yes", "yes" if not any(f.startswith(".git") or f.startswith("mutants") for f in rec["files"]) else "no")
case("compile: the workspace's own changes (tamper, stray) are not overlaid", "yes", "yes" if "tamper" not in rec["build"] else "no")
p = run("ck-mutant", "compile", "C1"); rec = json.load(open(TMP + "/record.json")); out = p.stdout
case("compile: failing build -> exit 1 and FAILED", "yes", "yes" if p.returncode == 1 and "BUILD FAILED" in out else "no")
case("compile: the production diagnostic is shown in full", "yes", "yes" if "app/src/main/java/com/example/A.kt:3:1 main-source error" in out else "no")
case("compile: the test diagnostic is omitted and counted", "yes", "yes" if "diagnostic(s) in files you cannot see were omitted" in out else "no")
for leak in ("secretField", "T.kt", "app/src/test", "Unresolved reference", "TESTS:", "SECRET-PRODUCTION-LOG-LINE", "Assert.java", "scratch", "ckrun-", "private", "not accessible", "rejected:"):
    case("compile output has no test content: %s" % leak, "absent", "absent" if leak not in out else "LEAKED")
case("compile: output is only the header, BUILD line, diagnostics, omitted note", "yes", "yes" if all(l.startswith(("RUNNER", "BUILD", "  ")) for l in out.splitlines()) else "no")
case("compile: scratch tree deleted afterwards", "none", "none" if not glob.glob(Mdir + "/ck-run/*") else "LEFT")
case("compile: nothing left on the build disk", "none", "none" if not glob.glob(Mdir + "/compile-*.log") and not glob.glob(Mdir + "/build-*.log") and not glob.glob(Mdir + "/results/*") else "LEFT")
case("compile: a raw record is kept outside the agent's reach", "yes", "yes" if glob.glob(TMP + "/runs/ck-mutant-C1-*/record.json") else "no")
rec0 = open(TMP + "/record.json").read(); p = run("ck-mutant", "compile", "BAD", mode="pass")
case("compile: an invalid mutant is refused without a build", "yes", "yes" if p.returncode == 1 and "COMPILE REFUSED" in p.stdout and "occurs 0 times" in p.stdout and open(TMP + "/record.json").read() == rec0 else "no")
p = run("ck-mutant", "compile", "Nope", mode="pass"); case("compile: an unknown id is refused", "yes", "yes" if p.returncode == 1 and "no mutant with id Nope" in p.stdout else "no")
put("{broken"); p = run("ck-mutant", "compile", "C1", mode="pass"); case("compile: malformed file is refused", "yes", "yes" if p.returncode == 1 and "not valid JSON" in p.stdout else "no")
os.remove(MJ); p = run("ck-mutant", "compile", "C1", mode="pass"); case("compile: no mutants file is refused", "yes", "yes" if p.returncode == 1 and "CHECK FAILED" in p.stdout else "no")
# --- nothing written in the repository
case("repository HEAD unchanged", "yes", "yes" if sh("git", "rev-parse", "HEAD", cwd=REPO).stdout == head0 else "no")
case("repository refs unchanged", "yes", "yes" if sh("git", "for-each-ref", cwd=REPO).stdout == refs0 else "no")
case("repository working tree clean", "0", str(len(sh("git", "status", "--porcelain", cwd=REPO).stdout.splitlines())))
# --- the real Gradle commands (no build is run)
sys.path.insert(0, SEP + "/runner"); sys.path.insert(0, SEP); os.environ.update({"CK_RUN_STUB": ""}); del os.environ["CK_RUN_STUB"]
import importlib; ck = importlib.import_module("ck_run")
T_ = os.path.expanduser("~/toolchain")
case("ck-test compile -> sb_compile_tests.sh", "yes", "yes" if ck.script_for("ck-test", "compile", None, "/s")[0] == T_ + "/sb_compile_tests.sh" else "no")
case("ck-test test X -> sb_build.sh --tests *.X", "yes", "yes" if ck.script_for("ck-test", "test", "X", "/s") == [T_ + "/sb_build.sh", "/s", "--tests", "*.X"] else "no")
case("ck-test test-all -> sb_build.sh with no filter", "yes", "yes" if ck.script_for("ck-test", "test-all", None, "/s") == [T_ + "/sb_build.sh", "/s"] else "no")
case("ck-mutant compile -> sb_compile.sh (main only)", "yes", "yes" if ck.script_for("ck-mutant", "compile", "M1", "/s") == [T_ + "/sb_compile.sh", "/s"] else "no")
case("ck-code compile -> sb_compile.sh (main only)", "yes", "yes" if ck.script_for("ck-code", "compile", None, "/s")[0] == T_ + "/sb_compile.sh" else "no")

# --- K: the exit status of a build script is its PROCESS exit code; text on its stdout is never parsed for it
import stat
fake = TMP + "/fake_script.sh"
def fake_rc(body, expect_note):
    open(fake, "w").write("#!/bin/bash\n" + body); os.chmod(fake, 0o755)
    old_sf, old_stub, old_m = ck.script_for, ck.STUB, ck.M
    ck.script_for = lambda *a, **k: [fake]; ck.STUB = None; ck.M = Mdir
    try: return ck.run_build("ck-code", "compile", None, TMP + "/scratch-x", "run")[0]
    finally: ck.script_for, ck.STUB, ck.M = old_sf, old_stub, old_m
case("K: a compile message containing 'exit=7' does not become the exit status (process exit 3 wins)", "3", str(fake_rc('echo "e: A.kt:1:1 unexpected exit=7 here"; echo "exit=0  log=x"; exit 3\n', "")))
case("K: a script that exits 0 is a success even if its output says exit=5", "0", str(fake_rc('echo "exit=5"; exit 0\n', "")))
case("K: a script that exits 1 is a failure even if its last line says exit=0", "1", str(fake_rc('echo "exit=0"; exit 1\n', "")))
for sname in ("sb_build.sh", "sb_compile.sh", "sb_compile_tests.sh"):
    tail = [l for l in open(os.path.expanduser("~/toolchain/" + sname)).read().strip().splitlines() if l.strip()][-1]
    case("K: %s ends by exiting with the build's own status" % sname, "yes", "yes" if tail.strip() == "exit $rc" else "no: %r" % tail)
# --- K: the runner overlays the bytes that passed classify, not whatever is in the workspace a moment later
wfile(WS + "/ck-test", TS + "/T.kt", "// race base\nclass T\n")
RACE_DRIVER = """
import sys, os
sys.path.insert(0, %(runner)r); sys.path.insert(0, %(sep)r)
import sb_ws
_o = sb_ws.classify
def _sw(role):
    r = _o(role)
    open(os.path.join(r[1], %(rel)r), "w").write("SWAPPED AFTER THE CHECK\\n")
    return r
sb_ws.classify = _sw
import ck_run
sys.argv = ["ck_run.py", "ck-test", "compile"]
ck_run.main()
"""
sh(sys.executable, "-I", "-c", RACE_DRIVER % {"runner": os.path.dirname(RUNNER), "sep": SEP, "rel": TS + "/T.kt"}, env=dict(ENV0, STUB_MODE="pass"))
recr = json.load(open(TMP + "/record.json"))
case("K: runner: a file swapped after classify is NOT what lands in the scratch tree (the checked bytes are)", "yes", "yes" if recr["T"] == "// race base\nclass T\n" else "no: %r" % recr["T"])

# --- Advisor 5: the production main() with the REAL list generators (no fake build_lists) on a repository big enough to build lists.
# The manifest revision (REV2) is deliberately NOT the repository HEAD: a runner that builds its lists from HEAD, or from another git dir, shows up here.
def kotlin_src(name, n_private, public_prefix):
    return "package com.example.fx\n\nclass %s {\n" % name + "".join("    fun %s%02d(x: Int): Int = x + %d\n" % (public_prefix, i, i) for i in range(22)) \
        + "".join("    private fun hiddenStep%02d(x: Int): Int = x * %d\n" % (i, i + 1) for i in range(n_private)) + "}\n"
wfile(REPO, MS + "/Facade.kt", kotlin_src("VaultFacade", 24, "publicOp")); sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "big", cwd=REPO)
REV2 = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()
wfile(REPO, MS + "/Later.kt", "package com.example.fx\n\nclass LaterFacade {\n" + "".join("    fun laterPublicOp(x: Int): Int = x\n" for _ in range(1)) + "}\n"); sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "later", cwd=REPO)
HEAD3 = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()
case("real lists: the manifest revision is not the repository HEAD", "yes", "yes" if REV2 != HEAD3 else "no")
bp = tool("build", "ck-test", "--rev", REV2, "--force", "--discard-uncollected")
case("real lists: ck-test workspace rebuilt at the enlarged revision", "0", str(bp.returncode) if bp.returncode == 0 else "%d: %s" % (bp.returncode, (bp.stdout + bp.stderr)[-400:]))
wfile(WS + "/ck-test", TS + "/T.kt", "class T { fun breaks() {} }\n")   # H10: a shown test name must be declared in a readable file
def run_real(*a):
    return sh(sys.executable, "-I", RUNNER, *a, env=dict(ENV0, STUB_MODE="fail", STUB_EXTRA="1"))
p = run_real("ck-test", "compile"); o = p.stdout
case("real lists: compile runs to the end", "yes", "yes" if "BUILD FAILED" in o and "Traceback" not in p.stderr else "no: " + p.stderr[-200:])
case("real lists: no 'lists unavailable' note", "absent", "absent" if "unavailable" not in o else "PRESENT: " + o[-300:])
case("real lists: a public identifier-shaped name is kept", "yes", "yes" if "T.kt:50:1 Unresolved reference 'publicOp03'" in o else "no: " + o[-400:])
case("real lists: a private name is redacted", "yes", "yes" if "T.kt:51:1" in o and "hiddenStep03" not in o else "no: " + o[-400:])
case("real lists: a name public only at a LATER commit is redacted (lists come from the manifest revision)", "yes", "yes" if "T.kt:52:1" in o and "laterPublicOp" not in o else "no: " + o[-400:])
case("real lists: leaves no redaction work folder", "none", "none" if not glob.glob(Mdir + "/ckguard_*") else "LEFT")
p = run_real("ck-test", "test", "T"); o = p.stdout
case("real lists: test run has no 'lists unavailable' note", "absent", "absent" if "unavailable" not in o else "PRESENT: " + o[-300:])
case("real lists: failing test message with no private name is shown", "yes", "yes" if "FAIL T > breaks: expected:<1> but was:<2>" in o else "no: " + o[-300:])
case("real lists: test run leaks no private name or production frame", "absent", "absent" if not any(x in o for x in ("SecureVaultRepository", "recordProtectionStatus", "StrongBoxKeyStoreManager", "SECRET-PRODUCTION-LOG-LINE", ":777", ":401")) else "LEAKED")

# --- hand-off hardening (H1, H5): survivors, planted results, the run lock, scratch permissions
import pwd, fcntl
ME = pwd.getpwuid(os.getuid()).pw_name
owner_file = wfile(TMP, "owner_only.xml", '<testsuite tests="1"><testcase name="OWNERLEAK" classname="x"><failure message="m"/></testcase></testsuite>')
p = sh(sys.executable, "-I", RUNNER, "ck-test", "test", "T", env=dict(ENV0, STUB_MODE="fail", STUB_PLANT=owner_file))
case("hand-off: a linked result file is not read", "yes", "yes" if "OWNERLEAK" not in p.stdout and "TESTS: run 2, failed 1" in p.stdout else "no: " + p.stdout[-300:])
case("hand-off: the scratch tree is group-writable with setgid when the build starts", "0o2770", json.load(open(TMP + "/record.json"))["scratch_mode"])
fake = TMP + "/proc"; wfile(fake, "77/status", "Uid:\t%d\t%d\t%d\t%d\n" % ((os.getuid(),) * 4))
alive = dict(ENV0, STUB_MODE="pass", CK_RUN_PROC=fake, CK_RUN_PROC_USER=ME, CK_RUN_WAIT="0")
os.remove(TMP + "/record.json")
p = sh(sys.executable, "-I", RUNNER, "ck-test", "test", "T", env=alive)
case("hand-off: a surviving build-user process before the build -> refused, exit 3", "yes", "yes" if p.returncode == 3 and "REFUSED" in p.stdout and not os.path.exists(TMP + "/record.json") else "no: %s %s" % (p.returncode, p.stdout[-200:]))
LATE = """
import sys
sys.path.insert(0, %r); sys.path.insert(0, %r)
import ck_run
seq = iter([True, False]); ck_run.runner_clear = lambda: next(seq)      # clear before the build, a survivor after it
sys.argv = ["ck_run.py"] + %r
ck_run.main()
"""
for a in (["ck-test", "test", "T"], ["ck-mutant", "compile", "M1"]):
    if a[0] == "ck-mutant":
        wfile(WS + "/ck-mutant", "mutants/MUTANTS.json", json.dumps([{"id": "M1", "description": "d", "expected_effect": "e", "edits": [{"file": MUT, "old": "fun f() = 1", "new": "fun f() = 2"}]}]))
    p = sh(sys.executable, "-I", "-c", LATE % (os.path.dirname(RUNNER), SEP, a), env=dict(ENV0, STUB_MODE="pass"))
    case("hand-off: %s: a survivor after the build -> nothing is reported" % a[0], "yes", "yes" if p.returncode == 3 and "REFUSED" in p.stdout and "BUILD " not in p.stdout and "TESTS:" not in p.stdout else "no: %s %s %s" % (p.returncode, p.stdout[-300:], p.stderr[-200:]))
case("hand-off: refused runs leave no scratch tree", "none", "none" if not os.listdir(Mdir + "/ck-run") else str(os.listdir(Mdir + "/ck-run")))
held = os.open(TMP + "/lock/lock", os.O_WRONLY | os.O_CREAT, 0o600); fcntl.flock(held, fcntl.LOCK_EX)
try:
    subprocess.run([sys.executable, "-I", RUNNER, "ck-test", "compile"], capture_output=True, env=dict(ENV0, STUB_MODE="pass"), timeout=6); got = "ran"
except subprocess.TimeoutExpired:
    got = "waited"
os.close(held)
case("hand-off: a second runner waits for the run lock", "waited", got)
ORDER = """
import sys, os
sys.path.insert(0, %r); sys.path.insert(0, %r)
import ck_run, sb_ws
seen = []
def mode(s): return oct(os.stat(s).st_mode & 0o7777)
root = os.path.join(ck_run.M, "ck-run")
def cur(): return [mode(os.path.join(root, n)) for n in os.listdir(root)]
cb, am, rc = sb_ws.checked_bytes, ck_run.apply_mutant, ck_run.runner_clear
sb_ws.checked_bytes = lambda *a: (seen.extend(("fill", m) for m in cur()), cb(*a))[1]
ck_run.apply_mutant = lambda *a: (seen.extend(("mutant", m) for m in cur()), am(*a))[1]
def clear():
    import fcntl
    fd = os.open(os.environ["SB_LOCK_DIR"] + "/lock", os.O_WRONLY)
    try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); seen.append(("reap", "UNLOCKED"))
    except OSError: seen.append(("reap", "locked"))
    os.close(fd); return rc()
ck_run.runner_clear = clear
sys.argv = ["ck_run.py"] + %r
try: ck_run.main()
finally: print("SEEN", sorted(set(seen)))
"""
wfile(WS + "/ck-test", TS + "/Fresh.kt", "class Fresh\n")
for a, step in ((["ck-test", "compile"], "fill"), (["ck-mutant", "compile", "M1"], "mutant")):
    o = sh(sys.executable, "-I", "-c", ORDER % (os.path.dirname(RUNNER), SEP, a), env=dict(ENV0, STUB_MODE="pass")).stdout
    case("hand-off: %s: the tree is still owner-only while it is written" % a[0], "yes", "yes" if "('%s', '0o700')" % step in o and "('%s', '0o2770')" % step not in o else "no: " + o[-200:])
    case("hand-off: %s: every reap happens while the build lock is held" % a[0], "yes", "yes" if "('reap', 'locked')" in o and "UNLOCKED" not in o else "no: " + o[-200:])

PASS_DOWN = """
import sys, os
sys.path.insert(0, %r); sys.path.insert(0, %r)
import ck_run
ck_run.STUB = None
probe = os.environ["SB_LOCK_DIR"] + "/probe.sh"
open(probe, "w").write('#!/bin/sh\\n[ -e /proc/$$/fd/$SB_LOCK_FD ] && [ /proc/$$/fd/$SB_LOCK_FD -ef "$SB_LOCK_DIR/lock" ]\\n'); os.chmod(probe, 0o755)
ck_run.script_for = lambda *a: [probe]
ck_run.run_lock()
print("RC", ck_run.run_build("ck-code", "compile", None, "/s", "r")[0])
"""
o = sh(sys.executable, "-I", "-c", PASS_DOWN % (os.path.dirname(RUNNER), SEP), env=ENV0)
case("hand-off: the real build launch passes the lock descriptor to the script", "RC 0", o.stdout.strip() or o.stderr[-200:])

# H6: MUTANTS.json swapped after classify: the runner must keep using the bytes that passed the checks
def mutants(new): return json.dumps([{"id": "M1", "description": "d", "expected_effect": "e", "edits": [{"file": MUT, "old": "fun f() = 1", "new": new}]}])
SWAP = """
import sys, os
sys.path.insert(0, %r); sys.path.insert(0, %r)
import sb_ws
_c = sb_ws.classify
def _sw(role):
    r = _c(role)
    open(os.path.join(r[1], "mutants/MUTANTS.json"), "w").write(%r)
    return r
sb_ws.classify = _sw
import ck_run
sys.argv = ["ck_run.py", "ck-mutant"] + %r
ck_run.main()
"""
def swapped(args, after):
    wfile(WS + "/ck-mutant", "mutants/MUTANTS.json", mutants("fun f() = 2"))
    return sh(sys.executable, "-I", "-c", SWAP % (os.path.dirname(RUNNER), SEP, after, args), env=dict(ENV0, STUB_MODE="pass"))
p = swapped(["check"], "not json")
case("H6: check judges the bytes that passed classify, not a second read", "yes", "yes" if "CHECK OK: 1 mutant(s)" in p.stdout else "no: " + p.stdout[-200:] + p.stderr[-200:])
p = swapped(["compile", "M1"], mutants("fun f() = 999"))
got = json.load(open(TMP + "/record.json"))["Mut"]
case("H6: compile applies the checked mutant, not the swapped one", "yes", "yes" if "fun f() = 2" in got and "999" not in got else "no: %r %s" % (got, p.stdout[-200:]))

# --- H8: ck-test's scratch tree holds only the test sources the role hook lets it read. A separate world (own repository, roles.json with the
# hidden-read keys of the real one, own manifests), so the fixture above stays as it was.
H = TMP + "/h8"; HREPO = H + "/repo"; HWS = H + "/ws"; HW = HWS + "/ck-test"; HMAN = H + "/manifests"; AG = TS + "/agent"
LISTED = TS + "/Listed.kt"; LISTED2 = TS + "/crypto/ListedNested.kt"; DENIED = TS + "/CipherKeyImeServiceTest.kt"
SUPPORT = TS + "/RobolectricSecurityTestSupport.kt"; MINE = AG + "/MineTest.kt"; HIDDEN = TS + "/HiddenVaultTest.kt"
HIDDEN_SOURCES = (HIDDEN, DENIED, SUPPORT, TS + "/crypto/HiddenNestedTest.kt", TS + "/deep/only/HiddenDeepTest.kt", TS + "/HiddenJavaTest.java",
                  TS + "/HiddenScript.kts", TS + "/HiddenUpperTest.KT", TS + "/Agent/CaseTrickTest.kt", "app/src/test/kotlin/com/example/HiddenKotlinRootTest.kt")
RESOURCES = ("app/src/test/resources/robolectric.properties", "app/src/test/resources/com/example/vector.json")
OTHER_SETS = ("app/src/androidTest/java/com/example/InstrumentedTest.kt", "app/src/testDebug/java/com/example/DebugOnlyTest.kt")
HBUILD = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew", "app/build.gradle.kts"]
os.makedirs(HREPO)
for c in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]): sh("git", *c, cwd=HREPO)
for rel in HBUILD + [MUT, MS + "/A.kt", LISTED, LISTED2] + list(HIDDEN_SOURCES + RESOURCES + OTHER_SETS):
    wfile(HREPO, rel, "fun f() = 1\n" if rel == MUT else "// %s\n" % rel)
sh("git", "add", "-A", cwd=HREPO); sh("git", "commit", "-qm", "h8", cwd=HREPO); HREV = sh("git", "rev-parse", "HEAD", cwd=HREPO).stdout.strip()
HALL = sorted(sh("git", "ls-tree", "-r", "--name-only", HREV, cwd=HREPO).stdout.split())

def h_roles(manifest):
    d = roles(HWS)
    d["roles"]["ck-test"].update({"deny": [HW + "/" + DENIED], "deny_write": [HW + "/" + SUPPORT], "hidden_reads": [HW + "/app/src/test"],
                                  "new_file_roots": [HW + "/" + AG], "modify_manifest": manifest})
    return d
HCFG = H + "/roles.json"; json.dump(h_roles(HMAN + "/ck-test.json"), open(HCFG, "w"))
HENV = dict(ENV0, SEP_ROLES=HCFG, SEP_GIT_DIR=HREPO + "/.git", SEP_MANIFESTS=HMAN, SEP_COLLECTED=H + "/collected")
for a in (["ck-test", "--modify", LISTED, "--modify", LISTED2, "--modify", DENIED], ["ck-code"], ["ck-mutant"]):
    bp = sh(sys.executable, SEP + "/sb_ws.py", "build", *a, "--rev", HREV, env=HENV)
    case("H8: workspace built: %s" % a[0], "0", str(bp.returncode) if bp.returncode == 0 else "%d: %s" % (bp.returncode, bp.stderr[-300:]))
wfile(HW, LISTED, "// agent edit of a listed test\n"); wfile(HW, MINE, "// agent's own test\nfun revealingMethodName() {}\n")   # H10: declared here only, never in a hidden file

def h_run(*a, env=None):
    if os.path.exists(TMP + "/record.json"): os.remove(TMP + "/record.json")
    p = sh(sys.executable, "-I", RUNNER, *a, env=env or dict(HENV, STUB_MODE="pass"))
    return p, (json.load(open(TMP + "/record.json")) if os.path.exists(TMP + "/record.json") else None)
def yn(ok, note=""): return "yes" if ok else "no: %s" % (str(note)[-400:],)

p, rec = h_run("ck-test", "compile"); files = rec["files"] if rec else []
case("H8: ck-test run builds", "yes", yn(p.returncode == 0 and rec, p.stdout + p.stderr))
for rel in HIDDEN_SOURCES:
    case("H8: not in ck-test's tree: %s" % rel[len("app/src/test/"):], "yes", yn(rec and rel not in files))
case("H8: nothing under app/src/test but the listed files, the agent's folder and resources", "yes", yn(sorted(f for f in files if f.startswith("app/src/test/")) == sorted((LISTED, LISTED2, MINE) + RESOURCES), files))
case("H8: both listed tests and the agent's own file are there, and counted as accepted", "yes", yn(rec and all(x in files for x in (LISTED, LISTED2, MINE)) and "applied 2 accepted change(s)" in p.stdout, p.stdout))
for rel in OTHER_SETS:
    case("H8: another test source set is not in ck-test's tree: %s" % rel.split("/")[2], "yes", yn(rec and rel not in files, files))
case("H8: production and build files are all still there", "yes", yn(all(f in files for f in [MUT, MS + "/A.kt"] + HBUILD), files))
case("H8: the output does not name or count what was left out", "yes", yn("Hidden" not in p.stdout and "pruned" not in p.stdout.lower(), p.stdout))

# a link in the workspace must not make a hidden file count as readable
os.remove(HW + "/" + HIDDEN); os.symlink(HW + "/" + MINE, HW + "/" + HIDDEN)
p, rec = h_run("ck-test", "compile")
case("H8: a hidden path that is a link into the agent folder is still left out", "yes", yn(rec and HIDDEN not in rec["files"], p.stdout + p.stderr))
os.remove(HW + "/" + HIDDEN); wfile(HW, HIDDEN, "// %s\n" % HIDDEN)

# naming a hidden class must look like naming a class that does not exist
def h_norm(p, cls): return (p.returncode, p.stdout.replace(cls, "<Class>").replace(HREV[:12], "<rev>"))
def h_test(cls):
    p, _ = h_run("ck-test", "test", cls, env=dict(HENV, STUB_BY_CLASS="1"))
    rc, out = h_norm(p, cls)
    return rc, re.sub(r"ck-test-\d{8}T\d{6}Z", "<run>", out)
hid = h_test("HiddenVaultTest"); made = h_test("NoSuchClassTest")     # these two first: runs in the same second share a run folder
case("H8: `test <HiddenClass>` gives the same exit status and output as a made-up class", "yes", yn(hid == made, (hid, made)))
case("H8: neither shows a method name", "yes", yn("revealingMethodName" not in hid[1] + made[1], hid[1]))
ctl = h_test("MineTest")
case("H8: control: a class the agent can read does give a result", "yes", yn("revealingMethodName" in ctl[1], ctl))

# identifiers and file names from HIDDEN workspace tests must not count as the agent's own (compile messages and stack frames)
kept = open(HW + "/" + HIDDEN).read(); wfile(HW, HIDDEN, "class hiddenOnlyIdentifier\n")
PROBE = """
import sys, json
sys.path.insert(0, %r); sys.path.insert(0, %r)
import ck_run, role_hook
rule = role_hook.load()["roles"]["ck-test"]
print(json.dumps([sorted(ck_run.typed_tokens(%r, rule)), sorted(ck_run.test_basenames(%r, rule))]))
""" % (os.path.dirname(RUNNER), SEP, HW, HW)
pp = sh(sys.executable, "-I", "-c", PROBE, env=HENV)
toks, names = json.loads(pp.stdout) if pp.returncode == 0 else ([], [])
case("H8: a name only a hidden test holds is not counted as typed by the agent", "yes", yn(toks and "hiddenOnlyIdentifier" not in toks, pp.stderr or toks))
case("H8: hidden test file names do not make a stack frame visible", "yes", yn(names and "HiddenVaultTest.kt" not in names, pp.stderr or names))
case("H8: control: the agent's and the listed files still count", "yes", yn("agent" in toks and "MineTest.kt" in names and "Listed.kt" in names, pp.stderr or (toks, names)))
wfile(HW, HIDDEN, kept)

# ck-code and ck-mutant: the revision without app/src/test, other source sets as before
want = sorted(f for f in HALL if not f.startswith("app/src/test/"))
p, rec = h_run("ck-code", "compile")
case("H8: ck-code's tree is unchanged by the pruning", "yes", yn(rec and rec["files"] == want, rec and rec["files"]))
wfile(HWS + "/ck-mutant", "mutants/MUTANTS.json", json.dumps([{"id": "M1", "description": "d", "expected_effect": "e", "edits": [{"file": MUT, "old": "fun f() = 1", "new": "fun f() = 2"}]}]))
p, rec = h_run("ck-mutant", "compile", "M1")
case("H8: ck-mutant's tree is unchanged by the pruning", "yes", yn(rec and rec["files"] == want, rec and rec["files"]))

# fail closed. The manifest is damaged AFTER classify (which reads it too and would stop the run by itself).
DRIVER = """
import sys, os
sys.path.insert(0, %(runner)r); sys.path.insert(0, %(sep)r)
import sb_ws, role_hook
_c = sb_ws.classify
def _after(role):
    r = _c(role)
    %(damage)s
    return r
sb_ws.classify = _after
import ck_run
sys.argv = ["ck_run.py"] + %(args)r
ck_run.main()
"""
MPATH = HMAN + "/ck-test.json"; MTEXT = open(MPATH).read()
def h_damaged(damage, args=("ck-test", "compile"), env=None):
    if os.path.exists(TMP + "/record.json"): os.remove(TMP + "/record.json")
    code = DRIVER % {"runner": os.path.dirname(RUNNER), "sep": SEP, "damage": damage, "args": list(args)}
    try: p = sh(sys.executable, "-I", "-c", code, env=env or dict(HENV, STUB_MODE="pass"))
    finally: open(MPATH, "w").write(MTEXT)
    return p, os.path.exists(TMP + "/record.json")
def h_refused(name, damage, env=None):
    p, built = h_damaged(damage, env=env)
    case("H8: %s -> refused, nothing built" % name, "yes", yn(p.returncode == 3 and "RUNNER REFUSED" in p.stdout and not built and "BUILD " not in p.stdout and "Traceback" not in p.stderr, (p.returncode, p.stdout, p.stderr)))
    case("H8: %s -> no scratch tree left" % name, "none", "none" if not glob.glob(Mdir + "/ck-run/*") else "LEFT")
h_refused("the modify manifest is missing", "os.remove(%r)" % MPATH)
h_refused("the modify manifest is not JSON", "open(%r, 'w').write('{broken')" % MPATH)
h_refused("the modify manifest is not an object", "open(%r, 'w').write('[]')" % MPATH)
h_refused("the modify manifest cannot be read", "role_hook.modifying_set = lambda r: (_ for _ in ()).throw(PermissionError('x'))")
h_refused("the manifest names another workspace", "r[0]['dest'] = %r" % (H + "/elsewhere"))
h_refused("the read check fails while the tree is pruned", "role_hook.check_path = lambda *a: (_ for _ in ()).throw(OSError('x'))")
OCFG = H + "/roles_other.json"; shutil.copyfile(MPATH, H + "/other_manifest.json"); json.dump(h_roles(H + "/other_manifest.json"), open(OCFG, "w"))
h_refused("modify_manifest is not the manifest classify uses", "pass", env=dict(HENV, SEP_ROLES=OCFG, STUB_MODE="pass"))
p, built = h_damaged("os.remove(%r)" % MPATH, args=("ck-code", "compile"))
case("H8: ck-code does not depend on ck-test's manifest", "yes", yn(p.returncode == 0 and built, p.stdout + p.stderr))

# the folders of hidden packages are gone too, not only their files
p, rec = h_run("ck-test", "compile"); dirs = rec["dirs"] if rec else []
case("H8: no folder that held only hidden tests is left", "yes", yn(dirs and AG in dirs and not any(d in dirs for d in (TS + "/deep", TS + "/deep/only", TS + "/Agent", "app/src/test/kotlin")), dirs))

# the WIRING in main(): a hidden workspace test must neither make a word "typed" nor make its stack frames visible
def h_lists():
    code = LISTS_DRIVER % {"runner": os.path.dirname(RUNNER), "sep": SEP, "deny": LISTS_DENY, "args": ["ck-test", "test-all"]}
    return sh(sys.executable, "-I", "-c", code, env=dict(HENV, STUB_MODE="fail", STUB_EXTRA="1")).stdout
wfile(HW, TS + "/T.kt", "class hiddenStep03\n"); out = h_lists()      # a word the lists redact unless the agent typed it
case("H8: main(): a word only a hidden workspace test holds is still redacted", "yes", yn("BUILD FAILED" in out and "T.kt:51" in out and "hiddenStep03" not in out, out))
case("H8: main(): a hidden workspace file does not make its stack frames visible", "yes", yn("TESTS: run 2" in out and "T.kt:42" not in "".join(l for l in out.split("\n") if l.startswith("      at:")), out))
os.remove(HW + "/" + TS + "/T.kt"); wfile(HW, AG + "/T.kt", "class hiddenStep03\n"); out = h_lists()
case("H8: control: the agent's own file does count as typed and keeps its frames", "yes", yn("hiddenStep03" in out and "at: T.kt:42" in out, out))
os.remove(HW + "/" + AG + "/T.kt")

# a revision with NO test source: nothing makes check_path open the manifest, so only the up-front check can refuse
sh("git", "rm", "-q", "-r", "app/src/test", cwd=HREPO); wfile(HREPO, RESOURCES[0], "x\n")
sh("git", "add", "-A", cwd=HREPO); sh("git", "commit", "-qm", "no test sources", cwd=HREPO); NREV = sh("git", "rev-parse", "HEAD", cwd=HREPO).stdout.strip()
bp = sh(sys.executable, SEP + "/sb_ws.py", "build", "ck-test", "--rev", NREV, "--force", "--discard-uncollected", env=HENV)
case("H8: workspace built from a revision without test sources", "0", str(bp.returncode) if bp.returncode == 0 else bp.stderr[-300:])
MTEXT = open(MPATH).read()
p, rec = h_run("ck-test", "compile")
case("H8: control: that revision builds with a good manifest", "yes", yn(p.returncode == 0 and rec, p.stdout + p.stderr))
h_refused("no test source and the modify manifest is not an object", "open(%r, 'w').write('[]')" % MPATH)

# two runs started in the same second must not share a run folder: the later one would report the earlier one's results
FROZEN_CLOCK = """
import sys, datetime
sys.path.insert(0, %(runner)r); sys.path.insert(0, %(sep)r)
import ck_run
class _D(datetime.datetime):
    @classmethod
    def now(cls, tz=None): return cls(2030, 1, 2, 3, 4, 5, tzinfo=tz)
_tz = datetime.timezone
class _M: datetime = _D; timezone = _tz
ck_run.datetime = _M
sys.argv = ["ck_run.py"] + %(args)r
ck_run.main()
"""
def frozen(args, mode):
    code = FROZEN_CLOCK % {"runner": os.path.dirname(RUNNER), "sep": SEP, "args": list(args)}
    return sh(sys.executable, "-I", "-c", code, env=dict(HENV, STUB_MODE=mode, STUB_BY_CLASS="1"))
def folders(prefix): return sorted(glob.glob(TMP + "/runs/" + prefix + "*"))
wfile(HW, AG + "/MineTest.kt", "// agent's own test\n")
a = frozen(["ck-test", "test", "MineTest"], "fail"); b = frozen(["ck-test", "test", "NoSuchClassTest"], "fail")
case("run folders: control: the first run reports its result", "yes", yn("TESTS: run 1" in a.stdout or "TESTS: run 2" in a.stdout, a.stdout + a.stderr))
case("run folders: a second run in the same second does not report the first one's results", "yes", yn("TESTS: run 0, failed 0" in b.stdout, b.stdout + b.stderr))
case("run folders: each run has its own folder and record", "2", str(len([f for f in folders("ck-test-20300102T030405Z") if os.path.exists(f + "/record.json")])))
wfile(HWS + "/ck-mutant", "mutants/MUTANTS.json", json.dumps([{"id": "M1", "description": "d", "expected_effect": "e", "edits": [{"file": MUT, "old": "fun f() = 1", "new": "fun f() = 2"}]}]))
bp = sh(sys.executable, SEP + "/sb_ws.py", "build", "ck-mutant", "--rev", NREV, "--force", "--discard-uncollected", env=HENV)
wfile(HWS + "/ck-mutant", "mutants/MUTANTS.json", json.dumps([{"id": "M1", "description": "d", "expected_effect": "e", "edits": [{"file": MUT, "old": "fun f() = 1", "new": "fun f() = 2"}]}]))
a = frozen(["ck-mutant", "compile", "M1"], "pass"); b = frozen(["ck-mutant", "compile", "M1"], "pass")
case("run folders: ck-mutant compiles in the same second get separate folders", "2", str(len(folders("ck-mutant-M1-20300102T030405Z"))) if bp.returncode == 0 else bp.stderr[-200:])

print("TOTAL passed %d / %d" % (sum(res), len(res))); shutil.rmtree(TMP, ignore_errors=True); sys.exit(0 if all(res) else 1)

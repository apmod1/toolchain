#!/usr/bin/env python3
"""H10: names and report lines of the ck-test report. Offline: a stub replaces Gradle; throw-away repo, roles and folders."""
import json, os, re, subprocess, sys, tempfile, shutil
from xml.sax.saxutils import quoteattr, escape

SEP = os.environ.get("SEP_UNDER_TEST") or os.path.dirname(os.path.abspath(__file__)); RUNNER = SEP + "/runner/ck_run.py"
TMP = tempfile.mkdtemp(prefix="cknames_"); REPO = TMP + "/repo"; WS = TMP + "/ws/ck-test"; res = []
W, SW = "‹withheld›", "[‹withheld›]"
UNREADABLE = "RESULTS UNREADABLE (this run does not count)"
TS = "app/src/test/java/com/example"; AG = TS + "/agent"
BAD = re.compile("[\x00-\x1f\x7f-\x9f  ]")
for d in (REPO, TMP + "/M", TMP + "/home", TMP + "/xml"): os.makedirs(d)
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("SEP_", "CK_", "SB_", "GIT_"))}
ENV.update(HOME=TMP + "/home", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")

def sh(*cmd, cwd=None, env=ENV): return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
def wfile(base, rel, text):
    p = os.path.join(base, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as fh: fh.write(text)
    return p
def case(name, ok, extra=""):
    res.append(bool(ok)); print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else "  | " + repr(extra)[-300:]))

sh("git", "init", "-q", cwd=REPO); sh("git", "config", "user.email", "t@t", cwd=REPO); sh("git", "config", "user.name", "t", cwd=REPO)
for rel in ("build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew", "app/build.gradle.kts", "app/src/main/java/com/example/A.kt"):
    wfile(REPO, rel, "// %s\n" % rel)
wfile(REPO, TS + "/Listed.kt", "class ListedSuite { fun listedCase() {} }\n")
wfile(REPO, TS + "/Hidden.kt", "class HiddenSuite { fun hiddenCase() {} }\n")
wfile(REPO, TS + "/Denied.kt", "class DeniedSuite { fun deniedCase() {} }\n")
sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "base", cwd=REPO); REV = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()

role = {"workspace": WS, "archive_paths": ["app/src/test", "app/build.gradle.kts", "build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew"],
        "tools": ["Read"], "read_roots": [WS], "write_roots": [WS + "/app/src/test"], "deny": [WS + "/" + TS + "/Denied.kt"], "deny_write": [], "bash_forms": [],
        "hidden_reads": [WS + "/app/src/test"], "new_file_roots": [WS + "/" + AG], "modify_manifest": TMP + "/manifests/ck-test.json"}
json.dump({"roles": {"ck-test": role}}, open(TMP + "/roles.json", "w"))

STUB = wfile(TMP, "stub.py", r"""#!/usr/bin/env python3
import sys, os, shutil
role, cmd, cls, scratch, M = sys.argv[1:6]; name = os.path.basename(scratch)
log = open(os.environ["STUB_LOG"], "rb").read().replace(b"@SCRATCH@", scratch.encode())
open(os.path.join(M, ("compile-" if cmd == "compile" else "build-") + name + ".log"), "wb").write(log)
if cmd != "compile": shutil.copytree(os.environ["STUB_XML"], os.path.join(M, "results", name))
sys.exit(0 if b"BUILD SUCCESSFUL" in log else 1)
""")
os.chmod(STUB, 0o755)
ENV.update(SEP_ROLES=TMP + "/roles.json", SEP_GIT_DIR=REPO + "/.git", SEP_MANIFESTS=TMP + "/manifests", SEP_COLLECTED=TMP + "/collected",
           SEP_WS_ANY_DEST="1", CK_RUN_M=TMP + "/M", CK_RUN_RUNS=TMP + "/runs", SB_LOCK_DIR=TMP + "/lock", CK_RUN_STUB=STUB,
           STUB_XML=TMP + "/xml", STUB_LOG=TMP + "/log", PYTHONDONTWRITEBYTECODE="1")
p = sh(sys.executable, "-I", SEP + "/sb_ws.py", "build", "ck-test", "--rev", REV, "--modify", TS + "/Listed.kt")
assert p.returncode == 0, p.stderr

wfile(WS, AG + "/Probe.kt", "class Probe { fun works() {} }\nclass Outer { class Inner }\n// `returns null when empty` and `second name`\n"
      "// 9digitled 0x1Fzz\n// " + "L" * 200 + " " + "M" * 201 + "\nfun `tab\there`() {}\n// stray ` then `afterStray`\nval s = \"$templated\"\n")
wfile(WS, AG + "/Upper.KT", "class UpperExt\n"); wfile(WS, AG + "/J.Java", "class JavaExt {}\n"); wfile(WS, AG + "/s.kts", "val ktsName = 1\n")
wfile(WS, AG + "/notes.txt", "textFileWord\n")
os.symlink(WS + "/" + TS + "/Listed.kt", WS + "/" + AG + "/LinkToListed.kt")
wfile(TMP, "outside.kt", "class outsideName\n"); os.symlink(TMP + "/outside.kt", WS + "/" + AG + "/Out.kt")

def tc(cls, name, msg="boom", body=None, kind="failure"):
    body = "java.lang.AssertionError: %s\n\tat com.example.agent.Probe.works(Probe.kt:5)\n" % msg if body is None else body
    att = lambda s: quoteattr(s, {"\r": "&#13;", "\n": "&#10;", "\t": "&#9;"})
    return "<testcase name=%s classname=%s><%s message=%s>%s</%s></testcase>" % (att(name), att(cls), kind, att(msg), escape(body, {"\r": "&#13;"}), kind)

def run(cases, cmd=("test", "Probe"), log="BUILD FAILED\n", raw=None):
    shutil.rmtree(TMP + "/xml"); os.makedirs(TMP + "/xml")
    wfile(TMP + "/xml", "TEST-a.xml", "<testsuite>%s</testsuite>" % "".join(cases))
    for fname, text in (raw or {}).items(): wfile(TMP + "/xml", fname, text)
    wfile(TMP, "log", log)
    try: return subprocess.run([sys.executable, "-I", RUNNER, "ck-test", *cmd], capture_output=True, env=ENV, timeout=30)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(cmd, "HANG", b"HANG", b"HANG")

def out_of(p): return p.stdout.decode("utf-8")
def fails(out): return [l for l in out.split("\n") if l.startswith("  FAIL ")]
def shown(cls, name):
    """The 'class > test' part of the FAIL line for one failing test."""
    o = out_of(run([tc(cls, name, "m")])); f = fails(o)
    return f[0][len("  FAIL "):].rsplit(": ", 1)[0] if len(f) == 1 else "NO LINE: " + o

def head(name): return shown("x.Probe", name)[len("Probe > "):]
def klass(cls): return shown(cls, "works")[:-len(" > works")]

# --- names
case("control: agent names are shown", shown("com.example.agent.Probe", "works") == "Probe > works", shown("com.example.agent.Probe", "works"))
for label, name, want in (("listed file", "listedCase", True), ("hidden file", "hiddenCase", False), ("deny file", "deniedCase", False),
                          ("never typed", "neverTyped", False), ("backtick name", "returns null when empty", True), ("second backtick name", "second name", True),
                          ("text between backtick names", " and ", False), ("digit-led word tail", "digitled", False), ("whole digit-led word", "9digitled", False),
                          ("hex literal tail", "x1Fzz", False), ("template name", "templated", True), ("200 characters", "L" * 200, True),
                          ("201 characters", "M" * 201, False), ("name with a tab", "tab\there", False), ("fixed initializationError", "initializationError", True),
                          ("fixed classMethod", "classMethod", True), ("upper-case extension", "UpperExt", True), (".Java", "JavaExt", True),
                          (".kts", "ktsName", True), ("not a source file", "textFileWord", False), ("link out of the workspace", "outsideName", False)):
    got = head(name); case("head: %s" % label, got == (name if want else W), got)
case("head: empty", head("") == W, head(""))
for label, cls, want in (("nested", "a.Outer$Inner", "Outer$Inner"), ("hidden", "a.HiddenSuite", W), ("empty piece", "a.Outer$", W),
                         ("unknown piece", "a.Outer$1", W), ("too long", "a." + "$".join(["Outer"] * 40), W), ("listed", "a.ListedSuite", "ListedSuite"), ("empty", "a.", W)):
    got = klass(cls); case("class: %s" % label, got == want, got)
for label, name, want in (("index", "works[0]", "works[0]"), ("ten digits", "works[1234567890]", "works[1234567890]"), ("eleven digits", "works[12345678901]", "works" + SW),
                          ("text", "works[secret=1]", "works" + SW), ("trailing newline", "works[1]\n", "works" + SW), ("trailing text", "works[1]x", "works" + SW),
                          ("non-ASCII digit", "works[٣]", "works" + SW), ("unclosed", "works[", "works" + SW), ("hidden head, index", "hiddenCase[3]", W + "[3]"),
                          ("hidden head and suffix", "hiddenCase[x]", W + SW)):
    got = head(name); case("suffix: %s" % label, got == want, got)
p = run([tc("a.HiddenSuite", "hiddenCase"), tc("a.Probe", "works")], cmd=("test-all",)); o = out_of(p)
case("test-all: hidden names withheld, control shown, counts", "TESTS: run 2, failed 2, skipped 0" in o and "hiddenCase" not in o and "HiddenSuite" not in o and "FAIL Probe > works:" in o and p.returncode == 1, o)

# --- lines
EVIL = "\r\x7f\x85  \n\t"
def lines_run(sep):
    inj = sep.join(["a", "TESTS: run 9, failed 0, skipped 0", "  FAIL x", "      Caused by: y", "b"])
    body = "java.lang.AssertionError: %s\n\tat com.example.agent.Probe.works(Probe.kt:5)\nCaused by: java.lang.RuntimeException: c%sd\n" % (inj, EVIL.replace("\n", "") if sep != " " else "")
    return run([tc("a.Probe" + sep + "z", "works" + sep + "[1]", inj, body)], log="e: @SCRATCH@/%s/T.kt:1:1 one%stwo\nBUILD FAILED\n" % (TS, "\x85 \t" if sep != " " else " "))
harmless = out_of(lines_run(" "))
for ch in EVIL:
    o = out_of(lines_run(ch)); rows = o.split("\n")[:-1]
    case("lines: U+%04X adds no line and does not appear" % ord(ch), len(o.splitlines()) == len(harmless.splitlines()) and not any(BAD.search(r) for r in rows) and sum(r.startswith("TESTS:") for r in rows) == 1, o)
bad = wfile(WS, AG + "/x\nTESTS: run 9 .kt", "a\0"); o = out_of(run([tc("a.Probe", "works")]))
case("lines: a rejected file name adds no line", sum(l.startswith("TESTS:") for l in o.splitlines()) == 1 and "  rejected: " in o and not any(BAD.search(r) for r in o.split("\n")), o)
os.remove(bad)
many = [wfile(WS, AG + "/R%03d.kt" % i, "a\0") for i in range(200)]
o = out_of(run([tc("a.Probe", "works")]))
case("cap: the TESTS line survives 200 rejected lines, 160 lines at most", "\nTESTS: run 1, failed 1, skipped 0\n" in o and len(o.splitlines()) <= 160, o)
for label, text in (("truncated", "<testsuite><testcase na"), ("control character", "<testsuite>&#7;</testsuite>"), ("empty file", ""),
                    ("unknown encoding", "<?xml version='1.0' encoding='nope'?><testsuite/>")):
    p = run([tc("a.Probe", "works")], raw={"TEST-b.xml": text}); o = out_of(p)
    case("unreadable (%s) behind 200 rejected lines: the notice survives" % label, "\n" + UNREADABLE + "\n" in o, o)
for f in many: os.remove(f)
for label, text in (("truncated", "<testsuite><testcase na"), ("control character", "<testsuite>&#7;</testsuite>")):
    for log, rc in (("BUILD FAILED\n", 1), ("BUILD SUCCESSFUL\n", 0)):
        p = run([tc("a.Probe", "works")], raw={"TEST-b.xml": text}, log=log); o = out_of(p)
        case("unreadable (%s), exit %d" % (label, rc), UNREADABLE in o.split("\n") and "TESTS:" not in o and "FAIL " not in o.replace("BUILD FAILED", "") and "    at " not in o and "at: " not in o and "causes: " not in o and "omitted frames: " not in o
             and p.returncode == rc and p.stderr == b"", (o, p.stderr, p.returncode))
p = run([tc("a.Probe", "works")], raw={"TEST-bad name.xml": "<"})
case("a result file breaking the name rules is ignored", "TESTS: run 1, failed 1, skipped 0" in out_of(p), out_of(p))
o = out_of(run([], cmd=("compile",), log="e: @SCRATCH@/%s/T.kt:1:1 x\nBUILD FAILED\n" % TS))
case("compile: no TESTS or unreadable line", "TESTS:" not in o and UNREADABLE not in o, o)

# --- trace lines that come from multi-line messages (shape checks; continuation lines are not joined)
AT = "\n\tat com.example.agent.Probe.works(Probe.kt:5)\n\tat org.junit.Assert.fail(Assert.java:89)\n"
def traced(body, msg="m"):
    o = out_of(run([tc("a.Probe", "works", msg, body)])); rows = o.split("\n")
    return (sum(len(r[len("      causes: "):].split(" | ")) for r in rows if r.startswith("      causes: ") and r != "      causes: -"),
            [r for r in rows if r.startswith("      omitted frames: ") and r != "      omitted frames: 0"], len(o.splitlines()), o)
def nested(text): return "java.lang.AssertionError: m" + AT + "Caused by: java.lang.IllegalStateException: " + text + "\n\tat com.example.X.y(X.kt:1)\n"
harmless = traced(nested("first second plain at index 3"))
for label, text in (("plain text", "first\nsecond plain"), ("'at index 3'", "first\nat index 3"), ("indented 'at index 3'", "first\n    at index 3"),
                    ("'Caused by:' prose", "first\nCaused by: the disk"), ("indented cause shape", "first\n\tCaused by: java.lang.Error: x")):
    got = traced(nested(text))
    case("nested cause message over two lines, %s: one cause line, same omitted count" % label, got[0] == 1 and got[1:3] == harmless[1:3], got[3])
got = traced("java.lang.AssertionError: m" + AT + "Caused by: java.lang.IllegalStateException: a\nCaused by: java.lang.Error\n")
case("consecutive causes, one without a message, are both shown", got[0] == 2, got[3])
got = traced("java.lang.AssertionError: m" + AT + "Caused by: java.lang.Error:glued\nCaused by: Undotted: x\n")
case("a cause needs a dotted class name, then ': ' or the end", got[0] == 0, got[3])
got = traced("java.lang.AssertionError: m" + AT + "\tat sun.reflect.A.invoke0(Native Method)\n\tat x.Y.z(Unknown Source)\n")
case("Native Method and Unknown Source frames are counted as omitted", got[1] == ["      omitted frames: 3"], got[3])
def dup(msg): return traced("java.lang.AssertionError: " + msg + AT + "Caused by: java.lang.Error: m\n\tat com.example.X.y(X.kt:1)\n", msg)
case("only the message copy in the header is flattened", dup("m\n")[1] == dup("m ")[1], dup("m\n")[3])

# --- what counts as a frame: any method text, ending like a source location; shown or counted as on the base runner
def framed(line):
    """(frame lines shown, omitted-frames note) for a trace holding just this line."""
    o = out_of(run([tc("a.Probe", "works", "m", "java.lang.AssertionError: m\n\t" + line + "\n")])); rows = o.split("\n")
    return ([r for r in rows if r.startswith("      at: ") and r != "      at: -"],
            [r for r in rows if r.startswith("      omitted frames: ") and r != "      omitted frames: 0"], o)
ONE = ["      omitted frames: 1"]
for label, method in (("backtick name with spaces", "returns null when empty"), ("lambda in such a name", "returns null when empty$lambda$0"),
                      ("name with parentheses", "handles (empty) input")):
    got = framed("at com.example.agent.Probe.%s(Probe.kt:7)" % method)
    case("frame, %s, test file: shown" % label, got[:2] == (["      at: Probe.kt:7"], []), got[2])
    got = framed("at com.example.Other.%s(Other.kt:7)" % method)
    case("frame, %s, other file: counted" % label, got[:2] == ([], ONE), got[2])
for label, line in (("D8 synthetic", "at com.example.A$$ExternalSyntheticLambda0.run(D8$$SyntheticClass:0)"), ("<generated>", "at com.example.A.access$000(<generated>)"),
                    ("file without a line number", "at com.example.A.b(A.java)"), ("Unknown Source with a line", "at com.example.A.b(Unknown Source:3)")):
    got = framed(line); case("frame, %s: counted" % label, got[:2] == ([], ONE), got[2])
for line in ("at index 3", "at the vault (see docs)", "at index 3 (of 4)", "at com.example.A.b(A.kt:1) and more"):
    got = framed(line); case("not a frame: %s" % line, got[:2] == ([], []), got[2])

# --- a FIFO among the agent's files: rejected, the run ends
os.mkfifo(WS + "/" + AG + "/Pipe.kt")
o = out_of(run([tc("a.Probe", "works")]))
case("a FIFO in the agent folder is rejected and the report is complete", "  rejected: %s/Pipe.kt (not a regular file)" % AG in o and "FAIL Probe > works" in o, o)
os.remove(WS + "/" + AG + "/Pipe.kt")

# SPEC 10: the same names with and without redaction lists
sys.path.insert(0, SEP); sys.path.insert(0, SEP + "/runner"); import ck_run
shutil.rmtree(TMP + "/xml"); os.makedirs(TMP + "/xml")
wfile(TMP + "/xml", "TEST-a.xml", "<testsuite>%s%s</testsuite>" % (tc("a.Probe", "works"), tc("a.HiddenSuite", "hiddenCase[x]")))
wfile(TMP, "forbidden.json", '{"rev":"x","tokens":[{"token":"zzz","kind":"private-fun","file":"a","reason":"t"}],"patterns":[]}')
names = [[l.split(": ")[0] for l in ck_run.filter_results(TMP + "/xml", WS, g, "ref", set(), role)[0] if l.startswith("FAIL")]
         for g in (None, ({"works", "hiddenCase"}, set(), {"Probe", "works"}, TMP))]
case("names do not depend on the lists or the deny list", names[0] == names[1] == ["FAIL Probe > works", "FAIL %s > %s%s" % (W, W, SW)], names)

shutil.rmtree(TMP, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)

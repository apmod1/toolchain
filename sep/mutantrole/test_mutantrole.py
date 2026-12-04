#!/usr/bin/env python3
"""Offline test of gen_test_names.py (names only, no bodies) and of `sb_ws.py build ck-mutant --inject TEST_NAMES.txt=TEST_NAMES.txt`,
on a throw-away git repository and temp dirs. Nothing touches ~/agent-ws, the real manifests or the CipherKey repository."""
import json, os, subprocess, sys, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__)); SEP = os.path.dirname(HERE); GEN = HERE + "/gen_test_names.py"
TMP = tempfile.mkdtemp(prefix="mutantrole_test_"); REPO = TMP + "/repo"; res = []
def sh(*cmd, cwd=None, env=None): return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-80s expect=%s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))
def wfile(rel, text):
    p = os.path.join(REPO, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)

TS = "app/src/test/java/com/example"; MS = "app/src/main/java/com/example"
os.makedirs(REPO); sh("git", "init", "-q", cwd=REPO); sh("git", "config", "user.email", "t@t", cwd=REPO); sh("git", "config", "user.name", "t", cwd=REPO)
wfile(TS + "/FooTest.kt", '''package com.example
import org.junit.Test
// @Test fun `commented out test`() {}
/* @Test
   fun `block commented test`() { SECRET_BLOCK_COMMENT } */
/** KDoc: class Phantom { @Test fun `kdoc test`() } */
class FooTest {
    private val secretValue = "@Test fun `inside a string`() {" // SECRET_FIELD_VALUE
    private val raw = """
        class RawClass { @Test fun `inside a raw string`() }
        SECRET_RAW_TEXT {
    """
    private val ch = '{'
    // @Test fun `line comment inside the class`() {}
    /* @Test fun `block comment inside the class`() {} */
    @Test
    fun `first test - with dashes and (parens)`() {
        val x = "}" + "SECRET_BODY_TOKEN"
        helperNotATest(x)
    }

    @Test fun plainIdentifierTest() { assertEquals(1, 1) }
    @org.junit.Test
    fun qualifiedAnnotationTest() {}
    @Test(expected = IllegalStateException::class)
    fun annotationWithArgsTest() {}
    @Ignore @Test
    fun `second annotation before fun`() {}
    @Test fun <T> genericTest() {}
    fun helperNotATest(s: String) { /* SECRET_HELPER_BODY */ }
    @Before fun setUp() {}
    @Test
    fun `after a lambda body`() { listOf(1).forEach { println("{") } }

    class Nested {
        @Test fun nestedTest() {}
    }
    @Test fun `back in the outer one after the nested one`() {}
}

class NoTestsHere { fun a() { SECRET_NOT_A_TEST } }
object Helpers { @Test fun notInAClass() {} }
''')
wfile(TS + "/Support.kt", "package com.example\nclass FakeKeyStore { fun SECRET_SUPPORT_REFLECTION() { javaClass.getDeclaredField(\"x\") } }\n")
wfile(TS + "/BarTest.java", "public class BarTest { @Test public void javaTest() {} }\n")
wfile(TS + "/notes.txt", "class Skip { @Test fun `in a txt`() {} }\n")
wfile(TS + "/ZedTest.kt", "class ZedTest {\n  @Test fun `z one`() {}\n}\n")
wfile(MS + "/Prod.kt", "class Prod { @Test fun `production file must not be read`() {} }\n")
for rel in ("build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradlew", "app/build.gradle.kts"): wfile(rel, "// %s\n" % rel)
wfile(MS + "/A.kt", "fun a() = 1\n")
sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "base", cwd=REPO); REV = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout.strip()
GD = REPO + "/.git"

OUT = TMP + "/TEST_NAMES.txt"
p = sh(sys.executable, "-I", GEN, "--git-dir", GD, "--rev", REV, "--out", OUT); txt = open(OUT).read(); lines = txt.splitlines()
case("generator exits 0", "0", str(p.returncode))
case("summary line counts classes and names", "yes", "yes" if "wrote %s: 3 class(es), 10 test name(s)" % OUT in p.stdout else "no: " + p.stdout)
exp = ["FooTest",
       "  first test - with dashes and (parens)", "  plainIdentifierTest", "  qualifiedAnnotationTest", "  annotationWithArgsTest", "  second annotation before fun", "  genericTest",
       "  after a lambda body", "  back in the outer one after the nested one", "FooTest.Nested", "  nestedTest", "ZedTest", "  z one"]
case("exact output: classes sorted, names in declaration order, nested class as Outer.Inner", "yes", "yes" if lines == exp else "no: %r" % lines)
for leak in ("SECRET_BODY_TOKEN", "SECRET_FIELD_VALUE", "SECRET_RAW_TEXT", "SECRET_BLOCK_COMMENT", "SECRET_HELPER_BODY", "SECRET_NOT_A_TEST", "SECRET_SUPPORT_REFLECTION", "assertEquals", "getDeclaredField",
             "helperNotATest", "setUp", "secretValue", "FakeKeyStore", "Support", "NoTestsHere", "Helpers", "Phantom", "RawClass", "Prod", "kdoc", "commented out", "inside a string", "inside a raw string",
             "line comment inside", "block comment inside", "in a txt", "javaTest", "BarTest", "notInAClass", "IllegalStateException", "package", "import", "{", "}", "=", ";", "@", "fun ", "class ", "String", "forEach", "println"):
    case("TEST_NAMES.txt has none of: %s" % leak, "absent", "absent" if leak not in txt else "LEAKED")
case("every line is a class name or a two-space indented test name", "yes", "yes" if all(l.startswith("  ") or l and not l.startswith(" ") for l in lines) else "no")
# a body line never appears: the set of words only comes from names
case("file ends with one newline and has no blank line", "yes", "yes" if txt.endswith("\n") and "\n\n" not in txt else "no")
# determinism and the default git dir argument handling
p2 = sh(sys.executable, "-I", GEN, "--git-dir", GD, "--rev", REV, "--out", TMP + "/again.txt"); case("two runs give the same file", "yes", "yes" if open(TMP + "/again.txt").read() == txt else "no")
p3 = sh(sys.executable, "-I", GEN, "--git-dir", GD, "--rev", "nonexistent-rev", "--out", TMP + "/none.txt"); case("unknown revision -> exit 1, no output file", "yes", "yes" if p3.returncode != 0 and not os.path.exists(TMP + "/none.txt") else "no")
# a revision without tests
sh("git", "checkout", "-q", "--orphan", "empty", cwd=REPO); sh("git", "rm", "-rqf", ".", cwd=REPO); wfile("README.md", "x\n"); sh("git", "add", "-A", cwd=REPO); sh("git", "commit", "-qm", "e", cwd=REPO)
p4 = sh(sys.executable, "-I", GEN, "--git-dir", GD, "--rev", "HEAD", "--out", TMP + "/empty.txt"); case("a revision without tests -> empty file, 0 classes", "yes", "yes" if open(TMP + "/empty.txt").read() == "" and "0 class(es), 0 test name(s)" in p4.stdout else "no")
sh("git", "checkout", "-q", "master", cwd=REPO) if sh("git", "rev-parse", "--verify", "master", cwd=REPO).returncode == 0 else sh("git", "checkout", "-q", REV, cwd=REPO)
# the generator reads git only: the repository working tree and HEAD are unchanged by it
head0 = sh("git", "rev-parse", "HEAD", cwd=REPO).stdout; sh(sys.executable, "-I", GEN, "--git-dir", GD, "--rev", REV, "--out", TMP + "/x.txt"); case("generator leaves HEAD alone", "yes", "yes" if sh("git", "rev-parse", "HEAD", cwd=REPO).stdout == head0 else "no")

# --- sb_ws build ck-mutant --inject TEST_NAMES.txt=TEST_NAMES.txt (the role from the real roles.json, workspace moved to a temp dir)
WS = TMP + "/ws"; roles = json.load(open(SEP + "/roles.json")); H = os.path.expanduser("~")
rj = json.dumps({"roles": {"ck-mutant": roles["roles"]["ck-mutant"]}}).replace(H + "/agent-ws", WS); CFG = TMP + "/roles.json"; open(CFG, "w").write(rj)
ENV = dict(os.environ, SEP_ROLES=CFG, SEP_GIT_DIR=GD, SEP_MANIFESTS=TMP + "/manifests", SEP_COLLECTED=TMP + "/collected", SEP_WS_ANY_DEST="1", PYTHONDONTWRITEBYTECODE="1")
def tool(*a, cwd=TMP): return subprocess.run([sys.executable, "-I", SEP + "/sb_ws.py", *a], capture_output=True, text=True, env=ENV, cwd=cwd)
b = tool("build", "ck-mutant", "--rev", REV, "--inject", OUT + "=TEST_NAMES.txt"); W = WS + "/ck-mutant"
case("sb_ws build ck-mutant with --inject works", "0", str(b.returncode))
files = sorted(os.path.relpath(os.path.join(a, f), W) for a, _, fs in os.walk(W) for f in fs)
case("workspace holds production, build files and TEST_NAMES.txt", "yes", "yes" if MS + "/A.kt" in files and "app/build.gradle.kts" in files and "TEST_NAMES.txt" in files else "no: %r" % files)
case("workspace holds NO test file and no test text anywhere", "yes", "yes" if not any(f.startswith("app/src/test") for f in files) and not any("SECRET_" in open(os.path.join(W, f), errors="replace").read() for f in files) else "no")
case("workspace TEST_NAMES.txt equals the generated names", "yes", "yes" if open(W + "/TEST_NAMES.txt").read() == txt else "no")
case("the injected file is recorded in the manifest", "yes", "yes" if "TEST_NAMES.txt" in json.load(open(TMP + "/manifests/ck-mutant.json"))["injected"] else "no")
s0 = tool("status", "ck-mutant").stdout; case("status right after the build: nothing changed", "yes", "yes" if "accepted 0, rejected 0, deleted 0" in s0 else "no: " + s0)
os.makedirs(W + "/mutants"); open(W + "/mutants/MUTANTS.json", "w").write("[]"); open(W + "/mutants/other.json", "w").write("[]"); open(W + "/TEST_NAMES.txt", "a").write("edited\n"); open(W + "/" + MS + "/A.kt", "a").write("// edit\n")
s1 = tool("status", "ck-mutant").stdout
case("only mutants/MUTANTS.json is ACCEPTED", "yes", "yes" if "ACCEPT added    mutants/MUTANTS.json" in s1 and s1.count("ACCEPT") == 1 else "no: " + s1)
case("another file in mutants/, TEST_NAMES.txt and a production file are REJECTED", "yes", "yes" if all(("REJECT " in s1 and x in s1) for x in ("mutants/other.json", "TEST_NAMES.txt", MS + "/A.kt")) and s1.count("REJECT") == 3 else "no: " + s1)
shutil.rmtree(TMP, ignore_errors=True); print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

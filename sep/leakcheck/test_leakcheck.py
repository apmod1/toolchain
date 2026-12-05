#!/usr/bin/env python3 -I
"""Offline test for gen_forbidden.py and leakcheck.py (own fixture, temp git repo).

    python3 -I test_leakcheck.py            run the tests
    python3 -I test_leakcheck.py --mutants  mutation sanity check (breaks copies of the tools)

Environment: LEAKCHECK_SCRIPT / GEN_SCRIPT override the tool paths (used by --mutants).
The real repository is never touched.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAK = os.environ.get("LEAKCHECK_SCRIPT", os.path.join(HERE, "leakcheck.py"))
GEN = os.environ.get("GEN_SCRIPT", os.path.join(HERE, "gen_forbidden.py"))

FIXTURE_MAIN = '''package com.example.fx

import android.content.Context

class VaultApi(private val internalHelperStore: Int, val publicCtorProperty: Int) {

    fun publicUnlock(passphrase: String): Boolean {
        val unlockedFlag = unlockInternalCheck()
        fun innerLocalHelper(): Int = 1
        val prefs = context.getSharedPreferences(SESSION_STORE, 0)
        return unlockedFlag && innerLocalHelper() > 0
    }

    fun sharedApiName(): Int = 1

    private fun unlockInternalCheck(): Boolean = true

    private fun tiny(): Int = 0          // too short for a token

    private fun message(): String = ""    // stop-list word

    private val sequence = 1              // plain single word

    protected open fun protectedHook(): Int = 2

    internal fun internalOnlyThing(): Int = 3

    companion object {
        private const val SECRET_MARKER = "internal_marker_value"
        const val PUBLIC_LIMIT = "public_limit_key"
        private const val PREF_FLAG = "persisted_flag_key"
        private const val STORE_ALIAS = "persisted_alias_v1"
        private const val SESSION_STORE = "persisted_via_usage"
        private val KEY_THING = stringPreferencesKey("datastore_thing_key")
    }
}
'''
FIXTURE_OTHER = '''package com.example.fx

class OtherThing {
    private fun sharedApiName(): Int = 5   // same name as a public function elsewhere
    private val OtherCounter = 0
}

private class HiddenHelperClass {
    fun memberOfHiddenClass(): Int = 1
}
'''
ALLTOK_HIDDEN = ["unlockInternalCheck", "innerLocalHelper", "internalHelperStore", "protectedHook",
                 "internalOnlyThing", "SECRET_MARKER", "internal_marker_value", "HiddenHelperClass",
                 "memberOfHiddenClass"]


def run(cmd, **kw):
    return subprocess.run([sys.executable, "-I"] + cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, **kw)


def git(repo, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
    env.pop("GIT_DIR", None)
    subprocess.run(["git", "-C", repo, "-c", "commit.gpgsign=false"] + list(args), check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="leakcheck_test_", dir=HERE)
        repo = os.path.join(cls.tmp, "repo")
        d = os.path.join(repo, "app", "src", "main", "java", "com", "example", "fx")
        os.makedirs(d)
        for fn, body in (("VaultApi.kt", FIXTURE_MAIN), ("OtherThing.kt", FIXTURE_OTHER)):
            with open(os.path.join(d, fn), "w") as fh:
                fh.write(body)
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "fixture")
        cls.forbidden = os.path.join(cls.tmp, "forbidden.json")
        r = run([GEN, "--git-dir", os.path.join(repo, ".git"), "--rev", "HEAD", "--out", cls.forbidden])
        assert r.returncode == 0, r.stderr
        with open(cls.forbidden) as fh:
            cls.data = json.load(fh)
        cls.tokens = {t["token"] for t in cls.data["tokens"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def check(self, text, *extra, forbidden=None):
        p = os.path.join(self.tmp, "text.md")
        with open(p, "w") as fh:
            fh.write(text)
        return run([LEAK, "--forbidden", forbidden or self.forbidden] + list(extra) + [p])


class GenTests(Base):
    def test_private_function_forbidden(self):
        for t in ("unlockInternalCheck", "protectedHook", "internalOnlyThing", "HiddenHelperClass"):
            self.assertIn(t, self.tokens)

    def test_private_ctor_property_and_local_helper_forbidden(self):
        self.assertIn("internalHelperStore", self.tokens)
        self.assertIn("innerLocalHelper", self.tokens)

    def test_member_of_private_class_forbidden(self):
        self.assertIn("memberOfHiddenClass", self.tokens)

    def test_private_constant_name_and_string_value_forbidden(self):
        self.assertIn("SECRET_MARKER", self.tokens)
        self.assertIn("internal_marker_value", self.tokens)

    def test_public_name_never_forbidden_even_if_private_twin(self):
        self.assertNotIn("sharedApiName", self.tokens)
        for t in ("publicUnlock", "VaultApi", "publicCtorProperty", "PUBLIC_LIMIT", "passphrase"):
            self.assertNotIn(t, self.tokens)
        self.assertIn("sharedApiName", {r["token"] for r in self.data["removed"]})

    def test_persisted_state_not_forbidden(self):
        for v in ("public_limit_key", "persisted_flag_key", "persisted_alias_v1",
                  "persisted_via_usage", "datastore_thing_key"):
            self.assertNotIn(v, self.tokens, v)
        borderline = {b["name"] for b in self.data["borderline"]}
        self.assertIn("SESSION_STORE", borderline)   # usage-only evidence is listed as borderline

    def test_stop_list_words_not_forbidden(self):
        for t in ("tiny", "message", "sequence"):
            self.assertNotIn(t, self.tokens)
        why = {r["token"]: r["why"] for r in self.data["removed"]}
        self.assertEqual(why.get("tiny"), "short")
        self.assertEqual(why.get("message"), "stop-word")
        self.assertEqual(why.get("sequence"), "plain-word")

    def test_patterns_present(self):
        names = {p["name"] for p in self.data["patterns"]}
        self.assertTrue({"kt-file-with-line", "stack-frame"} <= names)


class CheckTests(Base):
    def test_hit_reports_file_line_token_kind_context(self):
        r = self.check("first line\nthe unlockInternalCheck() call is slow\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("text.md:2:", r.stdout)
        self.assertIn("unlockInternalCheck", r.stdout)
        self.assertIn("[private-fun]", r.stdout)
        self.assertIn("the unlockInternalCheck() call is slow", r.stdout.replace("\n", " "))

    def test_context_is_40_chars(self):
        line = "x" * 60 + " unlockInternalCheck " + "y" * 60
        r = self.check(line + "\n")
        ctx = r.stdout.split("...")[1]
        self.assertEqual(len(ctx), 40)

    def test_private_constant_value_hit(self):
        self.assertEqual(self.check("stored as internal_marker_value here").returncode, 1)

    def test_clean_text_exit_0(self):
        r = self.check("The publicUnlock function takes a passphrase and returns a Boolean.\n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_public_and_persisted_strings_clean(self):
        r = self.check("Key public_limit_key and persisted_alias_v1 and datastore_thing_key; sharedApiName()\n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_whole_word_only(self):
        for text in ("unlockInternalCheckAll", "preunlockInternalCheck", "my_unlockInternalCheck",
                     "unlockInternalCheck2", "xunlockInternalCheck()", "$unlockInternalCheck"):
            self.assertEqual(self.check(text + "\n").returncode, 0, text)
        for text in ("unlockInternalCheck", "(unlockInternalCheck)", "`unlockInternalCheck`",
                     "unlockInternalCheck.", "a.unlockInternalCheck()", "-unlockInternalCheck-"):
            self.assertEqual(self.check(text + "\n").returncode, 1, text)

    def test_case_sensitive(self):
        self.assertEqual(self.check("UNLOCKINTERNALCHECK unlockinternalcheck\n").returncode, 0)

    def test_line_number_patterns(self):
        for text in ("see VaultApi.kt:123", "VaultApi.kt#L12", "see line 42 of VaultApi.kt",
                     "in VaultApi.kt around line 7", "at com.example.fx.VaultApi.run(VaultApi.kt)"):
            r = self.check(text + "\n")
            self.assertEqual(r.returncode, 1, text)
            self.assertIn("[pattern]", r.stdout)
        for text in ("on line 42 of the log", "the file VaultApi.kt exists", "at com.example only"):
            self.assertEqual(self.check(text + "\n").returncode, 0, text)

    def test_allow_file_silences_exactly_listed_token(self):
        allow = os.path.join(self.tmp, "allow.txt")
        with open(allow, "w") as fh:
            fh.write("# header\nunlockInternalCheck   # used in the public glossary\n")
        text = "unlockInternalCheck and protectedHook\n"
        r = self.check(text, "--allow-file", allow)
        self.assertEqual(r.returncode, 1)
        self.assertIn("protectedHook", r.stdout)
        self.assertNotIn("HIT unlockInternalCheck", r.stdout)
        self.assertIn("allowed: unlockInternalCheck x1 (used in the public glossary)", r.stdout)
        r = self.check("unlockInternalCheck\n", "--allow-file", allow)
        self.assertEqual(r.returncode, 0)
        self.assertIn("allowed:", r.stdout)       # silenced visibly

    def test_allow_file_needs_comment(self):
        allow = os.path.join(self.tmp, "allow_bad.txt")
        with open(allow, "w") as fh:
            fh.write("unlockInternalCheck\n")
        self.assertEqual(self.check("x\n", "--allow-file", allow).returncode, 2)

    def test_exit_2_cases(self):
        self.assertEqual(self.check("x\n", forbidden=os.path.join(self.tmp, "nope.json")).returncode, 2)
        self.assertEqual(run([LEAK, "--forbidden", self.forbidden, os.path.join(self.tmp, "nofile")]).returncode, 2)
        self.assertEqual(run([LEAK, "--forbidden", self.forbidden]).returncode, 2)
        bad = os.path.join(self.tmp, "bad.json")
        with open(bad, "w") as fh:
            fh.write("{not json")
        self.assertEqual(self.check("x\n", forbidden=bad).returncode, 2)

    def test_stdin(self):
        r = subprocess.run([sys.executable, "-I", LEAK, "--forbidden", self.forbidden, "-"],
                           input="call unlockInternalCheck now\n", stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("<stdin>:1:", r.stdout)

    def test_report_prints_only_hit_tokens(self):
        r = self.check("one unlockInternalCheck only\n")
        out = r.stdout + r.stderr
        for t in self.tokens - {"unlockInternalCheck"}:
            if t in out:
                self.assertIn(t, "one unlockInternalCheck only", "leaked unhit token " + t)
        self.assertNotIn("protectedHook", out)
        self.assertNotIn("internal_marker_value", out)
        self.assertNotIn("forbidden", out.replace("forbidden list", ""))

    def test_clean_run_prints_no_tokens(self):
        r = self.check("nothing to see\n")
        for t in self.tokens:
            self.assertNotIn(t, r.stdout + r.stderr)

    def test_every_token_is_a_hit_when_present(self):
        for t in sorted(self.tokens):
            self.assertEqual(self.check("x %s y\n" % t).returncode, 1, t)


# ---------------------------------------------------------------- mutation sanity
MUTANTS = [
    ("drop whole-word boundary (leakcheck)", "LEAK",
     'r"(?<![A-Za-z0-9_$])(?:" + alts + r")(?![A-Za-z0-9_$])"', 'r"(?:" + alts + r")"'),
    ("ignore the allow-file (leakcheck)", "LEAK",
     "allowed = load_allow(allow_path) if allow_path else {}", "allowed = {}"),
    ("treat everything as a hit (leakcheck)", "LEAK",
     'r"(?<![A-Za-z0-9_$])(?:" + alts + r")(?![A-Za-z0-9_$])"', 'r"[A-Za-z_]\\w*"'),
    ("case-insensitive matching (leakcheck)", "LEAK",
     '")(?![A-Za-z0-9_$])")', '")(?![A-Za-z0-9_$])", re.I)'),
    ("always exit 0 (leakcheck)", "LEAK",
     "return 1 if hits else 0", "return 0"),
    ("print every token in the report (leakcheck)", "LEAK",
     'print("leakcheck: %d hit(s)" % len(hits))',
     'print("leakcheck: %d hit(s)" % len(hits)); print(" ".join(toks))'),
    ("missing forbidden.json no longer exit 2 (leakcheck)", "LEAK",
     'die("cannot read forbidden list %s: %s" % (path, e.strerror))', "data = {'tokens': []}"),
    ("drop the stop-list (gen)", "GEN",
     "def stop_reason(name):", "def stop_reason(name):\n    return None"),
    ("keep names that are also public (gen)", "GEN",
     "        if tok in public:\n", "        if False:\n"),
    ("forbid persisted-state values (gen)", "GEN",
     "            if by_name or by_usage:", "            if False:"),
    ("ignore private constant values (gen)", "GEN",
     "            val = string_value(d, None)\n", "            val = None\n"),
    ("drop line-number patterns (gen)", "GEN",
     '"patterns": PATTERNS,', '"patterns": [],'),
]


def mutation_check():
    tmp = tempfile.mkdtemp(prefix="leakcheck_mut_", dir=HERE)
    bad = 0
    try:
        for label, which, old, new in MUTANTS:
            src = LEAK if which == "LEAK" else GEN
            with open(src) as fh:
                text = fh.read()
            if text.count(old) != 1:
                print("MUTANT NOT APPLICABLE (%d matches): %s" % (text.count(old), label))
                bad += 1
                continue
            mp = os.path.join(tmp, "mutant_%s.py" % which.lower())
            with open(mp, "w") as fh:
                fh.write(text.replace(old, new))
            env = dict(os.environ)
            env["LEAKCHECK_SCRIPT" if which == "LEAK" else "GEN_SCRIPT"] = mp
            r = subprocess.run([sys.executable, "-I", os.path.abspath(__file__)], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            tail = [l for l in r.stderr.strip().split("\n") if l][-1:]
            failed = r.returncode != 0
            print("%-58s %s  %s" % (label, "KILLED" if failed else "SURVIVED", " ".join(tail)))
            if not failed:
                bad += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("mutants: %d, killed: %d, survived/not applicable: %d" % (len(MUTANTS), len(MUTANTS) - bad, bad))
    return 1 if bad else 0


CTOR_LEAK_MAIN = '''package com.example.ctor

class Shown(private val hiddenCtorProp: Int, sharedCtorParam: Int) {   # plain parameter: only the constructor rule makes it public
    fun use(): Int = sharedCtorParam + hiddenCtorProp
}
'''

CTOR_LEAK_OTHER = '''package com.example.ctor

class Other {
    private fun sharedCtorParam(): Int = 3
    private fun lonelyHelper(): Int = 4
}
'''


class CtorLeakTests(unittest.TestCase):
    """A public constructor parameter is part of the public signature: its name must not be forbidden, even when a
    private member elsewhere has the same name. A private constructor property must be forbidden."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = os.path.join(cls.tmp.name, "repo")
        d = os.path.join(cls.repo, "app", "src", "main", "java", "com", "example", "ctor")
        os.makedirs(d)
        for fn, body in (("Shown.kt", CTOR_LEAK_MAIN), ("Other.kt", CTOR_LEAK_OTHER)):
            with open(os.path.join(d, fn), "w") as f:
                f.write(body)
        subprocess.run(["git", "init", "-q", cls.repo], check=True)
        subprocess.run(["git", "add", "-A"], cwd=cls.repo, check=True)
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "fixture"], cwd=cls.repo, check=True)
        out = os.path.join(cls.tmp.name, "forbidden.json")
        r = subprocess.run([sys.executable, "-I", GEN, "--git-dir", os.path.join(cls.repo, ".git"), "--rev", "HEAD",
                            "--out", out], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert r.returncode == 0, r.stderr.decode()
        with open(out) as f:
            cls.tokens = {t["token"] for t in json.load(f)["tokens"]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_public_constructor_parameter_is_not_forbidden(self):
        self.assertNotIn("sharedCtorParam", self.tokens)

    def test_private_constructor_property_is_forbidden(self):
        self.assertIn("hiddenCtorProp", self.tokens)

    def test_unrelated_private_helper_is_still_forbidden(self):
        self.assertIn("lonelyHelper", self.tokens)



if __name__ == "__main__":
    if "--mutants" in sys.argv:
        sys.exit(mutation_check())
    unittest.main()

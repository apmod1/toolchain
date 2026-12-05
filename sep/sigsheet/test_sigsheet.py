#!/usr/bin/env python3
"""Offline tests for gen_signatures.py. Builds its own Kotlin fixture in a temporary git
repository. Set SIGSHEET_GEN to test a different copy of the generator (mutation runs)."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.environ.get("SIGSHEET_GEN", os.path.join(HERE, "gen_signatures.py"))

VAULT = '''package fx

import foo.Bar
import kotlinx.coroutines.withContext

/**
 * Stores secrets safely and never logs them.
 *
 * Second paragraph mentions the unrelated marker zzsecondpara.
 */
class Vault(
    private val store: Map<String, String>,
    val name: String = "x",
    timeoutMillis: Long = DEFAULT_TIMEOUT
) : Base(),
    Closeable {
    private val hiddenCounter = 0
    internal val internalThing = 1
    val visible: Int = 3
    var flag: Boolean = false
        private set

    /** Locks the vault now. */
    fun lock() {
        hiddenHelper()
        val bodymarker_xyz = "inside a body"
    }

    /** Uses [hiddenHelper] internally. */
    fun secondary() {}

    /**
     * Loads one entry.
     * Safe to call from any thread.
     */
    suspend fun load(
        id: String,
        retries: Int = 3,
        cb: (String) -> Unit = {}
    ): Result<List<String>> = withContext(dispatcher) {
        hiddenHelper().toString()
    }

    fun readToken(): String? = prefs.getString(TOKEN_K, null)

    override fun close() {}

    private fun hiddenHelper(): Int = 0
    internal fun internalHelper() {}
    protected fun protectedHelper() {}

    private class Secret(val s: String)
    internal class InternalBox

    companion object {
        const val MAX = 12
        const val NAME = "vault"
        const val TIMEOUT_MS = 5 * 60 * 1000L
        private const val DEFAULT_TIMEOUT = 5L
        private const val PREFS_FILE_PREFS = "fx_prefs"
        private const val TOKEN_K = "tok"
        private const val NOISE = "noise_value"
        private val KEY_X = stringPreferencesKey("x_key")
        private const val MY_ALIAS = "fx_alias_v1"
    }
}
'''

MODELS = '''package fx.model

enum class Level(val label: String) {
    LOW("l"),
    /** High. */
    HIGH("h");

    val isHigh: Boolean
        get() = this == HIGH
}

sealed class Result2 {
    data class Ok(val data: ByteArray, val n: Int = 0) : Result2()
    object Nothing2 : Result2()
}

interface Sealer {
    fun seal(plain: ByteArray): ByteArray
    fun seal(plain: ByteArray, aad: ByteArray): ByteArray = seal(plain)
}

object Codec {
    fun <T : Any> encode(x: T): String = x.toString()
}

fun String.shout(times: Int = 1): String = this.uppercase().repeat(times)

private fun topSecret() {}

internal fun topInternal() {}

class Stateful {
    @Volatile
    var counter: Int = 0

    fun bump() = counter++
}
'''


def sh(*args, cwd=None, env=None):
    e = dict(os.environ)
    e.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
              "GIT_COMMITTER_EMAIL": "t@t"})
    if env:
        e.update(env)
    return subprocess.run(args, cwd=cwd, env=e, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = os.path.join(cls.tmp.name, "repo")
        d = os.path.join(cls.repo, "app", "src", "main", "java", "fx")
        os.makedirs(os.path.join(d, "model"))
        with open(os.path.join(d, "Vault.kt"), "w") as f:
            f.write(VAULT)
        with open(os.path.join(d, "model", "Models.kt"), "w") as f:
            f.write(MODELS)
        sh("git", "init", "-q", cls.repo)
        sh("git", "add", "-A", cwd=cls.repo)
        sh("git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture", cwd=cls.repo)
        cls.git_dir = os.path.join(cls.repo, ".git")
        cls.sheet = cls.generate("2026-01-01")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def run_gen(cls, *args):
        return subprocess.run([sys.executable, "-I", GEN, "--git-dir", cls.git_dir, "--rev", "HEAD"] + list(args),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    @classmethod
    def generate(cls, date, name="sheet.md"):
        out = os.path.join(cls.tmp.name, name)
        r = cls.run_gen("--out", out, "--date", date)
        assert r.returncode == 0, r.stderr.decode()
        with open(out) as f:
            return f.read()


class SignatureTests(Base):
    def test_header(self):
        s = self.sheet
        self.assertIn("GENERATED FILE", s)
        self.assertIn("do not edit", s)
        self.assertIn("Revision: HEAD", s)
        self.assertIn("Generated: 2026-01-01", s)

    def test_public_class_members(self):
        s = self.sheet
        self.assertIn("## fx.Vault", s)
        self.assertIn("Kind: class", s)
        self.assertIn("`val visible: Int`", s)
        self.assertIn("`fun lock()`", s)
        self.assertIn("Supertypes: `Base`, `Closeable`", s)

    def test_private_absent(self):
        s = self.sheet
        for n in ("hiddenCounter", "hiddenHelper", "Secret", "DEFAULT_TIMEOUT", "TOKEN_K", "NOISE", "KEY_X",
                  "PREFS_FILE_PREFS", "MY_ALIAS", "topSecret"):
            self.assertNotIn(n, s, n)

    def test_internal_and_protected_absent(self):
        s = self.sheet
        for n in ("internalThing", "internalHelper", "InternalBox", "protectedHelper", "topInternal"):
            self.assertNotIn(n, s, n)

    def test_private_setter_shown_as_val(self):
        self.assertIn("`val flag: Boolean`", self.sheet)

    def test_constructor_params_and_defaults(self):
        s = self.sheet
        # Option C (owner decision 2026-12-05): `private val store` is a required constructor ARGUMENT, so its TYPE is listed in position
        # (a test must be able to construct the class), but its NAME is withheld and the property itself is not listed.
        self.assertIn("Constructor: `(Map<String, String>, name: String = ..., timeoutMillis: Long = ...)`", s)
        self.assertNotIn("store", s)
        self.assertNotIn('= "x"', s)
        self.assertNotIn("DEFAULT", s)

    def test_multiline_signature_defaults_suspend(self):
        self.assertIn("`suspend fun load(id: String, retries: Int = ..., cb: (String) -> Unit = ...): Result<List<String>>`",
                      self.sheet)

    def test_override(self):
        self.assertIn("`override fun close()`", self.sheet)

    def test_no_bodies(self):
        s = self.sheet
        self.assertNotIn("bodymarker_xyz", s)
        self.assertNotIn("inside a body", s)
        self.assertNotIn("withContext", s)
        self.assertNotIn("{", s.replace("{...}", ""))

    def test_companion_constants_with_values(self):
        s = self.sheet
        self.assertIn("`const val MAX: Int` = `12`", s)
        self.assertIn('`const val NAME: String` = `"vault"`', s)
        self.assertIn("`const val TIMEOUT_MS: Long` = `300000`", s)
        self.assertIn("accessed as `Vault.<name>`", s)

    def test_enum_sealed_interface_object_extension(self):
        s = self.sheet
        self.assertIn("## fx.model.Level", s)
        self.assertIn("Kind: enum class", s)
        self.assertIn("Entries: LOW, HIGH", s)
        self.assertIn("## fx.model.Result2.Ok", s)
        self.assertIn("Kind: sealed class", s)
        self.assertIn("Kind: data class", s)
        self.assertIn("`(data: ByteArray, n: Int = ...)`", s)
        self.assertIn("Supertypes: `Result2`", s)
        self.assertIn("## fx.model.Sealer", s)
        self.assertIn("Kind: interface", s)
        self.assertIn("`fun seal(plain: ByteArray): ByteArray`", s)
        self.assertIn("`fun seal(plain: ByteArray, aad: ByteArray): ByteArray`", s)
        self.assertIn("## fx.model.Codec", s)
        self.assertIn("Kind: object", s)
        self.assertIn("`fun <T : Any> encode(x: T): String`", s)
        self.assertIn("`fun String.shout(times: Int = ...): String`", s)
        self.assertIn("`var counter: Int`", s)
        self.assertIn("`fun bump(): (inferred)`", s)
        self.assertIn("`val isHigh: Boolean`", s)

    def test_persisted_state(self):
        s = self.sheet
        part = s.split("## Persisted state")[1].split("## Documented guarantees")[0]
        self.assertIn("`tok`", part)            # private const used as a prefs key
        self.assertIn("`fx_prefs`", part)       # prefs file name by name heuristic
        self.assertIn("`x_key`", part)          # DataStore key
        self.assertIn("`fx_alias_v1`", part)    # KeyStore alias
        self.assertIn("fx.Vault", part)
        self.assertNotIn("noise_value", s)      # private const that is not persisted
        self.assertNotIn("`5`", part)

    def test_kdoc(self):
        s = self.sheet
        g = s.split("## Documented guarantees")[1]
        self.assertIn("Stores secrets safely and never logs them.", g)
        self.assertIn("Locks the vault now.", g)
        self.assertIn("Loads one entry. Safe to call from any thread.", g)
        self.assertNotIn("zzsecondpara", s)
        self.assertNotIn("Uses [", s)           # skipped: names a private member

    def test_no_paths_or_line_numbers(self):
        s = self.sheet
        self.assertNotIn(".kt", s)
        self.assertNotIn("Vault.kt", s)
        self.assertNotIn("app/src", s)
        self.assertNotIn("java/fx", s)
        self.assertIsNone(re.search(r"(?i)\bline\s*\d", s))
        self.assertIsNone(re.search(r"\.\w+:\d+", s))

    def test_deterministic(self):
        a = self.generate("2026-01-01", "a.md")
        b = self.generate("2030-05-05", "b.md")
        strip = lambda t: "\n".join(l for l in t.split("\n") if not l.startswith("- Generated:"))
        self.assertEqual(strip(a).encode(), strip(b).encode())
        self.assertNotEqual(a, b)
        c = self.generate("2026-01-01", "c.md")
        self.assertEqual(a.encode(), c.encode())


class SelfcheckTests(Base):
    def selfcheck(self, text):
        p = os.path.join(self.tmp.name, "sc.md")
        with open(p, "w") as f:
            f.write(text)
        return self.run_gen("--selfcheck", "--out", p)

    def test_clean_sheet_passes(self):
        r = self.selfcheck(self.sheet)
        self.assertEqual(r.returncode, 0, r.stdout.decode())

    def test_injected_private_name_fails(self):
        for name in ("hiddenHelper", "internalThing", "protectedHelper", "InternalBox", "topSecret"):
            r = self.selfcheck(self.sheet + "\n- `fun %s()`\n" % name)
            self.assertEqual(r.returncode, 1, name)
            self.assertIn(name, r.stdout.decode())

    def test_injected_file_reference_fails(self):
        r = self.selfcheck(self.sheet + "\nsee Vault.kt:12\n")
        self.assertEqual(r.returncode, 1)

    def test_public_name_is_not_flagged(self):
        r = self.selfcheck(self.sheet + "\nlock close load\n")
        self.assertEqual(r.returncode, 0)




CTOR_FIXTURE = '''package fx2

internal interface HiddenContract {
    fun hiddenOp(): Int
}

internal class HiddenThing

class Shown(
    private val privateProp: Int,
    val publicProp: Int,
    publicParam: Int,
    protected val protectedProp: Long,
    internal val internalProp: String = "d",
    private val hiddenTyped: HiddenThing
) : HiddenContract {
    override fun hiddenOp(): Int = 1
    fun visible(): Int = publicParam
}
'''


class CtorTests(unittest.TestCase):
    """The sheet must not list an internal supertype, must list public constructor parameters, and must not list
    private constructor properties. Own fixture repository, so the Base counts are unaffected."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = os.path.join(cls.tmp.name, "repo")
        d = os.path.join(cls.repo, "app", "src", "main", "java", "fx2")
        os.makedirs(d)
        with open(os.path.join(d, "Shown.kt"), "w") as f:
            f.write(CTOR_FIXTURE)
        sh("git", "init", "-q", cls.repo)
        sh("git", "add", "-A", cwd=cls.repo)
        sh("git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "fixture", cwd=cls.repo)
        out = os.path.join(cls.tmp.name, "sheet.md")
        r = subprocess.run([sys.executable, "-I", GEN, "--git-dir", os.path.join(cls.repo, ".git"), "--rev", "HEAD",
                            "--out", out, "--date", "2026-01-01"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert r.returncode == 0, r.stderr.decode()
        with open(out) as f:
            cls.sheet = f.read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_internal_supertype_is_not_listed(self):
        self.assertNotIn("HiddenContract", self.sheet)

    def test_nonpublic_ctor_properties_are_listed_by_type_only_in_position(self):
        # private, protected and internal constructor properties are required arguments: type shown in declared position, name withheld
        self.assertIn("Constructor: `(Int, publicProp: Int, publicParam: Int, Long, String = ..., \u2039hidden type\u203a)`", self.sheet)

    def test_nonpublic_ctor_property_names_are_not_listed(self):
        for n in ("privateProp", "protectedProp", "internalProp", "hiddenTyped"):
            self.assertNotIn(n, self.sheet, n)

    def test_hidden_class_name_is_not_listed_even_as_a_parameter_type(self):
        self.assertNotIn("HiddenThing", self.sheet)

    def test_sheet_explains_bare_type_parameters(self):
        self.assertIn("shown as a bare type are positional", self.sheet)

    def test_public_class_is_listed(self):
        self.assertIn("Shown", self.sheet)

    def test_public_constructor_parameters_are_listed(self):
        self.assertIn("publicProp", self.sheet)
        self.assertIn("publicParam", self.sheet)

    def test_private_constructor_property_is_not_listed(self):
        self.assertNotIn("privateProp", self.sheet)


if __name__ == "__main__":
    unittest.main(verbosity=1)

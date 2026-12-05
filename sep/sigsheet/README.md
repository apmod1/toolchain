# Signature sheet generator

`gen_signatures.py` turns the Kotlin sources of a git revision into `SIGNATURES.md`, the only list of
names a test-writing or spec-writing agent may use. The sheet holds the OBSERVABLE surface only: public
names and signatures, persisted state (preference keys, file names, KeyStore aliases) and documented
guarantees (KDoc prose). It never holds private, protected or internal declarations, bodies, line numbers
or file paths.

## Usage

    python3 -I gen_signatures.py [--rev origin/main] [--out SIGNATURES.md] [--git-dir DIR]
                                 [--root app/src/main] [--date YYYY-MM-DD] [--stats FILE.json]
    python3 -I gen_signatures.py --selfcheck [--out SIGNATURES.md] [--rev ...] [--git-dir DIR]
    python3 -I test_sigsheet.py          # offline tests (own fixture repo in a temp dir)
    python3 -I run_mutations.py          # mutation sanity: 7 broken copies of the generator

- Defaults: `--git-dir /home/vboxuser/CipherKey1/.git`, `--rev origin/main`, date = today.
- Sources are read only with `git ls-tree`, `git show REV:path` and `git rev-parse`. No working tree is opened.
- `--stats` writes counts as JSON (used for the numbers below). `--selfcheck` exits 1 on any hit.
- Output is deterministic: all lists are sorted; two runs differ only in the `Generated:` line.

## Parsing approach

1. A lexical scan blanks comments and string/char interiors (nested block comments, raw strings and
   `${}` templates are handled) and keeps KDoc blocks. Two index-aligned texts result: one with strings
   blanked (for structure) and one with strings intact (for values).
2. A recursive scope parser walks packages, classes, interfaces, objects, companions and enum bodies. For each
   declaration it reads annotations and modifiers, then `class/interface/object/fun/val/var/constructor`.
   Braces and parentheses are matched on the blanked text; an expression body or property initializer ends at
   the first line start (at nesting depth 0) that begins a new declaration.
3. Visibility: a member is observable only if it and all its containers are public. `private`, `protected`
   and `internal` members (and everything inside a hidden class) are dropped. Exclusions are counted.
4. Rendering: signature text only. Default values become `= ...`. Annotations are dropped. A `var` with a
   private setter is shown as `val`. A function with an expression body and no declared return type shows
   `: (inferred)`; a block body with no return type shows nothing (Unit). Constructor parameters declared
   `val`/`var` or plain are listed with their names (usable as named arguments). A constructor property declared
   `private`, `protected` or `internal` is still a required argument, so its TYPE is listed in position as a bare type
   and its name is withheld; the property itself is not listed. If that type is not public the sheet shows
   `‹hidden type›` (the class cannot be constructed from a test). The sheet header says so (option C, owner decision
   2026-12-05; earlier versions either listed the private name or dropped the argument entirely). Constant values are shown for string, char, boolean and number literals, for pure integer
   arithmetic (`5 * 60 * 1000L` becomes 300000) and for a reference to another constant of the same file.
5. Documented guarantees: the first KDoc paragraph (up to a blank line or the first `@tag`) of each public
   class and public function. It is skipped when any word in it equals a name declared private, protected or
   internal in the sources and not also a public name. Skipped members are listed below, not in the sheet.

"Public names" for the filter are all names of public declarations plus every identifier occurring in a public
signature (parameter names, types, type parameters, supertypes). A name that is both public and private
somewhere is treated as public.

## Selfcheck

`--selfcheck` re-reads the sheet and the sources of the same revision. It exits 1 if any word of the sheet
equals a private/protected/internal-only name, or if the sheet contains `.kt` or a path (`app/src`, `src/main`).
The generator's own fixed words (headings, labels) must not equal a private name in the sources; if a future
private name collides with a label, the selfcheck reports it and the label needs a rename. (During development
it caught two such labels, which were renamed.)

## Persisted-state heuristic

Entries come from these signals, whatever the visibility of the constant:

- `stringPreferencesKey("x")`, `intPreferencesKey`, `longPreferencesKey`, `booleanPreferencesKey`, ... with a
  literal: DataStore key, with its value type.
- `preferencesDataStore(name = "x")`: DataStore file name. `getSharedPreferences("x", ...)`: file name.
- A string constant (`const val` or a `val` with a literal) whose NAME contains `ALIAS` (KeyStore alias),
  contains `PREFS` as a word (SharedPreferences file name), starts with `PREF_` (SharedPreferences key), contains
  `MARKER` and ends with `_PREFIX` (alias prefix), or ends with `BUCKET_ID` / `_VAULT_ID` (id used inside keys
  and aliases).
- A string constant passed as an argument to a SharedPreferences call (`getString`, `putString`, `contains`,
  `remove`, ...), to `getSharedPreferences`, or to a KeyStore call (`getKey`, `containsAlias`, `deleteEntry`,
  `KeyGenParameterSpec.Builder`, ...), also through `$NAME` or `NAME + ...` inside the argument.
- Any other private or internal string constant whose name ends with `_PREFIX`.
- A constant defined as a template of other constants is resolved; an unresolvable part is shown as `{...}`.

Only the string and the kind are printed for private constants, never the constant's name. The "Declared in"
column is the class or package FQN (a companion is reported as its outer class).

Borderline cases found on the real repo (decision in brackets):

- `TAMPERED_FALLBACK_VAULT_ID = "tampered_vault"` (private): used as a vault id that ends up inside anchor and
  journal keys. [included by the `_VAULT_ID` rule]
- `FOREIGN_BUCKET_ID = "foreign_ck2_bucket"` (public) and `UNCONFIGURED_FOREIGN_PREFIX` (private): bucket id and
  prefix that become part of KeyStore aliases and anchor keys. [included]
- `FOREIGN_INSTALL_MARKER_PREFIX` (public): alias prefix, built through a local variable, so the usage rule does
  not see it. [included by the `MARKER` rule]
- `RATE_LIMIT_BUCKET_PREFIX` (private, a template over a public alias constant). [included]
- Legacy DataStore keys (`argon2_salt_hex`, `failed_auth_attempts`, `lockout_until_millis`): no longer written,
  only removed. [included: they may still exist on disk]
- `ENVELOPE_PREFIX*` (`CK1:`, `CK2:`): a ciphertext wire format, not a storage key. [excluded from the section;
  they stay in the public constants]
- `KEYSTORE_PROVIDER = "AndroidKeyStore"`: a provider name, not an alias. [excluded]
- `TRANSFORMATION`, `ZERO_PAD`, `FOREIGN_FAILURE_OVERFLOW_KEY` (`*`, a map key inside an encrypted journal):
  not storage keys. [excluded]
- Keys built at run time (`ANCHOR_KEY_PREFIX + bucketId`, rate-limit aliases with a generation suffix) are shown
  only as their prefix; the exact full key is not derivable by this tool.

String constants the heuristic looked at and did NOT classify:

- `com.example.crypto.LibsodiumEngine.ENVELOPE_PREFIX (public)`
- `com.example.crypto.LibsodiumEngine.ENVELOPE_PREFIX_V1 (public)`
- `com.example.crypto.LibsodiumEngine.ENVELOPE_PREFIX_V2 (public)`
- `com.example.crypto.SecureVaultRepository.FOREIGN_FAILURE_OVERFLOW_KEY (internal)`
- `com.example.crypto.StrongBoxKeyStoreManager.KEYSTORE_PROVIDER (public)`
- `com.example.crypto.StrongBoxKeyStoreManager.TRANSFORMATION (private)`
- `com.example.ui.components.ZeroizableSecretFieldController.ZERO_PAD (private)`

## Results on the real origin/main

Revision `origin/main`, 17 Kotlin files under `app/src/main`.

| Item | Count |
|---|---|
| Classes, interfaces, objects, enums listed (nested counted; companions belong to their class) | 31 |
| Public functions listed (incl. companion and package-level) | 154 |
| Public properties listed | 148 |
| Public constants listed | 27 |
| Constructors listed | 22 |
| Persisted-state rows | 35 |
| Documented-guarantee entries | 29 |
| Excluded private declarations (all depths, incl. members of hidden classes; private constructor properties are excluded as properties, their types are listed as constructor arguments) | 360 |
| Excluded internal declarations | 50 |
| Excluded protected declarations | 2 |
| Sheet size | 37828 bytes, 728 lines |

`--selfcheck` on the real sheet: OK (0 hits).

### Excluded declarations per public class or package (README only, not in the sheet)

Members of hidden classes are rolled up into the nearest public class. Totals: 360 private, 50 internal, 2 protected.

| Scope | private | internal | protected |
|---|---|---|---|
| com.example.crypto (package-level) | 1 | 4 | 0 |
| com.example.crypto.LibsodiumEngine | 17 | 0 | 0 |
| com.example.crypto.SecureVaultRepository | 169 | 26 | 0 |
| com.example.crypto.StrongBoxKeyStoreManager | 35 | 2 | 0 |
| com.example.ime (package-level) | 12 | 4 | 0 |
| com.example.ime.CipherKeyImeService | 60 | 2 | 2 |
| com.example.ime.EphemeralPeekController | 50 | 8 | 0 |
| com.example.ui.MainViewModel | 3 | 0 | 0 |
| com.example.ui.components.ZeroizableSecretFieldController | 2 | 3 | 0 |
| com.example.ui.screens (package-level) | 9 | 1 | 0 |
| com.example.ui.theme (package-level) | 2 | 0 | 0 |

### Persisted-state entries found on the real repo (35)

| Kind | Value | Declared in |
|---|---|---|
| DataStore file name | `cipherkey_vault` | com.example.crypto |
| DataStore key (Boolean) | `completed_ime_decrypt_peek_v1` | com.example.crypto.SecureVaultRepository |
| DataStore key (Boolean) | `completed_ime_encrypt_v1` | com.example.crypto.SecureVaultRepository |
| DataStore key (Int) | `failed_auth_attempts` | com.example.crypto.SecureVaultRepository |
| DataStore key (Int) | `vault_blob_schema` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `lockout_until_millis` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `sealed_foreign_rate_limit_key_gen` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `sealed_rate_limit_key_gen` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `vault_updated_at` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `argon2_salt_hex` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `foreign_install_id_hex` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `key_fingerprint_hex` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_blob_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_foreign_rate_limit_blob_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_foreign_rate_limit_iv_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_iv_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_rate_limit_blob_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_rate_limit_iv_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `vault_id_hex` | com.example.crypto.SecureVaultRepository |
| Id used inside keys and aliases | `foreign_ck2_bucket` | com.example.crypto.SecureVaultRepository |
| Id used inside keys and aliases | `tampered_vault` | com.example.crypto.SecureVaultRepository |
| KeyStore alias | `cipherkey_ratelimit_wrap_v1` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias | `cipherkey_strongbox_wrap_v1` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias | `cipherkey_strongbox_wrap_v2` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias prefix | `cipherkey_foreign_install_marker_v1_` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias prefix | `cipherkey_ratelimit_wrap_v1_` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias prefix | `foreign_ck2_bucket_unconfigured_` | com.example.crypto.SecureVaultRepository |
| SharedPreferences file name | `cipherkey_keystore_meta` | com.example.crypto.StrongBoxKeyStoreManager |
| SharedPreferences file name | `cipherkey_ratelimit_anchor` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `anchor_` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `foreign_install_id_hex` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `journal_` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `key_protection_warning_v2` | com.example.crypto.StrongBoxKeyStoreManager |
| SharedPreferences key | `unlocked_device_required_v2` | com.example.crypto.StrongBoxKeyStoreManager |
| SharedPreferences key | `wrapping_key_provisional_v2` | com.example.crypto.StrongBoxKeyStoreManager |

### Documented guarantees skipped because the KDoc names a hidden name (13)

These public members have a KDoc, but its first paragraph mentions a private/protected/internal name, so it is
not in the sheet:

- `com.example.crypto.SecureVaultRepository: suspend fun clearVault(): (inferred)`
- `com.example.crypto.SecureVaultRepository: suspend fun decryptText(ciphertextToken: String): DecryptionResult`
- `com.example.crypto.SecureVaultRepository: suspend fun encryptText(plaintextChars: CharArray): EncryptionResult`
- `com.example.crypto.SecureVaultRepository: suspend fun verifyPasswordDiagnostic(candidateChars: CharArray): Result<Boolean>`
- `com.example.crypto.SecureVaultRepository: suspend fun verifyStoredPassword(candidateChars: CharArray): Result<Boolean>`
- `com.example.crypto.HardwareVaultSealer: fun getKeyProtectionWarning(): String?`
- `com.example.crypto.HardwareVaultSealer: fun prepareRateLimitKey(bucketId: String, keyGen: Long)`
- `com.example.crypto.StrongBoxKeyStoreManager: override fun getKeyProtectionWarning(): String?`
- `com.example.ime.EphemeralPeekController: fun onKeyCommit(text: String, onBufferLimitExceeded: ((String) -> Unit)? = ..., fallbackCommitToHost: (String) -> Unit)`
- `com.example.ime.EphemeralPeekController: fun onKeyCommit(text: String, origin: KeyOrigin, onBufferLimitExceeded: ((String) -> Unit)? = ..., fallbackCommitToHost: (String) -> Unit)`
- `com.example.ime.EphemeralPeekController: fun onPeekPanelDisplayed(onError: ((String) -> Unit)? = ...)`
- `com.example.ime.EphemeralPeekController: override fun onSynchronousSecurityGateInvalidationLocked(): List<Job>`
- `com.example.ime.KeyOrigin.Passphrase`

## Limits: Kotlin this parser does not understand or approximates

- No type inference: properties and functions without a declared type show `(inferred)`. Library constants
  (`const val X = AEAD.SOME_BYTES`) show `(not a literal)`.
- Only the first KDoc paragraph is read. Concurrency guarantees in later paragraphs or in ordinary `//`
  comments are not captured. `@param`/`@return` tags are ignored.
- Annotations, `@JvmStatic`, reified details and `where` clauses are dropped from the output.
- Destructuring declarations, `typealias`, local classes, anonymous objects in initializers and scripts are
  ignored.
- Visibility of a member is taken from its modifier only; `expect/actual` is not modelled. A public member whose
  declared type is a hidden class is still listed (Kotlin forbids that case).
- The end of an expression body is found by looking at the next line start. A continuation line that starts
  with a declaration keyword (for example `object` followed by a name) would end the body too early.
- Overload order is by name then signature text, not source order. Enum entry arguments are not shown.
- Persisted-state detection can miss keys built entirely at run time and cannot tell a map key inside an
  encrypted blob from a storage key when the name looks the same.
- The selfcheck is a case-sensitive word match. A private lower-case word such as `state` that appears in a
  KDoc sentence makes that member's KDoc be skipped (conservative); the skip list above shows the effect.

## Files

- `gen_signatures.py` generator and selfcheck; `test_sigsheet.py` offline test (19 tests);
  `run_mutations.py` mutation sanity (7 mutants); `SIGNATURES.sample.md` output on the real `origin/main`;
  `stats.json` counts of that run. The scratch copy of the production sources used while building was deleted.

## Distribution

Only `SIGNATURES.md` may go into the test or spec workspace. This README and `stats.json` name private
constants (borderline cases, skipped KDoc) and must not travel with it.

## Independent completeness check

`--selfcheck` shares the parser with the generator and cannot catch parse failures. A separate check on the real
revision (a regex count of non-hidden `fun` lines per file, compared with the sheet) matched exactly for all 17 files;
the only differences were members of hidden classes. All 175 listed properties were confirmed to be declared at
member level in the source. (A first run of this check exposed a supertype parse bug for multi-line headers,
now fixed.)

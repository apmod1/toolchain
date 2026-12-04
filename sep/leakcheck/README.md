# leakcheck - keep internal names out of texts for restricted agents

Files: `gen_forbidden.py` (build the forbidden list), `leakcheck.py` (scan texts), `test_leakcheck.py`
(offline test + mutation sanity), `forbidden.json` (generated, PRIVATE), `sample_spec_c.txt` (demo text).
Python 3 standard library only; always run with `python3 -I`. Production source is read only through
read-only git (`ls-tree`, `show`); no Gradle, no working tree.

**forbidden.json and section 5 of this README list internal names. Never give either to a test/spec agent.**

## 1. What it does
Observable: public API names and signatures, persisted state (SharedPreferences/DataStore key strings and
values, KeyStore aliases), documented concurrency guarantees in prose. Everything else is internal.
`gen_forbidden.py` turns a revision's `app/src/main/**/*.kt` into a list of internal tokens and line-number
patterns. `leakcheck.py` reports every whole-word, case-sensitive hit of them in a text.

## 2. How to run
    python3 -I gen_forbidden.py [--rev origin/main] [--git-dir PATH] [--out PATH] [--include-local-vals] [--verbose]
    python3 -I leakcheck.py [--forbidden PATH] [--allow-file ALLOW.txt] FILE [FILE...]     # "-" = stdin
    python3 -I test_leakcheck.py            # 23 tests, builds its own fixture repo in a temp dir
    python3 -I test_leakcheck.py --mutants  # mutation sanity check (12 broken copies, all must fail the test)
Git dir: `--git-dir`, else env `SEP_GIT_DIR`, else `/home/vboxuser/CipherKey1/.git`.
Exit codes of leakcheck: 0 no hits, 1 hits, 2 usage/input error (missing or invalid forbidden.json, unreadable
file, bad allow file). Output per hit: `file:line:col: HIT <token|pattern> [kind] ...40 chars of context...`.
Only tokens that were hit are printed. ALLOW.txt: `token  # mandatory reason`, one per line; silenced hits
are still announced (`allowed: token xN (reason)`), a line without a comment is an error (exit 2).

## 3. What becomes a token
Names declared `private`, `protected`, `internal` (fun, val/var, class/object/interface, const), plus
(kind `inherited-*`) members without a modifier inside a private/internal class, enum entries of such an enum,
constructor properties of such a class, and `local-*` functions/classes declared inside function bodies
(local vals only with `--include-local-vals`; very noisy). Kinds look like `private-fun`, `internal-const`,
`inherited-val`. `override` members are never tokens (their names come from a public supertype).
Also tokens: string VALUES of private constants/vals (kind `const-value`) unless persisted state (below).
A name declared public anywhere is never a token, and parameter names of public functions, public
constructor properties and public enum entries count as public names.
Patterns (regex, any hit): `\w+.kt:N`, `\w+.kt#LN`, `.kt ... line N`, `line N ... .kt` (within 80 chars),
`at com.example.x.y(` stack frames.

## 4. Stop-list (removed candidates), all counted in `stats.removed_by_reason`
1. `short`: name (or constant value) shorter than 6 characters.
2. `stop-word`: case-insensitive match against a 168-word list in `gen_forbidden.py` (value, result, state,
   context, key, data, name, index, count, size, list, map, string, error, message, plus generic
   English/Kotlin/Android words such as buffer, handler, builder, lock, token, update, pending, failed ...).
3. `plain-word`: a single all-lowercase word with no camelCase/underscore/digit ("session", "sequence").
4. `public-name`: also declared public anywhere in production code.
5. Values only: `observable-value` (equals a persisted string or a public name), `numeric`, `escape`
   (contains a backslash escape, e.g. "\u0000").
Weakness: the word list is a judgement call; a real internal single-word name ("subkey", "journal",
"sodium", "generation") is dropped by rule 3.

## 4b. Persisted-state heuristic
A private string constant/val is persisted state (value NOT forbidden) if its NAME matches
`PREF(S)|PREFERENCE|KEY_|_KEY|ALIAS` OR a line that uses it matches `SharedPreferences|DataStore|prefs|
KeyStore|containsAlias|deleteEntry|alias|getKey(|PreferencesKey`. Literal arguments of
`...PreferencesKey("x")` and `getSharedPreferences("x")` are persisted too. Public constants are never
forbidden (they are public). The constant's NAME stays forbidden (`KEY_VAULT_ID` is internal, the string
"vault_id_hex" is observable). Borderline = only one of the two tests fired; they are listed in
`forbidden.json -> borderline` and below. Weaknesses: a constant used on a line that merely mentions
"prefs" is judged persisted (false negative: a leak is missed); a persisted string stored through a
differently named constant and an unusual API would be forbidden (false positive, silence with allow-file);
multi-line string values and `${}` templates are not read.

## 5. Results on the real origin/main (INTERNAL; do not hand out)
Rev origin/main, 17 .kt files, 374 public names, 421 candidates, 52 removed by rules, 8 duplicates, 361 tokens.
Removed by rule: public-name 24, short 15, plain-word 9, stop-word 3, escape 1 (stop-list rules 1-3: 27).
Tokens by kind: private-fun 131, private-val 102, private-const 27, private-class 16, private-object 2,
internal-fun 20, internal-class 3, internal-const 2, internal-val 5, internal-interface 1, protected-fun 2,
inherited-val 37, inherited-enum-entry 5, inherited-fun 3, inherited-class 2, inherited-object 2,
const-value 1 (only a crypto transformation string; all other private string constants are persisted state).
Local helper functions: 0 in this revision (the only local names are overrides, treated as public).
The 30 longest tokens (length): migrateLegacyUnconfiguredForeignRecordsIfNeededLocked 53,
performSecurityGateLockInvalidationLocked 41, checkLocalSessionUnlockedAndExpireLocked 40,
resolveOrInitializeForeignIdentityLocked 40, flushAllPendingUnpersistedStatesLocked 38,
loadOrHealForeignRateLimitStateLocked 37, authorizeAndInvalidateForClearInGate 36,
promoteAnchorAndClearJournalChecked 35, unregisterAndWipeTemporaryByteLease 35,
unregisterSensitiveStateParticipant 35, LEGACY_RATE_LIMIT_SCHEMA_VERSION_2 34,
acquireAndRegisterSessionMaterial 33, publishDecryptionResultAtomically 33,
recordProtectionStatusOrRemoveKey 33, registerSensitiveStateParticipant 33,
cleanupLegacyUnconfiguredBuckets 32, isLocalSessionUnlockedPureLocked 32,
syncUnobservedLockEventsIfNeeded 32, tryActivateSessionIfRequestValid 32, isVaultSessionCurrentlyUnlocked 31,
performUnconditionalClearLocked 31, unsealHardwareEnvelopeFromPrefs 31, verifyStoredPasswordBytesLocked 31,
AEAD_ASSOCIATED_DATA_V2_PREFIX 30, KEY_COMPLETED_IME_DECRYPT_PEEK 30, KEY_FOREIGN_RATE_LIMIT_KEY_GEN 30,
completeLocalPassphraseDecrypt 30, doesCurrentSelectionMatchGuard 30, loadOrHealRateLimitStateLocked 30,
matchesExpectedPlaintextDigest 30.
Persisted string constants kept observable: 7 (5 by name and usage, 1 by name only, 1 by usage only):
LEGACY_KEY_ALIAS, META_PREFS, PREF_UNLOCKED_DEVICE_REQUIRED, PREF_PROTECTION_WARNING, PREF_KEY_PROVISIONAL
(both tests); borderline: FOREIGN_FAILURE_OVERFLOW_KEY (name only, value "*") and
TAMPERED_FALLBACK_VAULT_ID (usage only, value "tampered_vault"; arguably an internal fallback id, owner to judge).
Names that are single plain words in the token list (false-positive candidates in prose): Absent, Corrupted,
MATCHED, TRANSFORMATION (all case-sensitive, so ordinary lower-case prose does not hit).

## 6. Samples (2026-12-04)
WORKSPACE_PROCEDURE.md and RUNNER_PROCEDURE.md: 0 hits, exit 0 (they contain no production identifiers, so
this shows no false positives but also tests little). sample_spec_c.txt (a made-up paragraph naming the public
`SecureVaultRepository`, `clearVault()`, `MIN_PASSWORD_LENGTH`, the persisted key `vault_blob_schema` and alias
`cipherkey_strongbox_wrap_v2`, plus one private helper and a file:line reference): 4 hits, exit 1 - the private
helper and three line-number pattern hits; every public/persisted name passed.

## 7. Known weaknesses
- Line-based Kotlin parsing (comments/strings stripped, brace stack), not a compiler: unusual layouts (declaration
  not at line start, several declarations on one line, `fun` inside string templates) can be mis-classified.
- Names only. Paraphrases ("the helper that clears the anchor"), call order, line numbers written as words,
  behaviour descriptions and numeric constants are not detected. Hyphen/space-separated or reworded names pass.
- The check is lexical: a private name that is also an ordinary technical word used in prose ("sodium") is
  dropped by the stop-list rules, so a genuine internal of that shape is missed.
- Public names win: a name that is public in one class and private in another is never reported.
- Kotlin `protected` members count as internal by the owner's definition.

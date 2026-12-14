# OPEN (DRAFT)

## Could not check
- No real Gradle test run (no JUnit jar offline): listener firing order, root `afterSuite`, class-level failures, multiple failures per test,
  which message/type the XML uses, XML line-end escaping, `PlaceholderException` contents at run time, deprecation warnings. All UNVERIFIED.
- The Android build (AGP `testDebugUnitTest`) was not run; only a plain `java` project and only the init script's compile/apply.
- `handoff.py` (`copy_results`), `ck-sandbox-run`, `sb_ws.py`, `redact.py`, `role_hook.py` are not in refs/. I assumed `copy_results` copies only `TEST-*.xml`
  (sb_build.sh comment says "plain, fresh TEST-*.xml only") and used stubs for the rest.
- Gradle's compiled-script cache location and writability for the build user; the attach mechanism / `/proc` exposure on the real host.
- How tight the after-build survivor check is against a process left behind by test code.

## Needs root (or the owner's account)
- Install `ck-structured-failures.init.gradle` as a root-owned file at `/media/temp_storage/strongbox-build/` (like `redirect-build.init.gradle`), OR paste its
  body into `redirect-build.init.gradle` (also root-owned). Pasting avoids the next item.
- `ck-run-gradle` (root, /usr/local/bin) accepts exactly one `-I` path. A second init script needs a change there (root). The callers `sb_build.sh`,
  `sb_compile_tests.sh` must then pass it (owner-editable). `ck-sandbox-run` (A3/H3) probably needs the same: unseen.
- `handoff.py copy_results` (owner's account, not root) must copy `ck-failures.json` (regular file, size cap, no links).
- Sudo path/permissions: nothing else; no new user.

## Costs of each decision
- Second `-I` (root edit of the wrapper, clean separation) vs paste into `redirect-build.init.gradle` (one root edit, bigger file that already moves build dirs).
- Fallback to text when data is missing (brief default, simple, a hostile test can force it) vs fail closed (rows `-`/`unavailable`, no downgrade;
  but then any listener bug or missing file blanks every `at:`/`causes:` row, which the owner accepted nowhere).
- Keep per-failure consistency check (cheap, catches stale/mixed files) vs trust the file.
- Caps (300 frames, 25 levels): lower omitted counts for very deep traces; raise them and the JSON grows.
- A `RunListener` instead: no root, but weaker (section 3) and needs project changes.
- A stronger design (not drafted): run the test JVM as another user than Gradle (e.g. via `Test.executable` wrapper + sudo) so test code cannot write Gradle's files. Needs root, changes the runner's trust model, untested.

## Owner must decide (I did not decide these)
- D1 Missing or unreadable data: fall back to today's text parsing (draft) or fail closed? [coordinator proposal: fall back, as the brief says]
- D2 Accept that this closes message-text forging only, and a deliberate hostile exception (or deleting the JSON) still forges? (AMENDMENTS 7 says forged lines are not out of scope.)
- D3 Accept the three small row differences in DESIGN section 5 (empty-message cause now shown as `type`; deep traces cut at 300; no top-copy cost).
- D4 Install route: second init script plus wrapper change, or merge into `redirect-build.init.gradle`.
- D5 Whether the same file should also feed the FAIL line message (not drafted; the FAIL line still uses the XML message).

## Questions for the coordinator
1. Does the XML `message` come from `details.message` or the raw exception? One real failing run would settle `sf_pick`.
2. Can someone with the real project run the listener once on one failing test (and one `@BeforeClass` failure) and send me/us the JSON?
3. Is the cache/hardening question in DESIGN 4.5 already known for `redirect-build.init.gradle`?

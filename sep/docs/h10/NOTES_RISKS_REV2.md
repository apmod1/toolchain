# H10 notes: risks and what is unverified

For the owner and coordinator. Not for the blind test writer (it refers to the implementation).

## Revision 2 (2026-12-07)

- Owner decision: names are shown only when they are literally present in readable test sources (SPEC 4 to 12); suffixes
  reduced to an index (SPEC 7, 8); forged lines closed (SPEC 13 to 15). The earlier D1 to D10 are replaced by this.
- Reviewer choices made while writing, for the owner to confirm:
  - **No deny-list check on names** (SPEC 11). The first review suggested "deny list wins" for consistency with item E. It is
    dropped here: a shown name is text the agent typed, so it reveals nothing, while withholding typed private names would
    create a membership oracle and make names depend on the redaction lists. Reverse it if consistency with E matters more.
  - **Unparseable results withhold the whole run** (SPEC 17) rather than skipping the bad file. Fails closed: the brief already
    tells ck-test that a report with no `TESTS:` line is not a result.
  - **Fixed JUnit names** `initializationError` and `classMethod` are allowed (SPEC Terms c); no others.
  - The [TEXT] constants (`‹withheld›`, `[‹withheld›]`, `RESULTS UNREADABLE (this run does not count)`).
- Line 120 of revision 1 ("runs in the same second share a run folder") was stale after commit `ea7a5d6`; the sheet now
  describes the `-<n>` run id.

## From reading (`sep/runner/ck_run.py` at `ea7a5d6`)

- Today: class part is `classname.split(".")[-1]` as is; test part printed as is up to the first `[`; only the rest is
  cleaned (lists, leakcheck, cut to 200); with lists unavailable the head and class part are still printed.
- Only `\n` in the failure message is replaced (`replace("\n", " ")`). Names are not touched. A name or message holding
  `&#10;`, `&#13;`, U+0085, U+2028 or U+2029 can add lines, including a column-0 `TESTS:` line after the real one.
- The failure body is split with `splitlines()` and only lines starting `at ` or `Caused by:` are printed, so the body cannot
  add a column-0 line; but tab, U+007F and C1 controls other than U+0085 inside a printed cause survive. SPEC 14 covers them.
- `ET.parse(f)` in `filter_results` is not inside a `try`; `main` has only a `finally` around it. A malformed file gives a
  traceback with runner paths on stderr (no XML content).
- `typed_tokens()` reads `.kt` and `.java` only; SPEC Terms also counts `.kts`. `visible_tests()` already gives the readable set
  (hook rule plus link guard): the allow set must come from it, never from a walk of the whole workspace (the workspace holds
  the hidden test files; H8 denies only reads).
- `redact.IDENT` is `[A-Za-z_][A-Za-z0-9_$]*`: it does not capture backtick names, hence SPEC Terms (b).
- The report is cut at `MAX_LINES + 40` lines. Many `rejected:` lines (for example from the new scan) push the `TESTS:` line out
  of the report. SPEC 13 now forbids that (implementer's choice how, for example capping `rejected:`/`warning:` lines with a
  count line).
- `rejected:` lines print file names the agent chose; a file name can hold a line feed. SPEC 14 and 15 cover every printed line,
  not only result text, so the simplest implementation sanitises each line when the report is assembled.

## Existing expectations that change (need owner sign-off, not to be fitted)

- `test_ck_run.py` fixture writes `T.kt` as `// app/src/test/java/com/example/T.kt`: `T` is an allowed name, `breaks` is
  not. Cases at lines 154, 182 and 347 expect `FAIL T > breaks:` and would see `FAIL T > ‹withheld›:`.
- The H8 control at line 512 expects `revealingMethodName` for `MineTest`; the stub writes that name into the XML, but the
  readable `MineTest.kt` does not contain it. Under SPEC 6 the control would fail, and line 510 ("neither shows a method name")
  would then pass for the wrong reason. Proposed fixture change: write `fun revealingMethodName()` into the readable file only.
- `sep/test_frames.py` calls `filter_results` directly; a signature change breaks it.
- `test_h8_blind.py` was not checked for name expectations.

## Limits

- Names are the agent's own text; the channel left is runtime-assembled names from allowed tokens, and pass/fail counts
  (limitation D). Accepted under the accidental-leak threat model.
- A test file planted in the result folder by test code (H11 notes) is handled by SPEC 12 for names, not for counts.

## Not verified

- The real XML `name` and `classname` forms for this project's JUnit 4, Robolectric and Gradle: backtick names, parameterised
  tests, nested classes, class initialisation failures, Robolectric suffixes, the `Filter`/`initializationError` form when a
  filter matches nothing. If a real form differs, SPEC 6 to 8 withhold it (safe direction, possible usability loss). One real
  build should record them; it does not block writing the tests, which use synthetic XML.
- Whether a Kotlin source can hold a carriage return inside backticks (SPEC Terms b excludes it either way).
- Cost of reading readable sources per run: already done today for typed tokens.

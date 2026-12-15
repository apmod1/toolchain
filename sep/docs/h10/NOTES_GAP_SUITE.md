# NOTES_H10_GAPS (WRITER T)

Checkout: /home/vboxuser/ck-h10-ci/c3, branch ci/mutation-h10c (base 04c58c9). Nothing committed or pushed.

## What I wrote

### A. sep/test_h10_round3_gaps.py (new; round 1: 58 cases, round 2: 68)
Self-contained copy of the fixture code of test_h10_round3.py (fixture repo, Gradle stub, runner call, `Report`),
plus one addition: `tc()` cases may carry `raw_body`, an unescaped element text, so a literal CR or CRLF can be written
into the result XML (the parser turns it into LF, like a real Gradle file). Output: `PASS name` / `FAIL name -- detail`,
final `TOTAL passed X / Y`, exit 1 on any failure. Needs only SEP_UNDER_TEST (no SEP_BASELINE), so it also runs
the way h10_ci.py runs suites.

Every case also asserts something positive: the genuine visible frame (`Probe.kt:5`), the genuine hidden frame counted
in `omitted frames: 1`, the genuine cause, or the genuine first diagnostic. A renderer that prints nothing fails.

1. Cause length (8 cases, one run). Failure whose trace has a genuine frame, `Caused by: java.lang.IllegalStateException: <message>`
   and a hidden frame. Messages of 200, 266, 267, 268 (the whole entry `type: message` has 299, 300, 301 characters),
   300, 301, 500 and 5000 characters, built from plain lower-case words with a position marker every 10 characters.
   Assertion: the causes row has one entry, equal to the first 300 characters of `type: message` (whole text when shorter).
   The entry includes the type, because the code cuts `"<type>: <message>"` at 300; the sentence says "its entry ... is cut at 300".
   Words are plain on purpose: identifiers with digits or camelCase are replaced by the redaction and would hide the length.
2. Diagnostics (18 cases: 15 under `test`, 3 under `test-all`, each against a harmless twin run in which the character is a space,
   or a genuine LF for the CRLF forms). Log lines: `e:`/`w:` line + lone CR + text shaped like `e:`/`w:` diagnostic of a test file
   (`...Probe.kt:41:7`, `...:42:8`); the same followed by a diagnostic shaped line of a production file (must not add the
   "(N diagnostic(s) in files you cannot see were omitted)" line); CR right after the location; two CRs; CR CR; CR inside a log
   with normal lines around; U+2028 and U+0085 (e and w); controls: CRLF and LF between two lines are two genuine log lines.
   Assertions: first diagnostic is reported; no diagnostic line starts with a forged location (for the one-log-line cases);
   the number of diagnostic lines equals the number of log lines; report equals the twin's (RUNID normalised) and has the same
   `splitlines()` count; no control character in a line.
   Not covered on purpose: compile reports (deliberately not flattened, not part of the approved sentence).
3. Line ends, top-message copy (15 combinations + 1 whole-report case = 16 cases; the "literal CR" / "literal CRLF" trace forms equal the "LF" form after XML parsing and are duplicates of it, kept as the shape of a real file). The message attribute (character references) has LF, CR or CRLF
   between its lines: `<AssertionError: topone> / Caused by: <fake> / <frame-shaped visible fake> / <frame-shaped hidden fake>`.
   The trace starts with a copy using LF, CR (`&#13;`), CRLF (`&#13;&#10;`), literal CRLF or literal CR (the last two are LF after
   parsing), followed by genuine frame, hidden frame, genuine cause. All 3x5 combinations, so every mismatch (attribute CRLF/trace LF
   and the reverse, and so on) is present. Assertions: at row is exactly `Probe.kt:5`, one cause containing `realcause`,
   omitted frames 1, none of `fakecause`, `Probe.kt:77`, `SecretTest.kt:88`, `Forged` in the rows; rows and FAIL line equal the
   harmless twin (message and copy with every line break and tab a space); `splitlines()` count equal.
4. Line ends, verbatim nested copy (16 cases). Trace: copy, genuine frame, `Caused by: <copy>`, hidden frame, genuine cause.
   Combinations: attribute x copies (LF, CR, CRLF; 9), three with first and nested copy using different ends, four with
   `Caused by: com.example.fx.Wrap: <copy without the attribute's type>` (mismatching ends). Assertions: at exactly `Probe.kt:5`,
   omitted 1, two cause entries (the nested one is exactly the FIRST line of the copy, `java.lang.AssertionError: topone`, or
   `‹internal› type: topone` for the typed form; then the genuine cause), no fake text, `splitlines()` count and at/omitted rows
   equal to the harmless twin. (The cause row is not compared with the twin: the nested entry shows the first line only by design.)

### B. scripts/ci/mutation/MUTANTS.json
`C_plain_escape`: the `new` text was `re.compile(re.escape(cand))`, one `)` short (the anchor includes the closing parenthesis of
`pats.append(`). Now `re.compile(re.escape(cand)))`. Description gets one extra sentence ("Repaired: ..."); still says it was
written by the coordinator. The other 36 entries are untouched (diff is 2 lines). NOTE for the coordinator: MUTANTS.json changed,
so any hash of it in FROZEN.txt must be refreshed.

### C. scripts/ci/mutation/h10_ci.py
`check` now compiles every touched file of every selected mutant (`compile(text, key, "exec")`); SyntaxError or ValueError is reported
as `FAIL <id>: mutated <file> does not compile: ...`, counted as failing, exit 1, same summary line. `NEW_CLASSES` now has
`test_h10_round3_gaps`; `CLASSES_A` is built from `NEW_CLASSES`, so it is in there too (and in BASELINE_CLASSES, sorted).
`plan 4`, `list` still work. Not changed: scripts/ci/mutation/h10_suites.py has its own SUITES list; the new suite is NOT in it
(outside what I was asked to touch; the coordinator should decide).

## What I ran

- `CK_ROOT=c3 CK_RESULTS=/tmp/gck python3 -B scripts/ci/mutation/h10_ci.py check`:
  `check: 37 of 37 mutants selected (parts A), 37 ok, 0 failing`, exit 0.
- Same with the OLD MUTANTS.json (git HEAD copy in /tmp/gold, with the new h10_ci.py):
  `FAIL C_plain_escape: mutated sep/runner/ck_run.py does not compile: '(' was never closed (ck_run.py, line 415)` then
  `36 ok, 1 failing`, exit 1.
- New suite on the unmodified candidate (run_hidden_env.sh): `TOTAL passed 58 / 58`, about 46 s.
- New suite on copies of the repo (rsync without .git) with each fault applied from MUTANTS.json:

| fault | new suite | cases failed | right reason? |
|---|---|---|---|
| cause_len_400 | 53 / 58 | cause length 268, 300, 301, 500, 5000 (entry 301, 333, 334, 400, 400 characters instead of 300) | yes: the entry is longer than 300. 200, 266, 267 correctly pass (entry <= 300 either way) |
| diag_not_flat | 47 / 58 | 11 diagnostic cases (9 `test`, 2 `test-all`): a second `error`/`warning` line starting with the forged `Probe.kt:41:7` / `42:8`, or one extra report line for the production-shaped forgery | yes. U+2028, U+0085 and the CRLF/LF controls pass, as they should (a line feed or no line break at all in universal newlines) |
| C_plain_escape | 37 / 58 | 21 cases: 8 of the 15 top-copy combinations whose attribute and trace line ends differ in kind (frames `Probe.kt:77` and a fake cause shown, omitted 2), 13 nested-copy cases (fake frames/causes shown, or the nested entry replaced by `message withheld`) | yes: fake continuation lines are counted when the copy is not recognised |

Existing suites against the same three faulted copies (same helper):

| fault | test_h10_round3 | test_h10_blind | test_h10_deep | test_ck_names |
|---|---|---|---|---|
| cause_len_400 | 155/155 pass (not caught) | 266/266 pass | 451/451 pass | 85/85 pass |
| diag_not_flat | 155/155 pass (not caught) | 266/266 pass | 451/451 pass | 85/85 pass |
| C_plain_escape | 151/155: CAUGHT by 4 cases (3 "case 2 message and trace use different line ends", 1 "amendment 13 ... message CRLF but trace LF") | 266/266 pass | 451/451 pass | 85/85 pass |

So the new suite is the only one that kills cause_len_400 and diag_not_flat. C_plain_escape was already killed by 4 cases of
test_h10_round3 (it had no CI score only because the mutant did not compile); the new suite kills it with 21 cases, including the
nested copy and the literal-CR trace forms that the existing suite does not combine, and the typed nested form.

## What I could not check / caveats

- The CI runs suites without bwrap, without a hidden home and without SEP_BASELINE; I only ran with run_hidden_env.sh. The suite
  uses only SEP_UNDER_TEST, the git binary and the stdlib, like the others.
- The `test-all` command is exercised only by 3 of the diagnostic cases.
- No independent check of the 5 literal-CR/CRLF trace forms beyond the parse: I rely on the XML parser normalising them to LF
  (they pass on the candidate and fail on C_plain_escape only where an LF-vs-CR mismatch exists, which is consistent).
- Cases with attribute and trace line ends of the same kind (LF/LF, CR/CR, CRLF/CRLF) pass under C_plain_escape; they are
  controls (they prove nothing deletes the genuine rows), the mismatch cases carry the kill.
- Messages in the FAIL line are mostly `message withheld` (redaction: too many identifier-shaped tokens); the FAIL line is
  compared with the twin all the same.

## Files changed
- NEW  sep/test_h10_round3_gaps.py
- EDIT scripts/ci/mutation/MUTANTS.json (C_plain_escape only)
- EDIT scripts/ci/mutation/h10_ci.py (check compiles; NEW_CLASSES)
- NEW  /home/vboxuser/ck-h10-round3/NOTES_H10_GAPS.md
- Scratch only: /tmp/mut_cause_len_400, /tmp/mut_diag_not_flat, /tmp/mut_C_plain_escape, /tmp/gold, /tmp/gck, logs /tmp/gaps_*.log, /tmp/ex_*.log.

## Round 2 (fix list of Verifier T)

Added to sep/test_h10_round3_gaps.py (68 cases now; candidate: `TOTAL passed 68 / 68`):
- 5 cases "several nested causes": 2 causes (500, 700), 3 causes (400, 600, 5000), short first (50) + long second (500),
  long/short/long (500, 50, 900), three of exactly 300. Every entry must equal the first 300 characters of `<type>: <message>`.
- 3 cases "redaction comes before the cut": messages with `zqCamelAlphaToken`, `zq_snake_beta_token`, `zqGammaDelta2Token`.
  Observed rule (candidate): each such token (identifier-shaped, not in the signature sheet) becomes `‹internal›` (10 characters),
  so the redacted text is shorter than the raw text. Expected entry = (type + ": " + message with those three tokens replaced
  by `‹internal›`)[:300]; the test also asserts that a token really was redacted and that the expectation has 300 characters.
- 2 cases "nested copy without a type prefix": top message whose first line is a bare dotted name (`com.example.fx.Wrap`) followed by fake
  cause / frame / hidden frame lines; trace has the copy, then `Caused by: <copy>`; LF and CRLF. Only the untyped start can match here.
  The plain `expected x` form from the fix list is equivalent and is not tested: `Caused by: expected x` is not a cause line at all
  (CAUSE_RE needs a dotted type), so the copy rule never applies and nothing is skipped with or without the untyped start.

Faults put back in /tmp copies (exact edits in ck_run.py), new suite result:
| fault | result | failing cases |
|---|---|---|
| m30 (cut the whole causes row at 300, entries uncut) | 63 / 68 | all 5 several-causes cases |
| m31 (only the first entry cut) | 63 / 68 | all 5 several-causes cases |
| m04 (`clean(text[:300])`, cut before redaction) | 65 / 68 | all 3 redaction cases (entries of 276, 293, 285 characters) |
| m29 (untyped start `Caused by: <copy>` not tried) | 66 / 68 | both bare-name cases (fake `Probe.kt:77` shown) |
All for the intended reason. I wrote these four mutants myself from the descriptions (they are not in MUTANTS.json).

h10_ci.py: `check` now reports a mutant naming a missing file or a test_*/mutate_* file as `FAIL <id>: ...` (exit 1; tried with
two bad mutants in /tmp/bad: both reported, exit 1); the other modes refuse to run (`refused: ...`, exit 2) when such a file is named.
`check` on the real MUTANTS.json: 37 of 37 ok.

Open question for the owner (found, not changed): a nested `Caused by: <bare dotted type>` whose copy uses lone-CR line ends is
not taken for a cause line (the LF-line holds the following copy lines too, so CAUSE_RE's end-of-line alternative fails): no nested
cause entry is shown, though nothing fake leaks. With LF and CRLF the entry is shown. I left the CR variant out of the suite instead of
asserting either behaviour.
Could not do: the four new mutants are not in MUTANTS.json (not asked); no CI harness run.

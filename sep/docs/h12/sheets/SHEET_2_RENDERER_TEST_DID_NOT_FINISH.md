# H12 sheet 2: the "TEST DID NOT FINISH" line in the report (designs A and C, the fourth sentence, v2 compatibility) (revision 1, APPROVED by the owner on 2026-12-21 ("Sheets are approved"); boxed writers ran and finished on 2026-12-21, see REVIEW_AND_STATUS.md; the suites have not yet been run against the code)

For a test writer who has NOT seen `ck_run.py`. Basis: `sep/docs/h12/H12_SPEC.md` revision 5, section 11 (OD5, the sentences, "When it prints", the truth table), section 12 (R13, R15, R16, R18) and section 13.

## Status of this sheet (read first)
- **Approved:** the owner approved this sheet on 2026-12-21 ("Sheets are approved", after answering every question in the README). Any later change to a statement or a sentence needs the owner again. The boxed writers ran on 2026-12-21 (see REVIEW_AND_STATUS.md, last section); a writer never sees the code or the other sheets. Sheet 3's work was done by a non-blind agent in a scratch copy and has not been adopted.
- **Properties, not counts.** Where the spec leaves a value open the statement is marked **[Q#]**; the writer does not guess.
- **Part of the sheet 4 coverage** (not repeated here): the path invariants, the copy-over, duplicate keys, the task check.

## How to run the program under test
Load `ck_run.py` the way the existing suite does: `exec` its source up to the first line that starts with `def main` (the production code, nothing replaced; if there is no such line the suite FAILS with a clear message, it never skips) and call `load_structured(resdir, min_mtime, flags)` and `filter_results(resdir, ws, guard, ref, prod_names, rule, paths=<list or None>, <the task-stop input of OD5>)`. The new input that carries the task stop value is the keyword `stop=None` (a dict that holds the key `task_stop` when the file has a valid value; None or an empty dict means none) (spec section 11, "Plumbing"; Q5 answered). For the runner-owned sentence, run `python3 -I -B $SEP_UNDER_TEST/runner/ck_run.py ck-test test <Class>` with the stub build of the O1 sheet (`CK_RUN_STUB`, `CK_RUN_M`, `CK_RUN_RUNS`, `SB_LOCK_DIR`, `CK_RUN_TIMEOUT` set to a small number so the stub can exceed it); the environment of the O1 sheet applies. No Gradle, no network.
Fixtures: JUnit XML like Gradle's (a failing `testcase` with `failure message=... type=...`, or a `skipped` one) and `ck-failures.json` version 2 files. A valid file is `{v:2, task, complete:true, records:[...]}` with nodes as in spec section 3; write nodes by hand from the contract. The fixture helpers of `test_ck_structured.py` may be copied.

## The four sentences (exact text, one line each; the report prints a sentence only through these constants)
- **timeout:** `TEST DID NOT FINISH: the tests were stopped at the time limit (20 minutes unless the project sets its own); later results are missing.`
- **process_exit:** `TEST DID NOT FINISH: the process running the tests ended early (for example System.exit or Runtime.halt); later results are missing.`
- **generic:** `TEST DID NOT FINISH: the test run stopped before it ended normally; later results are missing.`
- **runner timeout:** `TEST DID NOT FINISH: the build was stopped at the runner's time limit; no test results were collected.`

## Statements
**When a sentence prints (spec 11, "When it prints" and the truth table; L = the build did not succeed AND a valid structured file was read)**
- **R1.** Plain failing test, no `task_stop` key, no flag: nothing printed. (Row 1.)
- **R2.** All tests passed (build ok): nothing printed, even with a `task_stop` in the file. (Row 2.)
- **R3.** L, `task_stop == "process_exit"`, records present with failed tests: the process_exit sentence. (Row 3.) Same with no records and the flag. (Row 4.)
- **R4.** L, `task_stop == "timeout"`: the timeout sentence, for any failed count. (Row 5.)
- **R5.** L, no `task_stop` key, flag `no_records_for_failed_task`, failed count 0: the generic sentence. (Row 6.)
- **R6.** L, `task_stop == "other"`, flag, failed 0: the generic sentence. (Row 7.) Same for an unknown value (R9) with the flag and failed 0. (Spec "When it prints" and R13; the table has no separate row for unknown.)
- **R7.** L, `task_stop == "other"` or unknown, failed > 0: nothing. (Row 8.) A run with failed 0 and NO flag and `other`: nothing ("no tests discovered" is not an unfinished run).
- **R8.** No file, a stale file, a refused file (wrong version, `complete` false, bad shape, too big, a link), or unreadable XML: nothing (rows 9 and 10), and `task_stop` of a refused file is NEVER used.

**`task_stop` validation (spec 11, Renderer)**
- **R9.** The value is accepted only when it is a string equal to `timeout`, `process_exit` or `other`. A different string, a number, a list, `null`, an empty string: treated as unknown; the file is NOT refused for it (a bad `task_stop` alone never turns structured rendering into text rendering, and never changes which path a failure takes). The raw value is never echoed anywhere in the agent-visible report.
- **R10.** The value also goes into the coordinator-only `record.json` of the run (spec 11, "the value also goes into the coordinator-only record"): the key is named `task_stop` (Q5b answered).

**Exactly-one-line properties**
- **R11.** At most ONE `TEST DID NOT FINISH` line is printed in a report. When both a specific sentence (`timeout`, `process_exit`) and the generic one would apply (rows 4 and 5 with the flag), the specific one wins. The line is byte-identical to one of the four constants (no variable part: no counts, names, numbers).
- **R12.** The line sits next to the status line (the `BUILD ...` and `TESTS:` lines) in the protected tail: with a diagnostic output far over the 160-line cap, and with failure blocks that fill the room, the line is still printed and still only once, and the status line is still printed. A failure block is never cut in half by it.
- **R13.** No sentence contains the words `killed`, `hung`, `listener`, `recorded` or `no_records`; the report of a run that prints no sentence contains none of them either (the existing pin).
- **R13b.** The line is plain text: it passes the same one-line cleaning as other report lines and contains no raw text from Gradle, the XML or the JSON.

**The fourth sentence (runner-owned, OD5-b)**
- **R14.** When the build subprocess hits the runner's time limit (`rc == 124`), for role `ck-test` and a TEST run (`test <Class>` or `test-all`), the report contains the runner-timeout sentence exactly once, next to the status line, together with the existing `BUILD FAILED (exit 124)` and `TESTS: run 0, failed 0, skipped 0` lines. No result files were collected (so no file or flag exists) and no other sentence appears (row 11 takes precedence over row 10).
- **R15.** The sentence is NOT printed for `ck-test compile`, `ck-code`, `ck-mutant`, nor when `rc` is any other non-zero value.
- **R16.** When processes survive the reap after the build (the runner refuses with exit 3 and a `RUNNER REFUSED` line), no `TEST DID NOT FINISH` line appears (documented in spec R16).
- **R17.** It needs no valid file: it is also printed when a stale or planted `ck-failures.json` exists in the folder the build wrote (nothing is read from it after a timeout).

**Timeout figure (OD4)**
- **R18 (Q6 answered).** The "20 minutes" in the timeout sentence and the 1200 s default come from ONE constant in the listener and one in the renderer, and a test pins that they agree (spec 11, Sentences). The pin reads the listener's constant as text (a string pin on the listener source, as the spec says "like test:578"; allowed here although sheet 1 does not count string-search kills for mutation) and asserts it equals the renderer's constant. [Correction round 2026-12-21, owner approved: the listener constant may be written as a Groovy long literal (`1200L`) or with underscores; the pin accepts an optional `L` suffix.]

**Correction round 2026-12-21 (owner approved; the sheet's statements above are unchanged, these say how the first drafts went wrong):**
- **Runner time limit in the stub (R14, R15, R16, R17).** The stub build branch of the runner does not turn a subprocess timeout into rc 124 (the production branch does), so a stub that merely runs too long crashes the runner instead of giving rc 124. The suite must NOT rely on that: the stub itself exits with status 124 (what the production branch would report), and the case asserts what the report shows for rc 124. Test cases for R15 must not be satisfied by a crashed runner: each "not printed" case first asserts that a report was produced.
- **Survivors (R16).** In stub mode the runner sees surviving processes only through the `CK_RUN_PROC` setting (a fake process folder, with `CK_RUN_PROC_USER`), as the existing `test_ck_run.py` does in its survivor case; use that. Correction round 3 (2026-12-24, owner approved): `CK_RUN_PROC_USER` is a user NAME that exists on the machine (not a numeric uid: a uid string finds no process), `CK_RUN_WAIT` is 0 (INTERFACE.md), and the fake process entry must appear DURING the build (the stub plants it), because a run that is refused before the build never reaches the survivor check; each R16 case asserts that the build ran (the stub left a marker) and then that the runner refused with exit 3 and a `RUNNER REFUSED` line.
- **FAIL lines (R23 and any check that looks for a FAIL line).** The report's FAIL lines are indented with two spaces (H10 SHEET, "FAIL lines start with 2 spaces"); look for them after stripping leading spaces. A check that looks for a FAIL line at column 0 passes without testing anything.
- **Control characters (R13b).** XML 1.0 cannot hold a raw ESC (U+001B) character: the XML file would be unreadable and the report (rightly, R8) prints nothing. Put such a character only into the JSON record or a log, and keep every XML well-formed.
- **Hermetic and strict harness (correction round 3, 2026-12-24, owner approved).** Every case, including R24's run of the old suite, runs with the same cleaned environment (no `SEP_*`, `CK_*` or `SB_*` from the caller except what the suite sets). The pin of R18 finds the renderer's constant as the one module-level number equal to 1200 and FAILS loudly if there is none or more than one. A call of `filter_results` or `load_structured` whose signature differs from the interface note FAILS the suite loudly (correction round 4, 2026-12-24, owner approved: the note now lists `expected_task=None` on `load_structured` too; your expected signature must be the one in the interface note you are given, taken from it and not from memory); the suite does not try alternative argument values until a call succeeds.
- **Redaction lists.** If the harness cannot build the redaction lists, the report withholds messages ("redaction lists unavailable"); a case about shown message text must make the lists available (or say in its name that it covers only the withheld branch).

**Version compatibility (R18 of the spec; v2 is kept)**
- **R19.** An OLD listener file (v2, no `task_stop`, with or without the flag) read by the new renderer: rows 1, 5, 7 and 8 above, never an error.
- **R20.** A NEW listener file (v2 with `task_stop`) read by the renderer of before OD5 (which knows only the keys it names): a file with the extra key is not refused for it. Test with the new renderer that: a valid file with the key loads (`load_structured` returns the records) and the key changes nothing else (the records, the matching and the rows are identical with and without it).
- **R21.** A file with `v == 3` (or any version other than 2) is refused as before: whole run on the text path, no sentence from it.
- **R22.** A run whose failed tests were reported before the JVM died (records present, no flag, `task_stop == "process_exit"`) prints the process_exit sentence; the same run WITHOUT the key (an old listener) prints nothing (accepted rolling-upgrade limitation, spec 11).

**Negative controls (R15 of the spec)**
- **R23.** A plain failing test whose message, type, cause or trace contains the text `Timeout has been exceeded`, `non-zero exit value`, `TEST DID NOT FINISH` or `System.exit`: no sentence, and the text itself is shown or withheld exactly as for any other failure text (the H10 rules).

**Unchanged behaviour**
- **R24.** Every case of the existing `test_ck_structured.py` that does not mention the new line passes unchanged on the new code; the pin at `test_ck_structured.py:492` (the report contains none of `killed`, `hung`, `listener`, `recorded`, `no_records`) passes unchanged, because its fixture has failed tests with the flag and no key. Run that suite as a regression gate; do not rewrite it. [Owner ruling 2026-12-24 (option A): the gate is the old suite UNCHANGED EXCEPT seven pins whose text approved decisions made stale, each rewritten from the approval and listed in `sep/docs/h12/R24_PINS.md` (R7 duplicate keys, two pins; the stale copy reason; the 8 MiB limit, two pins; the one lock; the flag-line condition and its locked read). The pin at line 577 (the UNVERIFIED caveat) is not changed: the code must keep the caveat.]

## Not required here
The number of lines of a full report; the position of the line relative to other protected lines beyond "next to the status line"; how `task_stop` is computed (sheet 1); the live runs OD9.

## Questions for the owner before this sheet is approved
- **Q5.** ANSWERED 2026-12-21 (owner: "I agree with your proposals for all of Q5, 5b, 5c, Q6"): keyword `stop=None`, a dict with the key `task_stop`. Original question: The interface by which the stop value reaches `filter_results` (spec: "`stop=dict` through OD6's `functools.partial`"). Does the writer get the signature from an interface note written with the code, or does the owner fix the name now (proposal: a keyword `stop=None`, a dict with the key `task_stop`)?
- **Q5b.** ANSWERED (same words): `task_stop`. Original question: The key name of the value in the coordinator-only `record.json`.
- **Q6.** ANSWERED (same words): a text pin on the listener's one constant, with the renderer's constant compared. Original question: How the constant-agreement pin reads the listener's number (a text pin on the listener source, as the spec says "like test:578"; the sheet must say that is allowed here although sheet 1 forbids string-search kills for mutation counting).

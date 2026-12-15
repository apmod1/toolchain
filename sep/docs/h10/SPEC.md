# H10: test class names and test names in the ck-test report

Status: DRAFT, revision 2 (2026-12-07). The owner chose the design: names are shown only when they are literally present in test
files ck-test may read; parameter suffixes are reduced to an index; forged report lines are closed. Exact texts marked
[TEXT] are proposals that the owner may still change; tests keep each of them in one constant. Nothing here is built.

## Problem

The report that ck-test receives names each failing test. Today the class part and the test part are copied from the JUnit XML
(only a `[...]` suffix is cleaned), and only `\n` in a failure message is replaced. A name or message can therefore print text
the agent never typed, and line-breaking characters can add lines to the report, including a line that looks like the
`TESTS:` line that ck-test's brief treats as proof that a run counted.

## Terms

- **Readable test source**: a file under `app/src/test/` in ck-test's workspace whose name ends in `.kt`, `.java` or `.kts`
  (any letter case) and that ck-test's role may read: listed by the owner with `--modify`, or under the agent folder
  `app/src/test/java/com/example/agent/`. A file under a `deny` path is never readable. A file that exists in the workspace but
  that the role may not read is NOT a readable test source, whatever it contains.
- **Allowed names**: the union of
  (a) every maximal match of `[A-Za-z_][A-Za-z0-9_$]*` in the text of the readable test sources (comments and strings
      included);
  (b) every non-empty text between two backticks on one line of a readable test source, containing no backtick, line feed or
      carriage return (Kotlin names such as `` `returns null when empty` ``);
  (c) the fixed names `initializationError` and `classMethod` (names JUnit or Gradle use for failures outside a test method).
- **Class part**: the text after the last `.` of the XML `classname`. **Test part**: the XML `name`. Its **head** is the text
  before the first `[`; its **suffix** is the first `[` and everything after it (absent when there is no `[`).
- **Result text**: any text taken from a result file: class part, test part, failure message, and the cause and frame lines.
- **Line-breaking or control character**: U+0000 to U+0008, U+000A to U+001F (so line feed, carriage return, vertical tab,
  form feed and U+001C to U+001E are included), U+007F, U+0080 to U+009F (including U+0085), U+2028 and U+2029. Tab
  (U+0009) is listed separately in statement 14.

## Statements

### 1. Scope

1. The rules apply to every FAIL line of `test <Class>` and `test-all` for ck-test, from every result file.
2. Reports for ck-code and ck-mutant are unchanged. `compile` reports are unchanged.
3. Names of passing and skipped tests are not printed (unchanged).

### 2. Class part

4. The class part is shown unchanged if it is at most 200 characters and either it is an allowed name, or it contains `$` and
   every piece between `$` signs is a non-empty allowed name (nested classes appear as `Outer$Inner`).
5. Otherwise the class part is replaced by `‹withheld›` [TEXT].

### 3. Test part

6. The head is shown unchanged if it is an allowed name of at most 200 characters; otherwise it is replaced by `‹withheld›`
   [TEXT]. An empty head is withheld.
7. A suffix that is exactly `[`, then 1 to 10 ASCII digits, then `]`, with nothing after it, is shown unchanged (the
   parameter index).
8. Any other suffix is replaced by `[‹withheld›]` [TEXT], whatever it contains.
9. Head and suffix are judged separately: a withheld head does not change how the suffix is shown, and the reverse.
10. Whether a name is shown does not depend on whether the redaction lists could be built.
11. Whether a name is shown does not depend on the deny list or the signature sheet. (A name the agent typed tells it nothing;
    withholding typed names that happen to be private would only add a membership oracle.)
12. A name that occurs only in a test file the role cannot read is withheld, also when that file is in the workspace, also
    when the file is in the build (stale results, a planted result file), and also under `test-all`.

### 4. Lines of the report

13. For `test` and `test-all`, except in the case of statement 17, the report has exactly one line that starts with `TESTS:`
    at the beginning of the line, the runner's own, and its counts are those of the result files, whatever the result text,
    file names or other run input contain. The report's line caps never remove the `TESTS:` line, however many `rejected:`,
    `warning:` or diagnostic lines come before it.
14. Within each line of the report (the report split at line feeds), no line-breaking or control character appears, and no
    tab, whatever its source: result text, file names in `rejected:` or `warning:` lines, or diagnostics. Each such character
    in source text is replaced by one space (in a failure message, before the message is cleaned).
15. Splitting the report with Python's `str.splitlines()` gives the same number of lines as the same run with harmless text in
    the same places. Every FAIL line starts with 2 spaces and `FAIL `; every `at` and `Caused by:` line starts with 6 spaces.
16. The same result files give the same report (apart from the run id).

### 5. Unreadable result files

17. If any result file of the run cannot be parsed as XML, the report shows no `TESTS:` line and no FAIL, `at` or `Caused by:`
    line, and shows the line `RESULTS UNREADABLE (this run does not count)` [TEXT] in place of the `TESTS:` line. Nothing from
    the parser (no traceback, no file path, no line or column of the error) appears on stdout or stderr. The exit status is the
    one the build gives (0 or 1), as before.
18. A result file name that breaks the existing file rules is still ignored without failing the run (unchanged).

### 6. What stays the same

19. Withholding a name does not change the `TESTS:` counts, the number of FAIL lines (within the existing caps) or the exit
    status.
20. Failure messages, `Caused by:` lines, stack frames and compile diagnostics are handled as before, except for statement 14.
21. The unfiltered XML is kept in the run folder, which no role may read.
22. (H8) The report for `test <HiddenClass>` equals the report for a class that does not exist, after removing the class name
    and the run id.

## Not covered (accepted)

- Names that test code assembles at run time from plain words and digits that also occur in readable sources, and the
  pass/fail and count channels. This is limitation D. The threat model is accidental leakage, not a hostile agent.
- What test code reads at run time (H11) and the static scan of agent test files (`~/ck-h11-draft/SCAN_SPEC.md`).

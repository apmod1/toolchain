# Owner decisions that amend SPEC.md (SPEC.md itself is unchanged), and extra signatures

## Accepted behaviour (do not write tests that contradict these)
1. An indented `Caused by:` line (for example under `Suppressed:`) is not shown. Only a `Caused by:` at the start of a line, followed by a
   dotted class name and then `: ` or the end of the line, is a cause. A cause whose class has no package is ignored.
2. A stack line is a frame only if, trimmed, it starts with `at ` and ends like a source location: `(...:<number>)`, `(Name.kt)`, `(Name.java)`,
   `(Native Method)`, `(Unknown Source)` or `(<generated>)`. Other lines are ignored and not counted as omitted. Continuation lines of a
   message are never joined into a cause.
3. A name containing a tab or another control character is withheld, even if a readable source has it between backticks.
4. A word that starts with a digit gives no allowed name.
5. Compile reports are not flattened. A message that forges a real-looking frame or cause line cannot be told apart: do not test for that.

## Extra signature: compiler diagnostics
The stub can put diagnostic lines into the log: `e: file://<scratch_dir>/<repo-relative .kt path>:<line>:<column> <message>` (`w:` for warnings).
The report shows them for test files as indented `error <path>:<line>:<column> <message>` lines; ck-test messages are redacted like other messages.

## Extra environment variable
SEP_BASELINE names a folder with the same programs as they were BEFORE this change (do not read its files). For behaviour the spec calls
unchanged, you may run the same fixture against both and compare the reports after normalising run ids and revision hashes.

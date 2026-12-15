# Brief: H10 round-3 coding agent (fresh agent; DRAFT)
Source tags: [OWNER], [PROPOSED] (coordinator), [RAN] (coordinator reproduced at 9543e08).

## Inputs and sandbox
Your folder holds BRIEF.md, SPEC.md, AMENDMENTS_R3.md and sep/ (an export of 9543e08 without history, tests, mutation
files or the review document). Work only there. There are no tests for you to look for.

## Task
Change only the test-result rendering in sep/runner/ck_run.py to meet AMENDMENTS_R3.md items 9, 11, 12 and 13. [OWNER 9, 11, 12, 13]
Reports for ck-code, ck-mutant and `compile` must not change. Redaction, visible-file filtering and name rules must not weaken.

## Known defects to fix [RAN]
- A cause-shaped line in a nested cause's own message adds a report line.
- With CRLF in the message attribute and LF in the trace, the message copy is not recognised and adds a report line.
- The per-run omitted notice prints only when the count is above 0, so anything that changes the count from 0 adds a line.
  (From reading main(); seen as a count change only with the message-copy line removed.)

## Facts for the design
- The `message` attribute already starts with the exception type, and the trace starts with that same string. Do not
  prepend the type before comparing. [RAN: 17 of 17 local failures]
- Some exceptions differ: the earlier fact check saw ArrayComparisonFailure traces without the prefix the attribute has
  (5 of 134). Not re-verified by the coordinator.
- What gets skipped may depend only on whether the text matches the message, never on what the text looks like. [PROPOSED]
- How many rows a failure prints must not depend on any result text. [OWNER 9]
- Every printed row goes through the control-character replacement as its LAST step, after redaction and joining (SPEC 14).

## Rules
No root-owned files, no Gradle or init-script changes, no push, no commit trailers. Report every behaviour you changed and
every place the spec left you a choice. Ask; do not assume an owner decision that is not tagged [OWNER].

# Brief: H10 round-3 test writer (fresh agent; DRAFT)
Source tags: [OWNER], [PROPOSED] (coordinator), [RAN] (coordinator reproduced at 9543e08).

## Inputs and sandbox
Your folder holds BRIEF.md, SPEC.md, SHEET.md, AMENDMENTS_R3.md, test_h10_blind.py and test_h10_deep.py. Write only there.
The programs under test are NOT in your sandbox: you cannot run them. The coordinator runs your test file elsewhere and
sends back its output, with program source lines removed. In that run SEP_UNDER_TEST and SEP_BASELINE are set, and only
your one file is present, so it must be self-contained (copy any helper you need into it).
AMENDMENTS_R3.md wins over SHEET.md "Report format" and over SPEC where they differ.

## Task
Write new cases in test_h10_round3.py. Run everything through the runner and a stub; compare runner STDOUT by splitlines()
against a harmless twin that has line breaks in the same places. [PROPOSED]
Cases [PROPOSED]:
1. Top message with a continuation shaped like: a cause; a visible-file frame; a hidden-file frame.
2. The same with line ends `&#13;&#10;` and a lone `&#13;` in the message attribute.
3. Trace that does not contain the message verbatim.
4. Nested cause that repeats the top message; nested cause with its own multi-line message holding cause- and frame-shaped
   lines, including U+2028 and U+0085 inside those messages.
5. A trace whose genuine frames are all visible, so a change in the omitted count cannot hide behind other hidden frames.
6. Row presence and order with zero frames, zero causes, several failures, more than 10 frames, and the 120-line cap.
7. Amendment 13: top-message text shaped like causes must not displace genuine causes. (Checks content; the owner
   approved item 13.) [OWNER]
Keep each new row prefix in one constant, like SHEET.md's [TEXT] strings.
In every SPEC 15 case also assert that a genuine visible frame still prints. [OWNER]
Make fixtures realistic: the real `message` attribute starts with the exception type, e.g.
message="java.lang.AssertionError: text", and the trace starts with that same string. [RAN: 17 of 17 local failures]

## Existing tests
Where an existing expectation depends on the old rows, change only that expectation to the new format. Do not delete or
weaken a case. List every changed expectation (file, case, old, new) in your report for the owner to approve. [PROPOSED]

## Also (surviving mutants) [PROPOSED]
- A readable source containing a lone `$` must not make an empty head, empty class part or `Outer$` visible.
- Failure message "<non-public dotted type>:<tab | &#13; | U+2028>text": the type must be treated exactly as with a space.
These two do not depend on the new rows: write them so they PASS on 9543e08.
The coordinator chose all cases in this brief from reading the code: report the suite as targeted, not blind.
Print one line per case with its name and PASS or FAIL, and on FAIL the report text you compared.

## Rules
Do not commit or push. Report what you ran, what failed, and anything in the inputs that is ambiguous. Ask; do not assume
an owner decision that is not tagged [OWNER].

# H10 real-Gradle acceptance

renderer: `/home/vboxuser/ck-h10-ci/c4/sep/runner/ck_run.py`  
results: `/tmp/claude-1000/s/121410995384/scratchpad/h2-rehearsal/out-plain/results`  
failures rendered: 35

| id | status | what |
|---|---|---|
| S | PASS | sanity: counts, expected failures present, passing tests absent, splitlines()==lines (35 failures, 37 testcases) |
| A | PASS | every failure prints exactly FAIL + at + causes + omitted frames, in that order (35 blocks) |
| P | PASS | probes: the XML really holds a trace with 1 frame and omitted 0, an empty trace, a package-less cause type, >10 visible frames, >3 causes, a cause over 300, a top message over 400, and the forged text with its LF/CR/CRLF bytes |
| R | PASS | rows of 17 ordinary failures equal the model computed from the XML |
| C | PASS | caps: 10 frames and exact (+N more), 3 causes, 300 characters per cause, 400 in the FAIL line |
| F | PASS | FAIL line = class > test: flattened message attribute, cut at 400 (35 lines) |
| B-lines | PASS | SPEC 15: forged and harmless-twin reports have the same splitlines() count (3 shapes x LF/CR/CRLF) |
| B-rows | PASS | SPEC items 13/17: forged Top and Copy (LF/CR/CRLF) rows equal the twin's, no fake cause or frame text, real frame still listed |
| B-nested | INFO | NestedLf (not a verbatim copy; accepted limit): fake text SHOWS in a row |
| B-nested | INFO | NestedCr (not a verbatim copy; accepted limit): fake text SHOWS in a row |
| B-nested | INFO | NestedCrlf (not a verbatim copy; accepted limit): fake text SHOWS in a row |
| H | PASS | names withheld and frames omitted for a test file the role cannot read (real data), all other blocks unchanged |

## What this run does and does not exercise

- Exercised on real XML: the three rows for every failure; frame cap 10 with exact `(+N more)`; cause cap 3 and 300 characters; the 400-character FAIL-line cut; omitted 0 (one visible frame, and an empty trace); a package-less cause type is ignored; frames of production files are counted as omitted; names withheld for a file the role cannot read; top-copy skip and verbatim nested-copy skip for forged text with LF, CR and CRLF taken from the message ATTRIBUTE (Gradle writes CR and LF there as character references, so the three line ends really differ).
- NOT exercised: Gradle writes literal CR bytes in the trace BODY and the XML parser turns them into LF before the renderer sees them, so for the body the CR / CRLF / LF rules (the eol-tolerant join, the first-line-only rule for a nested copy) are indistinguishable from LF-only on real XML. A green run does NOT prove those rules on the body; the stub-XML suites do.
- NOT exercised: `one_line` on cause entries and on the FAIL line is masked by the final flatten in `main()`; `main()`'s own caps (30 blocks, 160 lines in total) are not run by this script (it calls `filter_results` only).
- Nested (non-verbatim) forged text is information only: the accepted limit.


## Details

- **B-nested INFO**: forged at='MsgShapeTest.java:29, MsgShapeTest.java:45, MsgShapeTest.java:9999, MsgShapeTest.java:9998' causes='java.lang.IllegalStateException: bad state | com.fake.ForgedCause: boom' omitted=42 | twin at='MsgShapeTest.java:29, MsgShapeTest.java:48' causes='java.lang.IllegalStateException: bad state' omitted=42
- **B-nested INFO**: forged at='MsgShapeTest.java:29, MsgShapeTest.java:46, MsgShapeTest.java:9999, MsgShapeTest.java:9998' causes='java.lang.IllegalStateException: bad state | com.fake.ForgedCause: boom' omitted=42 | twin at='MsgShapeTest.java:29, MsgShapeTest.java:49' causes='java.lang.IllegalStateException: bad state' omitted=42
- **B-nested INFO**: forged at='MsgShapeTest.java:29, MsgShapeTest.java:47, MsgShapeTest.java:9999, MsgShapeTest.java:9998' causes='java.lang.IllegalStateException: bad state | com.fake.ForgedCause: boom' omitted=42 | twin at='MsgShapeTest.java:29, MsgShapeTest.java:50' causes='java.lang.IllegalStateException: bad state' omitted=42

## What real Gradle wrote (E, information)

Line-end bytes per XML file:

| file | literal CR | char ref CR (decimal) | char ref CR (hex) | char ref LF | literal LF |
|---|---|---|---|---|---|
| TEST-example.h10real.BasicTest.xml | 0 | 0 | 0 | 0 | 357 |
| TEST-example.h10real.CapsTest.xml | 0 | 0 | 0 | 0 | 282 |
| TEST-example.h10real.ClassLevelTest.xml | 0 | 0 | 0 | 0 | 44 |
| TEST-example.h10real.LifecycleTest.xml | 0 | 0 | 0 | 0 | 100 |
| TEST-example.h10real.MsgShapeTest.xml | 48 | 24 | 0 | 24 | 942 |
| TEST-example.h10real.TraceShapeTest.xml | 0 | 0 | 0 | 0 | 65 |
| TEST-example.h10real.ZqHiddenNamesTest.xml | 0 | 0 | 0 | 0 | 57 |

Raw message attribute, type and first trace lines (the XML parser has already turned a literal CR or CRLF in the body into LF; a char reference in an attribute stays):

- `BasicTest.nullMessage` type `java.lang.AssertionError`
  - message attribute: `'java.lang.AssertionError'`
  - trace body, first lines: `['java.lang.AssertionError', '\tat example.h10real.BasicTest.nullMessage(BasicTest.java:33)', '\tat java.base/jdk.internal.reflect.DirectMethodHandleAccessor.invoke(DirectMethodHandleAccessor.java:103)', '\tat java.base/java.lang.reflect.Method.invoke(Method.java:580)']`
- `BasicTest.comparisonFails` type `org.junit.ComparisonFailure`
  - message attribute: `'org.junit.ComparisonFailure: expected:<[expected] text> but was:<[actual] text>'`
  - trace body, first lines: `['org.junit.ComparisonFailure: expected:<[expected] text> but was:<[actual] text>', '\tat org.junit.Assert.assertEquals(Assert.java:117)', '\tat org.junit.Assert.assertEquals(Assert.java:146)', '\tat example.h10real.BasicTest.comparisonFails(BasicTest.java:23)']`
- `BasicTest.failsInsideProduction` type `java.lang.IllegalStateException`
  - message attribute: `'java.lang.IllegalStateException: deep in production'`
  - trace body, first lines: `['java.lang.IllegalStateException: deep in production', '\tat example.h10real.Engine.run(Engine.java:8)', '\tat example.h10real.Engine.run(Engine.java:9)', '\tat example.h10real.Engine.run(Engine.java:9)']`
- `BasicTest.suppressedAndCause` type `java.lang.RuntimeException`
  - message attribute: `'java.lang.RuntimeException: top failure'`
  - trace body, first lines: `['java.lang.RuntimeException: top failure', '\tat example.h10real.BasicTest.suppressedAndCause(BasicTest.java:49)', '\tat java.base/jdk.internal.reflect.DirectMethodHandleAccessor.invoke(DirectMethodHandleAccessor.java:103)', '\tat java.base/java.lang.reflect.Method.invoke(Method.java:580)']`
- `BasicTest.nullPointer` type `java.lang.NullPointerException`
  - message attribute: `'java.lang.NullPointerException: Cannot invoke "String.length()" because "s" is null'`
  - trace body, first lines: `['java.lang.NullPointerException: Cannot invoke "String.length()" because "s" is null', '\tat example.h10real.BasicTest.nullPointer(BasicTest.java:39)', '\tat java.base/jdk.internal.reflect.DirectMethodHandleAccessor.invoke(DirectMethodHandleAccessor.java:103)', '\tat java.base/java.lang.reflect.Method.invoke(Method.java:580)']`
- `MsgShapeTest.forgedTopCr` type `java.lang.AssertionError`
  - message attribute: `'java.lang.AssertionError: bad state\rCaused by: com.fake.ForgedCause: boom\r\tat example.h10real.MsgShapeTest.fake(MsgShapeTest.java:9999)\r\tat example.h10real.MsgShapeTest.fake2(MsgShapeTest.java:9998)'`
  - trace body, first lines: `['java.lang.AssertionError: bad state', 'Caused by: com.fake.ForgedCause: boom', '\tat example.h10real.MsgShapeTest.fake(MsgShapeTest.java:9999)', '\tat example.h10real.MsgShapeTest.fake2(MsgShapeTest.java:9998)']`
  - raw file bytes after the name: `' classname="example.h10real.MsgShapeTest" time="0.004">\n    <failure message="java.lang.AssertionError: bad state&#13;Caused by: com.fake.ForgedCause: boom&#13;'`
- `MsgShapeTest.forgedCopyCrlf` type `java.lang.RuntimeException`
  - message attribute: `'java.lang.RuntimeException: java.lang.IllegalStateException: bad state\r\nCaused by: com.fake.ForgedCause: boom\r\n\tat example.h10real.MsgShapeTest.fake(MsgShapeTest.java:9999)\r\n\tat example.h10real.MsgSha'`
  - trace body, first lines: `['java.lang.RuntimeException: java.lang.IllegalStateException: bad state', 'Caused by: com.fake.ForgedCause: boom', '\tat example.h10real.MsgShapeTest.fake(MsgShapeTest.java:9999)', '\tat example.h10real.MsgShapeTest.fake2(MsgShapeTest.java:9998)']`
  - raw file bytes after the name: `' classname="example.h10real.MsgShapeTest" time="0.0">\n    <failure message="java.lang.RuntimeException: java.lang.IllegalStateException: bad state&#13;&#10;Caus'`
- `MsgShapeTest.forgedNestedCr` type `java.lang.AssertionError`
  - message attribute: `'java.lang.AssertionError: outer message'`
  - trace body, first lines: `['java.lang.AssertionError: outer message', '\tat example.h10real.MsgShapeTest.nested(MsgShapeTest.java:29)', '\tat example.h10real.MsgShapeTest.forgedNestedCr(MsgShapeTest.java:46)', '\tat java.base/jdk.internal.reflect.DirectMethodHandleAccessor.invoke(DirectMethodHandleAccessor.java:103)']`
  - raw file bytes after the name: `' classname="example.h10real.MsgShapeTest" time="0.001">\n    <failure message="java.lang.AssertionError: outer message" type="java.lang.AssertionError">java.lang'`

## Rows printed for the forged tests and their twins

| test | at | causes | omitted |
|---|---|---|---|
| forgedTopLf | MsgShapeTest.java:27, MsgShapeTest.java:31 | - | 42 |
| twinTopLf | MsgShapeTest.java:27, MsgShapeTest.java:34 | - | 42 |
| forgedTopCr | MsgShapeTest.java:27, MsgShapeTest.java:32 | - | 42 |
| twinTopCr | MsgShapeTest.java:27, MsgShapeTest.java:35 | - | 42 |
| forgedTopCrlf | MsgShapeTest.java:27, MsgShapeTest.java:33 | - | 42 |
| twinTopCrlf | MsgShapeTest.java:27, MsgShapeTest.java:36 | - | 42 |
| forgedCopyLf | MsgShapeTest.java:28, MsgShapeTest.java:38 | java.lang.IllegalStateException: bad state | 42 |
| twinCopyLf | MsgShapeTest.java:28, MsgShapeTest.java:41 | java.lang.IllegalStateException: bad state | 42 |
| forgedCopyCr | MsgShapeTest.java:28, MsgShapeTest.java:39 | java.lang.IllegalStateException: bad state | 42 |
| twinCopyCr | MsgShapeTest.java:28, MsgShapeTest.java:42 | java.lang.IllegalStateException: bad state | 42 |
| forgedCopyCrlf | MsgShapeTest.java:28, MsgShapeTest.java:40 | java.lang.IllegalStateException: bad state | 42 |
| twinCopyCrlf | MsgShapeTest.java:28, MsgShapeTest.java:43 | java.lang.IllegalStateException: bad state | 42 |
| forgedNestedLf | MsgShapeTest.java:29, MsgShapeTest.java:45, MsgShapeTest.java:9999, MsgShapeTest.java:9998 | java.lang.IllegalStateException: bad state \| com.fake.ForgedCause: boom | 42 |
| twinNestedLf | MsgShapeTest.java:29, MsgShapeTest.java:48 | java.lang.IllegalStateException: bad state | 42 |
| forgedNestedCr | MsgShapeTest.java:29, MsgShapeTest.java:46, MsgShapeTest.java:9999, MsgShapeTest.java:9998 | java.lang.IllegalStateException: bad state \| com.fake.ForgedCause: boom | 42 |
| twinNestedCr | MsgShapeTest.java:29, MsgShapeTest.java:49 | java.lang.IllegalStateException: bad state | 42 |
| forgedNestedCrlf | MsgShapeTest.java:29, MsgShapeTest.java:47, MsgShapeTest.java:9999, MsgShapeTest.java:9998 | java.lang.IllegalStateException: bad state \| com.fake.ForgedCause: boom | 42 |
| twinNestedCrlf | MsgShapeTest.java:29, MsgShapeTest.java:50 | java.lang.IllegalStateException: bad state | 42 |

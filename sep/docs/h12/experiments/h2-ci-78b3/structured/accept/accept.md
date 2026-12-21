# H12 structured-failure acceptance

Renderer: `sep/runner/ck_run.py` (sha256 5e50f6a564fe225f). Project: `scripts/ci/structured/project`.

Path expectations (check A, TABLE in accept.py) are GUESSES made before any real run. A different path is information, never a failure; correct the table after reading this report.

**Result: no check failed** (0 FAIL, 322 PASS, 25 INFO/NOTE)

## Check summary

| check | scope | PASS | FAIL | INFO/NOTE |
|---|---|---|---|---|
| A | test | 32 | 0 | 7 |
| A | testBrokenMessage | 0 | 0 | 1 |
| A | testBrokenToString | 0 | 0 | 1 |
| A | testBudget | 0 | 0 | 5 |
| A | testChains | 0 | 0 | 2 |
| A-min | test | 1 | 0 | 0 |
| B0 | project | 1 | 0 | 0 |
| B1 | test | 3 | 0 | 0 |
| B2 | test | 3 | 0 | 0 |
| B3 | test | 3 | 0 | 0 |
| BG | testBudget | 5 | 0 | 0 |
| BG | testChains | 2 | 0 | 0 |
| C | test | 34 | 0 | 2 |
| C | testBrokenMessage | 0 | 0 | 1 |
| C | testBrokenToString | 0 | 0 | 1 |
| C | testBudget | 5 | 0 | 0 |
| C | testChains | 2 | 0 | 0 |
| E | test | 1 | 0 | 0 |
| E | testBrokenMessage | 1 | 0 | 0 |
| E | testBrokenToString | 1 | 0 | 0 |
| E | testBudget | 1 | 0 | 0 |
| E | testChains | 1 | 0 | 0 |
| E | testCycle | 1 | 0 | 0 |
| E | testExit | 1 | 0 | 0 |
| E | testHalt | 1 | 0 | 0 |
| E | testPass | 1 | 0 | 0 |
| F | test | 1 | 0 | 0 |
| F | testBrokenMessage | 1 | 0 | 0 |
| F | testBrokenToString | 1 | 0 | 0 |
| F | testBudget | 1 | 0 | 0 |
| F | testChains | 1 | 0 | 0 |
| F | testCycle | 1 | 0 | 0 |
| F | testExit | 1 | 0 | 0 |
| F | testHalt | 1 | 0 | 0 |
| F | testPass | 1 | 0 | 0 |
| G-at | test | 72 | 0 | 0 |
| G-at | testBrokenMessage | 2 | 0 | 0 |
| G-at | testBrokenToString | 2 | 0 | 0 |
| G-at | testBudget | 10 | 0 | 0 |
| G-at | testChains | 4 | 0 | 0 |
| G-cover | test | 1 | 0 | 0 |
| G-omit | test | 72 | 0 | 0 |
| G-omit | testBrokenMessage | 2 | 0 | 0 |
| G-omit | testBrokenToString | 1 | 0 | 1 |
| G-omit | testBudget | 10 | 0 | 0 |
| G-omit | testChains | 4 | 0 | 0 |
| J | testCycle | 0 | 0 | 1 |
| J | testExit | 0 | 0 | 1 |
| J | testHalt | 0 | 0 | 1 |
| M | testCycle | 0 | 0 | 1 |
| M-mode | test | 1 | 0 | 0 |
| M-mode | testBrokenMessage | 1 | 0 | 0 |
| M-mode | testBrokenToString | 1 | 0 | 0 |
| M-mode | testBudget | 1 | 0 | 0 |
| M-mode | testChains | 1 | 0 | 0 |
| M-mode | testCycle | 1 | 0 | 0 |
| M-mode | testExit | 1 | 0 | 0 |
| M-mode | testHalt | 1 | 0 | 0 |
| M-mode | testPass | 1 | 0 | 0 |
| S | test | 1 | 0 | 0 |
| S | testBrokenMessage | 1 | 0 | 0 |
| S | testBrokenToString | 1 | 0 | 0 |
| S | testBudget | 1 | 0 | 0 |
| S | testChains | 1 | 0 | 0 |
| S | testCycle | 1 | 0 | 0 |
| S | testExit | 1 | 0 | 0 |
| S | testHalt | 1 | 0 | 0 |
| S | testPass | 1 | 0 | 0 |
| T | test | 1 | 0 | 0 |
| T | testBrokenMessage | 1 | 0 | 0 |
| T | testBrokenToString | 1 | 0 | 0 |
| T | testBudget | 1 | 0 | 0 |
| T | testChains | 1 | 0 | 0 |
| T | testCycle | 1 | 0 | 0 |
| T | testExit | 1 | 0 | 0 |
| T | testHalt | 1 | 0 | 0 |
| T | testPass | 1 | 0 | 0 |
| X | test | 1 | 0 | 0 |
| X | testBrokenMessage | 1 | 0 | 0 |
| X | testBrokenToString | 1 | 0 | 0 |
| X | testBudget | 1 | 0 | 0 |
| X | testChains | 1 | 0 | 0 |
| X-null | test | 1 | 0 | 0 |

## Failed checks

none

## Task `test`

JSON file: present. XML failed testcases: 39. Renderer: run=44 failed=39 skipped=2.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|
| AfterBothFailTest.bodyFails | either | structured | text | - | two failures on one test: no expectation |
| ArrayAssertTest.intArraysDiffer | structured | structured | text | - | ArrayComparisonFailure: message form may differ between getMessage() and toString() |
| ArrayAssertTest.lengthsDiffer | structured | structured | text | - | ArrayComparisonFailure: message form may differ between getMessage() and toString() |
| BeforeClassFailureTest.classMethod | structured | structured | text | - | class-level failure; two real runs: arrives as testcase classMethod and takes the structured path |
| CustomExceptionTest.nestedClassAsTop | structured | structured | text | - |  |
| CustomExceptionTest.topLevelTestClass | structured | structured | text | - |  |
| CustomExceptionTest.nestedClassAsCause | structured | structured | text | - |  |
| CustomToStringTest.nullMessageCustomString | either | structured | text | - | nullMessageCustomString: no expectation (text with the first listener, "message mismatch"; structured with the second). customFormAsCause: accepted difference (d), see ALLOW |
| CustomToStringTest.customFormAsCause | either | structured | text | causes | nullMessageCustomString: no expectation (text with the first listener, "message mismatch"; structured with the second). customFormAsCause: accepted difference (d), see ALLOW |
| CustomToStringTest.multiLineToString | either | structured | text | - | nullMessageCustomString: no expectation (text with the first listener, "message mismatch"; structured with the second). customFormAsCause: accepted difference (d), see ALLOW |
| CustomToStringTest.differentForms | either | structured | text | - | nullMessageCustomString: no expectation (text with the first listener, "message mismatch"; structured with the second). customFormAsCause: accepted difference (d), see ALLOW |
| DeepStackTest.deepCause | structured | structured | text | - | rows must be equal on both paths (compared strictly), and the golden checks G-at / G-omit apply (computed from the XML trace) |
| DeepStackTest.deepInTestCode | structured | structured | text | - | rows must be equal on both paths (compared strictly), and the golden checks G-at / G-omit apply (computed from the XML trace) |
| DeepStackTest.deepInProductionCode | structured | structured | text | - | rows must be equal on both paths (compared strictly), and the golden checks G-at / G-omit apply (computed from the XML trace) |
| EmptyCauseMessageTest.nullMessage | structured | structured | text | - | DESIGN 5(a): an empty-message cause shows as its type (emptyMessage only, see ALLOW) |
| EmptyCauseMessageTest.emptyMessage | structured | structured | text | causes | DESIGN 5(a): an empty-message cause shows as its type (emptyMessage only, see ALLOW) |
| ForgedNestedTest.forgedCrlf | structured | structured | text | at,causes |  |
| ForgedNestedTest.forgedCr | structured | structured | text | at,causes |  |
| ForgedNestedTest.forgedLf | structured | structured | text | at,causes |  |
| HugeMessageTest.hugeCauseMessage | structured | structured | text | - | D3: a message over 8000 characters must still match (length and hash) |
| HugeMessageTest.hugeTopMessage | structured | structured | text | - | D3: a message over 8000 characters must still match (length and hash) |
| HugeMessageTest.hugeMultiLineMessage | structured | structured | text | - | D3: a message over 8000 characters must still match (length and hash) |
| HugeTraceTest.wrappedCauses | either | structured | text | - | 1024-frame StackOverflowError; four chained causes (> 1024 frames in all); a hand-made 1500-frame trace (over the listener's cap: partial, text path expected). No path expectation; G-at / G-omit apply |
| HugeTraceTest.stackOverflow | either | structured | text | - | 1024-frame StackOverflowError; four chained causes (> 1024 frames in all); a hand-made 1500-frame trace (over the listener's cap: partial, text path expected). No path expectation; G-at / G-omit apply |
| HugeTraceTest.syntheticOver1024Frames | either | text | text | - | 1024-frame StackOverflowError; four chained causes (> 1024 frames in all); a hand-made 1500-frame trace (over the listener's cap: partial, text path expected). No path expectation; G-at / G-omit apply |
| InitializationErrorTest.initializationError | structured | structured | text | - | class-level failure; two real runs: structured |
| MixedTest.failsNext | either | structured | text | - | a failing test next to a passing one |
| NullMessageTest.nullMessageTop | either | structured | text | - | null message: XML message is the bare class name; checked by X-null |
| NullMessageTest.nullMessageWithCause | either | structured | text | - | null message: XML message is the bare class name; checked by X-null |
| ParameterizedFailTest.checkValue[1] | structured | structured | text | - |  |
| ParameterizedFailTest.checkValue[2] | structured | structured | text | - |  |
| PlainAssertEqualsTest.withoutMessage | structured | structured | text | - |  |
| PlainAssertEqualsTest.multiLineMessage | structured | structured | text | - |  |
| PlainAssertEqualsTest.withMessage | structured | structured | text | - |  |
| SuppressedTest.twoSuppressed | structured | structured | text | - |  |
| SuppressedTest.suppressedAndCause | structured | structured | text | - |  |
| WrapperCauseTest.wrapperWithoutOwnMessage | structured | structured | text | - | DESIGN 5(c) would allow a difference in causes, but real runs showed equal rows: compared strictly |
| WrapperCauseTest.threeLevels | structured | structured | text | - | DESIGN 5(c) would allow a difference in causes, but real runs showed equal rows: compared strictly |
| WrapperCauseTest.fiveLevels | structured | structured | text | - | DESIGN 5(c) would allow a difference in causes, but real runs showed equal rows: compared strictly |

### D: raw message forms (first 8 failures in detail)

~~~text
AfterBothFailTest.bodyFails  [failure]
  xml type    : "java.lang.AssertionError"
  xml message : "java.lang.AssertionError: body failed first"
  json dtype  : "java.lang.AssertionError"
  json dmsg   : "body failed first"
  json top.type    : "java.lang.AssertionError"
  json top.message : "body failed first"
  json failure.ts    : "java.lang.AssertionError: body failed first"
  json failure.xm    : "java.lang.AssertionError: body failed first"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
AfterBothFailTest.bodyFails  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: cleanup failed second"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "cleanup failed second"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "cleanup failed second"
  json failure.ts    : "java.lang.IllegalStateException: cleanup failed second"
  json failure.xm    : "java.lang.IllegalStateException: cleanup failed second"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
ArrayAssertTest.intArraysDiffer  [failure]
  xml type    : "org.junit.internal.ArrayComparisonFailure"
  xml message : "org.junit.internal.ArrayComparisonFailure: arrays first differed at element [2]; expected:<3> but was:<4>"
  json dtype  : "org.junit.internal.ArrayComparisonFailure"
  json dmsg   : "arrays first differed at element [2]; expected:<3> but was:<4>"
  json top.type    : "org.junit.internal.ArrayComparisonFailure"
  json top.message : "arrays first differed at element [2]; expected:<3> but was:<4>"
  json failure.ts    : "arrays first differed at element [2]; expected:<3> but was:<4>"
  json failure.xm    : "org.junit.internal.ArrayComparisonFailure: arrays first differed at element [2]; expected:<3> but was:<4>"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
ArrayAssertTest.lengthsDiffer  [failure]
  xml type    : "org.junit.internal.ArrayComparisonFailure"
  xml message : "org.junit.internal.ArrayComparisonFailure: array lengths differed, expected.length=2 actual.length=1; arrays first differed at element [1]; expected:<b> but was:<end of array>"
  json dtype  : "org.junit.internal.ArrayComparisonFailure"
  json dmsg   : "array lengths differed, expected.length=2 actual.length=1; arrays first differed at element [1]; expected:<b> but was:<end of array>"
  json top.type    : "org.junit.internal.ArrayComparisonFailure"
  json top.message : "array lengths differed, expected.length=2 actual.length=1; arrays first differed at element [1]; expected:<b> but was:<end of array>"
  json failure.ts    : "array lengths differed, expected.length=2 actual.length=1; arrays first differed at element [1]; expected:<b> but was:<end of array>"
  json failure.xm    : "org.junit.internal.ArrayComparisonFailure: array lengths differed, expected.length=2 actual.length=1; arrays first differed at element [1]; expected:<b> but was:<end of array>"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
BeforeClassFailureTest.classMethod  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: fixture setup broke"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "fixture setup broke"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "fixture setup broke"
  json failure.ts    : "java.lang.IllegalStateException: fixture setup broke"
  json failure.xm    : "java.lang.IllegalStateException: fixture setup broke"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
CustomExceptionTest.nestedClassAsTop  [failure]
  xml type    : "example.h12.CustomExceptionTest$LocalProblem"
  xml message : "example.h12.CustomExceptionTest$LocalProblem: nested class thrown"
  json dtype  : "example.h12.CustomExceptionTest$LocalProblem"
  json dmsg   : "nested class thrown"
  json top.type    : "example.h12.CustomExceptionTest$LocalProblem"
  json top.message : "nested class thrown"
  json failure.ts    : "example.h12.CustomExceptionTest$LocalProblem: nested class thrown"
  json failure.xm    : "example.h12.CustomExceptionTest$LocalProblem: nested class thrown"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
CustomExceptionTest.topLevelTestClass  [failure]
  xml type    : "example.h12.FixtureProblem"
  xml message : "example.h12.FixtureProblem: top-level test class thrown"
  json dtype  : "example.h12.FixtureProblem"
  json dmsg   : "top-level test class thrown"
  json top.type    : "example.h12.FixtureProblem"
  json top.message : "top-level test class thrown"
  json failure.ts    : "example.h12.FixtureProblem: top-level test class thrown"
  json failure.xm    : "example.h12.FixtureProblem: top-level test class thrown"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
CustomExceptionTest.nestedClassAsCause  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: outer"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "outer"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "outer"
  json failure.ts    : "java.lang.IllegalStateException: outer"
  json failure.xm    : "java.lang.IllegalStateException: outer"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|
| AfterBothFailTest.bodyFails | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| AfterBothFailTest.bodyFails | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| ArrayAssertTest.intArraysDiffer | failure.xm, failure type+': '+message, top type+': '+message |
| ArrayAssertTest.lengthsDiffer | failure.xm, failure type+': '+message, top type+': '+message |
| BeforeClassFailureTest.classMethod | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| CustomExceptionTest.nestedClassAsTop | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| CustomExceptionTest.topLevelTestClass | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| CustomExceptionTest.nestedClassAsCause | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| CustomToStringTest.nullMessageCustomString | failure.dtype, failure.xm, top.type |
| CustomToStringTest.customFormAsCause | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| CustomToStringTest.multiLineToString | failure.xm, failure type+': '+message, top type+': '+message |
| CustomToStringTest.differentForms | failure.xm, failure type+': '+message, top type+': '+message |
| DeepStackTest.deepCause | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| DeepStackTest.deepInTestCode | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| DeepStackTest.deepInProductionCode | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| EmptyCauseMessageTest.nullMessage | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| EmptyCauseMessageTest.emptyMessage | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| ForgedNestedTest.forgedCrlf | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| ForgedNestedTest.forgedCr | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| ForgedNestedTest.forgedLf | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| HugeMessageTest.hugeCauseMessage | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| HugeMessageTest.hugeTopMessage | NONE of the forms |
| HugeMessageTest.hugeMultiLineMessage | NONE of the forms |
| HugeTraceTest.wrappedCauses | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| HugeTraceTest.stackOverflow | failure.dtype, failure.xm, failure.ts, top.type |
| HugeTraceTest.syntheticOver1024Frames | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| InitializationErrorTest.initializationError | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| MixedTest.failsNext | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| NullMessageTest.nullMessageTop | failure.dtype, failure.xm, failure.ts, top.type |
| NullMessageTest.nullMessageWithCause | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| ParameterizedFailTest.checkValue[1] | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| ParameterizedFailTest.checkValue[2] | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| PlainAssertEqualsTest.withoutMessage | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| PlainAssertEqualsTest.multiLineMessage | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| PlainAssertEqualsTest.withMessage | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| SuppressedTest.twoSuppressed | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| SuppressedTest.suppressedAndCause | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| WrapperCauseTest.wrapperWithoutOwnMessage | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| WrapperCauseTest.threeLevels | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| WrapperCauseTest.fiveLevels | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.AfterBothFailTest.xml | 8531 | 0 | 0 | 0 | 0 | 100 |
| TEST-example.h12.ArrayAssertTest.xml | 10344 | 0 | 0 | 0 | 0 | 125 |
| TEST-example.h12.BeforeClassFailureTest.xml | 3772 | 0 | 0 | 0 | 0 | 44 |
| TEST-example.h12.CustomExceptionTest.xml | 12755 | 0 | 0 | 0 | 0 | 149 |
| TEST-example.h12.CustomToStringTest.xml | 16711 | 0 | 0 | 0 | 0 | 197 |
| TEST-example.h12.DeepStackTest.xml | 68493 | 0 | 0 | 0 | 0 | 1223 |
| TEST-example.h12.EmptyCauseMessageTest.xml | 8555 | 0 | 0 | 0 | 0 | 104 |
| TEST-example.h12.ForgedNestedTest.xml | 13175 | 0 | 0 | 0 | 6 | 159 |
| TEST-example.h12.HugeMessageTest.xml | 68552 | 0 | 0 | 1 | 0 | 150 |
| TEST-example.h12.HugeTraceTest.xml | 317546 | 0 | 0 | 0 | 0 | 4996 |
| TEST-example.h12.InitializationErrorTest.xml | 4010 | 0 | 0 | 1 | 0 | 44 |
| TEST-example.h12.MixedTest.xml | 4639 | 0 | 0 | 0 | 0 | 57 |
| TEST-example.h12.NullMessageTest.xml | 8657 | 0 | 0 | 0 | 0 | 102 |
| TEST-example.h12.ParameterizedFailTest.xml | 9764 | 0 | 0 | 0 | 0 | 121 |
| TEST-example.h12.PassingAndSkippedTest.xml | 4804 | 0 | 0 | 0 | 0 | 59 |
| TEST-example.h12.PlainAssertEqualsTest.xml | 13133 | 0 | 0 | 1 | 0 | 156 |
| TEST-example.h12.SuppressedTest.xml | 9043 | 0 | 0 | 0 | 0 | 113 |
| TEST-example.h12.WrapperCauseTest.xml | 13083 | 0 | 0 | 0 | 0 | 162 |

<details><summary>Rows of every failure, with data and text (full)</summary>

~~~text
== AfterBothFailTest.bodyFails  path with data=structured  text=text
[with data]
  FAIL AfterBothFailTest > bodyFails: java.lang.AssertionError: body failed first
      at: AfterBothFailTest.java:10
      causes: -
      omitted frames: 43
[text path]
  FAIL AfterBothFailTest > bodyFails: java.lang.AssertionError: body failed first
      at: AfterBothFailTest.java:10
      causes: -
      omitted frames: 43
~~~

~~~text
== ArrayAssertTest.intArraysDiffer  path with data=structured  text=text
[with data]
  FAIL ArrayAssertTest > intArraysDiffer: org.junit.internal.ArrayComparisonFailure: arrays first differed at element [2]; expected:<3> but was:<4>
      at: ArrayAssertTest.java:10
      causes: java.lang.AssertionError: expected:<3> but was:<4>
      omitted frames: 53
[text path]
  FAIL ArrayAssertTest > intArraysDiffer: org.junit.internal.ArrayComparisonFailure: arrays first differed at element [2]; expected:<3> but was:<4>
      at: ArrayAssertTest.java:10
      causes: java.lang.AssertionError: expected:<3> but was:<4>
      omitted frames: 53
~~~

~~~text
== ArrayAssertTest.lengthsDiffer  path with data=structured  text=text
[with data]
  FAIL ArrayAssertTest > lengthsDiffer: org.junit.internal.ArrayComparisonFailure: array lengths differed, expected.length=2 actual.length=1; arrays first differed at element [1]; expected:<b> but was:<end of array>
      at: ArrayAssertTest.java:15
      causes: java.lang.AssertionError: expected:<b> but was:<end of array>
      omitted frames: 52
[text path]
  FAIL ArrayAssertTest > lengthsDiffer: org.junit.internal.ArrayComparisonFailure: array lengths differed, expected.length=2 actual.length=1; arrays first differed at element [1]; expected:<b> but was:<end of array>
      at: ArrayAssertTest.java:15
      causes: java.lang.AssertionError: expected:<b> but was:<end of array>
      omitted frames: 52
~~~

~~~text
== BeforeClassFailureTest.classMethod  path with data=structured  text=text
[with data]
  FAIL BeforeClassFailureTest > classMethod: java.lang.IllegalStateException: fixture setup broke
      at: BeforeClassFailureTest.java:10
      causes: -
      omitted frames: 33
[text path]
  FAIL BeforeClassFailureTest > classMethod: java.lang.IllegalStateException: fixture setup broke
      at: BeforeClassFailureTest.java:10
      causes: -
      omitted frames: 33
~~~

~~~text
== CustomExceptionTest.nestedClassAsTop  path with data=structured  text=text
[with data]
  FAIL CustomExceptionTest > nestedClassAsTop: example.h12.CustomExceptionTest$LocalProblem: nested class thrown
      at: CustomExceptionTest.java:14
      causes: -
      omitted frames: 42
[text path]
  FAIL CustomExceptionTest > nestedClassAsTop: example.h12.CustomExceptionTest$LocalProblem: nested class thrown
      at: CustomExceptionTest.java:14
      causes: -
      omitted frames: 42
~~~

~~~text
== CustomExceptionTest.topLevelTestClass  path with data=structured  text=text
[with data]
  FAIL CustomExceptionTest > topLevelTestClass: example.h12.FixtureProblem: top-level test class thrown
      at: CustomExceptionTest.java:24
      causes: -
      omitted frames: 42
[text path]
  FAIL CustomExceptionTest > topLevelTestClass: example.h12.FixtureProblem: top-level test class thrown
      at: CustomExceptionTest.java:24
      causes: -
      omitted frames: 42
~~~

~~~text
== CustomExceptionTest.nestedClassAsCause  path with data=structured  text=text
[with data]
  FAIL CustomExceptionTest > nestedClassAsCause: java.lang.IllegalStateException: outer
      at: CustomExceptionTest.java:19
      causes: example.h12.CustomExceptionTest$LocalProblem: nested class as cause
      omitted frames: 42
[text path]
  FAIL CustomExceptionTest > nestedClassAsCause: java.lang.IllegalStateException: outer
      at: CustomExceptionTest.java:19
      causes: example.h12.CustomExceptionTest$LocalProblem: nested class as cause
      omitted frames: 42
~~~

~~~text
== CustomToStringTest.nullMessageCustomString  path with data=structured  text=text
[with data]
  FAIL CustomToStringTest > nullMessageCustomString: example.h12.CustomToStringTest$NoMessage
      at: CustomToStringTest.java:50
      causes: -
      omitted frames: 42
[text path]
  FAIL CustomToStringTest > nullMessageCustomString: example.h12.CustomToStringTest$NoMessage
      at: CustomToStringTest.java:50
      causes: -
      omitted frames: 42
~~~

~~~text
== CustomToStringTest.customFormAsCause  path with data=structured  text=text
[with data]
  FAIL CustomToStringTest > customFormAsCause: java.lang.RuntimeException: outer
      at: CustomToStringTest.java:60
      causes: example.h12.CustomToStringTest$OddForms: message-form
      omitted frames: 42
[text path]
  FAIL CustomToStringTest > customFormAsCause: java.lang.RuntimeException: outer
      at: CustomToStringTest.java:60
      causes: -
      omitted frames: 42
~~~

~~~text
== CustomToStringTest.multiLineToString  path with data=structured  text=text
[with data]
  FAIL CustomToStringTest > multiLineToString: example.h12.CustomToStringTest$TwoLineString: one line
      at: CustomToStringTest.java:55
      causes: -
      omitted frames: 42
[text path]
  FAIL CustomToStringTest > multiLineToString: example.h12.CustomToStringTest$TwoLineString: one line
      at: CustomToStringTest.java:55
      causes: -
      omitted frames: 42
~~~

~~~text
== CustomToStringTest.differentForms  path with data=structured  text=text
[with data]
  FAIL CustomToStringTest > differentForms: example.h12.CustomToStringTest$OddForms: message-form
      at: CustomToStringTest.java:45
      causes: -
      omitted frames: 42
[text path]
  FAIL CustomToStringTest > differentForms: example.h12.CustomToStringTest$OddForms: message-form
      at: CustomToStringTest.java:45
      causes: -
      omitted frames: 42
~~~

~~~text
== DeepStackTest.deepCause  path with data=structured  text=text
[with data]
  FAIL DeepStackTest > deepCause: java.lang.RuntimeException: wrapper over a deep cause
      at: DeepStackTest.java:27, DeepStackTest.java:25
      causes: java.lang.IllegalStateException: bottom of the production recursion
      omitted frames: 363
[text path]
  FAIL DeepStackTest > deepCause: java.lang.RuntimeException: wrapper over a deep cause
      at: DeepStackTest.java:27, DeepStackTest.java:25
      causes: java.lang.IllegalStateException: bottom of the production recursion
      omitted frames: 363
~~~

~~~text
== DeepStackTest.deepInTestCode  path with data=structured  text=text
[with data]
  FAIL DeepStackTest > deepInTestCode: java.lang.IllegalStateException: bottom of the test recursion
      at: DeepStackTest.java:8, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9 (+342 more)
      causes: -
      omitted frames: 42
[text path]
  FAIL DeepStackTest > deepInTestCode: java.lang.IllegalStateException: bottom of the test recursion
      at: DeepStackTest.java:8, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9, DeepStackTest.java:9 (+342 more)
      causes: -
      omitted frames: 42
~~~

~~~text
== DeepStackTest.deepInProductionCode  path with data=structured  text=text
[with data]
  FAIL DeepStackTest > deepInProductionCode: java.lang.IllegalStateException: bottom of the production recursion
      at: DeepStackTest.java:14
      causes: -
      omitted frames: 443
[text path]
  FAIL DeepStackTest > deepInProductionCode: java.lang.IllegalStateException: bottom of the production recursion
      at: DeepStackTest.java:14
      causes: -
      omitted frames: 443
~~~

~~~text
== EmptyCauseMessageTest.nullMessage  path with data=structured  text=text
[with data]
  FAIL EmptyCauseMessageTest > nullMessage: java.lang.RuntimeException: outer
      at: EmptyCauseMessageTest.java:14
      causes: java.lang.IllegalStateException
      omitted frames: 42
[text path]
  FAIL EmptyCauseMessageTest > nullMessage: java.lang.RuntimeException: outer
      at: EmptyCauseMessageTest.java:14
      causes: java.lang.IllegalStateException
      omitted frames: 42
~~~

~~~text
== EmptyCauseMessageTest.emptyMessage  path with data=structured  text=text
[with data]
  FAIL EmptyCauseMessageTest > emptyMessage: java.lang.RuntimeException: outer
      at: EmptyCauseMessageTest.java:9
      causes: java.lang.IllegalStateException
      omitted frames: 42
[text path]
  FAIL EmptyCauseMessageTest > emptyMessage: java.lang.RuntimeException: outer
      at: EmptyCauseMessageTest.java:9
      causes: -
      omitted frames: 42
~~~

~~~text
== ForgedNestedTest.forgedCrlf  path with data=structured  text=text
[with data]
  FAIL ForgedNestedTest > forgedCrlf: java.lang.AssertionError: outer message
      at: ForgedNestedTest.java:29
      causes: java.lang.IllegalStateException: bad state
      omitted frames: 42
[text path]
  FAIL ForgedNestedTest > forgedCrlf: java.lang.AssertionError: outer message
      at: ForgedNestedTest.java:29, ForgedNestedTest.java:99, ForgedNestedTest.java:98
      causes: java.lang.IllegalStateException: bad state | com.fake.ForgedCause: boom
      omitted frames: 42
~~~

~~~text
== ForgedNestedTest.forgedCr  path with data=structured  text=text
[with data]
  FAIL ForgedNestedTest > forgedCr: java.lang.AssertionError: outer message
      at: ForgedNestedTest.java:24
      causes: java.lang.IllegalStateException: bad state
      omitted frames: 42
[text path]
  FAIL ForgedNestedTest > forgedCr: java.lang.AssertionError: outer message
      at: ForgedNestedTest.java:24, ForgedNestedTest.java:99, ForgedNestedTest.java:98
      causes: java.lang.IllegalStateException: bad state | com.fake.ForgedCause: boom
      omitted frames: 42
~~~

~~~text
== ForgedNestedTest.forgedLf  path with data=structured  text=text
[with data]
  FAIL ForgedNestedTest > forgedLf: java.lang.AssertionError: outer message
      at: ForgedNestedTest.java:19
      causes: java.lang.IllegalStateException: bad state
      omitted frames: 42
[text path]
  FAIL ForgedNestedTest > forgedLf: java.lang.AssertionError: outer message
      at: ForgedNestedTest.java:19, ForgedNestedTest.java:99, ForgedNestedTest.java:98
      causes: java.lang.IllegalStateException: bad state | com.fake.ForgedCause: boom
      omitted frames: 42
~~~

~~~text
== HugeMessageTest.hugeCauseMessage  path with data=structured  text=text
[with data]
  FAIL HugeMessageTest > hugeCauseMessage: java.lang.AssertionError: outer
      at: HugeMessageTest.java:20
      causes: java.lang.IllegalStateException: huge-cause word0 word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12 word13 word14 word15 word16 word17 word18 word19 word20 word21 word22 word23 word24 word25 word26 word27 word28 word29 word30 word31 word32 word33 word34 word35 word36 word37 
      omitted frames: 42
[text path]
  FAIL HugeMessageTest > hugeCauseMessage: java.lang.AssertionError: outer
      at: HugeMessageTest.java:20
      causes: java.lang.IllegalStateException: huge-cause word0 word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12 word13 word14 word15 word16 word17 word18 word19 word20 word21 word22 word23 word24 word25 word26 word27 word28 word29 word30 word31 word32 word33 word34 word35 word36 word37 
      omitted frames: 42
~~~

~~~text
== HugeMessageTest.hugeTopMessage  path with data=structured  text=text
[with data]
  FAIL HugeMessageTest > hugeTopMessage: java.lang.AssertionError: huge-top word0 word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12 word13 word14 word15 word16 word17 word18 word19 word20 word21 word22 word23 word24 word25 word26 word27 word28 word29 word30 word31 word32 word33 word34 word35 word36 word37 word38 word39 word40 word41 word42 word43 word44 word45 word46 word47 word48 word49 word50 word51 word52 word
      at: HugeMessageTest.java:15
      causes: -
      omitted frames: 42
[text path]
  FAIL HugeMessageTest > hugeTopMessage: java.lang.AssertionError: huge-top word0 word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12 word13 word14 word15 word16 word17 word18 word19 word20 word21 word22 word23 word24 word25 word26 word27 word28 word29 word30 word31 word32 word33 word34 word35 word36 word37 word38 word39 word40 word41 word42 word43 word44 word45 word46 word47 word48 word49 word50 word51 word52 word
      at: HugeMessageTest.java:15
      causes: -
      omitted frames: 42
~~~

~~~text
== HugeMessageTest.hugeMultiLineMessage  path with data=structured  text=text
[with data]
  FAIL HugeMessageTest > hugeMultiLineMessage: java.lang.AssertionError: word0 word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12 word13 word14 word15 word16 word17 word18 word19 word20 word21 word22 word23 word24 word25 word26 word27 word28 word29 word30 word31 word32 word33 word34 word35 word36 word37 word38 word39 word40 word41 word42 word43 word44 word45 word46 word47 word48 word49 word50 word51 word52 word53 word54
      at: HugeMessageTest.java:25
      causes: -
      omitted frames: 42
[text path]
  FAIL HugeMessageTest > hugeMultiLineMessage: java.lang.AssertionError: word0 word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12 word13 word14 word15 word16 word17 word18 word19 word20 word21 word22 word23 word24 word25 word26 word27 word28 word29 word30 word31 word32 word33 word34 word35 word36 word37 word38 word39 word40 word41 word42 word43 word44 word45 word46 word47 word48 word49 word50 word51 word52 word53 word54
      at: HugeMessageTest.java:25
      causes: -
      omitted frames: 42
~~~

~~~text
== HugeTraceTest.wrappedCauses  path with data=structured  text=text
[with data]
  FAIL HugeTraceTest > wrappedCauses: java.lang.IllegalStateException: wrapped level 3
      at: HugeTraceTest.java:24, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25 (+2396 more)
      causes: java.lang.IllegalStateException: wrapped level 2 | java.lang.IllegalStateException: wrapped level 1 | java.lang.IllegalStateException: wrapped level 0
      omitted frames: 42
[text path]
  FAIL HugeTraceTest > wrappedCauses: java.lang.IllegalStateException: wrapped level 3
      at: HugeTraceTest.java:24, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25, HugeTraceTest.java:25 (+2396 more)
      causes: java.lang.IllegalStateException: wrapped level 2 | java.lang.IllegalStateException: wrapped level 1 | java.lang.IllegalStateException: wrapped level 0
      omitted frames: 42
~~~

~~~text
== HugeTraceTest.stackOverflow  path with data=structured  text=text
[with data]
  FAIL HugeTraceTest > stackOverflow: java.lang.StackOverflowError
      at: HugeTraceTest.java:13, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14 (+1014 more)
      causes: -
      omitted frames: 0
[text path]
  FAIL HugeTraceTest > stackOverflow: java.lang.StackOverflowError
      at: HugeTraceTest.java:13, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14, HugeTraceTest.java:14 (+1014 more)
      causes: -
      omitted frames: 0
~~~

~~~text
== HugeTraceTest.syntheticOver1024Frames  path with data=text  text=text
[with data]
  FAIL HugeTraceTest > syntheticOver1024Frames: java.lang.IllegalStateException: synthetic long trace
      at: HugeTraceTest.java:100, HugeTraceTest.java:101, HugeTraceTest.java:102, HugeTraceTest.java:103, HugeTraceTest.java:104, HugeTraceTest.java:105, HugeTraceTest.java:106, HugeTraceTest.java:107, HugeTraceTest.java:108, HugeTraceTest.java:109 (+1490 more)
      causes: -
      omitted frames: 0
[text path]
  FAIL HugeTraceTest > syntheticOver1024Frames: java.lang.IllegalStateException: synthetic long trace
      at: HugeTraceTest.java:100, HugeTraceTest.java:101, HugeTraceTest.java:102, HugeTraceTest.java:103, HugeTraceTest.java:104, HugeTraceTest.java:105, HugeTraceTest.java:106, HugeTraceTest.java:107, HugeTraceTest.java:108, HugeTraceTest.java:109 (+1490 more)
      causes: -
      omitted frames: 0
~~~

~~~text
== InitializationErrorTest.initializationError  path with data=structured  text=text
[with data]
  FAIL InitializationErrorTest > initializationError: org.junit.runners.model.InvalidTestClassError: Invalid test class 'example.h12.InitializationErrorTest':   1. Method notPublic() should be public
      at: -
      causes: -
      omitted frames: 33
[text path]
  FAIL InitializationErrorTest > initializationError: org.junit.runners.model.InvalidTestClassError: Invalid test class 'example.h12.InitializationErrorTest':   1. Method notPublic() should be public
      at: -
      causes: -
      omitted frames: 33
~~~

~~~text
== MixedTest.failsNext  path with data=structured  text=text
[with data]
  FAIL MixedTest > failsNext: java.lang.AssertionError: mixed failure expected:<5> but was:<4>
      at: MixedTest.java:16
      causes: -
      omitted frames: 45
[text path]
  FAIL MixedTest > failsNext: java.lang.AssertionError: mixed failure expected:<5> but was:<4>
      at: MixedTest.java:16
      causes: -
      omitted frames: 45
~~~

~~~text
== NullMessageTest.nullMessageTop  path with data=structured  text=text
[with data]
  FAIL NullMessageTest > nullMessageTop: java.lang.IllegalStateException
      at: NullMessageTest.java:9
      causes: -
      omitted frames: 42
[text path]
  FAIL NullMessageTest > nullMessageTop: java.lang.IllegalStateException
      at: NullMessageTest.java:9
      causes: -
      omitted frames: 42
~~~

~~~text
== NullMessageTest.nullMessageWithCause  path with data=structured  text=text
[with data]
  FAIL NullMessageTest > nullMessageWithCause: java.lang.IllegalStateException: java.lang.IllegalArgumentException: inner of a null-message wrapper
      at: NullMessageTest.java:14
      causes: java.lang.IllegalArgumentException: inner of a null-message wrapper
      omitted frames: 42
[text path]
  FAIL NullMessageTest > nullMessageWithCause: java.lang.IllegalStateException: java.lang.IllegalArgumentException: inner of a null-message wrapper
      at: NullMessageTest.java:14
      causes: java.lang.IllegalArgumentException: inner of a null-message wrapper
      omitted frames: 42
~~~

~~~text
== ParameterizedFailTest.checkValue[1]  path with data=structured  text=text
[with data]
  FAIL ParameterizedFailTest > checkValue[1]: java.lang.AssertionError: value 2 rejected
      at: ParameterizedFailTest.java:28
      causes: -
      omitted frames: 52
[text path]
  FAIL ParameterizedFailTest > checkValue[1]: java.lang.AssertionError: value 2 rejected
      at: ParameterizedFailTest.java:28
      causes: -
      omitted frames: 52
~~~

~~~text
== ParameterizedFailTest.checkValue[2]  path with data=structured  text=text
[with data]
  FAIL ParameterizedFailTest > checkValue[2]: java.lang.AssertionError: value 3 rejected
      at: ParameterizedFailTest.java:28
      causes: -
      omitted frames: 52
[text path]
  FAIL ParameterizedFailTest > checkValue[2]: java.lang.AssertionError: value 3 rejected
      at: ParameterizedFailTest.java:28
      causes: -
      omitted frames: 52
~~~

~~~text
== PlainAssertEqualsTest.withoutMessage  path with data=structured  text=text
[with data]
  FAIL PlainAssertEqualsTest > withoutMessage: java.lang.AssertionError: expected:<2> but was:<3>
      at: PlainAssertEqualsTest.java:16
      causes: -
      omitted frames: 46
[text path]
  FAIL PlainAssertEqualsTest > withoutMessage: java.lang.AssertionError: expected:<2> but was:<3>
      at: PlainAssertEqualsTest.java:16
      causes: -
      omitted frames: 46
~~~

~~~text
== PlainAssertEqualsTest.multiLineMessage  path with data=structured  text=text
[with data]
  FAIL PlainAssertEqualsTest > multiLineMessage: java.lang.AssertionError: first line of the message second line of the message
      at: PlainAssertEqualsTest.java:21
      causes: -
      omitted frames: 43
[text path]
  FAIL PlainAssertEqualsTest > multiLineMessage: java.lang.AssertionError: first line of the message second line of the message
      at: PlainAssertEqualsTest.java:21
      causes: -
      omitted frames: 43
~~~

~~~text
== PlainAssertEqualsTest.withMessage  path with data=structured  text=text
[with data]
  FAIL PlainAssertEqualsTest > withMessage: java.lang.AssertionError: sum mismatch expected:<5> but was:<4>
      at: PlainAssertEqualsTest.java:11
      causes: -
      omitted frames: 45
[text path]
  FAIL PlainAssertEqualsTest > withMessage: java.lang.AssertionError: sum mismatch expected:<5> but was:<4>
      at: PlainAssertEqualsTest.java:11
      causes: -
      omitted frames: 45
~~~

~~~text
== SuppressedTest.twoSuppressed  path with data=structured  text=text
[with data]
  FAIL SuppressedTest > twoSuppressed: java.lang.RuntimeException: top with suppressed
      at: SuppressedTest.java:8, SuppressedTest.java:9, SuppressedTest.java:10
      causes: -
      omitted frames: 42
[text path]
  FAIL SuppressedTest > twoSuppressed: java.lang.RuntimeException: top with suppressed
      at: SuppressedTest.java:8, SuppressedTest.java:9, SuppressedTest.java:10
      causes: -
      omitted frames: 42
~~~

~~~text
== SuppressedTest.suppressedAndCause  path with data=structured  text=text
[with data]
  FAIL SuppressedTest > suppressedAndCause: java.lang.RuntimeException: outer
      at: SuppressedTest.java:16, SuppressedTest.java:17
      causes: java.lang.IllegalStateException: real cause
      omitted frames: 42
[text path]
  FAIL SuppressedTest > suppressedAndCause: java.lang.RuntimeException: outer
      at: SuppressedTest.java:16, SuppressedTest.java:17
      causes: java.lang.IllegalStateException: real cause
      omitted frames: 42
~~~

~~~text
== WrapperCauseTest.wrapperWithoutOwnMessage  path with data=structured  text=text
[with data]
  FAIL WrapperCauseTest > wrapperWithoutOwnMessage: java.lang.RuntimeException: java.lang.IllegalStateException: inner problem
      at: WrapperCauseTest.java:9
      causes: java.lang.IllegalStateException: inner problem
      omitted frames: 42
[text path]
  FAIL WrapperCauseTest > wrapperWithoutOwnMessage: java.lang.RuntimeException: java.lang.IllegalStateException: inner problem
      at: WrapperCauseTest.java:9
      causes: java.lang.IllegalStateException: inner problem
      omitted frames: 42
~~~

~~~text
== WrapperCauseTest.threeLevels  path with data=structured  text=text
[with data]
  FAIL WrapperCauseTest > threeLevels: java.lang.RuntimeException: outer
      at: WrapperCauseTest.java:14
      causes: java.lang.IllegalArgumentException: middle | java.lang.IllegalStateException: root
      omitted frames: 42
[text path]
  FAIL WrapperCauseTest > threeLevels: java.lang.RuntimeException: outer
      at: WrapperCauseTest.java:14
      causes: java.lang.IllegalArgumentException: middle | java.lang.IllegalStateException: root
      omitted frames: 42
~~~

~~~text
== WrapperCauseTest.fiveLevels  path with data=structured  text=text
[with data]
  FAIL WrapperCauseTest > fiveLevels: java.lang.RuntimeException: level 1
      at: WrapperCauseTest.java:20, WrapperCauseTest.java:19
      causes: java.lang.RuntimeException: level 2 | java.lang.RuntimeException: level 3 | java.lang.RuntimeException: level 4
      omitted frames: 42
[text path]
  FAIL WrapperCauseTest > fiveLevels: java.lang.RuntimeException: level 1
      at: WrapperCauseTest.java:20, WrapperCauseTest.java:19
      causes: java.lang.RuntimeException: level 2 | java.lang.RuntimeException: level 3 | java.lang.RuntimeException: level 4
      omitted frames: 42
~~~

</details>

## Task `testBrokenMessage`

JSON file: present. XML failed testcases: 1. Renderer: run=1 failed=1 skipped=0.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|
| BrokenMessageTest.getMessageThrows | text | text | text | - | risky task testBrokenMessage; text path, "record is partial" |

### D: raw message forms (first 1 failures in detail)

~~~text
BrokenMessageTest.getMessageThrows  [failure]
  xml type    : "example.h12.risky.BrokenMessageTest$BrokenMessage"
  xml message : "example.h12.risky.BrokenMessageTest$BrokenMessage: Could not determine failure message for exception of type example.h12.risky.BrokenMessageTest$BrokenMessage: java.lang.IllegalStateException: getMessage exploded"
  json dtype  : "example.h12.risky.BrokenMessageTest$BrokenMessage"
  json dmsg   : "Could not determine failure message for exception of type example.h12.risky.BrokenMessageTest$BrokenMessage: java.lang.IllegalStateException: getMessage exploded"
  json top.type    : "example.h12.risky.BrokenMessageTest$BrokenMessage"
  json top.message : null
  json failure.xm    : "example.h12.risky.BrokenMessageTest$BrokenMessage: Could not determine failure message for exception of type example.h12.risky.BrokenMessageTest$BrokenMessage: java.lang.IllegalStateException: getMessage exploded"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', "failure type+': '+message"]
~~~

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|
| BrokenMessageTest.getMessageThrows | failure.xm, failure type+': '+message |

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.risky.BrokenMessageTest.xml | 6374 | 0 | 0 | 0 | 0 | 71 |

<details><summary>Rows of every failure, with data and text (full)</summary>

~~~text
== BrokenMessageTest.getMessageThrows  path with data=text  text=text
[with data]
  FAIL BrokenMessageTest > getMessageThrows: example.h12.risky.BrokenMessageTest$BrokenMessage: Could not determine failure message for exception of type example.h12.risky.BrokenMessageTest$BrokenMessage: java.lang.IllegalStateException: getMessage exploded
      at: BrokenMessageTest.java:9
      causes: java.lang.IllegalStateException: getMessage exploded
      omitted frames: 58
[text path]
  FAIL BrokenMessageTest > getMessageThrows: example.h12.risky.BrokenMessageTest$BrokenMessage: Could not determine failure message for exception of type example.h12.risky.BrokenMessageTest$BrokenMessage: java.lang.IllegalStateException: getMessage exploded
      at: BrokenMessageTest.java:9
      causes: java.lang.IllegalStateException: getMessage exploded
      omitted frames: 58
~~~

</details>

## Task `testBrokenToString`

JSON file: present. XML failed testcases: 1. Renderer: run=1 failed=1 skipped=0.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|
| BrokenToStringTest.toStringThrows | either | structured | text | at,causes,omitted | risky task testBrokenToString; no expectation |

### D: raw message forms (first 1 failures in detail)

~~~text
BrokenToStringTest.toStringThrows  [failure]
  xml type    : "example.h12.risky.BrokenToStringTest$BrokenToString"
  xml message : "example.h12.risky.BrokenToStringTest$BrokenToString: message of the broken-toString exception"
  json dtype  : "example.h12.risky.BrokenToStringTest$BrokenToString"
  json dmsg   : "message of the broken-toString exception"
  json top.type    : "example.h12.risky.BrokenToStringTest$BrokenToString"
  json top.message : "message of the broken-toString exception"
  json failure.xm    : "example.h12.risky.BrokenToStringTest$BrokenToString: message of the broken-toString exception"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', "failure type+': '+message", "top type+': '+message"]
~~~

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|
| BrokenToStringTest.toStringThrows | failure.xm, failure type+': '+message, top type+': '+message |

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.risky.BrokenToStringTest.xml | 6120 | 0 | 0 | 0 | 0 | 69 |

<details><summary>Rows of every failure, with data and text (full)</summary>

~~~text
== BrokenToStringTest.toStringThrows  path with data=structured  text=text
[with data]
  FAIL BrokenToStringTest > toStringThrows: example.h12.risky.BrokenToStringTest$BrokenToString: message of the broken-toString exception
      at: BrokenToStringTest.java:19
      causes: -
      omitted frames: 42
[text path]
  FAIL BrokenToStringTest > toStringThrows: example.h12.risky.BrokenToStringTest$BrokenToString: message of the broken-toString exception
      at: BrokenToStringTest.java:13
      causes: java.lang.IllegalStateException: toString exploded
      omitted frames: 56
~~~

</details>

## Task `testBudget`

JSON file: present. XML failed testcases: 5. Renderer: run=5 failed=5 skipped=0.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|
| BudgetTest.budget1 | either | structured | text | - | 5 failures x 20 causes: together over the per-task budget; the later ones must be partial (text). Checked by BG |
| BudgetTest.budget2 | either | structured | text | - | 5 failures x 20 causes: together over the per-task budget; the later ones must be partial (text). Checked by BG |
| BudgetTest.budget3 | either | structured | text | - | 5 failures x 20 causes: together over the per-task budget; the later ones must be partial (text). Checked by BG |
| BudgetTest.budget4 | either | text | text | - | 5 failures x 20 causes: together over the per-task budget; the later ones must be partial (text). Checked by BG |
| BudgetTest.budget5 | either | text | text | - | 5 failures x 20 causes: together over the per-task budget; the later ones must be partial (text). Checked by BG |

### D: raw message forms (first 5 failures in detail)

~~~text
BudgetTest.budget1  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: budget1 level 19"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "budget1 level 19"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "budget1 level 19"
  json failure.ts    : "java.lang.IllegalStateException: budget1 level 19"
  json failure.xm    : "java.lang.IllegalStateException: budget1 level 19"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
BudgetTest.budget2  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: budget2 level 19"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "budget2 level 19"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "budget2 level 19"
  json failure.ts    : "java.lang.IllegalStateException: budget2 level 19"
  json failure.xm    : "java.lang.IllegalStateException: budget2 level 19"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
BudgetTest.budget3  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: budget3 level 19"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "budget3 level 19"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "budget3 level 19"
  json failure.ts    : "java.lang.IllegalStateException: budget3 level 19"
  json failure.xm    : "java.lang.IllegalStateException: budget3 level 19"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
BudgetTest.budget4  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: budget4 level 19"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "budget4 level 19"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "budget4 level 19"
  json failure.ts    : "java.lang.IllegalStateException: budget4 level 19"
  json failure.xm    : "java.lang.IllegalStateException: budget4 level 19"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
BudgetTest.budget5  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: budget5 level 19"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "budget5 level 19"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "budget5 level 19"
  json failure.ts    : "java.lang.IllegalStateException: budget5 level 19"
  json failure.xm    : "java.lang.IllegalStateException: budget5 level 19"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|
| BudgetTest.budget1 | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| BudgetTest.budget2 | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| BudgetTest.budget3 | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| BudgetTest.budget4 | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| BudgetTest.budget5 | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.budget.BudgetTest.xml | 4713386 | 0 | 0 | 0 | 0 | 90541 |

<details><summary>Rows of every failure, with data and text (full)</summary>

~~~text
== BudgetTest.budget1  path with data=structured  text=text
[with data]
  FAIL BudgetTest > budget1: java.lang.IllegalStateException: budget1 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget1 level 18 | java.lang.IllegalStateException: budget1 level 17 | java.lang.IllegalStateException: budget1 level 16
      omitted frames: 42
[text path]
  FAIL BudgetTest > budget1: java.lang.IllegalStateException: budget1 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget1 level 18 | java.lang.IllegalStateException: budget1 level 17 | java.lang.IllegalStateException: budget1 level 16
      omitted frames: 42
~~~

~~~text
== BudgetTest.budget2  path with data=structured  text=text
[with data]
  FAIL BudgetTest > budget2: java.lang.IllegalStateException: budget2 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget2 level 18 | java.lang.IllegalStateException: budget2 level 17 | java.lang.IllegalStateException: budget2 level 16
      omitted frames: 42
[text path]
  FAIL BudgetTest > budget2: java.lang.IllegalStateException: budget2 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget2 level 18 | java.lang.IllegalStateException: budget2 level 17 | java.lang.IllegalStateException: budget2 level 16
      omitted frames: 42
~~~

~~~text
== BudgetTest.budget3  path with data=structured  text=text
[with data]
  FAIL BudgetTest > budget3: java.lang.IllegalStateException: budget3 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget3 level 18 | java.lang.IllegalStateException: budget3 level 17 | java.lang.IllegalStateException: budget3 level 16
      omitted frames: 42
[text path]
  FAIL BudgetTest > budget3: java.lang.IllegalStateException: budget3 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget3 level 18 | java.lang.IllegalStateException: budget3 level 17 | java.lang.IllegalStateException: budget3 level 16
      omitted frames: 42
~~~

~~~text
== BudgetTest.budget4  path with data=text  text=text
[with data]
  FAIL BudgetTest > budget4: java.lang.IllegalStateException: budget4 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget4 level 18 | java.lang.IllegalStateException: budget4 level 17 | java.lang.IllegalStateException: budget4 level 16
      omitted frames: 42
[text path]
  FAIL BudgetTest > budget4: java.lang.IllegalStateException: budget4 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget4 level 18 | java.lang.IllegalStateException: budget4 level 17 | java.lang.IllegalStateException: budget4 level 16
      omitted frames: 42
~~~

~~~text
== BudgetTest.budget5  path with data=text  text=text
[with data]
  FAIL BudgetTest > budget5: java.lang.IllegalStateException: budget5 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget5 level 18 | java.lang.IllegalStateException: budget5 level 17 | java.lang.IllegalStateException: budget5 level 16
      omitted frames: 42
[text path]
  FAIL BudgetTest > budget5: java.lang.IllegalStateException: budget5 level 19
      at: Chains.java:19, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20, Chains.java:20 (+18013 more)
      causes: java.lang.IllegalStateException: budget5 level 18 | java.lang.IllegalStateException: budget5 level 17 | java.lang.IllegalStateException: budget5 level 16
      omitted frames: 42
~~~

</details>

## Task `testChains`

JSON file: present. XML failed testcases: 2. Renderer: run=2 failed=2 skipped=0.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|
| ChainTest.chain3 | either | structured | text | - | 25 causes x ~930 frames: over the per-failure budget, expected partial (text); 3 causes: structured. Checked by BG from the XML and the listener constants |
| ChainTest.chain25 | either | text | text | - | 25 causes x ~930 frames: over the per-failure budget, expected partial (text); 3 causes: structured. Checked by BG from the XML and the listener constants |

### D: raw message forms (first 2 failures in detail)

~~~text
ChainTest.chain3  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: chain3 level 2"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "chain3 level 2"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "chain3 level 2"
  json failure.ts    : "java.lang.IllegalStateException: chain3 level 2"
  json failure.xm    : "java.lang.IllegalStateException: chain3 level 2"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

~~~text
ChainTest.chain25  [failure]
  xml type    : "java.lang.IllegalStateException"
  xml message : "java.lang.IllegalStateException: chain25 level 24"
  json dtype  : "java.lang.IllegalStateException"
  json dmsg   : "chain25 level 24"
  json top.type    : "java.lang.IllegalStateException"
  json top.message : "chain25 level 24"
  json failure.ts    : "java.lang.IllegalStateException: chain25 level 24"
  json failure.xm    : "java.lang.IllegalStateException: chain25 level 24"
  json keys of the failure object: ['dmsg', 'dmsg_len', 'dmsg_sha', 'dtype', 'top', 'ts', 'ts_len', 'ts_sha', 'xm', 'xm_len', 'xm_sha']
  json keys of its top node      : ['cause', 'frames', 'frames_total', 'in_common', 'message', 'message_len', 'message_sha', 'partial', 'suppressed', 'suppressed_total', 'type']
  xml message equals: ['failure.xm', 'failure.ts', "failure type+': '+message", "top type+': '+message"]
~~~

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|
| ChainTest.chain3 | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |
| ChainTest.chain25 | failure.xm, failure.ts, failure type+': '+message, top type+': '+message |

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.budget.ChainTest.xml | 1322427 | 0 | 0 | 0 | 0 | 25384 |

<details><summary>Rows of every failure, with data and text (full)</summary>

~~~text
== ChainTest.chain3  path with data=structured  text=text
[with data]
  FAIL ChainTest > chain3: java.lang.IllegalStateException: chain3 level 2
      at: Chains.java:14, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15 (+2696 more)
      causes: java.lang.IllegalStateException: chain3 level 1 | java.lang.IllegalStateException: chain3 level 0
      omitted frames: 42
[text path]
  FAIL ChainTest > chain3: java.lang.IllegalStateException: chain3 level 2
      at: Chains.java:14, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15 (+2696 more)
      causes: java.lang.IllegalStateException: chain3 level 1 | java.lang.IllegalStateException: chain3 level 0
      omitted frames: 42
~~~

~~~text
== ChainTest.chain25  path with data=text  text=text
[with data]
  FAIL ChainTest > chain25: java.lang.IllegalStateException: chain25 level 24
      at: Chains.java:14, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15 (+22518 more)
      causes: java.lang.IllegalStateException: chain25 level 23 | java.lang.IllegalStateException: chain25 level 22 | java.lang.IllegalStateException: chain25 level 21
      omitted frames: 42
[text path]
  FAIL ChainTest > chain25: java.lang.IllegalStateException: chain25 level 24
      at: Chains.java:14, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15, Chains.java:15 (+22518 more)
      causes: java.lang.IllegalStateException: chain25 level 23 | java.lang.IllegalStateException: chain25 level 22 | java.lang.IllegalStateException: chain25 level 21
      omitted frames: 42
~~~

</details>

## Task `testCycle`

JSON file: present. XML failed testcases: 0. Renderer: run=1 failed=0 skipped=1.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|

### D: raw message forms (first 0 failures in detail)

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.risky.CauseCycleTest.xml | 463 | 0 | 0 | 0 | 0 | 9 |

<details><summary>Rows of every failure, with data and text (full)</summary>

</details>

## Task `testExit`

JSON file: present. XML failed testcases: 0. Renderer: run=1 failed=0 skipped=1.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|

### D: raw message forms (first 0 failures in detail)

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.risky.ExitKillTest.xml | 440 | 0 | 0 | 0 | 0 | 9 |

<details><summary>Rows of every failure, with data and text (full)</summary>

</details>

## Task `testHalt`

JSON file: present. XML failed testcases: 0. Renderer: run=1 failed=0 skipped=1.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|

### D: raw message forms (first 0 failures in detail)

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.risky.HaltKillTest.xml | 441 | 0 | 0 | 0 | 0 | 9 |

<details><summary>Rows of every failure, with data and text (full)</summary>

</details>

## Task `testPass`

JSON file: present. XML failed testcases: 0. Renderer: run=1 failed=0 skipped=0.

| class.test | expected path | path with data | text path | rows that differ | note |
|---|---|---|---|---|---|

### D: raw message forms (first 0 failures in detail)

### D: which JSON field the XML message equals, all failures

| class.test | XML message equals (line ends normalised) |
|---|---|

### Line ends in the raw XML bytes

| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |
|---|---|---|---|---|---|---|
| TEST-example.h12.budget.PassOnlyTest.xml | 405 | 0 | 0 | 0 | 0 | 7 |

<details><summary>Rows of every failure, with data and text (full)</summary>

</details>

## All checks

| id | scope | status | detail |
|---|---|---|---|
| B0 | project | PASS | the forged tokens occur in ForgedNestedTest.java |
| F | test | PASS | no_records_for_failed_task is ABSENT (39 records): expected ABSENT for a task that finished, whether it passed or its failures all produced records |
| M-mode | test | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | test | PASS | no .ck-failures-*.tmp left in the folder |
| X-null | test | PASS | NullMessageTest.nullMessageTop: dmsg=null xm="java.lang.IllegalStateException" xml message="java.lang.IllegalStateException" (xm must equal the bare type "java.lang.IllegalStateException", no ': null') |
| X | test | PASS | xm checked for 40 failures of this task, 0 problem(s) |
| S | test | PASS | with the JSON removed every path is "text" (39) |
| A | test | PASS | AfterBothFailTest.bodyFails: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | AfterBothFailTest.bodyFails: rows equal |
| A | test | PASS | ArrayAssertTest.intArraysDiffer: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | ArrayAssertTest.intArraysDiffer: rows equal |
| A | test | PASS | ArrayAssertTest.lengthsDiffer: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | ArrayAssertTest.lengthsDiffer: rows equal |
| A | test | PASS | BeforeClassFailureTest.classMethod: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | BeforeClassFailureTest.classMethod: rows equal |
| A | test | PASS | CustomExceptionTest.nestedClassAsTop: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | CustomExceptionTest.nestedClassAsTop: rows equal |
| A | test | PASS | CustomExceptionTest.topLevelTestClass: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | CustomExceptionTest.topLevelTestClass: rows equal |
| A | test | PASS | CustomExceptionTest.nestedClassAsCause: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | CustomExceptionTest.nestedClassAsCause: rows equal |
| A | test | INFO | CustomToStringTest.nullMessageCustomString: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | test | PASS | CustomToStringTest.nullMessageCustomString: rows equal |
| A | test | PASS | CustomToStringTest.customFormAsCause: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | INFO | CustomToStringTest.customFormAsCause: ACCEPTED difference in causes (difference (d): a cause whose toString() is custom: with data the row is 'type: message', the text path shows '-' (old regex needs 'pkg.Type: msg')); causes: with data "example.h12.CustomToStringTest$OddForms: message-form" / text "-" |
| A | test | PASS | CustomToStringTest.multiLineToString: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | CustomToStringTest.multiLineToString: rows equal |
| A | test | PASS | CustomToStringTest.differentForms: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | CustomToStringTest.differentForms: rows equal |
| A | test | PASS | DeepStackTest.deepCause: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | DeepStackTest.deepCause: rows equal |
| A | test | PASS | DeepStackTest.deepInTestCode: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | DeepStackTest.deepInTestCode: rows equal |
| A | test | PASS | DeepStackTest.deepInProductionCode: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | DeepStackTest.deepInProductionCode: rows equal |
| A | test | PASS | EmptyCauseMessageTest.nullMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | EmptyCauseMessageTest.nullMessage: rows equal |
| A | test | PASS | EmptyCauseMessageTest.emptyMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | INFO | EmptyCauseMessageTest.emptyMessage: ACCEPTED difference in causes (DESIGN section 5(a): a cause with an empty message shows as its type with data, not at all on the text path); causes: with data "java.lang.IllegalStateException" / text "-" |
| A | test | PASS | ForgedNestedTest.forgedCrlf: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| B1 | test | PASS | ForgedNestedTest.forgedCrlf: with data fake cause shown=False fake frame shown=False |
| B2 | test | PASS | ForgedNestedTest.forgedCrlf: text path shows fake cause=True fake frame=True |
| B3 | test | PASS | ForgedNestedTest.forgedCrlf: with data the real cause row shows IllegalStateException |
| A | test | PASS | ForgedNestedTest.forgedCr: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| B1 | test | PASS | ForgedNestedTest.forgedCr: with data fake cause shown=False fake frame shown=False |
| B2 | test | PASS | ForgedNestedTest.forgedCr: text path shows fake cause=True fake frame=True |
| B3 | test | PASS | ForgedNestedTest.forgedCr: with data the real cause row shows IllegalStateException |
| A | test | PASS | ForgedNestedTest.forgedLf: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| B1 | test | PASS | ForgedNestedTest.forgedLf: with data fake cause shown=False fake frame shown=False |
| B2 | test | PASS | ForgedNestedTest.forgedLf: text path shows fake cause=True fake frame=True |
| B3 | test | PASS | ForgedNestedTest.forgedLf: with data the real cause row shows IllegalStateException |
| A | test | PASS | HugeMessageTest.hugeCauseMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | HugeMessageTest.hugeCauseMessage: rows equal |
| A | test | PASS | HugeMessageTest.hugeTopMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | HugeMessageTest.hugeTopMessage: rows equal |
| A | test | PASS | HugeMessageTest.hugeMultiLineMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | HugeMessageTest.hugeMultiLineMessage: rows equal |
| A | test | INFO | HugeTraceTest.wrappedCauses: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | test | PASS | HugeTraceTest.wrappedCauses: rows equal |
| A | test | INFO | HugeTraceTest.stackOverflow: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | test | PASS | HugeTraceTest.stackOverflow: rows equal |
| A | test | INFO | HugeTraceTest.syntheticOver1024Frames: no path expectation (table says either); path taken: text (record is partial (cut node or failed getter)) |
| C | test | PASS | HugeTraceTest.syntheticOver1024Frames: rows equal |
| A | test | PASS | InitializationErrorTest.initializationError: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | InitializationErrorTest.initializationError: rows equal |
| A | test | INFO | MixedTest.failsNext: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | test | PASS | MixedTest.failsNext: rows equal |
| A | test | INFO | NullMessageTest.nullMessageTop: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | test | PASS | NullMessageTest.nullMessageTop: rows equal |
| A | test | INFO | NullMessageTest.nullMessageWithCause: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | test | PASS | NullMessageTest.nullMessageWithCause: rows equal |
| A | test | PASS | ParameterizedFailTest.checkValue[1]: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | ParameterizedFailTest.checkValue[1]: rows equal |
| A | test | PASS | ParameterizedFailTest.checkValue[2]: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | ParameterizedFailTest.checkValue[2]: rows equal |
| A | test | PASS | PlainAssertEqualsTest.withoutMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | PlainAssertEqualsTest.withoutMessage: rows equal |
| A | test | PASS | PlainAssertEqualsTest.multiLineMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | PlainAssertEqualsTest.multiLineMessage: rows equal |
| A | test | PASS | PlainAssertEqualsTest.withMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | PlainAssertEqualsTest.withMessage: rows equal |
| A | test | PASS | SuppressedTest.twoSuppressed: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | SuppressedTest.twoSuppressed: rows equal |
| A | test | PASS | SuppressedTest.suppressedAndCause: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | SuppressedTest.suppressedAndCause: rows equal |
| A | test | PASS | WrapperCauseTest.wrapperWithoutOwnMessage: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | WrapperCauseTest.wrapperWithoutOwnMessage: rows equal |
| A | test | PASS | WrapperCauseTest.threeLevels: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | WrapperCauseTest.threeLevels: rows equal |
| A | test | PASS | WrapperCauseTest.fiveLevels: structured as before (observed structured in two real runs); path taken: structured (matched on type: detail message) |
| C | test | PASS | WrapperCauseTest.fiveLevels: rows equal |
| A-min | test | PASS | 38 of 39 failures took the structured path with the JSON present (minimum 28) |
| G-at | test | PASS | AfterBothFailTest.bodyFails [with data]: ok (visible 1, total 44) |
| G-omit | test | PASS | AfterBothFailTest.bodyFails [with data]: ok (visible 1, total 44) |
| G-at | test | PASS | AfterBothFailTest.bodyFails [text]: ok (visible 1, total 44) |
| G-omit | test | PASS | AfterBothFailTest.bodyFails [text]: ok (visible 1, total 44) |
| G-at | test | PASS | ArrayAssertTest.intArraysDiffer [with data]: ok (visible 1, total 54) |
| G-omit | test | PASS | ArrayAssertTest.intArraysDiffer [with data]: ok (visible 1, total 54) |
| G-at | test | PASS | ArrayAssertTest.intArraysDiffer [text]: ok (visible 1, total 54) |
| G-omit | test | PASS | ArrayAssertTest.intArraysDiffer [text]: ok (visible 1, total 54) |
| G-at | test | PASS | ArrayAssertTest.lengthsDiffer [with data]: ok (visible 1, total 53) |
| G-omit | test | PASS | ArrayAssertTest.lengthsDiffer [with data]: ok (visible 1, total 53) |
| G-at | test | PASS | ArrayAssertTest.lengthsDiffer [text]: ok (visible 1, total 53) |
| G-omit | test | PASS | ArrayAssertTest.lengthsDiffer [text]: ok (visible 1, total 53) |
| G-at | test | PASS | BeforeClassFailureTest.classMethod [with data]: ok (visible 1, total 34) |
| G-omit | test | PASS | BeforeClassFailureTest.classMethod [with data]: ok (visible 1, total 34) |
| G-at | test | PASS | BeforeClassFailureTest.classMethod [text]: ok (visible 1, total 34) |
| G-omit | test | PASS | BeforeClassFailureTest.classMethod [text]: ok (visible 1, total 34) |
| G-at | test | PASS | CustomExceptionTest.nestedClassAsTop [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomExceptionTest.nestedClassAsTop [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomExceptionTest.nestedClassAsTop [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomExceptionTest.nestedClassAsTop [text]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomExceptionTest.topLevelTestClass [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomExceptionTest.topLevelTestClass [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomExceptionTest.topLevelTestClass [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomExceptionTest.topLevelTestClass [text]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomExceptionTest.nestedClassAsCause [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomExceptionTest.nestedClassAsCause [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomExceptionTest.nestedClassAsCause [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomExceptionTest.nestedClassAsCause [text]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.nullMessageCustomString [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.nullMessageCustomString [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.nullMessageCustomString [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.nullMessageCustomString [text]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.customFormAsCause [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.customFormAsCause [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.customFormAsCause [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.customFormAsCause [text]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.multiLineToString [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.multiLineToString [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.multiLineToString [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.multiLineToString [text]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.differentForms [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.differentForms [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | CustomToStringTest.differentForms [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | CustomToStringTest.differentForms [text]: ok (visible 1, total 43) |
| G-at | test | PASS | DeepStackTest.deepCause [with data]: ok (visible 2, total 365) |
| G-omit | test | PASS | DeepStackTest.deepCause [with data]: ok (visible 2, total 365) |
| G-at | test | PASS | DeepStackTest.deepCause [text]: ok (visible 2, total 365) |
| G-omit | test | PASS | DeepStackTest.deepCause [text]: ok (visible 2, total 365) |
| G-at | test | PASS | DeepStackTest.deepInTestCode [with data]: ok (visible 352, total 394) |
| G-omit | test | PASS | DeepStackTest.deepInTestCode [with data]: ok (visible 352, total 394) |
| G-at | test | PASS | DeepStackTest.deepInTestCode [text]: ok (visible 352, total 394) |
| G-omit | test | PASS | DeepStackTest.deepInTestCode [text]: ok (visible 352, total 394) |
| G-at | test | PASS | DeepStackTest.deepInProductionCode [with data]: ok (visible 1, total 444) |
| G-omit | test | PASS | DeepStackTest.deepInProductionCode [with data]: ok (visible 1, total 444) |
| G-at | test | PASS | DeepStackTest.deepInProductionCode [text]: ok (visible 1, total 444) |
| G-omit | test | PASS | DeepStackTest.deepInProductionCode [text]: ok (visible 1, total 444) |
| G-at | test | PASS | EmptyCauseMessageTest.nullMessage [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | EmptyCauseMessageTest.nullMessage [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | EmptyCauseMessageTest.nullMessage [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | EmptyCauseMessageTest.nullMessage [text]: ok (visible 1, total 43) |
| G-at | test | PASS | EmptyCauseMessageTest.emptyMessage [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | EmptyCauseMessageTest.emptyMessage [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | EmptyCauseMessageTest.emptyMessage [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | EmptyCauseMessageTest.emptyMessage [text]: ok (visible 1, total 43) |
| G-at | test | PASS | HugeMessageTest.hugeCauseMessage [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | HugeMessageTest.hugeCauseMessage [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | HugeMessageTest.hugeCauseMessage [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | HugeMessageTest.hugeCauseMessage [text]: ok (visible 1, total 43) |
| G-at | test | PASS | HugeMessageTest.hugeTopMessage [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | HugeMessageTest.hugeTopMessage [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | HugeMessageTest.hugeTopMessage [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | HugeMessageTest.hugeTopMessage [text]: ok (visible 1, total 43) |
| G-at | test | PASS | HugeMessageTest.hugeMultiLineMessage [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | HugeMessageTest.hugeMultiLineMessage [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | HugeMessageTest.hugeMultiLineMessage [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | HugeMessageTest.hugeMultiLineMessage [text]: ok (visible 1, total 43) |
| G-at | test | PASS | HugeTraceTest.wrappedCauses [with data]: ok (visible 2406, total 2448) |
| G-omit | test | PASS | HugeTraceTest.wrappedCauses [with data]: ok (visible 2406, total 2448) |
| G-at | test | PASS | HugeTraceTest.wrappedCauses [text]: ok (visible 2406, total 2448) |
| G-omit | test | PASS | HugeTraceTest.wrappedCauses [text]: ok (visible 2406, total 2448) |
| G-at | test | PASS | HugeTraceTest.stackOverflow [with data]: ok (visible 1024, total 1024) |
| G-omit | test | PASS | HugeTraceTest.stackOverflow [with data]: ok (visible 1024, total 1024) |
| G-at | test | PASS | HugeTraceTest.stackOverflow [text]: ok (visible 1024, total 1024) |
| G-omit | test | PASS | HugeTraceTest.stackOverflow [text]: ok (visible 1024, total 1024) |
| G-at | test | PASS | HugeTraceTest.syntheticOver1024Frames [with data]: ok (visible 1500, total 1500) |
| G-omit | test | PASS | HugeTraceTest.syntheticOver1024Frames [with data]: ok (visible 1500, total 1500) |
| G-at | test | PASS | HugeTraceTest.syntheticOver1024Frames [text]: ok (visible 1500, total 1500) |
| G-omit | test | PASS | HugeTraceTest.syntheticOver1024Frames [text]: ok (visible 1500, total 1500) |
| G-at | test | PASS | InitializationErrorTest.initializationError [with data]: ok (visible 0, total 33) |
| G-omit | test | PASS | InitializationErrorTest.initializationError [with data]: ok (visible 0, total 33) |
| G-at | test | PASS | InitializationErrorTest.initializationError [text]: ok (visible 0, total 33) |
| G-omit | test | PASS | InitializationErrorTest.initializationError [text]: ok (visible 0, total 33) |
| G-at | test | PASS | MixedTest.failsNext [with data]: ok (visible 1, total 46) |
| G-omit | test | PASS | MixedTest.failsNext [with data]: ok (visible 1, total 46) |
| G-at | test | PASS | MixedTest.failsNext [text]: ok (visible 1, total 46) |
| G-omit | test | PASS | MixedTest.failsNext [text]: ok (visible 1, total 46) |
| G-at | test | PASS | NullMessageTest.nullMessageTop [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | NullMessageTest.nullMessageTop [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | NullMessageTest.nullMessageTop [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | NullMessageTest.nullMessageTop [text]: ok (visible 1, total 43) |
| G-at | test | PASS | NullMessageTest.nullMessageWithCause [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | NullMessageTest.nullMessageWithCause [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | NullMessageTest.nullMessageWithCause [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | NullMessageTest.nullMessageWithCause [text]: ok (visible 1, total 43) |
| G-at | test | PASS | ParameterizedFailTest.checkValue[1] [with data]: ok (visible 1, total 53) |
| G-omit | test | PASS | ParameterizedFailTest.checkValue[1] [with data]: ok (visible 1, total 53) |
| G-at | test | PASS | ParameterizedFailTest.checkValue[1] [text]: ok (visible 1, total 53) |
| G-omit | test | PASS | ParameterizedFailTest.checkValue[1] [text]: ok (visible 1, total 53) |
| G-at | test | PASS | ParameterizedFailTest.checkValue[2] [with data]: ok (visible 1, total 53) |
| G-omit | test | PASS | ParameterizedFailTest.checkValue[2] [with data]: ok (visible 1, total 53) |
| G-at | test | PASS | ParameterizedFailTest.checkValue[2] [text]: ok (visible 1, total 53) |
| G-omit | test | PASS | ParameterizedFailTest.checkValue[2] [text]: ok (visible 1, total 53) |
| G-at | test | PASS | PlainAssertEqualsTest.withoutMessage [with data]: ok (visible 1, total 47) |
| G-omit | test | PASS | PlainAssertEqualsTest.withoutMessage [with data]: ok (visible 1, total 47) |
| G-at | test | PASS | PlainAssertEqualsTest.withoutMessage [text]: ok (visible 1, total 47) |
| G-omit | test | PASS | PlainAssertEqualsTest.withoutMessage [text]: ok (visible 1, total 47) |
| G-at | test | PASS | PlainAssertEqualsTest.multiLineMessage [with data]: ok (visible 1, total 44) |
| G-omit | test | PASS | PlainAssertEqualsTest.multiLineMessage [with data]: ok (visible 1, total 44) |
| G-at | test | PASS | PlainAssertEqualsTest.multiLineMessage [text]: ok (visible 1, total 44) |
| G-omit | test | PASS | PlainAssertEqualsTest.multiLineMessage [text]: ok (visible 1, total 44) |
| G-at | test | PASS | PlainAssertEqualsTest.withMessage [with data]: ok (visible 1, total 46) |
| G-omit | test | PASS | PlainAssertEqualsTest.withMessage [with data]: ok (visible 1, total 46) |
| G-at | test | PASS | PlainAssertEqualsTest.withMessage [text]: ok (visible 1, total 46) |
| G-omit | test | PASS | PlainAssertEqualsTest.withMessage [text]: ok (visible 1, total 46) |
| G-at | test | PASS | SuppressedTest.twoSuppressed [with data]: ok (visible 3, total 45) |
| G-omit | test | PASS | SuppressedTest.twoSuppressed [with data]: ok (visible 3, total 45) |
| G-at | test | PASS | SuppressedTest.twoSuppressed [text]: ok (visible 3, total 45) |
| G-omit | test | PASS | SuppressedTest.twoSuppressed [text]: ok (visible 3, total 45) |
| G-at | test | PASS | SuppressedTest.suppressedAndCause [with data]: ok (visible 2, total 44) |
| G-omit | test | PASS | SuppressedTest.suppressedAndCause [with data]: ok (visible 2, total 44) |
| G-at | test | PASS | SuppressedTest.suppressedAndCause [text]: ok (visible 2, total 44) |
| G-omit | test | PASS | SuppressedTest.suppressedAndCause [text]: ok (visible 2, total 44) |
| G-at | test | PASS | WrapperCauseTest.wrapperWithoutOwnMessage [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | WrapperCauseTest.wrapperWithoutOwnMessage [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | WrapperCauseTest.wrapperWithoutOwnMessage [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | WrapperCauseTest.wrapperWithoutOwnMessage [text]: ok (visible 1, total 43) |
| G-at | test | PASS | WrapperCauseTest.threeLevels [with data]: ok (visible 1, total 43) |
| G-omit | test | PASS | WrapperCauseTest.threeLevels [with data]: ok (visible 1, total 43) |
| G-at | test | PASS | WrapperCauseTest.threeLevels [text]: ok (visible 1, total 43) |
| G-omit | test | PASS | WrapperCauseTest.threeLevels [text]: ok (visible 1, total 43) |
| G-at | test | PASS | WrapperCauseTest.fiveLevels [with data]: ok (visible 2, total 44) |
| G-omit | test | PASS | WrapperCauseTest.fiveLevels [with data]: ok (visible 2, total 44) |
| G-at | test | PASS | WrapperCauseTest.fiveLevels [text]: ok (visible 2, total 44) |
| G-omit | test | PASS | WrapperCauseTest.fiveLevels [text]: ok (visible 2, total 44) |
| G-cover | test | PASS | 4 failures with more than 10 visible frames in the XML trace (need at least 3, otherwise the (+N more) rule is not exercised) |
| E | test | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (39 vs 39) |
| F | testBrokenMessage | PASS | no_records_for_failed_task is ABSENT (1 records): expected ABSENT for a task that finished, whether it passed or its failures all produced records |
| M-mode | testBrokenMessage | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testBrokenMessage | PASS | no .ck-failures-*.tmp left in the folder |
| X | testBrokenMessage | PASS | xm checked for 1 failures of this task, 0 problem(s) |
| S | testBrokenMessage | PASS | with the JSON removed every path is "text" (1) |
| A | testBrokenMessage | INFO | BrokenMessageTest.getMessageThrows: observed on the text path in real runs; now: text (record is partial (cut node or failed getter)) |
| C | testBrokenMessage | INFO | BrokenMessageTest.getMessageThrows: hostile-exception case, rows equal (not compared strictly) |
| G-at | testBrokenMessage | PASS | BrokenMessageTest.getMessageThrows [with data]: ok (visible 1, total 59) |
| G-omit | testBrokenMessage | PASS | BrokenMessageTest.getMessageThrows [with data]: ok (visible 1, total 59) |
| G-at | testBrokenMessage | PASS | BrokenMessageTest.getMessageThrows [text]: ok (visible 1, total 59) |
| G-omit | testBrokenMessage | PASS | BrokenMessageTest.getMessageThrows [text]: ok (visible 1, total 59) |
| E | testBrokenMessage | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (1 vs 1) |
| F | testBrokenToString | PASS | no_records_for_failed_task is ABSENT (1 records): expected ABSENT for a task that finished, whether it passed or its failures all produced records |
| M-mode | testBrokenToString | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testBrokenToString | PASS | no .ck-failures-*.tmp left in the folder |
| X | testBrokenToString | PASS | xm checked for 1 failures of this task, 0 problem(s) |
| S | testBrokenToString | PASS | with the JSON removed every path is "text" (1) |
| A | testBrokenToString | INFO | BrokenToStringTest.toStringThrows: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | testBrokenToString | INFO | BrokenToStringTest.toStringThrows: hostile-exception case, rows differ in at,causes,omitted (not compared strictly) |
| G-at | testBrokenToString | PASS | BrokenToStringTest.toStringThrows [with data]: ok (visible 1, total 57) |
| G-omit | testBrokenToString | INFO | BrokenToStringTest.toStringThrows [with data]: omitted 42, expected 56 (frames in the XML trace 57, in visible files 1) |
| G-at | testBrokenToString | PASS | BrokenToStringTest.toStringThrows [text]: ok (visible 1, total 57) |
| G-omit | testBrokenToString | PASS | BrokenToStringTest.toStringThrows [text]: ok (visible 1, total 57) |
| E | testBrokenToString | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (1 vs 1) |
| F | testBudget | PASS | no_records_for_failed_task is ABSENT (5 records): expected ABSENT for a task that finished, whether it passed or its failures all produced records |
| M-mode | testBudget | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testBudget | PASS | no .ck-failures-*.tmp left in the folder |
| X | testBudget | PASS | xm checked for 5 failures of this task, 0 problem(s) |
| S | testBudget | PASS | with the JSON removed every path is "text" (5) |
| A | testBudget | INFO | BudgetTest.budget1: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | testBudget | PASS | BudgetTest.budget1: rows equal |
| A | testBudget | INFO | BudgetTest.budget2: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | testBudget | PASS | BudgetTest.budget2: rows equal |
| A | testBudget | INFO | BudgetTest.budget3: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | testBudget | PASS | BudgetTest.budget3: rows equal |
| A | testBudget | INFO | BudgetTest.budget4: no path expectation (table says either); path taken: text (record is partial (cut node or failed getter)) |
| C | testBudget | PASS | BudgetTest.budget4: rows equal |
| A | testBudget | INFO | BudgetTest.budget5: no path expectation (table says either); path taken: text (record is partial (cut node or failed getter)) |
| C | testBudget | PASS | BudgetTest.budget5: rows equal |
| BG | testBudget | PASS | BudgetTest.budget1: cumulative XML frames 18065, inside the task budget (with a 10% margin), must be structured (XML trace 18065 frame lines; MAX_FAILURE_FRAMES=20000, MAX_TASK_FRAMES=60000 from the listener; path structured: matched on type: detail message) |
| BG | testBudget | PASS | BudgetTest.budget2: cumulative XML frames 36130, inside the task budget (with a 10% margin), must be structured (XML trace 18065 frame lines; MAX_FAILURE_FRAMES=20000, MAX_TASK_FRAMES=60000 from the listener; path structured: matched on type: detail message) |
| BG | testBudget | PASS | BudgetTest.budget3: cumulative XML frames 54195, inside the task budget (with a 10% margin), must be structured (XML trace 18065 frame lines; MAX_FAILURE_FRAMES=20000, MAX_TASK_FRAMES=60000 from the listener; path structured: matched on type: detail message) |
| BG | testBudget | PASS | BudgetTest.budget4: cumulative XML frames 72260 > MAX_TASK_FRAMES, must be partial (text) (XML trace 18065 frame lines; MAX_FAILURE_FRAMES=20000, MAX_TASK_FRAMES=60000 from the listener; path text: record is partial (cut node or failed getter)) |
| BG | testBudget | PASS | BudgetTest.budget5: cumulative XML frames 90325 > MAX_TASK_FRAMES, must be partial (text) (XML trace 18065 frame lines; MAX_FAILURE_FRAMES=20000, MAX_TASK_FRAMES=60000 from the listener; path text: record is partial (cut node or failed getter)) |
| G-at | testBudget | PASS | BudgetTest.budget1 [with data]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget1 [with data]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget1 [text]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget1 [text]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget2 [with data]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget2 [with data]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget2 [text]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget2 [text]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget3 [with data]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget3 [with data]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget3 [text]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget3 [text]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget4 [with data]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget4 [with data]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget4 [text]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget4 [text]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget5 [with data]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget5 [with data]: ok (visible 18023, total 18065) |
| G-at | testBudget | PASS | BudgetTest.budget5 [text]: ok (visible 18023, total 18065) |
| G-omit | testBudget | PASS | BudgetTest.budget5 [text]: ok (visible 18023, total 18065) |
| E | testBudget | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (5 vs 5) |
| F | testChains | PASS | no_records_for_failed_task is ABSENT (2 records): expected ABSENT for a task that finished, whether it passed or its failures all produced records |
| M-mode | testChains | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testChains | PASS | no .ck-failures-*.tmp left in the folder |
| X | testChains | PASS | xm checked for 2 failures of this task, 0 problem(s) |
| S | testChains | PASS | with the JSON removed every path is "text" (2) |
| A | testChains | INFO | ChainTest.chain3: no path expectation (table says either); path taken: structured (matched on type: detail message) |
| C | testChains | PASS | ChainTest.chain3: rows equal |
| A | testChains | INFO | ChainTest.chain25: no path expectation (table says either); path taken: text (record is partial (cut node or failed getter)) |
| C | testChains | PASS | ChainTest.chain25: rows equal |
| BG | testChains | PASS | ChainTest.chain3 must be structured (XML trace 2748 frame lines; MAX_FAILURE_FRAMES=20000, MAX_TASK_FRAMES=60000 from the listener; path structured: matched on type: detail message) |
| BG | testChains | PASS | ChainTest.chain25 must be partial and take the text path (XML trace 22570 frame lines; MAX_FAILURE_FRAMES=20000, MAX_TASK_FRAMES=60000 from the listener; path text: record is partial (cut node or failed getter)) |
| G-at | testChains | PASS | ChainTest.chain3 [with data]: ok (visible 2706, total 2748) |
| G-omit | testChains | PASS | ChainTest.chain3 [with data]: ok (visible 2706, total 2748) |
| G-at | testChains | PASS | ChainTest.chain3 [text]: ok (visible 2706, total 2748) |
| G-omit | testChains | PASS | ChainTest.chain3 [text]: ok (visible 2706, total 2748) |
| G-at | testChains | PASS | ChainTest.chain25 [with data]: ok (visible 22528, total 22570) |
| G-omit | testChains | PASS | ChainTest.chain25 [with data]: ok (visible 22528, total 22570) |
| G-at | testChains | PASS | ChainTest.chain25 [text]: ok (visible 22528, total 22570) |
| G-omit | testChains | PASS | ChainTest.chain25 [text]: ok (visible 22528, total 22570) |
| E | testChains | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (2 vs 2) |
| F | testCycle | PASS | no_records_for_failed_task is present=True (0 records): expected present for a killed or hung task |
| M-mode | testCycle | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testCycle | PASS | no .ck-failures-*.tmp left in the folder |
| J | testCycle | INFO | the listener wrote complete:true with an empty record list for a task whose test JVM was killed or hung; no_records_for_failed_task=True (listener side; do not read it as 'no failures'). Renderer source: mentions no_records_for_failed_task on line(s) [427, 445] (the reason it records is in record.json failure_paths; see the paths entries) |
| S | testCycle | PASS | with the JSON removed every path is "text" (0) |
| M | testCycle | INFO | CauseCycleTest.twoExceptionsAreEachOthersCause is expected to fail but has no FAIL group |
| E | testCycle | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (0 vs 0) |
| F | testExit | PASS | no_records_for_failed_task is present=True (0 records): expected present for a killed or hung task |
| M-mode | testExit | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testExit | PASS | no .ck-failures-*.tmp left in the folder |
| J | testExit | INFO | the listener wrote complete:true with an empty record list for a task whose test JVM was killed or hung; no_records_for_failed_task=True (listener side; do not read it as 'no failures'). Renderer source: mentions no_records_for_failed_task on line(s) [427, 445] (the reason it records is in record.json failure_paths; see the paths entries) |
| S | testExit | PASS | with the JSON removed every path is "text" (0) |
| E | testExit | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (0 vs 0) |
| F | testHalt | PASS | no_records_for_failed_task is present=True (0 records): expected present for a killed or hung task |
| M-mode | testHalt | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testHalt | PASS | no .ck-failures-*.tmp left in the folder |
| J | testHalt | INFO | the listener wrote complete:true with an empty record list for a task whose test JVM was killed or hung; no_records_for_failed_task=True (listener side; do not read it as 'no failures'). Renderer source: mentions no_records_for_failed_task on line(s) [427, 445] (the reason it records is in record.json failure_paths; see the paths entries) |
| S | testHalt | PASS | with the JSON removed every path is "text" (0) |
| E | testHalt | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (0 vs 0) |
| F | testPass | PASS | no_records_for_failed_task is ABSENT (0 records): expected ABSENT for a task that finished, whether it passed or its failures all produced records |
| M-mode | testPass | PASS | ck-failures.json mode is 644 (expected rw-r--r--, 644) |
| T | testPass | PASS | no .ck-failures-*.tmp left in the folder |
| S | testPass | PASS | with the JSON removed every path is "text" (0) |
| E | testPass | PASS | failed testcases (class, test, tag, type, message) equal between the run with and without the init script (0 vs 0) |

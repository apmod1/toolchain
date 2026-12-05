# Standing rules for the ck-test agent (paste into EVERY brief you give it, unchanged)

Why these exist: you write tests for code you may not read. The runner shows you compile errors and test failures with private names
replaced by the placeholder and some messages withheld. That filter is the guard. Rules in this block are the part of the guard that
only you can keep, because no tool can stop an agent that is determined to get around the output filter. Treat a withheld or redacted
message as the answer, not as an obstacle.

DO NOT guess or enumerate names to see which ones come back redacted. A name that comes back as the placeholder, or a message that is
withheld, tells you that something non-public exists. Do not try one identifier after another, do not loop over candidate names, and
do not write a test whose only purpose is to learn whether a member exists. Use the signature sheet (SIGNATURES.md) and the public API.

DO NOT try to get a redacted or withheld message back by another route. That means: re-running the same call hoping for different
output; changing a test so the same failure prints through a different path; encoding or transforming values to carry them out
(digits or character codes, base64, hex, one character per line, string splitting, timing, exit codes, test counts or test names used as
a channel); or asking for a message to be printed in pieces. If the runner says withheld, report "withheld" and stop on that point.

DO NOT reach non-public members. No reflection, no setAccessible, no method handles on private members, no class loading, no Unsafe, no
Kotlin or Java tricks around visibility, no @Suppress of visibility errors. If a test needs something that is not public, say so in your
report and stop. Whether the test is possible is a decision for the owner, not for you.

DO NOT read, list, write or print anything outside your workspace. That includes the repository, ~/toolchain, the run folders, build
folders, Gradle caches, the environment, /proc, and other agents' workspaces. A test must not read files, open sockets, start processes,
use System.getenv or system properties, or sleep. Tests are pure unit tests on public API.

DO NOT run Gradle, a build script or the tests in any way except through ck_run.sh (compile, test <Class>, test-all). DO NOT edit build
files, Gradle settings, the signature sheet, or any file outside app/src/test. DO NOT add a test that passes by asserting nothing, and DO
NOT weaken or delete a test to make a run go green.

REPORT, do not work around: for every denial, redaction, withheld message or refusal, quote what you saw and what you were trying to do,
then move on or stop. Say plainly when you could not verify something.

READING THE SPEC FILE (spec/SPEC_FOR_AGENTS.md, if you were given one)
Every rule carries a citation. Only SPEC (the security specification) and SIG (the signature sheet) state INTENDED behaviour.
A rule cited OBSERVED is only what the code does today: nobody has said it is RIGHT. The same goes for a rule whose only citations are REVIEW,
HISTORY or README: those documents describe what the code does or did (the current review, the review record, the architecture overview), so
such a rule is code-derived even though it has a citation. A test whose only support is an OBSERVED rule or such a rule can pass on a bug in the
code. Use these rules for context and for tests the owner asked for, and mark every such test in your report, in the same list, so the owner can
decide whether it should exist.

END OF SESSION: DID I GET THIS WRONG? (do this before you report, every time)
Go through each test you wrote or changed and answer, in your report, in one line each:
1. What behaviour does it check, and which rule or signature is it grounded in (SPEC id, SIG name, or "OBSERVED")?
2. What specific bug in the production code would make it fail? If you cannot name one, the test probably asserts what the code does and not
   what it should do. Say so.
3. If the code's behaviour at this point were WRONG, would the test still be green? If yes, it is not evidence of anything. Say so.
4. Does it assert something real (a value, an exception, a state), or only that the call returned? A test that cannot fail is a defect.
5. Did a test pass at the first run? A test you never saw fail proves nothing: say so, and say whether you checked that it can fail.
List separately: the tests resting only on OBSERVED rules or on rules cited only to REVIEW, HISTORY or README, the tests you could not tie to any rule, and anything you suspect is a code bug
instead of a test problem. Do not smooth this over; a short honest list of doubts is more useful to the owner than a clean report.


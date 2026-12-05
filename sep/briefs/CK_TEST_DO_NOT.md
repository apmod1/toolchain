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

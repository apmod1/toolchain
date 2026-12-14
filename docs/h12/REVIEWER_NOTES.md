# Reviewer's notes on the structured-capture draft (2026-12-14). Tags: [REVIEWER] = the advisor; [RAN] = coordinator check.
Not owner decisions.

## Blocking the claim "this closes the hole"
- [REVIEWER] `sf_pick` may reject nearly every real failure. [RAN] over 407 real local failures, with invented records:
  if Gradle's detail message has no `<type>: ` prefix (like getMessage()), 32 of 407 match; if the detail message keeps the prefix
  (like toString()), 407 of 407 match. Which one Gradle gives is unknown until one real run. A silent fallback to text parsing would
  look like success. Fixes: record a guarded `toString()` on the top node and compare the XML attribute with it (line ends normalised);
  keep the other forms as fallbacks; write which path each failure took (coordinator-only, in the run folder, never in agent output).
## Smaller defects
- 300-frame cap lowers the omitted count: record `frames_total` and add the difference.
- 8000-character message cap: a long XML message then fails the match and falls back: store length plus hash.
- `records` list is mutated from listener callbacks: use a synchronized list.
- Class-level failures (`@BeforeClass`, `initializationError`, `classMethod`) are keyed by suite name and will not match the XML.
- A stale `ck-failures.json` from an earlier run needs the same freshness rule as `TEST-*.xml`.
## Facts checked by the coordinator
- [RAN] `handoff.copy_results` copies only names matching `TEST-[A-Za-z0-9_.$-]{1,200}\.xml`, so `ck-failures.json` would NOT reach the runner without a change to handoff.py.
- [RAN] `strongbox-build/gradle-home/caches/9.3.1` is owned by `ckrunner` (the build user), so a cached compiled init script would be writable by test code (A3/H3, applies to `redirect-build.init.gradle` today).
- [REVIEWER] The sandbox path has its own `/opt/ck-sandbox/init.gradle`: the listener must go there too before the A3/H3 cut-over.
## How to verify (CI, throwaway branch separate from ci/mutation-h10c, no secrets)
Synthetic Gradle 9.3.1 project with JUnit 4 from the app's version catalog and the listener via `-I`; failing tests for: plain assertEquals,
assertArrayEquals, nested fake Caused by/at lines with LF, CR and CRLF, wrapper exception, test-defined exception class, custom
toString/getMessage, suppressed, cause cycle, over 300 frames, message over 8000 chars, @BeforeClass failure, test plus @After both failing,
parameterized test, Kotlin backtick name, JVM-kill. Acceptance: the structured path is taken per case; forged-nested closed; other rows equal to text path.
## Suggested answers to D1-D5 (for the owner to accept or change)
D1 fall back plus the path visibility; D2 closes LIMITATIONS item 1 under the accidental-leakage model (hostile tests were never in scope);
D3 offer the frames_total fix instead of accepting the cut; D4 paste into redirect-build.init.gradle (and into the sandbox init file before cut-over); D5 keep the FAIL line from the XML.
Process: treat as a new item (H12) with its own amendment, tests and mutant round; not part of round 3.

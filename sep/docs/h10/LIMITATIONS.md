# H10 round 3: limitations (written 2026-12-14; update when anything changes)

## What the change does NOT guarantee
1. **Fake entries inside a row remain possible.** A nested exception message that is not a verbatim copy of the top message
   can still put fake frame or cause text inside the `at:` or `causes:` row (text parsing cannot tell it from a real cause).
   Accepted by the owner 2026-12-08; on `~/TODO.md`. The only full fix is capturing structured exceptions in the test JVM
   (separate project, root installs).
2. **Only verbatim copies are recognised.** The top-message skip and the nested skip match the message attribute as is, or without
   its leading `<type>: `. A custom `toString`, a truncated or localised message, or different whitespace is not matched.
   The prefix rule strips any dotted type name, including a package-less one.
3. **Line count only** is what SPEC 15 tests (owner's choice). Frame, cause and omitted-count content of a row is not
   compared with a harmless twin; the line-count halves of the old twin tests are now equal by construction.
4. **Costs the owner accepted:** at most 30 failures per report; at most 10 frames listed per failure; a per-failure
   omitted-frame count (ck-test learns each test's hidden call depth); with many lines before `TESTS:` only one failure
   block is guaranteed, and no "N failures not shown" line exists (the total is on the `TESTS:` line).
5. **Compile reports are not flattened** (owner, accidental-leakage threat model). Digit-bearing words shown as `‹internal›`
   come from `redact.py`, which round 3 did not change (inferred from the unchanged file, not from an old-versus-new comparison).

## What was not verified
6. **No real Gradle run for round 3.** All round-3 evidence comes from stub-written XML. 0 of 287 earlier local real failures contain a CR;
   later offline Gradle 9.3.1 runs (the H12 work, one plain Java project) showed literal CR bytes in the XML and no `&#13;`.
   The `ArrayComparisonFailure` shape was seen in 10 of 287 local failures.
7. **CI run and designer result (updated 2026-12-14).** The CI run finished: the designer's 30 mutants 28 killed, the coordinator's 7 six killed
   and one invalid (`ROUND3_CI_RESULTS.md`). Two test gaps remain; mutation coverage is still the designer's and the coordinator's.
8. **Suites are targeted, not blind.** Every round-3 case was chosen from reading the code or from survivors. The test
   writer saw the owner's spec, the sheet and earlier blind suites; the coordinator relayed all messages between the agents.
9. **Test edits after reading code.** The coordinator translated 24 cases in three older suites (CHANGED_nonblind.diff). The owner
   approved them 2026-12-14. Appendix A's two tainted cases are superseded by round-3 cases, not repaired.
10. **Item 17 (nested copies) was a reviewer's call** the owner delegated; the owner adopted it. It rests on a general
    argument (a wrapper exception repeats its cause's message), not on a real failure seen here.

## Isolation limits
11. Agents ran in bubblewrap boxes with a proxy to one host. Isolation is by the OS for files, process list, display and network,
    but each agent holds its own login token (valid one year; the documentation gives no way to revoke it). Deleting the file
    does not revoke it.
12. The executor filter that cleans test output is line based; lines under 8 characters and re-encoded source would pass.
13. The host's X display accepts any process of this user (not changed); the boxes cannot reach it.
14. Agent contexts, the coordinator's relay wording and the reviewer's decisions are in `logs/` and `PLAN.md`; the
    advisor tool was twice unavailable and once overloaded when asked.

## Not in scope of H10 and still open
15. H11 (agent test code reading the build tree at run time), the 600 s Bash ceiling, offline Robolectric settings,
    build-disk speed and the sandbox cut-over (A3/H3), as listed in the handoff, section 10.

16. **Lone-CR nested "Caused by: <bare dotted name>" (owner decision 2026-12-14: leave it unasserted).** With lone-CR line ends a nested
    `Caused by: <bare dotted name>` is not recognised as a cause line, so no nested entry is shown (nothing fake leaks; Writer T, `NOTES_H10_GAPS.md`).
    The owner asked for the premise to be checked on the web. Result (a research agent's quotes, tag v9.3.1 of the Gradle sources and the XML 1.0
    specification, not re-read byte by byte): Gradle writes `&#10;`, `&#13;` and `&#9;` for LF, CR and tab in the `message` attribute
    (`SimpleMarkupWriter.writeXmlAttributeEncoded`); the stack trace is written as escaped character data with raw CR/LF (not as `&#13;`, CDATA is used only
    for stdout and stderr); XML 1.0 section 2.11 makes a conforming parser turn a raw CR or CRLF in content into LF, and a character reference `&#13;` stays CR.
    So a lone CR cannot reach the renderer from the trace text of a stock Gradle report; it can only arrive through the message attribute.
    Local real runs agree (literal CR bytes in the trace bodies, `&#13;` only in attributes). Not checked: Gradle 8.x sources, and a report rewritten after Gradle.

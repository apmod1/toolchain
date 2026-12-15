# H10 round 3: CI results (run on branch ci/mutation-h10c, commit 04c58c9; artifacts unpacked in artifacts-r3b/)

## Baseline
Both baseline runs passed: targeted 1432 cases, full 1728 cases, no failing case, tree clean. No shard timed out, none flaky, none missing.

## Mutants (summary.md made with the frozen driver; Part A)
37 mutants = 30 by the designer (a separate agent that saw no tests) + 7 written by the coordinator (ids C_*).
| group | designer's 30 | coordinator's 7 | all |
|---|---|---|---|
| 1 killed by a new test (round-3 suite) | 14 | 5 | 19 |
| 2 killed only by other targeted suites | 14 | 1 | 15 |
| 3 killed only by the full suite | 0 | 0 | 0 |
| 4 survived the full suite | 2 | 0 | 2 |
| invalid | 0 | 1 | 1 |
Designer's mutants: 28 of 30 killed (93%). Coordinator's: 6 of 6 valid killed; C_plain_escape was INVALID (my mistake, see below).
Group 1 counts only the round-3 suite as "new"; blind and deep were also edited this round.

## Survivors (both designer mutants; both are test gaps, not a proven product bug)
- `cause_len_400`: the 300-character cut on a cause entry becomes 400: no test has a cause text over 300 characters. Rule: AMENDMENTS 11.
- `diag_not_flat`: test diagnostics read with universal newlines (a lone CR splits a log line). From reading, not reproduced: a CR followed by text shaped like another
  diagnostic line could become a second diagnostic line. Rule: SPEC 14/15. Compile reports themselves are not flattened (owner), this is the test-run path.
Proposed sentences for the test writer (each needs the owner's OK before it is sent):
  1. "A nested cause whose message is longer than 300 characters: its entry in the causes row is cut at 300 characters."
  2. "A diagnostic message in a test run that contains a lone CR followed by text shaped like another diagnostic line must not produce a second diagnostic line."

## My own invalid mutant
`C_plain_escape` (CR/CRLF/LF equivalence in the copy matcher) did not compile ("'(' was never closed"): I cut the replaced text wrong when I generated the list,
and `h10_ci.py check` only checks anchors, not compilation. So that rule has no CI score. A local hand run earlier did catch the same idea (151 of 155), but that is not CI evidence.

## All suites, before round 3 (9543e08) versus this branch, on the CI machine
Identical except the expected: test_h10_round3 (absent before, 155/155 now) and test_h10_deep (423 before, 451 now).
Identical failures on both sides, so environment of the runner and not a result of the change: test_ck_edit 68/89, test_role_hook_offline 190/229,
test_lint_cases 18/19, mutantrole (exit 1). Not verified on CI; the local run (all green, hidden home) is the evidence for these.
mutate_h8 14/14, mutate_handoff 23/24, mutate_sandbox 21/21 on both sides.

## Limits
Mutation coverage is the designer's and mine; no real Gradle or Android build; the runner's real hook, role and redaction were exercised only through the suites.

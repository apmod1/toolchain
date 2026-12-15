# H10 documentation index (test and class names, and report lines, in the ck-test report)

Written 2026-12-15 from the drafts that lived outside git (`~/ck-h10-draft/`, `~/ck-h10-tests/AMENDMENTS.md`, `~/ck-h10-round3/`). The files in this folder are
**byte-for-byte copies** of those drafts (checked with `cmp`/`sha256sum`); nothing was edited. This index says which one to trust where they disagree,
what is stale inside them, and where the code, tests and other artefacts live. The review document (`../REVIEW_AND_STATUS.md`, sections "Round 3" and
"Session of 2026-12-14 (later)", Appendix A) tells the story in time order; this folder holds the specifications and the working records.

## 1. Which text is the specification

The rules that are built are **`SPEC.md` (revision 2) as amended by `AMENDMENTS_R3.md`**. Where they differ, `AMENDMENTS_R3.md` wins (it says so itself).

| Document | What it is | Status |
|---|---|---|
| `SPEC.md` | The owner's design for names, forged lines and unreadable results, statements 1 to 22. Header still says "DRAFT, revision 2 ... Nothing here is built". | **In force**, except as amended below. The "DRAFT / not built" header is stale: it is built. The `[TEXT]` strings are the ones in `runner/ck_run.py` (`WITHHELD_NAME` `‹withheld›`, `WITHHELD_SUFFIX` `[‹withheld›]`, `UNREADABLE_RESULTS` `RESULTS UNREADABLE (this run does not count)`; checked 2026-12-15). |
| `AMENDMENTS_R3.md` | Owner decisions of 2026-12-08 and 2026-12-14 (items 1 to 17 plus answers to `DECISIONS_R3.md`). It states that it changes **SPEC 15 (second sentence) and SPEC 20**, and replaces `AMENDMENTS_ROUND2.md`. | **In force.** Tags: `[OWNER]` the owner decided; `[PROPOSED]` coordinator's wording, not approved; `[REVIEWER]` item 17, delegated by the owner and then adopted ("Ask advisor and it takes the shot"; item 17 and "Owner answers to DECISIONS.md 1-6"). |
| `AMENDMENTS_ROUND2.md` | The first list of accepted departures (indented `Caused by:`, package-less causes, frame shape, tab in names, digit-first words) plus the extra signature for compiler diagnostics and `SEP_BASELINE`. | **Superseded** by `AMENDMENTS_R3.md` (items 1 to 6 and the carried-over signatures are repeated there). Kept for history. |
| `SHEET.md` | The signature sheet given to the blind test writers (programs, environment, stub contract, XML shape, fixture, report format, rules for trustworthy cases). | **In force for everything except the report format.** Its "Report format" section (`at <file>:<line>`, `Caused by:` lines, "N stack frame(s) ... omitted", the 120-line description) is **superseded** by `AMENDMENTS_R3.md` items 9 to 13 (three fixed rows per failure: `at:`, `causes:`, `omitted frames:`). Its last section ("Existing cases whose expectations change") was resolved: see `CHANGED_EXPECTATIONS_R3.md` and `APPROVE_NONBLIND_R3.md`. |

### What the amendments change in SPEC (as the amendments state it)
- **SPEC 15, second sentence** ("every `at` and `Caused by:` line starts with 6 spaces") is replaced by the exact rows of amendment 11, always all three after each FAIL line, 6 leading spaces: `at: <File.kt:N>, ...` (`at: -` when none; at most 10 frames, then ` (+N more)`), `causes: <text> | <text>` (`causes: -` when none; at most 3 causes, each at most 300 characters), `omitted frames: <N>` (this failure only; 0 is printed). The old per-run "stack frame(s) ... omitted" notice is removed.
- **SPEC 15, first sentence** (line count equals that of the same run with harmless text) is tested as `str.splitlines()` line count plus a check that genuine visible frames still print (amendment 10). Forged-looking frame or cause lines are NOT out of scope (7); fake text may still show *inside* a row (9).
- **SPEC 20** (cause and frame handling "as before"): replaced by amendments 1 to 3 (indented `Caused by:` not shown, package-less cause ignored, frame shape), 11 to 13 and 17 (rows, the cap never splits a failure's four rows, verbatim copies of the top message and of nested messages are skipped; CR, CRLF and LF all end a line; a nested copy shows only its first line; copies are skipped even when the 3 cause slots are full). Item 15: the 160-line total cap never splits or fully crowds out failure blocks.
- Costs the owner accepted (amendments, "Costs of items 11 and 12"): at most 30 failures per report, at most 10 frames per failure, a per-failure omitted-frame count (ck-test learns each test's hidden call depth).
- Owner's instruction (item 14, 2026-12-08): "I do not want fake cause text from the message. So if it takes a special rule, so be it."

## 2. Known limits and open items (read `LIMITATIONS.md`)

`LIMITATIONS.md` was written 2026-12-14 and is mostly current. Corrections to it, from later work (see `../REVIEW_AND_STATUS.md`, section 9 of the 2026-12-14 session, and `ROUND3_CI_RESULTS.md`):
- Item 7 ("two test gaps remain") is **closed**: the 68-case gap suite `sep/test_h10_round3_gaps.py` kills `cause_len_400` and `diag_not_flat`, `C_plain_escape` was repaired, and the follow-up CI run on `ci/mutation-h10c` at `0ecffad` killed all 37 mutants (the designer's 30 and the coordinator's 7) with both baselines passing.
- The main limit stays (item 1): a nested exception message that is not a verbatim copy of the top message can still put fake frame or cause text inside the `at:` or `causes:` row. The only full fix is capturing structured exceptions in the test JVM (H12; see below). Owner accepted it on 2026-12-08.
- Item 16 (lone-CR nested `Caused by: <bare dotted name>`): owner decision 2026-12-14, leave unasserted.
- Item 10 (the nested-copy skip was a reviewer's call, adopted by the owner) and item 8 (the suites are targeted, not blind) are still true.

H10 itself is still listed **Open** in the tracker row of `../REVIEW_AND_STATUS.md` (the owner has not recorded it as closed).

## 3. Where the code, tests and artefacts are

| What | Where | In git? |
|---|---|---|
| The renderer | `sep/runner/ck_run.py` (`filter_results` and the report assembly in `main`). Round-3 version: sha256 `e308e5f4e43b1f5d3dcdc7b283b2cead1a077249190c6ab2c54efe84c082f211` (commit `6e5df1d`). It has changed since (O1, commit `94038d5` and the follow-up), so that hash no longer matches the working file. | main |
| H10 tests | `sep/test_h10_blind.py` (266), `test_h10_deep.py` (451; needs a pre-H10 baseline), `test_h10_round3.py` (155), `test_h10_round3_gaps.py` (68), `test_ck_names.py` (85), `test_ck_run.py`, `test_frames.py` (needs the app repository) | main |
| Mutation driver, 37 mutants (`MUTANTS.json`), CI workflow, real-Gradle job | branch `ci/mutation-h10c` at `0ecffad` on origin (also `ci/mutation-h10` `7257e30` and `ci/mutation-h10b` `4f616e5`). **Throw-away: never merge, no PR.** Local clones `~/ck-h10-ci/{clone,c3}`; results in `~/ck-h10-ci/{results,results-b,artifacts}` | origin branches only |
| Structured-capture draft (H12), the route to close limit 1 | branch `ci/structured-h12` (`a23d732` pushed; `1d9f19f` local only), `~/ck-h10-round3/jvm-capture-draft/`; not installed | not on main |
| Boxed-agent tooling: `iso.py`, `proxy.py`, `bridge.py`, `bridge_pump.py`, `tools/` | `sep/isolation/` (verbatim copies, with its own README: how it works and what must be adapted before reuse) | **in git since 2026-12-15** |
| Rest of the round-3 working folder (25 MB): agent logs `logs/`, agent homes `homes/`, proxy logs `net/`, unpacked CI artefacts `artifacts-r3b/`, frozen hashes `FROZEN.sha256`, the agents' work folders | `~/ck-h10-round3/` | **not in git.** `logs/`, `homes/` and `net/` hold agent sessions and must not be committed without a scan (`sep/isolation/.gitignore` rules in the repository's `.gitignore` guard the tooling folder) |
| Old drafts, blind suites as first written, old code diff | `~/ck-h10-draft/`, `~/ck-h10-tests/` (includes `test_h10_blind.py`/`test_h10_deep.py` before the round-3 edits and `AMENDMENTS.md`), `~/ck-h10-code/h10.diff` (outdated) | not in git |
| Exact diffs of the round-3 test changes | `~/ck-h10-round3/CHANGED_blind.diff`, `CHANGED_deep.diff`, `CHANGED_nonblind.diff` (the same changes are in git history at `6e5df1d`) | history only |

To re-verify the H10 suites on the current tree (also in `../REVIEW_AND_STATUS.md`):

```
S=$(mktemp -d); git -C ~/toolchain archive 89e7887 sep | tar -x -C $S         # pre-H10 baseline for the deep suite
cd ~/toolchain/sep
SEP_UNDER_TEST=$PWD python3 -I test_h10_round3.py                              # 155 / 155
SEP_UNDER_TEST=$PWD python3 -I test_h10_round3_gaps.py                         # 68 / 68
SEP_UNDER_TEST=$PWD python3 -I test_h10_blind.py                               # 266 / 266
SEP_UNDER_TEST=$PWD SEP_BASELINE=$S/sep python3 -I test_h10_deep.py            # 451 / 451, several minutes
python3 -I test_ck_names.py                                                    # 85 / 85
```
Without the environment variables every case fails with "CannotRun": not a code failure.

## 4. Process record (who wrote what, and how isolated)

- The first H10 code (`9543e08`, marked INCOMPLETE) and the blind suites `test_h10_blind.py` and `test_h10_deep.py` were written in 2026-12-08 by separate agents from `SPEC.md` and `SHEET.md`; mutation rounds 1 and 2 are in `../REVIEW_AND_STATUS.md`. **Read Appendix A there before relying on the round-2 material:** the coordinator passed instructions to agents as the owner's that were not (the "forged lines are out of scope" amendment; the owner later answered no).
- Round 3 (`PLAN_R3.md`, `DECISIONS_R3.md` and the owner's answers inside `AMENDMENTS_R3.md`): the test writer, the coder, the mutant designer and the structured-capture drafter ran as separate `claude -p` processes in bubblewrap boxes (`ISOLATION_R3.md`; the tooling is in `../../isolation/`; limits in `LIMITATIONS.md` items 11 to 14). The briefs are in `briefs/` (`BRIEF_TEST.md`, `BRIEF_CODE.md`, `BRIEF_DESIGN.md`).
- The round-3 suite is **targeted, not blind**: every case was chosen from reading the code or from survivors (`LIMITATIONS.md` item 8). Changed expectations in older suites were approved by the owner: `CHANGED_EXPECTATIONS_R3.md` (2026-12-08, "Approve but make sure document") and `APPROVE_NONBLIND_R3.md` (2026-12-14, "I approve. Make sure you have noted limitations").
- `NOTES_GAP_SUITE.md` is the report of the writer of the gap suite (what each case asserts, the mutants it was checked against, and the open lone-CR question). `NOTES_REAL_GRADLE_CHECK.md` is the report of the writer of the real-Gradle acceptance job (what a real Gradle 9.3.1 run showed: message attributes keep `&#13;`, `&#10;`, `&#9;`; trace bodies carry literal CR bytes that the XML parser turns into LF; the nested-fake case shows fake text in the rows, which is the accepted limit). The real-Gradle CI job passed on `0ecffad` (checks S, A, P, R, C, B-lines, B-rows, H; B-nested INFO).

## 5. Stale or superseded statements inside the copied drafts (all left as written)

- `SPEC.md` header "DRAFT ... Nothing here is built" (built since 2026-12-08).
- `SHEET.md` "Report format" and its last section (see section 1).
- `NOTES_RISKS_REV2.md`: its list of existing expectations that would change is resolved (`CHANGED_EXPECTATIONS_R3.md`); "Not verified: the real XML name forms" is partly answered by `NOTES_REAL_GRADLE_CHECK.md` (one machine, one plain Java project, no Android).
- `DECISIONS_R3.md` counts (148/149 and so on) are from 2026-12-08; the answers are recorded in `AMENDMENTS_R3.md` ("Owner answers to DECISIONS.md 1-6" and "7-18").
- `PLAN_R3.md`: "Not launched: the owner is not ready with the token step" and the state lines are dated; the later sections of the same file bring it to 2026-12-14. Its section "Approvals and state" lists short hashes of the approved briefs.
- `ISOLATION_R3.md` is marked DRAFT and its "NOT checked" list was done at the first launch.
- `ROUND3_CI_RESULTS.md`: the 28 of 30 result, the invalid `C_plain_escape` and the two survivors are superseded by the follow-up run (see section 2).
- `LIMITATIONS.md` item 7 (see section 2).
- `~/TODO.md` (outside git) still lists the round-3 `C_plain_escape` and survivor-tests item as open; it is done (`0ecffad`).

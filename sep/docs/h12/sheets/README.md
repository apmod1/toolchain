# H12 sheets: APPROVED by the owner on 2026-12-21 (boxed writers ran and finished on 2026-12-21, see REVIEW_AND_STATUS.md; the suites have since been run and ported into `main`)

Four sheets drafted from `../H12_SPEC.md` revision 5 (approved as the basis for sheets). **All four sheets were APPROVED by the owner on 2026-12-21 ("Sheets are approved"), every question below is answered. The boxed writers (sheets 1, 2, 4) and a code agent ran and finished on 2026-12-21 (see REVIEW_AND_STATUS.md, last section); their outputs were run, corrected and ported into `main` (`b3a0434`, 2026-12-24). Nothing is installed.** Written by the coordinator; the owner's approval was the gate before a writer starts (given) (spec status block; lessons 15.1 and 16.1 of the handoff: settle the statements before any agent starts, a gap is a question, not a choice).

| Sheet | Covers | Spec basis |
|---|---|---|
| `SHEET_1_LISTENER_HARNESS.md` | behavioural harness of the shipped listener (first, OD7.1): registration, config cache, timeout, file, `task_stop`, E3, caps, fault isolation, total budget, concurrency | 3, 11, 12 R10 R11 R15 R19 R22, 13 |
| `SHEET_2_RENDERER_TEST_DID_NOT_FINISH.md` | the four approved sentences, when they print, `task_stop` validation, rc 124, v2 compatibility | 11, 12 R13 R15 R16 R18 |
| `SHEET_3_ACCEPTANCE_EXPECTATIONS.md` | `accept_h10.py` (B-nested, the one R departure, path assertion) and `accept.py` (fail-open expectations) | 8 H-2, 11 OD7.2, 12 R4 R25 |
| `SHEET_4_COMPAT_AND_PATHS.md` | `test_h12_h10_compat.py`: I-1, the H10 rules on text, record and mixed paths, path invariants, duplicates, task check, copy-over | 8 H-3, 4, 5, 12 R1 R2 R3 R5 R7 R8 R9, 13 |
| `SHEET_6_LIMITS.md` | `test_h12_limits.py`: behaviour at the limits, fault isolation, report cases through `main()`, a missing `dtype` key, the runner's time limit. Revision 2, APPROVED by the owner on 2026-12-28; the writer needs no other sheet; its suite is `sep/test_h12_limits.py` (96 cases, 2026-12-29). (The status line at the top of this file concerns sheets 1 to 4; sheet 5 is a draft outside git.) | 3, 4, 5, 11 to 13 |

## Rules for reading these sheets
- **Post-approval additions are not locked by themselves.** Sections 11 and 12 of the spec were corrected, and section 13 written, AFTER the owner's approval of the spec; the corrected text of 11 and 12 was not fact-checked again. A constraint from spec sections 12 or 13 binds a writer only once it is reflected in a sheet the owner approved. Where a sheet restates one, the sheet is the authority for the writer.
- **Install blockers stay gated.** Uncaught `afterTest` exceptions, the double read of `d.message`, uncapped type strings, non-atomic counters, the missing total capture budget and the Gradle 10 deprecation notice (spec section 13) must be settled before any root install; a sheet statement does not close them, a passing harness and the owner's gate do.
- **Exact H10 strings** come from `sep/docs/h10/SHEET.md` as amended by `AMENDMENTS_R3.md` and the `ck_run.py` constants, read as UTF-8 (sheet 4, "How to run"), not from glyphs typed from memory.
- **Test mechanics** that are fragile (the `exec` split at `def main`, memory-pressure checks) are stated as deterministic invariants in the sheets; a suite fails loudly, never skips, when its guard does not match.

## Questions the owner must answer first (nothing is guessed in the sheets)
| Id | Sheet | Question | Coordinator's proposal (a proposal, not a ruling) | Owner |
|---|---|---|---|---|
| Q1 | 1 | `complete` after a callback body or record is lost to a CAUGHT error | false (a lost record already counts as dropped) | **ANSWERED 2026-12-21: proposal approved by the owner** |
| Q2 | 1 | Unit, scope and number of the total capture budget | bytes of the JSON as serialised, per task, B below the 8 MiB limit (8,388,608, Q6b) with margin (for example 6,000,000), checked as each record is added; on exhaustion the exhausting failure counts as a dropped record (like the 2000-record cap): `complete: false`, no `no_records_for_failed_task`, earlier records KEPT unchanged, later failures not captured, `task_stop` written as usual (agreed by spec R11, sheet 1 L14 and this row after an Opus agent check, 2026-12-21; "records emptied" was dropped because it saves nothing) | **ANSWERED 2026-12-21: proposal approved by the owner** |
| Q3 | 1 | E3: verification exception subtype (`javap` unavailable) and multi-cause exceptions | keep class-name strings only, no `getCauses` | **ANSWERED 2026-12-21: proposal approved by the owner** |
| Q3b | 1 | A statement for "a listener exception in the failure chain must not print a stop sentence" | yes, one case | **ANSWERED 2026-12-21: proposal approved by the owner** |
| Q4 | 1 | Thread-safety statement L15 | keep (cheap), unless the owner accepts "Gradle serialises the callbacks" (inferred by an agent from class-file strings) | **ANSWERED 2026-12-21: the owner approved the Opus agent's REPLACEMENT (one lock over the record list, both counters, the frame budgets and the R11 counter, including the root `afterSuite` read; a single-threaded case over the cap; one latch case)** |
| Q5 | 2 | How the stop value reaches `filter_results` | keyword `stop=None`, a dict with `task_stop` | **ANSWERED 2026-12-21: proposal agreed** |
| Q5b | 2 | Key name in the coordinator-only `record.json` | `task_stop` | **ANSWERED 2026-12-21: proposal agreed** |
| Q5c | 4 | Name and source of the expected-task input | keyword `expected_task=None`; the runner's `main` passes `:app:testDebugUnitTest` | **ANSWERED 2026-12-21: proposal agreed** |
| Q6 | 2 | How the "20 minutes" constant pin reads the listener | a text pin on the listener's one constant, as spec 11 says | **ANSWERED 2026-12-21: proposal agreed** |
| Q6b | 4 | R2: the aligned size limit | 8,000,000 in both | **ANSWERED 2026-12-21: the owner wants 8 MiB (8,388,608) in both, NOT the proposal** |
| Q7 | 4 | CONFIRMATION (not an open rule): R7 is already adopted in spec 12; do the pins of the old "used in order" rule get rewritten through sheet 4? | yes | **ANSWERED 2026-12-21: proposal accepted** |
| Q8 | 3 | Where the acceptance scripts live after the merge | `sep/`, as OD11 says (the exact folder) | **ANSWERED 2026-12-21: proposal accepted** (the subfolder naming is the coordinator's, not a ruling) |
| Q8b | 3 | Which INFO checks of `accept.py` are the "fail-open expectations" | owner names them | **ANSWERED 2026-12-21: "A only, plus the rule that a partial case taking the record path is FAIL"** (check A's OBSERVED-TEXT lines promoted; BG and J unchanged; reading of "A only" is the coordinator's) |
| Q9 | 3 | Missing listener file in a listener run | FAIL | **ANSWERED 2026-12-21: proposal accepted** |
| Q10 | 3 | A fake text shown on the structured path | FAIL | **ANSWERED 2026-12-21: proposal accepted** |

## Order of work after the owner answers
1. The owner reads the sheets and answers the questions (any change to a sentence needs a new approval).
2. Each approved sheet goes to a blind writer (boxed, or instruction-restricted with the owner's explicit word; the boxed tooling needs the owner's token file). The coordinator never edits a test to fit the code.
3. The port and merge into `~/toolchain` (spec section 7: the OD6 respelling, the H-1 respelling, an anchor recount, `mutate_h8.py` 13 of 13) and the code for the listener and the renderer, written from the spec by an agent that does not see the tests.
4. The mutation runs (boxed designer, bar of OD7), then the merged-tree CI.
5. The owner's root install, the J18 probe (Q12 reopens), the two live runs of OD9, and the owner's closure of H12.

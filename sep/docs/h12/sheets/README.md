# H12 sheets: DRAFTS for the owner (2026-12-21)

Four sheets drafted from `../H12_SPEC.md` revision 5 (approved as the basis for sheets). **None is approved. No blind writer was launched. Nothing was built, merged or installed.** Written by the coordinator; each sheet needs the owner's approval before a writer starts (spec status block; lessons 15.1 and 16.1 of the handoff: settle the statements before any agent starts, a gap is a question, not a choice).

| Sheet | Covers | Spec basis |
|---|---|---|
| `SHEET_1_LISTENER_HARNESS.md` | behavioural harness of the shipped listener (first, OD7.1): registration, config cache, timeout, file, `task_stop`, E3, caps, fault isolation, total budget, concurrency | 3, 11, 12 R10 R11 R15 R19 R22, 13 |
| `SHEET_2_RENDERER_TEST_DID_NOT_FINISH.md` | the four approved sentences, when they print, `task_stop` validation, rc 124, v2 compatibility | 11, 12 R13 R15 R16 R18 |
| `SHEET_3_ACCEPTANCE_EXPECTATIONS.md` | `accept_h10.py` (B-nested, the one R departure, path assertion) and `accept.py` (fail-open expectations) | 8 H-2, 11 OD7.2, 12 R4 R25 |
| `SHEET_4_COMPAT_AND_PATHS.md` | `test_h12_h10_compat.py`: I-1, the H10 rules on text, record and mixed paths, path invariants, duplicates, task check, copy-over | 8 H-3, 4, 5, 12 R1 R2 R3 R5 R7 R8 R9, 13 |

## Questions the owner must answer first (nothing is guessed in the sheets)
| Id | Sheet | Question | Coordinator's proposal (a proposal, not a ruling) |
|---|---|---|---|
| Q1 | 1 | `complete` after a callback body or record is lost to a CAUGHT error | false (a lost record already counts as dropped) |
| Q2 | 1 | Unit, scope and number of the total capture budget | UTF-8 bytes of the document, per task, below 8,000,000 with margin (for example 6,000,000), checked while building; on exhaustion `complete: false` and records emptied |
| Q3 | 1 | E3: verification exception subtype (`javap` unavailable) and multi-cause exceptions | keep class-name strings only, no `getCauses` |
| Q3b | 1 | A statement for "a listener exception in the failure chain must not print a stop sentence" | yes, one case |
| Q4 | 1 | Thread-safety statement L15 | keep (cheap), unless the owner accepts "Gradle serialises the callbacks" (inferred by an agent from class-file strings) |
| Q5 | 2 | How the stop value reaches `filter_results` | keyword `stop=None`, a dict with `task_stop` |
| Q5b | 2 | Key name in the coordinator-only `record.json` | `task_stop` |
| Q5c | 4 | Name and source of the expected-task input | keyword `expected_task=None`; the runner's `main` passes `:app:testDebugUnitTest` |
| Q6 | 2 | How the "20 minutes" constant pin reads the listener | a text pin on the listener's one constant, as spec 11 says |
| Q6b | 4 | R2: the aligned size limit | 8,000,000 in both |
| Q7 | 4 | R7's rule REPLACES the "used in order" rule | yes |
| Q9 | 3 | Where the acceptance scripts live after the merge | `sep/`, as OD11 says (the exact folder) |
| Q9b | 3 | Which INFO checks of `accept.py` are the "fail-open expectations" | owner names them |
| Q10 | 3 | Missing listener file in a listener run | FAIL |
| Q11 | 3 | A fake text shown on the structured path | FAIL |

## Order of work after the owner answers
1. The owner reads the sheets and answers the questions (any change to a sentence needs a new approval).
2. Each approved sheet goes to a blind writer (boxed, or instruction-restricted with the owner's explicit word; the boxed tooling needs the owner's token file). The coordinator never edits a test to fit the code.
3. The port and merge into `~/toolchain` (spec section 7: the OD6 respelling, the H-1 respelling, an anchor recount, `mutate_h8.py` 13 of 13) and the code for the listener and the renderer, written from the spec by an agent that does not see the tests.
4. The mutation runs (boxed designer, bar of OD7), then the merged-tree CI.
5. The owner's root install, the J18 probe (Q12 reopens), the two live runs of OD9, and the owner's closure of H12.

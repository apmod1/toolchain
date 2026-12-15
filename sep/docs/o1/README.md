# O1 evidence archive (2026-12-15)

Raw material behind decisions 13 to 16 of `../H11_DECISIONS.md`, copied from the session scratchpad (which a reboot or cleanup can clear) so the claims there can be re-checked.
The specification and the sheet are in `../O1_SPEC.md` and `../O1_SHEET.md`; the suites are `sep/test_o1_blind.py` (blind, 217 cases) and `sep/test_o1_followup.py` (targeted, written after the code).
All files here are copies; nothing was edited except where noted. Everything was produced offline in temporary folders, except `real-build/`, which ran through the wrapper as `ckrunner`.

## What is here

| Folder | Contents | What it shows |
|---|---|---|
| `writer/` | `NOTES.md` (the blind writer's coverage, accepted gaps and assumptions); `SHEET.rev5_previous.md` (the sheet before the amendments); `test_o1_blind.rev1_before_amendment.py` (the suite as first written, 226 cases); `run1` to `run5` (outputs of the suite against: today's runner before O1 103/226; the first prototype 184/226; today's runner 124/217; the prototype 217/217; the second implementation 217/217) | The blind suite can fail (it fails 93 to 123 cases on the old runner, in the T1, T2b, T3, T8, T9 and T10 groups) and agrees with two independently written implementations. `run2` is the run that exposed the two sheet defects (T6 harness, workspace `archive_paths`); both were fixed in the sheet, in the sheet's own terms, and applied by the writer (`../H11_DECISIONS.md` decision 14). |
| `agent-prompts/` | The text of the four instructions (copied from the session transcript, not from a stored file): the blind test writer (1), the reference prototype agent (2), the amendment message to the writer (3), the second code agent (4) | The audit trail for "the agent never saw the code": the folders each agent was given, the forbidden paths, what it could run. Instruction-restricted general-purpose subagents, NOT boxed (the weaker form of blindness the owner accepted for this work). Archived on 2026-12-15 after a first attempt to write them was denied by the permission check; the owner then asked for a retry. Reconstructed from the session text; the wording is the same as sent. |
| `prototype/` | `REPORT.md` and `proto.diff` of the first reference implementation (agent given the spec only) | The first independent implementation. Not applied. |
| `code-agent/` | `REPORT.md` and `code.diff` of the second implementation (agent given the spec only, blind to the prototype and the suite) | **This one was applied** to `sep/runner/ck_run.py` (commit `94038d5`). The two diffs are nearly line for line the same; they are NOT independent on the keep list and the wording, which both took from the spec. |
| `experiments-withdrawn/` | The coordinator's experimental copies of the suite with the T6 harness and the workspace paths changed, and their outputs (`vs_*.out`: 226/226 on the prototype); two throwaway check scripts (`t6_followup_check_throwaway.py`, `nits_check_throwaway.py`) | **Withdrawn evidence.** The first two files were tuned after reading the prototype's failures and confirmed against that same prototype, which the owner called monkeypatching and the advisor called circular. Their 226/226 is not evidence. Kept as the record of what was tried and discarded. The two throwaway scripts are the origin of `sep/test_o1_followup.py`. |
| `real-build/` | Three runs through the runner as `ckrunner` at revision 747ed8f (outputs, raw build logs, `record.json`, the result XML of the passing run) and the text of the throwaway smoke test | Run 1: `ck-test test SealedBlobEqualityTest` builds, 0 tests (EXPECTED since H8: the class is hidden from `ck-test`). Run 2: the smoke test FAILED on a half-written Gradle transform folder in the runner's Gradle home (`raw_build_log_FAILED.log`), unrelated to O1; the owner removed the folder with sudo. Run 3: PASSED, 2 tests, 0 failed (`run3_TEST-O1ReducedTreeSmokeTest.xml`). |
| `regression/` | `run_all.sh` (the sequential regression run of every suite that imports `ck_run.py`, plus `mutate_h8`) and the output files of its last run | The regression net on the final code. In `run_all.sh` the scratchpad paths were replaced by `$OUT` (an output folder) and `$BASE89` (an extract of `git archive 89e7887 sep`, the pre-H10 baseline for the deep suite); set both before use. |

## NOT archived

- The full scratch work trees (`o1-writer/`, `o1-proto/`, `o1-code/`; about 2 MB each of copied sources) are not archived; the diffs and reports are.
- Raw transcripts of the agents.

## Facts to keep in mind when reading these files

- A "FAIL" in `writer/run1` to `run3` is expected where it is against the old runner: that is the suite discriminating.
- `writer/run2` (184/226, prototype): the 42 failures were 6 T6 harness cases and 36 cases with workspace-build prep failures; not prototype faults.
- The suite file in `writer/` that is called `rev1_before_amendment` is the 226-case version; the committed `sep/test_o1_blind.py` is the 217-case version (T6 cases removed, extended `archive_paths` for revisions without `app/src/test`).
- Sizes: this folder is about 0.5 MB.

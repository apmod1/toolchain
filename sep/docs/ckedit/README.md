# ckedit fixes evidence archive (2026-12-18)

Raw material behind `../CKEDIT_FIXES_SPEC.md`, copied from the work folder `~/ckedit-tests-2026-12-17/` (outside git) and from session scratchpads (which a reboot or cleanup can clear) so the claims there can be re-checked.
The sheets are `../CKEDIT_SHEET.md` and `../CKEDIT_SHEET_AMENDMENT1.md`; the code is `sep/ck_edit_server.py`; the suites are `sep/test_ck_edit_fixes.py` (blind, 60 cases) and the older `sep/test_ck_edit.py` (89); the mutation scripts are `sep/mutate_ck_edit_fixes.py` and `sep/mutate_ck_edit.py`.
All files here are copies; nothing was edited except where noted (redactions below; the archived work-folder texts still mention `~/ckedit-tests-2026-12-17/` and scratchpad paths, which no longer matter).

## What is here

| Folder | Contents | What it shows |
|---|---|---|
| `writer-round1/` | `WRITER_PROMPT.md` (the brief of the blind test writer, instruction-restricted), `WRITER_NOTES.md` (its coverage and assumptions; written before the sheet was approved, so it still says the sheet is a draft), `test_ck_edit_fixes.ORIGINAL_30.py` (the 30-case suite as delivered), `run-current.txt` (the first draft of the suite) and `run-current2.txt` (the final 30 cases), both against the UNCHANGED server: 18/30, the same 12 failing cases from three defects, `reference_test_ck_edit.py` (a copy of the old suite given to the writer as a style reference) | The first blind suite and how it discriminated the old server |
| `candidate/` | `ck_edit_server.CANDIDATE.py` (the blind code agent's server; byte-identical to the installed one), `CODE_AGENT_PROMPT.md`, `CODE_AGENT_NOTES.md`, `ANCHORS.txt` (the anchors it kept so the old mutation script still compiles), `run-fixed.txt` (30/30), `run-old-fixed.txt` (89/89), `run-mutate-old-fixed.txt` (22/22), `SHA256SUMS`, `copydir.txt` | The candidate before installation, with the runs made on a copy |
| `previous-server/` | `ck_edit_server.2026-12-07.py` (the server before the fixes; sha256 starts `cf955585714d`) | The rollback copy. `~/ck-edit-rollback/` holds only the 2026-12-07 agent files, hook and roles, not this |
| `mutants/` | `MUTANTS.json` (the blind designer's 30 mutants), `gen.py` (its generator; the auto-mode check refused to run it as a tool call and the owner ran it with `!` at about 17:49 UTC on 2026-12-18), `DESIGNER_PROMPT.md`, `STATEMENTS.md` (the coordinator's summary of the behaviour, given to the designer), `EXISTING_MUTANTS.txt` (the 22 older mutants, not to be repeated), `DESIGNER_README.md` | The mutant list and what the designer was given and told |
| `mutants/survivors/` | `SURVIVORS_PROMPT.md`, `SURVIVORS.json` (the 14 survivors of run 1 as shown to the designer), `SURVIVORS_REPORT.md` (11 WITNESS, 2 EQUIVALENT, 1 UNCLEAR; every witness run on both versions), `audit_designer.py` and `audit_output.txt` (the coordinator's audit of the designer's tool log: 13 timestamped calls, all inside its folder; the file's own count of 16 includes two duplicate entries and the hand-back) | The designer's classification, and the check that it stayed blind |
| `amendment-writer/` | `WRITER_PROMPT.md` and `AMENDMENT1_FOR_WRITER.md` (what the second-round writer saw: requirement text only, no mutant ids, no provenance notes), `writer-copy-vs-approved.diff` (what was removed), `NOTES_AMENDMENT1.md` (the writer's notes), `audit_writer.py` and `audit_output.txt` (the coordinator's audit of its tool log), `run-amended60-cand.txt` (60/60 on the candidate), `run-amended60-live.txt` (35/60 on the unchanged server) | How Amendment 1 became 30 more cases, and the first numbers reported |
| `runs/` | `mutate-fixes-run1.txt` and `run2` (30-case suite: 14 survivors, identical verdicts), `run3` and `run4` (60-case suite: 4 survivors, identical verdicts), `mutate-fixes-installed.txt` (against the installed server), `mutate-fixes-repo-defaults-run.txt` (the repo script with its default paths), `run-old-installed.txt`, `run-amended60-installed.txt`, `run-mutate-old-installed.txt` | Every mutation and suite run on the final code |
| `advisor-reviews/` | Four files: the advisor's reviews of the mutant list, of the sheet amendment, of the K10/K11 timing, and of the K8 change | The advisor's advice and what was done with it. The advisor's answers are not stored as files: these are the COORDINATOR'S TRANSCRIPTIONS from the session transcript |
| `k8/` | `agents-before-K8/` (the four installed agent files as they were before the reinstall, from the owner's backup), `lint_mutation_driver.py` (the driver of the lint mutation check) | The K8 rollback copies and the check of the lint change |
| `live-check/` | For each of the two live hook check runs of 2026-12-18 (`run1-after-K8`, `run2-after-server`): the 46 new hook-log lines (REDACTED, see below), `rc.txt`, `agents.json`, and the sha256 of the unredacted log lines | The only evidence that counts for the check (the hook log) |
| `history/` | `ck-edit-proposal-PLAN.2026-12-07.md` (the plan of the original ckedit build, the 12-07 install) | Where the server came from |

## Reading notes (added after the fact check of 2026-12-19)
- `candidate/SHA256SUMS` uses the work-folder names: map `NOTES.md` to `CODE_AGENT_NOTES.md`, `PROMPT.md` to `CODE_AGENT_PROMPT.md` and `ck_edit_server.py` to `ck_edit_server.CANDIDATE.py` (the hashes match the renamed files); `sha256sum -c` there reports three files missing for that reason only.
- `mutants/STATEMENTS.md` is the coordinator's summary given to the designer and is partly stale: it says non-JSON lines get no reply as if that were required; the sheets only require that the server keeps answering (see `../CKEDIT_FIXES_SPEC.md` section 3).
- The docstring of `sep/test_ck_edit_fixes.py` still says "SHEET.md: E2a-E2d, E3a-E3b, E4"; the file is the reviewed, approved suite and was left byte-identical on purpose.
- Line ranges of the live-check logs: the first run is log lines 173 to 218, the second 219 to 264 (46 each).

## NOT archived, on purpose
- The agents' raw outputs and task texts of the two live checks (`out_*.txt`, `task_*.txt`): they name hidden tests; the procedure and the counts are in `../LIVE_HOOK_CHECK.md`.
- Full agent transcripts, agent scratch work trees (`ckedit-writer`, `ckedit-code`, `ckedit-mutant`, `ckm_helper`), the owner's terminal sessions.
- The J18/Q12 fact-check material of the same day (it belongs to `../H11_DECISIONS.md` decision 52 and `../O3_SPEC.md`, not to ckedit).

## Redactions
Only a hidden test name was changed: one hidden test class name (see the unredacted originals in the work folder) is `<hidden-test-1>` in `live-check/*/role_hook_new_lines.REDACTED.txt`. Original sha256 of the unredacted files: `live-check/run1-after-K8/ORIGINAL_log_sha256.txt` (`0e439888...`), `live-check/run2-after-server/ORIGINAL_log_sha256.txt` (`a7421ec5...`); the originals are in `~/ck-live-check-2026-12-18/`. The class name `RobolectricSecurityTestSupport` (a shared test helper) is left in `k8/agents-before-K8/ck-test.md` and `writer-round1/reference_test_ck_edit.py`: both are copies of files already committed (`briefs/agents/ck-test.md`, `test_ck_edit.py`).

## Facts to keep in mind when reading these files
- A "FAIL" in `run-current*.txt` and `amendment-writer/run-amended60-live.txt` is expected: the suite is running against the OLD server and discriminating.
- The blind writers and designers were instruction-restricted general-purpose subagents, NOT boxed agents (a weaker form of blindness). Only the survivors designer and the second-round writer had their tool logs audited; the round-1 writer, the code agent and the first designer were not.
- The owner's own review is the check on the suites and the script; the new suite's E6 to E8 pin the candidate's current behaviour by construction.
- Sizes: this folder is well under 1 MB.

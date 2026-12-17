# O3 evidence archive (Phase A: 2026-12-16; Phases B and C and the 2026-12-17 records added 2026-12-17)

**Status.** A record, not installed code. The O3 launcher is installed and active, the production grant table is approved and the commit gate has passed (`../H11_DECISIONS.md` decisions 22 to 50; gate commit `f6b6279`). What remains open is listed in decision 50. The production source and table are in `../../testjvm/`, not here. H11 stays open for O2 (decision 50: O2 with A3/H3). Files in the folders below are copies as of 2026-12-17, apart from the redactions listed below: a `README.md`, note or header comment inside them may describe an earlier day, not today.

| Folder | What it holds |
|---|---|
| `tooling/` | the O3 copy of the boxed-agent driver (`iso.py`), proxy and bridge, and its change list. Copy under `~` to run it; never put a token in the repository |
| `prompts/` | the three briefs and the two resume prompts |
| `reports/` | each boxed agent's final report, and the designer's `SURVIVORS.md` |
| `source/` | `ck_testjvm.c` (the version the owner reviewed) and the default header (placeholder paths, NOT the production table) |
| `suite/` | the revision 6 suite (108 cases), the revision 5 suite, the writer's `QUESTIONS.md` (the writer deleted an answered item and renumbered) |
| `mutants/` | the designer's 95 mutants |
| `results/` | the first run and the local mutation summaries (revision 5 suite) |
| `ci/` | the GitHub Actions artifacts and job logs as the owner downloaded them, the summary, and the checksum list `SHA256SUMS` |
| `phaseB/` | the Phase B drafts, `check_table.py`, and two fix folders with `.orig` rollback copies. `ck_grants.production.h` is no longer the draft: it was synced to the approved installed header on 2026-12-17 (decision 48); `table.diff` and `check_output.txt` date from the drafting. In `fix-perfdata/` the wrapper change (`ck-run-gradle`) was rejected and never installed; the init-script route was used (decisions 40 and 41). `fix-tmp/` was installed (decision 38), although its `NOTES.md` says it was not. The current runner files are `../../../redirect-build.init.gradle`, `../../../sb_build.sh` and `../../ckrunner/ck-run-gradle` |
| `phaseC/` | `PHASE_C_INSTALL.md` (install, live checks E1 to E13, rollback; the only record of the fake Java home setup), the experiment scripts in `exp/`, run logs, the three trace reports, regression outputs, and the probe test as `ReachProbeTest.kt.txt` (sha256 `d49832097295c8ef...`, including the owner-approved `/bin/cat` fix) |
| `records-2026-12-17/` | the two fact-check prompts, evidence and reports (the reports describe documents as they stood when checked), the amendments proposed on 12-16 (headed NOT APPLIED; they were later recorded, edited, as decisions 22 to 28), the `/dev` `/proc` `/sys` summary and its script, and the five regression outputs run before commit `f6b6279`, with their `summary` file |

`ci/SHA256SUMS` was made over the original folder `~/ck-o3-iso/ci/`, which also holds the extracted per-run output files (the same content as inside the artifact zip). The extracted files are not copied here, and the summary it lists as `summary/summarize.txt` is `ci/summarize.txt` here.

## Not archived, on purpose

The login token, agent home folders, proxy logs, full agent transcripts, work folders (including the designer's mutant generator `tools/gen.py`, which `reports/final_design.md` mentions), the local mutation run scripts and its per-mutant output.

From Phases B and C, files that name hidden tests stay out of git: the per-test listings (`*.tests`), the `.counts` files of every run except the control (they name the hygiene test methods; the totals are in `../H11_DECISIONS.md`), and the logs `e4-restricted`, `e9b`, `e13b`, `restricted` and `trace`. `phaseC/control.counts` is archived. Their sha256 file hashes are in `EXCLUDED.sha256`; the originals are in `~/ck-o3-iso/phaseC/`.

## Redactions

Only hidden test names were changed. Original sha256 (file hash), then the file and the change:

| Original | File | Change |
|---|---|---|
| `c95fa2e0...4c5211` | `phaseC/PHASE_C_INSTALL.md` | one test class name in the tamper command is `<one-test-class>` |
| `2897c720...c0ded1` | `phaseC/e12-report.txt` | two test names in the `rename` lines are `<redacted-test-1>` and `<redacted-test-2>` |
| `e07c76b4...4bb9bc4` | `phaseC/e12b-report.txt` | the same |
| `7db2fd2c...72543f` | `phaseC/trace-report.txt` | the same |
| `b9039a1d...555d5d` | `phaseC/regression/test_ck_run.out` and `records-2026-12-17/final-regression/test_ck_run.out` (identical originals) | one test file name is `<redacted-test>` |

The class name `ProductionSourceHygieneTest` is left in: the specification already names it. One other file name from the app's test source tree, not a `*Test` name and already present in committed toolchain files, is also left in `test_ck_run.out`. The check was a text search for the test file names and test method names of the app revision `747ed8f`; a name written some other way would not be found.

# O3 Phase A: evidence archive (2026-12-16)

**Update 2026-12-17:** the status paragraph below is the 2026-12-16 state. Since then the launcher was installed, the grant table approved and the commit gate passed; the production source and table are in `../../testjvm/` (`../H11_DECISIONS.md` decisions 29 to 50).

**Status.** A record, not installed code. The launcher is not installed; the production grant table in `source/ck_grants.h` is NOT approved (its paths are placeholders). The commit gate of the plan (spec, sheet, suite, code and records as one commit after the live steps) has not been passed; the owner asked for this archive before it. The owner has not declared Phase A closed (open: writer questions, mutant m78). Record: `../H11_DECISIONS.md` decisions 22 to 28.

| Folder | What it holds |
|---|---|
| `tooling/` | the O3 copy of the boxed-agent driver (`iso.py`), proxy and bridge, and its change list. Copy under `~` to run it; never put a token in the repository |
| `prompts/` | the three briefs and the two resume prompts |
| `reports/` | each boxed agent's final report, and the designer's `SURVIVORS.md` |
| `source/` | `ck_testjvm.c` (the version the owner reviewed) and the default header |
| `suite/` | the revision 6 suite (108 cases), the revision 5 suite, the writer's `QUESTIONS.md` (the writer deleted an answered item and renumbered) |
| `mutants/` | the designer's 95 mutants |
| `results/` | the first run and the local mutation summaries (revision 5 suite) |
| `ci/` | the GitHub Actions artifacts and job logs as the owner downloaded them, the summary, and the checksum list `SHA256SUMS` |

`ci/SHA256SUMS` was made over the original folder `~/ck-o3-iso/ci/`, which also holds the extracted per-run output files (the same content as inside the artifact zip). The extracted files are not copied here.

Not archived, on purpose: the login token, agent home folders, proxy logs, full agent transcripts, work folders, and the per-mutant output of the local run.

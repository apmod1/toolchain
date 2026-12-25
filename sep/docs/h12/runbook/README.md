# H12 landing runbook (DRAFT, not approved, nothing in it has been run)

One file, `LANDING_RUNBOOK_DRAFT.md`, whose git history holds the versions: each commit is one version (v1 to v5), together with that version's changelog (`CHANGELOG_vN.md`, from v2 on). `git log --follow` and `git diff <commit>^ <commit>` show what each round changed.

Provenance: v1 by a Sonnet agent (medium effort) from the plan (Phase 4), the H12 spec (sections 7, 8, 11, 12, 13) and the O3 install procedure; v2 to v5 by the same agent applying the corrections of independent Opus verifiers (their reports, verbatim and labelled model output, are in `../advisor/RUNBOOK_*.md`); the v5 fix (a mode-600 file that makes an owner `cp -r` fail, so the copy is `sudo cp -a` plus `sudo chown`) was found by the coordinator with `stat` on the live disk. The owner runs every root step; section 12 of the runbook lists the rulings only the owner can make. v5 has not had a fifth independent verification.

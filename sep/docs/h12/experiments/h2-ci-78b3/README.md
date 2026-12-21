# CI run for ci/structured-h12 78b9a1d (read 2026-12-21)

Artifacts as received (the zips are NOT in git; sha256 of the files):

```
96f97c0e698f15f68bf75224d20b45cec44c34bc6be991f490e9b15c9f02b038  c0ac1604-structured-h12.zip
89c7feb8d056dbb623e3608424c46ee0af6c868069e4fe5eec0998b2b3070f25  47215753-h10real-h12.zip
```

- `h10real/` = artifact `h10real-h12` (job `h10real`): real Gradle 9.3.1, the H10 acceptance (`accept_h10.py`, unchanged from `ci/mutation-h10c` 0ecffad) on the synthetic project, WITHOUT the listener (`h10real-plain/`, the control) and WITH it (`h10real-init/`, including `ck-failures.json`). The binary Gradle result folders were left out. Result: control all PASS (B-nested INFO, fake text shows); with the listener R FAIL on one case (TraceShapeTest.causeTypeWithoutPackage, OD3 difference (a)), B-nested INFO with no fake text. See the H-2 row of `sep/docs/h12/H12_SPEC.md`.
- `structured/` = artifact `structured-h12` (job `structured`, re-run by the same push): `accept/` (accept.json and accept.md: 322 PASS, 25 INFO, 0 FAIL), the inputs and the nine suite logs, the cycle probe. The 26 MB of per-task result folders (`results-init`, `results-plain`) were left out.
- The renderer of that run is the BRANCH's (`sep/runner/ck_run.py`, sha256 in `structured/inputs.md`), not a merged one.
- Of the 15 `scripts/ci/h10real/` files copied from `ci/mutation-h10c` `0ecffad`, 14 are byte-identical; `run_project.sh` gained 6 lines (the optional `CK_INIT_SCRIPT` switch). The commit subject says "unchanged"; the workflow comment says so correctly.
- **Gradle 10 deprecation notice (found 2026-12-21 by a review of the archive):** both runs WITH the listener print "Deprecated Gradle features were used in this build, making it incompatible with Gradle 10." (`h10real/h10real-init/gradle.log` line 151; `structured/cycle-probe/gradle.log` line 26); the plain control run (`h10real/h10real-plain/gradle.log`) does not. The runs did not use `--warning-mode all`, so the feature is not named; the listener API is the likely cause [inferred]. The directory name keeps `78b3` (the commit is `78b9a1d`).

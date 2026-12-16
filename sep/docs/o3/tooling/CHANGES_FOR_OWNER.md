# iso.py adapted for O3 (gate 2): changes against `sep/isolation/iso.py`, for the owner to read

Not run yet. Nothing has launched. Copy of the H10 tooling; `bridge.py`, `bridge_pump.py`, `proxy.py` are unchanged.

1. **Inputs.** Removed the H10 revision `9543e08`, `git archive` of `sep/`, `STRIP_FILES`, the H10 drafts and blind suites. Each role gets only committed documents (`git show HEAD:`; refused if the working tree differs): writer = `O3_SPEC.md` + `O3_SHEET.md` + brief; implementer = `O3_SPEC.md` + brief + empty `src/` (no sheet); designer = spec + the frozen source + brief (no sheet, no tests). No `sep/` code and nothing under `h11_experiment/` or `spec-drafter-prototypes/` enters any box.
2. **Roles.** `test`, `code`, `design` (the `jvm` role and the stale scratchpad path are gone). Briefs are `BRIEF_TEST.md`, `BRIEF_CODE.md`, `BRIEF_DESIGN.md` here; they are the record of what "blind" meant.
3. **Gate in code.** `run test` refuses unless `--sheet-approved <sha256 of the sheet>` matches; quote it only after you have read that file. `freeze` records the sha256 of the implementer's source; `prepare-design` refuses if it changed.
4. **Executor.** `execute FILE [--src DIR]` runs the writer's single `test_o3_blind.py` in a no-network box (loopback brought up, tmpfs `/tmp`, source read-only at `/src`, `O3_SRC=/src`); gcc comes from the read-only `/usr`. Output lines that equal a source line (8+ characters) are withheld. The suite compiles the launcher itself and builds its own injector. The same call with `--src` runs a mutant.
5. **Probe.** Role-specific wall checks; added forbidden material (`proto.c`, `inject.c`, `grants.h`, `gen_grants.py`, `h11_experiment`, `o3-exp`, `ck-h11-draft`, amendments folder); the writer's box must not see `ck_testjvm.c`, the other two must not see the sheet or tests. The stale port is replaced by the host's live loopback ports.
6. **`smoke`** (gate 3): compiles and runs a harmless C program in the executor box and checks loopback works, outside is blocked and Landlock answers.

Not changed (limits as in H10): the scrub is line based, enough for accidents and not for a hostile agent; `bypassPermissions` in the box; the token is in the process environment of the box.

Before use I need: your OK to run `probe` and `smoke` (no token needed), the sheet read, and the token.

# ckedit fixes: mutant list (archived 2026-12-18)

Status (updated 2026-12-18): list by a blind mutant designer, advisor-reviewed (mechanical soundness and the points below), RUN by the coordinator with the owner's ruling "run both suites against each mutant": `../mutate_ck_edit_fixes.py`, results `../mutate-fixes-run1.txt` to `run4.txt`. The 14 survivors of the first run were classified by the designer (`survivors/`); the owner ruled all gaps into a sheet amendment (`../SHEET_AMENDMENT1.md`), applied by a blind writer. Final state: 26 of 30 caught, 4 survive (M01 review item, M03 unresolved, M12 and M26 accepted as equivalent). The text below is the state before the first run, kept as written; where it says a decision or a script is open, this status wins.

## What is here (checksums in SHA256SUMS)
- `MUTANTS.json`: 30 mutants (M01 to M30), produced by `gen.py` from the designer's definitions.
- `gen.py`: the designer's helper. It reads `ck_edit_server.py` (a copy of `fixed-candidate/ck_edit_server.py`; `cmp` equal), counts each anchor, compile-checks each mutated source (nothing is executed) and writes `MUTANTS.json`. Its input path and output path are hard-coded to a session scratchpad folder of 2026-12-18 that a reboot may clear.
- `PROMPT.md`, `STATEMENTS.md`, `EXISTING_MUTANTS.txt`: what the designer was given (the 22 existing mutants of `mutate_ck_edit.py`).

## How it was produced
The auto-mode check denied running `gen.py` as a tool call. The owner ran it themselves with the `!` prefix at about 17:49 UTC on 2026-12-18 (mtime of `MUTANTS.json`). The coordinator then re-checked the result independently: 30 mutants, every `old` text occurs exactly once in the candidate, every mutated source compiles.

## Gaps between this list and the plan (section 5), for the owner to rule on
- Plan names: "read cap removed" = M01; "read cap off by one" = M02; "fallocate removed" = M03; "params not checked" = M23; "loaded through import (.pyc)" = M27 and M28.
- "second path check removed" has NO mutant: K3 (the second path check) is a review item and was never built, so the candidate has nothing to remove.
- M02: the plan calls "read cap off by one" an EXPECTED SURVIVOR (K1 is a review item, no test). The designer gives a concrete witness: a file of exactly 2,000,000 bytes is edited by the original and refused by the mutant. The handoff (item 36) lists that boundary as untested. If M02 survives it is either an expected survivor (plan) or a missing test case (designer's witness). Both labels stand; the owner rules.
- M20 and M21 (K7) will probably survive: the approved sheet has no K7 test. Any new test goes through a sheet change the owner approves first.
- The designer's own "likely equivalent" labels (not the coordinator's): M01, M03, M12, M16, M26.
- "general" mutants (M11 to M19, M29, M30) are not duplicates of the 22 existing ones (checked against `EXISTING_MUTANTS.txt`), but they target behaviour that the OLD suite `test_ck_edit.py` covers. The plan says the new script runs only `test_ck_edit_fixes.py`, so many would survive for reasons unrelated to the fixes. Open owner question: (a) run both suites per mutant, (b) keep only the K-tagged mutants, or (c) keep everything and accept the general survivors as expected.

## Requirements for the script (advisor, when it is written)
Unmutated control first (30 of 30, zero NOTRUN, else abort); a fresh scratch copy per mutant with `SEP_UNDER_TEST` set and a timeout; anchors checked exactly once at build time; delete the copy's `__pycache__` afterwards (M27 and M28 write there); never point it at the live root-owned server or the real `roles.json`; mutant list shown to the owner before any run.

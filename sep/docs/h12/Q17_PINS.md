# S6-Q17: an exception in `test_handoff.py` or `test_ck_structured.py` becomes a failed case (APPROVED, landed)

Status: **APPROVED by the owner on 2026-12-29 and landed.** An independent re-check (Opus) on the same day found nothing required; its corrections to this table are applied below. The owner approved knowing that the two mutants of A2 go from unclear to killed. Basis: owner rulings S6-Q17 (2026-12-28) and D6 (2026-12-25); rules H1 and H4 of `sheets/SHEET_6_LIMITS.md`; anomaly A2 of the mutation run report of 2026-12-25. The change is `change.diff`, made on `93d9518`. "Old" line numbers are of the two files at `93d9518`; "new" ones are of the files after the change. They must be re-checked if either file moves before landing.

| file | sha256 before | sha256 after |
|---|---|---|
| `sep/test_handoff.py` | `21a3ae578a9bfd97f4610236290f293eb23c66f3c5925f6a0385888854326e1c` | `a809f5c88574ee970dde2aa0677d1ef9de06ea846d7f70bfcbeea9dba2403abe` |
| `sep/test_ck_structured.py` | `05c37a24647d77cb5e4473b28eed3f8934e1e6e4b2137acde43d363bdc0a4566` | `b6d83d374b55817489d891188f82c17f59d9367708e9e01d963b5dd91789c179` |

## How it works

- The condition and the note of every case are now callables (`lambda:` in front of the old text). `case()` calls the condition under a guard of its own, and calls the note only when the case failed.
- Set-up and calls of the code under test stand in `with step():`. If a step raises, every case up to the next step is a FAIL that names the exception and the line of the step. The condition of such a case is not evaluated. This matters: after a swallowed exception at old line 78 of `test_handoff.py`, line 79 would read the `bad` left by the FIFO case, which has the expected value, and would pass.
- `with step(more=True):` is a step that uses results of the step before it, so an exception of that one still counts.
- `with step(): pass` stands before a case that has no step of its own and does not use the step above it.
- No case stands inside a step, so an exception cannot skip a case. There is no catch-all around the suite. `KeyboardInterrupt` still stops it.

## The changes

| # | File, old line | Old | New | Why |
|---|---|---|---|---|
| 1 | handoff `:12-13`; structured `:14-15` | `case(name, ok, note="")` takes values that were already computed | the helpers `failed_step`, `raised`, `step` and the guarded `case` (new `:12-33` and `:14-35`; the two copies differ only in the length of the note, 300 and 600 characters, as before) | H1 |
| 2 | same | `FAIL  <name>  <note>`, a note may hold line breaks | `FAIL  <name> -- <detail>`, further lines of the detail are indented. PASS lines are unchanged. | H4. The mutation runner cuts the case name at ` -- ` and counts every line that starts with `FAIL`; a note holding a printed report could add lines to that count. |
| 3 | every `case(...)`: 46 calls in handoff, 151 in structured | `case("...", <condition>, <note>)` | `case("...", lambda: <condition>, lambda: <note>)`; name and condition unchanged; note text unchanged except the one in row 6 | H1 |
| 4 | the set-up lines before the cases: 34 steps in handoff, 82 in structured (new lines listed below) | bare statements | the same statements in `with step():` (or `more=True`) | H1; H5 in effect |
| 5 | handoff before `:106`, `:177`; structured before `:218`, `:328`, `:427`, `:456`, `:513`, `:520` | none | `with step(): pass` | keeps an exception of an unrelated step out of these cases |
| 6 | handoff `:20-23` | `except ImportError`: `H = None`, one FAIL, and the 32 cases under `if H:` are skipped while TOTAL is still printed (21 cases). Any other exception stops the suite. | `except (Exception, SystemExit)`: `H` is an object of the new class `Unusable`, whose every use raises the reason, so the 32 cases run and fail by name | H1, H4 (Y is the number of planned cases). The extra case `handoff module imports` existed before and is kept; it is printed only when the import fails, so the total is then 53. The note of that case also changes from `e` to `raised(e)`: it adds the exception type and cuts the message at 300 characters. |
| 7 | handoff `:185` | `B = ...; os.makedirs(...)` on one line | `B = ...` stands before the step | the loop at old `:198` needs `B` for its case list |
| 8 | structured `:19` | `ns = {...}; exec(...)` on one line | `ns = {...}` stands alone; the `exec` is a step | a `ck_run.py` that does not load must not stop the suite |
| 9 | structured `:230` (`fb`) | `run_case(..., obj, ...)` | `run_case(..., obj() if callable(obj) else obj, ...)` | lets row 11 build its argument inside the guard |
| 10 | structured `:269` | `ns["SF_MAX_BYTES"]` | `ns.get("SF_MAX_BYTES")` | a missing constant stopped the suite; the pin at old `:456` still fails for it |
| 11 | structured `:508`, `:509` | `obj=with_line(S["SF_MAX_LINE"] ...)` | `obj=lambda: with_line(S["SF_MAX_LINE"] ...)` | same, for `SF_MAX_LINE` |
| 12 | structured `:510`, `:512` | `for l in (S["SF_MAX_LINE"], ...)`, name with `%d` | `S.get("SF_MAX_LINE")`, name with `%s` | same. The names are the same for every number; if the constant is missing the name says `None` and the case fails. |

New lines of the steps (row 4):

- handoff, `step()`: 51-57, 62-65, 70-73, 75-77, 80-83, 85-87, 91-93, 98-100, 102-104, 106-108, 110-112, 114-116, 120-122, 126-128, 130-132, 134-136, 138-140, 142-144, 151-157, 161, 166-170, 186-190, 194-200, 203-206, 229, 234, 246, 249, 251; `step(more=True)`: 67, 118, 124, 163, 235-243.
- structured, `step()`: 38, 143, 147, 157-159, 163, 171, 175, 187, 190, 192, 194, 198, 200, 202, 204, 208, 210, 212, 221, 224, 226, 231, 233, 236, 239, 254-256, 277-279, 304, 308, 312, 317, 319, 322, 327, 330, 332, 337, 340-342, 346-349, 351, 373-378, 380-382, 385-389, 426, 431, 441-447, 456, 458, 467, 480, 483, 487, 492, 498, 502, 507-510, 513, 516, 518, 520, 523, 525-527, 529, 531, 536, 548, 556, 568, 572, 575, 589-592, 598-600, 611, 632-634, 691-693; `step(more=True)`: 40, 150, 215-217, 435, 602, 604, 606.

## Checked (2026-12-29, in a scratch clone; logs in `logs/`)

- **Unmodified programs:** both suites print exactly the same bytes before and after: 52 of 52 and 209 of 209, no stderr.
- **No expectation changed:** with the lambdas and the steps taken out again, the syntax tree of each new file equals that of the old file except for rows 1, 2 and 6 to 12 (`astcheck_*.txt`). No case stands inside a step and every condition is a callable.
- **`copy_fifo_or_device_read`** (`test_handoff`): the old suite stops with `IsADirectoryError` and no TOTAL; the new one reaches `TOTAL passed 46 / 52` with 6 named failures. On this machine the old suite already stops at old line 32, not 78, because `/tmp` is a tmpfs, where the folder `TEST-dir.xml` is smaller than the 1000 byte cap. With 100 files put into that folder (scratch copies only) the old suite gives the three FAIL lines and the crash at line 78 of A2; the new one gives `TOTAL passed 48 / 52`, the same three failures and `ck-failures.json: a folder of that name is rejected`.
- **`reason_paths_structured_only`** (`test_ck_structured`): the old suite prints 26 FAIL lines and stops with `IndexError`; the new one reaches `TOTAL passed 138 / 209` with 71 named failures.
- The other two pairings of these mutants and suites pass before and after. In all four runs of the new suites the list of case names equals the list on the unmodified programs.
- **The mutation runner's own `run_suite()`** reads the old suites on these mutants as `INVALID_INFRA` and the new ones as `FAILED` with the case names (`runner_view.txt`).
- **An exception at the start of every step, one at a time** (34 and 82 steps; an exception later in a step was tried by the re-check for all handoff steps and 17 structured ones): every run reaches TOTAL with 52 or 209 cases, at least one FAIL and no stderr, and no case that depends on the failed step passes. In two of the 116 runs (the load of `ck_run.py`) one name differs, see row 12.
- **Other faults:** `copy_results` or `filter_results` always raises; `ck_run.py` raises or calls `sys.exit(0)` before `main`; `handoff.py` cannot be imported; `SF_MAX_LINE` or `SF_MAX_BYTES` is missing. The suite that uses the broken program reaches TOTAL with named failures each time. With `sys.exit(0)` in `ck_run.py` the old `test_ck_structured.py` ended with exit status 0 and no output.
- `test_h12_report_line.py` on the changed tree: 92 of 92, its R24 case included.
- `mutate_handoff.py` on the changed tree: 23 of 24, the number recorded for the old suite in `run_suites.sh`; the survivor is `no per-file cap`, which its header expects.

## What remains (new line numbers)

- **Still unguarded, own data only (by reading, not tested):** these module-level lines run only the suite's own helpers on a temp folder, a checked-in fixture or data written in the suite, so a fault in the programs under test is not expected to reach them. A full disk or a missing fixture still stops the suite there. The text of each line is in `logs/unguarded_*.txt` (made by `logs/unguarded.py`).
  - Handoff: 8-11, 14, 37, 38, 46, 90, 233, 254, 255.
  - Structured: 10-13, 16, 39, 41-47, 53, 54, 98, 113, 114, 116, 120, 122-130, 139, 141, 168-170, 174, 177-179, 189, 196, 197, 214, 219, 220, 227, 235, 238, 242-245, 250, 251, 258-276, 282-286, 290-292, 295, 297, 301, 303, 307, 314-316, 321, 326, 329, 334-336, 339, 355, 452, 464, 465, 466, 470-477, 479, 482, 486, 497, 501, 544-546, 555, 562-565, 567, 571, 574, 588, 705, 706. The `fb(...)` lines among them are guarded inside `fb()`; only their arguments are not. The loop heads are not listed; they run over constants, apart from `:547`.
- **One unguarded line that a mutation could reach in theory:** structured `:223`, `n["frames"] = n["frames"][:2]`. The same `n` was passed to `sf_frames` at `:221`; a mutant that damages its input in place could make this line raise.
- **Case names:** `:547-549` of structured, see row 12.
- **Time:** there is no time limit per case (H2 is not part of the ruling). A mutant that makes the program hang still hangs the suite, which the runner reports as HANG. The self-check of the guard (H8) is not added either: it would be a new case.
- **Not catchable in the suite:** a killed interpreter, `os._exit`, `KeyboardInterrupt`.
- **More FAILs than strictly needed:** all cases after a step share its exception, even one that reads something older. Examples in structured: the case at `:432` (`main: the run folder's raw results ...`) also fails if the step at `:431` raises, and the two cases after `:589-592` that read only the fixture also fail if the renderer raises. The detail names the step.
- **After an exception inside `main_run`** while it is still replacing its collaborators, the replaced `classify` stays in place for the later `main_run` calls, which replace it again. This was seen by reading only.

## Effects the owner was told of

1. **An infrastructure fault can now look like a kill.** Before, any exception that stopped a suite gave `INVALID_INFRA`, one automatic rerun, and then "unclear". Now it is a named FAIL without a rerun, which counts as a kill (`run_suite()` was run; the final judgement of the runner was only read). The two mutants of A2 change the same way in a future run: from unclear to killed. The runner still recognises `No space left on device`, `Cannot allocate memory` and `MemoryError`, because the detail keeps the type and the start of the message. It does not recognise, for example, a `subprocess.TimeoutExpired` on an overloaded machine. That follows from H1. [2026-12-29, R4: `h12_ci.py` now reads the reason of each FAIL line and no longer counts `raised TimeoutExpired: ` (also with the step line) as a kill.] D2 is not touched: a suite without TOTAL stays unclear.
2. **The format of H4 is met except for the spacing:** these suites keep two spaces after `PASS` and `FAIL`, as before, where H4 writes one. The runner accepts both.
3. **Wording elsewhere:** the R24 case in `test_h12_report_line.py:777` is named "unchanged except the seven pins of R24_PINS.md". After this change that is no longer literally true. It is not changed here.
4. **Hashes:** any frozen hash list that holds these two files must be rebuilt after landing.


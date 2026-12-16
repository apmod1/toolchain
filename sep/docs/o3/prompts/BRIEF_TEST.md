# Brief: O3 blind test writer (fresh agent)

## Inputs and sandbox
Your folder `/work` holds BRIEF.md, O3_SPEC.md (approved revision 4) and O3_SHEET.md (the test sheet). Work only there. There is no launcher source and none will be given.

## Task
Write ONE file, `test_o3_blind.py`, from the sheet and the spec only, following the sheet's section 0 (harness interface) exactly: it finds the launcher through `O3_SRC`, prints `PASS/FAIL/NOTRUN` lines and `TOTAL passed N / M`, uses only temporary folders. Write your own helper programs (probe, inject, fdopener, noop) as static C inside the suite. Cover every row of the sheet.

## Forbidden
Do not look for, open or search the launcher source, any prototype, any injector source, `h11_experiment/`, `spec-drafter-prototypes/`, or anything outside `/work`. Do not fit a case to guessed code: if the sheet or spec is unclear or two statements disagree, write the question in `QUESTIONS.md` and do not invent an answer.

## Rules
No root, no network beyond loopback, no commit, no secrets. Report every row you could not implement and why. A denied case needs its direct control (an INVALID control is not a pass).

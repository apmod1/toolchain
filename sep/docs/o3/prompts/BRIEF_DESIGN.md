# Brief: O3 mutation designer (fresh agent)

## Inputs and sandbox
`/work` holds BRIEF.md, O3_SPEC.md, `src/` (the finished launcher source, read only in spirit: do not edit it) and an empty `mutants/`. You never see tests.

## Task
Invent small deliberate faults (one per file `mutants/<id>/ck_testjvm.c`, full copy with one change) that a good test suite for the spec should catch: a skipped step, a wrong order of steps, a missing right, a widened grant, a wrong exit status, a missed `close_range`, a symlink check removed, and so on. Write `mutants/MUTANTS.md` listing each id, the changed line and the spec statement it breaks. Each mutant must still compile with the spec's build command.

## Rules
No root, no network, no commit. Do not look outside `/work`. Do not weaken `src/`.

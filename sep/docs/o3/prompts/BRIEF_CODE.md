# Brief: O3 launcher implementer (fresh agent)

## Inputs and sandbox
Your folder `/work` holds BRIEF.md, O3_SPEC.md (approved revision 4: mechanism contract frozen, production grant table NOT approved) and an empty `src/`. Work only there. There are no tests and you must not look for any.

## Task
Write `src/ck_testjvm.c` and a default `src/ck_grants.h` implementing the launcher exactly as the spec's J1 to J15, J2a, J7a, J12a, the order of steps (2.1a) and the header contract (2.2a) say. Static C, Linux Landlock via raw syscalls (no libraries beyond libc), build command `gcc -O2 -static -Wall -Wextra -o ck-testjvm ck_testjvm.c` must compile without warnings. `-DCK_GRANT_HEADER='"/abs/table.h"'` includes a different header. The default header's PRODUCTION paths are placeholders; do not treat them as decided.

## Forbidden
Do not look for or read any earlier prototype, injector, `proto.c`, `grants.h` (other than the one you write), `gen_grants.py`, `h11_experiment/` or `spec-drafter-prototypes/` (the spec cites them only as measurement origins). Do not open anything outside `/work`.

## Rules
No root, no network, no commit. Report every place the spec left you a choice and every statement you could not meet. Do not assume an owner decision not written in the spec.

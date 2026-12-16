I wrote `/work/test_o3_blind.py`, one file with 100 cases covering every sheet row except J5-12 (below). I couldn't run it against the real launcher, because none exists in `/work`. I did check it three other ways:

- **`noop` control (sheet section 6):** with a launcher that only execs the probe, 26 of 101 cases passed. At that point the suite still had J5-12 as a permanent NOTRUN, which I have since removed (see below). Every denial, refusal, descriptor, scope, NO_NEW_PRIVS and `argv[0]` case failed. The controls, the pass-through cases and the "runs" cases passed.
- **My own reference launcher:** I wrote a throwaway one from the spec alone, in a temp folder, and deleted it afterwards. Against it, 98 of 100 pass. The two exceptions are J11 and B-2.
- **Mutants:** I injected the sheet's named mutants into the reference, plus a no-scopes variant and a variant that removes execute handling. The suite catches them all except the string-prefix Java-path coverage mutant. That one can't be told apart from a correct check from outside, so see question 6 in `QUESTIONS.md`.

I never opened any launcher source, prototype or injector source, or anything outside `/work`.

**Harness behaviour:**
- It reads the launcher source from `O3_SRC` and compiles it per case.
- It prints `PASS`/`FAIL`/`NOTRUN` lines and `TOTAL passed N / M`.
- It exits 0, 1 or 2 as the sheet describes.
- With `O3_SRC` unset or wrong, every case prints `FAIL <name> :: CannotRun` and the exit status is 1.
- INFO lines (the recorded-only rows) go to stderr.
- Setting `O3_BLIND_NOOP=1` swaps in `noop` for the self-check.

**Rows not implemented as cases:**
- **J5-12:** it is a review-only row. As a case it would be a permanent NOTRUN, so exit 0 could never happen. It stays a review item.
- **J11:** it prints NOTRUN here, because this environment already runs with NoNewPrivs set and the direct control would be invalid. The case is written but has never run. It needs a harness started without that bit.

**Rows that depend on the environment:**
- **J4-10 (a):** it needs a non-root user, so it prints NOTRUN as root.
- **J1-7 and J1-9:** they need a dynamic `gcc` build.
- **J1-8, J4-6, J9-5, J13-C5 (Java path below a container) and B-3:** these only record an outcome. Each passes whenever it runs.

`QUESTIONS.md` has six items. None blocked a case, and each says what I did instead. The two most relevant: J4-9(b) and J1-9 case A both end in exit 97, though the sheet words them differently, and I reordered the ops in J2a-2 because the sheet's order makes its own control invalid.

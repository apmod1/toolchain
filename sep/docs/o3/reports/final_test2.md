I updated `/work/test_o3_blind.py` to revision 6. It now has 108 cases (100 before, plus the 8 new ones), and J15-4 is not a case. I still have no real launcher, so I checked it two ways:
- **Throwaway reference launcher:** I rebuilt one from the spec in a temp folder and deleted it afterwards. Against it, 106 of 108 pass. The two exceptions are J11, which prints NOTRUN because this environment already has NoNewPrivs set, and B-2, which flags a warning in my own reference code.
- **`noop` control:** J1-6b, J2-5, J2a-2, J5-1b, J13-S7, J13-S8 and J15-1b fail against it, as they should. J6-4 and J12-3 pass against `noop`, because they check that something is not blocked. I confirmed J6-4 can fail with a mutant that never closes its entry descriptors.

**Added cases:**
- **J1-6b:** exec of a probe copy in `R/rw` must fail.
- **J2-5:** `truncpath` fails on `R/ro/f` and `R/deny/secret`, which stay unchanged, and works on `R/rw/f`.
- **J5-1b:** an ABI of kernel+1 is refused, and an ABI equal to the kernel's runs.
- **J6-4:** the run works with `RLIMIT_NOFILE` set to 5, and the direct control runs under the same limit.
- **J12-3:** `ioctl /dev/null` fails with the same errno in both runs, and that errno must not be EACCES. This is the rule-6 exception. A direct control that doesn't fail, or gets EACCES, is INVALID.
- **J13-S7:** `NEVER_S = {"/"}` is refused, and `NEVER_C = {"/"}` runs.
- **J13-S8:** `NEVER_S = {"/proc"}` is refused, and `NEVER_C = {"/proc"}` runs.
- **J15-1b:** `openw /proc/self/coredump_filter` fails, and the direct control succeeds.

**Probe changes:** I added `openw`, `truncpath` and `ioctl`, plus the errno name ENOTTY. The probe is a helper, not a case.

**Cases changed:** none. J2a-2 already ran link first and then rename, so it needed no edit. That resolves old question 3, which I removed from `QUESTIONS.md`.

**Not a case:** J15-4 is a review item, as stated. J5-12 remains a review item too.

**New in `QUESTIONS.md` (items 6 to 8):**
- The replaced sheet's header still reads "DRAFT, NOT approved by the owner", although you said it is approved. I followed your message.
- How I read "fails in both runs" for J12-3.
- How I set the descriptor limit in J6-4.

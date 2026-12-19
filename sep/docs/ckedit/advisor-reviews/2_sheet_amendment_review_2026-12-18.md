# Advisor review of the sheet amendment (draft "REV2", later AMENDMENT 1), 2026-12-18

**What this is.** The coordinator's transcription of the advisor's answer, copied from the session transcript on 2026-12-18 (the original wording exists only there). Asked after the owner said of the draft "This is good and I approve. pending advisor approval."

## Verdict
Approve, with three changes before any writer starts. They do not alter the owner's rulings but they change requirement text.

**1. E5: the expected refusal must be forced for any correct program, not just the candidate.** `RLIMIT_FSIZE` blocks a write at an offset at or beyond the limit, not writes below it.
- E5a as drafted (a same-size change inside bytes 0 to 9 under a 50-byte limit): a program that writes only the changed range could store it legitimately and reply "edited". So E5a would make the candidate's full rewrite from offset 0 a requirement, the test-fits-code pattern the owner rejects.
- E5b has the same hole if the filler after the change is uniform (the designer's file was `AAAAAAAAAA` plus 90 `b`): a shift leaves bytes 50 to 89 unchanged, so a minimal writer plus a shrinking truncate succeeds, and a shrinking truncate is not limited.
- Fix: add one rule to E5: "Choose the file and edit so that the result differs from the original at some byte offset at or beyond the limit." For E5a put the replaced text across offset 50 (bytes 45 to 54). For E5b use non-repeating content after the replaced text. M06, M07, M08 are still killed, because the candidate writes bytes 0 to 49 before it fails.

**2. E7c contradicts the approved sheet.** Its heading says the line "gets NO reply" but its check only forbids a line with id 9; C7 and E4 already say a bad input "may legitimately produce an error reply". Reword the statement and the confirm line to "is not answered as request 9" and keep the check as written. That still kills M25 and does not forbid a standard parse-error reply with a null id.

**3. E8a pins a permissive security behaviour on its own.** Requiring that edits follow a symlink would fail a stricter program that refuses symlinks, and the designer flagged a path TOCTOU next to it. Make the "symlink to a target outside the write root is refused, target unchanged" case mandatory, not optional. Together the two cases assert that links are followed and are checked on their target. If the outside case fails on the candidate, that is a security finding.

## Process
- The owner's approval was conditional on the advisor's: show the owner the changed sentences of E5, E7c and E8a (not the whole document) and get a yes. An approval covers only what it named.
- Reconcile the status in the same pass (lesson 15.13): status block becomes approved with the owner's words quoted; every OWNER CONFIRM becomes "confirmed by the owner's approval of the whole amendment, 2026-12-18"; one name for the document ("REV2" in the file name and "Amendment 1" in the title must become one).
- The writer's copy keeps requirement text only: strip the mutant ids and every provenance note ("the candidate's code", "a comment on the role load", "the plan's K6 row", the OWNER CONFIRM annotations, the internal items of the not-to-be-tested list: reservation, `O_NONBLOCK`, stdlib bytecode). Diff the copy against the approved text so it is visible that only annotations were removed. Write the prompt to a file before launch. Keep `SURVIVORS_REPORT.md` and the run outputs out of reach. Audit the writer's tool log the same way as the designer's.
- The mutation script will abort: its control demands exactly 30 new-suite cases. Change that, visibly and recorded, before the rerun, not after it fails.
- Evidence order after the writer: first run the new cases on a copy of the unchanged live server and on the candidate and report those numbers first; any candidate failure is a finding for the owner, not a case to adjust. State in the record that E6 to E8 describe the candidate's behaviour by construction, so a candidate pass there is not independent evidence; their value is killing the mutants. Then rerun the mutation script; if any of M06 to M08, M16, M17, M19, M20 or M23 to M25 still survives, the case does not test what the sheet says and goes back to the designer and the owner.
- Stale plan line: the plan's K2 row still says the restore "cannot be seen from outside"; mark it: that holds only for growing results.

## What the coordinator did with it
All three changes and the process items were applied (`../../CKEDIT_SHEET_AMENDMENT1.md`); the owner confirmed ("I saw them. Launch the writer"); the writer's copy and its diff are in `../amendment-writer/`; the plan line was corrected; the script count became `--expect-new`. Results: candidate 60/60, unchanged server 35/60, mutation 26 of 30 caught.

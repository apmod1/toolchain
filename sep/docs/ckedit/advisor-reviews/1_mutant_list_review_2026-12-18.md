# Advisor review of the ckedit mutant list (2026-12-18)

**What this is.** The coordinator's transcription of the advisor's answer, copied from the session transcript on 2026-12-18. The advisor's answers are not stored as files; the original wording exists only in that transcript. Asked after the owner had run the designer's helper (`gen.py`) and the coordinator had re-checked the result (30 mutants, every anchor once, all compile). The owner saw the list only after this review.

## Verdict
The list is mechanically sound: 30 of 30 anchors occur exactly once and every mutant compiles. Three things need work before it goes to the owner.

**1. Archive it now.** The helper folder sits in an earlier session's scratchpad, not this session's, and a reboot clears it. Copy `MUTANTS.json`, `gen.py`, `PROMPT.md`, `STATEMENTS.md` and `EXISTING_MUTANTS.txt` into `~/ckedit-tests-2026-12-17/mutants/` and write a `SHA256SUMS` file. Record in the README that the owner ran `gen.py` with `!` at about 17:49 UTC on 2026-12-18. (Lesson 15.5.)

**2. Show the owner the gaps between the list and the plan, as gaps.**
- Plan's named mutants mapped to the list: read cap removed = M01; off by one = M02; fallocate removed = M03; params not checked = M23; `.pyc` import = M27 and M28; "second path check removed" has no target (K3 is a review item and was never built, so the candidate has no second check). Say it was dropped for that reason; do not invent a mutant for it.
- M02 contradicts the plan. The plan labels "read cap off by one" an expected survivor. The designer instead gives a concrete witness: a file of exactly 2,000,000 bytes is edited by the original and refused by the mutant. Handoff item 36 already lists that boundary as untested. If M02 survives, that is a missing test case, not an equivalent mutant. Put both labels in front of the owner and let the owner rule; the coordinator does not classify.
- M20 and M21 (K7) will probably survive because the approved sheet has no K7 test. Any fix goes through a sheet change the owner approves first, never a test the coordinator adds.
- Equivalence calls are the designer's. M01, M03, M12, M16 and M26 carry the designer's "likely equivalent" labels. Present them under the designer's name.

**3. A scope question the plan does not settle.** Roughly a dozen mutants are tagged "general": M11 to M19, M29 and M30. They target behaviour the old `test_ck_edit.py` covers. The plan says `mutate_ck_edit_fixes.py` runs only `test_ck_edit_fixes.py`, so many would survive for reasons unrelated to the fixes. First check overlap with `EXISTING_MUTANTS.txt`. Then ask the owner one question with three options: (a) the new script runs both suites against each mutant; (b) it keeps only the K-tagged mutants and the "general" ones are dropped; (c) it keeps everything and the "general" survivors are accepted as expected. This blocks writing the script.

## When the script is written
- Run an unmutated control first and abort unless it passes (30 of 30 at that time) with zero NOTRUN (lesson 16.4).
- Give each mutant a fresh scratch copy with `SEP_UNDER_TEST` pointing at it, and a timeout.
- Check at build time that each anchor occurs exactly once.
- Delete the copy's `__pycache__` afterwards (M27 and M28 write there).
- Never point it at the live root-owned server or at the real `roles.json`.

## Minor
- Handoff line 5 still called item 36 the pick-up point; point both at item 37 or 36 consistently.
- When the owner said "push", `~/.claude` already had 3 unpushed commits and only `~/toolchain` went out. Ask once whether "push" covered `~/.claude` too. Do not assume it did.

## What the coordinator did with it
Archived the list with checksums; wrote the README gaps; the owner ruled (a), both suites per mutant; M02 was run first and was caught by the OLD suite's three exact-cap cases; the "general" mutants are not duplicates of the 22 existing ones; the "second path check" mutant was not invented. The push question for `~/.claude` was answered later by the owner ("Also push ~/.claude").

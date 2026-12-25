# Fact-check agent (Opus, high effort): the APPLIED document updates (2026-12-25 night)

Verdict: no blockers; three should-fixes and four nits, all applied afterwards by the coordinator (the (34) text widened and the handoff citation shift noted, the (31) memory wording, the time in the commits paragraph, the (32) wording, the mode-600 sentence in the runbook paragraph, the MEMORY.md line shortened). Not recorded as fixed: the runbook's own handoff line citations (613, 638, 694 to 701) point one line early; fixing them is a new runbook version.

Provenance: extracted by script from the agent's own transcript; harness boilerplate removed; MODEL OUTPUT, not an owner ruling.

## 1. The task (verbatim)

You are an independent, READ-ONLY fact checker (high effort), doing a SHORT final pass on edits that have just been APPLIED. Do NOT edit, create (outside your reply), delete, commit, push, or run any suite, Gradle or mutation script. Allowed: Read, grep, ls, stat, sha256sum, wc, `git -C ~/toolchain log/show/diff/ls-tree/rev-list`, `git -C ~/.claude diff/log`, python3 -I read-only one-liners. Cap yourself at about 30 tool calls. Plain precise prose, no profanity. Label verdicts TRUE / FALSE / PARTLY / UNSUPPORTED / CANNOT CHECK with evidence. Take nothing on faith.

CONTEXT: 34 proposed edits (file `/home/vboxuser/ck-h12/PROPOSED_DOC_UPDATES_v2_2026-12-25.md`, JSON beside it) were fact-checked once (report: `/home/vboxuser/toolchain/sep/docs/h12/advisor/FACTCHECK_PROPOSED_DOC_UPDATES_2026-12-25.md`) and then applied with the Edit tool to: the handoff `/home/vboxuser/SESSION_HANDOFF_AGENT_BUILDING.md` (outside git), the status doc `/home/vboxuser/toolchain/sep/docs/REVIEW_AND_STATUS.md` and the plan `/home/vboxuser/toolchain/sep/docs/H12_O2_PLAN.md` (both UNCOMMITTED: see `git -C ~/toolchain diff`), the plan's home copy `/home/vboxuser/H12_O2_PLAN.md` (must be byte-identical to the repo copy; backup `~/H12_O2_PLAN.md.bak-2026-12-25-b`), and the memory files `/home/vboxuser/.claude/projects/-home-vboxuser/memory/{h12-phase0-state.md,MEMORY.md,working-rules-feedback.md}` (UNCOMMITTED in `~/.claude`: `git -C ~/.claude diff`). The coordinator's script says each applied text equals its proposal.

CHECK:
1. The text that was NOT in the first fact check: the four new coordinator-error entries (31) to (34) and the paragraph 'Commits made after the push of ci/mutation-h12' appended at the end of the status doc (last lines of the file). Verify every claim in them: commit ids and what each touched; 'local main was 26 commits ahead at 098888d' (use `git rev-list --count origin/main..098888d`); '19 of them (44da594 to 6a531e3) already public as history of ci/mutation-h10-merged (ten) and ci/mutation-h12 (nine more)' (check with `git branch -r --contains`, `git rev-list` against `origin/ci/mutation-h10-merged` and `origin/ci/mutation-h12`); '~/.claude c0535c3, 2 ahead of its origin'; that only three independent verifier reports on the runbook exist (list `~/toolchain/sep/docs/h12/advisor/RUNBOOK_*.md` and say which are independent verifier reports of which runbook version); that the proposals really inserted lines in the middle of files in the first version (the first file `/home/vboxuser/ck-h12/PROPOSED_DOC_UPDATES_2026-12-25.json`; compare with v2) and which line numbers the runbook cites (grep the committed runbook `sep/docs/h12/runbook/LANDING_RUNBOOK_DRAFT.md` for 'REVIEW_AND_STATUS' and 'line' citations: list the status, plan and handoff line numbers it cites and check each cited line STILL holds the text the runbook says it holds after the applied edits; report any citation that moved or broke).
2. Confirm that the home plan copy equals the repo plan copy, and that the repo plan's total line count is unchanged by the edits except where the plan says (compare `git show HEAD:sep/docs/H12_O2_PLAN.md | wc -l` with the working file) and the status doc's line count changed only at the end of the file (the same comparison; list the lines that were added).
3. Memory: read the three memory files' diffs. Check the quoted owner words in `working-rules-feedback.md` against the transcript `/home/vboxuser/.claude/projects/-home-vboxuser/d23f3050-0e99-48f3-aea5-91a558dac206.jsonl` (grep distinctive words, read only user-role lines, do not dump it): exactness and the times stated (UTC). The memory index line (MEMORY.md line 8) should stay one line; check it is a single line and under about 400 characters if the file's other lines are (judge by the others).
4. Remaining contradictions: grep the four documents for statements the edits should have changed but did not: 'uncommitted' about the runbook or about h12_ci.py, 'outside git' about the runbook, 'four independent', 'fifth', 'nothing pushed', 'does NOT exist yet' about ci/mutation-h12, 'designer.*still running' (some older sections are legitimately historical and carry a SUPERSEDES or UPDATE marker: do not list those). List only live contradictions a reader of the first page of each document would hit.
5. Hygiene: no secret, token, private email, or system-reminder text in the applied additions.

OUTPUT: findings by check (1 to 5), each blocker / should-fix / nit with evidence, exact replacement text for each blocker and should-fix, and a final line: 'applied updates are accurate' or 'applied updates need corrections: <count>'.

## 2. The agent's final report (verbatim)

FACT CHECK (read-only, short final pass) of the applied doc updates of 2026-12-25. I edited nothing, committed nothing and pushed nothing. I used 29 tool calls.

There are no blockers. Three should-fixes and four nits follow.

## Check 1: new text (errors 31 to 34 and the "Commits made after the push" paragraph, status lines 811 and 813)

**Verified TRUE:**
- **Commit ids and what each touched (from `git show --stat`):**
  - `df6148f`: `h12_ci.py` only.
  - `fa3e793`: the status doc plus the advisor records (3 RUNBOOK verification and re-verification files, the drafter record, the codefix folder).
  - `bbb045a` to `098888d`: `LANDING_RUNBOOK_DRAFT.md` plus README or a CHANGELOG_vN each, one version per commit. The runbook at HEAD has 1034 lines, byte-identical to `~/ck-h12/RUNBOOK_DRAFT_v5.md`.
- **26 ahead.** `git rev-list --count origin/main..098888d` = 26.
- **The 19 public commits.** I ran `git branch -r --contains` per commit:
  - `44da594` to `f481817` (10) are in both `origin/ci/mutation-h10-merged` and `origin/ci/mutation-h12`.
  - `9e67013` to `6a531e3` (9) are only in `origin/ci/mutation-h12`.
  - The last 7 (`df6148f` to `098888d`) are on no remote branch, so "a push of main would publish the seven" is TRUE.
  - `origin/main` = `b3a0434`.
- **`~/.claude`.** HEAD is `c0535c3`, `[ahead 2]` (`e3e0793`, `c0535c3`).
- **Only three independent verifier reports exist.** `sep/docs/h12/advisor/RUNBOOK_*.md` holds four files:
  - `RUNBOOK_DRAFTER` is the Sonnet drafter's record, not a verifier.
  - `RUNBOOK_VERIFICATION` covers v1.
  - `RUNBOOK_REVERIFICATION_v2` covers v2.
  - `RUNBOOK_VERIFICATION_v3` is the short pass on v3.
  - Nothing covers v4 or v5.
- **(32)** TRUE. The first proposal's H2 said "NOTHING pushed since the port".
- **(33)** TRUE. The first M4 heading read "owner rulings and instructions".
- **(34), mid-file inserts.** The first JSON did insert lines mid-file:
  - Handoff H5: +4 at line 179.
  - Status S5: +2 at line 803 of 809.
  - Plan P1 +1 at line 7, P3 +2 at 293, P4 +1 at 294, P5 +1 at 296.
  - In v2, every handoff, status and plan edit keeps its line count, except S5, which appends 4 lines at the end.
- **All 34 v2 "new" texts are present in their files.**

**SHOULD-FIX 1: (34) understates the cited ranges and misses an existing break in the handoff citations.**
- The runbook also cites plan line 329 (runbook line 894) and handoff lines 694 to 701 (runbook line 13).
- The handoff citations 613, 638 and 694 to 701 are already ONE LINE EARLY:
  - The text is now at 614 ("never `git checkout`"), 639 (probe3 517) and 695 to 702 (section 17, items 1 to 6).
  - Cause: a coordinator Edit to handoff item 42 at 06:19:25 UTC, "- **Next:** ...", added 1 line (now line 548). It came after v5 was last written (06:18:31) and before the v5 commit (06:21:23). The v2 handoff edits did not cause it, since they are all single-line.
- Handoff citations 209, 226 to 245 and 440 still hold their text.
- All cited status lines still hold their text: 674, 751, 759, 771 to 773, 779, 789, 793, 795 (owner ruling), 797 (`62fbdf7`), 801, and 805 (G3 reading guide, the O3 amendments, "Done means").
- All cited plan lines still hold their text: 228, 231, 273 (Phase 1 step 4), 274, 295 (Phase 3 text), 297 to 313, 317, 320, 321 (Phase 5), 329.

Replacement for (34):
"(34) My first proposals inserted lines in the middle of the handoff, the status doc and the plan, which would have moved line numbers the landing runbook cites (status lines 674 to 805, plan lines 228 to 329, handoff lines 209 to 701); the corrected proposals keep each edit inside its line or append at the end. Separately, my Edit of handoff item 42 at 06:19:25 UTC (after v5 was last written, before its commit) added one line, so the runbook's handoff citations of lines 613, 638 and 694 to 701 now point one line early (the text is at 614, 639 and 695 to 702); its citations of handoff lines 209, 226 to 245 and 440 are unaffected."

**SHOULD-FIX 2: (31) "in the memory note" is PARTLY true.**
- The committed memory (`c0535c3`) never contained "four independent" or "fifth".
- Only the first proposal's M2 "new" text had "fifth".
- "four independent" was in status line 807 at HEAD. "fifth time" was in the handoff (C5 old) and in the `098888d` message.

Replacement: in (31), change "(here, in the handoff, in the memory note and in the message of commit `098888d`, which cannot be edited)" to "(here, in the handoff, in my first proposal for the memory note, and in the message of commit `098888d`, which cannot be edited)".

**SHOULD-FIX 3: the time in the paragraph heading reads as the push time.**
- `ci/mutation-h12` was pushed at 05:03:55 UTC (line 797).
- The seven commits are dated 06:21:11 to 06:21:23 UTC.

Replacement: "**Commits made after the push of `ci/mutation-h12` (pushed 05:03:55 UTC; these were committed 2026-12-25 between 06:21:11 and 06:21:23 UTC), all LOCAL ONLY:**"

**NIT:** (32) says "the three throw-away branches ... published 19". `ci/merged-h12` carries none of the 26 local commits (it has one commit of its own that is not on `origin/main`); only two of the three branches carry the 19.

Suggested wording: "three throw-away branches were pushed after it; two of them (`ci/mutation-h10-merged`, `ci/mutation-h12`) published 19 of the 26 local `main` commits".

## Check 2: line counts and the home plan copy

TRUE on all points:
- **Plan:** HEAD 446 lines, working copy 446. The edits are in-line at lines 7, 218, 270, 273, 293, 294, 296, 321 and 324.
- **Home copy:** `~/H12_O2_PLAN.md` is byte-identical to the repo copy (`cmp`; sha256 `d2eb3487...7c`). The backup `-b` differs, as it should.
- **Status doc:** 809 to 813 lines.
  - In-line edits at 170, 172, 795, 797, 805 and 807.
  - Added at the end: 810 blank, 811 the "Commits made after..." paragraph, 812 blank, 813 coordinator errors (31) to (34).

## Check 3: memory

- **Diffs:**
  - `h12-phase0-state.md`: description, modified time, and line 38 rewritten in place.
  - `MEMORY.md`: line 8 only.
  - `working-rules-feedback.md`: modified time and 2 lines appended.
- **Owner quotes:** all exact against user-role or queued lines of the transcript, with UTC times correct to the minute:
  - 05:12:05 "We are not removing ..." (the message itself starts "No.")
  - 04:24:27 "A with B applied per mutant ... Reject C." (an exact substring)
  - 04:44:31 "I agree with your recommendation"
  - 04:25:20 "Make sure you record the reasoning of the agent." (a queued message)
  - 05:29:49 code agent
  - 05:18:05 "to an opus high effort for fact checking and verification"
  - 03:33:42 "a fact check agent" (about staleness)
  - 04:56:02 "Commit, rereview, run the script, then push."
  - 06:30:12 "a fact check agent for verification (as we have done in the past sessions)"
  - 06:20:43 "For the Runbook, each separate version is one commit."
- **`df6148f`** does implement `examined_by`.
- **NIT:** MEMORY.md line 8 is a single line but 435 characters, the longest in the file (the others are 153 to 416). Dropping "(305 mutants)" and "open lists inside" would bring it to about 400.

## Check 4: remaining contradictions

None live on any first page:
- **Handoff:** row 19 (Read first) points to item 42. Row 20 (Repos) reflects 26 ahead and 19 public. The item 42 header supersedes item 41's "`ci/mutation-h12` does NOT exist yet" (line 551).
- **Status doc:** the H10 and H12 rows (170, 172) carry 2026-12-25 markers. The line 773 "does NOT exist yet" sits under the evening section, which the night heading (line 787) explicitly SUPERSEDES.
- **Memory:** line 34's "does not exist" is superseded by line 38.
- **Plan:** none found.
- No live "runbook uncommitted / outside git", "h12_ci.py uncommitted" or "designer still running" statement remains.

**NIT (pre-existing, deep in the file):** status line 807 still ends "two of the five rounds of verification missed a mode-600 file". This sits oddly next to (31). It could read "the three independent verifications (v1, v2, v3) missed a mode-600 file".

**NIT (pre-existing, runbook):** runbook line 13 cites handoff lines 694 to 701 for items 2 to 6, but item 6 was already one line past that range; this is the same +1 shift.

## Check 5: hygiene

Clean:
- No token value, key, private email or system-reminder text was added.
- "token" appears only as the existing path `~/ck-o3-iso/.oauth-token`, unchanged since HEAD (5 occurrences in the status doc, 1 in the plan).
- The only email in the docs is the noreply identity on handoff line 440, also unchanged.

applied updates need corrections: 3

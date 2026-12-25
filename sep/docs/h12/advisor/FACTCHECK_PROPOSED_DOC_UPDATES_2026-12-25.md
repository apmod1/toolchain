# Fact-check agent (Opus, high effort): the proposed updates to the handoff, status doc, plan and memory (2026-12-25 night)

Verdict: the 23 proposals needed 11 corrections (factual: H2, M2, M4, P2, P4; line-number shifts: H5, S5, P1, P3, P5; minor: H1) and left 10 stale statements uncovered. The coordinator builds corrected proposals v2 from it. Not applied until the owner says so.

Provenance: extracted by script from the agent's own transcript; harness boilerplate removed; MODEL OUTPUT, not an owner ruling.

## 1. The task (verbatim)

You are an independent, READ-ONLY fact checker (high effort). Do NOT edit, create (outside your reply), delete, commit, push, or run any test suite, Gradle or mutation script. Allowed: Read, grep, ls, stat, sha256sum, wc, `git -C ~/toolchain log/show/diff/ls-tree/rev-list/branch -r/ls-remote`, `git -C ~/.claude log/show`, and python3 -I read-only one-liners. Cap yourself at about 50 tool calls. Plain precise prose, no profanity. Label each verdict TRUE / FALSE / PARTLY / OVERSTATED / UNSUPPORTED / CANNOT CHECK with evidence. Do not take any number, hash, date, quote or claim on faith, including from this prompt and from the proposals.

OBJECT: the coordinator PROPOSES (applies nothing yet) 23 edits to four documents, in `/home/vboxuser/ck-h12/PROPOSED_DOC_UPDATES_2026-12-25.md` (the same data is in `PROPOSED_DOC_UPDATES_2026-12-25.json`: fields doc, id, why, file, old, new). Targets: H = the handoff `/home/vboxuser/SESSION_HANDOFF_AGENT_BUILDING.md` (outside git), S = the status doc `/home/vboxuser/toolchain/sep/docs/REVIEW_AND_STATUS.md`, P = the plan `/home/vboxuser/toolchain/sep/docs/H12_O2_PLAN.md` (a byte-identical copy is `/home/vboxuser/H12_O2_PLAN.md`), M = the memory files `/home/vboxuser/.claude/projects/-home-vboxuser/memory/{h12-phase0-state.md,MEMORY.md,working-rules-feedback.md}` (the repo `~/.claude`). The proposals are to be verified BEFORE they are applied, as in earlier sessions.

CHECK, for each proposal id (H1 to H7, S1 to S5, P1 to P7, M1 to M4):
1. The OLD text: confirm it occurs exactly once in the named file (the coordinator's script says so; re-check a sample of at least 8 including every one in the memory files and the plan), and that it is the text the WHY says it is.
2. Every factual statement in the NEW text, against primary sources: commit ids and their contents (`git -C ~/toolchain log --oneline`, `git show --stat`), 'local main 26 commits ahead of origin/main b3a0434' and '~/.claude 2 ahead' (use `git rev-list --count origin/main..main` in each repo; note main may have moved by one commit if the coordinator committed since; judge the statement as of its stated commit `098888d`), the branch names and commits on origin (`git ls-remote --heads origin`), '37 of 37 killed in run #1 of ci/mutation-h10-merged at 53f886e, baselines 1499 and 1812' (see the status doc night section and the zips noted there), the test counts (test_handoff 52 since pin 9 b531777, test_ck_structured 209, w1 172, w2 92, w4 126; compare with `sep/docs/h12/R24_PINS.md` and the status doc), 'test_ck_structured_real is on origin/ci/structured-h12 78b9a1d', the plan's list of suites missing from its table (test_role_hook_offline 229, test_mutantrole 59, test_lint_cases.sh 21, mutate_ck_edit 22 of 22, sigsheet 27 tests: check against the status doc and handoff), 'the ceiling is 2100000 ms since 2026-12-21', '8 MiB in both limits since the owner's Q6b; R11 adds a total capture budget', 'mutate_h8 13 of 13 and H10 anchors 37 of 37 on the port', the three-way merge 'recreated after the fact in sep/docs/h12/port-check/', Phase 2's description (which branches carried what), and the statement that spec section 12 (line about 190) requires items 5 and 6 and section 7 step 5 'Done means' (line about 57) omits them.
3. Statements that are INFERENCES or owner rulings must be labelled as such: check each ruling quoted or paraphrased (bar A, B per mutant after an individual examination, C rejected, a killed mutant never leaves) against the status doc's night section and the owner's words recorded there (the transcript `/home/vboxuser/.claude/projects/-home-vboxuser/d23f3050-0e99-48f3-aea5-91a558dac206.jsonl` holds the owner's messages; grep distinctive words, read only user-role lines, do not dump it).
4. The M4 working-rules paragraph: is each of the six rules something the owner actually said or ruled (find the owner's wording), or is it the coordinator's own lesson presented as an owner rule? The memory file's convention is to separate 'owner rule' from 'coordinator lesson'. Check rule (3) ('ask a separate code agent ... the ck-code role only reaches the app's production source': verify from `~/.claude/agents/ck-code.md` or `sep/roles.json`), rule (5) ('an iterated document is committed one version per commit': the owner's words were 'For the Runbook, each separate version is one commit'; is generalising it to 'an iterated document' supported?), rule (6).
5. CONTRADICTIONS and CONSISTENCY: do the proposals contradict each other or any text that will remain in the documents after the edit (for example a remaining 'uncommitted' statement, a remaining 'outside git' statement about the runbook, a remaining statement that the designer is running or that ci/mutation-h12 does not exist)? List every such place in the four documents that the proposals do NOT fix (grep the documents). Check that H, S, P and M say the same about the state (what is pushed, what is committed, what is open).
6. COMPLETENESS: list the most important statements in the four documents that are stale or wrong after tonight and that the proposals do not cover (for example the handoff section 8 locations, section 10 and 13 statements, the status doc's older 'pending' list at about line 783, the plan's Phase 3, the memory MEMORY.md index lines for other notes). Be selective: only what a reader of the first page of each document would be misled by.
7. Hygiene: the proposed new text must contain no secret, token, private email, or system-reminder text.

OUTPUT: (A) a table per document (id, verdict, evidence); (B) for every proposal that is wrong or overstated, the exact corrected NEW text (full replacement text, ready to apply); (C) the list of uncovered stale statements with file, line and a proposed edit (old text, new text) for each important one; (D) one line: 'proposals are accurate' or 'proposals need corrections: <count>'.

## 2. The agent's final report (verbatim)

## Fact check of the 23 proposed edits (read-only, about 50 tool calls)

**Method.** I re-ran the uniqueness check on all 23 OLD strings, both one at a time and applied in sequence. Each occurs exactly once, the sequential application succeeds, and the .md and .json files agree. I checked git in both repos (`rev-list`, `ls-remote`, `show --stat`, `branch -r --contains`). I read the uploaded H10 archive in memory, the status doc night section, handoff items 41 and 42, the plan, spec lines 57, 188 and 190, `R24_PINS.md`, `roles.json` and `ck-code.md`, and the advisor records. I also read the owner's messages in the transcript, including queued messages.

**Facts confirmed:**
- `git rev-list --count origin/main..main` is 26 in `~/toolchain` and 2 in `~/.claude`. `origin/main` is `b3a0434` (in `~/.claude` it is `38a70e4`).
- `ls-remote` shows `ci/merged-h12` 641fe9f, `ci/mutation-h10-merged` 53f886e, `ci/mutation-h12` 62fbdf7 and `ci/structured-h12` 78b9a1d.
- The pushed branches carry main commits: 11 ahead on h10-merged (10 main commits plus its own), 20 ahead on h12 (19 plus its own). So 19 of the 26 local commits are public and 9 of them came newly through ci/mutation-h12.
- `df6148f`, `fa3e793` and the five runbook commits are on no remote.
- The H10 archive: both `baseline-1` and `baseline-2` show targeted 1499 PASSED and full 1812 PASSED. All 37 shard records have targeted status FAILED (killed), and the zip hashes match the status doc.
- The `ci/mutation-h12` workflow has the jobs verify, baseline, shard, triage, wave2 and final; none is real-Gradle or h10real. Its MUTANTS.json has 305 entries. `examined_by` occurs 0 times in the branch's `h12_ci.py` and 7 times at df6148f.
- The committed runbook, `~/ck-h12/RUNBOOK_DRAFT_v5.md` and `098888d:` are all sha 3be022e3… and 1034 lines.
- `test_ck_structured_real.py` is on origin/ci/structured-h12 and not on main.
- `ck-code` `write_roots` is only `.../agent-ws/ck-code/app/src/main`.
- Spec line 57 is in section 7 and line 190 in section 12; line 190 requires items (5) and (6) "before H12 is closed".
- Suite counts (52, 209, 172, 92, 126, 229, 59, 21, 22/22, sigsheet 27) match the records (R24_PINS line 21, status line 757). They were not re-run, since running tests was forbidden.
- Hygiene: the proposals file contains no `@`, token, `ghp_`, `sk-`, password, secret or system-reminder text.

**Main new finding: the inserted lines shift line numbers other documents cite.**
- The committed runbook cites status doc lines 674, 759, 771–773, 779, 789, 795, 797, 801 and 805.
- It cites plan lines 228–321, and handoff lines 209, 213, 226, 440, 595, 613 and 638. The status doc also cites "H12_O2_PLAN.md line 294".
- P1 inserts one line at plan line 7, which shifts every plan reference. P3, P4 and P5 add four more lines before line 296.
- H5 adds 4 lines at handoff line 179, which shifts every runbook reference to the handoff.
- S5 adds 2 lines before status line 803, so the runbook's four "line 805" references break.
- The fix is to keep every edit within its line, or to append at the end of a file. The corrected texts in (B) do this.

**Second finding: the runbook was verified three times, not four.**
- Only three independent verifier reports exist: v1 (RUNBOOK_VERIFICATION), v2 (RUNBOOK_REVERIFICATION_v2) and v3 (RUNBOOK_VERIFICATION_v3, the "short pass").
- v4 applied the v3 short pass (CHANGELOG_v4 line 3). v5 applied the coordinator's own `stat` finding.
- So "four independent Opus passes" and "v5 not independently verified a fifth time" are unsupported. Accurate wording: v4 and v5 have had no independent verification.
- This affects M2, the text H7 and S2 leave in place, and the message of commit 098888d (which can only be noted, not edited).

## (A) Verdicts

### Handoff (H)
| id | verdict | evidence |
|---|---|---|
| H1 | PARTLY | OLD found once, line 19. It skips items 35 to 39 (38 and 39 are the H12 decisions and the sheets), while line 5 says "then items 33 to 37". The parenthetical gives "mutation run pushed" to item 41 or 40, but item 41 says ci/mutation-h12 "does NOT exist yet"; the push is item 42. |
| H2 | FALSE (one clause) | "NOTHING pushed since the port" is wrong. ci/merged-h12 (23:06:13), ci/mutation-h10-merged (02:12) and ci/mutation-h12 (05:03) were all pushed after b3a0434 (23:05:55), and they published 19 of the 26 main commits. The rest is true (098888d, 26, b3a0434, c0535c3, 2 ahead, three branch shas). It omits ci/structured-h12, which is now 78b9a1d while the kept older line says 1d9f19f. |
| H3 | TRUE | b3a0434 is origin/main and contains port 6442c6e; ci/merged-h12 green (status line 759); 62fbdf7 has 305 mutants; the runbook is committed; "not yet read" matches the records; Q12 reopening is in item 35 and the status doc. |
| H4 | TRUE | Archive: 37/37 targeted FAILED; baseline-1 and baseline-2 each targeted 1499 and full 1812 PASSED; run #1 and 53f886e per status line 789. |
| H5 | TRUE in content, but must be redone in place | The numbers match the records. It adds 4 lines, which shifts the runbook's handoff line references (209 to 638). |
| H6 | TRUE | Commit contents checked with `show --stat`: df6148f touches h12_ci.py only; fa3e793 touches the status doc and advisor files; the five runbook commits are one version each. Minor: e3e0793 is also unpushed in ~/.claude (H2's "2 ahead" covers it). |
| H7 | TRUE | Path, commits and copies confirmed. The text it keeps, "v5 not independently verified a fifth time. Four Opus passes found", is wrong (see C). |

### Status doc (S)
| id | verdict | evidence |
|---|---|---|
| S1 | TRUE | examined_by is absent from the branch copy and present at df6148f. Line 795, "Implemented on main (uncommitted when written)", stays unfixed (C1). |
| S2 | TRUE | The text it keeps in the same paragraph, "four independent Opus passes" and "fifth independent verification", is wrong (C4). |
| S3 | TRUE | Same facts as H3. |
| S4 | TRUE | Same facts as H4; the row stays Open. |
| S5 | PARTLY | Hashes, the 26 count, the ten-plus-nine split and "a push of main would publish them" are true. The heading "Commits of 2026-12-25 (night), all LOCAL" is misleading: 633e686, 5e06dc6 and 6a531e3 are also night commits and are public through ci/mutation-h12. Its placement shifts the runbook's "line 805" references. |

### Plan (P)
| id | verdict | evidence |
|---|---|---|
| P1 | TRUE in content, but must be redone in place | It inserts a new line 7, which shifts every plan line the runbook and status doc cite. "Phase 4 is replaced by" an unapproved draft is overstated. |
| P2 | PARTLY | Facts confirmed: H10 37/37 and mutate_h8 13/13 (status line 761); whole files (status line 761, error 1); pin 9; port-check commit 0e9e1a3; 2,100,000 ms (spec line 188, 2026-12-21); Q6b 8 MiB; R11 (spec line 172). It omits the stale bullet "E4 tests creating a file in `out/app`…" (fact check item 5, status line 799). Two single-quoted phrases are not the plan's words. |
| P3 | PARTLY | The counts are true. `test_h12_h10_compat` already has a row ("new"), so it is not a "new row". It inserts lines (shift). |
| P4 | PARTLY | Branch facts are true (workflow jobs checked). It merges two owner rulings into one paraphrase and puts the coordinator's `examined_by` field inside the owner's ruling. It inserts a line (shift). |
| P5 | OVERSTATED, minor | The runbook does cover R20 to R24, OD9 and the landing gate (sections 5 to 9 and 12). "SUPERSEDED" by an unapproved draft is too strong. It inserts a line (shift). |
| P6 | TRUE | Pin 9 in b531777. |
| P7 | PARTLY, minor | Spec line 190 item (6) also names "J18 handled as the owner decides, and the coordinator-side fallback diagnostics (R3, R23)". "Omits" is the coordinator's reading, since "all gates passed" at line 57 could be read to include the landing gate. Optional fix below. |

### Memory (M)
| id | verdict | evidence |
|---|---|---|
| M1 | TRUE | Commits, "none pushed" (for the listed ones) and 26 confirmed. |
| M2 | OVERSTATED | (1) "broke every owner cp -r": nothing was run; it would have failed. (2) "v5 not independently verified a fifth time": there were only three verifications. (3) The list of rulings reads as complete, but runbook section 12 has 17 items, (a) to (q). |
| M3 | TRUE | OLD occurs once, line 8. |
| M4 | FALSE as labelled | Its heading calls everything "owner rulings and instructions". Owner quotes from the transcript: 05:12 "No. We are not removing any mutants at this stage if designer argued them as equivalent. Each mutant needs individual examination by either me or an agent."; 04:24 "A with B applied per mutant to survivors the designer argues are unobservable. Reject C."; 04:44 "I agree with your recommendation" (the killed-mutant rule, per status doc (c)); 04:25 (queued) "Make sure you record the reasoning of the agent."; 05:29 "Make sure you ask a code agent to fix the code."; 05:18 "…send this draft to an opus high effort for fact checking and verification."; 03:33 "…verify with a fact check agent…"; 04:56 "Commit, rereview, run the script, then push."; 06:20 "For the Runbook, each separate version is one commit." |

**M4, rule by rule:**
- **(1)** It drops "at this stage". `examined_by` is the coordinator's implementation. "A killed mutant never leaves" is the coordinator's recommendation, which the owner accepted.
- **(2)** "Every agent's… verbatim… labelled, boilerplate removed" is coordinator practice; the owner spoke of "the agent", meaning the advisor.
- **(3)** The `roles.json` fact is TRUE. Choosing a general-purpose agent and the diff/apply/verify method are the coordinator's (the codefix README).
- **(4)** No owner quote supports "every draft" or "each step verified". "stat every path" is a coordinator lesson.
- **(5)** The generalisation to "an iterated document" is unsupported.
- **(6)** Entirely coordinator lessons (errors 22, 27, 28). "The stale summary path" in its Why line matches no recorded error (UNSUPPORTED).

## (B) Corrected NEW texts (OLD unchanged unless stated)

**H1** NEW:
`| **Read first** | Item 42 (2026-12-25 night: H10 merged-tree result, `ci/mutation-h12` pushed, owner rulings, landing runbook draft), then item 41 (H12 ported and pushed, merged-tree CI) and item 40 (sheets approved, boxed agents), then items 39 and 38 (H12 decisions, spec revision 5, sheets drafted), then items 37 to 35 (Q12, ckedit), then items 34 and 33 and sections 16 and 17 (2026-12-16), then items 32, 31 and 30`

**H2** NEW:
`| Repos | **(2026-12-25 night; item 42)** `~/toolchain` local `main` `098888d`, 26 commits AHEAD of `origin/main` `b3a0434` (the H12 port); `main` itself has NOT been pushed since the port, but 19 of the 26 (`44da594` to `6a531e3`) are public as history of pushed throw-away branches (ten through `ci/mutation-h10-merged`, nine more through `ci/mutation-h12`); only the last seven (`df6148f`, `fa3e793`, `bbb045a`, `bf1e760`, `cefb428`, `49ac0d1`, `098888d`) are local only; `~/.claude` local `c0535c3`, 2 ahead of its `origin/main` `38a70e4` (`e3e0793`, `c0535c3`), not pushed; pushed throw-away branches (never merge, no PR): `ci/merged-h12` `641fe9f`, `ci/mutation-h10-merged` `53f886e`, `ci/mutation-h12` `62fbdf7`; `ci/structured-h12` is now `78b9a1d` (2026-12-20). Older line (2026-12-16): `~/toolchain` `main` `d1eb7f6` and `~/.claude` `main` `be7cb8d`, both pushed;`

**H5** NEW (one line, no new rows):
`| `test_handoff.py` | 52 on local `main` (51 before pin 9, `b531777`; 34 is the old figure). H12 suites not otherwise in this table: `test_ck_structured.py` 209 (seven pins rewritten, `sep/docs/h12/R24_PINS.md`), `test_h12_listener_harness.py` 172 (w1), `test_h12_report_line.py` 92 (w2), `test_h12_h10_compat.py` 126 (w4) |`

**S5**: replace the OLD with the end of the file, so no cited line moves. OLD: `they are written by code).` (once, line 809, the last line). NEW:
`they are written by code).` + blank line + `**Commits made after the push of `ci/mutation-h12` (2026-12-25, about 06:21 UTC), all LOCAL ONLY:** `df6148f` (runner: the `examined_by` rule and the code agent's fixes), `fa3e793` (records and agent reports), `bbb045a`, `bf1e760`, `cefb428`, `49ac0d1`, `098888d` (landing runbook v1 to v5, one commit per version); `~/.claude` `c0535c3` (memory; with `e3e0793`, 2 ahead of its origin). `origin/main` is still `b3a0434`; local `main` was 26 commits ahead at `098888d`, of which 19 (`44da594` to `6a531e3`) are already public as history of `ci/mutation-h10-merged` (ten) and `ci/mutation-h12` (nine more). A push of `main` would publish the seven listed above.`

**P1** NEW (one line, no newline):
`- **[UPDATE 2026-12-25 night (coordinator): H12 is ported into `main` and the merged-tree CI is green; the H10 round-3 mutants are 37 of 37 killed on the merged tree; the 305 H12 mutants are on `ci/mutation-h12` (`62fbdf7`, pushed 05:03 UTC, run not yet read); Phase 4 is being replaced by the draft landing runbook `sep/docs/h12/runbook/LANDING_RUNBOOK_DRAFT.md` (v5, NOT approved, nothing run). The authority stays `sep/docs/h12/H12_SPEC.md`. Stale sections below carry markers; the old text is kept.]** **This replaces my earlier H12 report and stands on its own.**`

**P2** NEW:
`### 4.1 Corrections from my earlier H12 report, still valid [read] [MARKER 2026-12-25: several bullets are superseded: "mutate_h8 breaks" and the three invalid H10 anchors (OD6 and H-1: on the port the H10 anchors are 37 of 37 and `mutate_h8` is 13 of 13); "copy them byte for byte. Only `ck_run.py` needs a three-way merge" (the port used whole files of the code agent, `test_handoff.py` gained pin 9, `handoff.py` is byte-identical to the branch, and the three-way merge was recreated after the fact in `sep/docs/h12/port-check/`); "against a 600 s Bash limit" (the ceiling is 2100000 ms since 2026-12-21); "a file over 8,000,000 bytes is refused (no total byte budget)" (8 MiB in both limits since the owner's Q6b; R11 adds a total capture budget); "E4 tests creating a file in `out/app`" (R24 and spec section 7 step 4 also require pre-creation, delete and rename, modify, and modification by a surviving process)]`

**P3** NEW (append on the same line):
`     Count stray `flock` processes before and after; stop only our own. [UPDATE 2026-12-25: the table above is stale: `test_handoff` is 52 since pin 9 (`b531777`); `test_ck_structured` is 209 after the R24 rewrite of seven pins; `test_h12_h10_compat` ("new") is 126 (w4); rows missing: `test_h12_listener_harness` 172 (w1), `test_h12_report_line` 92 (w2), `test_role_hook_offline` 229, `test_mutantrole` 59, `test_lint_cases.sh` 21, `mutate_ck_edit` 22 of 22, `sigsheet` 27 tests; `test_ck_structured_real` is not on `main` (it is on `origin/ci/structured-h12` `78b9a1d`) and was not run; the stray-`flock` count was not done. Sources: `sep/docs/h12/R24_PINS.md` and the status doc.]`

**P4** NEW (one line):
`- **[UPDATE 2026-12-25: Phase 2 was done differently: the real-Gradle acceptance and `h10real` ran on `ci/merged-h12` (`641fe9f`, green), the 37 H10 mutants on `ci/mutation-h10-merged` (`53f886e`, run #1 green, 37 of 37 killed), the 305 H12 mutants on `ci/mutation-h12` (`62fbdf7`, pushed 2026-12-25 05:03 UTC, run not yet read); the workflow of `ci/mutation-h12` has no real-Gradle or `h10real` job. Owner rulings of 2026-12-25: "A with B applied per mutant to survivors the designer argues are unobservable. Reject C."; "We are not removing any mutants at this stage if designer argued them as equivalent. Each mutant needs individual examination by either me or an agent." (implemented by the coordinator as the `examined_by` field, `df6148f`); a killed mutant never leaves the bar (the coordinator's recommendation, accepted by the owner).]** **Phase 2 (gate G2).**`

**P5** NEW (one line):
`- **[UPDATE 2026-12-25: the Phase 4 list below is being replaced by the landing runbook draft `sep/docs/h12/runbook/LANDING_RUNBOOK_DRAFT.md` (v5, NOT approved, nothing run; v4 and v5 not independently verified), which adds the two OD9 live runs (R20), the Android and O3 run (R21), R22, the rollback checks (R23), the L2 cases (R24) and the six-item landing gate of spec section 12; until the owner approves it, the text below stays the plan's own.]** **Phase 4 (gate G4). Root steps, one command per line, run by the owner:**`

**P7** (optional) NEW:
`- G0 to G5 passed. [MARKER 2026-12-25: spec section 12 (landing gate, line 190) also requires, after the install and before H12 is closed, (5) a representative Android and O3 run covering both the timeout and the worker death (R20, R21) and (6) a verified rollback, J18 handled as the owner decides, and the coordinator-side fallback diagnostics (R3, R23); spec section 7 step 5 "Done means" (line 57) does not name them (coordinator's reading: an inconsistency inside the spec, for the owner to rule).]`

**M2** NEW:
`Open for the owner: five port-check points (SF_MIN_MTIME move, `want` generator, record.json key names, lost listener caveats, spec R2 row), spec section 7 "Done means" vs landing-gate items 5 and 6. **Landing runbook (2026-12-25 night):** draft v5 in `sep/docs/h12/runbook/LANDING_RUNBOOK_DRAFT.md` (one commit per version, v1 bbb045a to v5 098888d); NOT approved, nothing run; independent Opus verifications exist for v1, v2 and v3 only (v4 applied the v3 short pass, v5 the coordinator's own stat finding), so v4 and v5 are unverified; its section 12 lists 17 owner rulings, (a) to (q), among them the R22 method, a sheet for the L2, hang and worker-death tests, R24 case (e), the readings of gate item 5 and R23, the mode of live/, the wrapper rm -rf of test-results, the five port-check points and the LG-9 rulings. Coordinator lessons: stat every path an owner step reads or copies (a mode-600 file, `testDebugUnitTest/binary/results-generic.bin`, would have made every owner `cp -r` of that folder fail; found by `stat` before anything ran); an independent verifier round on corrected text still found new blockers in the corrected parts.`

**M4** NEW:
`**How to apply:** after each review, make a table of the suggested fixes with done / not applied and a reason.` + blank line + `**Added 2026-12-25 (night). Owner, quoted:** "We are not removing any mutants at this stage if designer argued them as equivalent. Each mutant needs individual examination by either me or an agent." (05:12 UTC; implemented as `examined_by`, df6148f); "A with B applied per mutant to survivors the designer argues are unobservable. Reject C." (04:24); a killed mutant never leaves the bar (the coordinator's recommendation; owner: "I agree with your recommendation", 04:44); "Make sure you record the reasoning of the agent." (04:25, about the advisor); "Make sure you ask a code agent to fix the code." (05:29); the runbook draft goes "to an opus high effort for fact checking and verification" (05:18), the staleness claims to "a fact check agent" (03:33), the runner fix "Commit, rereview, run the script, then push." (04:56), these document updates to "a fact check agent for verification (as we have done in the past sessions)" (06:30); "For the Runbook, each separate version is one commit." (06:20). **Coordinator lessons (not owner rules):** record agent reports verbatim in `sep/docs/h12/advisor/`, labelled model output, boilerplate removed; for code fixes use a general-purpose agent on a scratch copy (the `ck-code` role writes only under `app/src/main`, roles.json), read its diff, apply it, check the CI path is unchanged; stat every path an owner step reads or copies; never say a check is starting before it is launched (error 22); quote the owner exactly, never normalise (error 28); do not call something published or verified without the evidence (error 27). **How to apply:** list errors in the status doc the same day.`

## (C) Stale statements the proposals leave behind (each OLD found exactly once)

1. **Status line 795.** OLD `Implemented on `main` (uncommitted when written)` → NEW `Implemented on `main` (uncommitted when written; committed later as `df6148f`, not pushed)`. Without this it contradicts S1.
2. **Status line 805.** OLD `the landing runbook (plan Phase 4 rewritten from spec sections 12 and 13); ` → NEW `the landing runbook's approval (draft v5 committed, see the next paragraph; the owner's section-12 rulings; an independent check of v4 and v5); `
3. **Status line 805.** OLD `whether the examination of each equivalence argument is by the owner or by an agent.` → NEW `who examines each equivalence argument (the owner said "by either me or an agent", 05:12 UTC; who takes which mutant is not yet said).` The `missing`-mutant question stays open; neither P4 nor M4 may imply it is ruled.
4. **Status line 807**, two in-line edits:
   - OLD `then four independent Opus passes` → NEW `then three independent Opus passes (on v1, v2 and v3)`
   - OLD `v5 has NOT had a fifth independent verification.` → NEW `v4 and v5 have had NO independent verification (the three verifier reports cover v1, v2 and v3; v5's fix is the coordinator's own stat finding).`
5. **Handoff line 547.** OLD `NOT approved, nothing run, v5 not independently verified a fifth time. Four Opus passes found (and v2 to v5 fixed):` → NEW `NOT approved, nothing run; v4 and v5 have had no independent verification. Three Opus passes (on v1, v2, v3) and one coordinator stat check found (and v2 to v5 fixed):`
6. **Handoff line 548.** OLD `the landing runbook, the `O3_SPEC.md` amendments diff, gate G3, the archive inventory (all still to do).` → NEW `the landing runbook's approval (draft v5 committed; the owner's section-12 rulings; an independent check of v4 and v5), the `O3_SPEC.md` amendments diff, gate G3, the archive inventory (still to do).`
7. **Memory `h12-phase0-state.md` line 3 (frontmatter description, the first thing a reader sees).** OLD `mutation design in progress (designer role mut, 167 mutants, runner h12_ci.py unreviewed)` → NEW `H10 merged-tree mutation 37/37 killed, designer round 2 done (305 mutants), ci/mutation-h12 pushed (62fbdf7, run not yet read), landing runbook v5 draft committed locally (not approved)`
8. **Handoff line 173.** OLD `| `test_lint_cases.sh` | 19 of 19 (21 of 21 after K8, uncommitted; it reads the INSTALLED ck-test.md, so it is red until the agent files are reinstalled) |` → NEW `| `test_lint_cases.sh` | 21 (K8 committed and installed 2026-12-18, items 36 and 37; 21 of 21 on 2026-12-25, status doc; 19 before K8) |`
9. **Plan line 270, Phase 1 step 1** (a plan step done differently with no marker). OLD `  1. Port into the `~/toolchain` working tree.` → NEW `  1. [MARKER 2026-12-25: done differently: the port used whole files of the code agent and no three-way merge was run at the port; the comparison was recreated after the fact in `sep/docs/h12/port-check/` (five points open for the owner).] Port into the `~/toolchain` working tree.`
10. **Plan line 273, Phase 1 step 4.** OLD `  4. Candidate init file in` → NEW `  4. [MARKER 2026-12-25: spec R22 (line 183) and the landing gate (line 190) require a REAL build of the exact combined candidate before any root step, not only a static test; a partial real run was done (status doc, "Candidate combined init file"); the static test is not written.] Candidate init file in`. Phase 3 (line 295) has the same gap; fact check item 6.
11. **Commit message of 098888d** says "not independently verified a fifth time". It cannot be changed without rewriting history; the records should say so once (covered by C4 and C5).
12. **Lower priority:**
    - Handoff section 8 (Locations) names no H12 locations (`sep/docs/h12/`, `sep/acceptance/mutation/`, `~/ck-h12/`, `~/ck-h12-box/`).
    - Status line 773 ("`ci/mutation-h12` does NOT exist yet", "uncommitted memory changes") and line 783 ("pending" (1b) and (2)) are covered by the night section's SUPERSEDES header, so no edit is needed.

**Consistency after the corrections:** H, S, P and M agree on the following.
- Main is not pushed; 19 of the 26 commits are public through branches; 7 are local only.
- The runbook v5 is committed and unapproved; v4 and v5 are unverified.
- The designer is done and ci/mutation-h12 exists, with its run unread.
- H10 is 37/37 on the merged tree and still Open.
- H12 is ported but not installed or closed.

## (D)
Proposals need corrections: 11.
- Factual errors: H2, M2, M4, P2, P4.
- Line-number shift only (content true): H5, S5, P1, P3, P5. P4's fix above also removes its shift.
- Minor: H1.
- P7 optional.
- Separately, 10 stale statements the proposals leave behind (C1 to C10) need edits.

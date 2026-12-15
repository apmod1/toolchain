# Round-3 order (coordinator; written as a draft; steps 1-8 have since run, see the dated sections below)
1. Owner approves AMENDMENTS_R3.md and both briefs.
2. Prepare inputs. Test copy: SPEC, SHEET, amendments, the two blind suites. Code copy: `git archive 9543e08`, then strip
   every test_* and mutate_* file, mutantrole/sigsheet/leakcheck tests, scripts/ci/mutation, docs/H8_TEST_SHEET.md,
   docs/REVIEW_AND_STATUS.md.
3. `python3 -I iso.py probe test|code` must show every check blocked. Then `iso.py run test|code`: each agent is its own
   `claude -p` inside its own bwrap (see ISOLATION.md), never an Agent-tool subagent.
   Test results: `iso.py execute <file> [--candidate]` (candidate = full export plus the coder's sep/runner changes). Relay to the test writer ONLY that output, word for word, plus
   "Output of your test file:", with `--resume`. No coordinator commentary. Nothing from test runs goes to the code agent.
   First launch per role is a smoke run (`--say`: list tools, `ls / ~`, variable names, stop), then the brief.
   Questions from either agent go to the OWNER; only the owner's reply goes back, word for word. Coordinator answers nothing.
4. M04 and M14 cases: green on 9543e08, red with each mutant edit from MUTANTS.json applied to a scratch copy.
5. Run new tests on the new code. Coordinator updates old format cases in test_ck_names.py and test_ck_run.py;
   every changed expectation goes to the owner.
6. A separate mutant designer works on the NEW code. At least: empty row omitted; message-copy skip removed; CRLF
   handling removed; control replacement not last; cap splits a failure; `(+N more)` dropped; per-run count restored.
7. CI mutation round. CK_READ_TOKEN expires about 2026-12-15.
8. Record in REVIEW_AND_STATUS: suite is targeted, not blind. No push without the owner.

## Approvals and state (2026-12-08)
- Owner: "The briefs are ok", including their [PROPOSED] lines. Approved bytes: BRIEF_TEST.md 98634016defd19aa; BRIEF_CODE.md aa33aaa4350fa251; AMENDMENTS_R3.md dd1d96d70def1317; 
- Not launched: the owner is not ready with the token step. Wait for the owner to say go.
- AMENDMENTS_R3.md after owner item 14: fe7b6bcd98d9a067 (box copies do not have item 14)
- AMENDMENTS_R3.md now: 452e57c6eb9333f0
- AMENDMENTS_R3.md with item 17: 7260cc2a0d79276e
- AMENDMENTS_R3.md after decisions 1-6: 5fd7bb180f99646b

## Status after decisions 1-6 (2026-12-08)
- Candidate: round3 155/155, blind 266/266, deep 451/451 (--pre-h10). Seven hand mutants each caught (the final-flatten one only by blind and deep).
- Open: DECISIONS.md items 7-18. Not run: mutant designer, non-blind suites, CI, real Gradle.

Update 2026-12-14: owner approved the non-blind test edits and the designer brief; LIMITATIONS.md written; designer launched (design-work/, logs/design-1.jsonl). Next: validate MUTANTS.json locally, advisor review, then CI branch (CK_READ_TOKEN expires about 2026-12-15).

## CI push (2026-12-14)
- Branch `ci/mutation-h10c`, commit 04c58c9 (freeze) on 2ce8fc6, in `~/ck-h10-ci/c3`. Pushed by the coordinator on the owner's "Let's try all of this shit on CI"; never merge, no PR. Main stays at 9543e08.
- Mutants: 30 by the designer (file sha256 79ae8ca8... in design-work/MUTANTS.designer-only.json) plus 7 coordinator mutants with ids `C_*`; quote the kill rate for the designer's 30 only, report C_ ones separately.
- Jobs: verify, baseline (twice, with dirty-tree gate), suites (all suites and mutate scripts, before vs this branch), 8 shards. Baseline for all suites: 89e7887 (round3 155/155, blind 266/266, deep 451/451 locally).
- Local rehearsal replaced by: verify loop, `h10_ci.py check` (37/37), `shard 0 8 --dry`. The advisor reviewed the workflow and scripts twice; its blockers were fixed before the push.
- After the run: owner downloads artifacts (gh is not logged in); summarize with `h10_ci.py summarize`. Group 1 counts round-3 kills only (blind and deep were also edited).

## Structured capture draft (2026-12-14)
`jvm-capture-draft/` holds a boxed agent's DRAFT (listener, render.patch, fixtures); nothing applied. Questions in its OPEN.md and in the coordinator report. Not part of the CI run.

## Round 3 CI result (2026-12-14)
See ROUND3_CI_RESULTS.md: baseline green twice; designer 28/30 killed, coordinator 6/6 valid (1 invalid by my error); 2 test gaps (cause_len_400, diag_not_flat) await the owner OK for two test sentences; all suites identical before/after except the expected.
7ae1e7658dceb2ca2911a49bb67b91ba90f0bdd3ea5f90906437b987d21ddca1  sep/ckrunner/ck-structured-failures.init.gradle
5e50f6a564fe225fe2b510ced25aa1ffe08b7871ca479cabae7c681feaff47c1  sep/runner/ck_run.py
6ac34d76bd500e5e1ae8bda43e2e4696b2b52f1f9ec36665c143f8765e58ec3b  scripts/ci/structured/accept.py

- 2026-12-14: owner decision on the lone-CR edge: leave unasserted; premise confirmed from primary sources (LIMITATIONS item 16).

## Pushed 2026-12-14 (afternoon, UTC)
- `ci/mutation-h10c` at `0ecffad` (follow-up run: gap suite, repaired C_plain_escape, compile check, realgradle job). Frozen list: 21 entries.
- `ci/structured-h12` at `a23d732` (H12 listener, renderer, copy-over, tests, real-Gradle CI check). Runner-like rehearsal of nine Python suites: all passed.
- Main is at `a4fe431` (review doc). The review doc still says H12 is "local only, not pushed": fix in the next commit to main together with the CI results.
- Owner decision: lone-CR edge left unasserted (LIMITATIONS 16). Open: read both CI runs (artifacts must be downloaded by the owner: `gh` is not logged in).
- Main is now at `92cb199` (review doc corrected: H12 pushed, follow-up pushed, open items updated).

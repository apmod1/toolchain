# Advisor review of the K8 change (`lint_agents.py`, `test_lint_cases.sh`), 2026-12-18

**What this is.** The coordinator's transcription of the advisor's answer, copied from the session transcript on 2026-12-18 (the original wording exists only there). Asked after the coordinator changed lines 42, 47 and 58 of `lint_agents.py`, its docstring, the four agent files and `test_lint_cases.sh` (line 21's pattern, two new cases).

## Verdict
The edits look correct. The three lint lines, the docstring, the adapted line-21 pattern and the two new cases do what they say. The 21/21 run is not vacuous: "unchanged copy" passed, so every FAILED case means its sed matched and lint rejected the result. But the coordinator wrote both the code and the cases, which the owner's rule calls circular until something else confirms it. Required before presenting:

**1. Mutation-check the lint change.** Work on a backup copy, run the repointed 21-case script on each mutant, then restore and `cmp` against the saved working copy (the owner's method).
- Mutant a: line 58 accepts both forms; the "hook command found through PATH" case must go WRONG.
- Mutant b: lines 42 and 47 both accept the PATH form; the "server command found through PATH" case must go WRONG.
- Mutant c: weaken only line 42, then separately only line 47; expect each to survive because the other check still rejects it (the parsed check is a deliberate backup). Record as known redundancy, not as a gap; do not classify in any other way.
- Confirm the right check fired for the two new cases (lint directly on the sed'd copy): the hook case reports "hook command is not /usr/bin/python3 ..."; the server case reports the mcpServers mismatch twice, from lines 42 and 47.

**2. Grep wider for other consumers** than the first grep: `grep -rln 'briefs/agents\|\.claude/agents\|"python3"' ~/toolchain/sep --include=*.py --include=*.sh`, and check `test_repo_hygiene.py`, `mutantrole/`, `sep/isolation/`, `LIVE_HOOK_CHECK.md`, and that no `mutate_*` script anchors on `lint_agents.py` text.

## How to present it
- Separate the changed test from the new ones: line 21 is an existing test with an adapted pattern and the same expectation; the two PATH cases are new, written by the coordinator after the code and mutation-checked by step 1. Show the diff of each.
- Ask about "57" as its own one-line question (line 57 is the extraction regex and contains no `python3`; 47 was changed instead).

## Coupling and recording
- The lint change and the four agent files go together: one commit, one reinstall window, one rollback. Until the reinstall, `lint_agents.py` and `test_lint_cases.sh` as shipped are red against the installed files; note that in the regression record so nobody reads it as a regression.
- The repointed run is only a stand-in. After the reinstall: `lint_agents.py` with no argument (installed files) must show 0 problems and `test_lint_cases.sh` as shipped must show 21/21. Run both before the live hook check.
- Update the case count: handoff section 6 said "19 of 19"; change it to 21 when committed, and add it to the plan's Phase 1 table where it is listed.

## What the coordinator did with it
Mutants a and b were each caught by exactly the new case meant for them; the two single-check mutants survived (known redundancy); the lint file was restored and `cmp`-identical (driver: `../k8/lint_mutation_driver.py`). The wider grep found `make_variants.sh` (its sed matched the old hook text and would have produced failure variants that kept the real hook): fixed with a guard and tested on a temp copy. The owner confirmed "47". The unit was committed as `eced31c`, the owner reinstalled the agent files, and the post-install lint (0 problems) and `test_lint_cases.sh` (21 of 21) were run before the live hook check.

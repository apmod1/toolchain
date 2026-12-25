# Reviewer agent: the triage edits of h12_ci.py (2026-12-25)

The coordinator edited `sep/acceptance/mutation/h12_ci.py` after the owner's ruling (A with B per mutant, C rejected; triage fixes 3, 4, 5) and sent the diff to this read-only Opus reviewer. Its findings 1 to 4 were applied (return-code guard, A and BM shown when levels are missing, labels in the 'Bar met' line, wording of B-runner); finding 5 (BM also removes killed mutants the designer called equivalent, as `summarize --classification` does) and finding 6 (BM does not check the owner's spot-check) were handled as wording and counts in the header, and are the OWNER's to rule on. The pre-existing points at the end were NOT fixed (not approved).

Provenance: extracted by script from the agent's own transcript; harness boilerplate removed; MODEL OUTPUT, not an owner ruling.

## 1. The task (verbatim)

You are an independent READ-ONLY reviewer (high effort). Do NOT edit, create, delete, commit, push, or run any test suite, Gradle or mutation script. Allowed: Read, grep, `git -C ~/toolchain diff`, `git show`, and python3 -I one-liners that only read files or import-free parse. Cap yourself at about 25 tool calls. Plain precise prose, no profanity. Label claims [read], [inferred] or [not checked].

TASK: review the UNCOMMITTED diff of `~/toolchain/sep/acceptance/mutation/h12_ci.py` (`git -C ~/toolchain diff sep/acceptance/mutation/h12_ci.py`). It is the CI runner for the H12 mutation run (OD7 rules in `sep/docs/h12/H12_SPEC.md` section 8; workflow `sep/acceptance/mutation/mutation-h12.yml`, which calls `triage` and `final`). The earlier reviewed state is committed HEAD. The owner's ruling of 2026-12-25: bar option A (as written), with option B applied PER MUTANT only to survivors the blind designer argues in writing are unobservable (the designer's argument comes in a classification JSON read by `--classification`), option C REJECTED. The owner approved exactly three triage fixes: (3) the triage prints a projection that uses the classification (column BM = owner's B); (4) an area that a filter empties must not print as `-` (a vacuous pass): it prints `EMPTIED (...)`; (5) the not-killed table gets an 'edited file' column (and a per-file count line). The diff also relabels the runner's own blanket B and C columns as 'B-runner (blanket)' and 'C-runner (rejected)', and updates a docstring; those relabels are NOT among the three approved fixes (they were needed so the new BM column is not confused with the blanket B): say whether they are acceptable.

CHECK, with evidence (file and line):
1. Correctness of the new BM projection: it removes every mutant whose `equivalent` flag is true (set in `mode_summarize` only when the classification entry has `equivalent` true AND a non-empty `argument`). Does it do that regardless of verdict, including for a KILLED mutant that the designer called equivalent? Is that the right semantics for the owner's B (compare with how `mode_summarize`'s own `bar` computes non-equivalent totals)? Any divergence between the BM column and the `bar` block that `summarize --classification` prints?
2. `before`/`mutants` bookkeeping and the printed `(N of M left)` / `(N moved in)` notes: any case where they are wrong or misleading (for example the `elsewhere` row under C, or when `crit` is empty, or an area with no mutant: `no_mutant`)?
3. The flow when `cls_path` is given to `mode_triage` but the run is invalid or T0 fails; when `have_levels` is false; when `sj["classification_given"]` is true but `pj` is empty. Any crash (KeyError etc.)? The key `classification_given` is written by `mode_summarize` into summary.json: verify it exists there with the right meaning.
4. `edited_file`: uses `BY_ID[mid]["edits"][*]["file"]`; any mutant with an unknown id or empty edits that would crash the summary (the not-killed table is built for every non-killed row, and `rows` come from `IDS`)? Is the per-file `collections.Counter` line computed over the right rows?
5. The CLI: `triage` now parses `--classification`; check the argument filtering expression for a mistake (a results folder path that equals an option value, order of arguments, `--final`).
6. The unchanged call in the workflow (`triage "$RUNNER_TEMP/results" --out ...` without a classification) still works and prints the 'no classification file yet' column header. Is anything in `mutation-h12.yml` or `h12_freeze.py` (the freeze list of the driver file) affected by this change?
7. Does anything in the new text contradict an owner ruling: unclear counts as survived and never fails the run; string-search kills do not count; the coordinator never classifies mutants (the designer does)? Does the new wording claim more than the code does (for example 'B applied per mutant')?
8. Anything else wrong in the diff.

Also report, as separate lines, anything in the ORIGINAL (HEAD) code of `mode_triage` or `mode_summarize` that you notice is wrong while you are there, labelled 'pre-existing'.

OUTPUT: a numbered list of findings (blocker / should-fix / nit), each with evidence, then one line: 'safe to use as is' or 'fix first: <items>'.

## 2. The final report (verbatim)

Review of the uncommitted diff of /home/vboxuser/toolchain/sep/acceptance/mutation/h12_ci.py (37 lines added, 15 removed, compared with HEAD 544256e). I only read files. I ran no test, Gradle or mutation script. MUTANTS.json is not in this tree, so I checked nothing against the real mutant list.

FINDINGS

1. Should-fix (the diff opens this path): `mode_triage` ignores the return code of `mode_summarize`. [read]
   - `mode_summarize` returns 2 at line 393 when the classification file is missing, which is before it writes summary.json at line 434.
   - `mode_triage` (lines 483-484) then runs `json.load(open(.../summary.json))` anyway. Two outcomes are possible:
     - It crashes with FileNotFoundError.
     - Worse, it reads a stale summary.json left in the out folder. It then prints a projection whose header says "BM (owner's B): no classification file yet", appends that block to the old summary.md (line 554), and returns 2.
   - HEAD could never reach this, because it passed `None`. Fix: add `if rc: return rc` after line 483.
   - The CI path is not affected. The manual `triage --classification` run, which is the reason for BM, is.

2. Should-fix: BM and the per-file count line are suppressed when `have_levels` is false. [read]
   - Line 525 computes `pj` only if `t0_ok and have_levels`. BM (line 508/513) and A use no level at all, so a single mutant without a level hides the owner's column.
   - The message at line 538 says only "the projection under B and C is NOT given", but A and BM vanish too. For A this is pre-existing, for BM it is new.
   - The approved fix (5) count line is inside `if pj:` (lines 551-553), so it also disappears in this case and when T0 fails. The edited-file column of the not-killed table is in `mode_summarize` and is always printed.
   - Suggested fix: compute A and BM whenever `t0_ok`, and gate only B-runner and C-runner on levels.

3. Should-fix: the relabel is incomplete. [read]
   - Line 551 prints "Bar met under: A .., B .., C .., BM .." using the raw keys. "B yes" next to "BM no" reads as the owner's B.
   - triage.json (line 526) still uses keys B and C, which is acceptable if documented.
   - On whether the relabels are acceptable: yes. They are display-only (no computation changed) and needed once a BM column sits next to the blanket B. They are not among the three approved fixes, so the owner should be told. Line 551 should use the same labels.

4. Should-fix (wording that claims more than the code does): line 541 calls B-runner "an upper bound". [read]
   - That is no longer true next to BM. B-runner removes only rows with level "driver" AND verdict "survived" (line 507).
   - BM removes any row with a designer argument, at any level and with any verdict: survived, unclear, string_only, missing, even killed (line 508).
   - So BM can remove more than B-runner does, and B-runner does not bound it. Say instead "B-runner: every driver-level survivor counted as equivalent with no argument".

5. Should-fix or owner note (item 1, semantics): BM also removes KILLED mutants that the designer called equivalent. [read]
   - It removes them whatever the verdict (line 508 for critical areas, line 513 for elsewhere).
   - This matches `mode_summarize`'s own bar exactly: line 414 has `non_eq_total = total - equivalent` and line 415 has `killed_ne` excluding equivalents. Elsewhere matches too: line 424 filters on `equivalent` and line 425 uses `>= 0.9` with no epsilon, like line 514. Met-ness of a critical area emptied to 0 is the same (share 1.0 at line 418, EMPTIED treated as met in BM), and so is the missing-area rule (`all(a in per ...)` at line 420 versus `no_mutant` at line 518). So I found no divergence between the BM column and the `summarize --classification` bar.
   - It does differ from the wording of the ruling ("survivors the designer argues are unobservable") and of the new docstring and comment ("survivors"). [inferred] The direction is stricter, never looser:
     - In a critical area, removing a killed row cannot turn NOT MET into MET. It can only empty an area into a vacuous EMPTIED.
     - Elsewhere it can lower the share. For example, 9/10 met becomes 8/9 not met.
   - A killed-but-"equivalent" mutant is a contradiction, and line 458 already flags it. Either restrict BM (and the summarize bar) to `verdict != "killed"`, or state in the text that killed equivalents also leave. Owner's call.

6. Should-fix (wording that claims more than the code does): BM counts arguments the owner has not spot-checked. [read]
   - `equivalent` needs only `equivalent` truthy plus a non-empty argument (line 404). `owner_checked` is never consulted for the bar or for BM.
   - The owner's B and OD7.8 (H12_SPEC.md line 140) include the owner's spot-check. The header "BM (owner's B, per mutant)" and "Bar met under: BM yes" therefore claim more than the code checks.
   - Suggest a note such as "(N removed mutants not yet spot-checked)" rather than a gate.

7. Nit (item 2, bookkeeping). [read, line 548] The `before` and `mutants` arithmetic and the conditional expression are correct. It parses as `"" if eq else (moved-in if gt else left)`.
   - B, BM and C never both add and remove in the same row: only C adds, and only to elsewhere.
   - `no_mutant` is tested first, so an area with no mutant never reaches EMPTIED.
   - Small issues:
     - When there are no non-critical mutants at all, elsewhere under B-runner, C-runner or BM prints "EMPTIED (0 of 0 left ...)", although no filter removed anything. Under A it prints "0/0" as met. The A case is pre-existing.
     - Under C, "(N of M left)" for a critical area really means the driver mutants moved out to elsewhere.
     - "Bar met under: ... yes" does not say that some areas were met only vacuously (EMPTIED).

8. Item 3 (flows). [read]
   - Invalid run or T0 failing with `--classification`: summarize still writes `classification_given`, `pj` is `{}`, and nothing in `pj` is indexed, so there is no crash.
   - `classification_given` true with an empty `pj`: `kinds` includes BM but `pj` stays `{}`, so there is no KeyError.
   - The key exists with the meaning "a non-empty classification object was read". It is line 433 now and line 427 in HEAD, unchanged.
   - Nit: an empty `{}` classification file gives `classification_given` false, and the header then says "no classification file yet".
   - Pre-existing: a classification file that is a JSON list crashes `cls.get` (line 403). Ids in the classification that match no mutant are ignored silently, so a wrongly wrapped file makes BM equal A under the header "owner's B".

9. Item 4 (`edited_file`). [read] There is no crash path.
   - `rows` come from `IDS`, which is a subset of the ids in RAW (assert at line 83).
   - At import time, line 85 already reads `e["file"]` for every edit, so a malformed edit fails before any summary.
   - Empty `edits` gives "" (a blank cell, and " N" in the count line).
   - The Counter (line 553) runs over `verdict != "killed"`, the same rows as the not-killed table (line 454). That is correct.
   - The docstring's "(listener, ck_run.py or handoff.py)" is fine. The listener's base name prints as ck-structured-failures.init.gradle.
   - The claim that "a listener mutant is seen in this CI only through the stub harness" is [not checked]. Stage 1 for the listener is test_h12_listener_harness plus test_ck_structured (line 43), and stage 2 runs FULL.

10. Item 5 (CLI, line 582). [read] It is correct for any order of arguments.
    - The filter is positional (`a[i-1]`), so a results path equal to an option value is handled.
    - `--final` is detected anywhere. Using `abspath` on cls is fine.
    - Pre-existing nits, same pattern as `--out`:
      - A trailing `--classification` with no value raises IndexError.
      - A misspelled flag becomes `rest[0]`, the results folder, so T0 then fails rather than an error being reported.

11. Item 6 (workflow and freeze). [read]
    - `mutation-h12.yml` line 214 and line 299 pass no classification. The result is `classification_given` false, kinds A, B, C, the header "BM (owner's B): no classification file yet" with "-" cells, and an unchanged GITHUB_OUTPUT and exit code.
    - The table header and separator both have 5 columns.
    - `h12_freeze.py` parses only the FULL list (line 9), which is unchanged. It hashes h12_ci.py, though. No FROZEN.txt and no ci/mutation-h12 branch exist (`git branch -a`), so nothing is stale now. FROZEN.txt must be generated after this change is committed, and any earlier sign-off on the driver's hash no longer applies.
    - The yml itself is unaffected.

12. Item 7 (owner rulings).
    - "Unclear counts as survived": unchanged. BM never turns unclear into killed, and exit codes are unchanged (line 561).
    - "String-search kills do not count": BM counts only `verdict == "killed"`, and string_only stays not-killed.
    - "The coordinator never classifies": the code only reads the designer's file. The text says the designer classifies.
    - Over-claims: "B applied PER MUTANT to survivors" (lines 480 and 540) versus the code removing killed rows too (finding 5), and the missing spot-check (finding 6). "Upper bound" (finding 4).

13. Nits.
    - The comment at line 483 stops mid-sentence ("a later `triage --classification F` has").
    - The module usage line 13 does not list `--classification` for triage.
    - A local post-run `triage --classification` without `--final` still prints "T1/T2 next automatic wave" and lists retries. Recommend `--final` and `--out` so the downloaded results folder is not overwritten (the default out folder is the results folder).

PRE-EXISTING (HEAD)
- pre-existing: `apply_edits` (lines 98-108) with an empty `edits` list returns `{}` without an AnchorError, so `mode_check` accepts a mutant that changes nothing. That goes against the spirit of OD7.6. Such a mutant would "survive". Whether MUTANTS.json has one is [not checked].
- pre-existing: line 404 uses truthiness. `"equivalent": "false"` (a string) counts as equivalent, and the same holds for `owner_checked` at line 457. It should test `is True`.
- pre-existing: a critical area where every mutant is equivalent prints "1.000 MET" in the summarize table (line 418) with no vacuity warning, while BM prints EMPTIED for the same case.
- pre-existing: A is also suppressed when levels are missing (line 525), and the message at line 538 does not say so.

VERDICT
fix first: 1, 2, 3, 4. Findings 5 and 6 can be wording or labels plus an owner note. The CI path (no `--classification`) is safe to use as it is; the fixes gate only the manual BM triage run.

## 3. Owner ruling on the reviewer's finding 5 (2026-12-25, after reading the coordinator's explanation)

The coordinator recommended that a KILLED mutant never leaves the bar, because a failing test is hard evidence that the difference is observable and an equivalence argument that contradicts it must not silently win. The owner said: "I agree with your recommendation". Applied: in `h12_ci.py`, `r["equivalent"]` is now true only for a mutant that was NOT killed and has a written designer argument; a killed mutant the designer called equivalent keeps its kill, stays in the bar, and is listed in the summary ("the argument is contradicted, check it"). `summarize --classification` and the triage column BM use the same rule. Tested on synthetic data: of 4 argued mutants (2 killed, 2 survivors), only the 2 survivors left the denominator; the 2 killed ones were flagged.

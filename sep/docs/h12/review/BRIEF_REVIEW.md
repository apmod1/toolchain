# Brief: reviewer of the H12 spec (a fresh agent; you only read and report)

## 0. What this is
`/work/H12_SPEC.md` is a DRAFT written by someone else (the "coordinator"). It describes a change called H12 to a build-and-test toolchain: a Gradle listener writes failed-test exception data as JSON, a runner script copies that file, and a renderer builds report rows from it instead of parsing stack-trace text. Nobody has checked the draft. **Your job is to find what is wrong, missing, or unsupported in it, using only the files in `/work`.** Assume it contains errors. Do not praise it, do not summarise it, do not rewrite it.

## 1. Your inputs (everything that exists for you; nothing else may be used)
| Path under `/work` | What it is |
|---|---|
| `H12_SPEC.md` | the draft under review |
| `branch/*` | files exactly as committed on the H12 branch, commit `1d9f19f`: the listener (`ck-structured-failures.init.gradle`), `handoff.py`, `ck_run.py`, three test files, and `branch/notes/*.md` (design notes, owner decisions, open questions, a reviewer's notes, two writers' notes) |
| `main/*` | files from the repository `main`, committed text: `H12_O2_PLAN.md` (the plan), `O3_SPEC.md`, `redirect-build.init.gradle` (the currently installed init script), `ck_run.py`, `handoff.py`, `mutate_h8.py`; and two EXTRACTS: `H11_DECISIONS_51_52.md` and `REVIEW_AND_STATUS_H12_sections.md` |
| `evidence/real-gradle/<task>/TEST-*.xml` | 20 JUnit XML files written by REAL Gradle 9.3.1 runs of a small synthetic Java project (JUnit 4.13.2) by earlier verifiers. The directory name is the Gradle test task of one run (`test`, `testBrokenMessage`, `testBrokenToString`, `testCycle`, `testExit`, `testHalt`); classes under `example.h12` are the synthetic failing tests. This is XML ONLY: it contains no listener JSON, no Android run and none of the project's own tests; Gradle's binary result files were left out |
| `BRIEF.md` | this text |
The spec sometimes cites documents that are NOT in `/work` (a handoff file, CI artifacts, the H10 mutant list, a grant table). For such a claim you cannot check the cited source: mark it CANNOT CHECK (see section 3), and say what file would be needed. Never guess what a missing file says.

## 2. Rules (all binding; if one conflicts with a task, the rule wins)
1. Read files with Read, Grep and Glob. Bash is allowed ONLY for read-only inspection: `grep`, `wc`, `diff`, `sed -n`, `sort`, `python3 -c` for counting or comparing text. Do NOT run the listener, Gradle, Java, any test file, or any program from `/work`. Do not install anything.
2. Do not look outside `/work`. Do not search the filesystem. If you find a path outside `/work` readable, do not read it; mention it in section F of your report.
3. Write exactly one file: `/work/REVIEW.md`. Do not modify, delete or create any other file (including `H12_SPEC.md`). Write REVIEW.md once, complete; if you must correct it, rewrite the whole file.
4. Every statement of fact in REVIEW.md carries a source in square brackets: `[file:line]` for something you read (give the real line number from Read or `grep -n`), `[counted: <command> -> <output>]` for something you computed, `[inferred]` for your own reasoning, or `[cannot check]`. A statement without one of these tags is not allowed.
5. Quote, do not paraphrase, when a verdict rests on wording: copy the exact words (at most 25 words) from the spec and from the file it conflicts with.
6. Do not decide anything the spec leaves to the owner. In section D you say whether the evidence in `/work` supports a recommendation; you do not choose.
7. Do not speculate about the author, the owner, the model, other documents or other sessions. No advice about process, tone or style.
8. No network use of any kind. Do not try to reach anything.
9. When REVIEW.md is written, reply with its path, the number of rows per verdict (section A) and the count of items in sections B to E, and stop. Do not continue improving it.

## 3. Verdict words (use exactly these)
TRUE (the claim matches the files) / FALSE (the files say otherwise) / STALE (was true of an older state; the files now say otherwise) / OVERSTATED (true in part, claimed too broadly) / UNSUPPORTED (nothing in `/work` backs it and it is not marked as an inference or a record in the spec) / CANNOT CHECK (the needed source is not in `/work`).

## 4. Tasks (do all; this order)
**A. Claims table.** For every factual claim in sections 1, 2, 3, 4, 5, 6 and 7 of `H12_SPEC.md` that you can compare with a file in `/work`, decide a verdict. Output ONLY rows that are not TRUE, as a table with the columns: spec location (section and the first five words of the sentence) | the claim (quoted, at most 25 words) | verdict | evidence (tagged as in rule 4) | exact replacement text (required for FALSE, STALE and OVERSTATED). Then one paragraph: which claim groups you checked and found TRUE, with the count. You MUST check at least these thirteen:
 1. every number in the "Caps" bullet of spec section 3 against the listener (`MAX_DEPTH`, `MAX_FRAMES`, `MAX_SUPPRESSED`, `MAX_NODES`, `MAX_MSG`, `MAX_RECORDS`, `MAX_FAILURE_FRAMES`, `MAX_TASK_FRAMES`);
 2. the JSON version 2 field list and the `NODE` shape in section 3 against what the listener writes;
 3. the statement that the listener does NOTHING (and writes no file) when the configuration cache is requested or the flag cannot be read;
 4. the write path: unique temp name in the same folder, rename, mode `rw-r--r--`, never fails the build;
 5. the default timeout: 1200 seconds, the property name, its bounds and the "project timeout wins" rule;
 6. section 4 (`handoff.py`): the size cap, "not counted in the file count", the kept modification time, link/FIFO/folder refusal, the rejected-names behaviour, the freshness rule;
 7. section 5 acceptance conditions of `load_structured` (link, plain file, size cap, freshness, JSON, version, `complete`, shape) against `branch/ck_run.py`, and the matching rule of `sf_pick` (how failures are matched to records; what must be equal);
 8. the table of fallbacks in section 5: which situations switch the WHOLE run to the text path and which only ONE failure; and what is written to the coordinator-only record;
 9. the four "row differences" (a) to (d) in section 5: are they real, complete, correctly described? Look for a fifth;
 10. section 7 item 1: the claims about `main` versus the branch: how `main/ck_run.py` differs from `branch/ck_run.py` in the regions H12 touches (give counts), and the `mutate_h8.py` anchor claim: does the quoted anchor text occur exactly once in `main/ck_run.py` and how often in `branch/ck_run.py`? (`main/mutate_h8.py` shows the anchor);
 11. section 7 item 2: the hazard of putting the listener inside the existing O3 block of `main/redirect-build.init.gradle` because of its first lines (`if (ccRequested) return`). Read both files and state exactly what a `return` at that place does in that structure, whether the recommended placement (a second top-level `allprojects` block after O3's) is sufficient, and any other interaction between the two blocks (names, `configureEach`, `executable`, the timeout, `doFirst`, `jvmArgs`);
 12. the Q12 / J18 statement in the spec's status block against `main/O3_SPEC.md` (the J18 row and row 12 of section 6) and `main/H11_DECISIONS_51_52.md`; and section 8's table against `main/H12_O2_PLAN.md` section 4.4 (is every id, question and recommendation copied faithfully? is the status column right?);
 13. every statement in spec sections 3 and 6 about what REAL Gradle runs showed (the XML `message` attribute is the exception type plus `": "` plus the message and not `toString()`; a class-level failure arrives as a test named `classMethod`; how line ends appear in the XML; tests that exit or halt the JVM are reported as skipped; what a cause cycle did) against the XML files in `evidence/real-gradle/`. For each, name the XML file and line that shows it, or say that these files do not show it (they hold XML only; they cannot show anything about the listener's JSON, the Android task, or the CI results).
**B. Gaps.** What a person deciding whether to install H12 needs and the spec does not give. Each item: one sentence, the evidence that it matters [tagged], and where in the spec it belongs. Consider: failure modes and what the agent-visible report shows in each; interaction with the Android test task or other projects `[inferred]` if nothing in `/work` says; file location and permissions; what happens on a killed JVM, a hung JVM, a timeout; memory and size; the order of events between the listener, the copy-over and the renderer; how the spec's claims about "closed" and "not closed" cases map to cases in `branch/test_ck_structured.py` (list test case names that cover each, and any claimed property with no test).
**C. Contradictions.** Pairs of statements that cannot both be true, between the spec and any file, or between two files in `/work` where the spec relies on both. Quote both sides.
**D. Decisions.** For each open decision in spec section 8 (OD2, OD3, OD5, OD6, OD7, OD8, OD9, OD11, H-1, H-2, H-3): does the evidence in `/work` support the stated recommendation? Say SUPPORTED / PARTLY / NOT SUPPORTED / CANNOT CHECK, with the evidence, and name any consequence the spec leaves out. For OD2 compare what `branch/ck_run.py` does with a `partial` node against what the recommendation says, and state precisely what the agent would see in each case.
**E. Risks.** At most ten risks of landing H12 as the spec describes, ranked, each with the exact mechanism and the evidence. Include security risks (what a test could do to the file, the listener, the runner) and operational ones (install, rollback, a failed listener). Tag what is inferred.
**F. Could not check.** A flat list: each thing you could not verify and the file you would have needed.

## 5. Output format (exact)
REVIEW.md must start with the line `# REVIEW` and contain, in this order, these level-2 headings with exactly these titles: `## Result` (at most 120 words: how many rows per verdict in A, the three most serious findings, nothing else), `## A. Claims`, `## B. Gaps`, `## C. Contradictions`, `## D. Decisions`, `## E. Risks`, `## F. Could not check`. No other headings. At most 600 lines. Plain Markdown tables and lists.

## 6. If something is unclear
Do not ask. Choose the stricter reading, state which reading you took in section F, and continue.

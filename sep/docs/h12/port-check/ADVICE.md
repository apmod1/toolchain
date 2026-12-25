# Recreating the three-way-merge assurance for the H12 port (advice, 2026-12-25)

Labels: **[read]** I read it in a file or git object, **[ran]** I ran it and saw the output, **[inferred]** my reasoning, not checked.
Nothing in `~/toolchain` or `~/ck-h10-ci` was written. Every file came out through `git show` into
`/tmp/claude-1000/s/027947060348/scratchpad/mergeadvice/f/` [ran]. The runnable procedure is
`/tmp/claude-1000/s/027947060348/scratchpad/mergeadvice/recreate.sh`, with its two helpers `hunkcheck.py` and `astcmp.py`
in the same folder. A test run of it is in `.../mergeadvice/run1/` and reproduced every number below [ran].

## 1. Bottom line

- **ck_run.py: the plan's assurance can be rebuilt almost entirely, and cheaply as hell.** The trick is to use the right base.
  - The commit merge base `9543e08` gives 4 conflicts.
  - The round-3 runner, which is byte-identical on both lines, gives a **clean** merge.
  - Diffing the committed port against that mechanical merge leaves a residue of 13 regions. Every region except one maps to a spec ruling or to a round note of the boxed agent.
  - Every O1 (main-side) hunk is present, intact, in the port.
- **handoff.py: full assurance.** The port, the trivial merge and the branch are the same bytes.
- **Listener: only two-way assurance is possible.** There is no main-side history. Code changes map to rulings, but several factual caveats in the comments were silently lost.

## 2. The merge base: why `git merge-base` is the wrong damn base here

- `git merge-base 1d9f19f 102eb4d` = `9543e08` [ran].
- Between that commit and the branch, ck_run.py changed in only two commits on the branch side [ran]:
  - `2ce8fc6` (the round-3 candidate);
  - `a23d732` (H12).
- On main, round 3 landed separately as `6e5df1d` [ran].
- sha256 of `sep/runner/ck_run.py` at `6e5df1d`, `b7a06a7` (where the H12 branch starts) and `2ce8fc6` is the same for all three: `e308e5f4e43b...` [ran].
- So the round-3 change is in both parents, committed twice. With the commit base it shows up as the same edit on both sides, which overlaps with H12 edits and gives conflicts.
- The spec itself already measures the branch "against the round-3 base" (section 5 heading) [read].
- **Correct file-level base: `6e5df1d:sep/runner/ck_run.py`.** The choice is [inferred] from the sha equalities; everything after it is [ran].

| Run | ours | base | theirs | Result |
|---|---|---|---|---|
| A | `102eb4d` | `9543e08` (commit merge base) | `1d9f19f` | **4 conflict hunks** (rc 4; `diff3 -m` the same). Inspected: in all four, main's side is the round-3 text and the branch side is round-3 plus H12 [ran] |
| B | `102eb4d` | `6e5df1d` (round-3 file) | `1d9f19f` | **clean (rc 0)**, 867 lines, sha256 `96559aaeb8d7...`. The same bytes from myers, patience, histogram, minimal and `diff3 -m`; it parses with `ast` [ran] |

- `1d9f19f` and `78b9a1d` hold the same bytes for all three program files, so the choice between the two branch commits does not matter [ran].
- Side sizes against the base [ran]:
  - main side: 7 hunks, 99 changed lines (this matches the review's "99");
  - branch side: 15 hunks, 211 changed lines.
- Run B's result, M, has the plan's exact property by construction: `diff main M` holds only H12 hunks, and `diff 1d9f19f M` holds only O1 hunks.

## 3. Residue: the committed port against M (each hunk sorted)

- `diff -U2 M port` gives 13 regions, 55 lines out and 127 lines in [ran].
- The AST comparison (`astcmp.py`: top-level definitions, docstrings and layout ignored) gives [ran]:
  - 98 SAME, 7 CHANGED, 15 new, 0 removed;
  - one placement difference.
- Everything in the line residue falls inside those 7 changed definitions, the 15 new ones, a pure move, or comments/docstrings [ran].
- Buckets: **S** = required by the spec, **RN** = round 2 or 3 instruction to the boxed agent (`ROUND2.md` as given to it, NOTES2/NOTES3), **AG** = the agent's own anchor-uniqueness precaution (round-1 NOTES, OPEN 7 and line 45; not a spec ruling), **OPEN** = marked `OPEN:` by the agent, never ruled on, **X** = UNEXPLAINED.

| # | Residue region (port side) | What | Bucket and source |
|---|---|---|---|
| 1 | import line | `+stat` (refusal reasons), `+functools` (the partial) | RN (round 2 item 3) and S (OD6) [read] |
| 2 | `COPY_OUTCOME`, `SF_COPY_WHY`, `SF_MAX_BYTES_COPY`, `copy_refusal_why`, `collect_outputs` | the copy outcome goes to record.json; per-cause refusal reasons; reset per call; the `copy_results` call text intact with a `copied = ` prefix | S (R3, which explicitly allows the prefix), RN (round 2 item 3, round 3 item 2); **OPEN**: key names `copy_count` and `copy_rejected` [read] |
| 3 | `UnreadableResults`, `parse_results` moved above the SF block | AST-identical, only the position differs | X but neutral: no reason is recorded anywhere; the AST shows it is a pure move [ran] |
| 4 | `SF_MAX_BYTES` | 8,000,000 becomes `8*1024*1024` | S (R2, 13.3: the owner chose 8 MiB on 2026-12-21) [read] |
| 4 | `SF_MIN_MTIME` comment | "and unit tests" removed | comment only (AST SAME) [ran] |
| 4 | `SF_TASK`, `SF_STOPS`, `SF_DEFAULT_TIMEOUT_S`, four `SF_SENTENCE_*` | the expected task; the closed enum; "20" derived from the constant; the sentences | S (13.1/R5, OD5 C, OD5 sentences, OD5-b). **All four sentences occur byte-for-byte in the spec** [ran] |
| 4 | `SF_FILE_RE`, `SF_MAX_CAUSE_ROWS`, `SF_CAUSE_CHARS` | respelling aids for `sf_rows` | S (H-1) [read] |
| 5 | `load_structured(..., expected_task)`, `"wrong task"`, the `task_stop` flag | | S (13.1, OD5 C "Renderer" bullet); **OPEN**: a fourth keyword of `load_structured` [read] |
| 6 | `sf_frames` docstring | rewording | docstring only (AST SAME) [ran] |
| 7 | `sf_rows` respelled | | S (H-1). The 3 H10 anchors count 2 on M and 1 on the port [ran] |
| 7 | `did_not_finish_line` | truth table, specific-wins, runner sentence | S (OD5, R13, OD5-b) [read]; the logic matches section 11 at reading level [inferred] |
| 8 | `filter_results` signature with `stop`, `expected_task`; `stop.update`; the `SF_COPY_WHY` substitution | | S (OD5 placement and plumbing, 13.1), RN (round 2 item 3) [read] |
| 8 | the `want` loop rewritten as a generator (`case`, `key`), `left` removed | | `left`: S (R7). The generator: AG, which keeps `for tc in root.iter("testcase")` unique (round-1 NOTES line 45) [read]; no anchor in the H10/H8/handoff lists requires it [ran: counts are 1 on M as well] |
| 9 | the count check becomes "one record and one case"; `pop(0)` removed | | S (R7) [read] |
| 9 | `if top is not None: body = ""` and main's `while pos < len(body):` restored; the `frames,...` init moved down | | round-1 DEPARTURES ("text-path loop line kept as on main") [read]. **Equivalent only by reading** [inferred]: neither the line diff nor the AST can prove it |
| 10 | `global SF_MIN_MTIME` moved to the first line of `main()` | | **X: UNEXPLAINED.** No spec text or note asks for it. Effect [inferred]: the freshness threshold is taken before `classify`, a slightly wider window; it now also runs for ck-mutant. Probably harmless under R8 (the wrapper wipes test-results), but it is an unapproved behaviour change |
| 10–12 | `stop_info`; `run = failed = skipped = 0`; `functools.partial`; `dnf`; second `del`; append | | S (OD5 placement, OD6 with the comment naming `mutate_h8.py` line 17) [read]. The zero init is needed so that `did_not_finish_line` can read `failed` after `UnreadableResults` [inferred] |
| 13 | record.json gets `**COPY_OUTCOME` and `task_stop` | | S (R3; OD5 C "the value also goes into record.json") [read] |

- **Anchor recount on the port** [ran]:
  - H10 list (`ci/mutation-h10c:scripts/ci/mutation/MUTANTS.json`, 37 edits): all 37 count 1. On M exactly H-1's three count 2.
  - `mutate_h8.py`: 13 of 13 count 1. "hidden file names show frames" counts 0 on M and 1 on the port, which is the OD6 respelling doing its job.
  - `mutate_handoff.py`: all 16 ck_run/handoff anchors count 1.
  - `mutate_sandbox.py`: 1 of 1.

## 4. The other direction: is every side hunk still in the port?

- `hunkcheck.py` takes each `git diff -U0 --histogram` hunk of base→side and checks its post-image in the target. STRICT means it is found with 2 lines of context on each side; BLOCK means the lines are found but the context differs; PARTIAL k/n and ABSENT as the names say.
- Sanity check: on M, 7/7 main hunks and 15/15 branch hunks are STRICT [ran].
- **Main (O1) hunks in the port: 7/7 STRICT** [ran]. Independently, the AST shows every O1 definition unchanged between main and the port [ran]:
  - changed by O1: `prune_for_test_role`, `prepare_tree`;
  - new in O1: `KEEP_TEST`, `ALLOWED_SRC`, `refuse_tree`, `printable`, `check_source_sets`.
  - main against the port is CHANGED only in the import, `collect_outputs`, `filter_results` and `main` (all H12) [ran].
- **Branch (H12) hunks in the port** [ran]: 2 STRICT, 2 BLOCK, 5 PARTIAL, 6 ABSENT.
  - Every non-STRICT row lies inside a residue region of section 3 (import, `copy_results` prefix, the SF block 141 of 165 lines, the `filter_results` signature and docstring, `want`, the `while` line, `scratch=`, the call, record.json).
  - So nothing of the branch was dropped outside a listed region.
  - Within a region, "changed on purpose" rests on the mapping in the table, not on the tool.

## 5. handoff.py

- `9543e08`, `6e5df1d` and `102eb4d` hold the same bytes (`b5074bcf...`) [ran]. Main never touched the file.
- The merge is therefore exactly the branch file, and `cmp` shows the port is byte-identical to it [ran]. That is full assurance.
- **Spec discrepancy (document only):**
  - The R2 row says the port "is not a pure byte copy of `handoff.py`".
  - In fact the branch already has `MAX_FAILURES = 8 * 1024 * 1024` [read], and the alignment landed in ck_run.py's `SF_MAX_BYTES` (as 13.3 says).
  - The R2 row should be corrected.

## 6. Listener (`ck-structured-failures.init.gradle`)

- The file does not exist on main, so the only checks possible are branch against port and a mapping to rulings [ran]:
  - 183 lines become 295; 17 hunks.
  - With `//` comments and blank lines stripped: 123 code lines become 210, 15 hunks, +110 −23.
- The 23 removed code lines are [read]:
  - the `int[]` budgets and the `synchronizedList`, now under one lock;
  - the `getStackTrace` and `st[m].equals` handling of a null element (13.2);
  - the second read of `d.message` (13.2);
  - `MAX_RECORDS` handled inside the lock;
  - the anonymous `TestListener` with unguarded `afterTest` and `afterSuite` bodies (R10: whole bodies guarded, `noteDropped`);
  - the inline `doc` build (E1 doc holder, R11 budget, `complete` under the lock).
- Mapping them to the round-1 REQUIREMENT list is plausible [inferred]; I did not read the new bodies line by line.
- **Lost caveats and facts in the comments:** 47 branch lines do not occur in the port. Round 3 restored only the UNVERIFIED pair. These are still gone [ran: grep counts branch→port]:
  - `@AfterClass` and `initializationError` as class-level shapes (2→0, 1→0);
  - ArrayComparisonFailure's `toString` having no type prefix (1→0);
  - the exact configuration-cache failure text "Could not load the value of field parameterTypes" (1→0);
  - "two verifiers; round 2" (1→0);
  - "the unfinished test is not reported yet" (1→0; arguably superseded by OD5);
  - "callbacks may come from different threads" (1→0; superseded by 13.4).
- The owner decides whether any of these must come back, the same way round 3 item 1 did.
- **Groovy AST: not worth it.** It could be done with the Groovy 4.0.29 jars and `CompilationUnit` up to the CONVERSION phase. But a line-level match after stripping comments already isolates the code changes. The semantic layer for the listener is the w1 behavioural harness on the SHIPPED source (OD7.1, R19), plus the real-Gradle CI [inferred].

## 7. The options, judged

| Option | Cost | Strength | Blind spots |
|---|---|---|---|
| A. `git merge-file` with the round-3 base, plus the residue diff and mapping table (sections 2–3) | minutes; the table needs about an hour of human review | it recreates the plan's property exactly for M; the residue is small and fully listed | it rests on the base choice being right; "on purpose" inside a hunk needs a human to read the mapping |
| B. Per-hunk presence check in both directions (`hunkcheck.py`) | seconds | catches a dropped side hunk anywhere; context-strict | line-based: reformatting or renaming shows as PARTIAL/ABSENT and must be mapped by hand; a hunk present but neutralised elsewhere (for example a later `return`) passes |
| C. AST per definition (`astcmp.py`) | seconds | ignores comments, docstrings and moves; proves the O1 functions untouched and that the `parse_results` move and the `sf_frames` docstring are no-ops | coarse (a whole function is CHANGED for a one-token edit); blind to comments (which is where the listener lost its caveats); cannot judge equivalence of restructured logic (the `body = ""` change) |
| D. Anchor recounts (four mutation lists) | seconds | proves the mutation runs remain valid; it explains the respellings forced by OD6 and H-1 | says nothing about behaviour |
| E. Semantic backstop | already done or planned | suites, the H-3 compat suite, the round-3 and H12 mutants, h10real on the merged tree | only as good as the sheets |

## 8. Cheapest procedure that comes closest to the original (recommended)

1. Run `recreate.sh` (steps 0–6). Store `SHA256SUMS`, `M.ck_run.py` sha256 `96559aaeb8d7...`, `RESIDUE.diff`, `O1_in_port.txt`, `H12_in_port.txt` and the AST outputs.
2. Turn the table of section 3 into a committed residue record. One row per residue region, with its ruling (spec section, ROUND file, or round-1 NOTES line). Quote the sha256 of M and of the port.
3. **Put the three items that are not owner rulings to the owner:**
   - X: the `SF_MIN_MTIME` move (approve it, or revert it to its position after the `assert`);
   - X: the `parse_results` move (cosmetic);
   - AG and OPEN: the `want` generator respelling, the record.json key names, and `expected_task` on `load_structured`.
4. Add the anchor recount (section 3, last bullet) to the record.
5. For the listener, put the lost-caveat list of section 6 to the owner, and rely on the w1 harness and CI for its code.

**What a skeptical reviewer still won't be sure of afterwards:**
- that `6e5df1d` is the right base (it is justified by sha equality, but it is a choice);
- that the restructured code inside the 7 changed definitions is behaviour-equivalent where it claims to be (the `body = ""` change, the `want` generator, the R7 rewrite). Only tests and mutants back that;
- that the OPEN items are what the owner wants;
- that comment content was preserved (no tool here judges prose);
- for the listener: anything beyond "every code change maps to a requirement name".

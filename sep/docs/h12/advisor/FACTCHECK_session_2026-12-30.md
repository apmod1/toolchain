# Agent report: FACTCHECK_session

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. Exception: two sentences were redacted by the coordinator, as marked. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-30T20:15:27.339Z)

# Fact check of the H12 records, whole session (02:57 to 20:11 UTC, 2026-12-30)

## Verdict
**Do not commit yet.** Two sentences in the status document must change first. One breaks the rule that keeps the CI-secret matter out of git; the other gives a restart method that will not work.

The core facts are right:
- **Matched to evidence:** commits, hashes, push time, mutant counts, shard numbers, check results and approvals.
- **Owner quotes:** every quote from this session in the status document is exact.
- **Runner:** the committed diff (`faad8cf` to `bc1c4b9`, runner files plus `Q17_PINS.md`) hashes to the reviewed `775064b0...`.
- **Agent reports:** all 18 long reports are in `h12/advisor/` unchanged. I did not compare one two-line reply by script, but its text is there.
- **Plan copies:** the repo and home copies are identical.

Files: STATUS = `/home/vboxuser/toolchain/sep/docs/REVIEW_AND_STATUS.md`, PLAN = `/home/vboxuser/toolchain/sep/docs/H12_O2_PLAN.md`, HANDOFF = `/home/vboxuser/SESSION_HANDOFF_AGENT_BUILDING.md`, MEMORY = `/home/vboxuser/.claude/projects/-home-vboxuser/memory/h12-resume-2026-12-25.md`.

# Required

**R1. STATUS line 952: CI-secret statement in a git document, and a wrong restart method.**
- [Coordinator redaction: the sentence this bullet quoted belongs only in the handoff and is not repeated here. It was only in the uncommitted diff, so nothing had leaked.]
- "Started again from the Actions tab" will not work. GitHub's documentation says: "To trigger the `workflow_dispatch` event, your workflow must be in the default branch." `main` has no root `.github` folder; the file there is `sep/acceptance/mutation/mutation-h12.yml`.
- [Coordinator redaction] Replace that whole sentence with:

> If the run has to be repeated, it needs a new push to `ci/mutation-h12b` (a new commit), never "Re-run jobs". The "Run workflow" button is not available, because the workflow file is not on the default branch; the workflow header's "(start a new push or dispatch)" is wrong on that point and is to be corrected in the template on `main`.

**R2. STATUS line 950: contradicts line 952.** Replace "both are in `~/ck-h12/mut4-2026-12-30/`, not yet in git" with:

> both are in `~/ck-h12/mut4-2026-12-30/` and, since the push, on the branch `ci/mutation-h12b` (not on `main`)

**R3. STATUS line 950: "That two-line change had no second reviewer."** `9db025f` changes six lines in two files (5 and 1, by numstat). Replace with:

> That change (six lines in `mutation-h12.yml` and `build_branch.sh`) had no second reviewer.

**R4. STATUS line 950: "each box was reviewed for leaks and its input tree sha256 approved by the owner before launch".** The reviewed trees were not the launched ones. The review saw `04ee5333...` (mut3) and `e96cc456...` (mut4), and text fixes followed. Replace with:

> each box was reviewed for leaks (trees `04ee5333...` and `e96cc456...`); small text fixes from those reviews followed (two in `mut3`, one clause in `mut4`) and were not reviewed again; the owner approved the final input tree sha256 before each launch: `7a10bc7d...`, `1cc14452...`

**R5. PLAN line 8 (new bullet).**
- **Wrong content:** sheet 6, its suite and the listener changes are not "since the update above". They date from 12-28 and 12-29, and line 7 already records them.
- **Stale instruction left standing:** line 7 still says "Next, in order: finish and commit the R4 runner change ...", and nothing marks it historical.
- **Shifted references:** the extra line moves everything below by one. Line 7 cites "lines 294 and 296" and STATUS line 783 cites plan line 294; those passages are now at 295 and 297.

Delete line 8 and append this to the end of line 7:

> **[UPDATE 2026-12-30, later: the R4 runner change is committed (`bc1c4b9`) and the owner approved the OD7.5 sentence; the runner has a closing baseline per shard, a shard deadline and 32 shards (`9db025f`); mutant list v2 (355 mutants) is designed and approved by the owner; `ci/mutation-h12b` (`022f3aa`) was pushed at 19:51 UTC and no result has been read. Next: check that the run is valid, the auditor, the classification, the owner's ruling on the bar, the real-Gradle survivor run last. H12 is still NOT installed and NOT closed; O2 and track S are not started. The "Next, in order" list in the marker before this one is historical. Current state: the last section of `sep/docs/REVIEW_AND_STATUS.md`.]**

Then copy the file to `/home/vboxuser/H12_O2_PLAN.md` again.

**R6. HANDOFF item 48, update bullet: "its 6 local commits are public as history of this branch".** HANDOFF section 15 point 11 calls the repositories private. Replace "are public as history of this branch" with:

> are on GitHub (private repository) as history of this branch

**R7. HANDOFF item 47, "Saved outside git".** `~/ck-h12/r4-2026-12-30/change.diff` is `80612e45...`, the version before the "started" line. Append:

> The `change.diff` there (`80612e45...`) is the version BEFORE the "started" line; the committed one is `775064b0...`, in git as `bc1c4b9`.

**R8. MEMORY: durable items lost in the rewrite.** "No v1 result carries over" and the two fix-record paths are now in none of STATUS, HANDOFF or memory. Add:

> - Owner rules for this run: a full run of ALL mutants, `test_h12_limits` against every one; list v1 stays in git unchanged and no v1 result or classification carries over; a timed-out case next to a real named failure stays killed; every `unclear` caused by `test_frames` is listed, never counted killed or equivalent; a mutant leaves the bar only one by one, with an argument and `examined_by`.
> - Accepted from the anchor report: D1, D2 (a change record the owner approves), D3, D5, D7, D8; D4 floor; D6 one combined full run.
> - Fix records: `~/ck-h12/bugfix-2026-12-25/NOTES.md`, `~/ck-h12/depthfix-2026-12-28/NOTES.md`.
> - The auditor can only flag a kill downward, for the owner to rule, and works before the designer gets the survivor list.

**R9. STATUS: missing rulings, outcomes, limits and errors.** Insert after line 952, before "After the runner change":

> **Additions from the fact check of the whole session (2026-12-30).**
>
> **Owner's words not recorded above.** Agents for the R4 amendment: "1. yes". Closing baseline: the coordinator had advised against it. Shards: he first ordered "32 shards across multiple jobs (with max-parallel: 24)", then corrected the reading to the smallest count that fits. Designer: "Let's do designer box for mutant list v2 then". Launch of `mut3`: "Yes" (06:37 UTC); follow-up round: "Yes"; the F4 wording: "No this needs to be fixed."; launch of `mut4`: "Yes" (17:40 UTC). `test_frames` trial and shard simulation: "YES". Local commits: "yes". Branch build: "GO" (read as build only). Records: "Then commit and push except handoff." and "It should not just be today's work. It should be this entire session."
>
> **330 minutes.** The owner asked where the limit comes from. It is only in the workflow, first in `b531777` (2026-12-25); no ruling or reason is recorded. That it was chosen to stay under GitHub's 6 hour job limit is the coordinator's inference.
>
> **Agent outcomes.** The runner reviewer said "not safe to commit" twice (an expired wait counted as a kill; a lost record could let a retry turn `unclear` into a kill), then "safe" twice. The Sonnet agent's 21 shards were rejected (reviewer's estimate: 94 percent chance of an overrun). The designer ran as `claude-sonnet-5-6`: `mut3` 06:37 to 07:11 UTC (349 mutants), `mut4` 17:40 to 18:20 UTC (355); the coordinator's log audits were clean. The blind list review first said "not ready" (two re-anchored entries did not show their fault), then "ready for the owner". In round 4 the designer moved six new mutants from `other` to stricter areas; the coordinator left that choice to the designer and told the owner.
>
> **Owner's review points before "APPROVED."** (1) The two equivalent mutants stay in the list and are ruled on after the run. (2) The overlap of `complete_lock_root_read_removed` is real. For the six mutants that narrow a `catch` to `IOException`, the coordinator expects a kill, not `unclear` (from reading, not run). (3) Many `level` and `expected_effect` claims rest on reading and stubs. NOT verified: that a stub can override `getSuppressed` through the Groovy metaclass (`partial_get_suppressed_lost`, `isolate_suppressed_exception_only`). (4) The O3, Android and rollback checks are not done; they gate the install, not the list.
>
> **For whoever judges the run.** `runner_stub_no_time_limit` can hang and then counts as a survivor. `stop_second_from_disk` makes two faults (reads from disk and drops a lock). A mutant that was running when a machine was lost is `unclear` for good. A mutant deferred in both waves is missing and counts as not killed. A step that overruns 330 minutes loses all kills of its shard. A disk that fills in mid-suite, or a JVM out of memory, could look like a marked setup kill. If both the result file and the closing record of a shard are damaged, a retry could still turn an `unclear` into a kill. The result files now also hold `{"started": ...}` lines, so older analysis scripts that expect an `id` on every line fail (known: `h12/advisor/codefix-h12_ci-2026-12-25/check_fixes.py`).
>
> **Expected deferrals at 32 shards (simulation, 52 guessed times, all shards alike).** With 774 s for `test_h12_limits`: 0 on a median machine, 4 on the slowest, 28 on the slowest with one hang per shard. With 1140 s: 42, 98 and 123. This replaces the figure of 37, which was for 28 shards and 305 mutants.
>
> **Coordinator errors.** (50) The owner was told that nothing would be committed before he saw the diff; the diff he was sent (`80612e45...`) did not have the "started" line, and the final one (`775064b0...`) was committed on his order without being shown. (51) The fact check was first ordered for the latest work only; the owner widened it to the whole session. (52) The first draft of these records held a statement that belongs only in the handoff, a wrong way to restart the run, a plan insertion that shifted cited line numbers, and a memory note that had lost owner rules; the fact check found them before the commit.

**R10. HANDOFF item 49: missing practical warnings.** Add:

> - **Before unpacking:** `/` had only 638 MB free (98 percent) at about 20:15 UTC; `/media/temp_storage` had 2.6 GB. Artifacts are kept 14 days on GitHub, so download them before about 2027-01-13.
> - **If the run must be repeated:** a new commit pushed to `ci/mutation-h12b`; "Run workflow" is not available (the workflow is not on the default branch).
> - **Reading the results:** skip the `{"started": ...}` lines; see "For whoever judges the run" in the status doc.

# Recommended

1. **STATUS line 928, stale title.** Replace "R4 option A chosen" with "R4 built, mutant list v2 approved, mutation run pushed (results not read)".
2. **STATUS line 932, Commits.** Append: "[Later: `bc1c4b9`, `742d6ab` (records), `9db025f` and `c2b4207` (records) followed. All six reached GitHub at 19:51 UTC as history of `ci/mutation-h12b`; `origin/main` stayed at `ad19439` until the records commit.]"
3. **STATUS line 948.** After "re-simulate the shard count when list v2 exists" add "[done, see "Mutant list v2"]".
4. **STATUS line 952.** Replace "The push published the six then-unpushed `main` commits" with "The push put the six then-unpushed `main` commits on GitHub (private repository)".
5. **HANDOFF item 49, `main` bullet.** It reads as if the push had happened. Replace with: "`main` and `~/.claude`: the owner ordered commit and push of the fact-checked records (not this handoff); check with `git log origin/main..HEAD`."
6. **MEMORY, stale list.** Extend "stale runbook v14 lines" to "stale runbook v14 lines (listener and candidate hashes, `ck_run.py` citations, lines 40, 1241 and 1304), the older `ci/merged-h12` run".

HANDOFF header lines 3 and 5 are correct. The MEMORY.md line is accurate.

# Before the commit
- **Secrets:** a pattern scan of the toolchain diff found none, and the memory diff has no added line mentioning a token or secret. The only problem is R1.
- **`~/.claude/settings.json` is modified** (plugin, status line, model entries). The recorded practice is to leave it out, so stage only the two memory files.

# Not verified
- The state of the run on GitHub.
- The coordinator's statement to the owner that a `javap` check showed `MarkedVerificationException` extends `GradleException`. I did not find that output; the designer's notes list it as an assumption.
- Simulation figures and agents' test counts: I compared them with the saved outputs and reports and did not rerun them.

No tool call was denied by a permission rule. I changed nothing under `/home/vboxuser`. I did not use the advisor tool.


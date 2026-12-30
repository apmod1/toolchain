# Agent report: ADVISOR_ci_before_designer (2026-12-29 to 12-30)

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-29T03:13:59.852Z)

**Verdict: run the merged-tree CI before the designer.** Two changes to `run_suites.sh` must come first. I only read files; I ran no suite, build or CI. `gh` is not logged in here, so the CI times below come from commits, artifact timestamps and the status doc, not from the GitHub run page.

## 1. How the first round was ordered (UTC)

| Step | When |
|---|---|
| Port and acceptance fixes (`6442c6e`, `68dc118`, `b3a0434`) | 12-24, 23:02 to 23:05 |
| `ci/merged-h12` (`641fe9f`) committed | 12-24, 23:06 |
| CI artifacts stamped | 23:09 to 23:17 |
| Designer round 1 | 12-25, 00:17 to about 01:04 |
| Designer round 2 | 02:18 to about 03:30 |
| `ci/mutation-h12` (`62fbdf7`) committed | 05:03 |

- The first round was CI, then designer, then mutation. The handoff order (items 44 and 45) is the departure from that.
- H12_SPEC line 190 item (4) puts merged-renderer compatibility before the mutation runs. It says nothing about the designer.
- `H12_O2_PLAN.md` Phase 2 originally put everything on one branch, so no written rule fixes CI against designer.

## 2. Cost of a late defect

- **Found before the designer:** one listener fix and one more CI run. The earlier suite loop took about 6 minutes, and the whole run roughly 12.
- **Found after the designer:** the fix can break anchors or change what a mutant means. `8dc7851` alone broke 9 more v1 anchors (12 of 305 in total). That means another box round, review, change record and hash approval.
- **Found after the mutation run:** that full run is void as well.
- **Cost of going first:** almost nothing. Editing the mutant list does not touch the code the CI tests.

## 3. What the CI can and cannot detect about the listener changes

**It can detect:**
- **Removed `dir.mkdirs()`.** This is the change most in need of real Gradle. The project is a fresh copy, so the folder exists only if Gradle made it before the root `afterSuite`. `run_project.sh init` fails without `test/ck-failures.json`, and the `h10real` init run has the same check.
- **A gross hang or error** from `outputLocation.get()` and the write now running under the lock.
- **Regressions** in normal records, the frame budgets, file mode, leftover temp files, and the empty-record flag for killed or hung tasks. The cycle probe also exercises the default timeout, but it is informational and never fails the job.

**Its real-Gradle part cannot detect:**
- **G19:** no case makes `getRawFailure` return null.
- **The warn line:** no case passes a bad `ck.testTimeoutSeconds`; the probe passes a valid 30. Nothing checks that the line is absent in a normal run either.
- **The depth fix (25 kept, 26th cut):** `chain25` is over the 20,000-frame budget either way, so it is partial with the old and the new code.
- **The G22b race:** nothing provokes it.
- **The missing-`type` and missing-`dtype` renderer fixes:** I saw no case for them.
- **Android, the O3 launcher, the runner, and a null suite class name.**

Those listener points rest on the stub suites, so the new suite has to be in the CI loop.

## 4. Will it run unchanged on current main?

It would run, but a green result would mislead. Needed first:

1. **`test_h12_limits.py` is missing from `sep/acceptance/structured/run_suites.sh`.** It would be silently left out, not even listed as ABSENT.
2. **The loop's `timeout 15m` is too short for it.** The w6 audit (`/home/vboxuser/ck-h12/w6-audit-2026-12-28/REPORT.md` line 162) reports about 19 minutes for a full run against the fakes, and G53 alone is allowed 1,500 s. Adding only the name risks a false red. Give this suite its own limit, for example 40 minutes; the 90-minute step has room. A time-limit failure in G30 or G53 is not by itself a listener defect.

**No change needed, from reading:**
- I found no expectation in `accept.py` made stale by the listener changes. It reads the budget constants from the listener file, and those are unchanged.
- The `accept.py` stub for `handoff` still fits, because the `ck_run.py` diff adds no import.
- `sep/acceptance/structured` and `sep/acceptance/h10real` are identical between `641fe9f` and main.
- The limits suite finds Java and the jars through `JAVA_HOME`/`PATH` and `GROOVY_JARS`, as the harness suite does.

**Optional:** a check that `gradle-init.log` does not contain `no DEFAULT test timeout was set`. As an acceptance expectation, it would need the owner's approval.

## 5. What to commit and push first

- `main` is clean and equals `origin/main` (`93d9518`), so the code under test is already pushed. Only the `run_suites.sh` change must be committed to main, then pushed on the owner's word.
- **Do not force-push `ci/merged-h12`.** `641fe9f` is the cited evidence of the first run. Either merge main into that branch, or use a new name such as `ci/merged-h12b` and change the workflow's `branches:` trigger, which names only `ci/merged-h12`. The local worktree for the branch is `/home/vboxuser/ck-h10-ci/c5`.

## 6. A gap missing from the handoff's list

`test_h12_limits` is also absent from `h12_ci.py`: not in `FULL`, `LISTENER_S`, `RENDERER_S` or `HANDOFF_S` (lines 43 to 49). As it stands, **the full mutation run would never use the sheet 6 suite**. This blocks the mutation run, not the CI.

Adding it needs a look at:
- `CK_SUITE_TIMEOUT` (default 1500 s), because a timeout counts as "unclear", which counts as survived;
- the two 50-minute baseline steps and the 330-minute shard step;
- `STRING_SEARCH`, for any case that only reads source text.

The CI would give the first timing of this suite on a GitHub runner, which is another reason to run it first.

## 7. The proposed sentence for line 26

It is **correct but incomplete**. It matches the listener (`one.top = raw == null ? [type: '<cut>', ... partial: true ...]`) and G19. It leaves out:
- `dtype`, `dmsg` and `xm` are kept, and `ts` is null;
- the failure is not dropped, so `complete` is not affected, and only that failure takes the text path;
- a `getRawFailure` that **throws** is different: the whole record is dropped and `complete` is false.

Line 26 also never explains `<cut>`. Suggested text, still inside the line:

> A failure whose `getRawFailure` returns null is kept, not dropped: `dtype`, `dmsg` and `xm` stay, `ts` is null, and `top` is a cut node (type `<cut>`, message null, no frames, `partial` true), so only that failure takes the text path; a `getRawFailure` that throws still drops the record and makes `complete` false (sheet 6 G19; added 2026-12-29).

**Related stale text:** line 25 still says the recording in `afterTest` "is not wrapped in a `try`". That is false in the current code. The designer receives spec sections 1 to 5, so both lines should be corrected (a dated marker inside the line) before the designer's box is prepared. Line 28 could also mention the new warn line.

## 8. Conditions

1. Before the CI: add `test_h12_limits.py` to `run_suites.sh` with its own longer limit, commit it, and push on the owner's word.
2. Launch the designer only after the CI is green **and read**. Preparing the box in parallel is fine.
3. If `ck_run.py`, `handoff.py` or the listener changes after the green run, rerun the CI before the mutation run. Q17 test changes and `h12_ci.py` edits do not void the real-Gradle result, but the mutation run's own baseline must then cover the suites.
4. The designer gets no CI logs, results or suite names (OD7 item 7).
5. Before the mutation run: add `test_h12_limits` to `h12_ci.py` and recheck the time limits.
6. If H12_SPEC is amended, record that the first round already ran CI before the designer, and that a green CI does not cover the points listed as undetectable in section 3.

**AGREE (CI before designer)**, on condition that `run_suites.sh` first gets `test_h12_limits.py` with a longer time limit, and that the designer launches only after the CI result is green and read.

# R24: the seven pins of the old `test_ck_structured.py` that approved decisions made stale (owner approved 2026-12-24, option A)

Source: `scripts/ci/structured/` branch file `sep/test_ck_structured.py` at `78b9a1d` (line numbers are of that file and MUST be re-checked against the merged tree's copy when the port happens). The rewrite was made in a scratch copy by an Opus agent, checked by the coordinator by mutation, and runs 209 of 209 on the round 3 code. An independent Opus re-check (2026-12-24) found the diff to be exactly the seven pins (six hunks, pin 8 byte-identical); its findings on pins 6 and 7 are in the rows below. The scratch `REPORT.md` of the rewriter is superseded by this file. Pin 8 (`:577`, the UNVERIFIED caveat in the listener header) is NOT changed: the code must keep the caveat.

| # | Old pin | Approval | New pin |
|---|---|---|---|
| 1 | `:252` two records, one XML case: why `record count differs from the XML` | spec R7 | text path; why starts with `duplicate (class, test) key` |
| 2 | `:302` same name twice: used in order | spec R7 | both failures take the text path |
| 3 | `:398` pre-run file not copied: why `no file` | INTERFACE (refusal reasons) | text path; why is not `no file` and contains `stale` |
| 4 | `:452` `SF_MAX_BYTES == 8,000,000` | Q6b, sheet 4 C18 | `== 8,388,608` |
| 5 | `:454` 8,000,001 bytes is too big | Q6b | 8,388,609 is `too big`, 8,388,608 is read |
| 6 | `:570` record list synchronized | sheet 1 L15, Q4 | one `ckLock` declared once, at least one `synchronized (ckLock)`, and every `synchronized` block names it, read on the comment- and string-masked source (flexible spacing). The clause "every block names it" is what catches a record path moved to another lock (mutation `synchronized (records)` fails the pin, 2026-12-24). Verified not to false-fail on `synchronized(ckLock)` without a space or on a trailing comment naming another lock. Limits: `synchronized` methods and `synchronizedList` are not looked at; an unused second lock object is not caught. |
| 7 | `:588` exact flag-line text | sheet 1 L15, INTERFACE (read under the lock) | (a) the one statement that sets `no_records_for_failed_task` mentions an empty snapshot, `dropped == 0` and `ResultType.FAILURE`; (b) every read of `droppedRecords[0]` into a local in `afterSuite` is inside `synchronized (ckLock)` (brace-matched on the masked source). **Limits, measured:** (a) is lexical and does not check the sign or the `&&`; four flipped-condition mutants (`!snapshot.isEmpty()`, `!= FAILURE`, `||`, `!(dropped == 0)`) pass (a) and are all killed by the behaviour suite w1 L6 (2026-12-24). The old exact-text pin would also have caught them; the approval did not ask for that. (b) is lexical: a read in a closure created under the lock that runs later passes; a read that does not go into a local is not checked; a GString with nested quotes inside the block can fail it wrongly. Mutations: removing the lock around the read fails (b); dropping `dropped == 0` or the FAILURE test fails (a). |

## One more approved pin, in `test_handoff.py` (owner, 2026-12-25: "Yes I want it added. Yes it does as one more approved pin.")

| # | Old | Approval | New |
|---|---|---|---|
| 9 | none (spec R2 asked for "a pin for the aligned constant in `test_handoff.py`"; the port had not added one) | spec R2, Q6b | `ck-failures.json: the default copy limit is 8 MiB = 8,388,608 bytes ...`: `handoff.MAX_FAILURES == 8 * 1024 * 1024 == 8388608`. |

Checked 2026-12-25: `test_handoff.py` is 52 of 52 (was 51). With `MAX_FAILURES = 8 * 1024 * 1000` in a scratch copy of `handoff.py` the pin FAILS (the copy of the suite stopped afterwards because the scratch folder lacked `sb_lock.sh`; the pin case itself had already printed FAIL). The behaviour at the boundary (8,388,608 copied, 8,388,609 refused) is pinned separately by `test_h12_h10_compat.py` (C18) and `test_ck_structured.py`. What is still not asserted: that `SF_MAX_BYTES_COPY` in `ck_run.py` is the same object as `handoff.MAX_FAILURES` (it is defined by assignment, `ck_run.py:125`); both numbers are pinned to 8,388,608, so they cannot differ silently.

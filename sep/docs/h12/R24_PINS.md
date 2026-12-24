# R24: the seven pins of the old `test_ck_structured.py` that approved decisions made stale (owner approved 2026-12-24, option A)

Source: `scripts/ci/structured/` branch file `sep/test_ck_structured.py` at `78b9a1d` (line numbers are of that file and MUST be re-checked against the merged tree's copy when the port happens). The rewrite was made in a scratch copy by an Opus agent, checked by the coordinator by mutation, and runs 209 of 209 on the round 3 code. Pin 8 (`:577`, the UNVERIFIED caveat in the listener header) is NOT changed: the code must keep the caveat.

| # | Old pin | Approval | New pin |
|---|---|---|---|
| 1 | `:252` two records, one XML case: why `record count differs from the XML` | spec R7 | text path; why starts with `duplicate (class, test) key` |
| 2 | `:302` same name twice: used in order | spec R7 | both failures take the text path |
| 3 | `:398` pre-run file not copied: why `no file` | INTERFACE (refusal reasons) | text path; why is not `no file` and contains `stale` |
| 4 | `:452` `SF_MAX_BYTES == 8,000,000` | Q6b, sheet 4 C18 | `== 8,388,608` |
| 5 | `:454` 8,000,001 bytes is too big | Q6b | 8,388,609 is `too big`, 8,388,608 is read |
| 6 | `:570` record list synchronized | sheet 1 L15, Q4 | one `ckLock` declared once, every `synchronized` block names it, `synchronized (ckLock)` is present. The "every block names it" clause is what catches a record path moved to another lock (mutation: `synchronized (records)` fails the pin, 2026-12-24). |
| 7 | `:588` exact flag-line text | sheet 1 L15, INTERFACE (read under the lock) | (a) the one statement that sets `no_records_for_failed_task` has an empty snapshot, nothing dropped and a FAILURE root result; (b) every read of `droppedRecords[0]` into a local in `afterSuite` is inside `synchronized (ckLock)` (brace-matched). Mutations checked 2026-12-24: removing the lock around the read fails (b); dropping `dropped == 0` or the FAILURE test fails (a). |

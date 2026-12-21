# Boxed review of the H12 spec (2026-12-19)

**Status.** A record, committed with `8ea73a0` (2026-12-20; this line said "UNCOMMITTED" and "revision 2" until 2026-12-21: the spec is now revision 5, approved by the owner on 2026-12-21). The review is the output of a model agent that read only the 42 files below; it is evidence about the DRAFT spec revision 1, not an owner decision, and not all of its claims were re-checked by the coordinator (those that were are marked "review-verified" in `../H12_SPEC.md` revision 2).

## What is here
| File | What it is |
|---|---|
| `REVIEW.md` | the agent's report (184 lines): 27 non-TRUE rows (1 FALSE, 2 STALE, 16 OVERSTATED, 1 UNSUPPORTED, 7 CANNOT CHECK), 70 claims found TRUE, 14 gaps, 11 contradictions, one verdict per open decision, 10 risks, a list of what it could not check |
| `H12_SPEC.rev1_as_reviewed.md` | the exact draft it reviewed (revision 1); the current spec is `../H12_SPEC.md` revision 2 |
| `BRIEF_REVIEW.md` | its instructions (numbered binding rules, verdict words, 13 mandatory checks, output skeleton, stop condition) |
| `CHANGES_FOR_OWNER.md`, `iso.py`, `probe_output.txt` | how the box was built (derived from the O3 `iso.py`; one role `review`), and the wall check run before the launch (19 blocked, the two expected VISIBLE lines, 42 work files, proxy 403 for `example.com` and 200 for `api.anthropic.com`) |
| `INPUT_FILE_HASHES.txt` | sha256 of each of the 42 input files (the tree hash the owner approved: `d8d1e3d467efe66150c0df90122fce6e1c0074806e90da7527cb81ba0e0db998`) |

## How the run went (from the agent's own log record and the coordinator's audit)
- Started 00:53, ended 01:04 UTC: 654 s, 652 s of it model time; 42 turns; about 97,000 output tokens; cost about 2.21 USD. The report was written twice in full (48,466 then 45,628 characters), which the brief allows once.
- Tool calls: 41 (7 Read, 1 Grep, 31 Bash, 2 Write). Every file path was inside `/work`; the only writes were to `/work/REVIEW.md`; no Edit. One Bash command was flagged by the audit script, a `grep` whose search text contained "git -C ~/toolchain show" (the plan's wording): a false positive.
- The 42 input files were byte-unchanged afterwards (the tree hash without `REVIEW.md` equals the approved hash). The login token appears in neither the report nor the log (checked without printing it).
- Instructions were a soft control; the wall (a `bwrap --unshare-all` box with only a proxy to `api.anthropic.com:443`) was the hard one. The agent had no handoff, no CI-secret material, no hidden test names.

## NOT archived, on purpose
The agent's full stream-json log (about 1.3 MB; it holds the contents of every input it read), its home folder, the proxy log, the login token and any trace of it.

## Readings the agent took (its stricter readings, from its section F)
"the same freshness rule as the XML" as "the same value passed for both files"; "+29" and "+211" as added lines only; spec claims marked `[record]` judged against the files in `/work` only; TRUE claims are not tabled.

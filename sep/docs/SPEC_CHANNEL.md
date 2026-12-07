# The spec channel: ck-spec -> owner -> ck-test

The spec agent reads production source and the security specification (read only) and writes ONE file, spec/SPEC_FOR_AGENTS.md. The test
agent reads that file and the signature sheet and never sees production. The file is the only channel from the code side to the test side.

## What a bad spec does
It is not secrecy (this is the owner's code). A spec that describes what the code DOES, not what it SHOULD do, makes the test agent write
tests that pass on the code's bugs. The controls therefore aim at grounding, not at hiding.

## Flow (owner review is mandatory)
1. ck-spec writes spec/SPEC_FOR_AGENTS.md in its workspace (brief: briefs/CK_SPEC_DO_NOT.md, pasted unchanged).
   (The ck-spec agent file now contains that sheet byte for byte, checked by `lint_agents.py`; pasting it again is optional.)
2. `sb_ws.py collect ck-spec` runs the gates (below). A rejected file gets a reason per problem and exit 1. An accepted file is copied to
   collected/<run>/SPEC_FOR_AGENTS.md with review.txt (revision, sha256, rule count, the OBSERVED rules, the rules grounded only in README/REVIEW/HISTORY)
   and a REVIEW REQUIRED line.
3. THE OWNER READS THE FILE. Nothing goes further before that. (Claude's rule: show the file to the owner and wait; never inject on its own.)
4. Only then: `sb_ws.py build ck-test --rev <sha> --force --inject <file>=spec/SPEC_FOR_AGENTS.md --spec-approved <sha256 the owner reviewed> $(python3 sb_ws.py injected-args ck-test --except spec/SPEC_FOR_AGENTS.md)`.
   The last part carries the injected signature sheet along: a `--force` build REFUSES to drop a previously injected file unless it is passed again or named
   with `--drop-injected`. `regenerate_sheet.sh` does the same in the other direction (a new sheet, the approved spec carried forward with its hash). The hash must match
   the bytes read at inject time, so a file changed after review is refused. The gates run again at inject, and nothing on disk changes on a refusal.
   NOTE: the hash is a tamper check, not proof that anyone read the file. Collect prints it next to the command, so it can be copied. The real
   control is step 3: the file is shown to the owner, who says so, before anything is injected.

## The gates (spec_gate.py, with spec_policy.json)
- Fixed structure: exact title; `## <sheet heading | General>`; rules only, `- [Rnn] <statement> (cite: ...)`; caps on size, rule count and statement length.
- Citations: <KIND> <id> with KIND one of SPEC (security specification), REVIEW (docs/SECURITY_REVIEW_B1-B6.md), HISTORY (docs/SECURITY_REVIEW_HISTORY_B1-B6.md),
  README (README.md), each resolved against its own document; SIG <class[.member]> must exist in the signature sheet; OBSERVED alone, never combined.
  The kinds and paths come from spec_policy.json ("documents"); SPEC is the default and must stay. REVIEW and HISTORY describe what the code does or did, so the
  brief tells the agent to prefer SPEC.
  OBSERVED rules are allowed through to the test agent and are listed for the owner.
- Vocabulary (allow list): identifier-shaped names must be in the signature sheet, the platform types production already imports, finding ids
  (S1, B6, A13), or spec_policy.json "extra_vocabulary". Denied names are always refused and never echoed.
- Overlap: 8 or more consecutive tokens that also occur in the production source are refused (the public sheet is exempt).
- Leakcheck (sb_ws.py gate): the forbidden list of the build's own revision, fail closed, before anything is written.

## The cited documents can be renamed
Each path is in spec_policy.json ("documents"), never in code. If a path is missing at a revision, the single file matching that document's
"glob" is used; none or several refuse with a message that points at the policy. Any configured document that cannot be resolved refuses (remove its
entry from the policy if it is retired). When the file is renamed: update
spec_policy.json AND roles.json (ck-spec archive_paths; root-owned, owner installs it). Both are enforced: test_spec_gate.py fails if the two
disagree, and `sb_ws.py build ck-spec` REFUSES (before touching the workspace) when the resolved document is not covered by ck-spec's
archive_paths, because the archive step would otherwise skip the missing path silently and the spec agent would lose the document.

## What the spec agent has to work from
Production source, the security specification, README.md and the two security review documents (archive_paths), plus the public signature sheet SIGNATURES.md injected into its workspace root
by regenerate_sheet.sh (the same file the test agent gets). It can read the sheet and cannot write it; collect ignores it unless it is edited.

## Measured (747ed8f, 2026-12-05)
- Real security specification as free prose against a strict allow list: 61% of its 250 distinct identifier-shaped tokens are outside the
  sheet; 32% with platform imports and finding ids added (the rest: commit hashes, colour codes, document noise, a few internal names).
  A free-prose spec would fail this gate; that is why the format is fixed.
- Hand-written structured sample, 10 rules on real classes: 1 problem (the public term `Argon2`), now addressable through extra_vocabulary.
- 10 words copied from a real production comment: refused. 7 words: accepted.
- The other grounding documents (identifier-shaped tokens outside the allow set, denied names, eight-word runs shared with production): README 44% / 44 / 18;
  current review 48% / 50 / 110; review history 56% / 75 / 121; security spec 32% / 24 / 41. All of them use many denied names, so a rule must never quote them.
- Overlap with the grounding documents: the sheet is exempt from the overlap check, the documents are NOT, so a rule that quotes a run that also occurs in
  production (48 runs in the security spec, 18 README, 110 review, 121 history at 747ed8f) is refused. Owner decision 2026-12-05: keep it strict (the documents' text is not exempt).
- Mutation checks on the current code (after the gate() refactor): the G set and the spec-channel set, 25 of 25 caught (gate removed, dropped, widened, moved
  after the wipe or the copy; size gate; leakcheck failure as a pass; list from HEAD; first inject only; lenient UTF-8; source re-read race; work folder leaked;
  collect gate removed, widened or failing open; approval check removed or any value accepted; hash printed in a refusal; spec gate skipped; leak check skipped for
  the spec file; review packet missing or not byte-identical; rename coverage check removed or its error ignored), plus 7 of 7 on the multi-document code.
- A rule that paraphrases implementation steps in plain words and cites SPEC falsely PASSES all gates. Only the citation discipline,
  the standing brief and the owner's reading catch that. This is the ceiling of any filter.

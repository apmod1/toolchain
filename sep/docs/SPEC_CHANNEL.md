# The spec channel: ck-spec -> owner -> ck-test

The spec agent reads production source and the security specification (read only) and writes ONE file, spec/SPEC_FOR_AGENTS.md. The test
agent reads that file and the signature sheet and never sees production. The file is the only channel from the code side to the test side.

## What a bad spec does
It is not secrecy (this is the owner's code). A spec that describes what the code DOES, not what it SHOULD do, makes the test agent write
tests that pass on the code's bugs. The controls therefore aim at grounding, not at hiding.

## Flow (owner review is mandatory)
1. ck-spec writes spec/SPEC_FOR_AGENTS.md in its workspace (brief: briefs/CK_SPEC_DO_NOT.md, pasted unchanged).
2. `sb_ws.py collect ck-spec` runs the gates (below). A rejected file gets a reason per problem and exit 1. An accepted file is copied to
   collected/<run>/SPEC_FOR_AGENTS.md with review.txt (revision, sha256, rule count, the OBSERVED rules) and a REVIEW REQUIRED line.
3. THE OWNER READS THE FILE. Nothing goes further before that. (Claude's rule: show the file to the owner and wait; never inject on its own.)
4. Only then: `sb_ws.py build ck-test --inject <file>=spec/SPEC_FOR_AGENTS.md --spec-approved <sha256 the owner reviewed>`. The hash must match
   the bytes read at inject time, so a file changed after review is refused. The gates run again at inject, and nothing on disk changes on a refusal.

## The gates (spec_gate.py, with spec_policy.json)
- Fixed structure: exact title; `## <sheet heading | General>`; rules only, `- [Rnn] <statement> (cite: ...)`; caps on size, rule count and statement length.
- Citations: SPEC <id> must exist in the security specification; SIG <class[.member]> must exist in the signature sheet; OBSERVED alone, never combined.
  OBSERVED rules are allowed through to the test agent and are listed for the owner.
- Vocabulary (allow list): identifier-shaped names must be in the signature sheet, the platform types production already imports, finding ids
  (S1, B6, A13), or spec_policy.json "extra_vocabulary". Denied names are always refused and never echoed.
- Overlap: 8 or more consecutive tokens that also occur in the production source are refused (the public sheet is exempt).
- Leakcheck (sb_ws.py gate): the forbidden list of the build's own revision, fail closed, before anything is written.

## The specification document can be renamed
Its path is in spec_policy.json ("spec_document"), never in code. If the path is missing at a revision, the single file matching
"spec_document_glob" is used; none or several refuse with a message that points at the policy. When the file is renamed: update
spec_policy.json AND roles.json (ck-spec archive_paths; root-owned, owner installs it). test_spec_gate.py fails if the two disagree.

## Measured (747ed8f, 2026-12-05)
- Real security specification as free prose against a strict allow list: 61% of its 250 distinct identifier-shaped tokens are outside the
  sheet; 32% with platform imports and finding ids added (the rest: commit hashes, colour codes, document noise, a few internal names).
  A free-prose spec would fail this gate; that is why the format is fixed.
- Hand-written structured sample, 10 rules on real classes: 1 problem (the public term `Argon2`), now addressable through extra_vocabulary.
- 10 words copied from a real production comment: refused. 7 words: accepted.
- A rule that paraphrases implementation steps in plain words and cites SPEC falsely PASSES all gates. Only the citation discipline,
  the standing brief and the owner's reading catch that. This is the ceiling of any filter.

# Standing rules for the ck-spec agent (paste into EVERY brief you give it, unchanged)

What you produce: ONE file, spec/SPEC_FOR_AGENTS.md. The test agent writes tests from it and from the signature sheet, and never sees the
production source. So the file must say what the product SHOULD do, not how the code happens to do it. A test written from a description
of the implementation passes on the implementation's bugs, which defeats the whole separation. You may read the production source and the
security specification, read only. Everything you write is checked by a gate and then read by the owner before the test side sees it.

THE FORMAT (fixed; anything else is rejected)

  # SPEC FOR AGENTS

  ## <a heading of the signature sheet, e.g. com.example.crypto.SecureVaultRepository>   or   ## General
  - [R01] <ONE plain-English statement, at most 300 characters> (cite: SPEC S2; SIG SecureVaultRepository.lockVault)
  - [R02] <statement> (cite: OBSERVED)

One rule per line, ids unique. No paragraphs, tables, code blocks, nested bullets or links. The title line must be exact.
An invariant with several conditions that does not fit one statement becomes several rules. A statement may refer to a related rule by id
("see R01"; it counts toward the 300 characters). The gate does not check that the id exists or says what you rely on, and a rule id is not a
citation. Each rule must stay traceable on its own: its own citations support it, and a rule that holds only because of an OBSERVED rule is
itself OBSERVED.

CITATIONS (every rule needs one; this is the main control)
The gate checks that a cited id or name exists, not that it supports the statement. Check that yourself for every rule.
- SPEC <id>, REVIEW <id>, HISTORY <id>, README <id>: an id of one of the grounding documents in your workspace: SPEC = the security specification
  (public/assets/aistudio/...), REVIEW = docs/SECURITY_REVIEW_B1-B6.md (what the code does today, by finding), HISTORY = docs/SECURITY_REVIEW_HISTORY_B1-B6.md
  (the review record), README = README.md. An id is a section number (4.1), a finding or invariant id (S1, B6, A13) or the lower-case heading
  slug (lock-hierarchy). The gate checks that the id exists in THAT document; an id of one document does not count for another. Prefer SPEC
  (intent) over REVIEW and HISTORY (what the code does or did): a rule grounded only in REVIEW or HISTORY describes the implementation.
- SIG <class>[.<member>]: a class (and optionally a member) that is in the signature sheet. The gate checks that it is there.
  The sheet is the file SIGNATURES.md in your workspace root (read only; the section headings of the file are the headings you may use).
  SIG supports only what the sheet entry for that class or member shows: that it exists, its types, how it is called and any constant value
  there. A name is not a statement of behaviour: that lockVault exists does not say what
  it throws, whether it may be called twice or what it persists. Behaviour beyond that entry needs its own support (SPEC, else REVIEW, HISTORY,
  README or OBSERVED as below); if you only infer it from a name or a type, leave the rule out and say so in your report. Do not add SIG to a
  REVIEW, HISTORY or README rule just because it names a member: the gate then no longer lists it for the owner as code-derived.
- OBSERVED: use it when the only support for a rule is what the code does, with no statement of intent in the specification or the sheet.
  Never combine OBSERVED with another citation. OBSERVED rules are passed on to the test agent and flagged for the owner, so mark them
  honestly: marking a code-derived rule as SPEC to get it through is the one thing here that defeats the purpose.

VOCABULARY
- Use only names that appear in the signature sheet, platform types the production code already imports, finding ids (S1, B6, A13), and
  plain English. A name the gate does not know is rejected. If a public technical term is missing (an algorithm name, for example), say so
  in your report; the owner can add it to spec_policy.json. Do not work around it by spelling it differently.

DO NOT paste or closely paraphrase production code or comments. Eight or more consecutive words that also occur in the source are rejected.
DO NOT describe internal steps, ordering inside a function, data structures, counters, locks, constants or algorithm parameters. Describe
what a caller can observe: inputs, results, errors, what is persisted, and what must never happen.
DO NOT guess names to see which ones the gate accepts. DO NOT re-submit a rejected rule with its words shuffled. Fix the cause or report it.
DO NOT write anywhere except spec/SPEC_FOR_AGENTS.md, and do not edit production, tests, build files or the specification document.
REPORT, do not work around: for every rejection or denial, quote what you saw and what you were trying to say, then move on or stop.

# Phase 0: characterization-test design for the journal mutants (drafted while the queue runs)

Status: DESIGN ONLY, by reading HEAD `5262f1b`. No test written in app/ (the running queue compiles the tree).

## Facts used (read)
- Journal pref: anchor prefs (`SecureVaultRepository.ANCHOR_PREFS_NAME`), key `journal_<bucketId>`, value
  `prevSeq:prevGen:nextSeq:nextGen:dsIv:dsBlob:ancIv:ancBlob` (writeJournalChecked; IVs are RAW, not "g<n>:").
- Halves unseal at keyGen = header nextGen with `rateLimitAad(bucket, gen)` (DS) / `anchorAad(bucket, gen)`
  (anchor): the SAME AAD as the committed stores at that gen. So the current stores' own blobs form valid halves.
- Anchor store value: `g<gen>:<iv>:<blob>`; DS store IV is versioned `g<gen>:<iv>` (formatVersionedIv).
- Observable: fresh repository on the same stores; `getLockoutRemainingMillis()` 900_000 = healed (fail closed),
  0 = clean or rolled forward. Pattern: SecurityAuditRegressionTest ~1538 (failNextEdit captures a real journal).

## Trap
If the KeyStore is AHEAD of the stores (a real captured journal), a journal read as Absent lands in Case 6 and
heals too, so an Absent-vs-Corrupted mutant SURVIVES. Format/unseal tests must use an IN-SYNC state.

## Planned tests (each must pass on main; each names the mutants it is meant to kill)
1. In-sync control: configure, lock, fresh repo -> 0 (guards against a vacuous setup).
2. Journal with 7 fields, header gen = committed gen -> 900_000   (J02)
3. Non-numeric first header field -> 900_000                     (J03)
4. Numeric header at committed gen, garbage DS half -> 900_000    (J05)
5. Valid DS half (from the DS store), garbage anchor half -> 900_000 (J06)
6. Valid halves from the stores, header numbers not matching the sealed state -> 900_000 (J12; also J09/J10
   depending on which number is changed)
7. Real captured journal (KeyStore ahead), ONE header number altered -> 900_000, plus control: unaltered
   journal recovers to 0 (J09 prev pair, J10 next pair; J11 continuity probably needs a forged pair).
Expected redundant (by reading, confirm against the queue): J01 (empty bucket id never queried), J04 (every
out-of-range header also fails the header-equals-sealed-state comparison). J07 (DS half == anchor half) needs
two different authentic states sealed at the same gen: hard to build; decide after the results.

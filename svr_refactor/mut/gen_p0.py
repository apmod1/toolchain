#!/usr/bin/env python3
"""Phase-0 mutants for SecureVaultRepository.kt on UNMODIFIED main.
Each mutant: (id, function, old, new, note). The replacement is applied ONLY inside the named function's text and
must match exactly once there. Writes files/<mid>/<rel> (full mutated copies) and manifest.json in the format of
~/toolchain/final_run (so the copied run_manifest.py can run it). --check only validates the patterns."""
import json, os, subprocess, sys

REPO = os.path.expanduser("~/CipherKey1")
OUT = os.path.expanduser("~/toolchain/svr_refactor/mut")
REL = "app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
src = subprocess.run(["git", "-C", REPO, "show", f"HEAD:{REL}"], capture_output=True, text=True, check=True).stdout


def func_span(text, name):
    starts = [i for i in range(len(text)) if text.startswith(f"fun {name}(", i)]
    if len(starts) != 1:
        raise SystemExit(f"function {name}: {len(starts)} declarations")
    s = text.rfind("\n", 0, starts[0]) + 1
    # end = first line after s that is exactly "    }" (member function closing brace at class indent)
    e = text.find("\n    }\n", s)
    return s, e + len("\n    }\n")


J, E, C = "readAndUnsealJournal", "evaluateBucketState", "configurePassword"
M = [
    # ---- readAndUnsealJournal: Absent vs Corrupted, each check, the built entry
    ("J01", J, "if (bucketId.isEmpty()) return JournalReadResult.Absent\n", "", "empty-bucket guard removed"),
    ("J02", J, "if (parts.size != 8) return JournalReadResult.Corrupted", "if (parts.size != 8) return JournalReadResult.Absent", "wrong field count read as Absent"),
    ("J03", J, "val headerPrevSeq = parts[0].toLongOrNull() ?: return JournalReadResult.Corrupted", "val headerPrevSeq = parts[0].toLongOrNull() ?: return JournalReadResult.Absent", "bad numeric header read as Absent"),
    ("J04", J, "if (headerNextGen < 1L || headerNextSeq < 1L || headerPrevGen < 0L || headerPrevSeq < 0L) {", "if (false) {", "header range check removed"),
    ("J05", J, "isAnchor = false\n        ) ?: return JournalReadResult.Corrupted", "isAnchor = false\n        ) ?: return JournalReadResult.Absent", "DS-half unseal failure read as Absent"),
    ("J06", J, "isAnchor = true\n        ) ?: return JournalReadResult.Corrupted", "isAnchor = true\n        ) ?: return JournalReadResult.Absent", "anchor-half unseal failure read as Absent"),
    ("J07", J, "val isAuthentic = unsealedDs == unsealedAnchor &&", "val isAuthentic = true &&", "DS/anchor halves equality dropped"),
    ("J08", J, "unsealedDs.vaultId == bucketId &&\n            unsealedDs.prevSequence", "unsealedDs.prevSequence", "vaultId == bucketId dropped"),
    ("J09", J, "unsealedDs.prevSequence == headerPrevSeq &&\n            unsealedDs.prevKeyGen == headerPrevGen &&\n", "", "header predecessor comparison dropped"),
    ("J10", J, "unsealedDs.sequence == headerNextSeq &&\n            unsealedDs.keyGen == headerNextGen &&\n", "", "header successor comparison dropped"),
    ("J11", J, " &&\n            unsealedDs.sequence == unsealedDs.prevSequence + 1L &&\n            unsealedDs.keyGen == unsealedDs.prevKeyGen + 1L\n", "\n", "one-step continuity dropped"),
    ("J12", J, "if (!isAuthentic) {\n            return JournalReadResult.Corrupted", "if (!isAuthentic) {\n            return JournalReadResult.Absent", "failed authenticity read as Absent"),
    ("J13", J, "dsBlobB64 = dsBlobB64,", "dsBlobB64 = anchorBlobB64,", "entry carries the anchor blob as the DS blob"),
    # ---- evaluateBucketState: every case and predicate
    ("E01", E, "if (journalRes is JournalReadResult.Corrupted) {", "if (false) {", "corrupted journal no longer fails closed"),
    ("E02", E, "if (explicitDsKeyGen != null && ivGen > 0L && explicitDsKeyGen != ivGen) {", "if (false) {", "explicit keyGen vs IV mismatch ignored"),
    ("E03", E, "journalEntry == null &&\n            maxKeyStoreGen == null &&", "journalEntry == null &&", "Case 1 ignores KeyStore keys"),
    ("E04", E, "if (!requireNonEmpty &&\n", "if (\n", "Case 1 ignores requireNonEmpty"),
    ("E05", E, "maxKeyStoreGen == null &&\n            inMemoryMinSeq == 0L\n", "maxKeyStoreGen == null\n", "Case 1 ignores in-memory sequence"),
    ("E06", E, "if (!dsPresent && !anchorPresent && journalEntry == null) {\n            return buildHealedEvaluation(bucketId, null, null, null)", "if (!dsPresent && !anchorPresent && journalEntry == null) {\n            return BucketEvaluation.Clean(RateLimitState(vaultId = bucketId))", "Case 7 dual erasure accepted as clean"),
    ("E07", E, "jGen == maxKeyStoreGen && jSeq >= inMemoryMinSeq", "jGen == maxKeyStoreGen", "journal vs in-memory sequence dropped"),
    ("E08", E, "jGen == maxKeyStoreGen && jSeq", "jGen <= maxKeyStoreGen && jSeq", "journal gen may lag the KeyStore"),
    ("E09", E, "val isHealTransition = jState.failedAttempts >= 10 && jState.lockoutDurationMillis == MAX_LOCKOUT_MILLIS", "val isHealTransition = false", "heal transition never recognised"),
    ("E10", E, "jState.failedAttempts >= 10 && jState.lockoutDurationMillis == MAX_LOCKOUT_MILLIS", "jState.failedAttempts >= 10", "heal transition ignores lockout duration"),
    ("E11", E, "if (dsState == jState && anchorState == jState) {\n                return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = false)", "if (dsState == jState && anchorState == jState) {\n                return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = true)", "Subcase 5 writes DataStore"),
    ("E12", E, "if (dsState == jState && ancMatchesPredecessor) {\n                return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = false)", "if (dsState == jState && ancMatchesPredecessor) {\n                return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = true)", "Subcase 4 writes DataStore"),
    ("E13", E, "return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = true)", "return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = false)", "Subcase 3 skips the DataStore write"),
    ("E14", E, "val ancMatchesPredecessor = (pSeq == 0L && pGen == 0L && !anchorPresent) ||\n", "val ancMatchesPredecessor =\n", "anchor-absent first-step clause dropped"),
    ("E15", E, "dsState.sequence == pSeq && dsState.keyGen == pGen", "dsState.sequence == pSeq", "DS predecessor ignores keyGen"),
    ("E16", E, "if (dsMatchesPredecessor && (ancMatchesPredecessor || anchorState == jState)) {", "if (dsMatchesPredecessor) {", "Subcase 3 ignores the anchor"),
    ("E17", E, "// Predecessor linkage mismatch (e.g. grafted journal from another state) -> Case 8 Fail-Closed!\n            return buildHealedEvaluation(bucketId, dsState, anchorState, jState)", "// Predecessor linkage mismatch (e.g. grafted journal from another state) -> Case 8 Fail-Closed!\n            return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = true)", "grafted journal rolled forward"),
    ("E18", E, "dsState.failedAttempts == anchorState.failedAttempts &&\n", "", "storesMatch ignores failedAttempts"),
    ("E19", E, "dsState.foreignFailures == anchorState.foreignFailures &&\n", "", "storesMatch ignores foreignFailures"),
    ("E20", E, " &&\n            dsState.sequence >= inMemoryMinSeq\n", "\n", "storesMatch ignores in-memory sequence"),
    ("E21", E, "dsState.vaultId == bucketId &&\n            anchorState.vaultId == bucketId &&\n", "", "storesMatch ignores vaultId"),
    ("E22", E, "dsState.prevSequence == anchorState.prevSequence &&\n            dsState.prevKeyGen == anchorState.prevKeyGen &&\n", "", "storesMatch ignores predecessor fields"),
    ("E23", E, "if (maxKeyStoreGen != null && maxKeyStoreGen > committedGen) {", "if (false) {", "Case 6 pre-journal crash accepted"),
    ("E24", E, "needsKeyRetirement = hasOlderKeysToRetire", "needsKeyRetirement = false", "older keys never retired"),
    # ---- configurePassword: the opencode bug class (session activated with a zeroed key)
    ("Z01", C, "subkey = derived.encryptionSubkey,", "subkey = ByteArray(derived.encryptionSubkey.size),", "session activated with an all-zero key"),
]


def build(check_only):
    os.makedirs(OUT, exist_ok=True)
    entries, problems = [], []
    for i, (mid, fn, old, new, note) in enumerate(M, 1):
        s, e = func_span(src, fn)
        body = src[s:e]
        n = body.count(old)
        if n != 1:
            problems.append(f"{mid}: pattern matches {n} times in {fn}")
            continue
        mutated = src[:s] + body.replace(old, new) + src[e:]
        if not check_only:
            d = f"{OUT}/files/{mid}/{os.path.dirname(REL)}"
            os.makedirs(d, exist_ok=True)
            open(f"{OUT}/files/{mid}/{REL}", "w").write(mutated)
        entries.append(dict(mid=mid, id=f"p0:{mid}", also_known_as=[], files={REL: f"files/{mid}/{REL}"},
                            classes=["ALL"], repeats=1, note=f"{fn}: {note}"))
    print(f"{len(entries)} ok, {len(problems)} problems")
    for p in problems:
        print("  ", p)
    if not check_only and not problems:
        json.dump(dict(head=head, mutants=entries, stale=[]), open(f"{OUT}/manifest.json", "w"), indent=1)
        print("manifest written for HEAD", head[:8])
    return not problems


if __name__ == "__main__":
    sys.exit(0 if build("--check" in sys.argv) else 1)

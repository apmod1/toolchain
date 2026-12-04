#!/usr/bin/env python3
"""Mutation driver for follow-up finding 4 (per-token foreign failure counters).
Reuses f2_mutate.one() (save, apply, run the classes uncached, copy XML, RESTORE, verify hash + marker grep)
with its own mutant table and test classes. Usage: pt_mutate.py RESULTS_DIR JOB[:REPEATS] ...
       pt_mutate.py RESULTS_DIR --check     (dry run: each pattern must match exactly once)"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
REPO_FILE = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
ENGINE_FILE = f"{m.REPO}/app/src/main/java/com/example/crypto/LibsodiumEngine.kt"
m.CLASSES = ["com.example.PerTokenForeignCounterTest", "com.example.SecurityAuditRegressionTest",
             "com.example.ForeignThrottleAcrossWipeTest", "com.example.ClearVaultAtomicityTest"]
m.MUTANTS = {
    "fixed": [],
    # --- the token key (engine) ---
    "P1": [(ENGINE_FILE, ".digest(decoded)", ".digest(salt) /*MUTATION-P1*/")],                      # key by salt only
    "P2": [(ENGINE_FILE, ".digest(decoded)", ".digest(trimmed.toByteArray()) /*MUTATION-P2*/")],       # key by the token string
    "P3": [(ENGINE_FILE, "envelopeDigestHex = envelopeDigestHex", "envelopeDigestHex = \"\" /*MUTATION-P3*/")],  # no digest: all overflow
    # --- record / reset ---
    "P4": [(REPO_FILE, "val failureKey = if (tokenDigest.isNotEmpty() &&", "val failureKey = if (false /*MUTATION-P4*/ && tokenDigest.isNotEmpty() &&")],  # never an own entry
    "P5": [(REPO_FILE, "val remainingFailures = priorFailures - tokenDigest", "val remainingFailures = emptyMap<String, Int>() /*MUTATION-P5*/")],       # clear everything on success
    "P6": [(REPO_FILE, "val remainingFailures = priorFailures - tokenDigest", "val remainingFailures = priorFailures - tokenDigest - FOREIGN_FAILURE_OVERFLOW_KEY /*MUTATION-P6*/")],  # overflow cleared by a success
    "P11": [(REPO_FILE, "priorFailures.keys.count { it != FOREIGN_FAILURE_OVERFLOW_KEY } < FOREIGN_FAILURE_ENTRY_CAP", "priorFailures.keys.count { it != FOREIGN_FAILURE_OVERFLOW_KEY } <= FOREIGN_FAILURE_ENTRY_CAP /*MUTATION-P11*/")],   # cap 9 in the record path
    "P11b": [(REPO_FILE, "priorFailures.keys.count { it != FOREIGN_FAILURE_OVERFLOW_KEY } < FOREIGN_FAILURE_ENTRY_CAP", "priorFailures.keys.count { it != FOREIGN_FAILURE_OVERFLOW_KEY } < FOREIGN_FAILURE_ENTRY_CAP - 1 /*MUTATION-P11b*/")],  # cap 7
    "P20": [(REPO_FILE, "priorFailures.containsKey(tokenDigest) ||", "false /*MUTATION-P20*/ ||")],  # a repeat failure on an existing token does not use its entry when the map is full
    "P17": [(REPO_FILE, "            failedAttempts = remainingFailures.values.sum(),\n            lockoutDurationMillis = 0L,\n            lockoutStartMonotonicMillis = 0L,\n            lockoutUntilMonotonicMillis = 0L,\n",
                        "            failedAttempts = remainingFailures.values.sum(),\n            lockoutDurationMillis = 0L,\n            lockoutStartMonotonicMillis = 0L,\n            lockoutUntilMonotonicMillis = currentForeign.lockoutUntilMonotonicMillis /*MUTATION-P17*/,\n")],  # a success keeps the old timing
    # --- carry (configure and wipe) ---
    "P7": [(REPO_FILE, "foreignFailures = effectiveForeignFailures(current)", "foreignFailures = emptyMap() /*MUTATION-P7*/")],                                  # carry keeps the count, drops the map
    "P7b": [(REPO_FILE, "foreignFailures = effectiveForeignFailures(current)", "foreignFailures = mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to current.failedAttempts) /*MUTATION-P7b*/")],  # carry flattens to overflow
    "P7c": [(REPO_FILE, "foreignFailures = effectiveForeignFailures(current)", "foreignFailures = if (current.failedAttempts > 0) mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to current.failedAttempts) else emptyMap() /*MUTATION-P7c*/")],  # carry flattens to overflow only when there is a count (the guarded P7b)
    # --- persisted format ---
    "P8": [(REPO_FILE, "if (isForeignBucket(bucketId) && failedAttempts > 0) {", "if (false /*MUTATION-P8*/ && isForeignBucket(bucketId) && failedAttempts > 0) {")],   # a legacy blob reads as no map
    "P9": [(REPO_FILE, "out.writeInt(failures.size)", "out.writeInt(0) /*MUTATION-P9*/"), (REPO_FILE, "failures.toSortedMap()", "emptyMap<String, Int>() /*MUTATION-P9*/")],   # the map is not persisted
    "P10": [(REPO_FILE, "readFailuresBlock(input, bucketId, failedAttempts)", "runCatching { readFailuresBlock(input, bucketId, failedAttempts) }.getOrDefault(emptyMap()) /*MUTATION-P10*/")],  # a malformed block reads as empty
    "P12": [(REPO_FILE, "require(failures.values.sumOf { it.toLong() } == state.failedAttempts.toLong())", "require(true /*MUTATION-P12*/)")],   # seal does not check the sum
    "P13": [(REPO_FILE, "require(failures.values.sumOf { it.toLong() } == failedAttempts.toLong())", "require(true /*MUTATION-P13*/)")],         # parse does not check the sum
    "P14": [(REPO_FILE, "            dsState.foreignFailures == anchorState.foreignFailures &&\n", "")],                                          # DataStore/anchor comparison ignores the map
    # --- heal and migration ---
    "P15": [(REPO_FILE, "foreignFailures = if (isForeignBucket(bucketId)) mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to maxAttempts) else emptyMap()", "foreignFailures = emptyMap() /*MUTATION-P15*/")],  # a heal drops the map
    "P16": [(REPO_FILE, "                foreignFailures = mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to maxAttempts)\n", "                foreignFailures = emptyMap() /*MUTATION-P16*/\n")],  # the legacy migration's tamper branch drops the map
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        texts = {p: open(p, encoding="utf-8").read() for p in (REPO_FILE, ENGINE_FILE)}
        bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [texts[p].count(o) for p, o, _n in reps]
            bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

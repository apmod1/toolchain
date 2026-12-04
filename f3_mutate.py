#!/usr/bin/env python3
"""Mutation driver for follow-up Finding 3 (carry the foreign-token throttle across a wipe).
Reuses f2_mutate.one() (save, apply, run the classes uncached, copy XML, RESTORE, verify hash + marker grep)
with its own mutant table and test classes. Usage: f3_mutate.py RESULTS_DIR JOB[:REPEATS] ..."""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
REPO_FILE = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
m.CLASSES = ["com.example.ForeignThrottleAcrossWipeTest", "com.example.ClearVaultAtomicityTest",
             "com.example.ClearAuthorizationRaceTest", "com.example.InFlightInvalidationTest"]
m.MUTANTS = {
    "fixed": [],
    # the wipe carries nothing
    "F3a": [(REPO_FILE, "val carried = carriedForeignState(newBucketId, foreignToCarry)", "val carried = carriedForeignState(newBucketId, RateLimitState() /*MUTATION-F3a*/)")],
    # the failure counter is dropped, the cooldown kept (shared helper, so configure is affected too)
    "F3b": [(REPO_FILE, "        failedAttempts = current.failedAttempts,\n", "        failedAttempts = 0 /*MUTATION-F3b*/,\n")],
    # the cooldown deadline is dropped, the counter kept
    "F3c": [(REPO_FILE, "        lockoutUntilMonotonicMillis = current.lockoutUntilMonotonicMillis,\n", "        lockoutUntilMonotonicMillis = 0L /*MUTATION-F3c*/,\n")],
    # the key-store sweep spares nothing: the carried bucket key is deleted
    "F3d": [(REPO_FILE, "preserveRateLimitBuckets = setOf(newBucketId),", "preserveRateLimitBuckets = emptySet() /*MUTATION-F3d*/,")],
    # the key-store sweep deletes the carried install marker
    "F3d2": [(REPO_FILE, "preserveForeignInstallIds = setOf(newInstallId)\n", "preserveForeignInstallIds = emptySet() /*MUTATION-F3d2*/\n")],
    # the anchor sweep removes the carried anchor too
    "F3e": [(REPO_FILE, "if (key !in keepAnchorKeys) anchorEditor.remove(key)", "anchorEditor.remove(key) /*MUTATION-F3e*/")],
    # a failed staging attempt is not cleaned up
    "F3f": [(REPO_FILE, "if (!landed) discardStagedForeignBucket(newBucketId, newInstallId, previousAnchorInstallId)", "/*MUTATION-F3f*/")],
    # the cleanup removes the install id in the anchor preferences instead of restoring the previous one
    "F3f2": [(REPO_FILE, "                if (previousInstallId != null) {\n                    editor.putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, previousInstallId)\n                } else {\n                    editor.remove(ANCHOR_FOREIGN_INSTALL_ID_KEY)\n                }\n",
                         "                editor.remove(ANCHOR_FOREIGN_INSTALL_ID_KEY) /*MUTATION-F3f2*/\n")],
    # the DataStore edit does not write the carried foreign record
    "F3g": [(REPO_FILE, "writeSealedForeignRateLimit(mutablePrefs, carried.keyGen, sealedDs)", "/*MUTATION-F3g*/ Unit")],
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        t = open(REPO_FILE, encoding="utf-8").read()
        for job, reps in m.MUTANTS.items(): print(job, [t.count(o) for _, o, _n in reps])
        sys.exit(0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

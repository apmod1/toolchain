#!/usr/bin/env python3
"""Mutation driver for P2.2 (sealer interface: no permissive defaults, no deleteKey).
Reuses f2_mutate.one(). Usage: p22_mutate.py RESULTS_DIR JOB[:REPEATS] ...   or   p22_mutate.py RESULTS_DIR --check"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SEALER = f"{m.REPO}/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
m.CLASSES = ["com.example.HardwareVaultSealerContractTest"]
m.MUTANTS = {
    "fixed": [],
    # a permissive default is put back on each member
    "Q1": [(SEALER, "    fun isUnlockedDeviceRequired(): Boolean\n", "    fun isUnlockedDeviceRequired(): Boolean = false /*MUTATION-Q1*/\n")],
    "Q2": [(SEALER, "    fun getKeyProtectionWarning(): String?\n", "    fun getKeyProtectionWarning(): String? = null /*MUTATION-Q2*/\n")],
    # deleteKey comes back as a default-bodied alias (it compiles; an abstract re-add would only break the fakes)
    "Q3": [(SEALER, "    fun deleteKeysExcept(preserveRateLimitBuckets: Set<String>, preserveForeignInstallIds: Set<String>)\n",
                    "    fun deleteKeysExcept(preserveRateLimitBuckets: Set<String>, preserveForeignInstallIds: Set<String>)\n    fun deleteKey() = deleteKeysExcept(emptySet(), emptySet()) /*MUTATION-Q3*/\n")],
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        t = open(SEALER, encoding="utf-8").read()
        for job, reps in m.MUTANTS.items(): print(job, [t.count(o) for _, o, _n in reps])
        sys.exit(0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

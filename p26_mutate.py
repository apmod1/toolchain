#!/usr/bin/env python3
"""Mutation driver for the security-level mapping (item 2). Reuses f2_mutate.one().
M1 UNKNOWN_SECURE accepted as TEE again | M2 the catch-all back to SOFTWARE | M3 the explicit SOFTWARE branch removed
M4 an explicit SECURITY_LEVEL_UNKNOWN -> SOFTWARE branch added (the catch-all alone would not hit it)
Usage: p26_mutate.py RESULTS_DIR JOB[:REPEATS] ... | --check"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SEALER = f"{m.REPO}/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
m.CLASSES = ["com.example.KeyProtectionTruthfulnessTest", "com.example.VaultCreationKeyPolicyTest"]
TEE = "                    KeyProperties.SECURITY_LEVEL_TRUSTED_ENVIRONMENT -> HardwareBackingLevel.TRUSTED_ENVIRONMENT\n"
SW = "                    KeyProperties.SECURITY_LEVEL_SOFTWARE -> HardwareBackingLevel.SOFTWARE\n"
ELSE = "                    else -> HardwareBackingLevel.UNVERIFIABLE\n"
m.MUTANTS = {
    "fixed": [],
    "M1": [(SEALER, TEE, "                    KeyProperties.SECURITY_LEVEL_TRUSTED_ENVIRONMENT,\n                    KeyProperties.SECURITY_LEVEL_UNKNOWN_SECURE -> HardwareBackingLevel.TRUSTED_ENVIRONMENT /*MUTATION-M1*/\n")],
    "M2": [(SEALER, ELSE, "                    else -> HardwareBackingLevel.SOFTWARE /*MUTATION-M2*/\n")],
    "M3": [(SEALER, SW, "                    /*MUTATION-M3*/\n")],
    "M4": [(SEALER, ELSE, "                    KeyProperties.SECURITY_LEVEL_UNKNOWN -> HardwareBackingLevel.SOFTWARE /*MUTATION-M4*/\n" + ELSE)],
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        text = open(SEALER, encoding="utf-8").read(); bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [text.count(o) for p, o, _n in reps]; bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

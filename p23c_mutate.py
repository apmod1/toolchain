#!/usr/bin/env python3
"""Mutation driver for P2.3 commit 2 (refusal at vault creation). Reuses f2_mutate.one().
Usage: p23c_mutate.py RESULTS_DIR JOB[:REPEATS] ... | --check"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SVR = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
SEALER = f"{m.REPO}/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
MODELS = f"{m.REPO}/app/src/main/java/com/example/crypto/CryptoModels.kt"
m.CLASSES = ["com.example.VaultCreationKeyPolicyTest", "com.example.KeyProtectionTruthfulnessTest",
             "com.example.HardwareVaultSealerContractTest"]
PRE = "                if (!level.isVerifiedHardware) {\n"
GATE1 = "            if (!isConfiguredBefore) {\n                val level = vaultSealer.getHardwareBackingLevel()\n"
GATE2 = "                if (!isConfiguredBefore) {\n                    // The same policy for the keys this vault will use."
WEAK = "                    if (weakest != null) {\n"
DEL1 = "                        runCatching { vaultSealer.deleteRateLimitBucketKeys(newVaultId) }\n"
DEL2 = "                        runCatching { vaultSealer.deleteRateLimitBucketKeys(newForeignBucketId) }\n"
FILL1 = "                    passwordChars.fill('\\u0000')\n                    return@withLock Result.failure(keyProtectionRefusal(level))\n"
FILL2 = "                        passwordChars.fill('\\u0000')\n                        return@withLock Result.failure(keyProtectionRefusal(weakest))\n"
MGR = "                ?: return HardwareBackingLevel.UNVERIFIABLE\n            inspectKeyBackingLevel(key)\n"
PREP = "        // inspection error must never refuse an authentication. The level is checked when a vault is CREATED.\n        getOrCreateRateLimitKey(alias)\n"
PRED = "        get() = this == STRONGBOX || this == TRUSTED_ENVIRONMENT\n"
m.MUTANTS = {
    "fixed": [],
    # remove the pre-Argon2 refusal
    "Q1": [(SVR, PRE, "                if (false /*MUTATION-Q1*/ && !level.isVerifiedHardware) {\n")],
    # remove the per-key bucket check
    "Q2": [(SVR, "                        .firstOrNull { !it.isVerifiedHardware }\n", "                        .firstOrNull { false /*MUTATION-Q2*/ && !it.isVerifiedHardware }\n")],
    # refuse on rotation too (pre-Argon2 gate, and the per-key gate)
    "Q3": [(SVR, GATE1, "            if (true /*MUTATION-Q3*/) {\n                val level = vaultSealer.getHardwareBackingLevel()\n")],
    "Q3b": [(SVR, GATE2, "                if (true /*MUTATION-Q3b*/) {\n                    // The same policy for the keys this vault will use.")],
    # skip the cleanup of the two prepared buckets (each one)
    "Q4a": [(SVR, DEL1, "                        /*MUTATION-Q4a*/\n")],
    "Q4b": [(SVR, DEL2, "                        /*MUTATION-Q4b*/\n")],
    # the password is not zeroed on a refusal path
    "Q5": [(SVR, FILL1, "                    /*MUTATION-Q5*/\n                    return@withLock Result.failure(keyProtectionRefusal(level))\n")],
    "Q5b": [(SVR, FILL2, "                        /*MUTATION-Q5b*/\n                        return@withLock Result.failure(keyProtectionRefusal(weakest))\n")],
    # a generic exception instead of the typed one
    "Q6": [(SVR, "return@withLock Result.failure(keyProtectionRefusal(level))",
                 "return@withLock Result.failure(IllegalStateException(\"refused /*MUTATION-Q6*/\"))")],
    "Q6b": [(SVR, "return@withLock Result.failure(keyProtectionRefusal(weakest))",
                  "return@withLock Result.failure(IllegalStateException(\"refused /*MUTATION-Q6b*/\"))")],
    # both messages the same (SOFTWARE and UNVERIFIABLE no longer distinct)
    "Q6c": [(SVR, "        if (level == HardwareBackingLevel.UNVERIFIABLE) {\n            \"The device's key protection",
                  "        if (level == HardwareBackingLevel.UNVERIFIABLE && false /*MUTATION-Q6c*/) {\n            \"The device's key protection")],
    # the predicate accepts SOFTWARE / UNVERIFIABLE / refuses TEE
    "Q7": [(MODELS, PRED, "        get() = this == STRONGBOX || this == TRUSTED_ENVIRONMENT || this == SOFTWARE /*MUTATION-Q7*/\n")],
    "Q7b": [(MODELS, PRED, "        get() = this == STRONGBOX || this == TRUSTED_ENVIRONMENT || this == UNVERIFIABLE /*MUTATION-Q7b*/\n")],
    "Q7c": [(MODELS, PRED, "        get() = this == STRONGBOX /*MUTATION-Q7c*/\n")],
    "Q7d": [(MODELS, PRED, "        get() = this == TRUSTED_ENVIRONMENT /*MUTATION-Q7d*/\n")],
    # the manager's per-key inspection returns a constant
    "Q8": [(SEALER, MGR, "                ?: return HardwareBackingLevel.UNVERIFIABLE\n            HardwareBackingLevel.TRUSTED_ENVIRONMENT /*MUTATION-Q8*/\n")],
    "Q8b": [(SEALER, MGR, "                ?: return HardwareBackingLevel.TRUSTED_ENVIRONMENT /*MUTATION-Q8b*/\n            inspectKeyBackingLevel(key)\n")],
    # a use-time refusal in prepareRateLimitKey
    "Q9": [(SEALER, PREP, "        // inspection error must never refuse an authentication. The level is checked when a vault is CREATED.\n        check(inspectKeyBackingLevel(getOrCreateRateLimitKey(alias)).isVerifiedHardware) { \"use-time refusal /*MUTATION-Q9*/\" }\n")],
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        texts = {p: open(p, encoding="utf-8").read() for p in (SVR, SEALER, MODELS)}
        bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [texts[p].count(o) for p, o, _n in reps]; bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

#!/usr/bin/env python3
"""Mutation driver for P2.3 commit 1 (truthful key-protection reporting). Reuses f2_mutate.one().
Usage: p23_mutate.py RESULTS_DIR JOB[:REPEATS] ... | --check"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SEALER = f"{m.REPO}/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
MODELS = f"{m.REPO}/app/src/main/java/com/example/crypto/CryptoModels.kt"
m.CLASSES = ["com.example.KeyProtectionTruthfulnessTest"]
CHECK_GET = "        get() = hardwareBacking.isVerifiedHardware && isUnlockedDeviceRequired\n"
m.MUTANTS = {
    "fixed": [],
    # an inspection failure is mapped back to SOFTWARE (in the inspection, and in getHardwareBackingLevel)
    "T1": [(SEALER, "            // The inspection itself failed: that says nothing about the key, so it is NOT reported as software-backed.\n            HardwareBackingLevel.UNVERIFIABLE\n",
                    "            HardwareBackingLevel.SOFTWARE /*MUTATION-T1*/\n")],
    "T1b": [(SEALER, "            inspectKeyBackingLevel(secretKey)\n        } catch (_: Throwable) {\n            HardwareBackingLevel.UNVERIFIABLE\n",
                     "            inspectKeyBackingLevel(secretKey)\n        } catch (_: Throwable) {\n            HardwareBackingLevel.SOFTWARE /*MUTATION-T1b*/\n")],
    # no warning for an unverifiable level
    "T2": [(SEALER, '            HardwareBackingLevel.UNVERIFIABLE -> "Key protection level could not be verified"\n', "            HardwareBackingLevel.UNVERIFIABLE -> null /*MUTATION-T2*/\n")],
    # the checklist ignores the level / accepts software / ignores the unlock binding
    "T3": [(MODELS, CHECK_GET, "        get() = isUnlockedDeviceRequired /*MUTATION-T3*/\n")],
    "T3b": [(MODELS, CHECK_GET, "        get() = (hardwareBacking.isVerifiedHardware || hardwareBacking == HardwareBackingLevel.SOFTWARE) && isUnlockedDeviceRequired /*MUTATION-T3b*/\n")],
    "T5": [(MODELS, CHECK_GET, "        get() = hardwareBacking.isVerifiedHardware /*MUTATION-T5*/\n")],
    # a use-time refusal is reinstated (rate-limit key, and install marker)
    "T4": [(SEALER, "        // inspection error must never refuse an authentication. The level is checked when a vault is CREATED.\n        getOrCreateRateLimitKey(alias)\n",
                    "        // inspection error must never refuse an authentication. The level is checked when a vault is CREATED.\n        check(inspectKeyBackingLevel(getOrCreateRateLimitKey(alias)) != HardwareBackingLevel.UNVERIFIABLE) { \"use-time refusal /*MUTATION-T4*/\" }\n")],
    "T4b": [(SEALER, "        // Report-only, as for the rate-limit keys.\n        getOrCreateRateLimitKey(alias)\n",
                     "        // Report-only, as for the rate-limit keys.\n        check(inspectKeyBackingLevel(getOrCreateRateLimitKey(alias)) != HardwareBackingLevel.UNVERIFIABLE) { \"use-time refusal /*MUTATION-T4b*/\" }\n")],
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        texts = {p: open(p, encoding="utf-8").read() for p in (SEALER, MODELS)}
        bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [texts[p].count(o) for p, o, _n in reps]; bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

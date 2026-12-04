#!/usr/bin/env python3
"""Mutation driver for the false-failed-authentication fix (three sites). Reuses f2_mutate.one().
Mutants per site k (1 = verifyStoredPasswordBytesLocked, 2 = decrypt CK2 local branch, 3 = decrypt CK1 branch):
  Sk  the whole suppression removed (condition forced false)       -> must be killed by that site's correct-password test
  Vk  the verifier condition dropped                                -> must be killed by that site's WRONG-password control
  Lk  the lock-sequence condition dropped                           -> must be killed by that site's tamper control
Usage: p25_mutate.py RESULTS_DIR JOB[:REPEATS] ... | --check"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SVR = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
m.CLASSES = ["com.example.TemporaryLeaseScrubTest"]
C1 = "            } else if (verifierMatches && currentLockEventSequence() != expectedLockSeq) {\n"
C2 = ("                        if (verifierMatches && !subkeyMatches && currentLockEventSequence() != lockSeqAtRequestStart) {\n"
      "                            // A lock that lands")
C3 = ("                    if (verifierMatches && !subkeyMatches && currentLockEventSequence() != lockSeqAtRequestStart) {\n"
      "                        // A lock that lands")
def variants(site, old, mk):
    return {
        f"S{site}": [(SVR, old, mk("false /*MUTATION-S%d*/" % site))],
        f"V{site}": [(SVR, old, mk("%scurrentLockEventSequence() != %s /*MUTATION-V%d*/" % ("" if site == 1 else "!subkeyMatches && ", LOCKVAR[site], site)))],
        f"L{site}": [(SVR, old, mk("verifierMatches%s /*MUTATION-L%d*/" % ("" if site == 1 else " && !subkeyMatches", site)))],
    }
LOCKVAR = {1: "expectedLockSeq", 2: "lockSeqAtRequestStart", 3: "lockSeqAtRequestStart"}
m.MUTANTS = {"fixed": []}
m.MUTANTS.update(variants(1, C1, lambda c: f"            }} else if ({c}) {{\n"))
m.MUTANTS.update(variants(2, C2, lambda c: f"                        if ({c}) {{\n                            // A lock that lands"))
m.MUTANTS.update(variants(3, C3, lambda c: f"                    if ({c}) {{\n                        // A lock that lands"))

R1 = "                registerTemporaryByteLease(it.vaultWrapSubkey)\n            }\n"
R3 = "                        registerTemporaryByteLease(it.vaultWrapSubkey)\n                    }\n"
m.MUTANTS["R1"] = [(SVR, R1, "                registerTemporaryByteLease(it.vaultWrapSubkey)\n                registerTemporaryByteLease(it.keyVerifier) /*MUTATION-R1*/\n            }\n")]
m.MUTANTS["R3"] = [(SVR, R3, "                        registerTemporaryByteLease(it.vaultWrapSubkey)\n                        registerTemporaryByteLease(it.keyVerifier) /*MUTATION-R3*/\n                    }\n")]
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        text = open(SVR, encoding="utf-8").read(); bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [text.count(o) for p, o, _n in reps]; bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

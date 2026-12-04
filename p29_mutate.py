#!/usr/bin/env python3
"""Mutation driver for the SOFTWARE-level wording. Each mutant restores the OLD text of one surface:
S1 = StrongBoxKeyStoreManager.getKeyProtectionWarning levelNote, S2 = HardwareBackingLevel.SOFTWARE.detail. Reuses f2_mutate.one().
Usage: p29_mutate.py <results_dir> fixed S1 S2      |      p29_mutate.py <results_dir> --check [<repo-like root>]"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ROOT = m.REPO
if len(sys.argv) > 3 and sys.argv[2] == "--check":
    ROOT = sys.argv[3]  # point at a directory holding the edited copies (same relative layout)
MGR = f"{ROOT}/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
MODELS = f"{ROOT}/app/src/main/java/com/example/crypto/CryptoModels.kt"
m.CLASSES = ["com.example.KeyProtectionTruthfulnessTest"]
NEW_S1 = '            HardwareBackingLevel.SOFTWARE -> "Android KeyStore reported a software-backed key, not StrongBox or TEE"\n'
OLD_S1 = '            HardwareBackingLevel.SOFTWARE -> "Software-backed Android KeyStore (device lacks hardware TEE/StrongBox)" /*MUTATION-S1*/\n'
NEW_S2 = '        detail = "Android KeyStore reported a software-backed key, not StrongBox or TEE"\n'
OLD_S2 = '        detail = "App-isolated Android KeyStore (device lacks hardware TEE/StrongBox)" /*MUTATION-S2*/\n'
m.MUTANTS = {"fixed": [], "S1": [(MGR, NEW_S1, OLD_S1)], "S2": [(MODELS, NEW_S2, OLD_S2)]}
if __name__ == "__main__":
    results = sys.argv[1]
    if sys.argv[2] == "--check":
        bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [open(p, encoding="utf-8").read().count(o) for p, o, _n in reps]; bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    os.makedirs(results, exist_ok=True)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

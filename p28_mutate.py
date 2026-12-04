#!/usr/bin/env python3
"""Mutation driver for the final UNVERIFIABLE wording. W3: the text committed in 3cb5d3b restored. W1: the ORIGINAL text ('Try again') restored. Reuses f2_mutate.one()."""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SVR = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
m.CLASSES = ["com.example.VaultCreationKeyPolicyTest"]
NEW = ('            "The Android KeyStore did not report a verified hardware security level (StrongBox or TEE) for a key this vault " +\n'
       '                "needs, so its protection could not be verified and the vault was not created. This happens when the key " +\n'
       '                "inspection fails, when the key cannot be created, or when the platform reports an unspecified or " +\n'
       '                "unrecognised security level. A failed inspection or a key that could not be created can be transient and " +\n'
       '                "may succeed on a retry; a platform that always reports an unspecified or unrecognised level will keep " +\n'
       '                "refusing."\n')
W3 = ('            "The Android KeyStore did not report a verified hardware security level (StrongBox or TEE) for a key this vault " +\n'
      '                "needs, so its protection could not be verified and the vault was not created. This happens when the key " +\n'
      '                "inspection fails, when the key cannot be created, or when the platform reports an unspecified security " +\n'
      '                "level. A failed inspection may succeed on a retry; a platform that always reports an unspecified level " +\n'
      '                "will keep refusing." /*MUTATION-W3*/\n')
W1 = ('            "The device\'s key protection could not be verified, so the vault was not created. Try again; if it keeps failing, " + /*MUTATION-W1*/\n'
      '                "check that the secure lock screen and the Android KeyStore are working."\n')
m.MUTANTS = {"fixed": [], "W3": [(SVR, NEW, W3)], "W1": [(SVR, NEW, W1)]}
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

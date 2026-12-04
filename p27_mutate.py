#!/usr/bin/env python3
"""Mutation driver for the refusal wording: the old strings restored (one mutant per message). Reuses f2_mutate.one()."""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SVR = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
m.CLASSES = ["com.example.VaultCreationKeyPolicyTest"]
UNV = ('            "The Android KeyStore did not report a verified hardware security level (StrongBox or TEE) for a key this vault " +\n'
       '                "needs, so its protection could not be verified and the vault was not created. This happens when the key " +\n'
       '                "inspection fails, when the key cannot be created, or when the platform reports an unspecified security " +\n'
       '                "level. A failed inspection may succeed on a retry; a platform that always reports an unspecified level " +\n'
       '                "will keep refusing."\n')
SW = ('            "The Android KeyStore reported a key this vault needs as software-backed, not StrongBox or TEE, so the vault " +\n'
      '                "was not created. The KeyStore falls back to a software-backed key when it cannot create one in StrongBox or TEE."\n')
m.MUTANTS = {
    "fixed": [],
    "W1": [(SVR, UNV, '            "The device\'s key protection could not be verified, so the vault was not created. Try again; if it keeps failing, " + /*MUTATION-W1*/\n                "check that the secure lock screen and the Android KeyStore are working."\n')],
    "W2": [(SVR, SW, '            "This device can only protect the vault key in software (no hardware TEE or StrongBox), so the vault was not created." /*MUTATION-W2*/\n')],
}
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

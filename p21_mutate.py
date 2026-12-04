#!/usr/bin/env python3
"""Mutation driver for P2.1 step 2 (replace the two production test hooks). Reuses f2_mutate.one().
Classes: the NEW publication-window tests and TemporaryLeaseScrubTest (which still holds one old hook test:
for each mutant check that a NEW test is among the failures). Usage: p21_mutate.py RESULTS_DIR JOB[:REPEATS] ... | --check"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
REPO = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
CTRL = f"{m.REPO}/app/src/main/java/com/example/ime/EphemeralPeekController.kt"
m.CLASSES = ["com.example.ResultPublicationWindowTest", "com.example.TemporaryLeaseScrubTest"]
if os.environ.get("P21_ALL"):  # full-suite mode: every test class (used for the survivors)
    import glob
    m.CLASSES = ["com.example." + os.path.basename(f)[:-3] for f in sorted(glob.glob(f"{m.REPO}/app/src/test/java/com/example/*Test.kt"))]
I24, I28 = " " * 24, " " * 28
VALID_FULL = (f"{I24}val valid = expectedGeneration == requestGeneration &&\n{I28}currentLockSeq == expectedLockSeq &&\n"
              f"{I28}currentClearEpoch == expectedClearEpoch &&\n{I28}(!requiresLocalSession || isLocalSessionUnlocked) &&\n"
              f"{I28}!result.plaintext.isWiped\n")
def valid(parts, tag):
    body = f" &&\n{I28}".join(parts)
    return f"{I24}val valid = {body} /*MUTATION-{tag}*/\n"
G, L, C, S, W = ("expectedGeneration == requestGeneration", "currentLockSeq == expectedLockSeq", "currentClearEpoch == expectedClearEpoch",
                 "(!requiresLocalSession || isLocalSessionUnlocked)", "!result.plaintext.isWiped")
ACT = ("            if (_vaultLockEventFlow.value != expectedLockSeq ||\n                clearEpochSequence.get() != expectedClearEpoch\n"
       "            ) {\n                return null\n            }\n")
m.MUTANTS = {
    "fixed": [],
    # publication side (EphemeralPeekController, Success branch)
    "N1a": [(CTRL, VALID_FULL, f"{I24}val valid = true /*MUTATION-N1a*/\n")],                 # every result accepted
    "N1b": [(CTRL, VALID_FULL, valid([G, C, S, W], "N1b"))],                                  # drop only the lockSeq compare
    "N1g": [(CTRL, VALID_FULL, valid([L, C, S, W], "N1g"))],                                  # drop only the generation compare
    "N1bg": [(CTRL, VALID_FULL, valid([C, S, W], "N1bg"))],                                   # drop both
    "N1u": [(CTRL, VALID_FULL, valid([G, L, C, W], "N1u"))],                                  # drop the local-session clause
    "N3": [(CTRL, "        _state.value.secretBuffer?.wipe()\n        _state.value = EphemeralPeekUiState(totalTimeoutMillis = peekTimeoutMillis)\n",
                  "        /*MUTATION-N3*/\n        _state.value = EphemeralPeekUiState(totalTimeoutMillis = peekTimeoutMillis)\n")],   # the gate callback does not wipe the published buffer
    # activation side (SecureVaultRepository.tryActivateSessionIfRequestValid and the lock)
    "N2": [(REPO, ACT, "            if (false /*MUTATION-N2*/) {\n                return null\n            }\n")],      # activation never re-validated
    "N2a": [(REPO, ACT, "            if (clearEpochSequence.get() != expectedClearEpoch /*MUTATION-N2a*/\n            ) {\n                return null\n            }\n")],   # drop only the lockSeq compare
    "N2b": [(REPO, ACT, "            if (_vaultLockEventFlow.value != expectedLockSeq /*MUTATION-N2b*/\n            ) {\n                return null\n            }\n")],     # drop only the clearEpoch compare
    "N4": [(REPO, "        for (tempLease in activeTemporaryByteLeases) {\n            tempLease.fill(0)\n        }\n", "        /*MUTATION-N4*/\n")],  # the lock does not zero registered leases
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        texts = {p: open(p, encoding="utf-8").read() for p in (REPO, CTRL)}
        bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [texts[p].count(o) for p, o, _n in reps]; bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

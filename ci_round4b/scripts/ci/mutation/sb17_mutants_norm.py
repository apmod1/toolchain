"""Round-4 mutant list, normalised to (id, part, description, [(file_key, old, new), ...]).

file_key: "H" = app/src/test/java/com/example/ConcurrencyTestKit.kt (test support),
          "S" = app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt,
          "R" = app/src/main/java/com/example/crypto/SecureVaultRepository.kt.
The three mutant files next to this module are loaded unchanged (their sha256 is frozen in FROZEN.txt).
M19 comes from the round-3 helper sb13_mutate.py (a lambda there) and is written out here as an (old, new) pair.
"""
import os, runpy

HERE = os.path.dirname(os.path.abspath(__file__))

FILES = {
    "H": "app/src/test/java/com/example/ConcurrencyTestKit.kt",
    "S": "app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt",
    "R": "app/src/main/java/com/example/crypto/SecureVaultRepository.kt",
}

PART_B_IDS = ["P06_pending_kept_for_new_key", "D04_discard_pending_kept", "F02_generation_failure_sets_pending"]

M19 = ("M19", "deleteKeysExcept does not clear pendingAdoption",
       [("S", "                    pendingAdoption = false\n                    val prefsCleared",
              "                    val prefsCleared")])


def _load(name):
    return runpy.run_path(os.path.join(HERE, name))["M"]


def build():
    out = []
    for mid, desc, edits in _load("sb16_mutants.py"):
        out.append((mid, "A", desc, [("H", o, n) for o, n in edits]))
    s14 = dict((m[0], m) for m in _load("sb14_mutants.py"))
    for mid in PART_B_IDS:
        _, desc, edits = s14[mid]          # KeyError here means a part B id is missing from sb14_mutants.py
        out.append((mid, "B", desc, [("S", o, n) for o, n in edits]))
    out.append((M19[0], "B", M19[1], list(M19[2])))
    for mid, desc, edits in _load("sb15_mutants.py"):
        out.append((mid, "C", desc, [(f, o, n) for f, o, n in edits]))
    ids = [m[0] for m in out]
    assert len(ids) == len(set(ids)), "duplicate mutant ids"
    for _, _, _, edits in out:
        assert edits and all(f in FILES for f, _, _ in edits)
    counts = dict((p, sum(1 for m in out if m[1] == p)) for p in "ABC")
    assert counts == {"A": 34, "B": 4, "C": 24}, counts
    return out


ALL = build()

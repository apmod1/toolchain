#!/usr/bin/env python3
"""Mutation driver for the P2.1 hygiene scans. Reuses f2_mutate.one(). Usage: p21h_mutate.py RESULTS_DIR JOB[:REPEATS] ... | --check"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("f2m", "/home/vboxuser/toolchain/f2_mutate.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SVR = f"{m.REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
ZSF = f"{m.REPO}/app/src/main/java/com/example/ui/components/ZeroizableSecretField.kt"
m.CLASSES = ["com.example.ProductionSourceHygieneTest"]
A_SVR = "    private val activeTemporaryByteLeases = ArrayList<ByteArray>()\n"
A_ZSF = "    internal var onWipedCallback: (() -> Unit)? = null\n"
m.MUTANTS = {
    "fixed": [],
    # the original hook, re-added by name: the name scan (and the structural scan) must fail
    "H1": [(SVR, A_SVR, A_SVR + "    @Volatile\n    internal var beforeSessionActivationTestHook: (() -> Unit)? = null /*MUTATION-H1*/\n")],
    # an innocuously named hook: only the structural scan can see it
    "H2": [(SVR, A_SVR, A_SVR + "    internal var onBeforeActivation: (() -> Unit)? = null /*MUTATION-H2*/\n")],
    # a non-nullable function-typed hook
    "H3": [(SVR, A_SVR, A_SVR + "    internal var checkpoint: () -> Unit = {} /*MUTATION-H3*/\n")],
    # a SECOND callback next to the allowlisted one: the allowlist must be exact
    "H4": [(ZSF, A_ZSF, A_ZSF + "    internal var onOtherCallback: (() -> Unit)? = null /*MUTATION-H4*/\n")],
    # a TestOnly name that is not function-typed: only the name scan can see it
    "H5": [(SVR, A_SVR, A_SVR + "    private val beforePublishTestOnlyFlag = false /*MUTATION-H5*/\n")],
}
if __name__ == "__main__":
    results = sys.argv[1]; os.makedirs(results, exist_ok=True)
    if sys.argv[2] == "--check":
        texts = {p: open(p, encoding="utf-8").read() for p in (SVR, ZSF)}
        bad = 0
        for job, reps in m.MUTANTS.items():
            counts = [texts[p].count(o) for p, o, _n in reps]; bad += sum(c != 1 for c in counts); print(job, counts)
        print("PATTERN PROBLEMS:", bad); sys.exit(1 if bad else 0)
    for spec_ in sys.argv[2:]:
        job, _, reps = spec_.partition(":")
        for i in range(1, int(reps or 1) + 1): m.one(job, i, results)

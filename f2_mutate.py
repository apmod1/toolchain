#!/usr/bin/env python3
"""Mutation driver for follow-up Finding 2 (StalePromptKeyCommitTest + KeyOriginPlumbingTest).
Same protocol as f1_mutate.py: save file, apply mutant (each old string must occur exactly once), run the two classes
uncached, copy XML and log, RESTORE, verify by sha256 and by grep for MUTATION markers under app/src.
Usage: f2_mutate.py RESULTS_DIR JOB[:REPEATS] ...
"""
import hashlib, os, re, shutil, subprocess, sys, xml.etree.ElementTree as ET

REPO = "/home/vboxuser/CipherKey1"
CTRL = f"{REPO}/app/src/main/java/com/example/ime/EphemeralPeekController.kt"
UI = f"{REPO}/app/src/main/java/com/example/ime/ImeKeyboardUi.kt"
CLASSES = ["com.example.StalePromptKeyCommitTest", "com.example.KeyOriginPlumbingTest"]
RES = f"{REPO}/app/build/test-results/testDebugUnitTest/TEST-%s.xml"

STALE_HDR = "} else if (!isOriginPromptCurrentLocked(origin as KeyOrigin.Passphrase, current)) {\n"
MUTANTS = {
    "fixed": [],
    "F2a": [(CTRL, STALE_HDR + "                    // The prompt the user saw is gone or has been replaced: drop the key, never type it into the host.\n                    emptyList()\n",
                   STALE_HDR + "                    // The prompt the user saw is gone or has been replaced: drop the key, never type it into the host.\n                    shouldFallbackToHost = true /*MUTATION-F2a*/\n                    emptyList()\n")],
    "F2b": [(CTRL, STALE_HDR + "                    emptyList()\n                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {\n                    onSynchronousSecurityGateInvalidationLocked()\n                } else if (current.isUnicodeHexMode) {\n                    var hadDigits = false",
                   STALE_HDR + "                    shouldFallbackToHost = true /*MUTATION-F2b*/\n                    emptyList()\n                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {\n                    onSynchronousSecurityGateInvalidationLocked()\n                } else if (current.isUnicodeHexMode) {\n                    var hadDigits = false")],
    "F2c": [(CTRL, STALE_HDR + "                    emptyList()\n                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {\n                    onSynchronousSecurityGateInvalidationLocked()\n                } else if (current.isUnicodeHexMode) {\n                    action = 2",
                   STALE_HDR + "                    action = 1 /*MUTATION-F2c*/\n                    emptyList()\n                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {\n                    onSynchronousSecurityGateInvalidationLocked()\n                } else if (current.isUnicodeHexMode) {\n                    action = 2")],
    "F2d": [(CTRL, "current.isPassphrasePromptActive && current.promptCloseSequence == origin.promptCloseSequence",
                   "current.isPassphrasePromptActive /*MUTATION-F2d*/")],
    "F2e": [(CTRL, "onKeyCommit(text, keyOriginOf(_state.value), onBufferLimitExceeded, fallbackCommitToHost)",
                   "onKeyCommit(text, KeyOrigin.Host /*MUTATION-F2e*/, onBufferLimitExceeded, fallbackCommitToHost)")],
    "F2e2": [(CTRL, "onBackspace(keyOriginOf(_state.value), fallbackBackspaceHost)",
                    "onBackspace(KeyOrigin.Host /*MUTATION-F2e2*/, fallbackBackspaceHost)")],
    "F2e3": [(CTRL, "onEnter(keyOriginOf(_state.value), fallbackEnterHost, onError)",
                    "onEnter(KeyOrigin.Host /*MUTATION-F2e3*/, fallbackEnterHost, onError)")],
    "F2f": [(UI, "val keyOrigin = keyOriginOf(state.peekState)", "val keyOrigin: KeyOrigin = KeyOrigin.Host /*MUTATION-F2f*/")],
    "F2g": [(UI, "val enterKey: () -> Unit = { onEnter(keyOrigin) }", "val enterKey: () -> Unit = { onEnter(KeyOrigin.Host /*MUTATION-F2g*/) }")],
    "F2h": [(CTRL, "if (origin is KeyOrigin.Host) {\n                    shouldFallbackToHost = true\n                    emptyList()\n                } else if (!isOriginPromptCurrentLocked(origin as KeyOrigin.Passphrase, current)) {\n                    // The prompt the user saw",
                   "if (origin is KeyOrigin.Host && !current.isPassphrasePromptActive /*MUTATION-F2h*/) {\n                    shouldFallbackToHost = true\n                    emptyList()\n                } else if (!isOriginPromptCurrentLocked(origin as KeyOrigin.Passphrase, current)) {\n                    // The prompt the user saw")],
}


def sha(b): return hashlib.sha256(b).hexdigest()


def summarise():
    n = 0; bad = []
    for c in CLASSES:
        p = RES % c
        if not os.path.exists(p):
            return None, ["NO XML for " + c]
        r = ET.parse(p).getroot(); n += int(r.get("tests"))
        for tc in r.findall("testcase"):
            x = tc.find("failure"); x = x if x is not None else tc.find("error")
            if x is not None:
                bad.append(tc.get("name").replace("follow-up F2 ", "").replace("origin - ", "o:")[:58])
    return n, bad


def one(job, run_no, results):
    saved = {}
    edits = {}
    for path, old, new in MUTANTS[job]:
        if path not in saved:
            saved[path] = open(path, "rb").read()
            edits[path] = saved[path].decode("utf-8")
        assert edits[path].count(old) == 1, f"{job}: {edits[path].count(old)} matches for {old[:70]!r}"
        edits[path] = edits[path].replace(old, new)
    out = f"{results}/{job}-{run_no}"
    os.makedirs(out, exist_ok=True)
    try:
        for path, text in edits.items():
            open(path, "w", encoding="utf-8").write(text)
        filt = " ".join(f"--tests '{c}'" for c in CLASSES)
        cmd = (". ~/toolchain/env.sh >/dev/null 2>&1; cd %s; rm -rf /tmp/resource-loader* app/build/test-results; "
               "gradle cleanTestDebugUnitTest testDebugUnitTest %s --no-daemon --no-build-cache --console=plain > %s/gradle.log 2>&1" % (REPO, filt, out))
        subprocess.run(["bash", "-c", cmd], check=False)
    finally:
        for path, b in saved.items():
            open(path, "wb").write(b)
    ok_restore = all(sha(open(p, "rb").read()) == sha(b) for p, b in saved.items())
    residue = subprocess.run(["grep", "-rn", "MUTATION", f"{REPO}/app/src"], capture_output=True, text=True).stdout.strip()
    log = open(f"{out}/gradle.log").read()
    cached = bool(re.search(r"testDebugUnitTest (FROM-CACHE|UP-TO-DATE)", log))
    compile_err = "e: file://" in log
    n, bad = summarise()
    for c in CLASSES:
        p = RES % c
        if os.path.exists(p): shutil.copy(p, f"{out}/{c.split('.')[-1]}.xml")
    line = f"{job}#{run_no}: tests={n} failing={len(bad)} {bad} (compile_error={compile_err})"
    line += f" | restored={'yes' if ok_restore else 'NO'} residue={'none' if not residue else residue} cached={cached}"
    open(f"{results}/summary.txt", "a").write(line + "\n")
    print(line, flush=True)


if __name__ == "__main__":
    results = sys.argv[1]
    os.makedirs(results, exist_ok=True)
    for spec in sys.argv[2:]:
        job, _, reps = spec.partition(":")
        for i in range(1, int(reps or 1) + 1):
            one(job, i, results)

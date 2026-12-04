#!/usr/bin/env python3
"""Mutation driver for follow-up Finding 1 (SessionMaterialLeaseRaceTest).

For each job: save the production file, apply the mutant (every old string must occur exactly once), run the test
class with the build cache off, copy the XML and log, RESTORE the file, and verify (sha256 equal to the saved bytes,
no MUTATION marker left under app/src). A job with no replacements is a plain re-run of the unmutated code.
Results go to RESULTS/<job>/ and a one-line summary per job is appended to RESULTS/summary.txt.
Usage: f1_mutate.py RESULTS_DIR JOB[:REPEATS] ...   (JOB names are keys of MUTANTS, or 'fixed')
"""
import hashlib, os, re, shutil, subprocess, sys, xml.etree.ElementTree as ET

REPO = "/home/vboxuser/CipherKey1"
FILE = f"{REPO}/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
CLS = "com.example.SessionMaterialLeaseRaceTest"
XML = f"{REPO}/app/build/test-results/testDebugUnitTest/TEST-{CLS}.xml"

ENC_CALL = "            val outcome = try {\n                cryptoProvider.encrypt(plaintextChars, lease.subkey, lease.salt)"
DEC_CALL = "            val outcome = try {\n                cryptoProvider.decrypt(ciphertextToken, lease.subkey)"
ADD_LEASES = "                activeTemporaryByteLeases.add(keyCopy)\n                activeTemporaryByteLeases.add(saltCopy)\n"
LATE_REG = "            registerTemporaryByteLease(lease.subkey); registerTemporaryByteLease(lease.salt) /*MUTATION-F1a*/\n"
WIDE = "            java.util.concurrent.locks.LockSupport.parkNanos(300_000L) /*MUTATION-F1a2*/\n"

MUTANTS = {
    "fixed": [],
    # registration moved back outside the gate (the original defect), stale checks left in
    "F1a": [(ADD_LEASES, "                /*MUTATION-F1a*/\n"), (ENC_CALL, LATE_REG + ENC_CALL), (DEC_CALL, LATE_REG + DEC_CALL)],
    # same, with the window widened so that it is hit reliably
    "F1a2": [(ADD_LEASES, "                /*MUTATION-F1a2*/\n"), (ENC_CALL, WIDE + LATE_REG + ENC_CALL), (DEC_CALL, WIDE + LATE_REG + DEC_CALL)],
    # no stale-result check in encrypt
    "F1b": [("if (!isSessionMaterialCurrent(lease)) {\n                EncryptionResult.Failure(\"Vault was",
             "if (false /*MUTATION-F1b*/) {\n                EncryptionResult.Failure(\"Vault was")],
    # no stale-result check in decrypt
    "F1c": [("if (!isSessionMaterialCurrent(lease)) {\n                // A lock or clear overtook",
             "if (false /*MUTATION-F1c*/) {\n                // A lock or clear overtook")],
    # stale decrypt result is discarded but its plaintext is not wiped
    "F1d": [("                if (outcome is DecryptionResult.Success) outcome.wipe()\n", "                /*MUTATION-F1d*/\n")],
    # encrypt never releases its lease
    "F1e": [("            plaintextChars.fill('\\u0000')\n            lease?.let { releaseSessionMaterial(it) }\n",
             "            plaintextChars.fill('\\u0000')\n            /*MUTATION-F1e*/\n")],
    # decrypt never releases its lease
    "F1e2": [("            }\n        } finally {\n            lease?.let { releaseSessionMaterial(it) }\n        }\n    }\n",
              "            }\n        } finally {\n            /*MUTATION-F1e2*/\n        }\n    }\n")],
}


def sha(b): return hashlib.sha256(b).hexdigest()


def summarise(xml_path):
    r = ET.parse(xml_path).getroot()
    bad, stress = [], ""
    for tc in r.findall("testcase"):
        f = tc.find("failure"); e = tc.find("error"); x = f if f is not None else e
        if x is not None:
            bad.append(tc.get("name").split(" - ")[0][:40])
        m = re.search(r"\(rounds=.*?\)", " ".join(((x.get("message") or "") if x is not None else "").split()))
        if m: stress = m.group(0)
    return int(r.get("tests")), bad, stress


def one(job, run_no, results):
    original = open(FILE, "rb").read()
    h0 = sha(original)
    text = original.decode("utf-8")
    for old, new in MUTANTS[job]:
        assert text.count(old) == 1, f"{job}: old string occurs {text.count(old)} times: {old[:70]!r}"
        text = text.replace(old, new)
    out = f"{results}/{job}-{run_no}"
    os.makedirs(out, exist_ok=True)
    try:
        open(FILE, "w", encoding="utf-8").write(text)
        cmd = (". ~/toolchain/env.sh >/dev/null 2>&1; cd %s; rm -rf /tmp/resource-loader* app/build/test-results; "
               "gradle cleanTestDebugUnitTest testDebugUnitTest --tests '%s' --no-daemon --no-build-cache --console=plain > %s/gradle.log 2>&1" % (REPO, CLS, out))
        subprocess.run(["bash", "-c", cmd], check=False)
    finally:
        open(FILE, "wb").write(original)
    ok_restore = sha(open(FILE, "rb").read()) == h0
    residue = subprocess.run(["grep", "-rn", "MUTATION", f"{REPO}/app/src"], capture_output=True, text=True).stdout.strip()
    log = open(f"{out}/gradle.log").read()
    cached = bool(re.search(r"testDebugUnitTest (FROM-CACHE|UP-TO-DATE)", log))
    compile_err = "e: file://" in log or "Compilation error" in log
    if os.path.exists(XML):
        shutil.copy(XML, f"{out}/result.xml")
        n, bad, stress = summarise(XML)
        line = f"{job}#{run_no}: tests={n} failing={len(bad)} {bad} {stress}"
    else:
        line = f"{job}#{run_no}: NO XML (compile error={compile_err})"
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

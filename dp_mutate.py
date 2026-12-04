#!/usr/bin/env python3
"""Mutants for the decrypt plaintext-buffer fix. Usage: dp_mutate.py RESULTS_DIR JOB...
JOB = ctl | A | B | C | D. Each run: save files, apply one mutant (each pattern must match exactly once),
run DecryptPlaintextBufferZeroingTest uncached, copy XML, restore, verify sha256, grep MUTATION."""
import hashlib, os, shutil, subprocess, sys

REPO = "/home/vboxuser/CipherKey1"
ENG = REPO + "/app/src/main/java/com/example/crypto/LibsodiumEngine.kt"
MOD = REPO + "/app/src/main/java/com/example/crypto/CryptoModels.kt"
INNER = "                } finally {\n                    exactPlainBytes.fill(0)\n                }\n"
OUTER = "            decryptedBytes.fill(0)\n            if (isV2) aad.fill(0)\n"
CODEC = "            utf8Bytes.fill(0)\n"
MUT = {
    "ctl": [],
    # A: no zeroing of the plaintext array anywhere (engine inner, engine outer, codec)
    "A": [(ENG, INNER, "                }\n"), (ENG, OUTER, "            if (isV2) aad.fill(0)\n"), (MOD, CODEC, "")],
    # B: outer decryptedBytes.fill only (inner and codec still zero it on success and malformed paths)
    "B": [(ENG, OUTER, "            if (isV2) aad.fill(0)\n")],
    # C: inner finally only (redundant with the outer finally and the codec)
    "C": [(ENG, INNER, "                }\n")],
    # D: codec wipe only (redundant with the engine's two fills)
    "D": [(MOD, CODEC, "")],
}

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def main():
    out, jobs = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ)
    env.update(JAVA_HOME=os.path.expanduser("~/toolchain/jdk"), ANDROID_HOME=os.path.expanduser("~/toolchain/android"),
               GRADLE_USER_HOME=os.path.expanduser("~/toolchain/gradle-home"),
               GRADLE_OPTS="-Dorg.gradle.jvmargs=-Xmx2560m")
    env["PATH"] = env["JAVA_HOME"] + "/bin:" + env["PATH"]
    for job in jobs:
        files = {ENG: open(ENG).read(), MOD: open(MOD).read()}
        hashes = {p: sha(p) for p in files}
        new = dict(files)
        for p, old, rep in MUT[job]:
            assert new[p].count(old) == 1, (job, old, new[p].count(old))
            new[p] = new[p].replace(old, rep)
        shutil.rmtree(REPO + "/app/build/test-results", ignore_errors=True)
        subprocess.run("rm -rf /tmp/resource-loader*", shell=True)
        try:
            for p in files:
                if new[p] != files[p]:
                    open(p, "w").write(new[p])
            r = subprocess.run(
                ["./gradlew", "testDebugUnitTest", "--tests", "com.example.DecryptPlaintextBufferZeroingTest",
                 "--no-build-cache", "--console=plain"], cwd=REPO, env=env, capture_output=True, text=True)
            open(f"{out}/{job}.log", "w").write(r.stdout[-6000:] + r.stderr[-2000:])
            d = f"{out}/{job}_xml"
            shutil.rmtree(d, ignore_errors=True)
            src = REPO + "/app/build/test-results/testDebugUnitTest"
            if os.path.isdir(src):
                shutil.copytree(src, d)
        finally:
            for p, c in files.items():
                open(p, "w").write(c)
        ok = all(sha(p) == hashes[p] for p in files)
        mark = subprocess.run("grep -rn MUTATION app/src | head -2", shell=True, cwd=REPO, capture_output=True, text=True).stdout
        print(job, "gradle_rc=%d" % r.returncode, "restored=%s" % ok, "marker=%r" % mark, flush=True)

main()

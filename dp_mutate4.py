#!/usr/bin/env python3
"""Round 2 mutants for the decrypt plaintext-buffer fix (fix + codec change in place).
Usage: dp_mutate2.py RESULTS_DIR JOB...   JOB = ctl A B C D E F G H I K
Each run: save both files, apply one mutant (every pattern must match exactly once), run the two new test classes
uncached, copy the XML, restore in a finally, verify sha256, grep MUTATION."""
import hashlib, os, shutil, subprocess, sys

REPO = "/home/vboxuser/CipherKey1"
ENG = REPO + "/app/src/main/java/com/example/crypto/LibsodiumEngine.kt"
MOD = REPO + "/app/src/main/java/com/example/crypto/CryptoModels.kt"
INNER = "                } finally {\n                    exactPlainBytes.fill(0)\n                }\n"
OUTER = "            decryptedBytes.fill(0)\n            if (isV2) aad.fill(0)\n"
CODEC = "            utf8Bytes.fill(0)\n"
COND = ("                val exactPlainBytes = if (actualLen == decryptedBytes.size) {\n"
        "                    decryptedBytes\n                } else {\n"
        "                    decryptedBytes.copyOfRange(0, actualLen)\n                }\n")
DEC_NEW = ("        var charBuffer: CharBuffer? = null\n        try {\n"
           "            // Built inside the try so that an Error while creating the decoder still reaches the wipe of the input below.\n"
           "            val decoder = StandardCharsets.UTF_8.newDecoder()\n"
           "                .onMalformedInput(CodingErrorAction.REPORT)\n"
           "                .onUnmappableCharacter(CodingErrorAction.REPORT)\n")
DEC_OLD = ("        val decoder = StandardCharsets.UTF_8.newDecoder()\n"
           "            .onMalformedInput(CodingErrorAction.REPORT)\n"
           "            .onUnmappableCharacter(CodingErrorAction.REPORT)\n"
           "        var charBuffer: CharBuffer? = null\n        try {\n")
CHARBUF = ("            charBuffer?.let { buf ->\n                if (buf.hasArray()) {\n"
           "                    buf.array().fill('\\u0000')\n                }\n            }\n")
KEEP_END = "}\n"
MUT = {
    "ctl": [],
    "A": [(ENG, INNER, "                }\n"), (ENG, OUTER, "            if (isV2) aad.fill(0)\n"), (MOD, CODEC, "")],
    "B": [(ENG, OUTER, "            if (isV2) aad.fill(0)\n")],
    "C": [(ENG, INNER, "                }\n")],
    "D": [(MOD, CODEC, "")],
    "E": [(ENG, "if (actualLen == decryptedBytes.size) {", "if (actualLen != decryptedBytes.size) {")],
    "F": [(ENG, "                    decryptedBytes.copyOfRange(0, actualLen)\n", "                    decryptedBytes\n")],
    # G: the engine as it was before the fix (always copy, no inner finally), codec unchanged
    "G": [(ENG, COND, "                val exactPlainBytes = decryptedBytes.copyOfRange(0, actualLen)\n"), (ENG, INNER, "                }\n")],
    # H: the codec as it was before this round (decoder built before the try)
    "H": [(MOD, DEC_NEW, DEC_OLD)],
    "I": [(MOD, CHARBUF, "")],
    "K": [(ENG, "saltBytes = salt.copyOf()", "saltBytes = salt")],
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
            assert new[p].count(old) == 1, (job, old[:60], new[p].count(old))
            new[p] = new[p].replace(old, rep)
        shutil.rmtree(REPO + "/app/build/test-results", ignore_errors=True)
        subprocess.run("rm -rf /tmp/resource-loader*", shell=True)
        try:
            for p in files:
                if new[p] != files[p]:
                    open(p, "w").write(new[p])
            r = subprocess.run(
                ["./gradlew", "testDebugUnitTest", "--tests", "com.example.DecryptPlaintextBufferZeroingTest",
                 "--tests", "com.example.ZeroizableUtf8CodecWipeTest", "--no-daemon", "--no-build-cache", "--console=plain"],
                cwd=REPO, env=env, capture_output=True, text=True)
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
        clean = subprocess.run(["git","diff","--exit-code","HEAD","--quiet","--","app/src/main"], cwd=REPO).returncode == 0
        print(job, "main_matches_HEAD=%s" % clean, "gradle_rc=%d" % r.returncode, "restored=%s" % ok, "marker=%r" % mark, flush=True)

main()

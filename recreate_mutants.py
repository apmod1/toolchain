#!/usr/bin/env python3
"""Recreate, on any machine, the ten mutants (A, B, C, D, E, F, G, H, I, K) of the decrypt plaintext-buffer fix.

Needs: a git clone of the repository checked out at the fix (branch fix/decrypt-plaintext-copy-zeroing, commit
3e5157d or later, or main once merged), JDK 21, an Android SDK (platform android-36.1, build-tools 36.0.0; set
ANDROID_HOME), network access (Robolectric downloads a ~200 MB android-all jar the first time), and about 4 GB of free
RAM. Python 3.8+, standard library only.

    recreate_mutants.py list                          the mutants, what each removes, and the expected verdict
    recreate_mutants.py check --repo PATH             READ ONLY: every pattern must occur exactly once in the sources
    recreate_mutants.py run   --repo PATH A G H       run those mutants, one at a time
    recreate_mutants.py run   --repo PATH all         control first, then every mutant

For each mutant: the sources are saved, the mutation is applied (every pattern must match EXACTLY ONCE, otherwise
nothing is written), the four test classes are run uncached without a Gradle daemon, the JUnit XML is read, and the
sources are restored in a finally block and compared with git. A mutant is "killed" if at least one test fails,
"survives" if none does, and "NOT RUN" if result files are missing (a compile error or build failure is not a kill).
The control (no mutation) must pass before any mutant counts.

If a run is interrupted hard (killed by the OS, power loss) the sources can be left mutated: run
`git checkout -- app/src/main` and `git status` before doing anything else.
"""
import argparse
import glob
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ENG = "app/src/main/java/com/example/crypto/LibsodiumEngine.kt"
MOD = "app/src/main/java/com/example/crypto/CryptoModels.kt"
RESULTS = "app/build/test-results/testDebugUnitTest"

CLASSES = [
    "com.example.DecryptPlaintextBufferZeroingTest",       # engine: buffers, salt copy, throw after verify, short length
    "com.example.ZeroizableUtf8CodecWipeTest",             # codec: input wiped on every malformed shape
    "com.example.ZeroizableUtf8CodecDecoderFailureTest",   # codec: ASM-injected Error at decoder creation, char buffer wipe
    "com.example.DecryptCodecArgumentIdentityTest",        # engine: the codec receives the very array libsodium wrote into
]

INNER = "                } finally {\n                    exactPlainBytes.fill(0)\n                }\n"
OUTER = "            decryptedBytes.fill(0)\n            if (isV2) aad.fill(0)\n"
CODEC = "            utf8Bytes.fill(0)\n"
COND = (
    "                val exactPlainBytes = if (actualLen == decryptedBytes.size) {\n"
    "                    decryptedBytes\n"
    "                } else {\n"
    "                    decryptedBytes.copyOfRange(0, actualLen)\n"
    "                }\n"
)
DEC_NEW = (
    "        var charBuffer: CharBuffer? = null\n"
    "        try {\n"
    "            // Built inside the try so that an Error while creating the decoder still reaches the wipe of the input below.\n"
    "            val decoder = StandardCharsets.UTF_8.newDecoder()\n"
    "                .onMalformedInput(CodingErrorAction.REPORT)\n"
    "                .onUnmappableCharacter(CodingErrorAction.REPORT)\n"
)
DEC_OLD = (
    "        val decoder = StandardCharsets.UTF_8.newDecoder()\n"
    "            .onMalformedInput(CodingErrorAction.REPORT)\n"
    "            .onUnmappableCharacter(CodingErrorAction.REPORT)\n"
    "        var charBuffer: CharBuffer? = null\n"
    "        try {\n"
)
CHARBUF = (
    "            charBuffer?.let { buf ->\n"
    "                if (buf.hasArray()) {\n"
    "                    buf.array().fill('\\u0000')\n"
    "                }\n"
    "            }\n"
)
OUTER_WITHOUT_BUFFER_WIPE = "            if (isV2) aad.fill(0)\n"
END_BRACE = "                }\n"

# id: (description, expected verdict, [(file, old text, new text), ...])
MUTANTS = {
    "A": ("all three plaintext wipes removed (inner finally, outer decryptedBytes.fill, codec input wipe)", "killed",
          [(ENG, INNER, END_BRACE), (ENG, OUTER, OUTER_WITHOUT_BUFFER_WIPE), (MOD, CODEC, "")]),
    "B": ("outer decryptedBytes.fill(0) removed", "killed",
          [(ENG, OUTER, OUTER_WITHOUT_BUFFER_WIPE)]),
    "C": ("inner finally { exactPlainBytes.fill(0) } removed (redundant with the outer wipe and the codec)", "survives",
          [(ENG, INNER, END_BRACE)]),
    "D": ("codec input wipe (utf8Bytes.fill(0)) removed", "killed",
          [(MOD, CODEC, "")]),
    "E": ("length condition inverted (== becomes !=)", "killed",
          [(ENG, "if (actualLen == decryptedBytes.size) {", "if (actualLen != decryptedBytes.size) {")]),
    "F": ("short-length branch ignores the length (copyOfRange replaced by the whole buffer)", "killed",
          [(ENG, "                    decryptedBytes.copyOfRange(0, actualLen)\n", "                    decryptedBytes\n")]),
    "G": ("the pre-fix engine: always copyOfRange, no inner finally (the extra plaintext copy is back)", "killed",
          [(ENG, COND, "                val exactPlainBytes = decryptedBytes.copyOfRange(0, actualLen)\n"), (ENG, INNER, END_BRACE)]),
    "H": ("codec decoder construction moved back OUTSIDE the try", "killed",
          [(MOD, DEC_NEW, DEC_OLD)]),
    "I": ("codec char-buffer wipe removed", "killed",
          [(MOD, CHARBUF, "")]),
    "K": ("returned saltBytes aliased (salt instead of salt.copyOf()), so the engine's own wipe reaches the caller", "killed",
          [(ENG, "saltBytes = salt.copyOf()", "saltBytes = salt")]),
}


def read(repo, rel):
    with open(os.path.join(repo, rel), encoding="utf-8") as f:
        return f.read()


def check_patterns(repo, ids):
    """Read only. Returns a list of problems (empty = every pattern occurs exactly once)."""
    problems = []
    cache = {}
    for mid in ids:
        for rel, old, _new in MUTANTS[mid][2]:
            text = cache.setdefault(rel, read(repo, rel))
            n = text.count(old)
            if n != 1:
                problems.append(f"{mid}: pattern in {rel} occurs {n} times (expected 1): {old.strip()[:70]!r}")
    return problems


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)


def sources_match_head(repo):
    return git(repo, "diff", "--quiet", "HEAD", "--", "app/src/main").returncode == 0


def run_gradle(repo, gradle):
    shutil.rmtree(os.path.join(repo, RESULTS), ignore_errors=True)
    cmd = [os.path.join(repo, gradle) if os.sep not in gradle and gradle == "gradlew" else gradle, "testDebugUnitTest"]
    for c in CLASSES:
        cmd += ["--tests", c]
    cmd += ["--no-build-cache", "--no-daemon", "--console=plain"]
    started = time.time()
    proc = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    return proc, time.time() - started


def read_results(repo):
    """Returns (files_found, failed_test_names, total_tests)."""
    files = sorted(glob.glob(os.path.join(repo, RESULTS, "TEST-*.xml")))
    failed, total = [], 0
    for path in files:
        root = ET.parse(path).getroot()
        for case in root.iter("testcase"):
            total += 1
            if case.find("failure") is not None or case.find("error") is not None:
                failed.append(root.get("name").rsplit(".", 1)[-1] + " > " + case.get("name"))
    return files, failed, total


def run_job(repo, gradle, mid, out_dir):
    """mid is 'ctl' or a mutant id. Always restores the sources. Returns a result dict."""
    originals = {}
    if mid != "ctl":
        for rel in {r for r, _o, _n in MUTANTS[mid][2]}:
            originals[rel] = read(repo, rel)
        mutated = dict(originals)
        for rel, old, new in MUTANTS[mid][2]:
            assert mutated[rel].count(old) == 1, f"{mid}: pattern not found exactly once in {rel}"
            mutated[rel] = mutated[rel].replace(old, new)

    def restore():
        for rel, text in originals.items():
            with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                f.write(text)

    def on_signal(signum, _frame):
        restore()
        raise SystemExit(128 + signum)

    old_handlers = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        if mid != "ctl":
            for rel, text in mutated.items():
                with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                    f.write(text)
        proc, seconds = run_gradle(repo, gradle)
        files, failed, total = read_results(repo)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, f"{mid}.log"), "w", encoding="utf-8") as f:
            f.write((proc.stdout or "")[-8000:] + (proc.stderr or "")[-3000:])
        if len(files) != len(CLASSES):
            status = "NOT RUN"
        elif mid == "ctl":
            status = "control passed" if not failed and proc.returncode == 0 else "control FAILED"
        else:
            status = "killed" if failed else "survives"
        return {"id": mid, "status": status, "failed_tests": failed, "tests": total, "gradle_rc": proc.returncode,
                "seconds": round(seconds)}
    finally:
        restore()
        for s, h in old_handlers.items():
            signal.signal(s, h)


def main():
    ap = argparse.ArgumentParser(description="Recreate the decrypt plaintext-buffer mutants A-K.")
    ap.add_argument("cmd", choices=["list", "check", "run"])
    ap.add_argument("jobs", nargs="*", help="mutant ids (A B C ...) or 'all'")
    ap.add_argument("--repo", default=".", help="path of the git checkout (default: current directory)")
    ap.add_argument("--gradle", default="gradlew", help="Gradle command (default: <repo>/gradlew)")
    ap.add_argument("--out", default=None, help="where to write logs and results.json (default: <repo>/../mutant_results)")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)

    ids = list(MUTANTS) if (not args.jobs or args.jobs == ["all"]) else args.jobs
    unknown = [i for i in ids if i not in MUTANTS]
    if unknown:
        sys.exit(f"unknown mutant ids: {unknown}; known: {list(MUTANTS)}")

    if args.cmd == "list":
        for mid, (desc, expected, _p) in MUTANTS.items():
            print(f"{mid}  expected {expected:9}  {desc}")
        print("\ntest classes run for every mutant:\n  " + "\n  ".join(CLASSES))
        return

    problems = check_patterns(repo, ids)
    if args.cmd == "check":
        if problems:
            print("PATTERN PROBLEMS (is this checkout at the fix?):\n  " + "\n  ".join(problems))
            sys.exit(1)
        print(f"ok: every pattern of {', '.join(ids)} occurs exactly once in {repo}")
        return

    if problems:
        sys.exit("refusing to run; pattern problems (is this checkout at the fix?):\n  " + "\n  ".join(problems))
    if git(repo, "rev-parse", "--is-inside-work-tree").returncode != 0:
        sys.exit("not a git checkout")
    if not sources_match_head(repo):
        sys.exit("app/src/main differs from HEAD: commit or restore it first, so the restore after each mutant is exact")

    out_dir = args.out or os.path.join(os.path.dirname(repo), "mutant_results")
    results = []
    jobs = (["ctl"] + ids) if (not args.jobs or args.jobs == ["all"] or "ctl" not in args.jobs) else ids
    for mid in jobs:
        print(f"[{mid}] running ...", flush=True)
        res = run_job(repo, args.gradle, mid, out_dir)
        clean = sources_match_head(repo)
        res["sources_match_head_after"] = clean
        expected = MUTANTS[mid][1] if mid != "ctl" else "control passed"
        res["expected"] = expected
        res["as_expected"] = (res["status"] == expected)
        results.append(res)
        print(f"[{mid}] {res['status']} (expected {expected}); failed tests: {len(res['failed_tests'])}; "
              f"{res['seconds']} s; sources restored: {clean}", flush=True)
        if not clean:
            print("!! sources differ from HEAD after the restore: run `git checkout -- app/src/main` and stop.")
            break
        if mid == "ctl" and res["status"] != "control passed":
            print("!! the control failed or did not run: no mutant result would mean anything. Fix the build first.")
            break
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\n| mutant | verdict | expected | failing tests |\n| --- | --- | --- | --- |")
    for r in results:
        print(f"| {r['id']} | {r['status']} | {r['expected']} | {len(r['failed_tests'])} |")
    print(f"\nlogs and results.json in {out_dir}")
    sys.exit(0 if all(r["as_expected"] and r["sources_match_head_after"] for r in results) else 2)


if __name__ == "__main__":
    main()

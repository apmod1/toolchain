#!/usr/bin/env python3
# usage: sb14_driver.py check | diff [id...] | compile [id...] | run [id...]   (run only when told to)
import hashlib, os, re, subprocess, sys, runpy, glob, difflib
W = "/home/vboxuser/CipherKey1-sb-mut2"
BUILD = "/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build"
F = W + "/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
OUT = os.path.expanduser("~/toolchain/sb14_out"); os.makedirs(OUT, exist_ok=True)
RES = os.path.expanduser("~/toolchain/sb_next_pr/work/mutants_results_round3.md")
CLASSES = ["ReadOnlyKeyInspectionTest", "KeyInspectionGapTest", "KeyInspectionConcurrencyTest", "KeyInspectionOneUnitTest",
           "AdoptionAfterFailedCommitTest", "StatusCommitFailureViewsTest", "ProtectionStatusCommitFailureTest",
           "ProtectionMetadataOnDeleteTest", "LegacyKeyCleanupTest", "KeyGenInvalidParamsFallbackTest",
           "RateLimitLastStepGuardTest", "DiscardNeverForConfiguredVaultTest", "HardwareVaultSealerContractTest",
           "KeyProtectionTruthfulnessTest", "ExampleRobolectricTest",
           "UnadoptedWrappingKeyTest", "VaultCreationKeyPolicyTest", "ForeignThrottleAcrossWipeTest", "ClearVaultAtomicityTest",
           "RateLimitAliasCollisionTest", "InstallIdFormatTest"]
# Mutants that could deadlock or block: run last.
HANGRISK = {"X01_lock_order_inverted", "X02_delete_without_wrapping_monitor", "X03_delete_without_rate_limit_monitor",
            "P18_prepare_rate_limit_takes_wrapping_monitor", "P16_wrapping_monitor_per_instance", "G06_getter_no_wrapping_monitor",
            "G07_getter_rate_limit_monitor", "G17_keyinfo_outside_lock", "G18_everything_outside_lock_but_lookup",
            "D06_discard_no_monitor", "P13_adopt_after_lookup_gap", "P17_unseal_takes_wrapping_monitor"}
HANGRISK |= {"C01_seal_cipher_inside_wrapping_monitor", "C02_seal_rate_limit_cipher_inside_monitor",
             "C04_unseal_cipher_inside_wrapping_monitor", "C05_unseal_rate_limit_cipher_inside_monitor",
             "C03_unseal_rate_limit_lookup_inside_monitor"}
orig = open(F).read(); h0 = hashlib.sha256(orig.encode()).hexdigest()
MUT = runpy.run_path(os.path.expanduser("~/toolchain/sb14_mutants.py"))["M"]

def apply(edits):
    s = orig
    for old, new in edits:
        assert s.count(old) == 1, "anchor count %d: %r" % (s.count(old), old[:70])
        s = s.replace(old, new)
    assert s != orig
    return s

def restore():
    open(F, "w").write(orig)
    assert hashlib.sha256(open(F).read().encode()).hexdigest() == h0

def sel(args):
    return [x for x in MUT if not args or x[0] in args]

LIMIT = 1500

def run_build(tests):
    """Returns (log text, hung). tests=None runs the full suite. The 25 minute limit starts when the build log is
    (re)written, i.e. after the shared lock was obtained. On expiry only the Gradle test worker is killed."""
    import time, signal
    logf = "%s/build-%s.log" % (BUILD, os.path.basename(W))
    t_launch = time.time()
    args = " ".join("--tests com.example.%s" % c for c in tests) if tests else ""
    pr = subprocess.Popen(["bash", "-c", "~/toolchain/sb_build.sh %s %s" % (W, args)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, start_new_session=True)
    started = None; hung = False
    while pr.poll() is None:
        time.sleep(10)
        if started is None and os.path.exists(logf) and os.path.getmtime(logf) >= t_launch:
            started = time.time()
        if started is not None and time.time() - started > LIMIT and not hung:
            hung = True
            subprocess.run(["pkill", "-f", "Gradle Test Executor"])
            grace = time.time()
        if hung and time.time() - grace > 300:
            # the worker kill did not end the build: stop only this build's own process group
            os.killpg(pr.pid, signal.SIGTERM)
            grace = time.time() + 10 ** 6
    out = pr.stdout.read() if pr.stdout else ""
    return (open(logf).read() if os.path.exists(logf) else out), hung

def results_failed():
    d = "%s/results/%s" % (BUILD, os.path.basename(W))
    failed, total = [], 0
    import xml.etree.ElementTree as ET
    for f in glob.glob(d + "/*.xml"):
        for tc in ET.parse(f).getroot().iter("testcase"):
            total += 1
            if tc.find("failure") is not None or tc.find("error") is not None:
                failed.append(tc.get("classname").split(".")[-1] + " > " + tc.get("name"))
    return total, sorted(failed)

mode = sys.argv[1]; args = sys.argv[2:]
try:
    if mode == "check":
        for i, d, e in MUT: apply(e)
        print("all anchors match once:", len(MUT))
    elif mode == "diff":
        for i, d, e in sel(args):
            s = apply(e)
            print("### %s: %s" % (i, d))
            print("".join(difflib.unified_diff(orig.splitlines(1), s.splitlines(1), "a/StrongBoxKeyStoreManager.kt", "b/StrongBoxKeyStoreManager.kt", n=1)))
    elif mode == "compile":
        for i, d, e in sel(args):
            open(F, "w").write(apply(e))
            p = subprocess.run(["bash", "-c", "~/toolchain/sb_compile.sh " + W], capture_output=True, text=True)
            restore()
            print(i, "|", p.stdout.strip().replace("\n", " / ")[:300], flush=True)
    elif mode == "run":
        skip = "skipbase" in args
        ids = [x for x in args if x != "skipbase"]
        chosen = sel(ids)
        chosen = [x for x in chosen if x[0] not in HANGRISK] + [x for x in chosen if x[0] in HANGRISK]
        base_t, base_full = set(), set()
        if not skip:
            log, hung = run_build(CLASSES); t, f = results_failed(); base_t = set(f)
            line = "BASELINE targeted: %d tests, failing: %s hung=%s" % (t, f, hung); print(line, flush=True)
            open(OUT + "/run_lines.txt", "a").write(line + "\n")
            log, hung = run_build(None); t, f = results_failed(); base_full = set(f)
            line = "BASELINE full: %d tests, failing: %s hung=%s" % (t, f, hung); print(line, flush=True)
            open(OUT + "/run_lines.txt", "a").write(line + "\n")
        for i, d, e in chosen:
            open(F, "w").write(apply(e))
            log, hung = run_build(CLASSES); restore()
            bad = [k for k in ("immutable workspace", "No space left") if k in log] + (["compile error"] if re.search(r"^e: ", log, re.M) else [])
            t, f = results_failed(); new = [x for x in f if x not in base_t]
            if hung: verdict = "HANG"
            elif bad: verdict = "INVALID " + ",".join(bad)
            elif new: verdict = "KILLED"
            else:
                # one full-suite run before a mutant may be called a survivor
                open(F, "w").write(apply(e))
                log2, hung2 = run_build(None); restore()
                bad2 = [k for k in ("immutable workspace", "No space left") if k in log2] + (["compile error"] if re.search(r"^e: ", log2, re.M) else [])
                t2, f2 = results_failed(); new2 = [x for x in f2 if x not in base_full]
                verdict = ("HANG(full)" if hung2 else "INVALID(full) " + ",".join(bad2) if bad2 else
                           "KILLED(full only)" if new2 else "SURVIVED(full suite %d tests)" % t2)
                new = new2
            line = "%s | %s | targeted=%d | %s | %s" % (i, d, t, verdict, new)
            print(line, flush=True)
            open(OUT + "/run_lines.txt", "a").write(line + "\n")
finally:
    restore()
    print(subprocess.run(["git", "-C", W, "status", "--short"], capture_output=True, text=True).stdout or "git status clean")

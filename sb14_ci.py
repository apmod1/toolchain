#!/usr/bin/env python3
"""Round-3 mutation run for StrongBoxKeyStoreManager.kt on a disposable CI checkout (stdlib only).

usage:
  sb14_ci.py list
  sb14_ci.py plan <n>                       per-shard mutant counts
  sb14_ci.py baseline                       targeted classes, then the full suite; non-zero exit on any failure
  sb14_ci.py shard <i> <n> [--dry]          run shard i (0-based) of n; --dry prints the plan and builds nothing
  sb14_ci.py summarize [results-dir]        read shard-*.jsonl, write summary.md and summary.json

Environment: CK_ROOT = the checkout (default: current directory); CK_RESULTS = results directory
(default: <CK_ROOT>/mutant-results). The mutants come from sb14_mutants.py next to this file, unchanged.
Builds use ./gradlew directly; nothing is written outside the checkout and the results directory.
"""
import glob, hashlib, json, os, re, runpy, signal, subprocess, sys, time
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("CK_ROOT", os.getcwd()))
RESULTS = os.path.abspath(os.environ.get("CK_RESULTS", os.path.join(ROOT, "mutant-results")))
F = os.path.join(ROOT, "app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt")
XMLDIR = os.path.join(ROOT, "app/build/test-results")
LIMIT = int(os.environ.get("CK_BUILD_TIMEOUT", "1500"))  # seconds per build (25 minutes)

CLASSES = ["ReadOnlyKeyInspectionTest", "KeyInspectionGapTest", "KeyInspectionConcurrencyTest", "KeyInspectionOneUnitTest",
           "AdoptionAfterFailedCommitTest", "StatusCommitFailureViewsTest", "ProtectionStatusCommitFailureTest",
           "ProtectionMetadataOnDeleteTest", "LegacyKeyCleanupTest", "KeyGenInvalidParamsFallbackTest",
           "RateLimitLastStepGuardTest", "DiscardNeverForConfiguredVaultTest", "HardwareVaultSealerContractTest",
           "KeyProtectionTruthfulnessTest", "ExampleRobolectricTest",
           "UnadoptedWrappingKeyTest", "VaultCreationKeyPolicyTest", "ForeignThrottleAcrossWipeTest", "ClearVaultAtomicityTest",
           "RateLimitAliasCollisionTest", "InstallIdFormatTest"]

HANGRISK = {"X01_lock_order_inverted", "X02_delete_without_wrapping_monitor", "X03_delete_without_rate_limit_monitor",
            "P13_adopt_after_lookup_gap", "P16_wrapping_monitor_per_instance", "P17_unseal_takes_wrapping_monitor",
            "P18_prepare_rate_limit_takes_wrapping_monitor", "G06_getter_no_wrapping_monitor", "G07_getter_rate_limit_monitor",
            "G17_keyinfo_outside_lock", "G18_everything_outside_lock_but_lookup", "D06_discard_no_monitor",
            "C01_seal_cipher_inside_wrapping_monitor", "C02_seal_rate_limit_cipher_inside_monitor",
            "C03_unseal_rate_limit_lookup_inside_monitor", "C04_unseal_cipher_inside_wrapping_monitor",
            "C05_unseal_rate_limit_cipher_inside_monitor"}

# Timing guard: a kill whose failing tests all belong to these is rerun once.
TIMING_TARGETED = {"KeyInspectionConcurrencyTest", "KeyInspectionOneUnitTest"}
TIMING_GAP_PREFIX = ("KeyInspectionGapTest", "rate-limit operation completes while deleteKeysExcept waits")
TIMING_FULL_EXTRA = {"SessionMaterialLeaseRaceTest", "ClearAuthorizationRaceTest", "InFlightInvalidationTest",
                     "ResultPublicationWindowTest", "TemporaryLeaseScrubTest"}

# Survivors of the full suite that are expected to be equivalent, with the argument (the run only confirms it).
EQUIV_NOTES = {
    "P06_pending_kept_for_new_key": "family A",
    "D04_discard_pending_kept": "family A",
    "X04_pending_kept_on_delete": "family A",
    "F02_generation_failure_sets_pending": "family A",
    "V01_delete_failure_swallowed": "deleteAliasVerified still throws on the presence check when the alias stays",
}
FAMILY_A = ("After the key is gone, the next generated key is written with the unadopted marker in the same commit as its "
            "status, so its first seal commits whatever the pending flag says: a stale flag has no observable effect.")

MUT = runpy.run_path(os.path.join(HERE, "sb14_mutants.py"))["M"]
IDS = [m[0] for m in MUT]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read_orig():
    return open(F).read()


def apply_edits(orig, edits):
    s = orig
    for old, new in edits:
        assert s.count(old) == 1, "anchor count %d: %r" % (s.count(old), old[:70])
        s = s.replace(old, new)
    assert s != orig
    return s


def shard_plan(n):
    """Deterministic: normal mutants round-robin by list position, hang-risk mutants round-robin separately;
    inside a shard the hang-risk ones run last."""
    normal = [i for i in IDS if i not in HANGRISK]
    risky = [i for i in IDS if i in HANGRISK]
    shards = [[] for _ in range(n)]
    for k, i in enumerate(normal):
        shards[k % n].append(i)
    for k, i in enumerate(risky):
        shards[k % n].append(i)
    return shards


# ---------------------------------------------------------------- building
def kill_gradle_processes():
    # bracketed patterns: the pkill command line itself never matches
    for pat in ("[G]radle Test Executor", "[G]radleDaemon", "[G]radleWorkerMain"):
        subprocess.run(["pkill", "-f", pat], check=False)


def gradle(tests, logname):
    """Runs the unit tests (tests=None: the full suite). Returns dict(exit, hung, log, seconds)."""
    subprocess.run(["rm", "-rf", XMLDIR], check=False)
    cmd = ["./gradlew", "cleanTestDebugUnitTest", "testDebugUnitTest", "--no-build-cache", "--no-daemon", "--console=plain"]
    for c in (tests or []):
        cmd += ["--tests", "com.example." + c]
    os.makedirs(os.path.join(RESULTS, "logs"), exist_ok=True)
    logpath = os.path.join(RESULTS, "logs", logname + ".log")
    t0 = time.time()
    with open(logpath, "w") as lf:
        pr = subprocess.Popen(cmd, cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
        hung = False
        try:
            rc = pr.wait(timeout=LIMIT)
        except subprocess.TimeoutExpired:
            hung = True
            kill_gradle_processes()
            try:
                rc = pr.wait(timeout=120)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(pr.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                rc = pr.wait()
            kill_gradle_processes()
    log = open(logpath, errors="replace").read()
    return {"exit": rc, "hung": hung, "log": log, "seconds": int(time.time() - t0), "logpath": logpath}


def read_results():
    total, failed = 0, []
    files = glob.glob(os.path.join(XMLDIR, "**", "*.xml"), recursive=True)
    for f in files:
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        for tc in root.iter("testcase"):
            total += 1
            if tc.find("failure") is not None or tc.find("error") is not None:
                failed.append("%s > %s" % (tc.get("classname", "?").split(".")[-1], tc.get("name")))
    return len(files), total, sorted(failed)


def build_outcome(tests, logname):
    """status: HANG, INVALID_COMPILE, FAILED (some test failed) or PASSED."""
    g = gradle(tests, logname)
    nfiles, total, failed = read_results()
    log = g["log"]
    compile_error = bool(re.search(r"^e: ", log, re.M)) or "Compilation error" in log or "Execution failed for task ':app:compile" in log
    executed = nfiles > 0 and total > 0 and "Task :app:testDebugUnitTest" in log
    if g["hung"]:
        status = "HANG"
    elif compile_error or not executed:
        status = "INVALID_COMPILE"
    elif failed:
        status = "FAILED"
    else:
        status = "PASSED"
    return {"status": status, "failing": failed, "tests_run": total, "exit": g["exit"], "task_executed": executed,
            "compile_error": compile_error, "seconds": g["seconds"], "log": os.path.relpath(g["logpath"], RESULTS)}


def is_timing_only(failing, full):
    if not failing:
        return False
    for name in failing:
        cls, test = name.split(" > ", 1)
        ok = cls in TIMING_TARGETED or (cls == TIMING_GAP_PREFIX[0] and test.startswith(TIMING_GAP_PREFIX[1]))
        if full and cls in TIMING_FULL_EXTRA:
            ok = True
        if not ok:
            return False
    return True


# ---------------------------------------------------------------- modes
def run_mutant(mid, orig, h0):
    edits = dict((m[0], m[2]) for m in MUT)[mid]
    rec = {"id": mid, "full": None, "timing_checked": False}
    t0 = time.time()
    try:
        open(F, "w").write(apply_edits(orig, edits))
        a = build_outcome(CLASSES, "%s-targeted" % mid)
        rec.update({"status": {"FAILED": "TARGETED_KILLED", "PASSED": "TARGETED_SURVIVED"}.get(a["status"], a["status"]),
                    "failing": a["failing"], "exit": a["exit"], "task_executed": a["task_executed"],
                    "tests_run": a["tests_run"], "log": a["log"]})
        if a["status"] == "FAILED" and is_timing_only(a["failing"], False):
            b = build_outcome(CLASSES, "%s-targeted-rerun" % mid)
            rec["timing_checked"] = True
            rec["rerun"] = {"status": b["status"], "failing": b["failing"]}
            rec["timing_confirmed"] = b["status"] == "FAILED"
        if a["status"] == "PASSED":
            c = build_outcome(None, "%s-full" % mid)
            full = {"status": {"FAILED": "FULL_KILLED", "PASSED": "FULL_SURVIVED"}.get(c["status"], c["status"]),
                    "failing": c["failing"], "exit": c["exit"], "task_executed": c["task_executed"], "tests_run": c["tests_run"],
                    "log": c["log"]}
            if c["status"] == "FAILED" and is_timing_only(c["failing"], True):
                d = build_outcome(None, "%s-full-rerun" % mid)
                full["timing_checked"] = True
                full["rerun"] = {"status": d["status"], "failing": d["failing"]}
                full["timing_confirmed"] = d["status"] == "FAILED"
            rec["full"] = full
    finally:
        open(F, "w").write(orig)
        assert sha(read_orig()) == h0, "file not restored after " + mid
    rec["seconds"] = int(time.time() - t0)
    return rec


def mode_shard(i, n, dry):
    plan = shard_plan(n)
    ids = plan[i]
    print("shard %d of %d: %d mutants (hang-risk last): %s" % (i, n, len(ids), " ".join(ids)), flush=True)
    if dry:
        orig = read_orig()
        for mid in ids:
            apply_edits(orig, dict((m[0], m[2]) for m in MUT)[mid])
        print("dry run: all anchors apply; nothing built")
        return 0
    os.makedirs(RESULTS, exist_ok=True)
    orig = read_orig(); h0 = sha(orig)
    out = os.path.join(RESULTS, "shard-%d.jsonl" % i)
    for mid in ids:
        rec = run_mutant(mid, orig, h0)
        with open(out, "a") as fh:
            fh.write(json.dumps(rec) + "\n"); fh.flush(); os.fsync(fh.fileno())
        print("%s %s %s" % (mid, rec["status"], (rec["full"] or {}).get("status", "")), flush=True)
    st = subprocess.run(["git", "status", "--short"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    print("git status after shard:", st or "clean")
    return 0 if sha(read_orig()) == h0 else 1


def mode_baseline():
    os.makedirs(RESULTS, exist_ok=True)
    res = {}
    bad = False
    for name, tests in (("targeted", CLASSES), ("full", None)):
        r = build_outcome(tests, "baseline-" + name)
        res[name] = r
        print("baseline %s: %s, %d tests, failing: %s" % (name, r["status"], r["tests_run"], r["failing"]), flush=True)
        if r["status"] != "PASSED" or r["exit"] != 0:
            bad = True
    json.dump(res, open(os.path.join(RESULTS, "baseline.json"), "w"), indent=1)
    return 1 if bad else 0


def classify(rec):
    """Final class of one record: killed / survived / equivalent_candidate / hang / invalid / timing_suspect."""
    st = rec["status"]
    if st == "HANG":
        return "hang"
    if st == "INVALID_COMPILE":
        return "invalid"
    if st == "TARGETED_KILLED":
        if rec.get("timing_checked") and not rec.get("timing_confirmed"):
            return "timing_suspect"
        return "killed"
    full = rec.get("full") or {}
    fs = full.get("status")
    if fs == "HANG":
        return "hang"
    if fs == "INVALID_COMPILE":
        return "invalid"
    if fs == "FULL_KILLED":
        if full.get("timing_checked") and not full.get("timing_confirmed"):
            return "timing_suspect"
        return "killed"
    if fs == "FULL_SURVIVED":
        return "equivalent_candidate" if rec["id"] in EQUIV_NOTES else "survived"
    return "invalid"


def mode_summarize(d):
    recs = {}
    for f in sorted(glob.glob(os.path.join(d, "**", "shard-*.jsonl"), recursive=True)):
        for line in open(f):
            line = line.strip()
            if line:
                r = json.loads(line); recs[r["id"]] = r
    groups = {k: [] for k in ("killed", "survived", "equivalent_candidate", "hang", "invalid", "timing_suspect", "missing")}
    rows = []
    for mid, desc, _ in MUT:
        r = recs.get(mid)
        if r is None:
            groups["missing"].append(mid); rows.append((mid, desc, "MISSING", "", "")); continue
        c = classify(r)
        groups[c].append(mid)
        fail = r["failing"] if r["status"] == "TARGETED_KILLED" else (r.get("full") or {}).get("failing", [])
        detail = "; ".join(fail[:3]) + (" (+%d)" % (len(fail) - 3) if len(fail) > 3 else "")
        if c == "equivalent_candidate":
            detail = EQUIV_NOTES[mid] if EQUIV_NOTES[mid] != "family A" else FAMILY_A
        rows.append((mid, desc, c, r["status"] + ((" / " + r["full"]["status"]) if r.get("full") else ""), detail))
    json.dump({"counts": {k: len(v) for k, v in groups.items()}, "groups": groups, "records": recs},
              open(os.path.join(d, "summary.json"), "w"), indent=1)
    with open(os.path.join(d, "summary.md"), "w") as md:
        md.write("# Round 3 mutation results\n\n")
        md.write("| class | count |\n|---|---|\n")
        for k, v in groups.items():
            md.write("| %s | %d |\n" % (k, len(v)))
        md.write("\n| id | change | result | raw status | failing tests or argument |\n|---|---|---|---|---|\n")
        for mid, desc, c, raw, detail in rows:
            md.write("| %s | %s | %s | %s | %s |\n" % (mid, desc.replace("|", "/"), c, raw, detail.replace("|", "/")))
    print({k: len(v) for k, v in groups.items()})
    return 0


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return 2
    if a[0] == "list":
        print("\n".join(IDS)); return 0
    if a[0] == "plan":
        n = int(a[1]); p = shard_plan(n)
        for k, ids in enumerate(p):
            print("shard %d: %d mutants, %d hang-risk" % (k, len(ids), sum(1 for x in ids if x in HANGRISK)))
        return 0
    if a[0] == "baseline":
        return mode_baseline()
    if a[0] == "shard":
        i, n = int(a[1]), int(a[2])
        assert 0 <= i < n
        return mode_shard(i, n, "--dry" in a)
    if a[0] == "summarize":
        return mode_summarize(a[1] if len(a) > 1 else RESULTS)
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# usage: sb15_driver.py check | diff [id...] | compile [id...] | run [id...]   (run only when told to)
import hashlib, os, subprocess, sys, runpy, glob, difflib, time
W = "/home/vboxuser/CipherKey1-sb-mut4"
BUILD = "/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build"
D = W + "/app/src/main/java/com/example/crypto/"
FILES = {"S": D + "StrongBoxKeyStoreManager.kt", "R": D + "SecureVaultRepository.kt"}
RES = os.environ.get("RES_FILE") or os.path.expanduser("~/toolchain/sb_next_pr/work/mutants_results_repo_absence.md")
CLASSES = ["VaultStatusFlowKeyAbsenceTest", "ReadOnlyKeyInspectionTest", "ClearVaultAtomicityTest"]
ORIG = {k: open(p).read() for k, p in FILES.items()}
H0 = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in ORIG.items()}
MUT = runpy.run_path(os.path.expanduser("~/toolchain/sb15_mutants.py"))["M"]

def apply(edits):
    out = dict(ORIG)
    for f, old, new in edits:
        assert out[f].count(old) == 1, "anchor count %d: %r" % (out[f].count(old), old[:70])
        out[f] = out[f].replace(old, new)
    assert any(out[k] != ORIG[k] for k in out)
    return out

def restore():
    for k, p in FILES.items():
        open(p, "w").write(ORIG[k])
        assert hashlib.sha256(open(p).read().encode()).hexdigest() == H0[k], "restore failed " + k

def sel(a): return [x for x in MUT if not a or x[0] in a]

def udiff(m):
    new = apply(m[2]); r = []
    for k in FILES:
        if new[k] != ORIG[k]:
            r += list(difflib.unified_diff(ORIG[k].splitlines(True), new[k].splitlines(True), "a/" + os.path.basename(FILES[k]), "b/" + os.path.basename(FILES[k]), n=2))
    return "".join(r)

def results_failed():
    import xml.etree.ElementTree as ET
    failed, total = [], 0
    for f in glob.glob("%s/results/%s/*.xml" % (BUILD, os.path.basename(W))):
        for tc in ET.parse(f).getroot().iter("testcase"):
            total += 1
            if tc.find("failure") is not None or tc.find("error") is not None:
                failed.append(tc.get("classname").split(".")[-1] + " > " + tc.get("name"))
    return total, sorted(failed)

def run_tests(full=False):
    args = "" if full else " ".join("--tests com.example.%s" % c for c in CLASSES)
    for f in glob.glob("%s/results/%s/*.xml" % (BUILD, os.path.basename(W))): os.remove(f)
    p = subprocess.run(["bash", "-c", "~/toolchain/sb_build.sh %s %s" % (W, args)], capture_output=True, text=True)
    log = "%s/build-%s.log" % (BUILD, os.path.basename(W))
    t = open(log).read() if os.path.exists(log) else p.stdout
    invalid = [s for s in ("immutable workspace modified", "No space left", "error: ", "\ne: ") if s in t]
    return t, invalid

mode = sys.argv[1]; args = sys.argv[2:]
if mode == "check":
    ids = [m[0] for m in MUT]; assert len(ids) == len(set(ids))
    for m in MUT: apply(m[2])
    print(len(MUT), "mutants, all anchors match exactly once")
elif mode == "diff":
    for m in sel(args): print("### %s: %s\n%s" % (m[0], m[1], udiff(m)))
elif mode == "compile":
    for m in sel(args):
        try:
            new = apply(m[2])
            for k, p in FILES.items(): open(p, "w").write(new[k])
            r = subprocess.run([os.path.expanduser("~/toolchain/sb_compile.sh"), W], capture_output=True, text=True)
            print(m[0], r.stdout.strip().replace("\n", " | ")[:300], flush=True)
        finally:
            restore()
    print(subprocess.run(["git", "-C", W, "status", "--short"], capture_output=True, text=True).stdout)
elif mode == "run":
    out = ["# Repository key-absence mutants: results\n"]
    def write(): open(RES, "w").write("\n".join(out) + "\n")
    t, inv = run_tests(); tot, base_failed = results_failed()
    out.append("Baseline (three classes): %d tests, failed: %s, invalid markers: %s\n" % (tot, base_failed, inv)); write()
    full_base = None
    if os.environ.get("FULLBASE"):
        t, inv = run_tests(True); ftot, full_base = results_failed()
        out.append("Baseline (full suite): %d tests, failed: %s, invalid markers: %s\n" % (ftot, full_base, inv)); write()
    def attempt(m, full):
        try:
            new = apply(m[2])
            for k, p in FILES.items(): open(p, "w").write(new[k])
            t, inv = run_tests(full); tot, failed = results_failed()
        finally:
            restore()
        return tot, failed, inv
    for m in sel(args):
        tot, failed, inv = attempt(m, False)
        killers = [f for f in failed if f not in base_failed]
        if inv:
            out.append("- %s: INVALID (%s), rerun needed" % (m[0], inv)); write(); continue
        if any(f.startswith("VaultStatusFlowKeyAbsenceTest") for f in killers): g = "1 killed by the new class"
        elif killers: g = "2 killed only by the other two classes"
        else:
            if full_base is None:
                t, inv = run_tests(True); ftot, full_base = results_failed()
                out.append("Baseline (full suite): %d tests, failed: %s, invalid markers: %s\n" % (ftot, full_base, inv))
            tot, failed, inv = attempt(m, True)
            killers = [f for f in failed if f not in full_base]
            if inv: out.append("- %s: INVALID on full run (%s), rerun needed" % (m[0], inv)); write(); continue
            g = "3 killed only by the full suite" if killers else "4 survived the full suite"
        out.append("- %s: group %s (%d tests) %s\n  - %s" % (m[0], g, tot, m[1], "; ".join(killers)[:900])); write()
    out.append("\n" + subprocess.run(["git", "-C", W, "status", "--short"], capture_output=True, text=True).stdout); write()

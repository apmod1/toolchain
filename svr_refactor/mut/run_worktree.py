#!/usr/bin/env python3
"""Serial mutation runner for manifest.json. ONE process, ONE mutant at a time, git is the restore check.

Usage:
  run_manifest.py controls            run the unmutated tree once per distinct class set
  run_manifest.py mutants [MID ...]   run every mutant (or only the given MIDs); resumable (skips finished runs)
  run_manifest.py full MID ...        re-run the given mutants against the FULL suite (phase "full")

Rules enforced on every run: app/src is byte-clean against HEAD before and after, no MUTATION residue, /tmp has room,
a test task that was cached or up to date is INVALID, a compile error is never a kill, environment signatures
(libsodium load errors, no space left) make a failure ENV_SUSPECT instead of a kill. Any restore problem stops the queue.
"""
import glob, json, os, re, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET

HOME = os.path.expanduser("~")
OUT = f"{HOME}/toolchain/svr_refactor/mut"
REPO = f"{HOME}/CipherKey1-tests"
RES = os.environ["RES_DIR"]
os.makedirs(f"{RES}/logs", exist_ok=True)
JSONL = f"{RES}/runs.jsonl"
ABORT = f"{RES}/ABORT.txt"
XMLS = f"{REPO}/app/build/test-results/testDebugUnitTest"
manifest = json.load(open(f"{OUT}/manifest.json"))
ENV_SIG = re.compile(r"UnsatisfiedLinkError|No space left|resource-loader|Could not initialize class .*Sodium|libsodium.*(load|not found)", re.I)


def sh(cmd, **kw):
    return subprocess.run(cmd, shell=True, executable="/bin/bash", capture_output=True, text=True, **kw)


def abort(msg):
    open(ABORT, "a").write(msg + "\n")
    print("ABORT:", msg, flush=True)
    sys.exit(2)


def clean_check(where):
    if sh(f"cd {REPO} && git diff --quiet -- app/src").returncode != 0:
        # try to restore once, then re-check; anything left over stops the queue
        sh(f"cd {REPO} && git checkout -- app/src/main")
        if sh(f"cd {REPO} && git diff --quiet -- app/src").returncode != 0:
            abort(f"app/src is not clean {where}")
    if sh(f"cd {REPO} && git status --porcelain -- app/src").stdout.strip():
        abort(f"git status of app/src not empty {where}: " + sh(f"cd {REPO} && git status --porcelain -- app/src").stdout[:300])
    if sh(f"grep -rn MUTATION {REPO}/app/src").stdout.strip():
        abort(f"MUTATION residue {where}")


def preflight_tree():
    # the mutants were generated from this HEAD; docs-only commits since then are fine, production changes are not
    cur = sh(f"cd {REPO} && git rev-parse HEAD:app/src/main").stdout.strip()
    gen = sh(f"cd {REPO} && git rev-parse {manifest['head']}:app/src/main").stdout.strip()
    if cur != gen:
        abort(f"HEAD:app/src/main ({cur[:8]}) differs from the tree the manifest was generated from ({gen[:8]})")


def free_tmp_mb():
    st = os.statvfs("/tmp")
    return st.f_bavail * st.f_frsize // (1024 * 1024)


def gradle(classes, tag):
    sh("rm -rf /tmp/resource-loader*")
    if free_tmp_mb() < 600:
        abort(f"/tmp has only {free_tmp_mb()} MB free")
    shutil.rmtree(XMLS, ignore_errors=True)
    flt = "" if classes == ["ALL"] else " ".join(f"--tests 'com.example.{c}'" for c in classes)
    log = f"{RES}/logs/{tag}.log"
    cmd = f". {HOME}/toolchain/env.sh >/dev/null 2>&1; cd {REPO}; ./gradlew cleanTestDebugUnitTest testDebugUnitTest {flt} --no-build-cache --no-daemon --console=plain > {log} 2>&1; echo EXIT=$? >> {log}"
    t0 = time.time()
    try:
        subprocess.run(["bash", "-c", cmd], timeout=30 * 60)
        timed_out = False
    except subprocess.TimeoutExpired:
        timed_out = True
        sh("pkill -f 'GradleWrapperMain|GradleDaemon' ")
    secs = int(time.time() - t0)
    txt = open(log, errors="replace").read() if os.path.exists(log) else ""
    tests = fails = errs = 0
    failing, env_hit = [], bool(ENV_SIG.search(txt))
    for f in glob.glob(f"{XMLS}/*.xml"):
        root = ET.parse(f).getroot()
        tests += int(root.attrib["tests"]); fails += int(root.attrib["failures"]); errs += int(root.attrib["errors"])
        for tc in root.iter("testcase"):
            for x in list(tc.findall("failure")) + list(tc.findall("error")):
                msg = (x.attrib.get("message") or "")[:160].replace("\n", " ")
                failing.append(f"{root.attrib['name'].split('.')[-1]}::{tc.attrib['name'][:90]} :: {msg}")
                if ENV_SIG.search(msg):
                    env_hit = True
    cached = bool(re.search(r"testDebugUnitTest (FROM-CACHE|UP-TO-DATE)", txt))
    compile_err = bool(re.search(r"^e: ", txt, re.M)) and tests == 0
    # keep the log small: head of compile errors and tail
    keep = [l for l in txt.splitlines() if l.startswith("e: ")][:20] + txt.splitlines()[-25:]
    open(log, "w").write("\n".join(keep) + "\n")
    return dict(secs=secs, tests=tests, failures=fails, errors=errs, failing=failing[:15], n_failing=len(failing),
                env_suspect=env_hit, cached=cached, compile_error=compile_err, timed_out=timed_out)


def verdict(r):
    if r["timed_out"]:
        return "TIMEOUT"
    if r["cached"]:
        return "INVALID_CACHED"
    if r["compile_error"]:
        return "COMPILE_ERROR"
    if r["tests"] == 0:
        return "NO_RESULTS"
    if r["n_failing"] > 0:
        return "ENV_SUSPECT" if r["env_suspect"] else "KILLED"
    return "SURVIVED"


def done_set():
    s = set()
    if os.path.exists(JSONL):
        for line in open(JSONL):
            d = json.loads(line)
            s.add((d["phase"], d["mid"], d["rep"]))
    return s


def record(d):
    open(JSONL, "a").write(json.dumps(d) + "\n")
    print(f"{d['phase']} {d['mid']} {d['id']} #{d['rep']}: {d['verdict']} tests={d['tests']} failing={d['n_failing']} {d['secs']}s", flush=True)


def run_one(m, rep, phase, classes):
    clean_check("before " + m["mid"])
    for rel, src in m["files"].items():
        shutil.copy(f"{OUT}/{src}", f"{REPO}/{rel}")
    try:
        r = gradle(classes, f"{phase}-{m['mid']}-{rep}")
    finally:
        sh(f"cd {REPO} && git checkout -- app/src/main")
    clean_check("after " + m["mid"])
    d = dict(phase=phase, mid=m["mid"], id=m["id"], rep=rep, classes=classes, **r)
    d["verdict"] = verdict(r)
    record(d)
    return d


def main():
    if os.path.exists(ABORT):
        print("ABORT file exists, remove it after investigating:", open(ABORT).read()); sys.exit(2)
    mode = sys.argv[1]
    preflight_tree()
    done = done_set()
    if mode == "controls":
        sets = {}
        for m in manifest["mutants"]:
            sets.setdefault(tuple(m["classes"]), []).append(m["mid"])
        for i, cs in enumerate(sorted(sets, key=lambda c: (len(c), c)), 1):
            key = f"ctl{i:02d}"
            if ("control", key, 1) in done:
                continue
            clean_check("before " + key)
            r = gradle(list(cs), f"control-{key}")
            clean_check("after " + key)
            d = dict(phase="control", mid=key, id="unmutated:" + "+".join(cs), rep=1, classes=list(cs), **r)
            d["verdict"] = "CONTROL_GREEN" if (r["tests"] > 0 and r["n_failing"] == 0 and not r["cached"]) else "CONTROL_PROBLEM_" + verdict(r)
            record(d)
        return
    sel = sys.argv[2:]
    if mode == "mutants":
        for m in manifest["mutants"]:
            if sel and m["mid"] not in sel:
                continue
            for rep in range(1, m["repeats"] + 1):
                if ("mut", m["mid"], rep) in done:
                    continue
                run_one(m, rep, "mut", os.environ.get("CLASSES", "ALL").split(","))
    elif mode == "full":
        byid = {m["mid"]: m for m in manifest["mutants"]}
        for mid in sel:
            if ("full", mid, 1) in done:
                continue
            run_one(byid[mid], 1, "full", ["ALL"])
    print("QUEUE FINISHED", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Round-4 mutation run (helper, sealer and repository mutants) on a disposable CI checkout (stdlib only).

usage:
  sb17_ci.py list
  sb17_ci.py plan <n>                       per-shard mutant counts and estimated cost
  sb17_ci.py baseline                       targeted classes of all parts, then the full suite; non-zero exit on any failure
  sb17_ci.py shard <i> <n> [--dry]          run shard i (0-based) of n; --dry checks the anchors and builds nothing
  sb17_ci.py check                          every anchor matches exactly once and changes its file, for every mutant
  sb17_ci.py summarize [results-dir] [--out dir]   read shard-*.jsonl, write summary.md and summary.json (into --out, default results-dir)

CK_PARTS selects the parts (A, B, C; for example A or A,C; default all) for every mode.
Environment: CK_ROOT = the checkout (default: current directory); CK_RESULTS = results directory
(default: <CK_ROOT>/mutant-results); CK_BUILD_TIMEOUT = seconds per build (default 1500; the targeted run of the hang group uses at most 900, its full re-run the normal limit).
The mutants come from sb17_mutants_norm.py next to this file. Builds use ./gradlew directly.
"""
import sys
sys.dont_write_bytecode = True   # first statement before any import of the mutant modules: the driver must never dirty its tree
import glob, hashlib, json, os, signal, subprocess, time
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sb17_mutants_norm as NORM  # noqa: E402

ROOT = os.path.abspath(os.environ.get("CK_ROOT", os.getcwd()))
RESULTS = os.path.abspath(os.environ.get("CK_RESULTS", os.path.join(ROOT, "mutant-results")))
XMLDIR = os.path.join(ROOT, "app/build/test-results")
LIMIT = int(os.environ.get("CK_BUILD_TIMEOUT", "1500"))
HANG_LIMIT = min(LIMIT, 900)

PATHS = dict((k, os.path.join(ROOT, v)) for k, v in NORM.FILES.items())

# Tests added in this round. A kill that includes one of them is group 1.
NEW_CLASSES = ["TearDownKeyStateTest", "TearDownKeyStateGuaranteesTest", "PendingAdoptionLeakProbeTest", "GapTestOneThenProbeSuite",
               "PendingAdoptionFlagSurvivesProviderResetTest"]

CLASSES_A = ["KeyFailureReportingTest", "KeyInspectionConcurrencyTest", "KeyInspectionGapTest", "KeyInspectionOneUnitTest",
             "KeyLockScopeTest", "KeyOutputGapTest", "KeyProtectionTruthfulnessTest",
             "PendingAdoptionFlagSurvivesProviderResetTest", "ProtectionStatusCommitFailureTest", "RateLimitLastStepGuardTest",
             "ReadOnlyKeyInspectionTest", "StatusCommitFailureViewsTest", "VaultStatusFlowKeyAbsenceTest",
             "TearDownKeyStateTest", "TearDownKeyStateGuaranteesTest", "PendingAdoptionLeakProbeTest", "GapTestOneThenProbeSuite"]
CLASSES_C = ["VaultStatusFlowKeyAbsenceTest", "ReadOnlyKeyInspectionTest", "ClearVaultAtomicityTest"]
TARGETED = {"A": CLASSES_A, "B": None, "C": CLASSES_C}   # None: part B runs the full suite directly
# CK_PARTS selects the parts to run, for example "A" or "A,C" (default: all parts).
PARTS = "".join(p for p in "ABC" if p in [x.strip().upper() for x in os.environ.get("CK_PARTS", "A,B,C").split(",")])
assert PARTS, "CK_PARTS selects no part"
BASELINE_CLASSES = sorted(set(CLASSES_A if "A" in PARTS else []) | set(CLASSES_C if "C" in PARTS else []))

HANG_ORDER = ["m15", "m17", "m18", "m27"]   # run last, in this order, with the lower build timeout
FLAKY = {"m08", "m09", "m10"}                # run twice; a kill seen in only one run is reported as flaky

# Cost model for balancing shards (minutes, rough guesses; only the relative sizes matter).
EST_TARGETED, EST_FULL, SURVIVE_SHARE, EST_HANG = 6.0, 15.0, 0.5, 10.0

MUT_ALL = NORM.ALL
MUT = [m for m in MUT_ALL if m[1] in PARTS]
BY_ID = dict((m[0], m) for m in MUT)
IDS = [m[0] for m in MUT]


class AnchorError(Exception):
    """A mutant does not apply to the checkout (anchor count not 1, or no change)."""


INFRA_PATTERNS = ["Could not download", "Could not resolve", "HTTP 429", "OutOfMemoryError", "UnknownHostException",
                  "Connection reset"]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read(path):
    with open(path) as fh:
        return fh.read()


def write(path, text):
    with open(path, "w") as fh:
        fh.write(text)


def apply_edits(origs, edits):
    """origs: {file_key: text}. Returns {file_key: new text} for the touched files. Each anchor must match exactly once
    in the text as edited so far, and every touched file must end up different from its original."""
    cur = dict(origs)
    touched = []
    for key, old, new in edits:
        n = cur[key].count(old)
        if n != 1:
            raise AnchorError("anchor count %d in %s: %r" % (n, key, old[:70]))
        cur[key] = cur[key].replace(old, new)
        if key not in touched:
            touched.append(key)
    for key in touched:
        if cur[key] == origs[key]:
            raise AnchorError("mutant does not change " + key)
    return dict((k, cur[k]) for k in touched)


def load_origs(keys=("H", "S", "R")):
    return dict((k, read(PATHS[k])) for k in keys)


# ---------------------------------------------------------------- plan
def cost(mid):
    part = BY_ID[mid][1]
    if mid in HANG_ORDER:
        return EST_HANG
    if part == "B":
        return EST_FULL
    c = EST_TARGETED + SURVIVE_SHARE * EST_FULL
    return 2 * c if mid in FLAKY else c


def shard_plan(n):
    """Longest-cost-first onto the least loaded shard (ties: lowest shard). Inside a shard the normal mutants keep list
    order and the hang group runs last in HANG_ORDER."""
    order = sorted(range(len(IDS)), key=lambda k: (-cost(IDS[k]), k))
    load = [0.0] * n
    shards = [[] for _ in range(n)]
    for k in order:
        s = min(range(n), key=lambda x: (load[x], x))
        shards[s].append(IDS[k])
        load[s] += cost(IDS[k])
    out = []
    for ids in shards:
        normal = sorted((i for i in ids if i not in HANG_ORDER), key=IDS.index)
        hang = [i for i in HANG_ORDER if i in ids]
        out.append(normal + hang)
    return out


# ---------------------------------------------------------------- building
def kill_gradle_processes():
    for pat in ("[G]radle Test Executor", "[G]radleDaemon", "[G]radleWorkerMain"):
        subprocess.run(["pkill", "-f", pat], check=False)


def gradle(tests, logname, limit):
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
            rc = pr.wait(timeout=limit)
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
    with open(logpath, errors="replace") as fh:
        log = fh.read()
    return {"exit": rc, "hung": hung, "log": log, "seconds": int(time.time() - t0), "logpath": logpath}


def read_results():
    """Returns (xml files, test cases, failing names, failing names with a teardown failure text, [(class, test)] of all cases).
    A failure counts as a teardown failure (approximate) when its text mentions tearDownKeyState and does not mention the
    testcase's own name (a failure inside the test body has the test method in its stack)."""
    total, failed, teardown, cases = 0, [], [], []
    files = glob.glob(os.path.join(XMLDIR, "**", "*.xml"), recursive=True)
    for f in files:
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        for tc in root.iter("testcase"):
            total += 1
            cls = tc.get("classname", "?").split(".")[-1]
            tname = tc.get("name") or ""
            cases.append((cls, tname))
            bad = [e for e in (tc.find("failure"), tc.find("error")) if e is not None]
            if bad:
                name = "%s > %s" % (cls, tname)
                failed.append(name)
                text = " ".join((e.get("message") or "") + " " + (e.text or "") for e in bad)
                own = tname[:-2] if tname.endswith("()") else tname
                if "tearDownKeyState" in text and own not in text:
                    teardown.append(name)
    return len(files), total, sorted(failed), sorted(teardown), cases


def build_outcome(tests, logname, limit):
    """status: HANG, INVALID_COMPILE (no valid test run), INVALID_INFRA (infrastructure failure or non-zero exit without a
    failed test), FAILED (some test failed) or PASSED (exit code 0, test task ran, XML present, no failed test)."""
    import re
    g = gradle(tests, logname, limit)
    nfiles, total, failed, teardown, cases = read_results()
    log = g["log"]
    compile_error = bool(re.search(r"^e: ", log, re.M)) or "Compilation error" in log or "Execution failed for task ':app:compile" in log
    executed = nfiles > 0 and total > 0 and "Task :app:testDebugUnitTest" in log
    infra = [p for p in INFRA_PATTERNS if p in log]
    reason = ""
    if g["hung"]:
        status = "HANG"
    elif infra and (failed or compile_error or not executed or g["exit"] != 0):
        status, reason = "INVALID_INFRA", "log mentions: " + ", ".join(infra)
    elif compile_error or not executed:
        status = "INVALID_COMPILE"
    elif failed:
        status = "FAILED"
    elif g["exit"] != 0:
        status, reason = "INVALID_INFRA", "non-zero exit code %s without a failed test" % g["exit"]
    else:
        status = "PASSED"
    return {"status": status, "reason": reason, "failing": failed, "teardown": teardown, "tests_run": total, "exit": g["exit"],
            "task_executed": executed, "compile_error": compile_error, "seconds": g["seconds"], "limit": limit,
            "log": os.path.relpath(g["logpath"], RESULTS), "cases": cases}


def build_checked(tests, logname, limit):
    """build_outcome, but an INVALID_INFRA result is run once more; the first result is kept under infra_reruns."""
    first = build_outcome(tests, logname, limit)
    first.pop("cases", None)
    if first["status"] != "INVALID_INFRA":
        first["infra_reruns"] = []
        return first
    second = build_outcome(tests, logname + "-infra-rerun", limit)
    second.pop("cases", None)
    second["infra_reruns"] = [{"status": first["status"], "reason": first["reason"], "log": first["log"]}]
    return second


def git_dirty():
    """Output of git status --short, ignoring the results directory when it lies inside the checkout."""
    cmd = ["git", "status", "--short"]
    rel = os.path.relpath(RESULTS, ROOT)
    if not rel.startswith(".."):
        cmd += ["--", ".", ":(exclude)" + rel]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    # untracked __pycache__ paths are ignored (defence in depth); every other change is reported
    lines = [x for x in (r.stdout + r.stderr).splitlines() if not (x.startswith("??") and "__pycache__" in x)]
    return "\n".join(lines).strip()


# ---------------------------------------------------------------- modes
def run_attempt(mid, run_no, origs, hashes):
    _, part, _, edits = BY_ID[mid]
    limit = HANG_LIMIT if mid in HANG_ORDER else LIMIT
    tag = "%s-r%d" % (mid, run_no)
    rec = {"id": mid, "part": part, "run": run_no, "limit": limit, "targeted": None, "full": None}
    t0 = time.time()
    mutated = apply_edits(origs, edits)
    try:
        for key, text in mutated.items():
            write(PATHS[key], text)
        tc = TARGETED[part]
        if tc is not None:
            rec["targeted"] = build_checked(tc, tag + "-targeted", limit)
        if tc is None or rec["targeted"]["status"] == "PASSED":
            rec["full"] = build_checked(None, tag + "-full", LIMIT)   # the full re-run always gets the normal limit
    finally:
        for key in mutated:
            write(PATHS[key], origs[key])
        for key, h in hashes.items():
            assert sha(read(PATHS[key])) == h, "file %s not restored after %s" % (key, mid)
    rec["seconds"] = int(time.time() - t0)
    rec["git_status"] = git_dirty()
    return rec


def mode_check():
    origs = load_origs()
    bad = 0
    per_part = {}
    for mid, part, _, edits in MUT:
        try:
            apply_edits(origs, edits)
            ok = True
        except AnchorError as e:
            ok = False
            bad += 1
            print("FAIL %s: %s" % (mid, e))
        p = per_part.setdefault(part, [0, 0])
        p[0 if ok else 1] += 1
    print("check: %d of %d mutants selected (parts %s), %d ok, %d failing; per part (ok, failing): %s" % (
        len(MUT), len(MUT_ALL), PARTS, len(MUT) - bad, bad, per_part))
    return 1 if bad else 0


def mode_shard(i, n, dry):
    ids = shard_plan(n)[i]
    print("shard %d of %d: %d mutants (hang group last): %s" % (i, n, len(ids), " ".join(ids)), flush=True)
    origs = load_origs()
    hashes = dict((k, sha(v)) for k, v in origs.items())
    if dry:
        for mid in ids:
            apply_edits(origs, BY_ID[mid][3])
        print("dry run: all anchors apply; nothing built")
        return 0
    os.makedirs(RESULTS, exist_ok=True)
    st = git_dirty()
    if st:
        print("checkout is not clean before the run:\n" + st)
        return 1
    out = os.path.join(RESULTS, "shard-%d.jsonl" % i)
    for mid in ids:
        for run_no in ((1, 2) if mid in FLAKY else (1,)):
            try:
                rec = run_attempt(mid, run_no, origs, hashes)
            except AnchorError as e:
                rec = {"id": mid, "part": BY_ID[mid][1], "run": run_no, "targeted": None, "full": None, "error": str(e),
                       "seconds": 0, "git_status": ""}
            with open(out, "a") as fh:
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            kind = classify_attempt(rec)
            print("%s run %d: %s (%ds)%s" % (mid, run_no, kind, rec["seconds"], " " + rec["error"] if rec.get("error") else ""),
                  flush=True)
            if rec["git_status"]:
                print("git status is not empty after %s, stopping this shard:\n%s" % (mid, rec["git_status"]))
                return 1
    print("git status after shard:", git_dirty() or "clean")
    return 0


GAP_TEST = "same process - discard keeps the key after a failed adoption when the status preferences were then cleared"
# The holder class GapTestOneThenProbeSuite reports its testcases under the classes it runs, so it is not expected as a classname.
HOLDER_CLASSES = {"GapTestOneThenProbeSuite"}


def classes_missing(r):
    seen = set(c for c, _ in r["cases"])
    return sorted(c for c in BASELINE_CLASSES if c not in HOLDER_CLASSES and c not in seen)


def mode_baseline():
    os.makedirs(RESULTS, exist_ok=True)
    res, bad = {}, False
    for name, tests in (("targeted", BASELINE_CLASSES), ("full", None), ("holder", ["GapTestOneThenProbeSuite"])):
        r = build_outcome(tests, "baseline-" + name, LIMIT)
        res[name] = r
        problems = []
        if r["status"] != "PASSED" or r["exit"] != 0:
            problems.append("status %s, exit %s" % (r["status"], r["exit"]))
        if name in ("targeted", "full"):
            miss = classes_missing(r)
            if miss:
                problems.append("classes without a testcase: %s" % miss)
        else:
            got = sorted((c, (n[:-2] if n.endswith("()") else n)) for c, n in r["cases"])
            pend = [c for c in got if c[0] == "PendingAdoptionLeakProbeTest"]
            gap = [c for c in got if c == ("KeyInspectionGapTest", GAP_TEST)]
            if not (len(got) == 2 and len(pend) == 1 and len(gap) == 1):
                problems.append("holder build must produce exactly one PendingAdoptionLeakProbeTest test and the Gap test, got %s" % got)
        r["problems"] = problems
        print("baseline %s: %s, %d tests, %d seconds, failing: %s, problems: %s" % (
            name, r["status"], r["tests_run"], r["seconds"], r["failing"], problems or "none"), flush=True)
        if name == "targeted" and r["seconds"] > 600:
            print("WARNING: the targeted baseline build took %d s (more than 600 s)" % r["seconds"], flush=True)
        if problems:
            bad = True
    for v in res.values():
        v["cases"] = len(v["cases"])
    res["durations_seconds"] = dict((k, v["seconds"]) for k, v in res.items() if isinstance(v, dict) and "seconds" in v)
    with open(os.path.join(RESULTS, "baseline.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    return 1 if bad else 0


# ---------------------------------------------------------------- verdicts
def is_new(name):
    return any(c in name.split(" > ")[0] for c in NEW_CLASSES)


def classify_attempt(rec):
    """killed / survived / timeout / invalid for one attempt (one apply-build-restore cycle)."""
    t, f = rec.get("targeted"), rec.get("full")
    for b in (t, f):
        if b and b["status"] == "HANG":
            return "timeout"
    for b in (t, f):
        if b and b["status"] in ("INVALID_COMPILE", "INVALID_INFRA"):
            return "invalid"
    if (t and t["status"] == "FAILED") or (f and f["status"] == "FAILED"):
        return "killed"
    if f and f["status"] == "PASSED":
        return "survived"
    return "invalid"


def attempt_kills(rec):
    """(killing tests, teardown-labelled tests, where) for a killed attempt."""
    t, f = rec.get("targeted"), rec.get("full")
    if t and t["status"] == "FAILED":
        return t["failing"], t["teardown"], "targeted"
    return f["failing"], f["teardown"], "full"


def judge(mid, recs):
    """Final verdict of one mutant from its attempt records."""
    part = BY_ID[mid][1]
    row = {"id": mid, "part": part, "description": BY_ID[mid][2], "runs": len(recs), "group": None, "label": "",
           "killing_tests": [], "new_tests_killing": [], "failed_in_teardown": False,
           "rerun_on_full_suite": any(r.get("full") for r in recs) and part != "B", "full_only_part": part == "B",
           "kinds": [classify_attempt(r) for r in recs],
           "infra_reruns": sum(len((r.get(k) or {}).get("infra_reruns", [])) for r in recs for k in ("targeted", "full")),
           "errors": [r["error"] for r in recs if r.get("error")],
           "targeted_status": [(r.get("targeted") or {}).get("status") for r in recs],
           "full_rerun_status": [(r.get("full") or {}).get("status") for r in recs]}
    need = 2 if mid in FLAKY else 1
    kinds = row["kinds"]
    if len(recs) < need:
        row["label"] = "incomplete"
        return row
    if len(set(kinds)) > 1:
        row["label"] = "flaky_unresolved"
        return row
    kind = kinds[0]
    if kind == "timeout":
        row["label"] = "timeout"
    elif kind == "invalid":
        row["label"] = "invalid"
    elif kind == "survived":
        row["group"] = 4
    else:
        tests, td, where = set(), set(), "full"
        for r in recs:
            t, d, w = attempt_kills(r)
            tests |= set(t)
            td |= set(d)
            if w == "targeted":
                where = "targeted"
        row["killing_tests"] = sorted(tests)
        row["new_tests_killing"] = sorted(x for x in tests if is_new(x))
        row["failed_in_teardown"] = bool(td)
        if row["new_tests_killing"]:
            row["group"] = 1
        elif where == "targeted":
            row["group"] = 2
        else:
            row["group"] = 3
        if td:
            row["label"] = "failed in teardown"
    return row


GROUP_TEXT = {1: "killed by at least one NEW test", 2: "killed only by other targeted classes",
              3: "killed only by the full suite", 4: "survived the full suite"}


def mode_summarize(d, outdir=None):
    outdir = outdir or d
    os.makedirs(outdir, exist_ok=True)
    recs = {}
    for f in sorted(glob.glob(os.path.join(d, "**", "shard-*.jsonl"), recursive=True)):
        for line in read(f).splitlines():
            line = line.strip()
            if line:
                r = json.loads(line)
                recs.setdefault(r["id"], {})[r.get("run", 1)] = r   # a repeated (id, run) keeps the last record
    rows = []
    for mid, part, desc, _ in MUT:
        if mid not in recs:
            rows.append({"id": mid, "part": part, "description": desc, "runs": 0, "group": None, "label": "missing",
                         "killing_tests": [], "new_tests_killing": [], "failed_in_teardown": False,
                         "rerun_on_full_suite": False, "full_only_part": part == "B", "kinds": []})
        else:
            rows.append(judge(mid, [recs[mid][k] for k in sorted(recs[mid])]))
    summary = {"parts": {}, "rows": rows}
    for part in PARTS:
        pr = [r for r in rows if r["part"] == part]
        summary["parts"][part] = {
            "total": len(pr),
            "groups": dict((str(g), [r["id"] for r in pr if r["group"] == g]) for g in (1, 2, 3, 4)),
            "failed_in_teardown": [r["id"] for r in pr if r["failed_in_teardown"]],
            "timeout": [r["id"] for r in pr if r["label"] == "timeout"],
            "timeout_full_reruns": dict((r["id"], r["full_rerun_status"]) for r in pr if r["label"] == "timeout"),
            "flaky_unresolved": [r["id"] for r in pr if r["label"] == "flaky_unresolved"],
            "invalid": [r["id"] for r in pr if r["label"] == "invalid"],
            "with_infra_reruns": dict((r["id"], r["infra_reruns"]) for r in pr if r.get("infra_reruns")),
            "incomplete_or_missing": [r["id"] for r in pr if r["label"] in ("incomplete", "missing")]}
    for part in PARTS:
        s_ = summary["parts"][part]
        g = [len(s_["groups"][str(k)]) for k in (1, 2, 3, 4)]
        inv, miss = len(s_["invalid"]), len(s_["incomplete_or_missing"])
        s_["equation"] = "%d + %d + %d + %d + %d + %d%s%s = %d" % (
            g[0], g[1], g[2], g[3], len(s_["timeout"]), len(s_["flaky_unresolved"]),
            (" + %d invalid" % inv) if inv else "", (" + %d missing_or_incomplete" % miss) if miss else "", s_["total"])
        assert sum(g) + len(s_["timeout"]) + len(s_["flaky_unresolved"]) + inv + miss == s_["total"], \
            "part %s: every mutant must be counted exactly once: %s" % (part, s_["equation"])
        if part == "B":
            assert not s_["groups"]["2"], "part B has no targeted run, group 2 must be empty"
    write(os.path.join(outdir, "summary.json"), json.dumps(summary, indent=1))
    names = {"A": "Part A: helper mutants (ConcurrencyTestKit.kt)", "B": "Part B: StrongBoxKeyStoreManager.kt, full suite directly",
             "C": "Part C: sealer and repository mutants"}
    md = ["# Round 4 mutation results", "",
          "Parts reported: %s. Groups 1 to 4 are always reported together. Timeouts, flaky mutants, invalid builds and missing results are "
          "counted separately and are in none of the four groups." % PARTS, ""]
    md += ["The label `failed in teardown` is approximate: it is set when the failure text mentions tearDownKeyState and does not "
           "contain the failing test's own name.", ""]
    for part in PARTS:
        s = summary["parts"][part]
        md += ["## " + names[part], "",
               "group1 + group2 + group3 + group4 + timeout + flaky_unresolved = mutants of the part: **%s**" % s["equation"], "",
               "| group | count | ids |", "|---|---|---|"]
        for g in (1, 2, 3, 4):
            ids = s["groups"][str(g)]
            if part == "B" and g == 2:
                md.append("| 2 (does not exist in part B: there is no targeted run) | n/a | - |")
                continue
            md.append("| %d %s | %d | %s |" % (g, GROUP_TEXT[g], len(ids), " ".join(ids)))
        for key, label in (("timeout", "timeout (killed by timeout; counted outside the groups)"),
                           ("flaky_unresolved", "flaky_unresolved (kill in only one of two runs)"),
                           ("failed_in_teardown", "label only, already in a group: kill failed in teardown"),
                           ("invalid", "invalid (build or infrastructure problem, or anchor error; counted outside the groups)"), ("incomplete_or_missing", "incomplete or missing")):
            md.append("| %s | %d | %s |" % (label, len(s[key]), " ".join(s[key])))
        if s["with_infra_reruns"]:
            md += ["", "Mutants whose build was re-run after an infrastructure failure (count of re-runs): " +
                   "; ".join("%s %d" % (k, v) for k, v in s["with_infra_reruns"].items())]
        if s["timeout_full_reruns"]:
            md += ["", "Full-suite re-runs of timeout mutants (status per run, empty = none): " +
                   "; ".join("%s %s" % (k, v) for k, v in s["timeout_full_reruns"].items())]
        md += ["", "| id | group | label | re-run on full suite | killing tests (all) | change |", "|---|---|---|---|---|---|"]
        # one row per mutant
        for r in (x for x in rows if x["part"] == part):
            md.append("| %s | %s | %s | %s | %s | %s |" % (
                r["id"], r["group"] if r["group"] else "-", r["label"] or "-",
                "full suite only" if r["full_only_part"] else ("yes" if r["rerun_on_full_suite"] else "no"),
                "; ".join(r["killing_tests"]).replace("|", "/") or "-", r["description"].replace("|", "/")))
        md.append("")
    write(os.path.join(outdir, "summary.md"), "\n".join(md))
    print(dict((p, dict((g, len(v)) for g, v in s["groups"].items())) for p, s in summary["parts"].items()))
    return 0


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    if a[0] == "list":
        for m in MUT:
            print("%s %s" % (m[1], m[0]))
        return 0
    if a[0] == "plan":
        n = int(a[1])
        for k, ids in enumerate(shard_plan(n)):
            print("shard %d: %d mutants, estimated %.0f min, %d hang group, %d flaky: %s" % (
                k, len(ids), sum(cost(x) for x in ids), sum(1 for x in ids if x in HANG_ORDER),
                sum(1 for x in ids if x in FLAKY), " ".join(ids)))
        return 0
    if a[0] == "check":
        return mode_check()
    if a[0] == "baseline":
        return mode_baseline()
    if a[0] == "shard":
        i, n = int(a[1]), int(a[2])
        assert 0 <= i < n
        return mode_shard(i, n, "--dry" in a)
    if a[0] == "summarize":
        rest = [x for x in a[1:] if x != "--out"]
        out = os.path.abspath(a[a.index("--out") + 1]) if "--out" in a else None
        if out:
            rest = [x for x in rest if os.path.abspath(x) != out]
        return mode_summarize(os.path.abspath(rest[0]) if rest else RESULTS, out)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

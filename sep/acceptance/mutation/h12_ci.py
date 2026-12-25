#!/usr/bin/env python3
"""H12 mutation run (owner rules OD7 of sep/docs/h12/H12_SPEC.md) on a disposable CI checkout (stdlib only).
Derived from the H10 round-3 driver (ci/mutation-h10c, scripts/ci/mutation/h10_ci.py): planning, restore checks and the shard layout follow it;
the verdicts are new.

usage:
  h12_ci.py list
  h12_ci.py check                          every mutant: file allowed, every anchor occurs EXACTLY ONCE, the mutated file differs and (Python) compiles;
                                           ANY problem exits non-zero (OD7.6: the run aborts, nothing is counted as survived)
  h12_ci.py plan <n>                       per-shard mutant counts and estimated cost
  h12_ci.py baseline                       every suite on the UNMUTATED tree; non-zero exit on any failure (OD7.5: kills count only when this passed in the same run)
  h12_ci.py shard <i> <n> [--dry]          run shard i (0-based) of n; --dry checks the anchors and builds nothing
  h12_ci.py summarize <results-dir> [--out dir] [--classification classification.json]
                                           read baseline.json and shard-*.jsonl, write summary.md and summary.json

Environment: CK_ROOT = the checkout (default: current directory); CK_RESULTS = results directory (default <CK_ROOT>/mutant-results);
CK_SUITE_TIMEOUT = seconds per suite (default 1500); CK_PRE_H10 = the pre-H10 sep folder (SEP_BASELINE of the suites that compare with it);
GROOVY_JARS = the Gradle lib folder for the listener harness (set by the workflow).
Verdict per mutant (a "real" failing case is one that is NOT a string-search case):
  killed          at least one real case failed in a suite that reached its TOTAL line, and the baseline of the same run passed
  string_only     only string-search cases failed (a text pin on the source): reported separately, does NOT count as a kill (OD7.4)
  survived        every suite passed
  unclear         a timeout, a suite that did not reach its TOTAL line, an infrastructure problem, a mutant that does not compile, or two runs that disagree: counts as survived (OD7.3)
"""
import sys
sys.dont_write_bytecode = True
import glob, hashlib, json, os, re, signal, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("CK_ROOT", os.getcwd()))
RESULTS = os.path.abspath(os.environ.get("CK_RESULTS", os.path.join(ROOT, "mutant-results")))
LIMIT = int(os.environ.get("CK_SUITE_TIMEOUT", "1500"))
PRE_H10 = os.environ.get("CK_PRE_H10", "")

ALLOWED = {"sep/runner/ck_run.py", "sep/runner/handoff.py", "sep/ckrunner/ck-structured-failures.init.gradle"}
AREAS = ["cycle_depth_node_guard", "partial_sites", "frame_budgets", "complete_dropped", "renderer_partial_gate", "freshness", "size_caps",
         "matching", "two_write_task_stop", "stop_classification", "callback_isolation", "total_budget", "task_run_association"]   # critical (OD7.3)
OTHER = "other"

# suites per file (stage 1, fast), then every suite (stage 2, only for mutants that survived stage 1)
LISTENER_S = ["test_h12_listener_harness", "test_ck_structured"]
RENDERER_S = ["test_h12_report_line", "test_h12_h10_compat", "test_ck_structured", "test_h10_round3", "test_h10_round3_gaps", "test_h10_blind", "test_ck_run",
              "test_ck_names", "test_ck_diag"]
HANDOFF_S = ["test_handoff", "test_h12_h10_compat", "test_ck_structured", "test_ck_run"]
FULL = ["test_h12_listener_harness", "test_h12_report_line", "test_h12_h10_compat", "test_ck_structured", "test_handoff", "test_ck_run", "test_ck_names",
        "test_sb_ws", "test_ck_diag", "test_h10_round3", "test_h10_round3_gaps", "test_h10_blind", "test_h10_deep", "test_redact", "test_h7_ab",
        "test_h8_blind", "test_o1_blind", "test_o1_followup"]
NEEDS_PRE_H10 = {"test_h10_deep", "test_h12_h10_compat"}
STAGE1 = {"sep/runner/ck_run.py": RENDERER_S, "sep/runner/handoff.py": HANDOFF_S, "sep/ckrunner/ck-structured-failures.init.gradle": LISTENER_S}

INFRA_PATTERNS = ["No space left on device", "Cannot allocate memory", "MemoryError"]
# Cases that only READ the source text of the listener or a constant of it: a kill by these alone is a string-search kill (OD7.4).
STRING_SEARCH = [
    (r"^test_ck_structured$", r"^listener"),                          # every `listener ...` case of the old suite reads the listener text
    (r"^test_h12_report_line$", r"^R18"),                             # the text pin on the listener's timeout constant
    (r"^test_h12_listener_harness$", r"^L16: the file has no line starting with import"),
]


def is_string_search(suite, name):
    return any(re.search(s, suite) and re.search(n, name) for s, n in STRING_SEARCH)


def sha(t): return hashlib.sha256(t.encode()).hexdigest()
def read(p):
    with open(p, encoding="utf-8") as fh: return fh.read()
def write(p, t):
    with open(p, "w", encoding="utf-8") as fh: fh.write(t)


class AnchorError(Exception):
    pass


RAW = json.load(open(os.path.join(HERE, "MUTANTS.json"), encoding="utf-8"))
IDS = [m["id"] for m in RAW]
assert len(set(IDS)) == len(IDS), "duplicate mutant ids"
BY_ID = dict((m["id"], m) for m in RAW)
FILES = sorted({e["file"] for m in RAW for e in m["edits"]})
PATHS = dict((f, os.path.join(ROOT, f)) for f in FILES if f in ALLOWED)


def problems_of(m):
    """Why a mutant cannot be used (None when it can). Edits apply in order, each anchor must match exactly once in the text as edited so far."""
    if m.get("area") not in AREAS + [OTHER]: return "unknown area %r" % m.get("area")
    for e in m["edits"]:
        if e["file"] not in ALLOWED: return "file %r is not an H12 production file" % e["file"]
        if not os.path.isfile(os.path.join(ROOT, e["file"])): return "file %r is missing in the checkout" % e["file"]
    return None


def apply_edits(origs, edits):
    cur = dict(origs); touched = []
    for e in edits:
        key, old, new = e["file"], e["old"], e["new"]
        n = cur[key].count(old)
        if n != 1: raise AnchorError("anchor count %d in %s: %r" % (n, key, old[:70]))
        cur[key] = cur[key].replace(old, new)
        if key not in touched: touched.append(key)
    for key in touched:
        if cur[key] == origs[key]: raise AnchorError("mutant does not change " + key)
    return dict((k, cur[k]) for k in touched)


def load_origs(): return dict((k, read(PATHS[k])) for k in PATHS)


def stage1_for(m):
    s = []
    for f in sorted({e["file"] for e in m["edits"]}):
        for x in STAGE1[f]:
            if x not in s: s.append(x)
    return s


# ---------------------------------------------------------------- running the suites
def run_suite(name, logf, limit):
    """-> dict(status, reason, failing[list of (suite, case)], total, passed). status: PASSED, FAILED, HANG, INVALID_INFRA."""
    tmp = tempfile.mkdtemp(prefix="mh12_")
    env = dict(os.environ, TMPDIR=tmp, SEP_UNDER_TEST=os.path.join(ROOT, "sep"), PYTHONDONTWRITEBYTECODE="1")
    if name in NEEDS_PRE_H10:
        if not PRE_H10: return {"status": "INVALID_INFRA", "reason": "CK_PRE_H10 is not set", "failing": [], "total": 0, "passed": 0}
        env["SEP_BASELINE"] = PRE_H10
    pr = subprocess.Popen([sys.executable, "-B", os.path.join(ROOT, "sep", name + ".py")], cwd=os.path.join(ROOT, "sep"), env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    hung = False
    try:
        out = pr.communicate(timeout=limit)[0]
    except subprocess.TimeoutExpired:
        hung = True
        try: os.killpg(pr.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        out = pr.communicate()[0]
    subprocess.run(["rm", "-rf", tmp], check=False)
    logf.write("===== %s (exit %s%s)\n%s\n" % (name, pr.returncode, ", HUNG" if hung else "", out))
    if hung: return {"status": "HANG", "reason": name, "failing": [], "total": 0, "passed": 0}
    m = re.search(r"^TOTAL passed (\d+) / (\d+)$", out, re.M)
    if not m: return {"status": "INVALID_INFRA", "reason": "%s did not reach its TOTAL line" % name, "failing": [], "total": 0, "passed": 0}
    if any(p in out for p in INFRA_PATTERNS): return {"status": "INVALID_INFRA", "reason": "infrastructure message in %s" % name, "failing": [], "total": 0, "passed": 0}
    passed, total = int(m.group(1)), int(m.group(2))
    bad = [(name, re.sub(r"^FAIL\s+", "", l).split(" -- ")[0].strip()[:160]) for l in out.splitlines() if l.startswith("FAIL")]
    if passed != total:
        return {"status": "FAILED", "reason": "", "failing": bad or [(name, "(unnamed case)")], "total": total, "passed": passed}
    if pr.returncode != 0: return {"status": "INVALID_INFRA", "reason": "%s exited %s with no failed case" % (name, pr.returncode), "failing": [], "total": total, "passed": passed}
    return {"status": "PASSED", "reason": "", "failing": [], "total": total, "passed": passed}


def run_suites(names, tag, limit=None):
    """Runs the suites in order; stops at the first HANG or INVALID_INFRA. Failing suites do NOT stop the run (every failing case is recorded)."""
    os.makedirs(os.path.join(RESULTS, "logs"), exist_ok=True)
    res = {"status": "PASSED", "reason": "", "failing": [], "total": 0, "suites": {}}
    t0 = time.time()
    with open(os.path.join(RESULTS, "logs", tag + ".log"), "w") as lf:
        for n in names:
            r = run_suite(n, lf, limit or LIMIT)
            res["suites"][n] = {"status": r["status"], "passed": r["passed"], "total": r["total"]}
            res["total"] += r["total"]
            if r["status"] in ("HANG", "INVALID_INFRA"):
                res["status"], res["reason"] = r["status"], r["reason"]; break
            if r["status"] == "FAILED":
                res["status"] = "FAILED"; res["failing"] += r["failing"]
    res["seconds"] = int(time.time() - t0)
    res["failing"] = sorted(res["failing"])
    return res


def git_dirty():
    r = subprocess.run(["git", "status", "--short"], cwd=ROOT, capture_output=True, text=True)
    rel = os.path.relpath(RESULTS, ROOT)
    return "\n".join(l for l in (r.stdout + r.stderr).splitlines()
                     if not (l.startswith("??") and ("__pycache__" in l or (not rel.startswith("..") and rel in l)))).strip()


# ---------------------------------------------------------------- planning
def cost(mid):
    m = BY_ID[mid]
    return 6.0 + 0.6 * 25.0 * (1.0 if m["edits"][0]["file"].endswith(".gradle") else 0.7)   # relative only


def shard_plan(n):
    order = sorted(range(len(IDS)), key=lambda k: (-cost(IDS[k]), k))
    load = [0.0] * n; shards = [[] for _ in range(n)]
    for k in order:
        s = min(range(n), key=lambda x: (load[x], x)); shards[s].append(IDS[k]); load[s] += cost(IDS[k])
    return [sorted(ids, key=IDS.index) for ids in shards]


# ---------------------------------------------------------------- modes
def attempt(mid, run_no, origs, hashes):
    m = BY_ID[mid]
    rec = {"id": mid, "area": m["area"], "run": run_no, "stage1": None, "stage2": None}
    t0 = time.time()
    mutated = apply_edits(origs, m["edits"])
    try:
        for key, text in mutated.items(): write(PATHS[key], text)
        compile_error = ""
        for key, text in mutated.items():
            if key.endswith(".py"):
                try: compile(text, key, "exec")
                except (SyntaxError, ValueError) as e: compile_error = "%s: %s" % (key, e)
        if compile_error:
            rec["stage1"] = {"status": "INVALID_COMPILE", "reason": compile_error, "failing": [], "total": 0, "suites": {}}
        else:
            rec["stage1"] = run_suites(stage1_for(m), "%s-r%d-stage1" % (mid, run_no))
            if rec["stage1"]["status"] == "PASSED":
                rec["stage2"] = run_suites([s for s in FULL if s not in stage1_for(m)], "%s-r%d-stage2" % (mid, run_no))
    finally:
        for key in mutated: write(PATHS[key], origs[key])
        for key, h in hashes.items(): assert sha(read(PATHS[key])) == h, "file %s not restored after %s" % (key, mid)
    rec["seconds"] = int(time.time() - t0)
    rec["git_status"] = git_dirty()
    return rec


def kind_of(rec):
    """killed / string_only / survived / unclear for ONE attempt."""
    runs = [b for b in (rec.get("stage1"), rec.get("stage2")) if b]
    if rec.get("error"): return "unclear"
    if any(b["status"] in ("HANG", "INVALID_INFRA", "INVALID_COMPILE") for b in runs): return "unclear"
    failing = [f for b in runs for f in b["failing"]]
    if failing:
        return "killed" if any(not is_string_search(s, n) for s, n in failing) else "string_only"
    return "survived" if rec.get("stage2") and rec["stage2"]["status"] == "PASSED" else "unclear"


def mode_check():
    bad = 0; per = {}
    for m in RAW:
        why = problems_of(m); ok = why is None
        if ok:
            try:
                for key, text in apply_edits(load_origs(), m["edits"]).items():
                    if key.endswith(".py"):
                        try: compile(text, key, "exec")
                        except (SyntaxError, ValueError) as e: raise AnchorError("mutated %s does not compile: %s" % (key, e))
            except AnchorError as e:
                why, ok = str(e), False
        if not ok: bad += 1; print("FAIL %s: %s" % (m["id"], why))
        per.setdefault(m["area"], [0, 0])[0 if ok else 1] += 1
    print("check: %d mutants, %d ok, %d failing; per area (ok, failing): %s" % (len(RAW), len(RAW) - bad, bad, per))
    return 1 if bad else 0


def mode_baseline():
    os.makedirs(RESULTS, exist_ok=True)
    r = run_suites(FULL, "baseline")
    problems = [] if (r["status"] == "PASSED") else ["status %s %s failing %s" % (r["status"], r["reason"], r["failing"])]
    r["problems"] = problems
    write(os.path.join(RESULTS, "baseline.json"), json.dumps(r, indent=1))
    print("baseline: %s, %d cases in %d suites, %d s, problems: %s" % (r["status"], r["total"], len(r["suites"]), r["seconds"], problems or "none"))
    return 1 if problems else 0


def mode_shard(i, n, dry):
    if mode_check(): print("check failed: the run is aborted (OD7.6)"); return 3
    ids = shard_plan(n)[i]
    print("shard %d of %d: %d mutants: %s" % (i, n, len(ids), " ".join(ids)), flush=True)
    origs = load_origs(); hashes = dict((k, sha(v)) for k, v in origs.items())
    if dry: print("dry run: all anchors apply; nothing built"); return 0
    os.makedirs(RESULTS, exist_ok=True)
    st = git_dirty()
    if st: print("checkout is not clean before the run:\n" + st); return 1
    out = os.path.join(RESULTS, "shard-%d.jsonl" % i)
    for mid in ids:
        first = None
        for run_no in (1, 2):
            rec = attempt(mid, run_no, origs, hashes)
            with open(out, "a") as fh:
                fh.write(json.dumps(rec) + "\n"); fh.flush(); os.fsync(fh.fileno())
            k = kind_of(rec)
            print("%s run %d: %s (%ds)" % (mid, run_no, k, rec["seconds"]), flush=True)
            if rec["git_status"]:
                print("git status is not empty after %s, stopping this shard:\n%s" % (mid, rec["git_status"])); return 1
            if run_no == 1 and k in ("killed", "string_only", "survived"): break     # a second run only for an unclear first result
            first = k
    print("git status after shard:", git_dirty() or "clean")
    return 0


def judge(mid, recs):
    kinds = [kind_of(r) for r in recs]
    row = {"id": mid, "area": BY_ID[mid]["area"], "description": BY_ID[mid]["description"], "expected_effect": BY_ID[mid]["expected_effect"],
           "runs": len(recs), "kinds": kinds, "verdict": "", "failing": [], "real_failing": [], "gross": False}
    if not recs: row["verdict"] = "missing"; return row
    if len(set(kinds)) > 1: row["verdict"] = "unclear"; return row          # two runs that disagree
    row["verdict"] = kinds[0]
    fails = sorted({"%s > %s" % tuple(f) for r in recs for b in (r.get("stage1"), r.get("stage2")) if b for f in b["failing"]})
    row["failing"] = fails[:60]
    row["real_failing"] = sorted({"%s > %s" % tuple(f) for r in recs for b in (r.get("stage1"), r.get("stage2")) if b for f in b["failing"]
                                  if not is_string_search(*f)})[:60]
    row["gross"] = len(fails) >= 40            # many failing cases: probably a mutant that breaks the whole program; still a kill, reported
    return row


def mode_summarize(d, outdir, cls_path):
    outdir = outdir or d; os.makedirs(outdir, exist_ok=True)
    base_p = os.path.join(d, "baseline.json")
    if not os.path.isfile(base_p):
        cand = glob.glob(os.path.join(d, "**", "baseline.json"), recursive=True); base_p = cand[0] if cand else None
    base = json.load(open(base_p)) if base_p else None
    baseline_ok = bool(base) and base.get("status") == "PASSED"
    recs = {}
    for f in sorted(glob.glob(os.path.join(d, "**", "shard-*.jsonl"), recursive=True)):
        for line in read(f).splitlines():
            if line.strip():
                r = json.loads(line); recs.setdefault(r["id"], {})[r.get("run", 1)] = r
    cls = json.load(open(cls_path)) if cls_path and os.path.isfile(cls_path) else {}
    rows = [judge(mid, [recs.get(mid, {})[k] for k in sorted(recs.get(mid, {}))]) for mid in IDS]
    if not baseline_ok:      # OD7.5: without a passing baseline of the same run nothing counts as a kill
        for r in rows:
            if r["verdict"] in ("killed", "string_only"): r["verdict"] = "unclear"; r["kinds"] = r["kinds"] + ["no passing baseline"]
    for r in rows:
        c = cls.get(r["id"])
        r["equivalent"] = bool(c and c.get("equivalent") and str(c.get("argument", "")).strip())
        r["classification"] = c
    per = {}
    for r in rows:
        a = per.setdefault(r["area"], dict(total=0, killed=0, string_only=0, survived=0, unclear=0, missing=0, equivalent=0))
        a["total"] += 1; a["equivalent"] += 1 if r["equivalent"] else 0
        a[{"killed": "killed", "string_only": "string_only", "survived": "survived", "unclear": "unclear", "missing": "missing"}[r["verdict"]]] += 1
    verdict = {}
    for area, a in per.items():
        non_eq_total = a["total"] - a["equivalent"]
        killed_ne = sum(1 for r in rows if r["area"] == area and r["verdict"] == "killed" and not r["equivalent"])
        need = 1.0 if area in AREAS else 0.9
        # string_only, survived, unclear and missing all count as NOT killed
        share = (killed_ne / non_eq_total) if non_eq_total else 1.0
        verdict[area] = dict(non_equivalent=non_eq_total, killed=killed_ne, share=round(share, 3), bar=need, met=share >= need - 1e-9)
    crit_ok = all(verdict[a]["met"] for a in verdict if a in AREAS)
    # "elsewhere": everything outside the critical areas together
    oth = [r for r in rows if r["area"] not in AREAS]
    oth_ne = [r for r in oth if not r["equivalent"]]
    oth_share = (sum(1 for r in oth_ne if r["verdict"] == "killed") / len(oth_ne)) if oth_ne else 1.0
    summary = {"baseline_passed": baseline_ok, "per_area": per, "bar": verdict, "critical_bar_met": crit_ok, "elsewhere_share": round(oth_share, 3),
               "elsewhere_bar_met": oth_share >= 0.9, "classification_given": bool(cls), "rows": rows}
    write(os.path.join(outdir, "summary.json"), json.dumps(summary, indent=1))
    md = ["# H12 mutation results", "",
          "Baseline of the same run: **%s**%s" % ("PASSED" if baseline_ok else "NOT PASSED or missing: NO KILL COUNTS", "" if baseline_ok else " (OD7.5)"), "",
          "A kill counts only when a real (non string-search) case failed. `string_only`, `survived`, `unclear` (timeouts, infrastructure, compile, disagreeing runs) and `missing` count as NOT killed. "
          "Equivalence needs a written argument from the designer (OD7.8); %s." % ("a classification file was read" if cls else "no classification file was given: every mutant counts as non-equivalent"), "",
          "| area | critical | mutants | killed | string_only | survived | unclear | missing | equivalent | killed share of non-equivalent | bar |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for area in AREAS + [OTHER]:
        if area in per:
            a, v = per[area], verdict[area]
            md.append("| %s | %s | %d | %d | %d | %d | %d | %d | %d | %.3f | %.2f %s |" % (area, "yes" if area in AREAS else "no", a["total"], a["killed"], a["string_only"], a["survived"],
                      a["unclear"], a["missing"], a["equivalent"], v["share"], v["bar"] if area in AREAS else 0.9, "MET" if (v["met"] if area in AREAS else True) else "NOT MET"))
    md += ["", "Critical areas: every non-equivalent mutant killed: **%s**. Elsewhere (all non-critical together): killed share %.3f, bar 0.90: **%s**." % (
        "MET" if crit_ok else "NOT MET", oth_share, "MET" if summary["elsewhere_bar_met"] else "NOT MET"), "",
        "## Mutants that are not killed (the designer classifies these, never the coordinator)", "", "| id | area | verdict | description | expected effect | failing real cases |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["verdict"] != "killed":
            md.append("| %s | %s | %s | %s | %s | %s |" % (r["id"], r["area"], r["verdict"], r["description"].replace("|", "/"), r["expected_effect"].replace("|", "/"), "; ".join(r["real_failing"][:3]).replace("|", "/") or "-"))
    md += ["", "## Kills (all)", "", "| id | area | gross | first failing real cases |", "|---|---|---|---|"]
    for r in rows:
        if r["verdict"] == "killed":
            md.append("| %s | %s | %s | %s |" % (r["id"], r["area"], "yes" if r["gross"] else "", "; ".join(r["real_failing"][:2]).replace("|", "/")))
    write(os.path.join(outdir, "summary.md"), "\n".join(md) + "\n")
    print(json.dumps({"baseline_passed": baseline_ok, "critical_bar_met": crit_ok, "elsewhere_bar_met": summary["elsewhere_bar_met"],
                      "per_area": dict((k, v["killed"]) for k, v in per.items())}))
    return 0


def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return 2
    if a[0] == "list":
        for m in RAW: print("%s %s" % (m["area"], m["id"]));
        return 0
    if a[0] == "plan":
        n = int(a[1])
        for k, ids in enumerate(shard_plan(n)): print("shard %d: %d mutants, relative cost %.0f: %s" % (k, len(ids), sum(cost(x) for x in ids), " ".join(ids)))
        return 0
    if a[0] == "check": return mode_check()
    if a[0] == "baseline": return mode_baseline()
    if a[0] == "shard":
        i, n = int(a[1]), int(a[2]); assert 0 <= i < n
        return mode_shard(i, n, "--dry" in a)
    if a[0] == "summarize":
        out = os.path.abspath(a[a.index("--out") + 1]) if "--out" in a else None
        cls = os.path.abspath(a[a.index("--classification") + 1]) if "--classification" in a else None
        rest = [x for i, x in enumerate(a[1:], 1) if x not in ("--out", "--classification") and not (i > 1 and a[i - 1] in ("--out", "--classification"))]
        return mode_summarize(os.path.abspath(rest[0]) if rest else RESULTS, out, cls)
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main())

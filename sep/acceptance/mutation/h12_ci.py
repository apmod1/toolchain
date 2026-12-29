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
  h12_ci.py triage <results-dir> [--out dir] [--final] [--classification FILE]   summarize, then the decision tree of the CI run (what to retry, how survivors split, the bar: A, and with the designer's FILE the owner's B per mutant)
  h12_ci.py summarize <results-dir> [--out dir] [--classification classification.json]
                                           read baseline.json and shard-*.jsonl, write summary.md and summary.json

Run inputs: every baseline record carries `run_inputs`, the sha256 of MUTANTS.json and of the three production files before any mutant. Baselines that disagree on it
make the run invalid. A classification FILE must carry the same object under its top-level key "_run_inputs" (copy `run_inputs` from summary.json), else the command stops.
CHANGE_RECORD.json (optional, beside MUTANTS.json; see compare_lists.py): its v2_sha256 must be the sha256 of MUTANTS.json, and summary.md and summary.json then give
the bar a second time, over the ids of list v1 that are still in the list.

Environment: CK_ROOT = the checkout (default: current directory); CK_RESULTS = results directory (default <CK_ROOT>/mutant-results);
CK_SUITE_TIMEOUT = seconds per suite (default 1500; test_h12_limits has at least 2400); CK_PRE_H10 = the pre-H10 sep folder (SEP_BASELINE of the suites that compare with it);
CK_APP_GIT = the .git folder of the CipherKey1 checkout at the manifest revision (test_frames reads its file names);
GROOVY_JARS = the Gradle lib folder for the listener harness and for the compile check of the Groovy mutants (set by the workflow); JAVA_HOME or java on PATH.
Verdict per mutant (a "real" failing case is one that is NOT a string-search case):
  killed          at least one real case failed in a suite that reached its TOTAL line, and the baseline of the same run passed
  string_only     only string-search cases failed (a text pin on the source): reported separately, does NOT count as a kill (OD7.4)
  survived        every suite passed
  unclear         a timeout, a suite that did not reach its TOTAL line, an infrastructure problem, a mutant that does not compile, or two runs that disagree: counts as survived (OD7.3)
"""
import sys
sys.dont_write_bytecode = True
import collections, glob, hashlib, json, os, re, signal, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("CK_ROOT", os.getcwd()))
RESULTS = os.path.abspath(os.environ.get("CK_RESULTS", os.path.join(ROOT, "mutant-results")))
LIMIT = int(os.environ.get("CK_SUITE_TIMEOUT", "1500"))
SUITE_LIMITS = {"test_h12_limits": 2400}       # 40 minutes, as in run_suites.sh; every other suite has LIMIT
PRE_H10 = os.environ.get("CK_PRE_H10", "")
APP_GIT = os.environ.get("CK_APP_GIT", "")
RUN_NO = int(os.environ.get("CK_RUN_NO", "1"))      # 2 for the retry wave: its records are separate from wave 1 (the retry replaces an unclear first result)

ALLOWED = {"sep/runner/ck_run.py", "sep/runner/handoff.py", "sep/ckrunner/ck-structured-failures.init.gradle"}
AREAS = ["cycle_depth_node_guard", "partial_sites", "frame_budgets", "complete_dropped", "renderer_partial_gate", "freshness", "size_caps",
         "matching", "two_write_task_stop", "stop_classification", "callback_isolation", "total_budget", "task_run_association"]   # critical (OD7.3)
OTHER = "other"

# suites per file (stage 1, fast), then every suite (stage 2, only for mutants that survived stage 1)
LISTENER_S = ["test_h12_listener_harness", "test_ck_structured", "test_h12_limits"]
RENDERER_S = ["test_h12_report_line", "test_h12_h10_compat", "test_ck_structured", "test_h10_round3", "test_h10_round3_gaps", "test_h10_blind", "test_ck_run",
              "test_ck_names", "test_ck_diag", "test_h12_limits", "test_frames"]
HANDOFF_S = ["test_handoff", "test_h12_h10_compat", "test_ck_structured", "test_ck_run", "test_h12_limits"]
FULL = ["test_h12_listener_harness", "test_h12_report_line", "test_h12_h10_compat", "test_ck_structured", "test_handoff", "test_ck_run", "test_ck_names",
        "test_sb_ws", "test_ck_diag", "test_h10_round3", "test_h10_round3_gaps", "test_h10_blind", "test_h10_deep", "test_redact", "test_h7_ab",
        "test_h8_blind", "test_o1_blind", "test_o1_followup", "test_sandbox", "test_spec_gate", "test_repo_hygiene", "test_h12_limits", "test_frames"]
NEEDS_PRE_H10 = {"test_h10_deep", "test_h12_h10_compat"}
STAGE1 = {"sep/runner/ck_run.py": RENDERER_S, "sep/runner/handoff.py": HANDOFF_S, "sep/ckrunner/ck-structured-failures.init.gradle": LISTENER_S}

INFRA_PATTERNS = ["No space left on device", "Cannot allocate memory", "MemoryError"]
# Cases that only READ the source text of the listener or a constant of it: a kill by these alone is a string-search kill (OD7.4).
STRING_SEARCH = [
    (r"^test_ck_structured$", r"^listener"),                          # every `listener ...` case of the old suite reads the listener text
    (r"^test_h12_report_line$", r"^R18"),                             # the text pin on the listener's timeout constant
    (r"^test_h12_report_line$", r"^R24:"),                            # relays all of test_ck_structured, text pins included; that suite also runs directly wherever this one does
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


with open(os.path.join(HERE, "MUTANTS.json"), "rb") as _fh: _list_bytes = _fh.read()
RAW = json.loads(_list_bytes.decode("utf-8"))
LIST_SHA = hashlib.sha256(_list_bytes).hexdigest()


def record_problem(j, ids):
    """Why the record cannot belong to a list with these ids (None when it can), judged without list v1. build_branch.sh applies the same rules."""
    if not re.fullmatch(r"[0-9a-f]{64}", str(j.get("v1_sha256"))): return "v1_sha256 is not a sha256"
    changes = j.get("changes", [])
    if not isinstance(changes, list) or not all(isinstance(c, dict) and isinstance(c.get("id"), str) and isinstance(c.get("kind"), str) for c in changes):
        return "changes must be a list of objects with an id and a kind"
    pairs = [(c["id"], c["kind"]) for c in changes]
    want = {"new": (False, True), "retired": (True, False), "reanchored": (True, True), "text": (True, True)}      # kind -> (in v1_ids, in the list)
    for i, k in pairs:
        if k not in want: return "unknown kind %s for %s" % (k, i)
        if (i in j["v1_ids"], i in ids) != want[k]: return "the %s entry for %s contradicts v1_ids or the list" % (k, i)
    for label, seq in (("v1_ids", j["v1_ids"]), ("list ids", ids), ("changes (id, kind)", pairs)):
        twice = sorted(str(x) for x, n in collections.Counter(seq).items() if n > 1)
        if twice: return "duplicates in %s: %s" % (label, " ".join(twice))
    unknown = sorted(i for i in set(ids) - set(j["v1_ids"]) if (i, "new") not in pairs)
    if unknown: return "these list ids are not in v1_ids and have no new entry: " + " ".join(unknown)
    gone = sorted(i for i in set(j["v1_ids"]) - set(ids) if (i, "retired") not in pairs)
    if gone: return "these v1_ids are not in the list and have no retired entry: " + " ".join(gone)
    return None


def load_change_record():
    """CHANGE_RECORD.json beside MUTANTS.json, or None when there is none. A record that does not belong to this list stops the runner."""
    p = os.path.join(HERE, "CHANGE_RECORD.json")
    if not os.path.lexists(p): return None
    try:
        with open(p, encoding="utf-8") as fh: j = json.load(fh)
    except (OSError, ValueError) as e:
        sys.exit("STOP: CHANGE_RECORD.json cannot be read: %s" % " ".join(str(e).split()))
    if not isinstance(j, dict) or not isinstance(j.get("v1_ids"), list) or not j["v1_ids"] or not all(isinstance(x, str) for x in j["v1_ids"]):
        sys.exit("STOP: CHANGE_RECORD.json must be a JSON object with a non-empty list of strings v1_ids")
    if j.get("v2_sha256") != LIST_SHA:
        sys.exit("STOP: CHANGE_RECORD.json v2_sha256 %s is not the sha256 of MUTANTS.json (%s)" % (j.get("v2_sha256"), LIST_SHA))
    why = record_problem(j, [m["id"] for m in RAW])
    if why: sys.exit("STOP: CHANGE_RECORD.json " + why)
    return j


CHANGES = load_change_record()
IDS = [m["id"] for m in RAW]
assert len(set(IDS)) == len(IDS), "duplicate mutant ids"
BY_ID = dict((m["id"], m) for m in RAW)
ONLY = [x for x in os.environ.get("CK_ONLY_IDS", "").replace(",", " ").split() if x]   # a SUBSET re-run (survivors after a test was added): the summary says so and the bar is not judged
if ONLY:
    assert set(ONLY) <= set(IDS), "unknown id in CK_ONLY_IDS"
    IDS = list(dict.fromkeys(ONLY))                 # the order given: mutants with no record first, then the unclear ones
FILES = sorted({e["file"] for m in RAW for e in m["edits"]})
PATHS = dict((f, os.path.join(ROOT, f)) for f in FILES if f in ALLOWED)


def problems_of(m):
    """Why a mutant cannot be used (None when it can). Edits apply in order, each anchor must match exactly once in the text as edited so far."""
    if m.get("area") not in AREAS + [OTHER]: return "unknown area %r" % m.get("area")
    if not m.get("edits"): return "mutant has no edits"
    for e in m["edits"]:
        if e["file"] not in ALLOWED: return "file %r is not an H12 production file" % e["file"]
        if not os.path.isfile(os.path.join(ROOT, e["file"])): return "file %r is missing in the checkout" % e["file"]
    return None


def apply_edits(origs, edits):
    cur = dict(origs); touched = []
    if not edits: raise AnchorError("mutant has no edits")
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
    if name == "test_frames":                      # the only suite that reads the app revision; no other suite gets SEP_GIT_DIR from here
        if not APP_GIT: return {"status": "INVALID_INFRA", "reason": "CK_APP_GIT is not set", "failing": [], "total": 0, "passed": 0}
        env["SEP_GIT_DIR"] = APP_GIT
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
            r = run_suite(n, lf, limit or max(LIMIT, SUITE_LIMITS.get(n, 0)))
            if r["status"] == "INVALID_INFRA":                      # one more try; the second result stands, the first is kept
                first = r; r = run_suite(n, lf, limit or max(LIMIT, SUITE_LIMITS.get(n, 0))); r["infra_rerun_of"] = first["reason"]
                res.setdefault("infra_reruns", []).append({"suite": n, "first": first["reason"]})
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
    """git status --short, ignoring the results directory when it lies inside the checkout (H10: a pathspec exclude, because git shows an
    untracked parent folder, not the file inside it) and untracked __pycache__ paths."""
    cmd = ["git", "status", "--short"]
    rel = os.path.relpath(RESULTS, ROOT)
    if not rel.startswith(".."): cmd += ["--", ".", ":(exclude)" + rel]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return "\n".join(l for l in (r.stdout + r.stderr).splitlines() if not (l.startswith("??") and "__pycache__" in l)).strip()


def git_sha():
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip()


def stamp():
    """What ties a result to one CI run and one tree (OD7.5: the baseline must be of the SAME run)."""
    return {"git_sha": git_sha(), "run_id": os.environ.get("GITHUB_RUN_ID", ""), "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT", "")}


def run_inputs():
    """sha256 of the list this runner loaded and of the three production files (raw bytes). Call it only while nothing is mutated; None: the file is missing."""
    out = {"MUTANTS.json": LIST_SHA}
    for f in sorted(ALLOWED):
        try:
            with open(os.path.join(ROOT, f), "rb") as fh: out[f] = hashlib.sha256(fh.read()).hexdigest()
        except FileNotFoundError:
            out[f] = None
    return out


def groovy_ok(path):
    """True when the Groovy file parses (GroovyShell.parse with the Gradle jars); None when it cannot be tried (no jars or no java)."""
    jars = os.environ.get("GROOVY_JARS", "")
    if not jars or not os.path.isdir(jars): return None
    java = os.path.join(os.environ["JAVA_HOME"], "bin", "java") if os.environ.get("JAVA_HOME") else "java"
    drv = tempfile.NamedTemporaryFile("w", suffix=".groovy", delete=False)
    drv.write("def f = new File(args[0]); try { new GroovyShell().parse(f); println 'OK' } catch (Throwable t) { println 'ERR ' + t.message.take(300); System.exit(2) }\n"); drv.close()
    try:
        r = subprocess.run([java, "-cp", os.pathsep.join([os.path.join(jars, "*"), os.path.join(jars, "plugins", "*")]), "groovy.ui.GroovyMain", drv.name, path],
                           capture_output=True, text=True, timeout=300)
        return r.returncode == 0 and "OK" in r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        os.unlink(drv.name)


# ---------------------------------------------------------------- planning
def cost(mid):
    return 5.0 + 3.0 * len(stage1_for(BY_ID[mid]))        # relative only; hangs are not modelled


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
        for key, text in mutated.items():
            if key.endswith(".gradle") and not compile_error:
                ok = groovy_ok(PATHS[key])
                if ok is False: compile_error = "%s does not parse" % key
        if compile_error:
            rec["stage1"] = {"status": "INVALID_COMPILE", "reason": compile_error, "failing": [], "total": 0, "suites": {}}
        else:
            rec["stage1"] = run_suites(stage1_for(m), "%s-r%d-stage1" % (mid, run_no))
            s1 = rec["stage1"]
            real1 = s1["status"] == "FAILED" and any(f[1] != "(unnamed case)" and not is_string_search(f[0], f[1]) for f in s1["failing"])
            if s1["status"] in ("PASSED", "FAILED") and not real1:    # a string-search-only failure must not hide a real kill of another suite
                rec["stage2"] = run_suites([s for s in FULL if s not in stage1_for(m)], "%s-r%d-stage2" % (mid, run_no))
    finally:
        for key in mutated: write(PATHS[key], origs[key])
        for key, h in hashes.items(): assert sha(read(PATHS[key])) == h, "file %s not restored after %s" % (key, mid)
    rec["seconds"] = int(time.time() - t0)
    rec["git_status"] = git_dirty()
    rec.update(stamp())
    return rec


def kind_of(rec):
    """killed / string_only / survived / unclear for ONE attempt."""
    runs = [b for b in (rec.get("stage1"), rec.get("stage2")) if b]
    if rec.get("error"): return "unclear"
    if any(b["status"] in ("HANG", "INVALID_INFRA", "INVALID_COMPILE") for b in runs): return "unclear"
    failing = [f for b in runs for f in b["failing"]]
    named = [f for f in failing if f[1] != "(unnamed case)"]
    if failing and not named: return "unclear"                  # OD7.5: a kill needs a NAMED check
    if named:
        return "killed" if any(not is_string_search(s, n) for s, n in named) else "string_only"
    return "survived" if rec.get("stage2") and rec["stage2"]["status"] == "PASSED" else "unclear"


def mode_check(ids=None, groovy=True):
    bad = 0; per = {}; skipped_groovy = 0
    for m in RAW:
        if ids is not None and m["id"] not in ids: continue
        why = problems_of(m); ok = why is None
        if ok:
            try:
                for key, text in apply_edits(load_origs(), m["edits"]).items():
                    if key.endswith(".py"):
                        try: compile(text, key, "exec")
                        except (SyntaxError, ValueError) as e: raise AnchorError("mutated %s does not compile: %s" % (key, e))
                    elif groovy:
                        tmp = tempfile.NamedTemporaryFile("w", suffix=".gradle", delete=False, encoding="utf-8"); tmp.write(text); tmp.close()
                        g = groovy_ok(tmp.name); os.unlink(tmp.name)
                        if g is False: raise AnchorError("mutated %s does not parse (Groovy)" % key)
                        if g is None: skipped_groovy += 1
            except AnchorError as e:
                why, ok = str(e), False
        if not ok: bad += 1; print("FAIL %s: %s" % (m["id"], why))
        per.setdefault(m["area"], [0, 0])[0 if ok else 1] += 1
    print("check: %d mutants, %d failing; per area (ok, failing): %s%s" % (sum(a + b for a, b in per.values()), bad, per,
          ("; the Groovy parse was NOT tried for %d edits (no GROOVY_JARS)" % skipped_groovy) if skipped_groovy else ""))
    return 1 if bad else 0


def mode_baseline():
    os.makedirs(RESULTS, exist_ok=True)
    inputs = run_inputs()
    r = run_suites(FULL, "baseline")
    problems = [] if (r["status"] == "PASSED") else ["status %s %s failing %s" % (r["status"], r["reason"], r["failing"])]
    r["problems"] = problems
    r.update(stamp()); r["run_inputs"] = inputs
    write(os.path.join(RESULTS, "baseline.json"), json.dumps(r, indent=1))
    print("baseline: %s, %d cases in %d suites, %d s, problems: %s" % (r["status"], r["total"], len(r["suites"]), r["seconds"], problems or "none"))
    return 1 if problems else 0


def mode_shard(i, n, dry):
    ids = shard_plan(n)[i]
    if mode_check(set(ids), groovy=False): print("check failed: the run is aborted (OD7.6)"); return 3
    print("shard %d of %d: %d mutants: %s" % (i, n, len(ids), " ".join(ids)), flush=True)
    origs = load_origs(); hashes = dict((k, sha(v)) for k, v in origs.items())
    if dry: print("dry run: all anchors apply; nothing built"); return 0
    os.makedirs(RESULTS, exist_ok=True)
    st = git_dirty()
    if st: print("checkout is not clean before the run:\n" + st); return 1
    # an unmutated pass on THIS machine first: a shard whose environment is broken (no Java, no jars) must not produce kills
    inputs = run_inputs()
    base = run_suites(FULL, "shard-baseline"); base.update(stamp()); base["run_inputs"] = inputs
    write(os.path.join(RESULTS, "shard-baseline.json"), json.dumps(base, indent=1))
    print("shard baseline: %s (%d cases)" % (base["status"], base["total"]), flush=True)
    if base["status"] != "PASSED": print("the unmutated shard baseline did not pass: no mutant is run"); return 1
    out = os.path.join(RESULTS, "shard-%d%s.jsonl" % (i, "" if RUN_NO == 1 else "-run%d" % RUN_NO))
    for mid in ids:
        try:
            rec = attempt(mid, RUN_NO, origs, hashes)
        except AnchorError as e:
            rec = {"id": mid, "area": BY_ID[mid]["area"], "run": RUN_NO, "stage1": None, "stage2": None, "error": str(e), "seconds": 0, "git_status": ""}; rec.update(stamp())
        with open(out, "a") as fh:
            fh.write(json.dumps(rec) + "\n"); fh.flush(); os.fsync(fh.fileno())
        print("%s: %s (%ds)" % (mid, kind_of(rec), rec["seconds"]), flush=True)
        if rec["git_status"]:
            print("git status is not empty after %s, stopping this shard:\n%s" % (mid, rec["git_status"])); return 1
    print("git status after shard:", git_dirty() or "clean")
    return 0


def judge(mid, recs):
    kinds = [kind_of(r) for r in recs]
    # A retry NEVER changes a verdict (owner 2026-12-25: unclear is a red flag, section 8 does not let it become a kill): an unclear first result stays
    # unclear and counts as survived; the retry's own result is kept in `retry_kind` as information. (A mutant with NO first record has only the run-2
    # record: that one is its result, there is nothing to replace.)
    retried = len(kinds) > 1 and kinds[0] == "unclear"; first_kind = kinds[0] if retried else None
    first_reason = ""
    if retried:
        r0 = recs[0]; bs = [b["status"] for b in (r0.get("stage1"), r0.get("stage2")) if b and b["status"] not in ("PASSED", "FAILED")]
        first_reason = r0.get("error") or (bs[0] if bs else "failure without a named case")
    retry_kind = kinds[-1] if retried else None
    row = {"id": mid, "area": BY_ID[mid]["area"], "description": BY_ID[mid]["description"], "expected_effect": BY_ID[mid]["expected_effect"],
           "level": BY_ID[mid].get("level", ""), "retried": retried, "first_kind": first_kind, "first_reason": first_reason, "retry_kind": retry_kind, "runs": len(recs), "kinds": kinds, "verdict": "", "failing": [], "real_failing": [], "gross": False}
    if not recs: row["verdict"] = "missing"; return row
    if retried: row["verdict"] = "unclear"; return row                       # the first result stands: unclear, counts as survived
    if len(set(kinds)) > 1: row["verdict"] = "unclear"; return row          # two runs that disagree
    row["verdict"] = kinds[0]
    fails = sorted({"%s > %s" % tuple(f) for r in recs for b in (r.get("stage1"), r.get("stage2")) if b for f in b["failing"]})
    row["failing"] = fails[:60]
    row["real_failing"] = sorted({"%s > %s" % tuple(f) for r in recs for b in (r.get("stage1"), r.get("stage2")) if b for f in b["failing"]
                                  if not is_string_search(*f)})[:60]
    row["gross"] = len(fails) >= 40            # many failing cases: probably a mutant that breaks the whole program; still a kill, reported
    return row


def bar_ok(share, need=0.9):
    return share >= need - 1e-9              # ONE comparison for every 90 percent bar (the area rows, elsewhere, the projection)


def a_ok(a, v):
    return bar_ok(v["share"])


def edited_file(mid):
    """The base name of the production file a mutant edits (listener, ck_run.py or handoff.py): a listener mutant can only be seen through the
    stub harness in this CI, a renderer mutant through the Python suites, so the owner needs it next to every survivor."""
    return ",".join(sorted(set(e["file"].rsplit("/", 1)[-1] for e in BY_ID[mid]["edits"])))


def bar_of(rows):
    """The bar over these rows -> (counts per area, verdict per area, every critical area met, critical areas with no row, killed share elsewhere)."""
    per = {}
    for r in rows:
        a = per.setdefault(r["area"], dict(total=0, killed=0, string_only=0, survived=0, unclear=0, missing=0, equivalent=0))
        a["total"] += 1; a["equivalent"] += 1 if r["equivalent"] else 0
        a[{"killed": "killed", "string_only": "string_only", "survived": "survived", "unclear": "unclear", "missing": "missing"}[r["verdict"]]] += 1
    assert sum(a["killed"] + a["string_only"] + a["survived"] + a["unclear"] + a["missing"] for a in per.values()) == len(rows), "every mutant must be counted exactly once"
    verdict = {}
    for area, a in per.items():
        non_eq_total = a["total"] - a["equivalent"]
        killed_ne = sum(1 for r in rows if r["area"] == area and r["verdict"] == "killed" and not r["equivalent"])
        need = 1.0 if area in AREAS else 0.9
        # string_only, survived, unclear and missing all count as NOT killed
        share = (killed_ne / non_eq_total) if non_eq_total else 1.0
        verdict[area] = dict(non_equivalent=non_eq_total, killed=killed_ne, share=round(share, 3), bar=need, met=share >= need - 1e-9)
    crit_ok = all(verdict[a]["met"] for a in verdict if a in AREAS) and all(a in per for a in AREAS)
    missing_areas = [a for a in AREAS if a not in per]
    # "elsewhere": everything outside the critical areas together
    oth = [r for r in rows if r["area"] not in AREAS]
    oth_ne = [r for r in oth if not r["equivalent"]]
    oth_share = (sum(1 for r in oth_ne if r["verdict"] == "killed") / len(oth_ne)) if oth_ne else 1.0
    return per, verdict, crit_ok, missing_areas, oth_share


def bar_table(per, verdict):
    md = ["| area | critical | mutants | killed | string_only | survived | unclear | missing | equivalent | killed share of non-equivalent | bar |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for area in AREAS + [OTHER]:
        if area in per:
            a, v = per[area], verdict[area]
            md.append("| %s | %s | %d | %d | %d | %d | %d | %d | %d | %.3f | %.2f %s |" % (area, "yes" if area in AREAS else "no", a["total"], a["killed"], a["string_only"], a["survived"],
                      a["unclear"], a["missing"], a["equivalent"], v["share"], v["bar"] if area in AREAS else 0.9, "MET" if (v["met"] if area in AREAS else a_ok(a, v)) else "NOT MET"))
    return md


def mode_summarize(d, outdir, cls_path):
    outdir = outdir or d; os.makedirs(outdir, exist_ok=True)
    bases = sorted(glob.glob(os.path.join(d, "**", "baseline.json"), recursive=True))
    baseline_ok, why_base = True, []
    if len(bases) < 2: baseline_ok = False; why_base.append("fewer than two baseline.json files found (%d)" % len(bases))
    stamps = set()
    seen_inputs = set()                                       # one JSON text per distinct run_inputs; "null" = a baseline without them (a run older than them)
    for b in bases:
        j = json.load(open(b)); seen_inputs.add(json.dumps(j.get("run_inputs"), sort_keys=True))
        if j.get("status") != "PASSED": baseline_ok = False; why_base.append("%s: status %s" % (b, j.get("status")))
        stamps.add((j.get("git_sha"), j.get("run_id"), j.get("run_attempt")))
    red_shards = []
    for sb in sorted(glob.glob(os.path.join(d, "**", "shard-baseline.json"), recursive=True)):
        j = json.load(open(sb)); seen_inputs.add(json.dumps(j.get("run_inputs"), sort_keys=True))
        if j.get("status") != "PASSED": red_shards.append(os.path.relpath(sb, d))     # that shard ran NO mutant: its mutants have no record (missing) and are retried
        stamps.add((j.get("git_sha"), j.get("run_id"), j.get("run_attempt")))
    recs = {}
    for f in sorted(glob.glob(os.path.join(d, "**", "shard-*.jsonl"), recursive=True)):
        for line in read(f).splitlines():
            if line.strip():
                r = json.loads(line); recs.setdefault(r["id"], {})[r.get("run", 1)] = r
    if cls_path and not os.path.isfile(cls_path): print("the classification file %s does not exist" % cls_path); return 2
    inputs = json.loads(next(iter(seen_inputs))) if len(seen_inputs) == 1 else None      # what the run recorded; never read from the checkout that summarizes
    if isinstance(inputs, dict) and inputs.get("MUTANTS.json") != LIST_SHA:              # the list only: the production files are never compared with this checkout
        print("this run recorded MUTANTS.json %s, not the list being summarized (%s)" % (inputs.get("MUTANTS.json"), LIST_SHA)); return 2
    cls, cls_given, cls_warns = {}, False, []
    if cls_path:
        try: cls = json.load(open(cls_path, encoding="utf-8"))
        except ValueError as e: print("the classification file %s is not valid JSON: %s" % (cls_path, e)); return 2
        if not isinstance(cls, dict): print("the classification file %s must hold a JSON object (mutant id -> entry), not a %s" % (cls_path, type(cls).__name__)); return 2
        given = cls.pop("_run_inputs", None)              # the reserved key: not a mutant id
        if len(seen_inputs) > 1: print("the classification file %s cannot be checked: the baselines of this run disagree on run_inputs" % cls_path); return 2
        if inputs is None: print("the classification file %s cannot be checked: this run recorded no run_inputs" % cls_path); return 2
        if given != inputs:
            diff = "no _run_inputs key" if given is None else "_run_inputs is not a JSON object" if not isinstance(given, dict) else "differs for: " + " ".join(sorted(k for k in set(given) | set(inputs) if given.get(k) != inputs.get(k)))
            print("the classification file %s does not belong to this run (%s)" % (cls_path, diff)); return 2
        cls_given = True                                  # a file was given and read (an empty object {} counts)
        stray = sorted(k for k in cls if k not in BY_ID)
        if stray: cls_warns.append("classification ids that match no mutant: " + " ".join(stray))
        odd = []
        for k in sorted(cls):
            c = cls[k]
            if not isinstance(c, dict): odd.append("%s (entry is not a JSON object)" % k); continue
            if "equivalent" in c and not isinstance(c["equivalent"], bool): odd.append("%s (equivalent is not a JSON boolean)" % k)
            if "examined_by" in c and not (isinstance(c["examined_by"], str) and c["examined_by"].strip()): odd.append("%s (examined_by is not a non-empty string)" % k)
            if "argument" in c and not isinstance(c["argument"], str): odd.append("%s (argument is not a string)" % k)
        if odd: cls_warns.append("classification entries with a malformed field (they do not count as equivalent): " + "; ".join(odd))
        for w in cls_warns: print("WARNING: " + w)
    for r_ in [x for k in recs.values() for x in k.values()]: stamps.add((r_.get("git_sha"), r_.get("run_id"), r_.get("run_attempt")))
    invalid_run = len(stamps) != 1
    if invalid_run: baseline_ok = False; why_base.append("RUN INVALID: results come from different trees, runs or attempts (a UI re-run does this; start a new run): %s" % sorted(map(str, stamps)))
    if len(seen_inputs) > 1:
        invalid_run = True; baseline_ok = False; why_base.append("RUN INVALID: the baselines disagree on the sha256 of MUTANTS.json or of the production files (run_inputs): %s" % " / ".join(sorted(seen_inputs)))
    rows = [judge(mid, [recs.get(mid, {})[k] for k in sorted(recs.get(mid, {}))]) for mid in IDS]
    if not baseline_ok:      # OD7.5: without a passing baseline of the same run nothing counts as a kill
        for r in rows:
            if r["verdict"] in ("killed", "string_only"): r["verdict"] = "unclear"; r["kinds"] = r["kinds"] + ["no passing baseline"]
    for r in rows:
        c = cls.get(r["id"])
        if not isinstance(c, dict): c = None             # a missing or malformed entry (warned about above)
        # Owner 2026-12-25 (later): NO mutant leaves the bar because the designer argued it equivalent. Each one needs an INDIVIDUAL examination by the owner or by an
        # agent, recorded in the entry as `examined_by` (who) next to `equivalent: true` (a real JSON true) and a non-empty `argument`. An argued-but-unexamined entry stays in the bar.
        r["claimed_equivalent"] = bool(c and c.get("equivalent") is True and isinstance(c.get("argument"), str) and c["argument"].strip())
        r["examined"] = bool(c and isinstance(c.get("examined_by"), str) and c["examined_by"].strip())
        # Owner 2026-12-25: a KILLED mutant never leaves the bar. A test failed on it, so the difference IS observable and the designer's argument is contradicted by evidence
        # (it is listed below for the owner to check). Only a mutant that was NOT killed (survived, unclear, string_only, missing) can leave the denominator, and only with the written argument.
        r["equivalent"] = r["claimed_equivalent"] and r["examined"] and r["verdict"] != "killed"
        r["classification"] = c
    per, verdict, crit_ok, missing_areas, oth_share = bar_of(rows)
    lv = {}
    for r in rows:
        a = lv.setdefault(r["level"] or "?", {"mutants": 0, "killed": 0, "not_killed": []})
        a["mutants"] += 1
        if r["verdict"] == "killed": a["killed"] += 1
        else: a["not_killed"].append(r["id"])
    summary = {"invalid_run": invalid_run, "red_shard_baselines": red_shards, "subset_run": bool(ONLY), "per_level": lv, "baseline_passed": baseline_ok, "per_area": per, "bar": verdict, "critical_bar_met": crit_ok, "elsewhere_share": round(oth_share, 3),
               "elsewhere_bar_met": bar_ok(oth_share), "classification_given": cls_given, "rows": rows}
    if cls_given: summary["classification_warnings"] = cls_warns
    if inputs is not None: summary["run_inputs"] = inputs
    if CHANGES:
        v1 = set(CHANGES["v1_ids"]); retired = [x for x in CHANGES["v1_ids"] if x not in BY_ID]     # BY_ID, not IDS: a subset run retires nothing
        per1, verdict1, crit1, missing1, oth1 = bar_of([r for r in rows if r["id"] in v1])
        summary["bar_v1"] = {"v1_sha256": CHANGES["v1_sha256"], "mutants": sum(a["total"] for a in per1.values()), "retired": retired, "per_area": per1, "bar": verdict1, "critical_bar_met": crit1,
                             "elsewhere_share": round(oth1, 3), "elsewhere_bar_met": bar_ok(oth1)}
    write(os.path.join(outdir, "summary.json"), json.dumps(summary, indent=1))
    md = ["# H12 mutation results", "",
          "Baselines of the same run and tree (two in the baseline job, one per shard): **%s**%s" % ("PASSED" if baseline_ok else "NOT PASSED, missing or mixed: NO KILL COUNTS", "" if baseline_ok else " (OD7.5): " + "; ".join(why_base)), "",
          "A kill counts only when a real (non string-search) case failed. `string_only`, `survived`, `unclear` (timeouts, infrastructure, compile, disagreeing runs) and `missing` count as NOT killed. "
          "Equivalence needs a written argument from the designer (OD7.8) AND an individual examination by the owner or an agent (`examined_by`; owner 2026-12-25): an argued but unexamined mutant stays in the bar; %s." % ("a classification file was read" if cls_given else "no classification file was given: every mutant counts as non-equivalent"), "",
          ] + bar_table(per, verdict)
    if cls_warns: md[2:2] = ["**WARNING: " + w + "**" for w in cls_warns] + [""]
    if missing_areas: md += ["", "**Critical areas with NO mutant (the bar cannot be met): %s**" % ", ".join(missing_areas)]
    if red_shards: md += ["", "Shards whose own unmutated baseline was red (they ran no mutant; their mutants are missing and are retried): " + ", ".join(red_shards)]
    if ONLY: md += ["", "**SUBSET RUN (CK_ONLY_IDS, %d mutants): the bar is NOT judged by this summary.**" % len(IDS)]
    md += ["", "## By the level at which the designer says the difference first shows (kill map)", "", "| level | mutants | killed | not killed |", "|---|---|---|---|"]
    for k in sorted(lv): md.append("| %s | %d | %d | %s |" % (k, lv[k]["mutants"], lv[k]["killed"], " ".join(lv[k]["not_killed"]) or "-"))
    md += ["", "Critical areas: every non-equivalent mutant killed: **%s**. Elsewhere (all non-critical together): killed share %.3f, bar 0.90: **%s**." % (
        "MET" if crit_ok else "NOT MET", oth_share, "MET" if summary["elsewhere_bar_met"] else "NOT MET"), "",
        ] + ([] if not CHANGES else ["## The bar over the ids of list v1 (%d still in the list; the table and line above are over all mutants)" % summary["bar_v1"]["mutants"], "",
             "Retired ids of list v1, not counted here: %s." % (" ".join(retired) or "none"), ""] + bar_table(per1, verdict1) +
            (["", "**Critical areas with NO v1 mutant (the bar cannot be met): %s**" % ", ".join(missing1)] if missing1 else []) +
            ["", "v1 ids, critical areas: every non-equivalent mutant killed: **%s**. Elsewhere: killed share %.3f, bar 0.90: **%s**." % (
                "MET" if crit1 else "NOT MET", oth1, "MET" if bar_ok(oth1) else "NOT MET"), ""]) + [
        "## Mutants that are not killed (the designer classifies these, never the coordinator)", "", "| id | area | edited file | level | verdict | retry (information only) | description | expected effect | designer's equivalence argument | individual examination (owner or agent) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["verdict"] != "killed":
            c = r["classification"] or {}
            md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (r["id"], r["area"], edited_file(r["id"]), r["level"], r["verdict"], r.get("retry_kind") or "-", r["description"].replace("|", "/"), r["expected_effect"].replace("|", "/"),
                      str(c.get("argument", "-")).replace("|", "/")[:300], ("examined by %s: leaves the bar" % str(c.get("examined_by"))[:60]) if r["equivalent"] else "ARGUED, NOT EXAMINED: stays in the bar" if r["claimed_equivalent"] else "-"))
    odd = [r["id"] for r in rows if r["verdict"] == "killed" and r["claimed_equivalent"]]
    if odd: md += ["", "**Killed mutants that the designer called equivalent (the kill stands and they are NOT removed from the bar; the argument is contradicted, check it): %s**" % " ".join(odd)]
    md += ["", "## Kills (all)", "", "| id | area | level | gross | failing real cases (up to 5) |", "|---|---|---|---|---|"]
    for r in rows:
        if r["verdict"] == "killed":
            md.append("| %s | %s | %s | %s | %s |" % (r["id"], r["area"], r["level"], "yes" if r["gross"] else "", "; ".join(r["real_failing"][:5]).replace("|", "/")))
    write(os.path.join(outdir, "summary.md"), "\n".join(md) + "\n")
    print(json.dumps({"baseline_passed": baseline_ok, "critical_bar_met": crit_ok, "elsewhere_bar_met": summary["elsewhere_bar_met"],
                      "per_area": dict((k, v["killed"]) for k, v in per.items())}))
    return 0


def mode_triage(d, outdir, final=False, cls_path=None):
    """The decision tree of the CI run (automatic part): reads the results so far, decides what the next automatic wave is, classifies the
    survivors by the level the designer gave them, and projects the bar (A; B per mutant with the designer's file; the runner's own B and C for information; C was rejected). NOTHING here rules on A, B or C or on
    equivalence: those are the owner's.
      T0  a baseline red or missing, or results of mixed trees, runs or attempts: no kill counts; no retry, no projection
      T1  mutants with no record (a shard lost, or a shard whose own baseline was red): retry
      T2  unclear (timeout, infrastructure, compile, unnamed failure): a red flag. It COUNTS AS SURVIVED and the verdict never changes (owner 2026-12-25).
          One diagnostic retry (wave 2) is run for information only: its result is shown next to the mutant (retry_kind), nothing is decided by it.
      T3  killed by a real case          T4  string_only: only a text pin notices it
      T5  survived, split by the level the designer gave (report, files, driver)
      T6  projection of the bar. OWNER RULING 2026-12-25: A (the bar as written), with B applied PER MUTANT to survivors the blind designer argues are unobservable
          (column BM, needs `--classification FILE`). LATER RULING the same day: no mutant is removed because of the designer's argument alone; each needs an INDIVIDUAL
          examination by the owner or an agent (`examined_by` in its entry), and a killed mutant is never removed. `summarize --classification` uses the same rule. C REJECTED. The runner's own B (every driver-level survivor dropped, no argument) and C (driver-level mutants move to the 90 percent group)
          are printed as information only and labelled so. A later manual run: `triage RESULTS --final --out NEWDIR --classification FILE`."""
    rc = mode_summarize(d, outdir, cls_path)       # the CI triage has no classification yet (the designer writes it after the run); a later `triage --classification F` passes the designer's file
    if rc: return rc                               # e.g. the classification file does not exist: summarize wrote no summary.json, never read an old one
    sj = json.load(open(os.path.join(outdir or d, "summary.json")))
    rows = sj["rows"]
    t0_ok = sj["baseline_passed"] and not sj["invalid_run"]
    retry = ([r["id"] for r in rows if r["verdict"] == "missing"] + [r["id"] for r in rows if r["verdict"] == "unclear" and not r.get("retried")]) if (t0_ok and not final) else []
    groups = {"killed": [], "string_only": [], "survived_report_files": [], "survived_driver": [], "survived_no_level": [], "unclear_after_retry": [], "missing_after_retry": [], "to_retry": list(retry), "void": []}
    for r in rows:
        v = r["verdict"]; ids = None
        if not t0_ok: ids = "void"
        elif v == "killed": ids = "killed"
        elif v == "string_only": ids = "string_only"
        elif v == "survived": ids = "survived_driver" if r["level"] == "driver" else "survived_report_files" if r["level"] in ("report", "files") else "survived_no_level"
        elif r["id"] in retry: ids = None                              # listed under to_retry (never in the final pass)
        elif v == "unclear": ids = "unclear_after_retry"
        else: ids = "missing_after_retry"
        if ids: groups[ids].append(r["id"])
    assert sum(len(v) for v in groups.values()) == len(rows), "every mutant must land in exactly one group"
    have_levels = all(r["level"] in ("report", "files", "driver") for r in rows)
    def proj(kind):
        out_ = {}
        crit = [r for r in rows if r["area"] in AREAS]
        for area in AREAS:
            ar = [r for r in crit if r["area"] == area]
            if kind == "C": ar = [r for r in ar if r["level"] != "driver"]
            if kind == "B": ar = [r for r in ar if not (r["level"] == "driver" and r["verdict"] == "survived")]
            if kind == "BM": ar = [r for r in ar if not r["equivalent"]]    # the owner's B (2026-12-25): only a mutant with a written designer argument leaves, mutant by mutant, at any level
            k = sum(1 for r in ar if r["verdict"] == "killed")
            out_[area] = {"mutants": len(ar), "killed": k, "met": (k == len(ar)) if ar else True, "empty": not ar, "before": sum(1 for r in crit if r["area"] == area)}
        oth = [r for r in rows if r["area"] not in AREAS] + ([r for r in crit if r["level"] == "driver"] if kind == "C" else [])
        if kind == "B": oth = [r for r in oth if not (r["level"] == "driver" and r["verdict"] == "survived")]
        if kind == "BM": oth = [r for r in oth if not r["equivalent"]]
        ok = sum(1 for r in oth if r["verdict"] == "killed"); out_["elsewhere"] = {"mutants": len(oth), "killed": ok, "met": bar_ok(ok / len(oth)) if oth else True, "empty": not oth,
                                                                                 "before": sum(1 for r in rows if r["area"] not in AREAS)}
        # an area that has NO mutant at all under A is NOT met (the bar cannot be shown); an area emptied by the B or C filter is vacuously met
        for area in AREAS:                         # an area with NO mutant in the whole list can never be shown to meet the bar (A, B and C alike)
            if not any(r["area"] == area for r in rows): out_[area]["met"] = False; out_[area]["no_mutant"] = True
        if kind == "A":
            for area in AREAS:
                if out_[area]["empty"]: out_[area]["met"] = False
        out_["all_met"] = all(v["met"] for k, v in out_.items() if k != "all_met")
        return out_
    # A and BM use no level; only the runner's own B and C (which filter by level) need the levels. BM = the owner's B, mutant by mutant: needs the designer's written arguments.
    kinds = ["A"] + (["B", "C"] if have_levels else []) + (["BM"] if sj["classification_given"] else [])
    pj = {k: proj(k) for k in kinds} if t0_ok else {}
    removed_eq = [r for r in rows if r["equivalent"]]
    argued_only = [r["id"] for r in rows if r["claimed_equivalent"] and not r["examined"] and r["verdict"] != "killed"]   # argued by the designer, NOT examined: they stay in the bar
    tri = {"t0_ok": t0_ok, "invalid_run": sj["invalid_run"], "levels_present": have_levels, "retry_ids": retry, "groups": groups, "projection": pj}
    write(os.path.join(outdir or d, "triage.json"), json.dumps(tri, indent=1))
    md = ["", "# Decision tree result (automatic part; it rules on nothing: A, B, C and equivalence are the owner's)", "",
          "- T0 baselines, trees and attempts: **%s**" % ("ok" if t0_ok else "NOT ok: no kill counts, no retry, no projection" + (" (RUN INVALID: start a new run, never use Re-run)" if sj["invalid_run"] else ""))]
    if t0_ok and final: md.append("- FINAL pass: no further wave. Mutants with no record or unclear after the retry would need a NEW run (listed below).")
    elif t0_ok: md.append("- T1/T2 next automatic wave: **%s**" % (("%d mutants missing or unclear, one retry for information (an unclear verdict is never changed by it): %s" % (len(retry), " ".join(retry))) if retry else "none (nothing missing or unclear that has not been retried)"))
    titles = (("killed", "T3 killed"), ("string_only", "T4 only a text pin notices it (a behavioural check may be missing; owner decides)"),
              ("survived_report_files", "T5 survived, level report or files"), ("survived_driver", "T5 survived, level driver"),
              ("survived_no_level", "T5 survived, NO level given (the designer must give one)"), ("unclear_after_retry", "UNCLEAR (a red flag; counts as survived; the retry result is information only, see the table)"),
              ("missing_after_retry", "no record after the retry"), ("void", "void (T0 not ok)"))
    for k, t in titles:
        md.append("- %s: **%d** %s" % (t, len(groups[k]), (" ".join(groups[k]) if groups[k] and k != "killed" else "")))
    if not have_levels: md += ["", "**Levels are missing on some mutants: the runner's own B and C columns (which filter by level) are NOT given; A and BM use no level.**"]
    if pj:
        md += ["", "Projection of the bar. The owner's ruling of 2026-12-25 is: A (the bar as written), with B applied PER MUTANT to survivors the blind designer argues are unobservable (column BM, which needs the designer's written arguments: `triage --classification FILE`); C is REJECTED. "
               "OWNER RULING (later on 2026-12-25): NO mutant leaves the bar because the designer argued it equivalent. A mutant leaves only after an INDIVIDUAL examination by the owner or by an agent, recorded as `examined_by` in its classification entry, next to `equivalent: true` and a written argument; a killed mutant never leaves, whatever is written. "
               "BM (and the `bar` block of `summarize --classification`, which uses the same rule) therefore removes %d mutant(s) so far; %d argued but NOT examined mutant(s) stay in the bar. "
               "The columns B and C below are the RUNNER's own versions, kept as information only: B-runner = every driver-level SURVIVOR is dropped with no argument at all (NOT what the owner permits, and not a bound on BM); C-runner = every driver-level mutant moves to the 90 percent group (REJECTED by the owner). "
               "`EMPTIED` = the filter removed every mutant of the area, so the area counts as met with nothing killed (vacuous); read it as 'not shown', never as 'fine'." % (len(removed_eq), len(argued_only)), "",
               "| area | A killed/mutants | B-runner (no argument) | C-runner (rejected) |" + (" BM (owner's B, per mutant) |" if "BM" in pj else " BM (owner's B): no classification file yet |"), "|---|---|---|---|---|"]
        def cell(k, area):
            if k not in pj: return "not given (levels missing)"
            p = pj[k][area]
            if p.get("no_mutant"): return "NO MUTANT IN THE LIST"
            if p["empty"] and k != "A" and p["before"]: return "EMPTIED (0 of %d left: vacuously met, nothing shown)" % p["before"]
            return "%d/%d%s%s" % (p["killed"], p["mutants"], "" if p["met"] else " NOT MET", "" if p["mutants"] == p["before"] else " (%d moved in)" % (p["mutants"] - p["before"]) if p["mutants"] > p["before"] else " (%d of %d left)" % (p["mutants"], p["before"]))
        for area in AREAS + ["elsewhere"]:
            md.append("| %s | %s | %s | %s | %s |" % (area, cell("A", area), cell("B", area), cell("C", area), cell("BM", area) if "BM" in pj else "-"))
        names = {"A": "A", "B": "B-runner", "C": "C-runner (rejected)", "BM": "BM (owner's B)"}
        md += ["", "Bar met under: " + ", ".join("%s %s" % (names[k], "yes" if pj[k]["all_met"] else "no") for k in pj) + ". (An area shown as EMPTIED counts as met without any kill: check the table.)", "",
               "Not killed, by the production file the mutant edits (a listener mutant is seen in this CI only through the stub harness, a renderer or hand-off mutant through the Python suites): " +
               ", ".join("%s %d" % (f, n) for f, n in sorted(collections.Counter(edited_file(r["id"]) for r in rows if r["verdict"] != "killed").items())) + "."]
    open(os.path.join(outdir or d, "summary.md"), "a").write("\n".join(md) + "\n")
    print("\n".join(md))
    n2 = max(1, min(16, (len(retry) + 9) // 10))      # about 10 mutants per leg, at most 16 legs
    go = os.environ.get("GITHUB_OUTPUT")
    if go:
        with open(go, "a") as fh:
            fh.write("retry_ids=%s\nretry_count=%d\nbaseline_ok=%s\nwave2_n=%d\nwave2_matrix=%s\n" % (" ".join(retry), len(retry), "true" if t0_ok else "false", n2, json.dumps({"shard": list(range(n2))})))
    return rc if (t0_ok or not final) else 1


def parse_args(a, valued, flags):
    """-> (options, positionals), or (None, None) after a one-line usage error (the caller returns 2): a valued option with no value, or a flag starting with -- that is not known."""
    opts, pos, i = {}, [], 0
    while i < len(a):
        x = a[i]
        if x in valued:
            if i + 1 >= len(a) or a[i + 1].startswith("--"): print("usage error: %s needs a value" % x); return None, None
            opts[x] = a[i + 1]; i += 2
        elif x in flags: opts[x] = True; i += 1
        elif x.startswith("--"): print("usage error: unknown option %s" % x); return None, None
        else: pos.append(x); i += 1
    return opts, pos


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
    if a[0] in ("triage", "summarize"):
        opts, pos = parse_args(a[1:], ("--out", "--classification"), ("--final",) if a[0] == "triage" else ())
        if opts is None: return 2
        out = os.path.abspath(opts["--out"]) if "--out" in opts else None
        cls = os.path.abspath(opts["--classification"]) if "--classification" in opts else None
        d = os.path.abspath(pos[0]) if pos else RESULTS
        return mode_triage(d, out, "--final" in opts, cls) if a[0] == "triage" else mode_summarize(d, out, cls)
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main())

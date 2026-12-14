#!/usr/bin/env python3
"""Run every toolchain suite and mutation script of a checkout and record the result of each (stdlib only).

usage:
  h10_suites.py run <label> <checkout> <results-dir>     run all suites of <checkout>/sep, write <results-dir>/<label>.json
  h10_suites.py compare <a.json> <b.json>                 print where the two runs differ (exit 1 if any suite differs)

A suite that fails identically on both sides is an environment difference of the CI machine, not a result of the change.
Environment: CK_SUITE_TIMEOUT = seconds per suite (default 1500).
"""
import sys
sys.dont_write_bytecode = True
import json, os, re, subprocess, tempfile

SUITES = [
    "test_h10_round3.py", "test_h10_round3_gaps.py", "test_h10_blind.py", "test_h10_deep.py", "test_ck_names.py", "test_ck_run.py", "test_frames.py",
    "test_ck_diag.py", "test_ck_edit.py", "test_h7_ab.py", "test_h8_blind.py", "test_handoff.py", "test_hook_offline.py",
    "test_redact.py", "test_repo_hygiene.py", "test_role_hook_offline.py", "test_sandbox.py", "test_sb_ws.py", "test_spec_gate.py",
    "test_lint_cases.sh", "leakcheck/test_leakcheck.py", "mutantrole/test_mutantrole.py", "sigsheet/test_sigsheet.py",
    "mutate_h8.py", "mutate_handoff.py", "mutate_sandbox.py",
]
TOTAL = re.compile(r"^(?:TOTAL passed|mutants caught|killed|TOTAL lint cases ok) (\d+) / (\d+)\s*$", re.M)


def run(label, checkout, outdir):
    limit = int(os.environ.get("CK_SUITE_TIMEOUT", "1500"))
    sep = os.path.join(os.path.abspath(checkout), "sep")
    res = {}
    for rel in SUITES:
        path = os.path.join(sep, rel)
        if not os.path.exists(path):
            res[rel] = {"status": "ABSENT"}; continue
        tmp = tempfile.mkdtemp(prefix="suite_")
        env = dict(os.environ, TMPDIR=tmp, PYTHONDONTWRITEBYTECODE="1", SEP_UNDER_TEST=sep)
        cmd = ["bash", path] if rel.endswith(".sh") else [sys.executable, "-B", path]
        try:
            p = subprocess.run(cmd, cwd=os.path.dirname(path), env=env, capture_output=True, text=True, errors="replace", timeout=limit)
            out, rc, status = p.stdout + p.stderr, p.returncode, "RAN"
        except subprocess.TimeoutExpired as e:
            out, rc, status = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), None, "TIMEOUT"
        subprocess.run(["rm", "-rf", tmp], check=False)
        m = TOTAL.findall(out)
        failed = [l[:140] for l in out.splitlines() if l.startswith("FAIL")]
        res[rel] = {"status": status, "exit": rc, "passed": int(m[-1][0]) if m else None, "total": int(m[-1][1]) if m else None,
                    "failed_cases": failed[:40], "tail": out.strip().splitlines()[-3:] if out.strip() else []}
        print("%-34s %s exit=%s %s/%s" % (rel, status, rc, res[rel]["passed"], res[rel]["total"]), flush=True)
    os.makedirs(outdir, exist_ok=True)
    json.dump(res, open(os.path.join(outdir, label + ".json"), "w"), indent=1)
    return 0


def compare(a, b):
    ra, rb = json.load(open(a)), json.load(open(b))
    diff = 0
    print("| suite | %s | %s |\n|---|---|---|" % (os.path.basename(a), os.path.basename(b)))
    for rel in SUITES:
        x, y = ra.get(rel, {}), rb.get(rel, {})
        fx = "%s exit=%s %s/%s" % (x.get("status"), x.get("exit"), x.get("passed"), x.get("total"))
        fy = "%s exit=%s %s/%s" % (y.get("status"), y.get("exit"), y.get("passed"), y.get("total"))
        flag = "" if fx == fy and x.get("failed_cases") == y.get("failed_cases") else "  <- differs"
        diff += bool(flag)
        print("| %s | %s | %s |%s" % (rel, fx, fy, flag))
    return 1 if diff else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 4 and a[0] == "run": sys.exit(run(*a[1:]))
    if len(a) == 3 and a[0] == "compare": sys.exit(compare(*a[1:]))
    sys.exit(__doc__)

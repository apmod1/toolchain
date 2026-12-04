import json, os, sys
sys.path.insert(0, "../scripts/ci/mutation")
import sb17_mutants_norm as N
def b(st, fail=(), td=()): return {"status": st, "failing": list(fail), "teardown": list(td), "tests_run": 10, "exit": 0, "seconds": 1, "limit": 1500, "log": "x"}
def rec(mid, part, run=1, t=None, f=None): return {"id": mid, "part": part, "run": run, "targeted": t, "full": f, "git_status": ""}
S = {}
for mid, part, _, _ in N.ALL:
    S[mid] = [rec(mid, part, 1, None if part == "B" else b("PASSED"), b("PASSED"))]
def put(mid, *recs): S[mid] = list(recs)
put("m01", rec("m01","A",1,b("FAILED",["TearDownKeyStateTest > gates open","KeyLockScopeTest > x"])))        # group 1
put("m02", rec("m02","A",1,b("FAILED",["KeyLockScopeTest > x"])))                                          # group 2
put("m03", rec("m03","A",1,b("PASSED"),b("FAILED",["SomeOtherSuite > y"])))                                # group 3
# m04 stays a survivor (group 4)
put("m05", rec("m05","A",1,b("FAILED",["KeyInspectionGapTest > z"],["KeyInspectionGapTest > z"])))         # failed in teardown (group 2)
put("m15", rec("m15","A",1,b("HANG")))                                                                     # timeout
put("m17", rec("m17","A",1,b("HANG")), )                                                                   # timeout
S["m17"][0]["full"] = b("FAILED", ["SomeOtherSuite > y"])                                                  # with a full re-run
put("m08", rec("m08","A",1,b("FAILED",["KeyLockScopeTest > x"])), rec("m08","A",2,b("PASSED"),b("PASSED"))) # flaky, killed in one run
put("m09", rec("m09","A",1,b("FAILED",["KeyLockScopeTest > x"])), rec("m09","A",2,b("FAILED",["KeyOutputGapTest > q"])))  # flaky mutant killed twice
put("m10", rec("m10","A",1,b("PASSED"),b("PASSED")), rec("m10","A",2,b("PASSED"),b("PASSED")))             # flaky id, survived twice
put("P06_pending_kept_for_new_key", rec("P06_pending_kept_for_new_key","B",1,None,b("FAILED",["PendingAdoptionLeakProbeTest > p"])))  # B group 1
def inv(mid, part, why, reruns=1):
    bb = b("INVALID_INFRA"); bb["reason"] = why; bb["infra_reruns"] = [{"status": "INVALID_INFRA", "reason": why, "log": "x"}] * reruns
    return rec(mid, part, 1, bb)
put("m06", inv("m06","A","non-zero exit code 137 without a failed test"))      # nonzero exit, no failed testcase
put("S01_inspect_creates_key", inv("S01_inspect_creates_key","C","log mentions: HTTP 429"))  # FAILED build with HTTP 429 in the log
put("D04_discard_pending_kept", rec("D04_discard_pending_kept","B",1,None,b("FAILED",["OtherTest > p"])))                           # B group 3
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for i in range(3):
    with open(os.path.join(out, "shard-%d.jsonl" % i), "w") as fh:
        for k, (mid, recs) in enumerate(S.items()):
            if k % 3 == i:
                for r in recs: fh.write(json.dumps(r) + "\n")

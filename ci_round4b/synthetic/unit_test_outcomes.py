import os, sys, tempfile, json
sys.path.insert(0, "../scripts/ci/mutation")
import sb17_ci as c
tmp = os.path.abspath("unit_tmp"); os.makedirs(tmp, exist_ok=True)
c.RESULTS = tmp; c.XMLDIR = os.path.join(tmp, "xml")
def xml(cases):
    os.makedirs(c.XMLDIR, exist_ok=True)
    for f in os.listdir(c.XMLDIR): os.remove(os.path.join(c.XMLDIR, f))
    body = ""
    for cls, name, fail in cases:
        body += '<testcase classname="com.example.%s" name="%s">%s</testcase>' % (cls, name, ('<failure message="m">%s</failure>' % fail) if fail else "")
    open(os.path.join(c.XMLDIR, "TEST-x.xml"), "w").write("<testsuite>%s</testsuite>" % body)
def fake(exit_, log, hung=False):
    lp = os.path.join(tmp, "l.log"); open(lp, "w").write(log)
    c.gradle = lambda tests, name, limit: {"exit": exit_, "hung": hung, "log": log, "seconds": 1, "logpath": lp}
ok = "Task :app:testDebugUnitTest\n"
res = {}
xml([("A", "t1", None)]);                      fake(0, ok);                 res["pass"] = c.build_outcome(None, "x", 9)["status"]
xml([("A", "t1", None)]);                      fake(1, ok);                 res["exit1_no_failed_test"] = c.build_outcome(None, "x", 9)["status"]
xml([("A", "t1", "boom")]);                    fake(1, ok);                 res["failed"] = c.build_outcome(None, "x", 9)["status"]
xml([("A", "t1", "boom")]);                    fake(1, ok + "HTTP 429\n");  res["failed_with_429"] = c.build_outcome(None, "x", 9)["status"]
xml([("A", "t1", None)]);                      fake(1, ok + "java.lang.OutOfMemoryError\n"); res["oom"] = c.build_outcome(None, "x", 9)["status"]
xml([]);                                       fake(1, "Could not resolve x\n"); res["no_xml_resolve"] = c.build_outcome(None, "x", 9)["status"]
xml([("A", "t1", None)]);                      fake(0, ok, hung=True);      res["hang"] = c.build_outcome(None, "x", 9)["status"]
# rerun once: first invalid (429), second FAILED -> kill, reruns recorded
xml([("A", "t1", "boom")]); seq = [ok + "HTTP 429\n", ok]
def seqgradle(tests, name, limit):
    log = seq.pop(0); lp = os.path.join(tmp, "l.log"); open(lp, "w").write(log)
    return {"exit": 1, "hung": False, "log": log, "seconds": 1, "logpath": lp}
c.gradle = seqgradle; r = c.build_checked(None, "x", 9); res["rerun_then_failed"] = (r["status"], len(r["infra_reruns"]))
seq = [ok + "HTTP 429\n", ok + "HTTP 429\n"]; r = c.build_checked(None, "x", 9); res["rerun_still_invalid"] = (r["status"], len(r["infra_reruns"]))
# teardown label
xml([("TearDownKeyStateTest", "body fails", "at X.tearDownKeyState(a.kt)\n at TearDownKeyStateTest.body fails(b.kt)"),
     ("KeyLockScopeTest", "t2", "at ConcurrencyTestKit.tearDownKeyState(a.kt)"),
     ("KeyLockScopeTest", "t3", "plain failure")]); fake(1, ok)
r = c.build_outcome(None, "x", 9); res["teardown_labelled"] = r["teardown"]
print(json.dumps(res, indent=1)); print("HANG_LIMIT", c.HANG_LIMIT)
# baseline with fakes
def base(cases_by_build):
    it = iter(cases_by_build)
    def fb(tests, name, limit):
        cases = next(it)
        return {"status": "PASSED", "exit": 0, "failing": [], "tests_run": len(cases), "seconds": 700 if name.endswith("targeted") else 5, "cases": cases}
    c.build_outcome = fb; return c.mode_baseline()
allc = [(k, "t") for k in c.BASELINE_CLASSES if k != "GapTestOneThenProbeSuite"]
gap = [("PendingAdoptionLeakProbeTest", "p"), ("KeyInspectionGapTest", c.GAP_TEST)]
print("baseline good ->", base([allc, allc, gap]))
print("baseline bad (missing class, wrong holder) ->", base([allc[:-1], allc, gap + [("KeyInspectionGapTest", "other")]]))

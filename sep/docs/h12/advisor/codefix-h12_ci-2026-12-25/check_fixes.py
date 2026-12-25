"""Scratch checks for the h12_ci.py fixes. Run: python3 check_fixes.py"""
import os, sys, json, shutil, subprocess, tempfile, filecmp, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
TT = "/media/temp_storage/h12-check/tt"; RES = TT + "/res"
ENV = dict(os.environ, CK_ROOT=TT + "/tool"); ENV.pop("GITHUB_OUTPUT", None)
W = tempfile.mkdtemp(prefix="cf_", dir=HERE)
FAILS = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  | " + extra) if extra and not cond else "")); 
    if not cond: FAILS.append(name)
def run(script, args, env=ENV):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, script)] + args, env=env, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr
def load(script):
    spec = importlib.util.spec_from_file_location("m_" + script[:-3].replace(".", "_"), os.path.join(HERE, script)); m = importlib.util.module_from_spec(spec)
    os.environ["CK_ROOT"] = TT + "/tool"; spec.loader.exec_module(m); return m
def wj(name, obj):
    p = os.path.join(W, name); open(p, "w").write(obj if isinstance(obj, str) else json.dumps(obj)); return p
F = load("h12_ci.py")
IDS = F.IDS

print("== 1 empty edits")
try: F.apply_edits({"a": "x"}, []); check("apply_edits([]) raises", False)
except F.AnchorError as e: check("apply_edits([]) raises AnchorError", True)
check("problems_of refuses empty edits", F.problems_of({"area": F.OTHER, "edits": []}) is not None)
check("problems_of still refuses unknown area / foreign file", F.problems_of({"area": "zzz", "edits": [{"file": "x"}]}) and F.problems_of({"area": F.OTHER, "edits": [{"file": "nope"}]}))
m0 = F.RAW[0]; o = F.load_origs()
check("a real mutant still applies", bool(F.apply_edits(o, m0["edits"])))
try: F.apply_edits(o, [dict(m0["edits"][0], old="@@no such anchor@@")]); check("bad anchor still refused", False)
except F.AnchorError: check("bad anchor still refused", True)
try: F.apply_edits(o, [dict(m0["edits"][0], new=m0["edits"][0]["old"])]); check("no-change edit still refused", False)
except F.AnchorError: check("no-change edit still refused", True)

print("== 2 classification handling")
rc, out = run("h12_ci.py", ["summarize", RES, "--out", W + "/o_list", "--classification", wj("list.json", "[1,2]")]); check("(a) list -> rc 2 with message", rc == 2 and "must hold a JSON object" in out, out)
rc, out = run("h12_ci.py", ["summarize", RES, "--out", W + "/o_str", "--classification", wj("str.json", '"x"')]); check("(a) string -> rc 2", rc == 2 and "must hold a JSON object" in out, out)
rc, out = run("h12_ci.py", ["summarize", RES, "--out", W + "/o_bad", "--classification", wj("bad.json", "{oops")]); check("invalid JSON -> rc 2", rc == 2 and "not valid JSON" in out, out)
rc, out = run("h12_ci.py", ["summarize", RES, "--out", W + "/o_no", "--classification", W + "/nonexistent.json"]); check("missing file still rc 2", rc == 2 and "does not exist" in out, out)
nk = [r["id"] for r in json.load(open(TT + "/o1/summary.json"))["rows"] if r["verdict"] != "killed"]
kl = [r["id"] for r in json.load(open(TT + "/o1/summary.json"))["rows"] if r["verdict"] == "killed"]
c = {"ghost_one": {"equivalent": True, "argument": "a", "examined_by": "x"},
     nk[0]: {"equivalent": "true", "argument": "a", "examined_by": "agent"},
     nk[1]: {"equivalent": True, "argument": "a", "examined_by": ""},
     nk[2]: {"equivalent": True, "argument": "a", "examined_by": 5},
     nk[3]: {"equivalent": True, "argument": "a", "examined_by": None},
     nk[4]: ["not", "an", "object"],
     nk[5]: {"equivalent": True, "argument": None, "examined_by": "agent"},
     nk[6]: {"equivalent": True, "argument": "good", "examined_by": "agent"}}
rc, out = run("h12_ci.py", ["summarize", RES, "--out", W + "/o_w", "--classification", wj("w.json", c)])
s = json.load(open(W + "/o_w/summary.json")); md = open(W + "/o_w/summary.md").read()
check("(b) unknown ids warned on stdout", "classification ids that match no mutant: ghost_one" in out, out)
check("(b) unknown ids warned in summary.md", "classification ids that match no mutant: ghost_one" in md)
check("(c) malformed entries warned on stdout and in md", all(("%s (" % k) in out and ("%s (" % k) in md for k in nk[:6]), out)
byid = {r["id"]: r for r in s["rows"]}
check("(c) malformed entries do not count as equivalent", not any(byid[k]["equivalent"] for k in nk[:6]))
check("a good entry still leaves the bar", byid[nk[6]]["equivalent"] and not byid[nk[6]]["equivalent"] is None)
check("(c) examined_by null no longer counts as examined", not byid[nk[3]]["examined"])
rc, out = run("h12_ci.py", ["summarize", RES, "--out", W + "/o_e", "--classification", wj("e.json", {})])
check("(d) {} gives classification_given true", json.load(open(W + "/o_e/summary.json"))["classification_given"] is True)
rc, out = run("h12_ci.py", ["triage", RES, "--out", W + "/o_te", "--classification", wj("e.json", {})])
check("(d) triage header with {} has no 'no classification file yet'", "no classification file yet" not in out and "| BM (owner's B, per mutant) |" in out)
rc, out = run("h12_ci.py", ["triage", RES, "--out", W + "/o_tn"])
check("(d) triage without a file still says 'no classification file yet'", "no classification file yet" in out)
check("no warning lines when clean", "WARNING" not in out)

print("== 3 CLI")
for args in (["summarize", RES, "--classification"], ["summarize", RES, "--out"], ["triage", RES, "--out"], ["triage", RES, "--classification"], ["triage", RES, "--final", "--outt", "x"], ["summarize", RES, "--final"], ["triage", RES, "--out", "--final"]):
    rc, out = run("h12_ci.py", args); check("usage error rc 2, one line: " + " ".join(args[2:]), rc == 2 and out.strip().count("\n") == 0 and out.startswith("usage error"), out)
rc, out = run("h12_ci.py", ["triage", RES, "--out", W + "/o_c1", "--final"]); check("workflow call: triage DIR --out X --final works", rc == 0 and os.path.isfile(W + "/o_c1/triage.json"), out[-300:])
rc, out = run("h12_ci.py", ["triage", RES, "--out", W + "/o_c2"]); check("workflow call: triage DIR --out X works", rc == 0)
rc, out = run("h12_ci.py", ["triage", "--out", W + "/o_c3", RES]); check("option before positional works", rc == 0)
rc, out = run("h12_ci.py", ["list"]); check("list still works", rc == 0 and out.strip())
rc, out = run("h12_ci.py", []); check("no args -> doc, rc 2", rc == 2)
rc, out = run("h12_ci.py", ["bogus"]); check("unknown command -> rc 2", rc == 2)

print("== 4 shared bar helper")
check("bar_ok(0.9) and tolerance", F.bar_ok(0.9) and F.bar_ok(0.9 - 1e-12) and not F.bar_ok(0.89))
check("a_ok agrees with bar_ok", F.a_ok(None, {"share": 0.9 - 1e-12}) == F.bar_ok(0.9 - 1e-12))
src = open(os.path.join(HERE, "h12_ci.py")).read()
check("no raw '>= 0.9' left", ">= 0.9)" not in src and ">= 0.9," not in src and ">= 0.9 " not in src.replace(">= 0.9 - 1e-9", ""))

print("== 5 proj / EMPTIED")
# synthetic: remove every record of one critical area (those mutants become 'missing', not killed) and mark them all examined-equivalent
area = F.AREAS[0]; gone = [m["id"] for m in F.RAW if m["area"] == area]
rd = W + "/res_gone"; shutil.copytree(RES, rd)
for dp, dn, fn in os.walk(rd):
    for f in fn:
        if f.startswith("shard-") and f.endswith(".jsonl"):
            p = os.path.join(dp, f); keep = [l for l in open(p) if l.strip() and json.loads(l)["id"] not in gone]; open(p, "w").write("".join(keep))
cc = {i: {"equivalent": True, "argument": "a", "examined_by": "agent"} for i in gone}
rc, out = run("h12_ci.py", ["triage", rd, "--out", W + "/o_gone", "--classification", wj("gone.json", cc)])
tj = json.load(open(W + "/o_gone/triage.json"))["projection"]
row = [l for l in out.splitlines() if l.startswith("| %s |" % area)][0]
check("area emptied by examined equivalence: EMPTIED shown under BM, flag no_mutant absent", "EMPTIED (0 of %d left" % len(gone) in row.split("|")[5] and not tj["BM"][area].get("no_mutant"), row)
check("same area under A is 0 killed and NOT MET (not hidden)", "NOT MET" in row.split("|")[2])
# the same area with the removal NOT examined stays in the bar: no EMPTIED
cc2 = {i: {"equivalent": True, "argument": "a"} for i in gone}
rc, out = run("h12_ci.py", ["triage", rd, "--out", W + "/o_gone2", "--classification", wj("gone2.json", cc2)])
row2 = [l for l in out.splitlines() if l.startswith("| %s |" % area)][0]
check("argued but unexamined: no EMPTIED, stays in bar", "EMPTIED" not in row2.split("|")[5], row2)
# an area with no mutant in the list at all -> no_mutant
rm = W + "/mut_tool"; os.makedirs(rm)
shutil.copy(os.path.join(HERE, "h12_ci.py"), rm); J = [m for m in json.load(open(os.path.join(HERE, "MUTANTS.json"))) if m["area"] != area]; json.dump(J, open(rm + "/MUTANTS.json", "w"))
rdd = W + "/res_nomut"; shutil.copytree(RES, rdd)
p = subprocess.run([sys.executable, "-I", rm + "/h12_ci.py", "triage", rdd, "--out", W + "/o_nomut"], env=ENV, capture_output=True, text=True)
row3 = [l for l in p.stdout.splitlines() if l.startswith("| %s |" % area)][0]
check("area with no mutant at all: NO MUTANT IN THE LIST, not EMPTIED", "NO MUTANT IN THE LIST" in row3 and "EMPTIED" not in row3, row3)
# moved in / left texts under C and B
rc, out = run("h12_ci.py", ["triage", RES, "--out", W + "/o_cb"]); el = [l for l in out.splitlines() if l.startswith("| elsewhere |")][0]
sj = json.load(open(W + "/o_cb/summary.json")); crit_drv = sum(1 for r in sj["rows"] if r["area"] in F.AREAS and r["level"] == "driver"); oth = sum(1 for r in sj["rows"] if r["area"] not in F.AREAS)
check("elsewhere under C says (N moved in) with N = driver-level critical mutants", "(%d moved in)" % crit_drv in el.split("|")[4], el)
check("elsewhere before = non-critical count", json.load(open(W + "/o_cb/triage.json"))["projection"]["C"]["elsewhere"]["before"] == oth)

print("== CI path identical (no classification), original vs fixed")
for cmd in ("triage", "summarize"):
    outs = {}
    for tag, script in (("orig", "h12_ci.orig.py"), ("fixed", "h12_ci.py")):
        od = W + "/ci_%s_%s" % (cmd, tag); gh = W + "/gh_%s_%s.txt" % (cmd, tag)
        rc, out = run(script, [cmd, RES, "--out", od], dict(ENV, GITHUB_OUTPUT=gh)); outs[tag] = (rc, out.replace(od, "OD"), open(gh).read() if os.path.exists(gh) else "")
    same_out = outs["orig"] == outs["fixed"]
    names = ["summary.json", "summary.md"] + (["triage.json"] if cmd == "triage" else [])
    for n in names:
        a = open(W + "/ci_%s_orig/%s" % (cmd, n)).read(); b = open(W + "/ci_%s_fixed/%s" % (cmd, n)).read(); check("%s: %s byte-identical" % (cmd, n), a == b)
    check("%s: rc, stdout and GITHUB_OUTPUT identical" % cmd, same_out)
shutil.rmtree(W)
print("\nFAILED: %s" % FAILS if FAILS else "\nALL CHECKS PASSED")
sys.exit(1 if FAILS else 0)

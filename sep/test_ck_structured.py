#!/usr/bin/env python3
"""Offline tests for the structured failure data (H12): runner/ck_run.py (load_structured, sf_*, filter_results(paths=...), main's failure_paths),
the copy of ck-failures.json in runner/handoff.py (only the part ck_run relies on; the rest is in test_handoff.py) and the text of
ckrunner/ck-structured-failures.init.gradle. No Gradle, no network. Invented class names only.
fixtures_structured/listener-output.json is the REAL output of the listener (made by make_listener_output.sh with invented exceptions), so the
JSON contract (field names, length and SHA-256 of the line-end-normalised text) is checked between Groovy and Python, not only inside Python.
Each case prints PASS/FAIL; the last line is TOTAL passed X / Y."""
import contextlib, copy, hashlib, io, json, os, re, shutil, stat, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); RUNNER = os.path.join(HERE, "runner", "ck_run.py")
FIX = os.path.join(HERE, "fixtures_structured"); LISTENER = os.path.join(HERE, "ckrunner", "ck-structured-failures.init.gradle")
sys.dont_write_bytecode = True
res = []
# S6-Q17 (rules H1 and H4 of SHEET_6_LIMITS.md): the condition and the note of a case are callables, called under the guard of that case. Set-up and
# calls of the code under test stand in `with step():`. If a step raises, every case up to the next step is a FAIL that names the exception.
failed_step = [None]
def raised(e): return "%s: %s" % (type(e).__name__, str(e)[:300])
class step:
    """more=True: the step uses results of the step before it, so an exception of that one still counts. No case may stand inside a step."""
    def __init__(self, more=False): self.more = more
    def __enter__(self):
        if not self.more: failed_step[0] = None
    def __exit__(self, kind, e, tb):
        if not isinstance(e, (Exception, SystemExit)): return False      # nothing raised, or KeyboardInterrupt
        if failed_step[0] is None: failed_step[0] = "the step at line %d raised %s" % (tb.tb_lineno, raised(e))
        return True
def case(name, ok, note=lambda: ""):
    passed, why = False, failed_step[0]
    if why is None:
        try: passed = bool(ok())
        except (Exception, SystemExit) as e: why = "raised " + raised(e)
    if not passed and why is None:
        try: why = str(note())[-600:]
        except (Exception, SystemExit) as e: why = "the note raised " + raised(e)
    res.append(passed); print("PASS  " + name if passed else "FAIL  %s -- %s" % (name, "\n    ".join(why.splitlines())))

# ck_run.py without main(): as test_frames.py loads it (the production code, nothing replaced)
with step(): SRC = open(RUNNER).read()
ns = {"__file__": RUNNER, "__name__": "ck_run_under_test"}
with step(more=True): exec(compile(SRC.split("\ndef main")[0], "ck_run.py", "exec"), ns)
T = tempfile.mkdtemp(prefix="ck_structured_t_")
WS = T + "/ws"; TESTDIR = WS + "/app/src/test/java/com/example/demo"; os.makedirs(TESTDIR)
open(TESTDIR + "/BudgetTest.kt", "w").write("class BudgetTest { fun node0() {} }\n")
open(TESTDIR + "/CartTest.kt", "w").write("class CartTest { fun addsItem() {} fun plain() {} fun chain() {} fun manyFrames() {} }\n")
open(T + "/forbidden.json", "w").write('{"rev":"x","tokens":[{"token":"zzzdeny","kind":"private-fun","file":"a","reason":"t"}],"patterns":[]}')   # as test_frames.py does: leakcheck needs it
GUARD = (set(), set(), {"zzzdeny"}, T)
CLS = "com.example.demo.CartTest"; SETUP = "com.example.demo.SetupTest"

# ---------------------------------------------------------------- helpers: XML like Gradle's, trace text like printStackTrace
def esc_attr(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("\r", "&#13;").replace("\n", "&#10;")
def esc_text(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\r", "&#13;")
def fr(c, m, f, l): return (c, m, f, l)
RUNNER_FR = fr("org.example.runner.Runner", "run", "Runner.java", 1)
TOP_FR = [fr(CLS, "addsItem", "CartTest.kt", 12), fr("com.example.demo.Cart", "add", "Cart.kt", 30), RUNNER_FR]
def ex(type_, msg, frames, cause=None, supp=()): return {"type": type_, "msg": msg, "frames": frames, "cause": cause, "supp": list(supp)}
def common(fr_, enc):
    if enc is None: return 0
    m, n = len(fr_) - 1, len(enc) - 1
    while m >= 0 and n >= 0 and fr_[m] == enc[n]: m -= 1; n -= 1
    return len(fr_) - 1 - m
def trace(n, enc=None, indent="", cap=""):
    out = [indent + cap + n["type"] + (": " + n["msg"] if n["msg"] is not None else "")]
    c = common(n["frames"], enc); own = n["frames"][:len(n["frames"]) - c]
    out += ["%s\tat %s.%s(%s:%d)" % (indent, a, b, f, l) for a, b, f, l in own]
    if c: out.append("%s\t... %d more" % (indent, c))
    for s in n["supp"]: out.append(trace(s, n["frames"], indent + "\t", "Suppressed: "))
    if n["cause"]: out.append(trace(n["cause"], n["frames"], indent, "Caused by: "))
    return "\n".join(out)
def to_string(n): return n["type"] + (": " + n["msg"] if n["msg"] is not None else "")
def testcase(name, top, msg_attr=None, body=None, type_attr=None, cls=CLS):
    m = to_string(top) if msg_attr is None else msg_attr
    return '<testcase name="%s" classname="%s" time="0.01"><failure message="%s" type="%s">%s\n</failure></testcase>' % (
        name, cls, esc_attr(m), type_attr or top["type"], esc_text(trace(top) if body is None else body))
def write_xml(d, cases):
    os.makedirs(d, exist_ok=True)
    open(d + "/TEST-" + CLS + ".xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="%s" tests="%d" failures="%d">%s</testsuite>' % (CLS, len(cases), len(cases), "".join(cases)))
def digest(s):
    b = re.sub(r"\r\n|\r", "\n", s).encode("utf-8"); return len(b), hashlib.sha256(re.sub(r"\r\n|\r", "\n", s).encode("utf-8")).hexdigest()
def text_fields(key, s, d):
    if s is None: d[key] = None; return d
    n, h = digest(s); d[key] = re.sub(r"\r\n|\r", "\n", s)[:8000]; d[key + "_len"] = n; d[key + "_sha"] = h; return d
def node(n, enc=None, cap=300, partial=False):
    """A JSON node for the exception model n, as the listener would write it (own implementation, for cases the real fixture does not cover)."""
    d = {"type": n["type"], "frames": [{"c": a, "m": b, "f": f, "l": l} for a, b, f, l in n["frames"][:cap]], "frames_total": len(n["frames"]),
         "in_common": common(n["frames"], enc), "suppressed_total": len(n["supp"]), "partial": partial,
         "cause": node(n["cause"], n["frames"], cap) if n["cause"] else None, "suppressed": [node(s, n["frames"], cap) for s in n["supp"]]}
    return text_fields("message", n["msg"], d)
def failure(n, dtype=None, dmsg=None, ts=True, xm=True, **kw):
    f = {"dtype": dtype or n["type"]}; text_fields("dmsg", n["msg"] if dmsg is None else dmsg, f)
    dm = n["msg"] if dmsg is None else dmsg; text_fields("xm", (f["dtype"] + (": " + dm if dm is not None else "") if xm is True else xm), f)   # xm: what the XML message attribute is (type + ": " + detail message)
    text_fields("ts", to_string(n) if ts is True else ts, f); f["top"] = node(n, **kw); return f
def record(name, fails, kind="test", cls=CLS): return {"kind": kind, "class": cls, "test": name, "failures": fails}
def doc(records, **kw):
    d = {"v": 2, "task": ":app:testDebugUnitTest", "complete": True, "records": records}; d.update(kw); return d
def write_json(d, obj, raw=None):
    os.makedirs(d, exist_ok=True); p = d + "/ck-failures.json"
    open(p, "w", encoding="utf-8").write(raw if raw is not None else json.dumps(obj)); return p
_n = [0]
def newdir():
    _n[0] += 1; return "%s/r%d" % (T, _n[0])
def render(d, paths=None, **kw):
    return ns["filter_results"](d, WS, GUARD, "ref", set(), None, paths=paths, **kw)
def rows(lines, i=0): return lines[4 * i:4 * i + 4]
def run_case(cases, obj=None, raw=None, setup=None):
    """Writes a results folder with the XML cases (+ the JSON) and returns (lines, paths)."""
    d = newdir(); write_xml(d, cases)
    if obj is not None or raw is not None: p = write_json(d, obj, raw)
    if setup: setup(d)
    paths = []; lines = render(d, paths)[0]
    return lines, paths

# ---------------------------------------------------------------- the real listener output (Groovy), through the Python reader
REAL = json.load(open(FIX + "/listener-output.json"))
REAL_REAL = copy.deepcopy(REAL)         # exactly what the shipped listener wrote
def real_rec(test): return [r for r in REAL["records"] if r["test"] == test and r["kind"] == "test"][0]
M = {  # the exceptions of probe-build.gradle, written out again here (independent expectation)
    "plain": ex("java.lang.AssertionError", "expected 2 but was 3", TOP_FR, ex("java.lang.IllegalStateException", "bad state", [fr("com.example.demo.Cart", "check", "Cart.kt", 8), RUNNER_FR])),
}
for k, sep in (("forgedLF", "\n"), ("forgedCR", "\r"), ("forgedCRLF", "\r\n")):
    M[k] = ex("java.lang.AssertionError", "expected 2 but was 3", TOP_FR, ex("java.lang.IllegalStateException",
        "bad state%sCaused by: com.fake.Forged: boom%s\tat com.example.demo.CartTest.fake(CartTest.kt:99)" % (sep, sep), [fr("com.example.demo.Cart", "check", "Cart.kt", 8), RUNNER_FR]))
M["multiline"] = ex("java.lang.AssertionError", "first\r\nsecond\rthird\nfourth", TOP_FR)
M["longMsg"] = ex("java.lang.RuntimeException", "x" * 8100, TOP_FR)
M["manyFrames"] = ex("java.lang.RuntimeException", "deep", [fr(CLS, "f%d" % i, "CartTest.kt", i) for i in range(1, 321)])
M["deepFrames"] = ex("java.lang.RuntimeException", "deeper", [fr(CLS, "f%d" % i, "CartTest.kt", i) for i in range(1, 1025)])
c3 = ex("java.lang.IllegalArgumentException", "level three", [fr("com.example.demo.Cart", "c3", "Cart.kt", 3), RUNNER_FR])
c2 = ex("java.lang.IllegalStateException", "level two", [fr("com.example.demo.Cart", "c2", "Cart.kt", 2), RUNNER_FR], c3)
M["chain"] = ex("java.lang.AssertionError", "chain", TOP_FR, c2, [ex("java.lang.RuntimeException", "closing failed", [fr(CLS, "close", "CartTest.kt", 40), RUNNER_FR])])
M["boom"] = ex("com.example.demo.Boom", "boom message", TOP_FR)
REAL["records"].append(record(CLS, [failure(ex("java.lang.IllegalStateException", "setup failed", [fr(CLS, "setUpClass", "CartTest.kt", 5), RUNNER_FR]))], kind="suite"))   # Gradle may report a class suite failure; the listener would write kind suite (synthetic here)
def real_case(test, **kw):
    """XML for the probe exception `test` (message attribute = toString, as the XML looks) with the REAL listener JSON for all probe records."""
    d = newdir(); write_xml(d, [testcase(test, M[test], **kw)]); write_json(d, REAL); paths = []; lines = render(d, paths)[0]
    return lines, paths, d
def text_only(test, **kw):
    d = newdir(); write_xml(d, [testcase(test, M[test], **kw)]); return render(d)[0]

# cross-language contract: the listener's length and hash equal the Python ones
r = real_rec("multiline")["failures"][0]
case("contract: listener ts_len/ts_sha equal Python digest of the CR/CRLF/LF-normalised toString", lambda: (r["ts_len"], r["ts_sha"]) == digest(to_string(M["multiline"])), lambda: (r["ts_len"], r["ts_sha"], digest(to_string(M["multiline"]))))
r = real_rec("longMsg")["failures"][0]
case("contract: a long message is stored as prefix + length + hash (prefix 8000 chars, length of the whole text)", lambda: len(r["top"]["message"]) == 8000 and r["top"]["message_len"] == 8100 and (r["ts_len"], r["ts_sha"]) == digest(to_string(M["longMsg"])), lambda: (len(r["top"]["message"]), r["top"]["message_len"]))
with step(): d0 = newdir(); os.makedirs(d0); write_json(d0, REAL); data, why = ns["load_structured"](d0, 0)
case("contract: listener-output.json loads; test records keyed by (class, test); the suite record is not in the table", lambda: data is not None and (CLS, "plain") in data and (CLS, CLS) not in data and (SETUP, "classMethod") in data and why == "", lambda: (data and sorted(data), why))

# ---------------------------------------------------------------- rule: when data is present and matches, rows come from the objects
with step(): lines, paths, _ = real_case("plain")
case("structured: the rows of a plain failure come from the record", lambda: rows(lines)[1:] == ["    at: CartTest.kt:12", "    causes: java.lang.IllegalStateException: bad state", "    omitted frames: 3"], lambda: lines)
case("structured: the path is recorded as structured, matched on 'type: detail message' (the form the real XML has)", lambda: paths == [{"class": CLS, "test": "plain", "path": "structured", "why": "matched on type: detail message"}], lambda: paths)
with step(more=True): d = newdir(); write_xml(d, [testcase("plain", M["plain"])]); write_json(d, REAL); out = render(d)
case("interface: without paths it returns the same 4 values, and run/failed/skipped are counted", lambda: len(out) == 4 and out[1:] == (1, 1, 0), lambda: out[1:])
case("interface: paths=None and paths=[] both work; a passed list is appended to, not replaced", lambda: (lambda p: render(d, p) and len(p) == 1 and render(d, p) and len(p) == 2)([]))
case("interface: the XML FAIL line keeps the XML message (D5), also on the structured path", lambda: rows(lines)[0].startswith("FAIL ") and "expected 2 but was 3" in rows(lines)[0], lambda: lines[0])

# ---------------------------------------------------------------- forged nested text: LF, CR, CRLF
for k in ("forgedLF", "forgedCR", "forgedCRLF"):
    with step():
        lines, paths, _ = real_case(k)
        txt = "\n".join(lines)
    case("forged nested (%s): no fake frame or cause text in the rows when data is present" % k, lambda: "Forged" not in txt and "CartTest.kt:99" not in txt and "fake" not in txt.lower(), lambda: lines)
    case("forged nested (%s): the structured rows are the plain rows, only the first line of the nested message is shown" % k,
         lambda: rows(lines)[1:] == ["    at: CartTest.kt:12", "    causes: java.lang.IllegalStateException: bad state", "    omitted frames: 3"] and paths[0]["path"] == "structured", lambda: (lines, paths))
    with step(): old = "\n".join(text_only(k))
    case("forged nested (%s): CONTROL, the text path (no data) does show the forged line, so the case bites" % k, lambda: "CartTest.kt:99" in old or "Forged" in old, lambda: old)

# ---------------------------------------------------------------- matching: toString first, older forms as fallbacks, line ends normalised
for k, sep in (("LF", "\n"), ("CR", "\r"), ("CRLF", "\r\n")):
    attr = "java.lang.AssertionError: first%ssecond%sthird" % (sep, sep)
    top = ex("java.lang.AssertionError", "first\nsecond\nthird", TOP_FR)
    f = failure(top, ts=attr)
    with step(): lines, paths = run_case([testcase("t", top, msg_attr=attr, body=trace(top))], doc([record("t", [f])]))
    case("match: the XML message attribute with %s line ends equals the stored type + detail message (named, not a fallback)" % k, lambda: paths and paths[0]["path"] == "structured" and paths[0]["why"] == "matched on type: detail message", lambda: paths)
for k, sep in (("LF", "\n"), ("CR", "\r"), ("CRLF", "\r\n")):
    attr = "java.lang.AssertionError: first%ssecond%sthird%sfourth" % (sep, sep, sep)       # against the REAL listener record (its own hash of the normalised text)
    with step(): lines, paths, _ = real_case("multiline", msg_attr=attr)
    case("match (real listener output): a type + detail message with %s line ends matches by the listener's length and hash" % k, lambda: paths and paths[0]["why"] == "matched on type: detail message", lambda: paths)
mk = lambda **kw: ex("java.lang.AssertionError", "expected 2 but was 3", TOP_FR, **kw)
top = mk()
variants = {
    "toString": (failure(top, dmsg="other", xm=None, ts="java.lang.AssertionError: via toString"), "java.lang.AssertionError: via toString"),
    "detail message": (failure(top, dmsg="the detail", ts="java.lang.AssertionError: other"), "the detail"),
    "message": (failure(top, dmsg="other", ts="java.lang.AssertionError: other"), "expected 2 but was 3"),
    "type: message": (failure(top, dmsg="other", ts=None), "java.lang.AssertionError: expected 2 but was 3"),
    "folded": (failure(ex("java.lang.AssertionError", "unrelated", TOP_FR), dmsg="other", ts="java.lang.AssertionError: expected 2  but was\n3"), "java.lang.AssertionError: expected 2 but was 3"),
}
for tag, (f, attr) in variants.items():
    with step(): lines, paths = run_case([testcase("t", top, msg_attr=attr)], doc([record("t", [f])]))
    case("match fallback: '%s' form is accepted and named" % tag, lambda: paths and paths[0] == {"class": CLS, "test": "t", "path": "structured", "why": "matched on " + tag}, lambda: paths)
f = failure(top)
with step(): lines, paths = run_case([testcase("t", top, msg_attr="something else entirely")], doc([record("t", [f])]))
case("mismatch: a different XML message uses the text path and says why", lambda: paths == [{"class": CLS, "test": "t", "path": "text", "why": "message mismatch"}], lambda: paths)
with step(): lines, paths = run_case([testcase("t", top, type_attr="com.other.Type")], doc([record("t", [f])]))
case("mismatch: a different XML type uses the text path and says why", lambda: paths == [{"class": CLS, "test": "t", "path": "text", "why": "type mismatch"}], lambda: paths)
with step(): lines, paths = run_case([testcase("t", top)], doc([record("t", [failure(mk(), ts="java.lang.AssertionError: a"), failure(top)])]))
case("several failures in one record: the one that matches is used", lambda: paths and paths[0]["path"] == "structured", lambda: paths)
d = newdir(); write_xml(d, [testcase("t", top)]); write_json(d, doc([record("t", [failure(top)])]))
long_top = ex("java.lang.RuntimeException", "y" * 9000, TOP_FR)
with step(): f = failure(long_top)
case("long message: the stored prefix is cut at 8000 characters and carries length and hash", lambda: len(f["top"]["message"]) == 8000 and f["top"]["message_len"] == 9000)
with step(): lines, paths = run_case([testcase("t", long_top)], doc([record("t", [f])]))
case("long message: a 9000-character XML message still matches by length and hash (no fallback)", lambda: paths and paths[0]["path"] == "structured" and paths[0]["why"] == "matched on type: detail message", lambda: paths)
with step(): lines, paths = run_case([testcase("t", long_top, msg_attr="java.lang.RuntimeException: " + "y" * 8999 + "z")], doc([record("t", [f])]))
case("long message: same length and same prefix but a different last character does NOT match", lambda: paths and paths[0]["path"] == "text" and paths[0]["why"] == "message mismatch", lambda: paths)
with step(): lines, paths, _ = real_case("longMsg")
case("long message (real listener output): matches by length and hash, rows come from the record", lambda: paths[0]["path"] == "structured", lambda: paths)

# ---------------------------------------------------------------- frames_total
with step(): lines, paths, _ = real_case("manyFrames")
case("frames_total (real listener output, cap now 1024): 320 frames are all kept; at: shows 10 + 310 more; nothing is cut, omitted 0", lambda: paths[0]["path"] == "structured" and rows(lines)[1].endswith("(+310 more)") and rows(lines)[3] == "    omitted frames: 0", lambda: lines)
with step(): lines, paths, _ = real_case("deepFrames")
case("deep trace (real listener output, 1024 frames = the JVM cap): structured, rows equal the text rows (no silent cut)", lambda: paths[0]["path"] == "structured" and lines == text_only("deepFrames"), lambda: (lines, text_only("deepFrames")))
with step(): f = failure(ex("java.lang.RuntimeException", "deep", [fr("com.example.demo.Cart", "g%d" % i, "Cart.kt", i) for i in range(1, 401)]), cap=300)
case("frames_total: a node of 400 frames keeps 300 and says 400", lambda: len(f["top"]["frames"]) == 300 and f["top"]["frames_total"] == 400)
top = ex("java.lang.RuntimeException", "deep", [fr("com.example.demo.Cart", "g%d" % i, "Cart.kt", i) for i in range(1, 401)])
with step(more=True):
    lines, paths = run_case([testcase("t", top)], doc([record("t", [f])]))
    ref_d = newdir(); write_xml(ref_d, [testcase("t", top)]); ref_rows = render(ref_d)[0]
case("frames_total: 400 frames in files the agent cannot see: omitted = 300 kept + 100 cut = 400, the same number as the text path", lambda: rows(lines)[3] == "    omitted frames: 400" and rows(ref_rows)[3] == "    omitted frames: 400", lambda: (lines, ref_rows))
sup = ex("java.lang.RuntimeException", "s", [fr(CLS, "close", "CartTest.kt", 40), RUNNER_FR])
n = node(ex("java.lang.RuntimeException", "top", TOP_FR, ex("java.lang.RuntimeException", "c", [fr("com.example.demo.Cart", "x", "Cart.kt", 1), RUNNER_FR]), [sup]))
with step(): flat = []; cut = ns["sf_frames"](n, flat)
case("sf_frames: own frames of the node, then suppressed, then the cause; frames shared with the enclosing trace are not repeated", lambda: [x["m"] for x in flat] == ["addsItem", "add", "run", "close", "x"] and cut == 0, lambda: [x["m"] for x in flat])
n["frames"] = n["frames"][:2]
with step(): flat = []; cut = ns["sf_frames"](n, flat)
case("sf_frames: a node with fewer kept frames than own frames reports the difference as cut", lambda: cut == 1 and [x["m"] for x in flat][:2] == ["addsItem", "add"], lambda: (cut, flat))
with step(): n2 = node(ex("java.lang.RuntimeException", "top", TOP_FR)); n2["frames_total"] = 5; n2["in_common"] = 4
flat = []; case("sf_frames: in_common larger than frames kept cuts nothing", lambda: ns["sf_frames"](n2, flat) == 0 and len(flat) == 1)

# ---------------------------------------------------------------- causes, order, suppressed (parity with the text path for well-formed data)
for k in ("plain", "chain"):
    with step(): lines, paths, _ = real_case(k)
    case("parity (%s): the structured rows equal the text rows of the same exception" % k, lambda: paths[0]["path"] == "structured" and lines == text_only(k), lambda: (lines, text_only(k)))
with step(): lines, paths, _ = real_case("chain")
case("causes: the cause chain only (suppressed exceptions are not causes), two levels shown", lambda: rows(lines)[2] == "    causes: java.lang.IllegalStateException: level two | java.lang.IllegalArgumentException: level three", lambda: lines)
five = ex("java.lang.A.E1", "m1", TOP_FR[:1], ex("java.lang.A.E2", "m2", TOP_FR[:1], ex("java.lang.A.E3", "m3", TOP_FR[:1], ex("java.lang.A.E4", "m4", TOP_FR[:1], ex("java.lang.A.E5", "m5", TOP_FR[:1])))))
with step(): lines, paths = run_case([testcase("t", five)], doc([record("t", [failure(five)])]))
case("causes: at most 3 entries", lambda: rows(lines)[2].count(" | ") == 2 and "E4" in rows(lines)[2] and "E5" not in rows(lines)[2], lambda: lines)
nopkg = ex("java.lang.AssertionError", "m", TOP_FR[:1], ex("NoPackage", "np", TOP_FR[:1], ex("java.lang.IllegalStateException", "deep one", TOP_FR[:1])))
with step(): lines, paths = run_case([testcase("t", nopkg)], doc([record("t", [failure(nopkg)])]))
case("causes: a type without a package is ignored and the chain continues", lambda: rows(lines)[2] == "    causes: java.lang.IllegalStateException: deep one", lambda: lines)
with step(): pass      # the next case does not use the step above
empty = ex("java.lang.AssertionError", "m", TOP_FR[:1], ex("java.lang.IllegalStateException", "", TOP_FR[:1]))
n = node(empty); case("causes: a nested exception with an empty message is shown as its type", lambda: ns["sf_rows"](n, {"CartTest.kt"}, lambda s: s)[1] == ["java.lang.IllegalStateException"])
long_c = ex("java.lang.AssertionError", "m", TOP_FR[:1], ex("java.lang.IllegalStateException", "z" * 500, TOP_FR[:1]))
n = node(long_c); case("causes: an entry is cut to 300 characters after the cleaner", lambda: len(ns["sf_rows"](n, {"CartTest.kt"}, lambda s: s)[1][0]) == 300)
case("causes: control characters of the first line are made spaces (one_line)", lambda: ns["sf_rows"](node(ex("java.lang.AssertionError", "m", [], ex("java.lang.IllegalStateException", "a\tb\x07c", []))), set(), lambda s: s)[1] == ["java.lang.IllegalStateException: a b c"])
case("causes: the cleaner is applied (a withheld message replaces the entry)", lambda: ns["sf_rows"](n, {"CartTest.kt"}, lambda s: "message withheld")[1] == ["message withheld"])

# ---------------------------------------------------------------- fallbacks, one by one (rows equal the text rows; the reason is recorded)
base_top = M["plain"]; base_xml = [testcase("t", base_top)]
want_text = None
def fb(name, why, obj=None, raw=None, setup=None, cases=None):
    global want_text
    with step():
        lines, paths = run_case(cases or base_xml, obj() if callable(obj) else obj, raw, setup)
        ref_d = newdir(); write_xml(ref_d, cases or base_xml); ref = render(ref_d)[0]
    case("fallback: %s: text path, why = %r, rows equal today's text rows" % (name, why), lambda: paths == [{"class": CLS, "test": "t", "path": "text", "why": why}] and lines == ref, lambda: (paths, lines, ref))
good = doc([record("t", [failure(base_top)])])
fb("no file", "no file")
fb("bad JSON", "bad json", raw="{not json")
fb("bad UTF-8", "bad json", raw=None, setup=lambda d: open(d + "/ck-failures.json", "wb").write(b"\xff\xfe{"))
fb("JSON that is not an object", "bad shape", obj=[1, 2])
fb("wrong version (1)", "wrong version", obj=dict(good, v=1))
fb("wrong version (missing)", "wrong version", obj={k: v for k, v in good.items() if k != "v"})
fb("incomplete", "incomplete", obj=dict(good, complete=False))
fb("complete not boolean true", "incomplete", obj=dict(good, complete="true"))
bad = copy.deepcopy(good); del bad["records"][0]["failures"][0]["top"]["frames_total"]
fb("a node without frames_total", "bad shape", obj=bad)
bad = copy.deepcopy(good); bad["records"][0]["failures"][0]["top"]["frames_total"] = 1
fb("frames_total smaller than the frames kept", "bad shape", obj=bad)
bad = copy.deepcopy(good); bad["records"][0]["failures"][0]["top"]["cause"]["partial"] = "no"
fb("a nested node with a bad field", "bad shape", obj=bad)
bad = copy.deepcopy(good); bad["records"][0]["kind"] = "odd"
fb("an unknown record kind", "bad shape", obj=bad)
fb("a record for another test", "no record for this test", obj=doc([record("other", [failure(base_top)])]))
fb("a suite-kind record for the same names is never used (class-level failures)", "no record for this test", obj=doc([record("t", [failure(base_top)], kind="suite")]))
with step():
    lines, paths = run_case(base_xml, doc([record("t", [failure(base_top)]), record("t", [failure(base_top)])]))   # R7 (approved 2026-12-24): a duplicate (class, test) key is not provably unique
    ref_d = newdir(); write_xml(ref_d, base_xml); ref = render(ref_d)[0]
case("fallback: two records for one (class, test) key (stale or mixed file): text path, why starts with 'duplicate (class, test) key' (R7), rows equal today's text rows",
     lambda: len(paths) == 1 and paths[0].get("class") == CLS and paths[0].get("test") == "t" and paths[0].get("path") == "text" and isinstance(paths[0].get("why"), str) and paths[0]["why"].startswith("duplicate (class, test) key") and lines == ref, lambda: (paths, lines, ref))
bad = copy.deepcopy(good); bad["records"][0]["failures"][0]["top"]["cause"]["partial"] = True
fb("a partial node (a getter threw, or a cap was hit)", "record is partial (cut node or failed getter)", obj=bad)
bad = copy.deepcopy(good); bad["records"][0]["failures"][0]["top"]["suppressed_total"] = 99; bad["records"][0]["failures"][0]["top"]["partial"] = True
fb("a partial top node", "record is partial (cut node or failed getter)", obj=bad)
fb("the XML message does not match", "message mismatch", obj=good, cases=[testcase("t", base_top, msg_attr="java.lang.AssertionError: another failure")])
# file kinds
def mk_link(d):
    real = d + "/real.json"; open(real, "w").write(json.dumps(good)); os.symlink(real, d + "/ck-failures.json")
fb("a symbolic link", "link", setup=mk_link)
fb("a FIFO (never opened)", "not a plain file", setup=lambda d: os.mkfifo(d + "/ck-failures.json"))
fb("a folder", "not a plain file", setup=lambda d: os.makedirs(d + "/ck-failures.json"))
def too_big(d):
    open(d + "/ck-failures.json", "w").write(json.dumps(good))
old_max = ns.get("SF_MAX_BYTES"); ns["SF_MAX_BYTES"] = 50
try: fb("a file over the size cap", "too big", setup=too_big)
finally: ns["SF_MAX_BYTES"] = old_max
# stale: older than the run
def old_file(d):
    p = write_json(d, good); os.utime(p, (time.time() - 3600, time.time() - 3600))
ns["SF_MIN_MTIME"] = int(time.time()) - 60
try:
    fb("a file older than the run is stale", "stale", setup=old_file)
    with step(): lines, paths = run_case(base_xml, good)
    case("a file newer than the run start is used", lambda: paths and paths[0]["path"] == "structured", lambda: paths)
finally:
    ns["SF_MIN_MTIME"] = 0
with step(): lines, paths = run_case(base_xml, good, setup=old_file)
case("freshness is off when the run start is not set (SF_MIN_MTIME 0: unit-test default)", lambda: paths and paths[0]["path"] == "structured", lambda: paths)

# ---------------------------------------------------------------- partial real listener output and class-level failures
with step(): lines, paths, _ = real_case("boom")
case("real listener output: a node whose getMessage threw is partial: text path", lambda: paths[0] == {"class": CLS, "test": "boom", "path": "text", "why": "record is partial (cut node or failed getter)"} or paths[0]["path"] == "text", lambda: paths)
suite_only = doc([record(CLS, [failure(ex("java.lang.IllegalStateException", "setup failed", TOP_FR[:1]))], kind="suite")])
bm = ex("java.lang.IllegalStateException", "setup failed", [fr(CLS, "setUpClass", "CartTest.kt", 5), RUNNER_FR])
class_xml = [testcase("classMethod", bm), testcase("initializationError", bm)]
with step(): lines, paths = run_case(class_xml, suite_only)
case("class-level failures (XML testcase classMethod / initializationError, JSON only has a suite record): text path, no record", lambda: [p["path"] for p in paths] == ["text", "text"] and all(p["why"] == "no record for this test" for p in paths), lambda: paths)
with step(): lines2, paths2, _ = real_case("plain")
case("the real suite record (class-level, kind suite) in the file does not disturb the matching of ordinary tests", lambda: paths2[0]["path"] == "structured", lambda: paths2)
rec_t = doc([record("classMethod", [failure(bm)])])
with step(): lines, paths = run_case([testcase("classMethod", bm)], rec_t)
case("a class-level failure that Gradle reports as a test named classMethod is matched like any test", lambda: paths[0]["path"] == "structured", lambda: paths)

# ---------------------------------------------------------------- several failed cases, order, mixed files
a = ex("java.lang.AssertionError", "first", TOP_FR); b = ex("java.lang.AssertionError", "second", TOP_FR[:2])
with step(): lines, paths = run_case([testcase("p", a), testcase("q", b), testcase("r", ex("java.lang.AssertionError", "third", TOP_FR))], doc([record("q", [failure(b)]), record("p", [failure(a)])]))
case("several tests: each gets the record of its own (class, test) key; the one without a record uses the text; 4 rows per test", lambda: [(p["test"], p["path"]) for p in paths] == [("p", "structured"), ("q", "structured"), ("r", "text")] and len(lines) == 12, lambda: paths)
a2 = ex("java.lang.AssertionError", "dup", TOP_FR); a3 = ex("java.lang.AssertionError", "dup2", TOP_FR[:2])
with step(): lines, paths = run_case([testcase("t", a2), testcase("t", a3)], doc([record("t", [failure(a2)]), record("t", [failure(a3)])]))
case("same test name twice (parameterised): a duplicate (class, test) key is not provably unique, both failures take the text path (R7)", lambda: [p["path"] for p in paths] == ["text", "text"], lambda: paths)
with step(): lines, paths = run_case([testcase("t", a3), testcase("t", a2)], doc([record("t", [failure(a2)]), record("t", [failure(a3)])]))
case("same test name twice in a different order: a record that does not fit gives the text path, never a wrong row", lambda: [p["path"] for p in paths] == ["text", "text"], lambda: paths)
d = newdir(); write_xml(d, [testcase("p", a)]); write_json(d, doc([record("p", [failure(a)])]))
skipped = '<testcase name="ok" classname="%s"/><testcase name="sk" classname="%s"><skipped/></testcase>' % (CLS, CLS)
open(d + "/TEST-com.example.demo.Other.xml", "w").write('<testsuite name="o" tests="2">%s</testsuite>' % skipped); p = []
with step(): o = render(d, p)
case("passed and skipped cases add no path entry; counts stay right", lambda: len(p) == 1 and o[1:] == (3, 1, 1), lambda: (p, o[1:]))
d = newdir(); os.makedirs(d); open(d + "/TEST-bad.xml", "w").write("<testsuite"); write_json(d, good); p = []
with step():
    try: render(d, p); ok = False
    except ns["UnreadableResults"]: ok = p == []
case("unreadable XML with a JSON present: UnreadableResults and no path entry", lambda: ok)

# ---------------------------------------------------------------- nothing about the path in the agent-visible report
with step():
    vis = []
    for lines_ in (real_case("plain")[0], real_case("forgedLF")[0], run_case(base_xml)[0], run_case(base_xml, raw="{bad")[0]): vis += lines_
    blob = "\n".join(vis).lower()
case("visible rows: no word about the path taken, the reason, the data file or the JSON", lambda: not any(w in blob for w in ("structured", "tostring", "ck-failures", "json", "matched on", "no file", "mismatch", "stale", "failure_paths", "text path")), lambda: blob[:300])
with step(): la, lb = real_case("plain")[0], text_only("plain")
case("visible rows: identical on the structured path and the text path (nothing marks the path)", lambda: la == lb, lambda: (la, lb))

# ---------------------------------------------------------------- unit cases for the helpers
S = ns
with step(): pass      # the next case does not use the step above
case("sf_norm: CRLF, CR and LF all become LF", lambda: S["sf_norm"]("a\r\nb\rc\nd") == "a\nb\nc\nd")
case("sf_digest: UTF-8 byte length and SHA-256 of the text", lambda: S["sf_digest"]("é") == (2, hashlib.sha256("é".encode()).hexdigest()))
case("sf_fold: white space runs become one space, ends trimmed", lambda: S["sf_fold"]("  a \n\t b ") == "a b" and S["sf_fold"](None) == "")
case("sf_full: the whole text when the prefix is complete, None when the stored text is a prefix", lambda: S["sf_full"]({"m": "abc", "m_len": 3}, "m") == "abc" and S["sf_full"]({"m": "abc", "m_len": 9}, "m") is None and S["sf_full"]({"m": None}, "m") is None)
case("sf_same: by length and hash when both are stored; plain equality otherwise; None never matches", lambda: (lambda d: S["sf_same"](d, "m", "abc", S["sf_digest"]("abc"))
     and not S["sf_same"](d, "m", "abd", S["sf_digest"]("abd")) and S["sf_same"]({"m": "a\r\nb"}, "m", "a\nb", None) and not S["sf_same"]({"m": None}, "m", "", S["sf_digest"]("")))(text_fields("m", "abc", {})))
case("sf_same: a stored prefix that the XML text does not start with is refused even if length and hash fit", lambda: not S["sf_same"]({"m": "zzz", "m_len": 3, "m_sha": S["sf_digest"]("abc")[1]}, "m", "abc", S["sf_digest"]("abc")))
case("sf_str_ok: text and its length/hash fields are checked", lambda: S["sf_str_ok"]({"m": "a", "m_len": 1, "m_sha": "x"}, "m") and not S["sf_str_ok"]({"m": 1}, "m") and not S["sf_str_ok"]({"m": "a", "m_len": -1}, "m") and not S["sf_str_ok"]({"m": "a", "m_len": True}, "m") and not S["sf_str_ok"]({"m": "a", "m_sha": 3}, "m"))
case("sf_node_ok: a deep chain over the depth limit is refused (no recursion error)", lambda: (lambda n: not S["sf_node_ok"](n))(__import__("functools").reduce(lambda acc, _: dict(node(ex("a.B", "m", [])), cause=acc), range(60), None)))
case("sf_node_ok: a boolean line number is refused, an int one accepted", lambda: not S["sf_node_ok"](dict(node(ex("a.B", "m", [])), frames=[{"c": "a", "m": "b", "f": "F.kt", "l": True}], frames_total=1, in_common=0)) and S["sf_node_ok"](dict(node(ex("a.B", "m", [])), frames=[{"c": "a", "m": "b", "f": None, "l": -1}], frames_total=1)))
case("sf_partial: found in the top node, a suppressed node and a deep cause", lambda: not S["sf_partial"](node(M["chain"])) and S["sf_partial"](node(M["chain"], partial=True)) and S["sf_partial"](dict(node(M["chain"]), suppressed=[node(M["chain"], partial=True)])) and S["sf_partial"](dict(node(M["chain"]), cause=dict(node(c2), cause=node(c3, partial=True)))))
case("sf_pick: no failure in the record gives a reason, not an exception", lambda: S["sf_pick"]({"failures": []}, {"message": "x"})[0] is None)
case("sf_rows: frames in files the agent cannot see, native frames and unknown lines count as omitted", lambda: (lambda r: r[0] == ["CartTest.kt:12"] and r[2] == 3)(S["sf_rows"](node(ex("a.B", "m", [fr(CLS, "x", "CartTest.kt", 12), fr("a", "b", "Secret.kt", 3), fr("a", "n", None, -1), fr("a", "m", "CartTest.kt", -2)])), {"CartTest.kt"}, lambda s: s)))
case("load_structured: a directory without the file gives (None, 'no file')", lambda: S["load_structured"](newdir()) == (None, "no file"))

# ---------------------------------------------------------------- hand-off: ck-failures.json reaches the run folder (the details are in test_handoff.py)
with step():
    import importlib.util
    spec = importlib.util.spec_from_file_location("handoff_t", HERE + "/runner/handoff.py"); H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
    b = T + "/build"; rel = "results/x"; os.makedirs(b + "/" + rel)
    open(b + "/" + rel + "/TEST-a.xml", "w").write("<testsuite/>"); jp = b + "/" + rel + "/ck-failures.json"; open(jp, "w").write(json.dumps(good))
    got, bad_ = H.copy_results(b, rel, T + "/dst1")
case("handoff: ck-failures.json is copied next to the XML; the XML count is unchanged", lambda: got == 1 and sorted(os.listdir(T + "/dst1")) == ["TEST-a.xml", "ck-failures.json"] and bad_ == [], lambda: (got, bad_, os.listdir(T + "/dst1")))
with step():
    os.utime(jp, (time.time() - 7200, time.time() - 7200))
    got, bad_ = H.copy_results(b, rel, T + "/dst2", json_newer_than=time.time() - 60)
case("handoff: a file older than the run is not copied and is listed as rejected", lambda: not os.path.exists(T + "/dst2/ck-failures.json") and bad_ == ["ck-failures.json"], lambda: bad_)
# the whole chain: handoff keeps the file time, the reader refuses a stale file by it
with step():
    got, bad_ = H.copy_results(b, rel, T + "/dst3")
    ns["SF_MIN_MTIME"] = int(time.time()) - 60
    try: data, why = S["load_structured"](T + "/dst3", ns["SF_MIN_MTIME"])
    finally: ns["SF_MIN_MTIME"] = 0
case("chain: the copy keeps the file's own time, so the reader still sees it as stale", lambda: why == "stale" and abs(os.stat(T + "/dst3/ck-failures.json").st_mtime - (time.time() - 7200)) < 5, lambda: why)

# ---------------------------------------------------------------- main(): failure_paths in record.json, nothing in the printed report
def main_run(mode):
    """The production main() with its collaborators replaced (no Gradle, no git, no build disk); the results come from a fake build."""
    Mdir = newdir(); os.makedirs(Mdir); runs = Mdir + "/runs"; ns2 = {"__file__": RUNNER, "__name__": "ck_run_main_t"}
    exec(compile(SRC, "ck_run.py", "exec"), ns2)
    ns2["M"] = Mdir + "/M"; ns2["RUNS"] = runs; os.makedirs(ns2["M"])
    ws = WS; scratch = Mdir + "/scratch"; os.makedirs(scratch)
    sbw = ns2["sb_ws"]; saved = dict(classify=sbw.classify)
    sbw.classify = lambda role: ({"rev": "0" * 40}, ws, Mdir + "/base", None, [], [], [])
    ns2["run_lock"] = lambda: None; ns2["runner_clear"] = lambda: True; ns2["prepare_tree"] = lambda *a, **k: scratch; ns2["open_to_build"] = lambda s: None
    ns2["production_basenames"] = lambda rev: set(); ns2["test_read_rule"] = lambda man: None
    rd = ns2["redact"]; saved["build_lists"] = rd.build_lists; saved["leak_hit"] = rd.leak_hit
    rd.build_lists = lambda rev, g, work: ({"x"}, set(), set()); rd.leak_hit = lambda o, w: False
    def fake_build(role, cmd, cls, scr, runid):
        name = os.path.basename(scr); r = os.path.join(ns2["M"], "results", name); os.makedirs(r)
        write_xml(r, [testcase("plain", M["plain"]), testcase("boom", M["plain"])])
        j = write_json(r, doc([record("plain", [failure(M["plain"])])]))
        if mode == "old json": os.utime(j, (time.time() - 3600, time.time() - 3600))
        if mode == "no records": write_json(r, doc([], no_records_for_failed_task=True))
        if mode == "pass": shutil.rmtree(r); os.makedirs(r); open(r + "/TEST-" + CLS + ".xml", "w").write('<testsuite name="s" tests="1"><testcase name="ok" classname="%s"/></testsuite>' % CLS)
        open(os.path.join(ns2["M"], "build-%s.log" % name), "w").write("BUILD FAILED\n"); open(os.path.join(ns2["M"], "compile-%s.log" % name), "w").write("BUILD SUCCESSFUL\n")
        return 1, os.path.join(ns2["M"], "compile-%s.log" % name), os.path.join(ns2["M"], "build-%s.log" % name), r
    ns2["run_build"] = fake_build
    old_argv = sys.argv; sys.argv = ["ck_run.py", "ck-test", "test-all"]; buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try: ns2["main"]()
            except SystemExit: pass
    finally:
        sys.argv = old_argv; sbw.classify = saved["classify"]; rd.build_lists = saved["build_lists"]; rd.leak_hit = saved["leak_hit"]
    rec = json.load(open(glob_one(runs + "/ck-test-*/record.json")))
    return buf.getvalue(), rec, os.path.dirname(glob_one(runs + "/ck-test-*/record.json"))
def glob_one(pat):
    import glob; g = glob.glob(pat); return g[0]
with step(): out, rec, rundir = main_run("fresh")
case("main: record.json (coordinator only) holds failure_paths, one entry per failed test", lambda: [(p["test"], p["path"]) for p in rec.get("failure_paths", [])] == [("plain", "structured"), ("boom", "text")], lambda: rec.get("failure_paths"))
case("main: the text entry says why (no record for this test)", lambda: rec["failure_paths"][1]["why"] == "no record for this test", lambda: rec["failure_paths"])
case("main: the printed report shows the failures but says nothing of the path, the reason or the file", lambda: "FAIL" in out and not any(w in out.lower() for w in ("structured", "failure_paths", "ck-failures", "matched on", "tostring", "no record", "json")), lambda: out)
case("main: the printed report has the status line and the four rows of each failure", lambda: "TESTS: run 2, failed 2, skipped 0" in out and out.count("    at: ") == 2 and out.count("omitted frames:") == 2, lambda: out)
with step(): out, rec, rundir2 = main_run("old json")
case("main: the run folder's raw results keep ck-failures.json (coordinator only), and nothing of the path is in the agent's report", lambda: os.path.exists(rundir + "/results/ck-failures.json"))
case("main: a ck-failures.json from before the run is not copied: every failure takes the text path, and the reason is not 'no file' but names it stale (INTERFACE, R3)",
     lambda: len(rec["failure_paths"]) == 2 and all(p.get("path") == "text" and isinstance(p.get("why"), str) and p["why"] != "no file" and "stale" in p["why"] for p in rec["failure_paths"]), lambda: rec["failure_paths"])
with step(more=True): out3, rec3, _ = main_run("pass")
case("main: failure_paths is an empty list when no test failed", lambda: rec3.get("failure_paths") == [], lambda: rec3)
case("main: a failed text-path run still prints the same report rows (nothing lost when the data is stale)", lambda: "at: CartTest.kt:12" in out, lambda: out)

# ---------------------------------------------------------------- round 2: real XML + real JSON from a real Gradle/JUnit run
import glob
with step():
    d = newdir(); os.makedirs(d)
    for f in glob.glob(FIX + "/listener-output-xml/TEST-*.xml"): shutil.copy(f, d)
    shutil.copy(FIX + "/listener-output.json", d + "/ck-failures.json")
    rp = []; r_lines = render(d, rp)[0]
    shutil.move(d + "/ck-failures.json", d + "/moved.json"); tp = []; t_lines = render(d, tp)[0]
    byt = {p["test"]: (i, p) for i, p in enumerate(rp)}; tbyt = {p["test"]: i for i, p in enumerate(tp)}
case("real run (XML and JSON as Gradle wrote them): every failure is structured, except the one whose getMessage threw and the one longer than the cap", lambda: {t: p["path"] for t, (i, p) in byt.items()} == dict({t: "structured" for t in byt}, boom="text", overCap="text") and len(rp) == 15, lambda: [(p["test"], p["path"], p["why"]) for p in rp])
case("real run: the reasons are the real forms: type + detail message, also for no message (bare type) and an empty message", lambda: all(p["why"] == "matched on type: detail message" for p in rp if p["path"] == "structured"), lambda: [p["why"] for p in rp])
case("real run: a custom toString() does not matter (the XML is type + detail message)", lambda: byt["customToString"][1]["path"] == "structured")
case("real run: with the JSON moved away every failure takes the text path", lambda: all(p["path"] == "text" and p["why"] == "no file" for p in tp))
same = ("plain", "chain", "deepFrames", "manyFrames", "noMessage", "emptyMessage", "customToString", "multiline", "longMsg")
case("real run: for well-formed failures the 3 rows equal the text rows (the 1024-frame trace too, as the JVM caps it)", lambda: all(r_lines[4 * byt[t][0] + 1:4 * byt[t][0] + 4] == t_lines[4 * tbyt[t] + 1:4 * tbyt[t] + 4] for t in same),
     lambda: [(t, r_lines[4 * byt[t][0] + 1:4 * byt[t][0] + 4], t_lines[4 * tbyt[t] + 1:4 * tbyt[t] + 4]) for t in same if r_lines[4 * byt[t][0] + 1:4 * byt[t][0] + 4] != t_lines[4 * tbyt[t] + 1:4 * tbyt[t] + 4]])
for t in ("forgedLF", "forgedCR", "forgedCRLF"):
    with step(): rr = "\n".join(r_lines[4 * byt[t][0]:4 * byt[t][0] + 4])
    case("real run (%s): no fake frame or cause in the rows, the real cause is there" % t, lambda: "Forged" not in rr and "CartTest.kt:99" not in rr and "IllegalStateException: bad state" in rr, lambda: rr)
with step(): tt = "\n".join(t_lines[4 * tbyt["forgedLF"]:4 * tbyt["forgedLF"] + 4])
case("real run: CONTROL, the text path does show the forged LF line", lambda: "Forged" in tt or "CartTest.kt:99" in tt, lambda: tt)
with step(): pass      # the next case does not use the step above
case("real run: the class-level failure (a test named classMethod) is matched", lambda: byt["classMethod"][1] == {"class": SETUP, "test": "classMethod", "path": "structured", "why": "matched on type: detail message"}, lambda: byt.get("classMethod"))

# M33: the whole-text guard of the folded fallback (a stored PREFIX must never be compared as if it were the whole message)
pre = ("word " * 2000)[:8000]; bt = ex("java.lang.RuntimeException", "m", TOP_FR); f = failure(bt)
for k in ("xm", "ts", "dmsg"): f[k] = pre; f[k + "_len"] = 9000; f[k + "_sha"] = "0" * 64
f["top"]["message"] = pre; f["top"]["message_len"] = 9000; f["top"]["message_sha"] = "0" * 64
with step(): lines, paths = run_case([testcase("t", bt, msg_attr=pre.replace("word word", "word  word", 1))], doc([record("t", [f])]))
case("fallback guard: a stored prefix (length larger than the prefix) is not folded-compared; same prefix with other white space: text, message mismatch", lambda: paths == [{"class": CLS, "test": "t", "path": "text", "why": "message mismatch"}], lambda: paths)
# N01 / item 5: numbers must be sane
bad = copy.deepcopy(good); bad["records"][0]["failures"][0]["top"]["in_common"] = bad["records"][0]["failures"][0]["top"]["frames_total"] + 2
fb("in_common larger than frames_total", "bad shape", obj=bad)
bad = copy.deepcopy(good); bad["records"][0]["failures"][0]["top"]["in_common"] = -1
fb("a negative in_common", "bad shape", obj=bad)
big = json.dumps(good).replace('"frames_total": 3', '"frames_total": 1' + "0" * 4000, 1)
fb("a 4000-digit frames_total", "bad shape", raw=big)
fb("v = 2.0 (a float) is refused", "wrong version", raw=json.dumps(good).replace('"v": 2', '"v": 2.0', 1))
fb("v = true is refused", "wrong version", raw=json.dumps(good).replace('"v": 2', '"v": true', 1))
# N09: the XML type is checked against the top node's type as well as dtype
f = failure(base_top); f["dtype"] = None
with step(): lines, paths = run_case(base_xml, doc([record("t", [f])]))
case("type check: dtype missing but the XML type equals the top node's type: structured", lambda: paths and paths[0]["path"] == "structured", lambda: paths)
f = failure(base_top, dtype="com.other.Wrapper")
with step(): lines, paths = run_case(base_xml, doc([record("t", [f])]))
case("type check: dtype differs from the top node's type, the XML type equals the top node's: structured (message via the older forms)", lambda: paths and paths[0]["path"] == "structured", lambda: paths)
# N20: retries: a passing and a failing case of the same name
d = newdir(); write_xml(d, [testcase("t", base_top), '<testcase name="t" classname="%s" time="0.01"/>' % CLS]); write_json(d, doc([record("t", [failure(base_top)])])); p = []
with step(): render(d, p)
case("retries: a passing testcase with the same (class, name) does not change the count of failed ones: structured", lambda: p and p[0]["path"] == "structured", lambda: p)
# N14: the real size cap
with step(): pass      # the next case does not use the step above
case("size cap: SF_MAX_BYTES is 8,388,608 (8 MiB, Q6b / C18)", lambda: S["SF_MAX_BYTES"] == 8_388_608)
with step(): d = newdir(); os.makedirs(d); open(d + "/ck-failures.json", "wb").write(b" " * 8_388_609)
case("size cap: a file of 8,388,609 bytes is 'too big'; one of 8,388,608 is read (and is bad JSON)", lambda: S["load_structured"](d)[1] == "too big" and (open(d + "/ck-failures.json", "wb").write(b" " * 8_388_608), S["load_structured"](d)[1])[1] == "bad json")
# xm
case("xm: the record of a failure without a message has the bare type as xm (what the real XML shows)", lambda: real_rec("noMessage")["failures"][0]["xm"] == "java.lang.IllegalStateException" and real_rec("emptyMessage")["failures"][0]["xm"] == "java.lang.IllegalStateException: ")
case("xm: contract with the real listener: xm_len/xm_sha equal the Python digest", lambda: (real_rec("multiline")["failures"][0]["xm_len"], real_rec("multiline")["failures"][0]["xm_sha"]) == digest("java.lang.AssertionError: " + M["multiline"]["msg"]))
f = failure(ex("java.lang.IllegalStateException", None, TOP_FR[:1]))
with step(): lines, paths = run_case([testcase("t", ex("java.lang.IllegalStateException", None, TOP_FR[:1]))], doc([record("t", [f])]))
case("no message: XML message is the bare type: matched as 'type: detail message'", lambda: paths and paths[0]["why"] == "matched on type: detail message", lambda: paths)
# a record without xm (old writer): the same form is built from dtype and dmsg
f = failure(base_top, xm=None); f["ts"] = None
with step(): lines, paths = run_case(base_xml, doc([record("t", [f])]))
case("a record without xm: type + detail message is built from dtype and dmsg", lambda: paths and paths[0]["why"] == "matched on type: detail message", lambda: paths)

# ---------------------------------------------------------------- round 3
# N1: no_records_for_failed_task (a killed or hung test JVM) is read and recorded, coordinator-only
with step():
    NR = S["SF_NO_RECORDS_WHY"]
    lines, paths = run_case(base_xml, doc([], no_records_for_failed_task=True))
    ref_d = newdir(); write_xml(ref_d, base_xml); ref = render(ref_d)[0]
case("no records: a failed task that recorded nothing gives its own reason for the failed test; the rows are the text rows", lambda: paths == [{"class": CLS, "test": "t", "path": "text", "why": NR}] and lines == ref, lambda: (paths, lines))
case("no records: the reason differs from the ordinary 'no record for this test'", lambda: NR != "no record for this test" and "killed" in NR)
with step(): lines, paths = run_case(base_xml, doc([]))
case("no records: without the flag the same empty file gives the ordinary reason", lambda: paths[0]["why"] == "no record for this test", lambda: paths)
for bad_flag in ("yes", 1, False, None):
    with step(): lines, paths = run_case(base_xml, doc([], no_records_for_failed_task=bad_flag))
    case("no records: a flag that is not boolean true (%r) is ignored" % (bad_flag,), lambda: paths[0]["why"] == "no record for this test", lambda: paths)
with step(): lines, paths = run_case(base_xml, doc([record("other", [failure(base_top)])], no_records_for_failed_task=True))
case("no records: the flag also names the reason for a test with no record next to records of other tests", lambda: paths[0]["why"] == NR, lambda: paths)
with step(): lines, paths = run_case(base_xml, doc([record("t", [failure(base_top)])], no_records_for_failed_task=True))
case("no records: a test that does have a matching record still takes the structured path", lambda: paths[0]["path"] == "structured", lambda: paths)
for k, o in (("wrong version", dict(good, v=1, no_records_for_failed_task=True)), ("incomplete", dict(good, complete=False, no_records_for_failed_task=True))):
    with step(): lines, paths = run_case(base_xml, o)
    case("no records: a file that is refused (%s) keeps its own reason, the flag is not read" % k, lambda: paths[0]["why"] == k, lambda: paths)
with step():
    fl = {}; d = newdir(); write_json(d, doc([], no_records_for_failed_task=True)); S["load_structured"](d, 0, fl)
    fl2 = {}; d = newdir(); write_json(d, doc([])); S["load_structured"](d, 0, fl2)
case("load_structured: flags['no_records'] is set only for a valid file that says so", lambda: fl == {"no_records": True} and fl2 == {})
with step(): lines, paths = run_case([testcase("t", base_top), testcase("u", base_top)], doc([record("t", [failure(base_top)])], no_records_for_failed_task=True))
case("no records: only the tests without a record get the reason", lambda: [(p["test"], p["path"]) for p in paths] == [("t", "structured"), ("u", "text")] and paths[1]["why"] == NR, lambda: paths)
with step(): out, rec, rundir = main_run("no records")
case("main: the 'no records' reason is in record.json failure_paths for the failed tests", lambda: [p["why"] for p in rec["failure_paths"]] == [NR, NR] and all(p["path"] == "text" for p in rec["failure_paths"]), lambda: rec["failure_paths"])
case("main: the printed report says nothing of it (no 'killed', 'hung', 'listener', 'recorded')", lambda: not any(w in out.lower() for w in ("killed", "hung", "listener", "recorded", "no_records")) and "FAIL" in out, lambda: out)

# the 1024 cap on a real run: a trace of 1100 frames (more than the JVM itself makes) is kept to 1024 and marked partial: text path, never a silent cut
with step(): oc = [r for r in REAL_REAL["records"] if r["test"] == "overCap"][0]["failures"][0]["top"]
case("1024 cap (real listener output): 1100 frames -> 1024 kept, frames_total 1100, node partial", lambda: oc["frames_total"] == 1100 and len(oc["frames"]) == 1024 and oc["partial"] is True, lambda: (oc["frames_total"], len(oc["frames"]), oc["partial"]))
case("1024 cap (real run through the renderer): the over-cap failure takes the text path because the record is partial", lambda: byt["overCap"][1] == {"class": CLS, "test": "overCap", "path": "text", "why": "record is partial (cut node or failed getter)"}, lambda: byt.get("overCap"))
case("1024 cap: a 1024-frame trace of the same shape (deepFrames) is not partial", lambda: [r for r in REAL_REAL["records"] if r["test"] == "deepFrames"][0]["failures"][0]["top"]["partial"] is False)

# N4: line numbers are bounded
def with_line(l):
    o = copy.deepcopy(good); o["records"][0]["failures"][0]["top"]["frames"][0]["l"] = l; return o
fb("a frame line number of 10**30", "bad shape", obj=with_line(10 ** 30))
fb("a frame line number just over the limit", "bad shape", obj=lambda: with_line(S["SF_MAX_LINE"] + 1))
fb("a frame line number just under the negative limit", "bad shape", obj=lambda: with_line(-S["SF_MAX_LINE"] - 1))
for l in (S.get("SF_MAX_LINE"), -2, -1, 0):
    with step(): lines, paths = run_case(base_xml, with_line(l))
    case("a frame line number of %s is accepted" % l, lambda: paths[0]["path"] == "structured", lambda: paths)
with step(): pass      # the next case does not use the step above
case("line limit: SF_MAX_LINE is 10,000,000; a huge line number never reaches the report", lambda: S["SF_MAX_LINE"] == 10_000_000 and "999999999999" not in "\n".join(run_case(base_xml, with_line(10 ** 12))[0]))
# R17 / R24: the frames_total bound
def with_total(n):
    o = copy.deepcopy(good); t = o["records"][0]["failures"][0]["top"]; t["frames_total"] = n; return o
fb("frames_total of 100001", "bad shape", obj=with_total(100001))
with step(): lines, paths = run_case(base_xml, with_total(100000))
case("frames_total of exactly 100000 is accepted (and the frames the listener did not keep count as omitted)", lambda: paths[0]["path"] == "structured" and rows(lines)[3] == "    omitted frames: 100000", lambda: (paths, lines))   # top: 99997 cut + 2 hidden; cause: 1 hidden
with step(): pass      # the next case does not use the step above
case("the bound is the constant 100000", lambda: S["SF_MAX_FRAMES_TOTAL"] == 100_000)
# R18: xm is checked like the other text fields
for bad_xm in (5, ["a"], True):
    o = copy.deepcopy(good); o["records"][0]["failures"][0]["xm"] = bad_xm
    fb("xm of the wrong type (%r)" % (bad_xm,), "bad shape", obj=o)
o = copy.deepcopy(good); o["records"][0]["failures"][0]["xm_len"] = "3"
fb("xm_len of the wrong type", "bad shape", obj=o)
# R23: a record with only xm whose white space differs from the XML message: the folded fallback
fx = failure(ex("java.lang.AssertionError", "unrelated", TOP_FR), dmsg="other", ts=None, xm="java.lang.AssertionError: expected 2  but\twas 3")
with step(): lines, paths = run_case([testcase("t", base_top, msg_attr="java.lang.AssertionError: expected 2 but was 3")], doc([record("t", [fx])]))
case("folded fallback through xm alone: white space of xm differs from the XML message", lambda: paths and paths[0]["why"] == "matched on folded", lambda: paths)
# R15: xm present and different, dtype + detail message equals the XML message: the record's own xm wins (the built form is only for a missing xm)
fx = failure(ex("java.lang.AssertionError", "unrelated", TOP_FR), dmsg="expected 2 but was 3", xm="java.lang.AssertionError: something else", ts=None)
with step(): lines, paths = run_case([testcase("t", base_top)], doc([record("t", [fx])]))
case("xm that differs wins over a matching dtype + detail message: text path, message mismatch (an inconsistent record is not trusted)", lambda: paths == [{"class": CLS, "test": "t", "path": "text", "why": "message mismatch"}], lambda: paths)
fx = failure(ex("java.lang.AssertionError", "unrelated", TOP_FR), dmsg="expected 2 but was 3", xm=None, ts=None)
with step(): lines, paths = run_case([testcase("t", base_top)], doc([record("t", [fx])]))
case("the same record WITHOUT xm: the built dtype + detail message form matches", lambda: paths and paths[0]["why"] == "matched on type: detail message", lambda: paths)

# N: budgets, on the real output of the shipped listener (gen/: BudgetFailureTest, BudgetTaskTest)
import gzip
def unpack(sub):
    d = newdir(); os.makedirs(d)
    for f in glob.glob(FIX + "/budget/" + sub + "/*.gz"): open(d + "/" + os.path.basename(f)[:-3], "wb").write(gzip.open(f).read())
    return d
def chain_nodes(n):
    while n: yield n; n = n["cause"]
def kept(rec): return sum(len(n["frames"]) for n in chain_nodes(rec["failures"][0]["top"]))
def partial(rec): return any(n["partial"] for n in chain_nodes(rec["failures"][0]["top"]))
BCLS = "com.example.demo.BudgetFailureTest"
with step():
    d = unpack("failure"); J = json.load(open(d + "/ck-failures.json")); R = {r["test"]: r for r in J["records"]}
    bp = []; b_lines = render(d, bp)[0]; os.rename(d + "/ck-failures.json", d + "/moved.json"); tp_ = []; bt_lines = render(d, tp_)[0]
    bi = {p["test"]: i for i, p in enumerate(bp)}; ti = {p["test"]: i for i, p in enumerate(tp_)}
case("budget (real run): a chain of 26 nodes x 930 frames is over the per-failure budget: exactly 20000 frames kept, the cut node is partial", lambda: kept(R["longChain25"]) == 20000 and partial(R["longChain25"]) and R["longChain25"]["failures"][0]["top"]["frames_total"] == 930, lambda: kept(R["longChain25"]))
case("budget (real run): the 4-node chain (3720 frames) is whole and not partial", lambda: kept(R["chain3"]) == 3720 and not partial(R["chain3"]))
case("budget (real run): the renderer sends the over-budget failure to the text path and says why", lambda: bp[bi["longChain25"]] == {"class": BCLS, "test": "longChain25", "path": "text", "why": "record is partial (cut node or failed getter)"}, lambda: bp)
case("budget (real run): the 4-node chain is structured and its rows equal the text rows", lambda: bp[bi["chain3"]]["path"] == "structured" and b_lines[4 * bi["chain3"] + 1:4 * bi["chain3"] + 4] == bt_lines[4 * ti["chain3"] + 1:4 * ti["chain3"] + 4], lambda: (b_lines, bt_lines))
case("budget (real run): the over-budget failure's rows are the text rows (no silent cut)", lambda: b_lines[4 * bi["longChain25"]:4 * bi["longChain25"] + 4] == bt_lines[4 * ti["longChain25"]:4 * ti["longChain25"] + 4])
with step():
    d = unpack("task"); J = json.load(open(d + "/ck-failures.json")); recs = J["records"]
    tp = []; t_lines = render(d, tp)[0]; os.rename(d + "/ck-failures.json", d + "/moved.json"); tx = []; tx_lines = render(d, tx)[0]
case("budget (real run, per task): six failures of 13950 frames: the kept frames of the task are exactly 60000", lambda: sum(kept(r) for r in recs) == 60000 and len(recs) == 6, lambda: [kept(r) for r in recs])
with step(more=True): flags_ = [partial(r) for r in recs]
case("budget (real run, per task): the first failures are whole, then every later one is partial (never a whole one after a partial one)", lambda: flags_.count(False) == 4 and flags_ == sorted(flags_), lambda: flags_)
with step(more=True): by = {p["test"]: p for p in tp}
case("budget (real run, per task): the renderer takes the structured path exactly for the whole records and the text path for the partial ones", lambda: all((by[r["test"]]["path"] == "structured") == (not partial(r)) for r in recs) and sum(p["path"] == "text" for p in tp) == 2, lambda: [(p["test"], p["path"]) for p in tp])
with step(more=True): ti2 = {p["test"]: i for i, p in enumerate(tx)}; bi2 = {p["test"]: i for i, p in enumerate(tp)}
case("budget (real run, per task): the structured failures' rows equal the text rows", lambda: all(t_lines[4 * bi2[r["test"]] + 1:4 * bi2[r["test"]] + 4] == tx_lines[4 * ti2[r["test"]] + 1:4 * ti2[r["test"]] + 4] for r in recs if not partial(r)))
case("budget: the fixture is small enough for the reader (the JSON stays under the size cap)", lambda: os.path.getsize(d + "/moved.json") < S["SF_MAX_BYTES"], lambda: os.path.getsize(d + "/moved.json"))

# ---------------------------------------------------------------- the listener text (static checks; the real run is in make_listener_output.sh)
with step(): g = open(LISTENER).read(); code = "\n".join(l for l in g.splitlines() if not l.strip().startswith("//"))
case("listener: no import line (so that it can be pasted into another init script)", lambda: not re.search(r"^\s*import\s", g, re.M))
case("listener: exactly one top-level allprojects block", lambda: len(re.findall(r"^allprojects\s*\{", g, re.M)) == 1 and g.rstrip().endswith("}"))
case("listener: one addTestListener call", lambda: code.count("addTestListener") == 1)
case("listener: a guarded toString() of the top exception is recorded (ts)", lambda: "raw.toString()" in code and "'ts'" in code and "guarded" in code)
case("listener: frames_total, in_common, a cap on frames and a partial flag are written", lambda: all(w in code for w in ("frames_total", "in_common", "MAX_FRAMES", "partial")))
case("listener: long text is stored as prefix + length + SHA-256", lambda: all(w in code for w in ("MAX_MSG", "SHA-256", "'_len'", "'_sha'", "StandardCharsets.UTF_8")))
case("listener: line ends are normalised before length and hash", lambda: "replace('\\r\\n', '\\n')" in code)
case("listener: the JSON is written to a temp name and renamed; failure to write never fails the build", lambda: "createTempFile" in code and "'.ck-failures-'" in code and ".ck-failures.json.tmp" not in code and "Files.move" in code and "catch (Throwable e)" in code and "logger.info" in code)
case("listener: the class-level failure handling is described in a comment and suite failures get kind 'suite'", lambda: "CLASS-LEVEL FAILURES" in g and "'suite'" in code)
case("listener: only Gradle APIs that javap showed, or marked UNVERIFIED in the header", lambda: "UNVERIFIED" in g and "addTestListener" in g and "TestFailureDetails" in g)
case("listener: version 2 is written, and ck_run.py requires version 2", lambda: "v: 2" in code and S["SF_VERSION"] == 2)
case("listener: does nothing when the configuration cache is requested (javap-checked StartParameter.isConfigurationCacheRequested)", lambda: "gradle.startParameter.configurationCacheRequested" in code and "if (ccRequested) return" in code)
case("listener: the per-node frame cap is 1024 and the per-failure and per-task frame budgets exist; a cut marks the node partial", lambda: "MAX_FRAMES = 1024" in code and "MAX_FAILURE_FRAMES" in code and "MAX_TASK_FRAMES" in code and "if (keep < st.length) partial = true" in code)
case("listener: no_records_for_failed_task is written when the root suite failed with no record", lambda: "no_records_for_failed_task" in code and "snapshot.isEmpty()" in code)
case("listener: xm (type + detail message) is recorded and the temp file is made rw-r--r--", lambda: "'xm'" in code and "rw-r--r--" in code)
case("listener: no wording says that the XML message is toString()", lambda: "XML message attribute looks like toString" not in g and "NOT what the XML shows" in g)
case("listener: the budgets and caps are exactly these constants (R05-R08)", lambda: "final int MAX_DEPTH = 25, MAX_FRAMES = 1024, MAX_SUPPRESSED = 20, MAX_NODES = 300, MAX_MSG = 8000, MAX_RECORDS = 2000" in code and "final int MAX_FAILURE_FRAMES = 20000, MAX_TASK_FRAMES = 60000" in code and "final int[] taskFrames = [MAX_TASK_FRAMES]" in code)
case("listener: the budget logic: failure budget is min(per-failure, left in the task), a short budget keeps what is left and marks the node partial, the task budget goes down by what the failure used", lambda: "int[] fb = [Math.min(MAX_FAILURE_FRAMES, taskFrames[0])]" in code and "if (keep > frameBudget[0]) { keep = Math.max(frameBudget[0], 0); partial = true }" in code and "frameBudget[0] -= keep" in code and "taskFrames[0] -= (fbStart - fb[0])" in code)
case("listener: fails CLOSED on the configuration-cache flag: the default is true (skip) and only a successful read of false lets it run", lambda: "boolean ccRequested = true\n    try { ccRequested = gradle.startParameter.configurationCacheRequested } catch (Throwable e) { }\n    if (ccRequested) return" in g)
case("listener: the unique temp file is deleted in a finally, also when the move fails", lambda: "} finally { java.nio.file.Files.deleteIfExists(tmp) }" in code)
with step():
    nr_lines = [l for l in code.splitlines() if re.search(r"no_records_for_failed_task\s*=\s*true", l)]
    nr_cond = nr_lines[0].split("no_records_for_failed_task")[0] if len(nr_lines) == 1 else ""
case("listener (a): no_records_for_failed_task is set by ONE statement whose condition has an empty snapshot, nothing dropped and a FAILURE root result (L6)",
     lambda: len(nr_lines) == 1 and "snapshot.isEmpty()" in nr_cond and re.search(r"\bdropped\w*(\s*\[\s*0\s*\])?\s*==\s*0\b", nr_cond) and "ResultType.FAILURE" in nr_cond, lambda: nr_lines)
def groovy_mask(src):
    """src with comments and string literals blanked to spaces (same length, newlines kept), so braces inside them are never counted."""
    out = list(src); i = 0; n = len(src)
    def blank(a, b):
        for k in range(a, b):
            if out[k] != "\n": out[k] = " "
    while i < n:
        if src.startswith("//", i): j = src.find("\n", i); j = n if j < 0 else j
        elif src.startswith("/*", i): j = src.find("*/", i + 2); j = n if j < 0 else j + 2
        elif src.startswith("'''", i) or src.startswith('"""', i): j = src.find(src[i:i + 3], i + 3); j = n if j < 0 else j + 3
        elif src[i] in "'\"":
            j = i + 1
            while j < n and src[j] != src[i] and src[j] != "\n": j += 2 if src[j] == "\\" else 1
            j = min(j + 1, n)
        else: i += 1; continue
        blank(i, j); i = j
    return "".join(out)
def dropped_read_locked(src):
    """True only if afterSuite reads droppedRecords[0] into a local (at least once) and EVERY such statement lies inside a synchronized (ckLock)
    block of that same afterSuite (found by brace matching on the masked source). False, never an exception, when anything is not found."""
    try:
        m = groovy_mask(src)
        heads = [x.end() for x in re.finditer(r"\bvoid\s+afterSuite\s*\(", m)]
        if len(heads) != 1: return False
        o = m.find("{", heads[0])                      # the body's opening brace (the parameter list holds no brace)
        if o < 0: return False
        depth, c = 0, -1
        for k in range(o, len(m)):
            if m[k] == "{": depth += 1
            elif m[k] == "}":
                depth -= 1
                if depth == 0: c = k; break
        if c < 0: return False
        reads = [o + x.start() for x in re.finditer(r"\b\w+\s*=\s*droppedRecords\s*\[\s*0\s*\]", m[o:c])]
        if not reads: return False
        for p in reads:
            depth, locked = 0, False
            for k in range(p - 1, o, -1):               # walk outward over the enclosing opening braces, inside afterSuite only
                if m[k] == "}": depth += 1
                elif m[k] == "{":
                    if depth: depth -= 1
                    elif re.search(r"\bsynchronized\s*\(\s*ckLock\s*\)\s*$", m[:k]): locked = True; break
            if not locked: return False
        return True
    except Exception:
        return False
# Known limits of (b), recorded 2026-12-24 (owner approved; outside the approval's wording): the check is lexical. A read inside a closure that is
# created under the lock but runs later passes; a read of droppedRecords[0] that does not go into a local is not looked at; a GString with nested
# quotes inside the lock block can make the masking lose count and fail wrongly. (a) above is lexical too: it does not check the sign or the &&;
# those flips are caught by the behaviour suite (w1 L6), shown by four mutants on 2026-12-24.
case("listener (b): the root afterSuite's read of droppedRecords[0] into a local lies inside a synchronized (ckLock) block (L15(i), brace-matched)", lambda: dropped_read_locked(g))
# Pin 6 (L15 / Q4), placed here because it needs groovy_mask: comments and strings are blanked first, so a trailing or block comment that names a lock
# does not count, and synchronized(ckLock) with or without a space is read alike. The clause "every synchronized block names ckLock" is what catches a
# record path moved to another lock (mutation: synchronized (records) fails it, 2026-12-24).
with step():
    _m6 = groovy_mask(g)
    _locks = [a.strip() for a in re.findall(r"\bsynchronized\s*\(([^)]*)\)", _m6)]
case("listener: ONE lock object named ckLock (declared once, every synchronized block uses it) and the record path uses synchronized (ckLock) (L15 / Q4)",
     lambda: len(re.findall(r"\bckLock\s*=", _m6)) == 1 and "ckLock" in _locks and all(a == "ckLock" for a in _locks), lambda: _locks)
case("listener: xm is built as class name + ': ' + message, or the bare class name when the message is null", lambda: "dt == null ? null : (dm == null ? dt : dt + ': ' + dm)" in code)
case("listener: file name matches the reader and the hand-off", lambda: "'ck-failures.json'" in code and S["SF_NAME"] == "ck-failures.json" and H.FAILURES_NAME == "ck-failures.json")

# default timeout (idea 2): text-level checks only; the real effect is shown by scripts/ci/structured/cycle_probe.sh on a real run
case("listener: a default test timeout is set as a CONVENTION (a timeout the project sets wins), 1200 s unless -Dck.testTimeoutSeconds says otherwise",
     lambda: "testTask.timeout.convention(java.time.Duration.ofSeconds(ckTimeout))" in code and "DEFAULT_TIMEOUT_SECONDS = 1200L" in code and "System.getProperty('ck.testTimeoutSeconds')" in code)
case("listener: the timeout is not assigned with = (that would override the project's own value) and a bad or zero value sets no default",
     lambda: "testTask.timeout =" not in code and "ckTimeout = 0L" in code and "ckTimeout > 0L && ckTimeout <= 86400L" in code)

shutil.rmtree(T, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

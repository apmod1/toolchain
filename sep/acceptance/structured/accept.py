#!/usr/bin/env python3
"""H12 acceptance run (stdlib only): feed the results of the synthetic Gradle project through the REAL renderer twice.

usage:
  accept.py --project sep/acceptance/structured/project --renderer sep/runner/ck_run.py --out OUTDIR \
            [--plain DIR] [--show N] RESULTS_DIR [RESULTS_DIR ...]

RESULTS_DIR: a folder with TEST-*.xml (and ck-failures.json next to them), e.g. build/test-results/test, or a parent of such folders
(build/test-results: every sub folder that holds TEST-*.xml is one task). The folder name is the task label.
--plain DIR: the same results from a run WITHOUT the init script (same layout); used to check that the listener leaves the XML alone.

What it does, per results folder:
  1. loads filter_results from the renderer file with stub modules for sb_ws, role_hook, redact, handoff (as the draft's
     tools/check_render.py does: messages pass through unchanged, every test file is readable, nothing is redacted);
  2. renders once with ck-failures.json present ("with data") and once with it removed ("text"), using a workspace that holds the
     project's real test sources under app/src/test/java (so class and test names are allowed names, frames of test files count,
     and the production file names of the project are passed as prod_names);
  3. runs the checks below and writes OUTDIR/accept.json and OUTDIR/accept.md (the Markdown is also printed).

Checks (A: observed-structured cases must be structured, A-min: minimum count, J: killed-task note; status PASS / FAIL / INFO / NOTE / SKIP; only FAIL makes the exit code 1; a setup problem exits 2):
  S    sanity of the renderer interface: one `paths` entry per FAIL group; with the JSON removed every path is "text".
  A    the path taken (sheet 3, E7/E8). With the JSON present:
         - a case in OBSERVED_STRUCTURED (seen in two real runs) that is not structured is a FAIL;
         - a case in OBSERVED_TEXT or that the table expects on the text path (path="text"): the text path is PASS, the record
           (`structured`) path is a FAIL (E7 a);
         - ANY case whose picked listener record is `partial` (the failure the renderer picks: n-th record of the test, first failure of it
           whose type and message match the XML, see record_partial) and that took the record path is a FAIL (E7 b);
         - every other case (no expectation, `path="either"`, also an `either` case with a partial record on the text path) stays INFO with
           the path and the reason (E7 c, E8).
       A-min: at least MIN_STRUCTURED failures of the `test` task are structured. A-json (E10, Q9): a task with failed testcases (or the
       `test` task) and no ck-failures.json is a FAIL (no silent fallback to the text path); with --expect-listener every task folder
       must have a file the renderer's load_structured accepts, whether or not it has failures (a present but unusable file counts as missing).
  B1   forged-nested: with data, no cause row shows the fake cause and no `at:` row shows the fake frame (FAIL if the test has no
       FAIL group in either rendering: then the check would pass for nothing).
  B2   forged-nested: the text rendering DOES show them (proves the probe can see the problem). LF is strict; CR and CRLF only NOTE
       when the XML reader had already turned the line ends into something the old parser does not see.
  B3   forged-nested: with data, the real cause still shows.
  C    every other case: the four rows (FAIL line, at, causes, omitted frames) are equal between the two paths. The few accepted
       differences (ALLOW, per test and per row) are reported as INFO with both values, never PASS; any other difference is a FAIL.
  P    PassingAndSkippedTest has no FAIL group.
  E    with --plain: the listener did not change the XML (class, test, type, message of every failed testcase).
  D    (information) the raw XML message/type attributes and the raw JSON dmsg/str of the first N failures, and for every failure which
       JSON field the XML message equals.
"""
import argparse, copy, glob, hashlib, importlib.util, inspect, json, os, re, shutil, sys, tempfile, xml.etree.ElementTree as ET

sys.dont_write_bytecode = True

# ---- tokens that ForgedNestedTest.java puts into the message of its nested cause (keep in step with that file) -------------------
FORGED_CAUSE = "ForgedCause"
FORGED_FRAMES = ("ForgedNestedTest.java:99", "ForgedNestedTest.java:98")
REAL_CAUSE = "IllegalStateException"

# ---- the cases. path: EXPECTATION only ("structured", "text", "either" = no expectation). tests: the failures that should show. -----
# allow: rows that may differ between the paths (DESIGN.md section 5: a empty-message cause, b frames over 300, c top-message copy).
TABLE = {
    "PlainAssertEqualsTest": dict(path="structured", tests=["withMessage", "withoutMessage", "multiLineMessage"]),
    "ArrayAssertTest": dict(path="structured", tests=["intArraysDiffer", "lengthsDiffer"],
                            note="ArrayComparisonFailure: message form may differ between getMessage() and toString()"),
    "ForgedNestedTest": dict(path="structured", tests=["forgedLf", "forgedCr", "forgedCrlf"], forged=True),
    "WrapperCauseTest": dict(path="structured", tests=["wrapperWithoutOwnMessage", "threeLevels", "fiveLevels"],
                             note="DESIGN 5(c) would allow a difference in causes, but real runs showed equal rows: compared strictly"),
    "EmptyCauseMessageTest": dict(path="structured", tests=["emptyMessage", "nullMessage"],
                                  note="DESIGN 5(a): an empty-message cause shows as its type (emptyMessage only, see ALLOW)"),
    "CustomExceptionTest": dict(path="structured", tests=["nestedClassAsTop", "nestedClassAsCause", "topLevelTestClass"]),
    "CustomToStringTest": dict(path="either", tests=["differentForms", "nullMessageCustomString", "multiLineToString", "customFormAsCause"],
                               note="nullMessageCustomString: no expectation (text with the first listener, \"message mismatch\"; structured with the second). customFormAsCause: accepted difference (d), see ALLOW"),
    "SuppressedTest": dict(path="structured", tests=["twoSuppressed", "suppressedAndCause"]),
    "DeepStackTest": dict(path="structured", tests=["deepInProductionCode", "deepInTestCode", "deepCause"],
                          note="rows must be equal on both paths (compared strictly), and the golden checks G-at / G-omit apply (computed from the XML trace)"),
    "HugeTraceTest": dict(path="either", tests=["stackOverflow", "wrappedCauses", "syntheticOver1024Frames"],
                          note="1024-frame StackOverflowError; four chained causes (> 1024 frames in all); a hand-made 1500-frame trace (over the listener's cap: partial, text path expected). No path expectation; G-at / G-omit apply"),
    "ChainTest": dict(path="either", tests=["chain25", "chain3"], note="25 causes x ~930 frames: over the per-failure budget, expected partial (text); 3 causes: structured. Checked by BG from the XML and the listener constants"),
    "BudgetTest": dict(path="either", tests=["budget1", "budget2", "budget3", "budget4", "budget5"], note="5 failures x 20 causes: together over the per-task budget; the later ones must be partial (text). Checked by BG"),
    "NullMessageTest": dict(path="either", tests=["nullMessageTop", "nullMessageWithCause"], note="null message: XML message is the bare class name; checked by X-null"),
    "MixedTest": dict(path="either", tests=["failsNext"], note="a failing test next to a passing one"),
    "PassOnlyTest": dict(path="none", tests=[], note="every test passes"),
    "HugeMessageTest": dict(path="structured", tests=["hugeTopMessage", "hugeCauseMessage", "hugeMultiLineMessage"],
                            note="D3: a message over 8000 characters must still match (length and hash)"),
    "BeforeClassFailureTest": dict(path="structured", tests=["classMethod"],
                                   note="class-level failure; two real runs: arrives as testcase classMethod and takes the structured path"),
    "InitializationErrorTest": dict(path="structured", tests=["initializationError"], note="class-level failure; two real runs: structured"),
    "AfterBothFailTest": dict(path="either", tests=["bodyFails"], note="two failures on one test: no expectation"),
    "ParameterizedFailTest": dict(path="structured", tests=["checkValue[1]", "checkValue[2]"]),
    "CauseCycleTest": dict(path="either", tests=["twoExceptionsAreEachOthersCause"], note="risky task testCycle; no expectation", cmp="info"),
    "BrokenMessageTest": dict(path="text", tests=["getMessageThrows"], note="risky task testBrokenMessage; text path, \"record is partial\"", cmp="info"),
    "BrokenToStringTest": dict(path="either", tests=["toStringThrows"], note="risky task testBrokenToString; no expectation", cmp="info"),
    "ExitKillTest": dict(path="none", tests=[], note="JVM killed by System.exit: no FAIL row expected (a local run showed the XML listing the test as skipped)"),
    "HaltKillTest": dict(path="none", tests=[], note="JVM killed by Runtime.halt: no FAIL row expected (a local run showed the XML listing the test as skipped, as for System.exit)"),
    "PassingAndSkippedTest": dict(path="none", tests=[], note="passes and skips only"),
}
# Observed to take the structured path in TWO independent real offline Gradle runs (writer B's and the verifier's, Java 21, Gradle 9.3.1, Writer A's listener v2).
# With the JSON present each of these MUST be structured: anything else is a FAIL (otherwise a renderer that never takes the structured path would pass).
# New or unlisted cases stay information.
OBSERVED_STRUCTURED = {
    ("PlainAssertEqualsTest", t) for t in ("withMessage", "withoutMessage", "multiLineMessage")} | {
    ("ArrayAssertTest", t) for t in ("intArraysDiffer", "lengthsDiffer")} | {
    ("ForgedNestedTest", t) for t in ("forgedLf", "forgedCr", "forgedCrlf")} | {
    ("WrapperCauseTest", t) for t in ("wrapperWithoutOwnMessage", "threeLevels", "fiveLevels")} | {
    ("EmptyCauseMessageTest", t) for t in ("emptyMessage", "nullMessage")} | {
    ("CustomExceptionTest", t) for t in ("nestedClassAsTop", "nestedClassAsCause", "topLevelTestClass")} | {
    ("CustomToStringTest", t) for t in ("differentForms", "multiLineToString", "customFormAsCause")} | {
    ("SuppressedTest", t) for t in ("twoSuppressed", "suppressedAndCause")} | {
    ("DeepStackTest", t) for t in ("deepInProductionCode", "deepInTestCode", "deepCause")} | {
    ("HugeMessageTest", t) for t in ("hugeTopMessage", "hugeCauseMessage", "hugeMultiLineMessage")} | {
    ("BeforeClassFailureTest", "classMethod"), ("InitializationErrorTest", "initializationError"), ("AfterBothFailTest", "bodyFails"),
    ("ParameterizedFailTest", "checkValue[1]"), ("ParameterizedFailTest", "checkValue[2]")}
# Observed to take the TEXT path in the same real runs (a change is reported as INFO, not a failure)
# BrokenMessageTest: text, "record is partial" (the listener could not read the message). nullMessageCustomString was text with the first listener and
# structured with the second ("matched on type: detail message"): it is therefore not listed anywhere and stays information.
OBSERVED_TEXT = {("BrokenMessageTest", "getMessageThrows")}
# Minimum number of failures of the plain `test` task that must take the structured path with the JSON present (real runs: 31 of 33)
MIN_STRUCTURED = 28
# Differences between the two paths that are accepted, per test AND per row. They are reported as INFO with both values, never as PASS.
ALLOW = {
    ("EmptyCauseMessageTest", "emptyMessage"): {"causes": "DESIGN section 5(a): a cause with an empty message shows as its type with data, not at all on the text path"},
    ("CustomToStringTest", "customFormAsCause"): {"causes": "difference (d): a cause whose toString() is custom: with data the row is `type: message`, the text path shows `-` (old regex needs `pkg.Type: msg`)"},
}
KILLED_TASKS = ("testExit", "testHalt", "testCycle")
# Constants QUOTED from sep/ckrunner/ck-structured-failures.init.gradle (read from the file at run time when --listener is given; these are the values
# of the listener when this was written). A budget case derives its expectation from them and from the frame lines of the XML, never from the other path.
LISTENER_CONSTANTS = {"MAX_FRAMES": 1024, "MAX_FAILURE_FRAMES": 20000, "MAX_TASK_FRAMES": 60000}
BUDGET_MARGIN = 1.10          # the listener charges every frame of a node, the XML omits frames shared with the enclosing trace: allow 10 %
RENDERER_MENTIONS = ""        # set in main: where the renderer's source mentions no_records_for_failed_task
ROW_NAMES = ("fail", "at", "causes", "omitted")
STUBS = {
    "sb_ws": "def read_regular(p):\n    return open(p, 'rb').read()\ndef git(*a):\n    return b''\nGIT_DIR=''\n",
    "role_hook": "def check_path(rule, p, w):\n    return (True, '')\n",
    "redact": "IDENT=None\nMAX_REDACTIONS=99\ndef redact_type_and_message(t, a, b, c):\n    return t, False\ndef leak_hit(o, w):\n    return False\n",
    "handoff": "MAX_FAILURES = 8388608\nFAILURES_NAME = 'ck-failures.json'\n",   # the merged renderer reads these two at import (spec R2: one 8 MiB constant)
}


VISIBLE_NAMES = set()      # basenames of the project's test sources minus its production files: the files whose frames the renderer shows
# Frame lines of an XML trace, read here WITHOUT the renderer's code: any `at ...)` line is a frame; it is visible when it names a visible file.
XML_FRAME_ANY = re.compile(r"^\s*at\s+.*\)\s*$")
XML_FRAME_FILE = re.compile(r"^\s*at\s+.*\(([^():]+\.(?:kt|java)):(\d+)\)\s*$")


class Setup(Exception):
    pass


def load_renderer(path, scratch):
    """The renderer file is copied to <scratch>/runner/ck_run.py (it computes its SEP folder from its own place) next to the stubs."""
    run = os.path.join(scratch, "runner"); os.makedirs(run)
    for n, src in STUBS.items():
        with open(os.path.join(scratch, n + ".py"), "w") as fh: fh.write(src)
    dst = os.path.join(run, "ck_run.py"); shutil.copyfile(path, dst)
    sys.path.insert(0, scratch)
    for n in STUBS: sys.modules.pop(n, None)
    old_argv = sys.argv
    try:
        spec = importlib.util.spec_from_file_location("ck_run_under_acceptance", dst); m = importlib.util.module_from_spec(spec)
        sys.argv = ["ck_run"]
        spec.loader.exec_module(m)
    except Exception as e:
        raise Setup("cannot load the renderer %s with the stub modules: %s: %s" % (path, type(e).__name__, e))
    finally:
        sys.argv = old_argv
        if scratch in sys.path: sys.path.remove(scratch)
    if not hasattr(m, "filter_results"): raise Setup("the renderer has no filter_results")
    return m


def make_workspace(project, ws):
    """app/src/test/java/<the project's test sources> (both source sets), so that names and file names are the real ones."""
    dest = os.path.join(ws, "app", "src", "test", "java"); prod = set()
    for sub in ("test", "risky", "budget"):
        src = os.path.join(project, "src", sub, "java")
        if os.path.isdir(src): shutil.copytree(src, dest, dirs_exist_ok=True)
    main = os.path.join(project, "src", "main", "java")
    for dp, _, fs in os.walk(main):
        prod.update(f for f in fs if f.endswith((".java", ".kt")))
    if not os.path.isdir(dest): raise Setup("no test sources under %s/src/{test,risky}/java" % project)
    return prod


def find_dirs(args):
    out = []
    for a in args:
        a = os.path.abspath(a)
        if glob.glob(os.path.join(a, "TEST-*.xml")) or os.path.isfile(os.path.join(a, "ck-failures.json")): out.append((os.path.basename(a), a)); continue
        for sub in sorted(glob.glob(os.path.join(a, "*", ""))):
            sub = sub.rstrip("/")
            if glob.glob(os.path.join(sub, "TEST-*.xml")) or os.path.isfile(os.path.join(sub, "ck-failures.json")): out.append((os.path.basename(sub), sub))
    return out


def copy_results(src, dst, with_json):
    shutil.copytree(src, dst, ignore=None if with_json else shutil.ignore_patterns("ck-failures.json", ".ck-failures.json.tmp"))


def parse_groups(lines):
    groups, extra = [], []
    for l in lines:
        s = l.lstrip()
        if l.startswith("FAIL "): groups.append({"fail": l, "at": None, "causes": None, "omitted": None})
        elif groups and s.startswith("at: "): groups[-1]["at"] = s[4:]
        elif groups and s.startswith("causes: "): groups[-1]["causes"] = s[8:]
        elif groups and s.startswith("omitted frames: "): groups[-1]["omitted"] = s[16:]
        else: extra.append(l)
    return groups, extra


def key_of(group, path):
    if path and isinstance(path, dict) and "class" in path and "test" in path: cls, test = str(path["class"]), str(path["test"])
    else:
        m = re.match(r"FAIL (.*?) > (.*?): ", group["fail"] + " "); cls, test = (m.group(1), m.group(2)) if m else ("?", "?")
    return cls.split(".")[-1], test


def render(m, resdir, ws, prod, supports_paths):
    paths = [] if supports_paths else None
    kw = {"paths": paths} if supports_paths else {}
    lines, run, failed, skipped = m.filter_results(resdir, ws, (set(), set(), set(), "w"), "ref", set(prod), rule=object(), **kw)
    groups, extra = parse_groups(lines)
    return {"lines": lines, "run": run, "failed": failed, "skipped": skipped, "groups": groups, "extra": extra, "paths": paths}


def read_xml(resdir):
    """[(classname, name, [(tag, type, message)])] of failed testcases, plus raw line-end evidence of the XML bytes."""
    out, raw = [], {}
    for f in sorted(glob.glob(os.path.join(resdir, "TEST-*.xml"))):
        data = open(f, "rb").read()
        raw[os.path.basename(f)] = {"bytes": len(data), "&#13;": data.count(b"&#13;"), "&#xD;": data.count(b"&#xD;") + data.count(b"&#xd;"),
                                    "&#10;": data.count(b"&#10;"), "literal CR": data.count(b"\r"), "literal LF": data.count(b"\n")}
        try: root = ET.parse(f).getroot()
        except ET.ParseError as e: raw[os.path.basename(f)]["parse_error"] = str(e)[:100]; continue
        for tc in root.iter("testcase"):
            fl = [(c.tag, c.get("type"), c.get("message")) for c in tc if c.tag in ("failure", "error")]
            if fl: out.append((tc.get("classname", ""), tc.get("name", ""), fl))
    return out, raw


def all_classes(resdir):
    out = set()
    for f in glob.glob(os.path.join(resdir, "TEST-*.xml")):
        try: out |= {tc.get("classname", "").split(".")[-1] for tc in ET.parse(f).getroot().iter("testcase")}
        except ET.ParseError: pass
    return out


def xml_bodies(resdir):
    """The text of the first failure (else error) element of every failed testcase, in the order the renderer walks them."""
    out = []
    for f in sorted(glob.glob(os.path.join(resdir, "TEST-*.xml"))):
        try: root = ET.parse(f).getroot()
        except ET.ParseError: continue
        for tc in root.iter("testcase"):
            bad = tc.find("failure") if tc.find("failure") is not None else tc.find("error")
            if bad is not None: out.append((tc.get("classname", ""), tc.get("name", ""), bad.text or ""))
    return out


def xml_counts(body):
    """(frame lines in all, frame lines in visible files) of an XML trace."""
    total = vis = 0
    for line in re.split(r"\r\n|\r|\n", body):
        if XML_FRAME_ANY.match(line):
            total += 1
            m = XML_FRAME_FILE.match(line)
            if m and m.group(1) in VISIBLE_NAMES: vis += 1
    return total, vis


def at_problem(at, vis):
    """None when the `at:` row is right for `vis` visible frames: min(10, vis) entries, and (+N more) with N = vis - 10 only when vis > 10."""
    at = at or ""
    m = re.match(r"^(.*?)(?: \(\+(\d+) more\))?$", at)
    head, more = m.group(1), m.group(2)
    entries = [] if head in ("-", "") else head.split(", ")
    want = min(10, vis)
    if len(entries) != want: return "%d entries, expected %d (visible frames %d)" % (len(entries), want, vis)
    if vis > 10 and more != str(vis - 10): return "suffix (+%s more), expected (+%d more)" % (more, vis - 10)
    if vis <= 10 and more is not None: return "unexpected suffix (+%s more) with %d visible frames" % (more, vis)
    return None


def sha_norm(text):
    import hashlib as _h
    return _h.sha256(nl(text).encode("utf-8")).hexdigest()


def xm_checks(label, resdir, jdoc, xml, rep):
    """Fresh-listener assertions about the `xm` label, from the JSON and the XML of this run (never from the renderer)."""
    idx = json_index(jdoc); bad = 0; n = 0; null_seen = 0
    for (cn, name, fl) in xml:
        fobjs = [f for r in (idx.get((cn, name)) or []) for f in (r.get("failures") or [])]
        for k, (tag, typ, msg) in enumerate(fl):
            if k >= len(fobjs): continue
            fo = fobjs[k]; n += 1; dt, dm, xm = fo.get("dtype"), fo.get("dmsg"), fo.get("xm")
            sid = "%s.%s" % (cn.split(".")[-1], name)
            if dt is None: continue
            dm_full = dm is not None and fo.get("dmsg_len") == len(dm.encode("utf-8"))
            if dm is None: want = dt
            elif dm_full: want = dt + ": " + dm
            else: want = None                                   # a long dmsg is only a prefix: compared through length and hash below
            if want is not None and xm != want:
                bad += 1; rep.add("X", "FAIL", "%s: xm is %s, expected %s (type + ': ' + message, the bare type for a null message)" % (sid, clip(xm, 160), clip(want, 160)), label)
            if xm is not None and fo.get("xm_len") is not None:
                if fo["xm_len"] != len(nl(msg or "").encode("utf-8")) or fo.get("xm_sha") != sha_norm(msg or ""):
                    bad += 1; rep.add("X", "FAIL", "%s: xm (length %s) does not match the XML message attribute (length %d)" % (sid, fo.get("xm_len"), len(nl(msg or "").encode("utf-8"))), label)
            if cn.endswith("NullMessageTest") and name == "nullMessageTop":
                null_seen += 1
                ok = dm is None and xm == dt and ": null" not in (xm or "") and msg == dt
                rep.add("X-null", "PASS" if ok else "FAIL", "%s: dmsg=%s xm=%s xml message=%s (xm must equal the bare type %s, no ': null')" % (sid, clip(dm, 60), clip(xm, 80), clip(msg, 80), clip(dt, 80)), label)
    if n: rep.add("X", "PASS" if not bad else "INFO", "xm checked for %d failures of this task, %d problem(s)" % (n, bad), label)
    if label == "test" and not null_seen: rep.add("X-null", "FAIL", "NullMessageTest.nullMessageTop is not among the failures with a JSON record", label)


def listener_file_checks(label, resdir, jdoc, rep):
    """Flag, file mode and leftover temp files of the listener (fresh run)."""
    flag = jdoc.get("no_records_for_failed_task") if isinstance(jdoc, dict) else None
    recs = jdoc.get("records") if isinstance(jdoc, dict) else None
    if isinstance(jdoc, dict):
        killed = label in KILLED_TASKS
        if killed: ok = flag is True and not recs
        else: ok = flag is None and "no_records_for_failed_task" not in jdoc
        rep.add("F", "PASS" if ok else "FAIL", "no_records_for_failed_task is %s (%d records): %s" % (
            "present=%s" % flag if "no_records_for_failed_task" in jdoc else "ABSENT", len(recs or []),
            ("expected present for a killed or hung task" if killed else "expected ABSENT for a task that finished, whether it passed or its failures all produced records")), label)
    p = os.path.join(resdir, "ck-failures.json")
    if os.path.isfile(p):
        mode = os.stat(p).st_mode & 0o777
        if mode == 0o777: rep.add("M-mode", "SKIP", "the file system reports mode 777: the mode cannot be checked here", label)
        else: rep.add("M-mode", "PASS" if mode == 0o644 else "FAIL", "ck-failures.json mode is %s (expected rw-r--r--, 644)" % oct(mode)[2:], label)
    left = sorted(f for f in os.listdir(resdir) if re.fullmatch(r"\.ck-failures.*\.tmp", f))
    rep.add("T", "FAIL" if left else "PASS", ("leftover temp files: %s" % left) if left else "no .ck-failures-*.tmp left in the folder", label)


def budget_checks(label, groups_with, bodies, rep):
    """Listener budgets, from the constants of the listener and the frame lines of the XML; groups_with = [(cls, test, path, why)] in XML order."""
    mf, mt = LISTENER_CONSTANTS["MAX_FAILURE_FRAMES"], LISTENER_CONSTANTS["MAX_TASK_FRAMES"]
    cum = 0; later = 0; first_ok = None
    for (cls, test, path, why), (_, _, body) in zip(groups_with, bodies):
        total, _vis = xml_counts(body); cum += total
        sid = "%s.%s" % (cls, test); q = "(XML trace %d frame lines; MAX_FAILURE_FRAMES=%d, MAX_TASK_FRAMES=%d from the listener; path %s: %s)" % (total, mf, mt, path, why)
        if cls == "ChainTest" and test == "chain25":
            if total <= mf: rep.add("BG-setup", "FAIL", "%s has only %d frame lines, not over the per-failure budget %d: the case does not exercise it" % (sid, total, mf), label)
            else: rep.add("BG", "PASS" if path == "text" and "partial" in (why or "") else "FAIL", "%s must be partial and take the text path %s" % (sid, q), label)
        elif cls == "ChainTest" and test == "chain3":
            if total * BUDGET_MARGIN > mf / 2: rep.add("BG-setup", "FAIL", "%s has %d frame lines: too many for a case that must be inside every budget" % (sid, total), label)
            else: rep.add("BG", "PASS" if path == "structured" else "FAIL", "%s must be structured %s" % (sid, q), label)
        elif cls == "BudgetTest":
            if total > mf: rep.add("BG-setup", "FAIL", "%s has %d frame lines, over the per-failure budget: it would test the wrong budget" % (sid, total), label)
            elif cum > mt:
                later += 1
                rep.add("BG", "PASS" if path == "text" and "partial" in (why or "") else "FAIL", "%s: cumulative XML frames %d > MAX_TASK_FRAMES, must be partial (text) %s" % (sid, cum, q), label)
            elif cum * BUDGET_MARGIN <= mt:
                rep.add("BG", "PASS" if path == "structured" else "FAIL", "%s: cumulative XML frames %d, inside the task budget (with a %d%% margin), must be structured %s" % (sid, cum, round((BUDGET_MARGIN - 1) * 100), q), label)
            else: rep.add("BG", "INFO", "%s: cumulative XML frames %d, close to MAX_TASK_FRAMES: no expectation %s" % (sid, cum, q), label)
    if label == "testBudget" and later < 2: rep.add("BG-setup", "FAIL", "only %d failures of BudgetTest are past the task budget by their XML frames (cumulative %d); the case does not exercise it" % (later, cum), label)


def node_partial(n):
    """True when an exception node of a listener record, or any of its suppressed / cause nodes, is marked partial (the renderer's sf_partial, written here)."""
    if not isinstance(n, dict): return False
    return bool(n.get("partial")) or any(node_partial(s) for s in (n.get("suppressed") or [])) or node_partial(n.get("cause"))


def _lb(s):
    return re.sub(r"\r\n|\r|\n", "\n", s)


def _full(d, k):
    t = d.get(k)
    if not isinstance(t, str): return None
    n = d.get(k + "_len")
    return t if n is None or n == len(_lb(t).encode("utf-8", "replace")) else None


def _same(d, k, xn):
    t = d.get(k)
    if not isinstance(t, str): return False
    n, h = d.get(k + "_len"), d.get(k + "_sha")
    if n is not None and h is not None:
        b = xn.encode("utf-8", "replace")
        return xn.startswith(_lb(t)) and (len(b), hashlib.sha256(b).hexdigest()) == (n, h)
    return xn == _lb(t)


def pick_failure(rec, xtype, xmsg):
    """The failure of a listener record that the renderer uses for an XML failure element, written here independently from the rule of
    sf_pick in sep/runner/ck_run.py: the FIRST failure of the record whose type (dtype or top.type) is the XML type and whose text matches
    the XML message in one of these forms, in this order: xm (or dtype + ': ' + dmsg when xm is missing), ts, dmsg, top.message,
    top.type + ': ' + top.message, then the same texts with white space folded. A long field stored as prefix + _len + _sha matches by length
    and hash. None when no failure matches (the renderer then takes the text path)."""
    xn = _lb(xmsg or ""); xf = re.sub(r"\s+", " ", xmsg or "").strip()
    fold = lambda s: re.sub(r"\s+", " ", s or "").strip()
    for f in (rec.get("failures") or []):
        if not isinstance(f, dict): continue
        top = f.get("top") if isinstance(f.get("top"), dict) else {}
        if xtype is not None and xtype not in (f.get("dtype"), top.get("type")): continue
        built = (f["dtype"] + ": " + _lb(f["dmsg"])) if f.get("xm") is None and isinstance(f.get("dtype"), str) and _full(f, "dmsg") is not None else None
        if (_same(f, "xm", xn) or (built is not None and xn == built) or _same(f, "ts", xn) or _same(f, "dmsg", xn) or _same(top, "message", xn)
                or (_full(top, "message") is not None and isinstance(top.get("type"), str) and xn == top["type"] + ": " + _lb(top["message"]))
                or any(_full(src, k) is not None and fold(src[k]) == xf for src, k in ((f, "xm"), (f, "ts"), (f, "dmsg"), (top, "message")))):
            return f
    return None


def record_partial(jdoc, key, n, want, xfail):
    """E7 (b): True when the failure the renderer PICKS for this XML failure has a partial node (itself, a suppressed or a cause node). As in
    filter_results: only records of kind "test" count; when the number of records of (class, test) differs from the number of its failed
    testcases no record is used; else the n-th failed testcase of (class, test) gets the n-th record, and within it pick_failure() chooses the
    failure from the testcase's first <failure> element (else its first <error>). Only that failure is looked at, not every failure of the test.
    key = (full class name, test name); xfail = (tag, type, message) of that element."""
    if not isinstance(jdoc, dict) or not xfail: return False
    recs = [r for r in json_index(jdoc).get(key, []) if r.get("kind") == "test"]
    if not recs or want != len(recs) or not 0 <= n < len(recs): return False
    f = pick_failure(recs[n], xfail[1], xfail[2])
    return f is not None and node_partial(f.get("top"))


def read_json(resdir):
    p = os.path.join(resdir, "ck-failures.json")
    if not os.path.isfile(p): return None, "absent"
    try: return json.load(open(p, encoding="utf-8")), "present"
    except Exception as e: return None, "unreadable: %s" % type(e).__name__


def json_index(doc):
    idx = {}
    if isinstance(doc, dict):
        for r in doc.get("records") or []:
            if isinstance(r, dict): idx.setdefault((r.get("class"), r.get("test")), []).append(r)
    return idx


def nl(s):
    return None if s is None else s.replace("\r\n", "\n").replace("\r", "\n")


def string_fields(fobj):
    """Every string-valued field of the JSON failure object and of its `top` node, named `failure.<key>` / `top.<key>` (the listener's key
    names are not frozen: Writer A's version uses dmsg, ts, message; the draft used dmsg and str). *_sha and *_len keys are not text."""
    out = {}
    for prefix, node in (("failure", fobj), ("top", (fobj or {}).get("top"))):
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(v, str) and not k.endswith(("_sha", "_len")) and k not in ("kind", "class", "test"): out["%s.%s" % (prefix, k)] = v
    return out


def forms_matched(xml_msg, xml_type, fobj):
    """Names of the JSON string fields (and of type + ': ' + message combinations) that the XML message equals (line ends normalised)."""
    fields = string_fields(fobj); top = fobj.get("top") or {}
    for pre, node in (("failure", fobj), ("top", top)):
        t, m = node.get("dtype" if pre == "failure" else "type"), node.get("dmsg" if pre == "failure" else "message")
        if isinstance(t, str) and isinstance(m, str): fields["%s type+': '+message" % pre] = t + ": " + m
    return [k for k, v in fields.items() if nl(v) == nl(xml_msg)]


def clip(s, n=240):
    if s is None: return "null"
    j = json.dumps(s, ensure_ascii=True)
    return j if len(j) <= n else j[:n] + "...(+%d chars)" % (len(j) - n)


def cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ").replace("`", "'")


class Report:
    def __init__(self): self.checks, self.dirs, self.notes = [], {}, []
    def add(self, cid, status, detail, scope=""): self.checks.append({"id": cid, "scope": scope, "status": status, "detail": detail})


def analyse(label, resdir, m, ws, prod, supports_paths, plain_dir, show, rep, tmp, expect=False):
    jdoc, jstate = read_json(resdir)
    nojson = jstate != "present"
    xml, rawxml = read_xml(resdir)
    d = {"dir": resdir, "json": jstate, "xml_failures": len(xml), "raw_xml": rawxml}
    rep.dirs[label] = d
    # E7 (b): per (full class, test) the renderer's XML element of each failed testcase, in file order: the first <failure>, else the first <error>
    xel, seen_k = {}, {}
    for cls_, name_, fl_ in xml:
        xel.setdefault((cls_, name_), []).append(next((f for f in fl_ if f[0] == "failure"), None) or next((f for f in fl_ if f[0] == "error"), None))
    # Q9 / E10: in a run declared with --expect-listener every task folder needs a usable listener file, with or without failures (the case of a
    # task with failures and no file at all is the unconditional A-json FAIL further down)
    # "usable" is the renderer's own verdict (load_structured, no mtime limit as in this direct call): Q9 exists to catch a silent fallback to text
    try: sfd, uwhy = m.load_structured(resdir, 0)
    except Exception as e: sfd, uwhy = None, "load_structured raised %s" % type(e).__name__
    usable = sfd is not None; d["json_usable"] = usable; d["json_unusable_why"] = uwhy
    ustate = jstate if nojson else ("present but the renderer does not use it (%s)" % uwhy)
    if expect and not usable and not (label == "test" or len(xml) > 0):
        rep.add("A-json", "FAIL", "declared listener run (--expect-listener): ck-failures.json of the `%s` task is %s (0 failed testcases); the listener's file must be there and usable" % (label, ustate), label)
    if isinstance(jdoc, dict): listener_file_checks(label, resdir, jdoc, rep)
    if isinstance(jdoc, dict) and xml: xm_checks(label, resdir, jdoc, xml, rep)
    if label in KILLED_TASKS and isinstance(jdoc, dict) and jdoc.get("complete") is True and not (jdoc.get("records") or []):
        rep.add("J", "INFO", "the listener wrote complete:true with an empty record list for a task whose test JVM was killed or hung; no_records_for_failed_task=%s (listener side; do not read it as 'no failures'). Renderer source: %s" % (jdoc.get("no_records_for_failed_task"), RENDERER_MENTIONS), label)
    if not xml and not glob.glob(os.path.join(resdir, "TEST-*.xml")):
        rep.add("X1", "NOTE", "no TEST-*.xml in this folder (expected for a task whose JVM was killed); nothing to render", label); return
    wd, td = os.path.join(tmp, label + "_with"), os.path.join(tmp, label + "_text")
    copy_results(resdir, wd, True); copy_results(resdir, td, False)
    try:
        W = render(m, wd, ws, prod, supports_paths); T = render(m, td, ws, prod, supports_paths)
    except Exception as e:
        rep.add("S", "FAIL", "renderer raised %s: %s" % (type(e).__name__, str(e)[:200]), label); return
    d["with"], d["text"] = W, T
    for tag, R in (("with data", W), ("text", T)):
        if R["extra"]: rep.add("S", "NOTE", "%s rendering has %d line(s) that are not part of a FAIL group, first: %s" % (tag, len(R["extra"]), clip(R["extra"][0], 120)), label)
        if R["paths"] is not None and len(R["paths"]) != len(R["groups"]):
            rep.add("S", "FAIL", "%s rendering: %d paths entries for %d FAIL groups" % (tag, len(R["paths"]), len(R["groups"])), label)
        if R["failed"] != len(R["groups"]): rep.add("S", "NOTE", "%s rendering: failed=%d but %d FAIL groups" % (tag, R["failed"], len(R["groups"])), label)
    if len(W["groups"]) != len(T["groups"]): rep.add("S", "FAIL", "the two renderings differ in the number of failures (%d with data, %d text)" % (len(W["groups"]), len(T["groups"])), label)
    if T["paths"] is not None:
        bad = [p for p in T["paths"] if not (isinstance(p, dict) and p.get("path") == "text")]
        rep.add("S", "FAIL" if bad else "PASS", ("%d of %d paths are not \"text\" with the JSON removed, first: %s" % (len(bad), len(T["paths"]), clip(json.dumps(bad[0]), 200)))
                if bad else "with the JSON removed every path is \"text\" (%d)" % len(T["paths"]), label)
    if W["paths"] is None: rep.add("S", "INFO", "the renderer has no `paths` parameter: the path taken cannot be reported, checks A is skipped", label)
    n = min(len(W["groups"]), len(T["groups"]))
    cases = []
    for i in range(n):
        gw, gt = W["groups"][i], T["groups"][i]
        pw = W["paths"][i] if W["paths"] is not None and i < len(W["paths"]) else None
        pt = T["paths"][i] if T["paths"] is not None and i < len(T["paths"]) else None
        cls, test = key_of(gw, pw); ent = TABLE.get(cls)
        diff = [r for r in ROW_NAMES if gw.get(r) != gt.get(r)]
        c = {"class": cls, "test": test, "path_with": (pw or {}).get("path"), "why_with": (pw or {}).get("why"), "path_text": (pt or {}).get("path"),
             "expected_path": ent["path"] if ent else None, "diff_rows": diff, "with": gw, "text": gt, "listed": bool(ent)}
        cases.append(c)
        sid = "%s.%s" % (cls, test); key_ = (cls, test)
        # A: the path. Observed-structured cases MUST be structured when the JSON is present (FAIL otherwise); observed-text, table-text and partial-record cases
        # MUST be text (E7); a case with no expectation stays information, with its path and reason (E8).
        if W["paths"] is not None and not nojson:
            key = (cls, test); pw_ = c["path_with"]; exp = c["expected_path"]
            fk_ = (str((pw or {}).get("class", "")), str((pw or {}).get("test", ""))); occ = seen_k.get(fk_, 0); seen_k[fk_] = occ + 1
            xl = xel.get(fk_, [])
            partial = record_partial(jdoc, fk_, occ, len(xl), xl[occ] if occ < len(xl) else None)   # E7 (b): the PICKED record failure is partial
            c["record_partial"] = partial
            if key in OBSERVED_STRUCTURED:
                ok = pw_ == "structured" and not partial
                rep.add("A", "PASS" if ok else "FAIL", "%s: %s (observed structured in two real runs); path taken: %s (%s)%s%s" % (
                    sid, "structured as before" if ok else ("MUST NOT use a partial record" if partial and pw_ == "structured" else "MUST be structured"), pw_, c["why_with"],
                    " [the listener record is partial]" if partial else "", "" if jstate == "present" else " [JSON %s]" % jstate), label)
            elif key in OBSERVED_TEXT or exp == "text":
                # E7 (a): the OBSERVED-TEXT branch (and TABLE path="text", today the same single case): the text path is PASS (was INFO), the record path FAIL (was NOTE)
                ok = pw_ == "text"
                rep.add("A", "PASS" if ok else "FAIL", "%s: %s; %s; path taken: %s (%s)%s" % (
                    sid, "observed on the text path in real runs" if key in OBSERVED_TEXT else "the table expects the text path",
                    "text path as required" if ok else "MUST take the text path", pw_, c["why_with"], " [the picked listener record is partial]" if partial else ""), label)
            elif partial and pw_ == "structured":
                # E7 (b): any case whose picked record is partial and that took the record path is a FAIL
                rep.add("A", "FAIL", "%s: the picked listener record is partial but the record path was taken (a partial record must never be used; table says %s); why: %s" % (sid, exp, c["why_with"]), label)
            else:
                # E7 (c), E8: no expectation (also `either` with a partial record that took the text path): INFO with the path and the reason, never promoted
                rep.add("A", "INFO", "%s: no path expectation (table says %s); path taken: %s (%s)%s" % (sid, exp, pw_, c["why_with"], " [the picked listener record is partial: the text path is the only allowed one]" if partial else ""), label)
        if ent and ent.get("forged"):
            tokens = lambda g: (FORGED_CAUSE in (g.get("causes") or ""), any(t in (g.get("at") or "") for t in FORGED_FRAMES))
            wc, wf = tokens(gw); tc_, tf = tokens(gt)
            # E8: B1 and B3 are PASS only when the with-data rendering really took the structured path (else the text path is what was looked at)
            on_struct = W["paths"] is None or c["path_with"] == "structured"
            rep.add("B1", "SKIP" if nojson else ("FAIL" if (wc or wf or not on_struct) else "PASS"), "%s: %s fake cause shown=%s fake frame shown=%s%s" % (
                sid, "with data" if jstate == "present" else "JSON ABSENT (text path only)", wc, wf, "" if on_struct or nojson else " [took the %s path, not structured: proves nothing]" % c["path_with"]), label)
            seen = tc_ or tf
            strict = test == "forgedLf"
            rep.add("B2", "PASS" if seen else ("FAIL" if strict else "NOTE"),
                    "%s: text path shows fake cause=%s fake frame=%s%s" % (sid, tc_, tf, "" if seen or strict else " (the old parser did not see this line end either: this variant proves nothing)"), label)
            real = REAL_CAUSE in (gw.get("causes") or "")
            rep.add("B3", "SKIP" if nojson else ("PASS" if real and on_struct else "FAIL"), "%s: with data the real cause row %s%s" % (
                sid, "shows %s" % REAL_CAUSE if real else "does not show the real cause: " + clip(gw.get("causes"), 160), "" if on_struct or nojson else " [took the %s path, not structured: proves nothing]" % c["path_with"]), label)
        elif ent is not None and cls != "PassingAndSkippedTest":
            allow = ALLOW.get((cls, test), {}); extra = [r for r in diff if r not in allow]; ok_diff = [r for r in diff if r in allow]
            vals = lambda rows: " || ".join("%s: with data %s / text %s" % (r, clip(str(gw.get(r)), 160), clip(str(gt.get(r)), 160)) for r in rows)
            # E8: for a case that must be structured, equal rows prove nothing when the with-data rendering fell back to text (both renderings are then the text path)
            vacuous = (not nojson and W["paths"] is not None and (key_ in OBSERVED_STRUCTURED or ent["path"] == "structured") and c["path_with"] != "structured")
            if ent.get("cmp") == "info": rep.add("C", "INFO", "%s: hostile-exception case, rows %s (not compared strictly)" % (sid, ("differ in " + ",".join(diff)) if diff else "equal"), label)
            elif extra: rep.add("C", "FAIL", "%s: rows differ in %s; %s" % (sid, ",".join(extra), vals(extra)), label)
            elif vacuous: rep.add("C", "FAIL", "%s: rows are compared, but the with-data rendering took the %s path, not structured: the comparison is vacuous" % (sid, c["path_with"]), label)
            elif ok_diff: rep.add("C", "INFO", "%s: ACCEPTED difference in %s (%s); %s" % (sid, ",".join(ok_diff), "; ".join(allow[r] for r in ok_diff), vals(ok_diff)), label)
            else: rep.add("C", "PASS", "%s: rows equal" % sid, label)
        elif ent is None:
            rep.add("C", "FAIL" if diff else "PASS", "%s (not in the table): rows %s" % (sid, ("differ in " + ",".join(diff)) if diff else "equal"), label)
    d["cases"] = cases
    if not usable and (label == "test" or d["xml_failures"] > 0):      # E10: no silent fallback: a task with failures and no usable JSON is never a pass
        rep.add("A-json", "FAIL", "ck-failures.json is %s next to the XML of the `%s` task (%d failed testcases), so no failure could take the structured path. One cause to check first: the listener steps aside "
                "when the configuration cache is requested (look at the Gradle arguments in gradle-init.cmd for --configuration-cache).%s" % (ustate, label, d["xml_failures"],
                " The per-case checks A, B1, B3 and A-min are skipped for this task." if nojson else ""), label)
    elif W["paths"] is None:
        rep.add("A", "FAIL", "the renderer has no `paths` parameter: the structured path cannot be shown, so the headline claim cannot be checked", label)
    elif label == "test":
        nstruct = sum(1 for c in cases if c["path_with"] == "structured")
        rep.add("A-min", "PASS" if nstruct >= MIN_STRUCTURED else "FAIL", "%d of %d failures took the structured path with the JSON %s (minimum %d)" % (nstruct, len(cases), jstate, MIN_STRUCTURED), label)
    if label in ("testChains", "testBudget") and not nojson:
        bodies_b = xml_bodies(resdir)
        if len(bodies_b) == len(cases): budget_checks(label, [(c["class"], c["test"], c["path_with"], c["why_with"]) for c in cases], bodies_b, rep)
        else: rep.add("BG", "FAIL", "XML and FAIL groups cannot be aligned", label)
    # G: golden checks computed from the XML trace of each failure (Java version independent), on BOTH renderings
    bodies = xml_bodies(resdir)
    if len(bodies) != len(W["groups"]): rep.add("G", "FAIL", "%d failed testcases in the XML but %d FAIL groups: golden checks cannot be aligned" % (len(bodies), len(W["groups"])), label)
    else:
        n_big = 0
        for i, (bc, bn, body) in enumerate(bodies):
            cls = bc.split(".")[-1]; sid = "%s.%s" % (cls, bn); ent = TABLE.get(cls) or {}
            if ent.get("forged"): continue                       # the fake frames in the message would count here
            total, vis = xml_counts(body)
            for tag, R in (("with data", W), ("text", T)):
                g_ = R["groups"][i]
                prob = at_problem(g_.get("at"), vis)
                om = g_.get("omitted"); want = total - vis
                oprob = None if om == str(want) else "omitted %s, expected %d (frames in the XML trace %d, in visible files %d)" % (om, want, total, vis)
                for cid, pr in (("G-at", prob), ("G-omit", oprob)):
                    st = "PASS" if pr is None else ("INFO" if ent.get("cmp") == "info" else "FAIL")
                    rep.add(cid, st, "%s [%s]: %s" % (sid, tag, pr or "ok (visible %d, total %d)" % (vis, total)), label)
            if vis > 10: n_big += 1
        if label == "test": rep.add("G-cover", "PASS" if n_big >= 3 else "FAIL", "%d failures with more than 10 visible frames in the XML trace (need at least 3, otherwise the (+N more) rule is not exercised)" % n_big, label)
    # failures the table expects but that have no FAIL group, for classes that are in this folder at all (information)
    seen_keys = {(c["class"], c["test"]) for c in cases}
    xml_classes = {x[0].split(".")[-1] for x in xml} | {c for c in all_classes(resdir)}
    for cls, ent in TABLE.items():
        if cls not in xml_classes: continue
        for t in ent["tests"]:
            if (cls, t) not in seen_keys: rep.add("M", "INFO", "%s.%s is expected to fail but has no FAIL group" % (cls, t), label)
    for t in TABLE["ForgedNestedTest"]["tests"]:           # a forged test without a FAIL group would make B1 pass for nothing
        if "ForgedNestedTest" in xml_classes and ("ForgedNestedTest", t) not in seen_keys: rep.add("B1", "FAIL", "ForgedNestedTest.%s has no FAIL group in the rendering: B1 would be vacuous" % t, label)
    rep.forged_seen = getattr(rep, "forged_seen", False) or "ForgedNestedTest" in xml_classes
    for cls in sorted(c for c, _ in seen_keys if c not in TABLE): rep.add("M", "INFO", "class %s is not in the table" % cls, label)
    for c in cases:
        if c["class"] == "PassingAndSkippedTest": rep.add("P", "FAIL", "PassingAndSkippedTest.%s has a FAIL group" % c["test"], label)
    d["run"], d["skipped"], d["failed"] = W["run"], W["skipped"], W["failed"]
    # D: raw message forms
    idx = json_index(jdoc); rows = []
    for (cn, name, fl) in xml:
        recs = idx.get((cn, name)) or []
        fobjs = [f for r in recs for f in (r.get("failures") or [])]
        for k, (tag, typ, msg) in enumerate(fl):
            fo = fobjs[k] if k < len(fobjs) else None
            top = (fo or {}).get("top") or {}
            rows.append({"class": cn, "test": name, "tag": tag, "xml_type": typ, "xml_message": msg, "json_dtype": (fo or {}).get("dtype"), "json_dmsg": (fo or {}).get("dmsg"),
                         "json_top_type": top.get("type"), "json_top_message": top.get("message"), "json_fields": string_fields(fo) if fo else None,
                         "json_failure_keys": sorted(fo) if fo else None, "json_top_keys": sorted(top) if top else None,
                         "json_record": fo is not None, "xml_equals": forms_matched(msg, typ, fo) if fo else None, "n_xml_failures": len(fl), "n_json_failures": len(fobjs)})
    d["forms"] = rows
    d["shown"] = rows[:show]
    # E: listener leaves the XML alone
    if plain_dir:
        pd = os.path.join(plain_dir, label)
        if not os.path.isdir(pd): pd = plain_dir if os.path.basename(plain_dir.rstrip("/")) == label else pd
        if os.path.isdir(pd):
            pxml, _ = read_xml(pd)
            norm = lambda x: sorted((a, b, tuple((t, ty, nl(ms)) for (t, ty, ms) in f)) for (a, b, f) in x)
            same = norm(xml) == norm(pxml)
            rep.add("E", "PASS" if same else "FAIL", "failed testcases (class, test, tag, type, message) %s between the run with and without the init script (%d vs %d)" %
                    ("equal" if same else "DIFFER", len(xml), len(pxml)), label)
        else: rep.add("E", "SKIP", "no plain results for this task", label)


def markdown(rep, args, out):
    L = ["# H12 structured-failure acceptance", "",
         "Renderer: `%s` (sha256 %s). Project: `%s`." % (args.renderer, out["renderer_sha256"][:16], args.project), "",
         "Path expectations (check A, TABLE, OBSERVED_STRUCTURED and OBSERVED_TEXT in accept.py): an observed-structured case that is not structured is a FAIL, an observed-text case on the text path is a PASS and on the record path a FAIL; any case whose picked listener record is partial and that takes the record path is a FAIL; a case with no expectation (`either` included) is information (path and reason are listed).", ""]
    nfail = sum(1 for c in rep.checks if c["status"] == "FAIL")
    L += ["**Result: %s** (%d FAIL, %d PASS, %d INFO/NOTE)" % ("FAILED" if nfail else "no check failed", nfail, sum(1 for c in rep.checks if c["status"] == "PASS"),
                                                              sum(1 for c in rep.checks if c["status"] in ("INFO", "NOTE"))), ""]
    L += ["## Check summary", "", "| check | scope | PASS | FAIL | INFO/NOTE |", "|---|---|---|---|---|"]
    keys = sorted({(c["id"], c["scope"]) for c in rep.checks})
    for k in keys:
        cs = [c for c in rep.checks if (c["id"], c["scope"]) == k]
        L.append("| %s | %s | %d | %d | %d |" % (k[0], k[1], sum(c["status"] == "PASS" for c in cs), sum(c["status"] == "FAIL" for c in cs), sum(c["status"] in ("INFO", "NOTE") for c in cs)))
    L += ["", "## Failed checks", ""]
    bad = [c for c in rep.checks if c["status"] == "FAIL"]
    L += ["- **%s** [%s] %s" % (c["id"], c["scope"], cell(c["detail"])) for c in bad] or ["none"]
    for label, d in rep.dirs.items():
        L += ["", "## Task `%s`" % label, "", "JSON file: %s. XML failed testcases: %d. Renderer: run=%s failed=%s skipped=%s." % (d["json"], d["xml_failures"], d.get("run"), d.get("failed"), d.get("skipped"))]
        if "cases" not in d: continue
        L += ["", "| class.test | expected path | path with data | text path | rows that differ | note |", "|---|---|---|---|---|---|"]
        for c in d["cases"]:
            ent = TABLE.get(c["class"]) or {}
            L.append("| %s | %s | %s | %s | %s | %s |" % (cell("%s.%s" % (c["class"], c["test"])), c["expected_path"], c["path_with"], c["path_text"], ",".join(c["diff_rows"]) or "-", cell(ent.get("note", ""))))
        L += ["", "### D: raw message forms (first %d failures in detail)" % len(d["shown"]), ""]
        for r in d["shown"]:
            L += ["~~~text", "%s.%s  [%s]" % (r["class"].split(".")[-1], r["test"], r["tag"]), "  xml type    : %s" % clip(r["xml_type"]), "  xml message : %s" % clip(r["xml_message"]),
                  "  json dtype  : %s" % clip(r["json_dtype"]), "  json dmsg   : %s" % clip(r["json_dmsg"]), "  json top.type    : %s" % clip(r["json_top_type"]),
                  "  json top.message : %s" % clip(r["json_top_message"])] + ["  json %-14s: %s" % (k, clip(v)) for k, v in sorted((r["json_fields"] or {}).items()) if k not in ("failure.dtype", "failure.dmsg", "top.type", "top.message")] + [
                  "  json keys of the failure object: %s" % (r["json_failure_keys"],), "  json keys of its top node      : %s" % (r["json_top_keys"],),
                  "  xml message equals: %s" % (r["xml_equals"] if r["json_record"] else "(no JSON record)"), "~~~", ""]
        L += ["### D: which JSON field the XML message equals, all failures", "", "| class.test | XML message equals (line ends normalised) |", "|---|---|"]
        for r in d["forms"]:
            L.append("| %s | %s |" % (cell("%s.%s" % (r["class"].split(".")[-1], r["test"])), cell(", ".join(r["xml_equals"]) if r["xml_equals"] else ("NONE of the forms" if r["json_record"] else "no JSON record"))))
        L += ["", "### Line ends in the raw XML bytes", "", "| file | bytes | CR as decimal entity | CR as hex entity | LF as entity | literal CR | literal LF |", "|---|---|---|---|---|---|---|"]
        for f, e in d["raw_xml"].items(): L.append("| %s | %s | %s | %s | %s | %s | %s |" % (cell(f), e["bytes"], e["&#13;"], e["&#xD;"], e["&#10;"], e["literal CR"], e["literal LF"]))
        L += ["", "<details><summary>Rows of every failure, with data and text (full)</summary>", ""]
        for c in d["cases"]:
            L += ["~~~text", "== %s.%s  path with data=%s  text=%s" % (c["class"], c["test"], c["path_with"], c["path_text"])]
            for tag in ("with", "text"):
                g = c[tag]; L.append("[%s]" % ("with data" if tag == "with" else "text path"))
                L += ["  " + (g.get("fail") or "")[:600], "      at: " + (g.get("at") or "")[:600], "      causes: " + (g.get("causes") or "")[:600], "      omitted frames: " + str(g.get("omitted"))]
            L += ["~~~", ""]
        L += ["</details>"]
    L += ["", "## All checks", "", "| id | scope | status | detail |", "|---|---|---|---|"]
    L += ["| %s | %s | %s | %s |" % (c["id"], c["scope"], c["status"], cell(c["detail"])[:400]) for c in rep.checks]
    return "\n".join(L) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True); ap.add_argument("--renderer", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--plain"); ap.add_argument("--listener"); ap.add_argument("--show", type=int, default=8); ap.add_argument("results", nargs="+")
    ap.add_argument("--expect-listener", action="store_true", dest="expect_listener",
                    help="the results are DECLARED to come from a run with the listener: every task folder must have a usable ck-failures.json (Q9)")
    args = ap.parse_args(argv)
    for p in (args.project, args.renderer):
        if not os.path.exists(p): print("accept.py: %s does not exist" % p, file=sys.stderr); return 2
    dirs = find_dirs(args.results)
    if not dirs: print("accept.py: no folder with TEST-*.xml or ck-failures.json under %s" % args.results, file=sys.stderr); return 2
    os.makedirs(args.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="h12_accept_")
    try:
        try:
            m = load_renderer(os.path.abspath(args.renderer), os.path.join(tmp, "r"))
            ws = os.path.join(tmp, "ws"); prod = make_workspace(os.path.abspath(args.project), ws)
        except Setup as e: print("accept.py: " + str(e), file=sys.stderr); return 2
        global VISIBLE_NAMES, RENDERER_MENTIONS, LISTENER_CONSTANTS
        try: rtext = open(args.renderer, encoding="utf-8").read()
        except OSError: rtext = ""
        hits = [i + 1 for i, l in enumerate(rtext.splitlines()) if "no_records_for_failed_task" in l]
        RENDERER_MENTIONS = ("mentions no_records_for_failed_task on line(s) %s (the reason it records is in record.json failure_paths; see the paths entries)" % hits[:5]) if hits else "does not mention no_records_for_failed_task (it records nothing about the flag yet)"
        if args.listener:
            ltext = open(args.listener, encoding="utf-8").read()
            for k in list(LISTENER_CONSTANTS):
                m_ = re.search(r"\b%s\s*=\s*(\d+)" % k, ltext)
                if not m_: print("accept.py: cannot read %s from %s" % (k, args.listener), file=sys.stderr); return 2
                LISTENER_CONSTANTS[k] = int(m_.group(1))
        VISIBLE_NAMES = {f for _, _, fs in os.walk(os.path.join(ws, "app", "src", "test")) for f in fs} - prod
        supports = "paths" in inspect.signature(m.filter_results).parameters
        rep = Report()
        fsrc = os.path.join(os.path.abspath(args.project), "src", "test", "java", "example", "h12", "ForgedNestedTest.java")
        try: ftext = open(fsrc, encoding="utf-8").read()
        except OSError: ftext = ""
        missing = [t for t in (FORGED_CAUSE,) + FORGED_FRAMES if t not in ftext]
        rep.add("B0", "FAIL" if missing else "PASS", ("the tokens %s are not in %s: B1/B2 would test nothing" % (missing, fsrc)) if missing else "the forged tokens occur in ForgedNestedTest.java", "project")
        for label, d in dirs:
            analyse(label, d, m, ws, prod, supports, os.path.abspath(args.plain) if args.plain else None, args.show, rep, tmp, args.expect_listener)
        if not getattr(rep, "forged_seen", False): rep.add("B1", "FAIL", "no results folder contains ForgedNestedTest: the forged-nested check could not run", "all")
        out = {"renderer": args.renderer, "renderer_sha256": hashlib.sha256(open(args.renderer, "rb").read()).hexdigest(), "supports_paths": supports,
               "prod_names": sorted(prod), "checks": rep.checks, "tasks": rep.dirs, "failed_checks": sum(1 for c in rep.checks if c["status"] == "FAIL")}
        with open(os.path.join(args.out, "accept.json"), "w") as fh: json.dump(out, fh, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else str(o))
        md = markdown(rep, args, out)
        with open(os.path.join(args.out, "accept.md"), "w") as fh: fh.write(md)
        print(md)
        return 1 if out["failed_checks"] else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""H10 real-Gradle acceptance run (stdlib only): feed the REAL JUnit XML of the synthetic Gradle project through the H10 renderer.

usage:
  accept_h10.py --project sep/acceptance/h10real/project --renderer sep/runner/ck_run.py --out OUTDIR [--expect-listener] [--show N] RESULTS_DIR

--expect-listener: the run is DECLARED to be a run with the structured-failure listener (init script); the flag is the ONLY way to declare it (a
ck-failures.json that happens to lie in RESULTS_DIR does not make a listener run, so a vanished file can never look like the control). In a declared
run: the renderer MUST have the `paths` parameter (else exit 2, E2); L-file is FAIL when ck-failures.json is missing or unusable (Q9); B-nested is
PASS or FAIL, never INFO (E3, Q10); R allows exactly one recorded departure and FAILs with none (E4, R25). Without the flag the script is the
control of ci/mutation-h10c: B-nested INFO, no departure allowed, no L-file check.

RESULTS_DIR: a folder with TEST-*.xml (e.g. build/test-results/test) or its parent. Exit 0: every check passed (INFO lines do not count);
exit 1: a real check failed; exit 2: a setup problem (renderer will not load, no XML, no test sources).

How the renderer is loaded: the file is copied to <scratch>/runner/ck_run.py next to stub modules sb_ws, role_hook, redact, handoff (messages
pass through unchanged, every test file is readable, nothing is redacted), as sep/.../tools/check_render.py and the H12 accept.py do.
The workspace holds the project's REAL test sources under app/src/test/java (NOT empty files: the renderer reads the words of the sources to
build the allowed names, so empty files would make every name `withheld`); the production file names of the project are prod_names.
filter_results(resdir, ws, guard, ref, prod_names, rule) returns (lines, run, failed, skipped); the report of the real program prints
"  " + each line (6 leading spaces for the rows), which is rebuilt here for the splitlines() checks.

Checks (status PASS / FAIL / INFO; only FAIL gives exit 1):
  S    sanity: the renderer's failed count equals the number of failed testcases of the XML; every test the project is meant to fail is in the XML
       and in the report; the tests that pass or skip are not in the report; the report has as many lines as str.splitlines() finds.
  P    probes (the checks would be vacuous otherwise): the XML really holds more than 10 visible frames, more than 3 causes, a cause entry over
       300 characters, a top message over 400, and each forged test really carries the fake text with its line-end bytes (LF, CR or CRLF,
       read from the RAW file bytes; a char reference counts as the character).
  A    every failure prints exactly the three rows after its FAIL line, in the order at / causes / omitted frames, nothing else.
  L-file (declared listener run only) the renderer's load_structured accepts ck-failures.json; else FAIL with its reason (Q9).
  R    (in a declared listener run EXACTLY one departure, ALLOWED_DEPARTURES, is required: none or another one is a FAIL; it is reported by name) rows of every ordinary test (BasicTest, CapsTest, LifecycleTest, ClassLevelTest, ZqHiddenNamesTest) equal a MODEL computed from the same
       XML (frames of visible test files, first 10, then `(+N more)`; causes = `Caused by:` lines from column 0 with a dotted type, first 3, each
       cut at 300; omitted = the other frame-shaped lines). The expected numbers come from the XML, not from constants.
  C    caps spelled out: at most 10 frames and `(+N more)` with the exact N; at most 3 causes; no cause entry over 300 characters, and the long
       cause entry is exactly 300; the FAIL line message is at most 400.
  B    SPEC 15 on forged messages, for Top / Copy (SPEC item 13 and item 17: strict) and Nested (not a verbatim copy: the accepted limit):
         B-lines  forged and twin blocks give the same number of lines with splitlines() (all three shapes, FAIL if not)
         B-rows   (Top, Copy) the rows of the forged test equal its twin's (frame files and count, `(+N more)`, cause count and types, omitted) and
                  no fake cause or frame text is in any row; the real test frame is still listed
         B-nested (Nested) run WITHOUT the listener: INFO only: both rows, and whether fake text shows (accepted limit, LIMITATIONS.md item 1).
                  run WITH the listener: PASS only when no fake text shows in the forged rows AND the forged and the twin case both took the
                  `structured` path; FAIL when fake text shows (on the structured path it is a defect, not an accepted limit) or when a case took
                  the text path (then nothing was proved). Never INFO.
  H    names withheld on real data: rendered again with the file ZqHiddenNamesTest.java missing from the workspace, its FAIL line has the withheld
       marker for class and test, `at: -`, and its omitted count is the old omitted plus the old listed frames; every other block is unchanged.
  E    (information) raw `message` attribute, `type` and first lines of the trace body of the first N failures; and a table of line-end bytes per XML file.
"""
import argparse, glob, importlib.util, inspect, json, os, re, shutil, sys, tempfile, xml.etree.ElementTree as ET

sys.dont_write_bytecode = True

# Tokens of MsgShapeTest.java (keep in step with that file). The fake frame lines carry line numbers no real frame can have.
FORGED_CAUSE = "ForgedCause"
FORGED_FRAMES = ("MsgShapeTest.java:9999", "MsgShapeTest.java:9998")
SHAPES = ("Top", "Copy", "Nested")
EOLS = (("Lf", b"\n"), ("Cr", b"\r"), ("Crlf", b"\r\n"))
HIDDEN_CLASS, HIDDEN_TEST, HIDDEN_FILE = "ZqHiddenNamesTest", "zqHiddenMethod", "ZqHiddenNamesTest.java"
WITHHELD = "‹withheld›"
# Tests the project is meant to fail (names, not numbers); the others pass or skip.
EXPECT_FAIL = {
    "BasicTest": ["comparisonFails", "assertTrueFails", "nullMessage", "nullPointer", "failsInsideProduction", "suppressedAndCause"],
    "CapsTest": ["manyVisibleFrames", "mixedVisibleAndProductionFrames", "fiveCauses", "longCauseMessage", "longTopMessage"],
    "LifecycleTest": ["bodyFailsFirst"],
    "ClassLevelTest": ["classMethod"],
    HIDDEN_CLASS: [HIDDEN_TEST],
    "TraceShapeTest": ["oneVisibleFrameNothingOmitted", "emptyTrace", "causeTypeWithoutPackage"],
    "MsgShapeTest": ["%s%s%s" % (k, s, e) for k in ("forged", "twin") for s in SHAPES for e, _ in EOLS],
}
# R25 / OD3 difference (a), approved 2026-12-19: where the record path was taken, the cause of this test shows as its real type plus the first line of
# the message, the text-path MODEL expects `-` (the package-less `NoDotType` cause is ignored). (class, test) -> (model value, record-path value).
# Applies ONLY to a listener run and ONLY where the test took the `structured` path; every other difference stays a FAIL.
ALLOWED_DEPARTURES = {("TraceShapeTest", "causeTypeWithoutPackage"): ("-", "example.h10real.TraceShapeTest$1: x")}
EXPECT_NOT_FAIL = {"BasicTest": ["passes", "skipped"], "ClassLevelTest": ["neverRuns"]}
MODEL_CLASSES = ("BasicTest", "CapsTest", "LifecycleTest", "ClassLevelTest", HIDDEN_CLASS, "TraceShapeTest")
STUBS = {
    "sb_ws": "def read_regular(p):\n    return open(p, 'rb').read()\ndef git(*a):\n    return b''\nGIT_DIR=''\n",
    "role_hook": "def check_path(rule, p, w):\n    return (True, '')\n",
    "redact": "IDENT=None\nMAX_REDACTIONS=99\ndef redact_type_and_message(t, a, b, c):\n    return t, False\ndef leak_hit(o, w):\n    return False\n",
    "handoff": "MAX_FAILURES = 8388608\nFAILURES_NAME = 'ck-failures.json'\n",   # the merged renderer reads these two at import (spec R2: one 8 MiB constant)
}
# frame shape and cause shape, written from AMENDMENTS_R3 (clarification of departure 3, departures 1 and 2), not copied from the renderer
FRAME_SHAPE = re.compile(r"at .+\((?:[^()]*:\d+|[^()]*\.(?:kt|java)|Native Method|Unknown Source|<generated>)\)")
FRAME_FILE = re.compile(r"\(([^():]+\.(?:kt|java)):(\d+)\)$")
CAUSE_SHAPE = re.compile(r"Caused by: [A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)+(?:: |$)")


class Setup(Exception):
    pass


def load_renderer(path, scratch):
    run = os.path.join(scratch, "runner"); os.makedirs(run)
    for n, src in STUBS.items():
        with open(os.path.join(scratch, n + ".py"), "w") as fh: fh.write(src)
    dst = os.path.join(run, "ck_run.py"); shutil.copyfile(path, dst)
    sys.path.insert(0, scratch)
    for n in STUBS: sys.modules.pop(n, None)
    old_argv = sys.argv
    try:
        spec = importlib.util.spec_from_file_location("ck_run_h10_under_acceptance", dst); m = importlib.util.module_from_spec(spec)
        sys.argv = ["ck_run"]
        spec.loader.exec_module(m)
    except Exception as e:
        raise Setup("cannot load the renderer %s with the stub modules: %s: %s" % (path, type(e).__name__, e))
    finally:
        sys.argv = old_argv
        if scratch in sys.path: sys.path.remove(scratch)
    if not hasattr(m, "filter_results"): raise Setup("the renderer has no filter_results")
    return m


def make_workspaces(project, scratch):
    """(ws_full, ws_hidden, prod_names, visible_basenames): real test sources; the second workspace lacks the hidden-names file."""
    src = os.path.join(project, "src", "test", "java")
    if not os.path.isdir(src): raise Setup("no test sources under %s" % src)
    out = []
    for label in ("ws_full", "ws_hidden"):
        dest = os.path.join(scratch, label, "app", "src", "test", "java"); shutil.copytree(src, dest)
        out.append(os.path.join(scratch, label))
    for dp, _, fs in os.walk(out[1]):
        for f in fs:
            if f == HIDDEN_FILE: os.remove(os.path.join(dp, f))
    prod = set()
    for dp, _, fs in os.walk(os.path.join(project, "src", "main", "java")): prod.update(f for f in fs if f.endswith((".java", ".kt")))
    vis = set()
    for dp, _, fs in os.walk(src): vis.update(f for f in fs if f.endswith((".java", ".kt")))
    return out[0], out[1], prod, vis - prod


def find_dir(arg):
    a = os.path.abspath(arg)
    if glob.glob(os.path.join(a, "TEST-*.xml")): return a
    for sub in sorted(glob.glob(os.path.join(a, "*", ""))):
        if glob.glob(os.path.join(sub, "TEST-*.xml")): return sub.rstrip("/")
    raise Setup("no TEST-*.xml under %s" % a)


def read_xml(resdir):
    """[record] per failed testcase in the order the renderer walks them, and raw line-end evidence per file."""
    recs, raw = [], {}
    for f in sorted(glob.glob(os.path.join(resdir, "TEST-*.xml"))):
        data = open(f, "rb").read()
        raw[os.path.basename(f)] = {"literal CR": data.count(b"\r"), "&#13;": data.count(b"&#13;"), "&#xD;": data.count(b"&#xD;") + data.count(b"&#xd;"),
                                    "&#10;": data.count(b"&#10;"), "literal LF": data.count(b"\n")}
        root = ET.parse(f).getroot()
        for tc in root.iter("testcase"):
            fl, er, sk = tc.find("failure"), tc.find("error"), tc.find("skipped")
            bad = fl if fl is not None else er
            cls, name = tc.get("classname", "").split(".")[-1], tc.get("name") or ""
            if bad is None:
                recs.append({"cls": cls, "name": name, "failed": False, "skipped": sk is not None}); continue
            seg = data.split(('name="%s"' % name).encode(), 1)
            region = seg[1].split(b"</testcase>", 1)[0] if len(seg) > 1 else b""
            recs.append({"cls": cls, "name": name, "failed": True, "skipped": sk is not None, "attr": bad.get("message") or "", "type": bad.get("type") or "",
                         "body": bad.text or "", "region": region, "file": os.path.basename(f), "n_failure_elements": len([c for c in tc if c.tag in ("failure", "error")])})
    return recs, raw


def render(m, resdir, ws, prod, paths=None):
    """paths: a list for the renderer's `paths` output (one dict per failed test: class, test, path, why), or None."""
    kw = {} if paths is None else {"paths": paths}
    lines, run, failed, skipped = m.filter_results(resdir, ws, (set(), set(), set(), "w"), "ref", set(prod), rule=object(), **kw)
    return lines, run, failed, skipped


def blocks_of(lines):
    """[[4 lines]] if the lines are exactly FAIL / at / causes / omitted repeated, else None."""
    if len(lines) % 4: return None
    out = [lines[i:i + 4] for i in range(0, len(lines), 4)]
    for b in out:
        if not (b[0].startswith("FAIL ") and b[1].startswith("    at: ") and b[2].startswith("    causes: ") and re.fullmatch(r"    omitted frames: \d+", b[3])): return None
    return out


def report_of(m, lines):
    one = getattr(m, "one_line", lambda t: t)
    return "\n".join(one("  " + l) for l in lines)


def model_rows(body, visible):
    """Expected rows of an ordinary single-line-message failure, from the XML trace only."""
    frames, dropped, causes = [], 0, []
    for line in body.split("\n"):
        s = line.strip(); flat = line.rstrip()
        if FRAME_SHAPE.fullmatch(s):
            mm = FRAME_FILE.search(s)
            if mm and mm.group(1) in visible: frames.append("%s:%s" % (mm.group(1), mm.group(2)))
            else: dropped += 1
        elif CAUSE_SHAPE.match(flat): causes.append(flat[len("Caused by:"):].strip()[:300])
    return {"frames": frames, "dropped": dropped, "causes_all": causes}


def at_text(frames): return (", ".join(frames[:10]) + (" (+%d more)" % (len(frames) - 10) if len(frames) > 10 else "")) if frames else "-"
def cause_text(causes): return " | ".join(causes[:3]) if causes else "-"


def rows(block): return {"at": block[1][len("    at: "):], "causes": block[2][len("    causes: "):], "omitted": int(block[3].split(": ")[1])}
def frame_list(at):
    if at == "-": return [], 0
    mm = re.search(r" \(\+(\d+) more\)$", at); more = int(mm.group(1)) if mm else 0
    return [x for x in (at[:mm.start()] if mm else at).split(", ") if x], more
def signature(r):
    fr, more = frame_list(r["at"])
    cs = [] if r["causes"] == "-" else r["causes"].split(" | ")
    return {"frame_files": [f.split(":")[0] for f in fr], "more": more, "cause_types": [c.split(":")[0] for c in cs], "omitted": r["omitted"]}
def fake_in(r): return [t for t in (FORGED_CAUSE,) + FORGED_FRAMES if t in r["at"] or t in r["causes"]]


class Report:
    def __init__(self): self.items = []
    def add(self, cid, status, what, detail=""): self.items.append({"id": cid, "status": status, "what": what, "detail": detail})
    def failed(self): return [i for i in self.items if i["status"] == "FAIL"]


def run_checks(m, resdir, wsf, wsh, prod, visible, show, listener=False, supports_paths=False):
    R = Report()
    recs, rawtab = read_xml(resdir)
    failures = [r for r in recs if r["failed"]]
    by = {(r["cls"], r["name"]): r for r in recs}
    paths = [] if supports_paths else None
    lines, run, failed, skipped = render(m, resdir, wsf, prod, paths)
    # E2: the path the renderer took for every failure, keyed (class, test); the renderer walks the testcases in the order read_xml does
    pmap, probs = {}, []
    if paths is not None:
        if len(paths) != len(failures): probs.append("renderer reported %d paths for %d failed testcases" % (len(paths), len(failures)))
        else:
            for rec, p in zip(failures, paths):
                if not (isinstance(p, dict) and p.get("test") == rec["name"] and str(p.get("class", "")).split(".")[-1] == rec["cls"]): probs.append("paths entry %r does not belong to %s.%s" % (p, rec["cls"], rec["name"])); continue
                pmap[(rec["cls"], rec["name"])] = p
    # ---- L-file (Q9): in a declared listener run the listener's file must be there and usable; else every failure silently took the text path
    if listener:
        # usable = the renderer's own verdict (load_structured, no mtime limit as in this direct call)
        try: sfd, uwhy = m.load_structured(resdir, 0)
        except Exception as e: sfd, uwhy = None, "load_structured raised %s" % type(e).__name__
        lbad_ = None if sfd is not None else ("not usable for the renderer: %s" % uwhy)
        texts = sorted({str(p.get("why")) for p in pmap.values() if p.get("path") == "text"})
        R.add("L-file", "FAIL" if lbad_ else "PASS", "declared listener run: ck-failures.json %s" % (lbad_ or "is present and usable"),
              "renderer's reasons for the text path: %s" % "; ".join(texts[:6]) if texts else "")
    # ---- S
    if failed != len(failures): probs.append("renderer failed=%d, XML failed testcases=%d" % (failed, len(failures)))
    if run != len(recs): probs.append("renderer run=%d, XML testcases=%d" % (run, len(recs)))
    for cls, names in EXPECT_FAIL.items():
        for n in names:
            if not by.get((cls, n), {}).get("failed"): probs.append("%s.%s is not a failure in the XML" % (cls, n))
    for cls, names in EXPECT_NOT_FAIL.items():
        for n in names:
            if by.get((cls, n), {}).get("failed"): probs.append("%s.%s failed in the XML but should not" % (cls, n))
    rep = report_of(m, lines)
    if len(rep.splitlines()) != len(lines): probs.append("report has %d lines by splitlines() but %d lines were produced" % (len(rep.splitlines()), len(lines)))
    R.add("S", "FAIL" if probs else "PASS", "sanity: counts, expected failures present, passing tests absent, splitlines()==lines (%d failures, %d testcases)" % (len(failures), len(recs)), "; ".join(probs))
    # ---- A
    blocks = blocks_of(lines)
    if blocks is None:
        R.add("A", "FAIL", "every failure prints exactly FAIL + at + causes + omitted frames, in that order", "the report lines are not whole 4-row blocks in that order (%d lines for %d failures); first lines: %r" % (len(lines), len(failures), lines[:5]))
        blocks = []
    elif len(blocks) != len(failures):
        R.add("A", "FAIL", "every failure prints exactly the three rows", "%d blocks for %d failed testcases" % (len(blocks), len(failures))); blocks = []
    else:
        R.add("A", "PASS", "every failure prints exactly FAIL + at + causes + omitted frames, in that order (%d blocks)" % len(blocks))
    grp = {}
    for rec, blk in zip(failures, blocks): grp[(rec["cls"], rec["name"])] = blk
    # ---- P (vacuity guards) and the models
    probe_bad, models = [], {}
    for rec in failures:
        if rec["cls"] in MODEL_CLASSES: models[(rec["cls"], rec["name"])] = model_rows(rec["body"], visible)
    mv = models.get(("CapsTest", "manyVisibleFrames"))
    if not mv or len(mv["frames"]) <= 10: probe_bad.append("manyVisibleFrames has %s visible frames in the XML (need more than 10)" % (len(mv["frames"]) if mv else "no"))
    mc = models.get(("CapsTest", "fiveCauses"))
    if not mc or len(mc["causes_all"]) <= 3: probe_bad.append("fiveCauses has %s causes in the XML (need more than 3)" % (len(mc["causes_all"]) if mc else "no"))
    ml = models.get(("CapsTest", "longCauseMessage"))
    longcause_raw = [l for l in by[("CapsTest", "longCauseMessage")]["body"].split("\n") if CAUSE_SHAPE.match(l)] if ("CapsTest", "longCauseMessage") in by and by[("CapsTest", "longCauseMessage")]["failed"] else []
    if not any(len(l[len("Caused by:"):].strip()) > 300 for l in longcause_raw): probe_bad.append("no cause line over 300 characters in the XML of longCauseMessage")
    ltm = by.get(("CapsTest", "longTopMessage"), {}).get("attr", "")
    if len(ltm) <= 400: probe_bad.append("longTopMessage attribute has %d characters (need more than 400)" % len(ltm))
    m1 = models.get(("TraceShapeTest", "oneVisibleFrameNothingOmitted")); m0 = models.get(("TraceShapeTest", "emptyTrace")); mn = models.get(("TraceShapeTest", "causeTypeWithoutPackage"))
    if not m1 or len(m1["frames"]) != 1 or m1["dropped"] != 0: probe_bad.append("oneVisibleFrameNothingOmitted: the XML does not hold exactly 1 visible frame and 0 other frames")
    if not m0 or m0["frames"] or m0["dropped"] != 0: probe_bad.append("emptyTrace: the XML holds frames")
    nb = by.get(("TraceShapeTest", "causeTypeWithoutPackage"), {}).get("body", "")
    if "\nCaused by: NoDotType: hello" not in nb: probe_bad.append("causeTypeWithoutPackage: the XML has no `Caused by: NoDotType` line")
    if not mn or mn["causes_all"]: probe_bad.append("causeTypeWithoutPackage: the model finds a cause (it should ignore the package-less type)")
    for shape in SHAPES:
        for e, eb in EOLS:
            rec = by.get(("MsgShapeTest", "forged" + shape + e))
            if not rec or not rec["failed"]: continue
            reg = rec["region"]
            for a, b in ((b"&#13;", b"\r"), (b"&#xD;", b"\r"), (b"&#xd;", b"\r"), (b"&#10;", b"\n"), (b"&#xA;", b"\n"), (b"&#xa;", b"\n")): reg = reg.replace(a, b)
            if (b"ForgedCause: boom" + eb + b"\tat") not in reg and (b"ForgedCause: boom" + eb + b"&#9;at") not in reg:
                probe_bad.append("forged%s%s: the raw XML does not hold the fake text followed by %r" % (shape, e, eb))
            elif e == "Cr" and b"boom\r\n" in reg: probe_bad.append("forged%s%s: the CR variant has CRLF in the raw XML" % (shape, e))
    R.add("P", "FAIL" if probe_bad else "PASS", "probes: the XML really holds a trace with 1 frame and omitted 0, an empty trace, a package-less cause type, >10 visible frames, >3 causes, a cause over 300, a top message over 400, and the forged text with its LF/CR/CRLF bytes", "; ".join(probe_bad))
    # ---- R and C
    rbad, n_r, departures = [], 0, []
    for key, mod in models.items():
        if key not in grp: continue
        n_r += 1; r = rows(grp[key]); exp_at = at_text(mod["frames"]); exp_c = cause_text(mod["causes_all"])
        if r["at"] != exp_at: rbad.append("%s.%s at: got %r expected %r" % (key + (r["at"], exp_at)))
        if r["causes"] != exp_c:
            ad = ALLOWED_DEPARTURES.get(key)
            if listener and ad and pmap.get(key, {}).get("path") == "structured" and exp_c == ad[0] and r["causes"] == ad[1]: departures.append((key, ad))
            else: rbad.append("%s.%s causes: got %r expected %r" % (key + (r["causes"][:120], exp_c[:120])))
        if r["omitted"] != mod["dropped"]: rbad.append("%s.%s omitted: got %d expected %d" % (key + (r["omitted"], mod["dropped"])))
    dep_txt = "; ".join("RECORDED DEPARTURE %s.%s causes: the record path shows %r, the text-path model expects %r (R25, OD3 difference (a))" % (k + (a[1], a[0])) for k, a in departures)
    if listener and sorted(k for k, _ in departures) != sorted(ALLOWED_DEPARTURES):
        # E4 (owner 2026-12-21): a declared listener run must show EXACTLY the one allowed departure; none means the record path was not taken for it
        pk = next(iter(ALLOWED_DEPARTURES)); pp = pmap.get(pk, {})
        rbad.insert(0, "the declared listener run shows %d of the 1 required departure (%s.%s took the %s path (%s)): exactly one recorded departure is required (E4, R25)" % (
            len(departures), pk[0], pk[1], pp.get("path"), pp.get("why")))
    R.add("R", "FAIL" if rbad else "PASS", "rows of %d ordinary failures equal the model computed from the XML%s" % (n_r, (" (%d recorded departure: %s)" % (len(departures), ", ".join("%s.%s" % k for k, _ in departures))) if departures else ""),
          "; ".join(rbad[:8] + ([dep_txt] if dep_txt else [])))
    cbad = []
    if mv and ("CapsTest", "manyVisibleFrames") in grp:
        fr, more = frame_list(rows(grp[("CapsTest", "manyVisibleFrames")])["at"])
        if len(fr) != 10 or more != len(mv["frames"]) - 10: cbad.append("manyVisibleFrames lists %d frames, +%d more; expected 10 and +%d" % (len(fr), more, len(mv["frames"]) - 10))
    else: cbad.append("no block for manyVisibleFrames")
    if mc and ("CapsTest", "fiveCauses") in grp:
        cs = rows(grp[("CapsTest", "fiveCauses")])["causes"].split(" | ")
        if len(cs) != 3: cbad.append("fiveCauses shows %d causes (%d in the XML), expected 3" % (len(cs), len(mc["causes_all"])))
    else: cbad.append("no block for fiveCauses")
    if ("CapsTest", "longCauseMessage") in grp:
        c = rows(grp[("CapsTest", "longCauseMessage")])["causes"]
        want = min(300, max([len(l[len("Caused by:"):].strip()) for l in longcause_raw] or [0]))
        if len(c) != want or len(c) > 300: cbad.append("longCauseMessage cause entry has %d characters, expected %d (at most 300)" % (len(c), want))
    else: cbad.append("no block for longCauseMessage")
    if ("CapsTest", "longTopMessage") in grp:
        msg = grp[("CapsTest", "longTopMessage")][0].split(": ", 1)[1] if ": " in grp[("CapsTest", "longTopMessage")][0] else ""
        if len(msg) > 400: cbad.append("longTopMessage FAIL line message has %d characters (cap 400)" % len(msg))
    else: cbad.append("no block for longTopMessage")
    for key, blk in grp.items():
        fr, more = frame_list(rows(blk)["at"])
        if len(fr) > 10: cbad.append("%s.%s lists %d frames" % (key + (len(fr),)))
        if rows(blk)["causes"] != "-" and len(rows(blk)["causes"].split(" | ")) > 3: cbad.append("%s.%s has more than 3 causes" % key)
    R.add("C", "FAIL" if cbad else "PASS", "caps: 10 frames and exact (+N more), 3 causes, 300 characters per cause, 400 in the FAIL line", "; ".join(cbad[:8]))
    # ---- F: the FAIL line is "FAIL <class> > <test>: " + the flattened message attribute, cut at 400
    one = getattr(m, "one_line", lambda t: t); fbad = []
    for rec in failures:
        blk = grp.get((rec["cls"], rec["name"]))
        if not blk: continue
        want = "FAIL %s > %s: %s" % (rec["cls"], rec["name"], one(rec["attr"])[:400])
        if blk[0] != want: fbad.append("%s.%s: got %r expected %r" % (rec["cls"], rec["name"], blk[0][:160], want[:160]))
    R.add("F", "FAIL" if fbad or not grp else "PASS", "FAIL line = class > test: flattened message attribute, cut at 400 (%d lines)" % len(grp), "; ".join(fbad[:6]))
    # ---- B
    lbad, sbad, nested_info = [], [], []
    for shape in SHAPES:
        for e, _ in EOLS:
            kf, kt = ("MsgShapeTest", "forged" + shape + e), ("MsgShapeTest", "twin" + shape + e)
            if kf not in grp or kt not in grp: lbad.append("%s%s: missing block (forged %s, twin %s)" % (shape, e, kf in grp, kt in grp)); continue
            nf, nt = len(report_of(m, grp[kf]).splitlines()), len(report_of(m, grp[kt]).splitlines())
            if nf != nt or nf != 4: lbad.append("%s%s: splitlines() forged %d, twin %d (expected 4 and 4)" % (shape, e, nf, nt))
            rf, rt = rows(grp[kf]), rows(grp[kt])
            if shape == "Nested":
                nested_info.append((shape + e, rf, rt, kf, kt))
                continue
            fk = fake_in(rf)
            if fk: sbad.append("%s%s: fake text in the rows: %s (at: %r causes: %r)" % (shape, e, fk, rf["at"][:100], rf["causes"][:100]))
            if signature(rf) != signature(rt): sbad.append("%s%s: rows differ from the twin: forged %s twin %s" % (shape, e, signature(rf), signature(rt)))
            if not any(f.startswith("MsgShapeTest.java:") for f in frame_list(rf["at"])[0]): sbad.append("%s%s: the real test frame is not listed (at: %r)" % (shape, e, rf["at"][:100]))
    R.add("B-lines", "FAIL" if lbad else "PASS", "SPEC 15: forged and harmless-twin reports have the same splitlines() count (3 shapes x LF/CR/CRLF)", "; ".join(lbad))
    R.add("B-rows", "FAIL" if sbad else "PASS", "SPEC items 13/17: forged Top and Copy (LF/CR/CRLF) rows equal the twin's, no fake cause or frame text, real frame still listed", "; ".join(sbad[:8]))
    for label, rf, rt, kf, kt in nested_info:
        fk = fake_in(rf)
        rows_txt = "forged at=%r causes=%r omitted=%d | twin at=%r causes=%r omitted=%d" % (rf["at"][:140], rf["causes"][:200], rf["omitted"], rt["at"][:140], rt["causes"][:200], rt["omitted"])
        if not listener:
            R.add("B-nested", "INFO", "%s (not a verbatim copy; accepted limit): %s" % (label, "fake text SHOWS in a row" if fk else "no fake text in the rows"), rows_txt)
            continue
        # listener run (E3): PASS only with proof. SHEET-AMBIGUITY: "the nested cases themselves took the structured path" is read as the forged AND the twin case.
        pf, pt = pmap.get(kf, {}), pmap.get(kt, {})
        ptxt = "paths: forged %s (%s), twin %s (%s)" % (pf.get("path"), pf.get("why"), pt.get("path"), pt.get("why"))
        on_struct = pf.get("path") == "structured" and pt.get("path") == "structured"
        if fk: R.add("B-nested", "FAIL", "%s: fake text SHOWS in a row%s (a defect, not an accepted limit, in a listener run)" % (label, "" if on_struct else " and the case took the text path"), "%s | %s" % (ptxt, rows_txt))
        elif not on_struct: R.add("B-nested", "FAIL", "%s: no fake text in the rows, but the case did not take the structured path: nothing is proved (listener run)" % label, "%s | %s" % (ptxt, rows_txt))
        else: R.add("B-nested", "PASS", "%s: structured path, no fake text in the rows" % label, "%s | %s" % (ptxt, rows_txt))
    # ---- H
    try:
        lines2, _, failed2, _ = render(m, resdir, wsh, prod)
        blocks2 = blocks_of(lines2) or []
        hbad = []
        if len(blocks2) != len(blocks) or not blocks: hbad.append("block count %d vs %d" % (len(blocks2), len(blocks)))
        else:
            k = (HIDDEN_CLASS, HIDDEN_TEST); idx = [i for i, r in enumerate(failures) if (r["cls"], r["name"]) == k]
            if not idx: hbad.append("hidden test not in the XML")
            else:
                i = idx[0]; old, new = blocks[i], blocks2[i]
                if not old[0].startswith("FAIL %s > %s:" % k): hbad.append("with the file visible the FAIL line is %r" % old[0][:80])
                if not new[0].startswith("FAIL %s > %s:" % (WITHHELD, WITHHELD)): hbad.append("without the file the FAIL line is %r (class and test should be withheld)" % new[0][:80])
                mod = models.get(k)
                if rows(new)["at"] != "-": hbad.append("without the file `at:` is %r, expected '-'" % rows(new)["at"])
                if mod and rows(new)["omitted"] != mod["dropped"] + len(mod["frames"]): hbad.append("omitted without the file is %d, expected %d" % (rows(new)["omitted"], mod["dropped"] + len(mod["frames"])))
                others = [j for j in range(len(blocks)) if j != i and blocks[j] != blocks2[j]]
                if others: hbad.append("%d other blocks changed (first: %r -> %r)" % (len(others), blocks[others[0]][0][:60], blocks2[others[0]][0][:60]))
        R.add("H", "FAIL" if hbad else "PASS", "names withheld and frames omitted for a test file the role cannot read (real data), all other blocks unchanged", "; ".join(hbad))
    except Exception as e:
        R.add("H", "FAIL", "second render without the hidden file", "%s: %s" % (type(e).__name__, e))
    # ---- E
    ev = []
    for rec in failures[:show]:
        ev.append({"test": "%s.%s" % (rec["cls"], rec["name"]), "type": rec["type"], "message_attr": rec["attr"][:200], "trace_first_lines": rec["body"].split("\n")[:4]})
    for cls, name in (("MsgShapeTest", "forgedTopCr"), ("MsgShapeTest", "forgedCopyCrlf"), ("MsgShapeTest", "forgedNestedCr")):
        rec = by.get((cls, name))
        if rec and rec["failed"]: ev.append({"test": "%s.%s" % (cls, name), "type": rec["type"], "message_attr": rec["attr"][:200], "trace_first_lines": rec["body"].split("\n")[:4],
                                              "raw_bytes_of_first_160": rec["region"][:160].decode("utf-8", "replace")})
    return R, ev, rawtab, grp, failures, pmap


def to_md(R, ev, rawtab, grp, failures, info, pmap=None):
    o = ["# H10 real-Gradle acceptance", "", "renderer: `%s`  " % info["renderer"], "results: `%s`  " % info["results"], "failures rendered: %d" % len(failures), "",
         "| id | status | what |", "|---|---|---|"]
    for i in R.items: o.append("| %s | %s | %s |" % (i["id"], i["status"], i["what"].replace("|", "\\|")))
    o += ["", "## What this run does and does not exercise", "",
          "- Exercised on real XML: the three rows for every failure; frame cap 10 with exact `(+N more)`; cause cap 3 and 300 characters; the 400-character FAIL-line cut; omitted 0 (one visible frame, and an empty trace); a package-less cause type is ignored; frames of production files are counted as omitted; names withheld for a file the role cannot read; top-copy skip and verbatim nested-copy skip for forged text with LF, CR and CRLF taken from the message ATTRIBUTE (Gradle writes CR and LF there as character references, so the three line ends really differ).",
          "- NOT exercised: Gradle writes literal CR bytes in the trace BODY and the XML parser turns them into LF before the renderer sees them, so for the body the CR / CRLF / LF rules (the eol-tolerant join, the first-line-only rule for a nested copy) are indistinguishable from LF-only on real XML. A green run does NOT prove those rules on the body; the stub-XML suites do.",
          "- NOT exercised: `one_line` on cause entries and on the FAIL line is masked by the final flatten in `main()`; `main()`'s own caps (30 blocks, 160 lines in total) are not run by this script (it calls `filter_results` only).",
          "- Nested (non-verbatim) forged text: information only in a run WITHOUT the listener (the accepted limit); in a run WITH the listener B-nested is PASS only on the structured path with no fake text, else FAIL.", ""]
    o += ["", "## Path taken per failure (E2)", ""]
    if not info.get("supports_paths"): o.append("The renderer has no `paths` parameter: the path taken cannot be reported (run without the listener; a listener run stops with a setup problem).")
    else:
        o += ["run kind: %s" % ("declared WITH the listener (--expect-listener)" if info.get("listener") else "WITHOUT the listener (control: no --expect-listener)"), "", "| failure | path | reason |", "|---|---|---|"]
        for rec in failures:
            p = (pmap or {}).get((rec["cls"], rec["name"]), {}); o.append("| %s.%s | %s | %s |" % (rec["cls"], rec["name"], p.get("path"), str(p.get("why")).replace("|", "\\|")))
    o += ["", "## Details", ""]
    for i in R.items:
        if i["detail"]: o.append("- **%s %s**: %s" % (i["id"], i["status"], i["detail"].replace("\n", " ")))
    o += ["", "## What real Gradle wrote (E, information)", "", "Line-end bytes per XML file:", "", "| file | literal CR | char ref CR (decimal) | char ref CR (hex) | char ref LF | literal LF |", "|---|---|---|---|---|---|"]
    for f, d in rawtab.items(): o.append("| %s | %d | %d | %d | %d | %d |" % (f, d["literal CR"], d["&#13;"], d["&#xD;"], d["&#10;"], d["literal LF"]))
    o += ["", "Raw message attribute, type and first trace lines (the XML parser has already turned a literal CR or CRLF in the body into LF; a char reference in an attribute stays):", ""]
    for e in ev:
        o.append("- `%s` type `%s`" % (e["test"], e["type"])); o.append("  - message attribute: `%r`" % e["message_attr"]); o.append("  - trace body, first lines: `%r`" % e["trace_first_lines"])
        if "raw_bytes_of_first_160" in e: o.append("  - raw file bytes after the name: `%r`" % e["raw_bytes_of_first_160"])
    o += ["", "## Rows printed for the forged tests and their twins", "", "| test | at | causes | omitted |", "|---|---|---|---|"]
    for s in SHAPES:
        for e, _ in EOLS:
            for k in ("forged", "twin"):
                b = grp.get(("MsgShapeTest", k + s + e))
                if b: r = rows(b); o.append("| %s%s%s | %s | %s | %d |" % (k, s, e, r["at"][:90].replace("|", "\\|"), r["causes"][:140].replace("|", "\\|"), r["omitted"]))
    return "\n".join(o) + "\n"


def main_old():
    ap = argparse.ArgumentParser(); ap.add_argument("--project", required=True); ap.add_argument("--renderer", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--show", type=int, default=5); ap.add_argument("--expect-listener", action="store_true", dest="expect_listener"); ap.add_argument("results")
    a = ap.parse_args()
    scratch = tempfile.mkdtemp(prefix="h10accept_")
    try:
        try:
            m = load_renderer(os.path.abspath(a.renderer), scratch)
            wsf, wsh, prod, visible = make_workspaces(os.path.abspath(a.project), scratch)
            resdir = find_dir(a.results)
            supports = "paths" in inspect.signature(m.filter_results).parameters
            listener = bool(a.expect_listener)          # only the flag declares a listener run (a file in the folder does not)
            if listener and not supports: raise Setup("a listener run needs the renderer's `paths` parameter and %s has none: the path taken cannot be shown" % a.renderer)
            R, ev, rawtab, grp, failures, pmap = run_checks(m, resdir, wsf, wsh, prod, visible, a.show, listener, supports)
        except Setup as e:
            print("SETUP PROBLEM: %s" % e, file=sys.stderr); return 2
        except (ET.ParseError, OSError, ValueError, TypeError) as e:
            print("SETUP PROBLEM: %s: %s" % (type(e).__name__, e), file=sys.stderr); return 2
        info = {"renderer": a.renderer, "results": a.results, "listener": listener, "supports_paths": supports}
        os.makedirs(a.out, exist_ok=True)
        md = to_md(R, ev, rawtab, grp, failures, info, pmap)
        json.dump({"info": info, "checks": R.items, "evidence": ev, "line_end_bytes": rawtab, "paths": {"%s.%s" % k: v for k, v in pmap.items()}, "failed": [i["id"] for i in R.failed()]},
                  open(os.path.join(a.out, "accept_h10.json"), "w"), indent=1, default=str)
        open(os.path.join(a.out, "accept_h10.md"), "w").write(md)
        print(md)
        return 1 if R.failed() else 0
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def main():
    try:
        return main_old()
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    except BaseException:
        import traceback
        tb = traceback.format_exc()
        print("SETUP PROBLEM: uncaught exception in accept_h10.py (exit 2, not a failed check):\n" + tb, file=sys.stderr)
        try:
            i = sys.argv.index("--out"); out = sys.argv[i + 1]
            os.makedirs(out, exist_ok=True)
            open(os.path.join(out, "accept_h10.md"), "w").write("# H10 real-Gradle acceptance\n\nCRASH of accept_h10.py (exit 2, not a failed check):\n\n```\n%s```\n" % tb)
            json.dump({"crash": tb}, open(os.path.join(out, "accept_h10.json"), "w"))
        except Exception:
            pass
        return 2


if __name__ == "__main__":
    sys.exit(main())

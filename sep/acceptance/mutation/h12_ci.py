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
CK_STEP_MINUTES = the timeout-minutes of the workflow step that runs `shard` (not set: no deadline);
GROOVY_JARS = the Gradle lib folder for the listener harness and for the compile check of the Groovy mutants (set by the workflow); JAVA_HOME or java on PATH.
Verdict per mutant (a "real" failing case is one that is NOT a string-search case):
  killed          at least one deciding case failed in a suite that reached its TOTAL line, and the baseline of the same run passed; a deciding case is named, real,
                  not a "C21:" rerun case of test_h12_h10_compat, and it has no timeout or setup class (NOT_A_KILL, NOT_A_KILL_CASES, AFTER_A_FAILURE). Other cases that timed out do not take the kill away.
  string_only     only string-search cases failed (a text pin on the source): reported separately, does NOT count as a kill (OD7.4)
  survived        every suite passed
  unclear         a timeout, a suite that did not reach its TOTAL line, an infrastructure problem, a mutant that does not compile, or two runs that disagree: counts as survived (OD7.3).
                  Also, with no deciding case: any case that failed by a timeout or a setup failure (OD7.5), or only "C21:" cases.
                  Also every killed or string_only result of a shard without a green closing baseline (below).
"Setup failure" means a fault of the environment (owner, OD7.5, 2026-12-30). A named check that fails because the mutant broke the case's own setup is a kill, marked
`setup_by_mutant` (MUTANT_SETUP); when stage 1 has only such cases, stage 2 runs too. A setup text that is not known here stays unclear.

Closing baseline: after its last mutant every shard, and every leg of the retry wave, runs the unmutated suites again and writes shard-<i>[-run2]-closing.json beside
its .jsonl. If that record is red, missing, unreadable, wrongly shaped or says the shard stopped early, no kill of that .jsonl counts; the same when a line of the .jsonl
itself cannot be read, or when shard-baseline.json beside it is missing or cannot be read. A mutant that ran but has no readable record (it is named at the start of a
cut line or in the closing record) is `unclear`, not `missing`. A baseline.json that cannot be read counts as red. A run made before this rule
(2026-12-30) has no such records, so summarizing it with this file gives no kills.

Started lines (owner 2026-12-30): before each mutant the runner writes the line {"started": id} into the .jsonl, and after it the mutant's record. A mutant with a
started line and no record was running when the step was stopped: it is `unclear`, not `missing`, and a retry is information only.

Deadline (owner 2026-12-30): with CK_STEP_MINUTES set, a shard or retry leg starts no new mutant unless reserve() seconds are left. Mutants not started are DEFERRED:
they get no record (so they are `missing` and go to the retry wave), the closing record names them under `deferred`, and the closing baseline still runs for the
finished ones, whose kills stand. A mutant deferred in the retry wave keeps what it had, `missing` or `unclear`; both count as survived.

After each suite its process group and its leftover processes are killed (kill_leftovers). CK_MIN_FREE_MB (default 500): with less free disk space before or after a
suite the suite is INVALID_INFRA.

Known gap: if the reference run of test_ck_names, `harmless = out_of(lines_run(" "))`, hangs, the "lines: U+..." cases fail with ordinary text that no pattern
can catch, and they count as a kill.

kill_reasons.json and kill_reasons.md (written by summarize and triage into the output folder) list why each kill happened. They are for a separate auditor AFTER the
run only: they are not part of summary.md and are NEVER given to the mutation designer (they quote check texts of the suites).
"""
import sys
sys.dont_write_bytecode = True
import collections, glob, hashlib, json, os, re, shutil, signal, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("CK_ROOT", os.getcwd()))
RESULTS = os.path.abspath(os.environ.get("CK_RESULTS", os.path.join(ROOT, "mutant-results")))
LIMIT = int(os.environ.get("CK_SUITE_TIMEOUT", "1500"))
SUITE_LIMITS = {"test_h12_limits": 2400}       # 40 minutes, as in run_suites.sh; every other suite has LIMIT
AFTER_KILL = 30                                # seconds to read the rest of the output after a hung suite was killed
MIN_FREE_MB = int(os.environ.get("CK_MIN_FREE_MB", "500"))      # less free disk space than this before or after a suite: INVALID_INFRA
STEP_MINUTES = float(os.environ.get("CK_STEP_MINUTES") or 0)    # the time limit of the workflow step around `shard`; 0: no deadline. Text that is not a number stops the runner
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

# OD7.5 (R4, 2026-12-29): a case that failed because of a timeout or a setup failure is not a kill. One entry per message a suite really prints: (suite, reason, class).
# The reason is matched FROM ITS START (re.match), never by a bare keyword, so that a check which only talks about a time limit stays a kill.
_LIMITS, _REPORT, _COMPAT = r"test_h12_limits$", r"test_h12_report_line$", r"test_h12_h10_compat$"
_LISTENER, _H10, _BLIND = r"test_h12_listener_harness$", r"test_h10_(round3|round3_gaps|deep)$", r"test_h10_blind$"
_STEPS, _O1, _H8 = r"test_(handoff|ck_structured)$", r"test_o1_blind$", r"test_h8_blind$"
_CANNOT = r"""['"](?:CannotRun: )+"""                                   # ascii() of the text, and the prefix repeats when a cached run is re-raised
_O1_RAN = r"(?:run did not happen normally: )?exit=124 stub_runs=\d+ roles=\[[^\]]*\] output=<timeout>"
# The four SetupFailed texts of case G30 of test_h12_limits: it raises them only after the Groovy driver ended normally, about the sizes of the files the listener wrote.
_G30 = (r"(?:one more letter in the cause message does not add exactly one byte: |could not place the last failure at the edge: |"
        r"too many failures for the record cap: |\(a\) file size is [0-9]+, not 5,999,999 \(the edge was not placed exactly\))")
NOT_A_KILL = [
    (_LIMITS, r"time limit of [0-9.]+ s passed$", "timeout"),
    (_LIMITS, r"(?:CheckFailed: )+subprocess did not end within [0-9.]+ s: ", "timeout"),
    (_LIMITS, r"UnderTestRaised: TimeoutExpired: ", "timeout"),
    # only when EVERY listed callback did not return in time: a status "raised X" in the list is a real failure
    (_LIMITS, r"CheckFailed: run '\w+': callbacks did not return: \[(?:\{'op': '[^']*', 'status': 'did not return'\}(?:, )?)+\]$", "timeout"),
    (_LIMITS, r"CheckFailed: thread A never reached getFailures$", "timeout"),   # owner 2026-12-30: unclear (case G22, a wait of 30 s expired)
    (_LIMITS, r"(?:CheckFailed: SetupFailed: |SetupFailed: (?!" + _G30 + "))", "setup"),      # git, sb_ws.py, Java, jars, harness compile, and any text not known here
    (_LIMITS, r"the case process died without a result$", "setup"),
    (_LIMITS, r"CheckFailed: the Groovy driver died \(rc -9\)", "setup"),       # only a kill signal; rc 1 stays a kill
    (_LIMITS, r"UnderTestRaised: direct call process ended without a result \(rc -9\)", "setup"),
    (_LIMITS, r"case did not report$", "setup"),
    (_LIMITS, r"CheckFailed: (?:\w+Error|BadZipFile): ", "setup"),              # any other failure of prepare_groovy, re-raised by every listener case
    (_LIMITS, r"CheckFailed: Groovy harness was not prepared", "setup"),
    (_LIMITS, r"CheckFailed: (?:SEP_UNDER_TEST is not |program under test is missing: )", "setup"),
    (_REPORT, r"the runner did not finish within [0-9]+ s$", "timeout"),
    (_REPORT, r"unexpected TimeoutExpired: ", "timeout"),
    (_REPORT, r"cannot build the runner environment: ", "setup"),
    (_COMPAT, r"a program did not finish in time: ", "timeout"),
    (_COMPAT, r"suite \S+ did not finish within [0-9]+ seconds$", "timeout"),
    (_COMPAT, r"copy_results did not return within [0-9]+ seconds", "timeout"),
    (_COMPAT, r"environment setup failed", "setup"),
    (_COMPAT, r"SEP_UNDER_TEST (?:is not set|missing)", "setup"),
    (_LISTENER, r"""scenario '\w+' failed in the harness: scenario timed out after [0-9]+ s""", "timeout"),
    (_LISTENER, r"the Groovy harness run timed out \([0-9]+ s\)$", "timeout"),
    (_LISTENER, r"the threads did not finish$", "timeout"),
    (_LISTENER, r"thread A never reached getFailures(?: \(the listener does not call it in afterTest\?\))?$", "timeout"),      # owner 2026-12-30: unclear (L15)
    (_LISTENER, r"""scenario '\w+' produced no result; """, "setup"),            # the JVM died, as "the case process died without a result"
    (_LISTENER, r"cannot start java: ", "setup"),
    (_LISTENER, r"no java found ", "setup"),
    (_LISTENER, r"Groovy/Gradle jars not found ", "setup"),
    (_LISTENER, r"(?:SEP_UNDER_TEST is not set|listener not found: )", "setup"),
    (_LISTENER, r"cannot inject a write failure ", "setup"),
    (_H10, _CANNOT + r"timeout after [0-9]+s", "timeout"),
    (_H10, _CANNOT + r"(?:fixture setup failed: |git [\w-]+: |build exit -?[0-9]+: |fixture files are not in the workspace: |\w+ is not set|\w+ is not a folder)", "setup"),
    (_BLIND, r"""test could not run: ['"]TimeoutExpired: """, "timeout"),
    (_BLIND, r"""(?:fixture world '\w+' unavailable: |fixture: (?:sb_ws\.py build |build made no workspace|hidden file is not in the workspace)|fixture git [\w-]+ failed: |SEP_UNDER_TEST (?:is not set|has no ))""", "setup"),
    (_STEPS, r"(?:the step at line [0-9]+ |the note )?raised TimeoutExpired: ", "timeout"),
    (r"test_ck_diag$", r"expect=.* got=HANG$", "timeout"),
    (r"test_ck_diag$", r"raised TimeoutExpired: ", "timeout"),
    (r"test_ck_names$", r"""(?:'HANG'|' HANG'|'NO LINE: HANG'|\('HANG', b'HANG', 'HANG'\))$""", "timeout"),
    (r"test_sb_ws$", r"expect=.* got=HANG$", "timeout"),
    (_H8, r"""(?:<timeout>|exit=124 (?:<timeout>|stub_runs=\d+ output=<timeout>)|(?:hidden=)?'exit=124\\n<timeout>)""", "timeout"),
    (_H8, r"""hidden=.*ghost='exit=124\\n<timeout>""", "timeout"),                  # the timeout is the second report of the comparison
    (_H8, r"""'exit=.*' != 'exit=124\\n<timeout>""", "timeout"),
    (_H8, r"""RuntimeError\(['"]git """, "setup"),
    (r"test_sandbox$", r"\(False, ", "timeout"),                                    # only the TERM case prints this: pr.wait expired
    (_O1, _O1_RAN, "timeout"),
    (_O1, r"exit 124 \(want 3\).*\| output=<timeout>$", "timeout"),
    (_O1, r"prep failed: sb_ws build [\w-]+ exited 124: <timeout>", "timeout"),
    (_O1, r"(?:CannotRun: |prep failed: |fixture could not be built: |fixture defect: |control failed|baseline run missing$|no run$)", "setup"),
]
# Cases whose only way to fail is an expired wait but which print no reason: (suite, case, reason).
NOT_A_KILL_CASES = [(r"test_handoff$", r"lock: with the parent's descriptor the script runs$", r"$", "timeout"),
                    # this case calls shown() twice: only a first run that hung makes it fail and then print the correct value
                    (r"test_ck_names$", r"control: agent names are shown", r"'Probe > works'$", "timeout")]
# Texts that a case prints BECAUSE an earlier run of the same suite timed out or was never set up, and that can also be a real failure on their own:
# (suite, case, reason, cause). They take the class of a timeout or setup line of the same suite run whose reason matches `cause`; alone they count.
# The listener rows accept only an error of the WHOLE harness run (and, for L5, of the one scenario those four cases read without checking it):
# the mutated listener can itself time out or break the calibration of another scenario, which must not take a genuine failure away.
_WHOLE_RUN = (r"the Groovy harness run timed out |cannot start java: |no java found |Groovy/Gradle jars not found |"
              r"SEP_UNDER_TEST is not set|listener not found: ")
_NO_HARNESS = r"unexpected TypeError: expected str, bytes or os\.PathLike object, not NoneType"
AFTER_A_FAILURE = [
    (r"test_ck_names$", r"class: ", r"'NO LI'$", r""),                                     # "NO LINE: HANG" cut by klass()
    (r"test_sb_ws$", r"special: ", r"expect=.* got=no(?: REJECT line)?$", r""),
    (_LISTENER, r"", r"no ck-failures\.json was written |" + _NO_HARNESS, _WHOLE_RUN),
    (_LISTENER, r"L5: ", r"no ck-failures\.json was written \(basic|" + _NO_HARNESS,
     r"""scenario 'status' (?:failed in the harness: |produced no result; )"""),
    (_H8, r"", r"stub did not run$", r""),
    (_O1, r"", r"(?:scratch|mode)=None$", r""),
]
# OD7.5 as ruled on 2026-12-30: a named check that fails because the mutant broke the case's own setup COUNTS as a kill and is marked for the auditor
# (`setup_by_mutant` on the entry; `class` stays empty, because any class takes a case out of deciding()). (suite, reason), matched from the start.
MUTANT_SETUP = [
    (_LIMITS, r"SetupFailed: " + _G30),
    (_LIMITS, r"CheckFailed: set-up: "),
    (_LISTENER, r"scenario 'budget' failed in the harness: (?:calibration run produced no file|calibration: record size too small|calibration: would need [0-9]+ records)$"),
    (_LISTENER, r"calibration drifted: "),
    (_BLIND, r"fixture: fewer than 200 rejected changes: "),
]
# suites whose FAIL lines have no " -- " or " :: ": where their reason starts (the case name is left as it was)
OWN_SPLIT = {"test_ck_diag": r"\s+(?=expect=)|\s+(?=raised \w+: )", "test_sb_ws": r"\s+(?=expect=)", "test_ck_run": r"\s+(?=expect=)",
             "test_spec_gate": r"\s+(?=expect=)", "test_repo_hygiene": r"\s+(?=expect=)", "test_ck_names": r"  \| ", "test_sandbox": r"  "}


def split_fail(suite, line):
    """One FAIL line of a suite -> (case name, reason)."""
    text = re.sub(r"^FAIL\s+", "", line)
    if suite in OWN_SPLIT:
        parts = re.split(OWN_SPLIT[suite], text, maxsplit=1)
        return text.split(" -- ")[0].strip()[:160], (parts[1].strip() if len(parts) > 1 else "")
    parts = re.split(r" -- | :: ", text, maxsplit=1)
    return parts[0].strip()[:160], (parts[1].strip() if len(parts) > 1 else "")


def not_a_kill(suite, reason, case=""):
    """'timeout', 'setup' or '' (the failure counts)."""
    return next((c for s, r, c in NOT_A_KILL if re.match(s, suite) and re.match(r, reason)),
                next((c for s, n, r, c in NOT_A_KILL_CASES if re.match(s, suite) and re.match(n, case) and re.match(r, reason)), ""))


def broken_setup(suite, reason):
    """True for a text of MUTANT_SETUP: the case's own setup did not work out after the mutated code ran to its end. The one other known cause is a full
    disk (the listener swallows a failed write, so its file is missing without a message): low_disk() is there for that."""
    return any(re.match(s, suite) and re.match(r, reason) for s, r in MUTANT_SETUP)


def failed_cases(suite, out):
    """The FAIL lines of one suite's output as dicts (suite, case, reason, class, setup_by_mutant), in the order printed."""
    lines, found = out.splitlines(), []
    for i, l in enumerate(lines):
        if not l.startswith("FAIL"): continue
        case_name, why = split_fail(suite, l)
        if suite == "test_h7_ab" and i + 1 < len(lines) and lines[i + 1].startswith(" "): why = lines[i + 1].strip()    # its note is on the next line
        found.append({"suite": suite, "case": case_name, "reason": why, "class": not_a_kill(suite, why, case_name)})    # classify first, then cut
    causes = [(e["reason"], e["class"]) for e in found if e["class"]]          # judged on the lines that have a class of their own
    for e in found:
        if e["class"]: continue
        for s, n, r, cause in AFTER_A_FAILURE:
            if re.match(s, suite) and re.match(n, e["case"]) and re.match(r, e["reason"]):
                e["class"] = next((c for why, c in causes if re.match(cause, why)), "")
                if e["class"]: break
    for e in found:
        e["setup_by_mutant"] = not e["class"] and broken_setup(suite, e["reason"])
        e["reason"] = e["reason"][:300]
    return found


def is_rerun(suite, name):
    """The C21 cases rerun six suites that all run directly (they are in FULL): they never decide a verdict."""
    return suite == "test_h12_h10_compat" and name.startswith("C21:")


def entries(run):
    """The failed cases of one stage as dicts. A record without `reasons` (an older run, an unnamed failure) gives its cases with no reason and no class."""
    return run.get("reasons") or [{"suite": s, "case": n, "reason": "", "class": ""} for s, n in run["failing"]]


def deciding(runs):
    """The cases that can make a kill: named, real, not a C21 rerun, not a timeout or setup failure. Every judgement uses this one function."""
    return [e for b in runs for e in entries(b) if e["case"] != "(unnamed case)" and not e["class"]
            and not is_rerun(e["suite"], e["case"]) and not is_string_search(e["suite"], e["case"])]


def setup_only(runs):
    """True when there is a deciding case and every one is marked setup_by_mutant: the mutant was noticed, but no ordinary check saw it. Still a kill."""
    dec = deciding(runs)
    return bool(dec) and all(e.get("setup_by_mutant") for e in dec)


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
def low_disk(tmp):
    """'' or why the disk is too full to trust a result. The free space is read before and after each suite, so a disk that is full only in between is not seen."""
    free = min(shutil.disk_usage(p).free for p in (tmp, ROOT)) >> 20
    return "only %d MB of disk space free (at least %d needed)" % (free, MIN_FREE_MB) if free < MIN_FREE_MB else ""


def of_suite(pid, tmp):
    """True when a process belongs to the suite whose own temporary folder is tmp: its working folder or a value in its environment is tmp or lies in it.
    tmp has a random name that only that suite was given; a process name or command line is never looked at."""
    roots = {os.fsencode(tmp), os.fsencode(os.path.realpath(tmp))}
    def inside(p): return any(p in (r, r + b" (deleted)") or p.startswith(r + b"/") for r in roots)
    try:
        if inside(os.readlink(b"/proc/%d/cwd" % pid)): return True
    except OSError: pass
    try:
        with open("/proc/%d/environ" % pid, "rb") as fh: return any(inside(v.partition(b"=")[2]) for v in fh.read().split(b"\0"))
    except OSError: return False


def kill_leftovers(tmp):
    """Kills what is left of one suite outside its process group (programs in a session of their own). -> (pids killed, pids still there).
    Not found: a process with neither tmp in its environment nor a working folder in it, or one of another user."""
    killed = set(); left = []
    for _ in range(20):                                  # again, because a process can start another one while it is looked for
        left = [p for p in map(int, filter(str.isdigit, os.listdir("/proc"))) if p != os.getpid() and of_suite(p, tmp)]
        if not left: break
        for p in left:
            try: fd = os.pidfd_open(p)
            except OSError: continue
            try:
                if of_suite(p, tmp): signal.pidfd_send_signal(fd, signal.SIGKILL); killed.add(p)      # asked again: the number now stands for this process only
            except OSError: pass
            finally: os.close(fd)
        time.sleep(0.05)
    return sorted(killed), left


def run_suite(name, logf, limit):
    """-> dict(status, reason, failing[list of (suite, case)], total, passed; a FAILED one also reasons[list of dict(suite, case, reason, class, setup_by_mutant)]). status: PASSED, FAILED, HANG, INVALID_INFRA."""
    tmp = tempfile.mkdtemp(prefix="mh12_")
    env = dict(os.environ, TMPDIR=tmp, SEP_UNDER_TEST=os.path.join(ROOT, "sep"), PYTHONDONTWRITEBYTECODE="1")
    if name in NEEDS_PRE_H10:
        if not PRE_H10: return {"status": "INVALID_INFRA", "reason": "CK_PRE_H10 is not set", "failing": [], "total": 0, "passed": 0}
        env["SEP_BASELINE"] = PRE_H10
    if name == "test_frames":                      # the only suite that reads the app revision; no other suite gets SEP_GIT_DIR from here
        if not APP_GIT: return {"status": "INVALID_INFRA", "reason": "CK_APP_GIT is not set", "failing": [], "total": 0, "passed": 0}
        env["SEP_GIT_DIR"] = APP_GIT
    full = low_disk(tmp)
    if full: os.rmdir(tmp); return {"status": "INVALID_INFRA", "reason": "before %s: %s" % (name, full), "failing": [], "total": 0, "passed": 0}
    pr = subprocess.Popen([sys.executable, "-B", os.path.join(ROOT, "sep", name + ".py")], cwd=os.path.join(ROOT, "sep"), env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    hung = False
    try: out = pr.communicate(timeout=limit)[0]
    except subprocess.TimeoutExpired: hung = True
    # after a normal end too: nothing of this suite may use the machine while the next mutant runs
    try: os.killpg(pr.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError): pass
    killed, left = kill_leftovers(tmp)
    if hung:
        try: out = pr.communicate(timeout=AFTER_KILL)[0]
        except subprocess.TimeoutExpired as e:           # a process that was not found still holds the output pipe
            out = (e.output.decode("utf-8", "replace") if isinstance(e.output, bytes) else e.output or "") + "\n(the output pipe was still open %d s after the kill)" % AFTER_KILL
            pr.stdout.close(); pr.poll()
    full = low_disk(tmp)
    subprocess.run(["rm", "-rf", tmp], check=False)
    logf.write("===== %s (exit %s%s)\n%s\n" % (name, pr.returncode, ", HUNG" if hung else "", out))
    if killed or left: logf.write("(leftover processes of %s: %d killed, %d still there)\n" % (name, len(killed), len(left)))
    if hung: return {"status": "HANG", "reason": name, "failing": [], "total": 0, "passed": 0}
    if full: return {"status": "INVALID_INFRA", "reason": "after %s: %s" % (name, full), "failing": [], "total": 0, "passed": 0}
    m = re.search(r"^TOTAL passed (\d+) / (\d+)$", out, re.M)
    if not m: return {"status": "INVALID_INFRA", "reason": "%s did not reach its TOTAL line" % name, "failing": [], "total": 0, "passed": 0}
    if any(p in out for p in INFRA_PATTERNS): return {"status": "INVALID_INFRA", "reason": "infrastructure message in %s" % name, "failing": [], "total": 0, "passed": 0}
    passed, total = int(m.group(1)), int(m.group(2))
    reasons = failed_cases(name, out)
    bad = [(name, e["case"]) for e in reasons]
    if passed != total:
        return {"status": "FAILED", "reason": "", "failing": bad or [(name, "(unnamed case)")], "reasons": reasons, "total": total, "passed": passed}
    if pr.returncode != 0: return {"status": "INVALID_INFRA", "reason": "%s exited %s with no failed case" % (name, pr.returncode), "failing": [], "total": total, "passed": passed}
    return {"status": "PASSED", "reason": "", "failing": [], "total": total, "passed": passed}


def run_suites(names, tag, limit=None):
    """Runs the suites in order; stops at the first HANG or INVALID_INFRA. Failing suites do NOT stop the run (every failing case is recorded)."""
    os.makedirs(os.path.join(RESULTS, "logs"), exist_ok=True)
    res = {"status": "PASSED", "reason": "", "failing": [], "reasons": [], "total": 0, "suites": {}}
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
                res["status"] = "FAILED"; res["failing"] += r["failing"]; res["reasons"] += r.get("reasons", [])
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
def drop_bytecode():
    """Removes sep/**/__pycache__ (never tracked, and ignored by git_dirty): a program started with -I ignores PYTHONDONTWRITEBYTECODE and can leave bytecode
    of a mutant there. Links are not followed."""
    for d, subs, _ in os.walk(os.path.join(ROOT, "sep")):
        if "__pycache__" in subs:
            subs.remove("__pycache__")
            if not os.path.islink(os.path.join(d, "__pycache__")): shutil.rmtree(os.path.join(d, "__pycache__"), ignore_errors=True)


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
            real1 = s1["status"] == "FAILED" and bool(deciding([s1])) and not setup_only([s1])     # setup_only: does an ordinary check see the mutant too?
            if s1["status"] in ("PASSED", "FAILED") and not real1:    # a string-search, timeout, setup or C21 failure must not hide a real kill of another suite
                rec["stage2"] = run_suites([s for s in FULL if s not in stage1_for(m)], "%s-r%d-stage2" % (mid, run_no))
    finally:
        for key in mutated: write(PATHS[key], origs[key])
        for key, h in hashes.items(): assert sha(read(PATHS[key])) == h, "file %s not restored after %s" % (key, mid)
        drop_bytecode()
    rec["seconds"] = int(time.time() - t0)
    rec["git_status"] = git_dirty()
    rec.update(stamp())
    return rec


def kind_of(rec):
    """killed / string_only / survived / unclear for ONE attempt. `closing_problem` (set by mode_summarize): the closing baseline of the record's shard was not green."""
    kind = kind_by_suites(rec)
    return "unclear" if rec.get("closing_problem") and kind in ("killed", "string_only") else kind


def kind_by_suites(rec):
    """The kind from the suites of the attempt alone, before the closing baseline of its shard is known."""
    runs = [b for b in (rec.get("stage1"), rec.get("stage2")) if b]
    if rec.get("error"): return "unclear"
    if any(b["status"] in ("HANG", "INVALID_INFRA", "INVALID_COMPILE") for b in runs): return "unclear"
    failing = [f for b in runs for f in b["failing"]]
    named = [f for f in failing if f[1] != "(unnamed case)"]
    if failing and not named: return "unclear"                  # OD7.5: a kill needs a NAMED check
    if named:
        if deciding(runs): return "killed"                      # owner 2026-12-29: also when other cases timed out
        if any(e["class"] for b in runs for e in entries(b)): return "unclear"      # OD7.5: timeout or setup failure
        if all(is_rerun(s, n) for s, n in named): return "unclear"
        return "string_only"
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


def closing_path(jsonl):
    """The closing record that belongs to one shard-*.jsonl: beside it, one to one (the retry wave's legs have their own)."""
    return jsonl[:-len(".jsonl")] + "-closing.json"


def reserve(opening):
    """Seconds that must be left before a mutant is started: one worst-case mutant plus the closing baseline. `opening` = seconds of this shard's own opening baseline.
    Closing baseline: the same suites on the same machine, so the opening time again. Worst-case mutant: one suite runs to the longest time limit (a hang ends the
    mutant; a suite that ends just before its limit does not) and every other suite takes its normal time; the whole opening time is used for "every other", so the
    normal time of the slow suite is counted once too often and is the margin. Not covered: two suites near their limits in one mutant, or a slow suite that is
    run again after INVALID_INFRA."""
    return 2 * opening + max(max(LIMIT, SUITE_LIMITS.get(n, 0)) for n in FULL) + AFTER_KILL


def write_closing(jsonl, ids, inputs, not_run="", deferred=()):
    """The unmutated suites once more after the last mutant of a shard, with the pass rule of the opening baseline. ids: the mutants that ran; deferred: those the
    deadline left out. -> True when green."""
    if not_run: r = {"status": "NOT_RUN", "reason": not_run, "failing": [], "total": 0, "seconds": 0}
    else: r = run_suites(FULL, "closing-baseline")
    r["problems"] = [] if r["status"] == "PASSED" else ["status %s %s failing %s" % (r["status"], r["reason"], r["failing"])]
    r.update(stamp()); r["run_inputs"] = run_inputs(); r["mutants"] = list(ids); r["deferred"] = list(deferred)
    if r["run_inputs"] != inputs: r["problems"].append("the list or a production file is not what it was at the opening baseline")
    write(closing_path(jsonl), json.dumps(r, indent=1))
    print("closing baseline: %s (%d cases, %d s), problems: %s" % (r["status"], r["total"], r["seconds"], r["problems"] or "none"), flush=True)
    return not r["problems"]


def closing_problem(jsonl, ids):
    """Why the kills of one shard file do not count (None when its closing baseline was green). A missing or unreadable record is never read as green."""
    try:
        with open(closing_path(jsonl), encoding="utf-8") as fh: j = json.load(fh)
    except FileNotFoundError: return "no closing baseline record: the shard did not finish"
    except (OSError, ValueError): return "the closing baseline record cannot be read"
    if not isinstance(j, dict): return "the closing baseline record is not a JSON object"
    # the shapes first, whatever the status says: a damaged record is never green
    failing = j.get("failing", [])
    if not isinstance(failing, list) or not all(isinstance(f, list) and len(f) == 2 and all(isinstance(x, str) for x in f) for f in failing):
        return "the closing baseline record is damaged: `failing` is not a list of (suite, case) pairs"
    if not is_ids(j.get("mutants")): return "the closing baseline record is damaged: `mutants` is not a list of ids"
    if j.get("status") != "PASSED":
        cases = ["%s > %s" % tuple(f) for f in failing]
        return "closing baseline %s%s" % (j.get("status"), ": " + "; ".join([x for x in [j.get("reason")] if x] + cases[:3] + (["%d more" % (len(cases) - 3)] if len(cases) > 3 else [])) if j.get("reason") or cases else "")
    if j.get("problems") != []: return "closing baseline: %s" % j.get("problems")
    if failing: return "the closing baseline record contradicts itself: PASSED with failing cases"
    if not set(ids) <= set(j["mutants"]): return "the closing baseline record is not for these mutants"
    return None


def is_ids(x): return isinstance(x, list) and all(isinstance(i, str) for i in x)


def load_object(path):
    """The JSON object in a file, or None when the file is missing, cut off or holds something else."""
    try:
        with open(path, encoding="utf-8") as fh: j = json.load(fh)
    except (OSError, ValueError): return None
    return j if isinstance(j, dict) else None


def opening_problem(jsonl):
    """Why the opening baseline beside one shard file does not vouch for its kills ('' when it was green). Missing and unreadable are the same."""
    j = load_object(os.path.join(os.path.dirname(jsonl), "shard-baseline.json"))
    if j is None: return "its opening baseline record (shard-baseline.json) is missing or cannot be read"
    return "" if j.get("status") == "PASSED" else "opening baseline %s" % j.get("status")


def read_records(jsonl):
    """One shard file -> (records that can be read, ids of the mutants that ran but whose record is lost, ids of those that were started and not finished, '' or why
    the file is damaged). The file has a line {"started": id} before each mutant and the record of the mutant after it. A lost record is known from the start of a cut
    line, from a damaged line where the record of the started mutant belongs, and from the `mutants` of the closing record. Damage costs the kills of the whole file."""
    found, bad, ran, begun, running = [], [], set(), set(), None
    closing = load_object(closing_path(jsonl))
    if closing and is_ids(closing.get("mutants")): ran.update(closing["mutants"])
    if not os.path.isfile(jsonl): return [], sorted(ran & set(BY_ID)), [], "its result file is missing"
    with open(jsonl, encoding="utf-8", errors="replace") as fh: lines = fh.read().split("\n")
    for n, line in enumerate(lines, 1):
        if not line.strip(): continue
        try: r = json.loads(line)
        except ValueError: r = None
        if isinstance(r, dict) and isinstance(r.get("id"), str): found.append(r); running = None; continue
        if isinstance(r, dict) and isinstance(r.get("started"), str): running = r["started"]; begun.add(running); continue
        bad.append(str(n))
        cut = re.match(r'\{"(id|started)": "([^"]+)"', line)
        if cut and cut.group(1) == "started": running = cut.group(2); begun.add(running)
        elif cut or running: ran.add(cut.group(2) if cut else running); running = None
    lost = (ran & set(BY_ID)) - {r["id"] for r in found}
    return found, sorted(lost), sorted((begun & set(BY_ID)) - {r["id"] for r in found} - lost), "its result file is damaged: line %s cannot be read (cut off?)" % ", ".join(bad) if bad else ""


def append_line(jsonl, obj):
    """One JSON line, on the disk before this returns."""
    with open(jsonl, "a") as fh:
        fh.write(json.dumps(obj) + "\n"); fh.flush(); os.fsync(fh.fileno())


def mode_shard(i, n, dry):
    t0 = time.monotonic()                      # the workflow step starts its clock at most a few seconds earlier
    ids = shard_plan(n)[i]
    if mode_check(set(ids), groovy=False): print("check failed: the run is aborted (OD7.6)"); return 3
    print("shard %d of %d: %d mutants: %s" % (i, n, len(ids), " ".join(ids)), flush=True)
    origs = load_origs(); hashes = dict((k, sha(v)) for k, v in origs.items())
    if dry: print("dry run: all anchors apply; nothing built"); return 0
    os.makedirs(RESULTS, exist_ok=True)
    st = git_dirty()
    if st: print("checkout is not clean before the run:\n" + st); return 1
    out = os.path.join(RESULTS, "shard-%d%s.jsonl" % (i, "" if RUN_NO == 1 else "-run%d" % RUN_NO))
    if os.path.lexists(closing_path(out)): os.remove(closing_path(out))        # one of an earlier start must not vouch for this one
    # an unmutated pass on THIS machine first: a shard whose environment is broken (no Java, no jars) must not produce kills
    inputs = run_inputs()
    base = run_suites(FULL, "shard-baseline"); base.update(stamp()); base["run_inputs"] = inputs
    write(os.path.join(RESULTS, "shard-baseline.json"), json.dumps(base, indent=1))
    print("shard baseline: %s (%d cases)" % (base["status"], base["total"]), flush=True)
    if base["status"] != "PASSED": print("the unmutated shard baseline did not pass: no mutant is run"); return 1
    need = reserve(base["seconds"]); done = []
    print("deadline: " + ("%g min for this step; a mutant is started only while %d s are left" % (STEP_MINUTES, need) if STEP_MINUTES else "none (CK_STEP_MINUTES is not set)"), flush=True)
    for mid in ids:
        left = STEP_MINUTES * 60 - (time.monotonic() - t0)
        if STEP_MINUTES and left < need:
            print("deadline: %d s left, %d s needed: %d mutants are not started (deferred): %s" % (left, need, len(ids) - len(done), " ".join(ids[len(done):])), flush=True)
            break
        append_line(out, {"started": mid})      # if the step is stopped while this mutant runs, the line stays without a result: unclear, not missing
        try:
            rec = attempt(mid, RUN_NO, origs, hashes)
        except AnchorError as e:
            rec = {"id": mid, "area": BY_ID[mid]["area"], "run": RUN_NO, "stage1": None, "stage2": None, "error": str(e), "seconds": 0, "git_status": ""}; rec.update(stamp())
        append_line(out, rec)
        done.append(mid)
        print("%s: %s (%ds)" % (mid, kind_of(rec), rec["seconds"]), flush=True)
        if rec["git_status"]:
            print("git status is not empty after %s, stopping this shard:\n%s" % (mid, rec["git_status"]))
            write_closing(out, done, inputs, not_run="the shard stopped after %s: the checkout was not clean" % mid); return 1
    # the same suites again on the same machine: if a mutant left something behind that breaks them, the kills above prove nothing (they are provisional until here)
    green = write_closing(out, done, inputs, deferred=ids[len(done):])
    print("git status after shard:", git_dirty() or "clean")
    if not green: print("the closing baseline did not pass: no kill of this shard counts")
    return 0 if green else 1


def why_unclear(rec):
    """The cause of ONE unclear attempt, without any reason text of a suite."""
    runs = [b for b in (rec.get("stage1"), rec.get("stage2")) if b]
    if rec.get("error"): return rec["error"]
    if rec.get("closing_problem") and kind_by_suites(rec) in ("killed", "string_only"): return "was %s, but %s" % (kind_by_suites(rec), rec["closing_problem"])
    bad = [b["status"] for b in runs if b["status"] not in ("PASSED", "FAILED")]
    if bad: return bad[0]
    for e in (e for b in runs for e in entries(b)):
        if e["class"]: return "%s: %s > %s" % (e["class"], e["suite"], e["case"])
    if any(is_rerun(*f) for b in runs for f in b["failing"]): return "only C21 rerun cases failed"
    return "failure without a named case"


def judge(mid, recs):
    kinds = [kind_of(r) for r in recs]
    # A retry NEVER changes a verdict (owner 2026-12-25: unclear is a red flag, section 8 does not let it become a kill): an unclear first result stays
    # unclear and counts as survived; the retry's own result is kept in `retry_kind` as information. (A mutant with NO first record has only the run-2
    # record: that one is its result, there is nothing to replace.)
    retried = len(kinds) > 1 and kinds[0] == "unclear"; first_kind = kinds[0] if retried else None
    first_reason = why_unclear(recs[0]) if kinds and kinds[0] == "unclear" else ""
    retry_kind = kinds[-1] if retried else None
    row = {"id": mid, "area": BY_ID[mid]["area"], "description": BY_ID[mid]["description"], "expected_effect": BY_ID[mid]["expected_effect"],
           "level": BY_ID[mid].get("level", ""), "retried": retried, "first_kind": first_kind, "first_reason": first_reason, "retry_kind": retry_kind, "runs": len(recs), "kinds": kinds, "verdict": "", "failing": [], "real_failing": [], "gross": False}
    if not recs: row["verdict"] = "missing"; return row
    if retried: row["verdict"] = "unclear"; return row                       # the first result stands: unclear, counts as survived
    if len(set(kinds)) > 1: row["verdict"] = "unclear"; return row          # two runs that disagree
    row["verdict"] = kinds[0]
    fails = sorted({"%s > %s" % tuple(f) for r in recs for b in (r.get("stage1"), r.get("stage2")) if b for f in b["failing"]})
    row["failing"] = fails[:60]
    row["real_failing"] = sorted({"%s > %s" % (e["suite"], e["case"]) for r in recs
                                  for e in deciding([b for b in (r.get("stage1"), r.get("stage2")) if b])})[:60]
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


AUDITOR_ONLY = "For a separate auditor after the run only. NEVER give this file to the mutation designer. It is not part of summary.md."


def write_kill_reasons(outdir, rows, recs):
    """kill_reasons.json and .md: why each killed mutant was killed. First the setup_only kills (every deciding case is a setup the mutant broke: the auditor says
    whether a real check is missing), then kills resting on one or two cases. -> the number of setup_only kills."""
    out = []
    for r in rows:
        if r["verdict"] != "killed": continue
        runs = [b for k in sorted(recs[r["id"]]) for b in (recs[r["id"]][k].get("stage1"), recs[r["id"]][k].get("stage2")) if b]
        dec = {(e["suite"], e["case"]) for e in deciding(runs)}
        cases, seen = [], set()
        for e in (e for b in runs for e in entries(b)):
            key = (e["suite"], e["case"], e["reason"])
            if key in seen: continue
            seen.add(key)
            cases.append({"suite": e["suite"], "case": e["case"], "reason": e["reason"][:300], "class": e["class"],
                          "setup_by_mutant": bool(e.get("setup_by_mutant")), "decides": (e["suite"], e["case"]) in dec and not e["class"]})
        cases.sort(key=lambda c: not c["decides"])
        out.append({"id": r["id"], "setup_only": setup_only(runs), "deciding_cases": len(dec), "cases": cases})
    out.sort(key=lambda k: (not k["setup_only"], k["deciding_cases"] > 2, k["deciding_cases"]))
    write(os.path.join(outdir, "kill_reasons.json"), json.dumps({"notice": AUDITOR_ONLY, "kills": out}, indent=1))
    md = ["# H12 kill reasons", "", "**%s**" % AUDITOR_ONLY, "", "| id | setup only | deciding cases | suite | case | reason (first line) | class | setup broken by the mutant | decides |", "|---|---|---|---|---|---|---|---|---|"]
    for k in out:
        for c in k["cases"]:
            md.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (k["id"], "YES" if k["setup_only"] else "no", k["deciding_cases"], c["suite"], c["case"].replace("|", "/"), c["reason"].replace("|", "/"),
                      c["class"] or "-", "yes" if c["setup_by_mutant"] else "-", "yes" if c["decides"] else "no"))
    write(os.path.join(outdir, "kill_reasons.md"), "\n".join(md) + "\n")
    return sum(k["setup_only"] for k in out)


def mode_summarize(d, outdir, cls_path):
    outdir = outdir or d; os.makedirs(outdir, exist_ok=True)
    bases = sorted(glob.glob(os.path.join(d, "**", "baseline.json"), recursive=True))
    baseline_ok, why_base = True, []
    if len(bases) < 2: baseline_ok = False; why_base.append("fewer than two baseline.json files found (%d)" % len(bases))
    stamps = set()
    seen_inputs = set()                                       # one JSON text per distinct run_inputs; "null" = a baseline without them (a run older than them)
    for b in bases:
        j = load_object(b)
        if j is None: baseline_ok = False; why_base.append("%s: cannot be read (cut off?), so it counts as red" % b); continue
        seen_inputs.add(json.dumps(j.get("run_inputs"), sort_keys=True))
        if j.get("status") != "PASSED": baseline_ok = False; why_base.append("%s: status %s" % (b, j.get("status")))
        stamps.add((j.get("git_sha"), j.get("run_id"), j.get("run_attempt")))
    red_shards = []
    for sb in sorted(glob.glob(os.path.join(d, "**", "shard-baseline.json"), recursive=True)):
        j = load_object(sb)
        if j is None:                                         # beside a .jsonl opening_problem() says so and voids the kills
            if not glob.glob(os.path.join(glob.escape(os.path.dirname(sb)), "shard-*.jsonl")): red_shards.append(os.path.relpath(sb, d) + " (cannot be read)")
            continue
        seen_inputs.add(json.dumps(j.get("run_inputs"), sort_keys=True))
        if j.get("status") != "PASSED": red_shards.append(os.path.relpath(sb, d))     # that shard ran NO mutant: its mutants have no record (missing) and are retried
        stamps.add((j.get("git_sha"), j.get("run_id"), j.get("run_attempt")))
    recs = {}; red_closings = []; lost_records = []; unfinished = []
    files = set(glob.glob(os.path.join(d, "**", "shard-*.jsonl"), recursive=True))
    files |= {c[:-len("-closing.json")] + ".jsonl" for c in glob.glob(os.path.join(d, "**", "shard-*-closing.json"), recursive=True)}       # a .jsonl that is lost as a whole
    for f in sorted(files):
        found, lost, started, damage = read_records(f)
        if not found and not lost and not os.path.isfile(f): continue      # every mutant of the shard was deferred: it never had a .jsonl
        why = "; ".join(x for x in (damage, opening_problem(f), closing_problem(f, [r["id"] for r in found])) if x) or None
        for r in found: r["closing_problem"] = why; recs.setdefault(r["id"], {})[r.get("run", 1)] = r
        if why: red_closings.append({"shard": os.path.relpath(f, d), "why": why, "not_counted": sorted({r["id"] for r in found if kind_by_suites(r) != kind_of(r)})})
        if lost: lost_records.append({"shard": os.path.relpath(f, d), "mutants": lost})
        if started: unfinished.append({"shard": os.path.relpath(f, d), "mutants": started})
    # A mutant that ran but whose record is lost is unclear and not missing: its lost verdict may have been unclear, and a retry never changes that (owner 2026-12-25).
    # The same for one that was started and not finished (owner 2026-12-30): it may be the reason why the step was stopped.
    # After the loop, so that it never replaces a record that can be read.
    for c, what in [(c, "it ran, but its record in %s is lost") for c in lost_records] + [(c, "it was started and not finished (%s)") for c in unfinished]:
        run = re.search(r"-run(\d+)\.jsonl$", c["shard"])
        for mid in c["mutants"]:
            recs.setdefault(mid, {}).setdefault(int(run.group(1)) if run else 1, {"id": mid, "lost": True, "stage1": None, "stage2": None, "error": what % c["shard"]})
    deferrals = []                                           # read here and not above: a shard that started no mutant has no .jsonl
    for c in sorted(glob.glob(os.path.join(d, "**", "shard-*-closing.json"), recursive=True)):
        try: j = json.load(open(c, encoding="utf-8"))
        except ValueError: continue                          # closing_problem() says so for the shard
        if not isinstance(j, dict): continue
        stamps.add((j.get("git_sha"), j.get("run_id"), j.get("run_attempt")))
        if j.get("deferred") and is_ids(j["deferred"]): deferrals.append({"shard": os.path.relpath(c, d)[:-len("-closing.json")], "mutants": j["deferred"]})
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
    for r_ in [x for k in recs.values() for x in k.values()]:
        if not r_.get("lost"): stamps.add((r_.get("git_sha"), r_.get("run_id"), r_.get("run_attempt")))      # a lost record says nothing about its run: it must not make it invalid
    invalid_run = len(stamps) != 1
    if invalid_run: baseline_ok = False; why_base.append("RUN INVALID: results come from different trees, runs or attempts (a UI re-run does this; start a new run): %s" % sorted(map(str, stamps)))
    if len(seen_inputs) > 1:
        invalid_run = True; baseline_ok = False; why_base.append("RUN INVALID: the baselines disagree on the sha256 of MUTANTS.json or of the production files (run_inputs): %s" % " / ".join(sorted(seen_inputs)))
    rows = [judge(mid, [recs.get(mid, {})[k] for k in sorted(recs.get(mid, {}))]) for mid in IDS]
    if not baseline_ok:      # OD7.5: without a passing baseline of the same run nothing counts as a kill
        for r in rows:
            if r["verdict"] in ("killed", "string_only"): r["verdict"] = "unclear"; r["kinds"] = r["kinds"] + ["no passing baseline"]
    n_setup_only = write_kill_reasons(outdir, rows, recs)          # after the baseline override above: only final kills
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
    summary = {"invalid_run": invalid_run, "red_shard_baselines": red_shards, "red_closing_baselines": red_closings, "lost_records": lost_records, "started_not_finished": unfinished, "deferred": deferrals, "setup_only_kills": n_setup_only, "subset_run": bool(ONLY), "per_level": lv, "baseline_passed": baseline_ok, "per_area": per, "bar": verdict, "critical_bar_met": crit_ok, "elsewhere_share": round(oth_share, 3),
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
          "Baselines of the same run and tree (two in the baseline job, the opening one of each shard): **%s**%s" % ("PASSED" if baseline_ok else "NOT PASSED, missing or mixed: NO KILL COUNTS", "" if baseline_ok else " (OD7.5): " + "; ".join(why_base)), "",
          "A kill counts only when a real (non string-search) case failed. `string_only`, `survived`, `unclear` (timeouts, setup failures, infrastructure, compile, only C21 rerun cases, disagreeing runs) and `missing` count as NOT killed. "
          "Equivalence needs a written argument from the designer (OD7.8) AND an individual examination by the owner or an agent (`examined_by`; owner 2026-12-25): an argued but unexamined mutant stays in the bar; %s." % ("a classification file was read" if cls_given else "no classification file was given: every mutant counts as non-equivalent"), "",
          ] + bar_table(per, verdict)
    if cls_warns: md[2:2] = ["**WARNING: " + w + "**" for w in cls_warns] + [""]
    if missing_areas: md += ["", "**Critical areas with NO mutant (the bar cannot be met): %s**" % ", ".join(missing_areas)]
    if red_shards: md += ["", "Shards whose own unmutated baseline was red, or cannot be read and has no results beside it (they ran no mutant; their mutants are missing and are retried): " + ", ".join(red_shards)]
    if red_closings:
        md += ["", "**Shards whose closing baseline (the unmutated suites once more after the last mutant) was red, missing, damaged or not finished, or whose opening baseline record or result file is missing or damaged. Their kills do NOT count and are `unclear`:**", ""]
        md += ["- %s: %s. Results not counted: %d%s" % (c["shard"], c["why"].replace("|", "/"), len(c["not_counted"]), (" (" + " ".join(c["not_counted"]) + ")") if c["not_counted"] else "") for c in red_closings]
    if lost_records:
        md += ["", "**Mutants that ran but whose record is lost (cut off or gone from the result file). They are `unclear` and count as survived; a retry is information only, because the lost verdict may have been unclear:**", ""]
        md += ["- %s: record lost: %s" % (c["shard"], " ".join(c["mutants"])) for c in lost_records]
    if unfinished:
        md += ["", "**Mutants that were started and not finished (the result file has their \"started\" line and no result: the step was stopped while they ran). They are `unclear` and count as survived; a retry is information only:**", ""]
        md += ["- %s: started and not finished: %s" % (c["shard"], " ".join(c["mutants"])) for c in unfinished]
    if deferrals:
        now = {r["id"]: r["verdict"] for r in rows}
        md += ["", "**Mutants deferred by the deadline (not started, because the time left in the step was too short for one worst-case mutant and the closing baseline).** In brackets the verdict in this summary: "
               "`missing` = no result so far, it counts as survived unless the retry wave gives one; any other verdict comes from the wave in which the mutant did run.", ""]
        md += ["- %s: %d deferred: %s" % (c["shard"], len(c["mutants"]), ", ".join("%s (%s)" % (i, now.get(i, "not in this list")) for i in c["mutants"])) for c in deferrals]
    md += ["", "Kills where every deciding case is a setup that the mutant itself broke (OD7.5 as ruled on 2026-12-30: they count; a separate auditor looks at them): **%d**." % n_setup_only]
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
      T1  mutants with no record (a shard lost, a shard whose own baseline was red, or a mutant deferred by the deadline): retry
      T2  unclear (timeout, setup failure, infrastructure, compile, unnamed failure, only C21 rerun cases, a kill of a shard without a green opening and closing baseline, a mutant that ran but whose record is lost, a mutant that was started and not finished): a red flag. It COUNTS AS SURVIVED and the verdict never changes (owner 2026-12-25).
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
    n2 = max(1, min(32, (len(retry) + 4) // 5))       # about 5 mutants per leg, at most 32 legs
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

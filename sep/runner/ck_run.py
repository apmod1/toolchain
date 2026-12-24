#!/usr/bin/env python3
"""The CipherKey runner: the only place where an agent's test or production changes meet the rest of the code. stdlib only.

  ck_run.sh ck-test compile            compile production + the agent's tests (no test is run)
  ck_run.sh ck-test test <ClassName>   run one test class (any package: Gradle filter *.<ClassName>)
  ck_run.sh ck-test test-all           run every test in the tree (the files this role may read)
  ck_run.sh ck-code compile            compile production only (the scratch tree holds NO tests)
  ck_run.sh ck-mutant check            validate mutants/MUTANTS.json (schema, every anchor occurs exactly once); no build
  ck_run.sh ck-mutant compile <MutantId>   compile production with that one mutant applied (no tests in the tree)

Per call: (1) classify the role's workspace like `sb_ws.py collect` does and keep only ACCEPTED changes; (2) build a private
scratch tree on the build disk from `git archive` of the manifest revision (for ck-code and ck-mutant the whole revision without
app/src/test; for ck-test only the fixed KEEP_TEST list, without the test sources the role hook would not let it read) and
overlay the accepted files; (3) run the Gradle scripts of ~/toolchain (sb_compile_tests.sh, sb_build.sh, sb_compile.sh; they
serialize on one lock); (4) filter what the agent sees; (5) delete the scratch tree. Raw logs and results stay in
~/toolchain/sep/runs/<id>/, which no role may read. NOTHING is written in any git checkout, worktree, ref or index, and nothing is
mutated; the workspace is only read.
What the agent sees (ck-test): compile diagnostics from test files only (private-member messages masked, every other message redacted with the
same lists as test results and withheld when the lists cannot be built),
per test pass/fail with the assertion message and only stack frames from test files, counts. Never stdout/stderr, never a path,
line or name from a non-test file. A failing test's class and test name are shown only when the role can read them in a test
source (H10); a test report has no line-breaking character, control character or tab inside a line. For ck-code: diagnostics of production files (the code agent works on them), nothing about tests."""
import sys, os, re, json, stat, subprocess, shutil, datetime, tempfile, glob, fcntl, time, hashlib, functools, xml.etree.ElementTree as ET

SEP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SEP)
import sb_ws                                            # classification and git helpers shared with the collector
import role_hook                                        # H8: ck-test's build holds only what this hook lets it read
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I ignores the script folder, so add it explicitly
import redact                                          # message redaction for the agent-facing test output
import handoff                                         # link-safe copies from the build user's folders, and the leftover-process check

TOOLCHAIN = os.path.expanduser("~/toolchain")
M = os.environ.get("CK_RUN_M", "/media/temp_storage/strongbox-build")
RUNS = os.environ.get("CK_RUN_RUNS", SEP + "/runs")
STUB = os.environ.get("CK_RUN_STUB")                    # OFFLINE TEST ONLY: replaces the Gradle scripts
SANDBOX = os.environ.get("CK_SANDBOX") == "1"           # the build scripts read the same variable
TIMEOUT = int(os.environ.get("CK_RUN_TIMEOUT", "6000" if SANDBOX else "1800"))   # longer than the sandbox wrapper's own limit
MAX_LINES = 120
PROC = os.environ.get("CK_RUN_PROC", "/nonexistent") if STUB else "/proc"     # only the offline tests may point elsewhere
WAIT = float(os.environ.get("CK_RUN_WAIT", "30")) if STUB else 30.0
MUTANT_ID_RE = re.compile(r"[A-Za-z0-9_]{1,60}")
MUTANT_FILE = "mutants/MUTANTS.json"
MUTANT_ROOT = "app/src/main/"
MAX_EDITS = 50
TEST_ROOT = "app/src/test"
# O1: the ONLY tracked paths a ck-test build gets, matched by path component; a constant, never read from roles.json or the workspace
KEEP_TEST = (".env.example", "build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradle/", "gradlew", "gradlew.bat",
             "app/build.gradle.kts", "app/proguard-rules.pro", "app/src/main/", TEST_ROOT + "/")   # trailing slash: a tracked FILE of that name is not extracted
ALLOWED_SRC = ("main", "test", "androidTest")          # the only entries directly under app/src/ a ck-test revision may have (T9)
TEST_SOURCE_EXT = (".kt", ".java", ".kts")          # compiled sources; every other file under TEST_ROOT is a resource and stays
CLASS_RE = re.compile(r"[A-Za-z0-9]{1,80}")
DIAG_RE = re.compile(r"^([ew]): (?:file://)?(/\S+?\.kt):(\d+):(\d+)\s+(.*)$")
PRIVATE_RE = re.compile(r"(?i)cannot access '[^']*'.*|.*\bit is (private|protected|internal)\b.*|.*invisible member.*")
# H10: the ck-test report of test and test-all
WITHHELD_NAME = "\u2039withheld\u203a"                 # ‹withheld›
WITHHELD_SUFFIX = "[\u2039withheld\u203a]"             # [‹withheld›]
UNREADABLE_RESULTS = "RESULTS UNREADABLE (this run does not count)"
FIXED_NAMES = ("initializationError", "classMethod")   # JUnit/Gradle names for failures outside a test method
MAX_NAME = 200
INDEX_SUFFIX_RE = re.compile(r"\[[0-9]{1,10}\]")
WORD_RE = re.compile(r"[A-Za-z0-9_$]+")
# the two shapes of a trace line that reach the report; anything else in a trace (message continuation lines) is ignored
# a frame (the whole stripped line): any method text (backtick names have spaces and parentheses), then a source location
FRAME_RE = re.compile(r"at .+\((?:[^()]*:\d+|[^()]*\.(?:kt|java)|Native Method|Unknown Source|<generated>)\)")
CAUSE_RE = re.compile(r"Caused by: [A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+(?:: |$)")   # from column 0
# control and line-breaking characters, tab, and lone surrogates (an undecodable byte of a file name)
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]")


def usage():
    sys.stderr.write(__doc__.split("\n\n")[0] + "\n"); sys.exit(2)


def parse(argv):
    if len(argv) < 2: usage()
    role, cmd = argv[0], argv[1]
    if role == "ck-test" and cmd == "compile" and len(argv) == 2: return role, "compile", None
    if role == "ck-test" and cmd == "test-all" and len(argv) == 2: return role, "test-all", None
    if role == "ck-test" and cmd == "test" and len(argv) == 3 and CLASS_RE.fullmatch(argv[2]): return role, "test", argv[2]
    if role == "ck-code" and cmd == "compile" and len(argv) == 2: return role, "compile", None
    if role == "ck-mutant" and cmd == "check" and len(argv) == 2: return role, "check", None
    if role == "ck-mutant" and cmd == "compile" and len(argv) == 3 and MUTANT_ID_RE.fullmatch(argv[2]): return role, "compile", argv[2]
    usage()


def runner_clear():
    """True when no process of the build user is left. Asks the root-owned wrapper to kill leftovers first (an older wrapper
    refuses that argument, which is fine: the check below then decides). A survivor could swap files while the owner handles them."""
    if not STUB:
        reap = ["sudo", "-n", "/usr/local/bin/ck-sandbox-run"] if SANDBOX else ["sudo", "-n", "-u", "ckrunner", "/usr/local/bin/ck-run-gradle"]
        try: subprocess.run(reap + ["--reap"], capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired): pass
    end = time.time() + WAIT
    while handoff.runner_pids("ckrunner" if not STUB else os.environ.get("CK_RUN_PROC_USER", "ckrunner"), PROC):
        if time.time() >= end: return False
        time.sleep(0.5)
    return True


def refuse_survivors(when):
    print("RUNNER REFUSED: processes of the build user are still running %s; nothing was read. Tell the owner." % when)
    sys.exit(3)


LOCK_FDS = []


def run_lock():
    """Takes the SAME lock as the build scripts and keeps it from before the first reap to the last read, so a reap can never kill
    another build and no other build can start while this run's files are handled. run_build passes the descriptor down."""
    d = os.environ.get("SB_LOCK_DIR") or os.path.join(os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~/.cache"), "sb_build")
    os.makedirs(d, mode=0o700, exist_ok=True)
    fh = os.open(os.path.join(d, "lock"), os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    fcntl.flock(fh, fcntl.LOCK_EX)
    os.environ["SB_LOCK_FD"] = str(fh); LOCK_FDS[:] = [fh]
    return fh


# OPEN: the key names copy_count and copy_rejected of record.json (R3) are not fixed by the spec or the interface note
COPY_OUTCOME = {}                                      # H12 (R3): what copy_results did, for the coordinator-only record.json; never printed


SF_COPY_WHY = []                                       # round 2: [reason] when copy_results refused ck-failures.json (so the file is absent from the run folder); coordinator-only
SF_MAX_BYTES_COPY = handoff.MAX_FAILURES


def copy_refusal_why(resdir, since):
    """Reason text for a ck-failures.json that copy_results refused (same words as load_structured uses for the same causes). Looks at the source
    with lstat only (never follows a link); the text is for record.json only."""
    try:
        st = os.lstat(os.path.join(resdir, handoff.FAILURES_NAME))
    except OSError:
        return "not copied"
    if stat.S_ISLNK(st.st_mode): return "link"
    if not stat.S_ISREG(st.st_mode): return "not a plain file"
    if st.st_size > SF_MAX_BYTES_COPY: return "too big"
    if st.st_mtime < int(since): return "stale"
    return "not copied"


def collect_outputs(clog, blog, resdir, rundir, since=0):
    """Link-safe copies of the logs and results into the run folder. Returns (compile log, build log) paths there.
    since: ck-failures.json must be newer than this (the start of the run). The copy outcome goes to COPY_OUTCOME."""
    SF_COPY_WHY[:] = []                                    # round 3: a reason from an earlier call must not leak into this one
    out = []
    for src in (clog, blog):
        dst = os.path.join(rundir, os.path.basename(src))
        handoff.copy_file(M, os.path.basename(src), dst)
        out.append(dst)
    if resdir and os.path.lexists(resdir):
        copied = handoff.copy_results(M, os.path.relpath(resdir, M), os.path.join(rundir, "results"), json_newer_than=since)   # since: ck-failures.json must be from this run
        if isinstance(copied, tuple) and len(copied) == 2: COPY_OUTCOME.update(copy_count=copied[0], copy_rejected=[str(n) for n in copied[1]])
        if isinstance(copied, tuple) and len(copied) == 2 and handoff.FAILURES_NAME in [str(n) for n in copied[1]]: SF_COPY_WHY[:] = [copy_refusal_why(resdir, since)]   # round 2: why the copy refused ck-failures.json (INTERFACE: reasons differ)
    return out


def report_leftover(scratch):
    if os.path.exists(scratch): sys.stderr.write("RUNNER warning: could not delete the scratch tree %s\n" % os.path.basename(scratch))


def refuse_read_rule(e):
    # the exception type only: its text could carry a path
    print("RUNNER REFUSED: the ck-test read rule could not be applied (%s); nothing was built. Tell the owner." % type(e).__name__)
    sys.exit(3)


def refuse_tree(why):
    # the exception type only (or the offending entry's name, escaped): other text could carry a path
    print("RUNNER REFUSED: the ck-test tree could not be built (%s); nothing was built. Tell the owner." % why)
    sys.exit(3)


def printable(name):
    """One line, whatever the bytes of a tracked name are: every non-printable character becomes an escape."""
    return "".join(c if c.isprintable() else "\\U%08x" % ord(c) if ord(c) > 0xffff else "\\u%04x" % ord(c) if ord(c) > 0xff else "\\x%02x" % ord(c) for c in name)


def check_source_sets(rev):
    """O1 T9: a variant source folder (or any other entry) directly under app/src/ would be missing from the reduced tree and make
    the build differ silently, so the run is refused. Called before the scratch folder exists."""
    try:
        out = sb_ws.git("ls-tree", "-z", "--name-only", rev, "--", "app/src/")
        extra = [n for n in out.decode("utf-8", "surrogateescape").split("\0") if n and n.rsplit("/", 1)[-1] not in ALLOWED_SRC]
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt): raise
        refuse_tree(type(e).__name__)
    if extra:
        shown = ", ".join(printable(n) for n in extra[:10]) + (" (+%d more)" % (len(extra) - 10) if len(extra) > 10 else "")
        refuse_tree("%s: not source sets a ck-test run can build" % shown)


def test_read_rule(man):
    """H8: the ck-test role as the hook itself loads it, checked before anything is built. Every problem refuses the run."""
    try:
        rule = role_hook.load()["roles"]["ck-test"]
        # the hook's rules are absolute paths under the configured workspace: for any other folder they would not apply
        if os.path.realpath(man["dest"]) != os.path.realpath(rule["workspace"]):
            raise ValueError("the workspace of the manifest is not the configured one")
        if rule.get("hidden_reads"):
            # the list that decides what is hidden must be the one classify() used for the overlay, and it must be readable now,
            # even when no file in the tree would make check_path open it
            if os.path.realpath(rule["modify_manifest"]) != os.path.realpath(os.path.join(sb_ws.MANIFESTS, "ck-test.json")):
                raise ValueError("modify_manifest is not the manifest of this workspace")
            role_hook.modifying_set(rule)
        return rule
    except (Exception, SystemExit) as e:                # role_hook.load() exits on a bad roles.json
        refuse_read_rule(e)


def prune_for_test_role(scratch, rule):
    """H8: hidden tests must not take part in ck-test's build. Removes every source file under app/src/test that
    role_hook.check_path would not let the role READ at the same place in its workspace. (Other test source sets are not in the
    reduced tree: O1 does not extract androidTest and refuses a variant folder. No path is removed because of its name.)"""
    top = os.path.join(scratch, TEST_ROOT)
    ws = rule["workspace"]; real_ws = os.path.realpath(ws)
    for dp, _, files in os.walk(top, topdown=False):                          # archive_into refused every link, so none is followed
        for f in files:
            if not f.lower().endswith(TEST_SOURCE_EXT): continue
            p = os.path.join(dp, f); rel = os.path.relpath(p, scratch); there = os.path.join(ws, rel)
            # a link in the workspace would make the hook judge the link's target, not this file: treat it as unreadable
            if os.path.realpath(there) != os.path.join(real_ws, rel) or not role_hook.check_path(rule, there, False)[0]:
                os.remove(p)
        if dp != top and not os.listdir(dp): os.rmdir(dp)                     # no folder names of hidden packages either


def new_run_dir(base):
    """(run id, folder), the folder newly created: the id has one-second resolution, and a shared folder would let a run report an
    earlier run's results."""
    os.makedirs(RUNS, exist_ok=True)
    runid, n = base, 1
    while True:
        path = os.path.join(RUNS, runid)
        try:
            os.mkdir(path)
            return runid, path
        except FileExistsError:
            n += 1; runid = "%s-%d" % (base, n)


def prepare_tree(role, ws, rev, accepted, tmp, rule=None):
    if role == "ck-test": check_source_sets(rev)        # O1 T9: before any scratch folder exists
    os.makedirs(os.path.join(M, "ck-run"), exist_ok=True)
    scratch = tempfile.mkdtemp(prefix="ckrun-%s-" % role.replace("ck-", ""), dir=os.path.join(M, "ck-run"))
    # H1: the folder stays 0700 (mkdtemp) while it is filled; the group gets in only as the last step below
    if role == "ck-test":                               # O1: only the fixed list; the module attribute is looked up at call time
        try: sb_ws.archive_into(rev, list(KEEP_TEST), scratch)
        except BaseException as e:                      # also die() (SystemExit): one refusal path, no scratch folder left
            shutil.rmtree(scratch, ignore_errors=True); report_leftover(scratch)
            if isinstance(e, KeyboardInterrupt): raise
            refuse_tree(type(e).__name__)
    else:
        top = [n for n in sb_ws.git("ls-tree", "--name-only", rev).decode().split("\n") if n]
        sb_ws.archive_into(rev, top, scratch)           # the whole revision, no .git
    if role == "ck-test":                               # H8: before the overlay, so the accepted files are added afterwards
        try: prune_for_test_role(scratch, rule)         # rule=None raises: never build ck-test unpruned
        except BaseException as e:
            shutil.rmtree(scratch, ignore_errors=True); report_leftover(scratch)   # the caller does not have the name yet
            if isinstance(e, KeyboardInterrupt): raise
            refuse_read_rule(e)
    import grp
    try:
        try: gid = grp.getgrnam("ckbuild").gr_gid
        except KeyError: gid = -1                              # no ckbuild group on this machine: leave the group alone
        if gid not in os.getgroups(): gid = -1                 # not a member in this process (log-in pending): cannot chown; the separate-user build will then fail visibly
        for root, dirs, files in os.walk(scratch):           # ckrunner (group ckbuild) builds here: the tree must be group-writable
            for name in dirs + files + [""]:
                p = os.path.join(root, name)
                if not os.path.islink(p) and os.path.exists(p): os.chown(p, -1, gid)
            for d in dirs:
                p = os.path.join(root, d)
                if os.path.isdir(p) and not os.path.islink(p):
                    os.chmod(p, (os.stat(p).st_mode | 0o2070) & 0o7777)   # group rwx, setgid so new entries join ckbuild
            for f in files:
                p = os.path.join(root, f)
                if not os.path.islink(p): os.chmod(p, os.stat(p).st_mode | 0o060)   # group rw
        if role in ("ck-code", "ck-mutant"): shutil.rmtree(os.path.join(scratch, "app/src/test"), ignore_errors=True)
        for kind, rel, _ in accepted:   # the bytes that passed classify, not a second read of the workspace
            dst = os.path.join(scratch, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as fh: fh.write(sb_ws.checked_bytes(ws, rel))
    except BaseException as e:                          # O1 T6 (owner review 2026-12-15): ANY error while building the ck-test tree refuses; the name of
        if role != "ck-test": raise                      # the scratch folder is not known to the caller yet, so it is removed here (ck-code and ck-mutant: as before, T5)
        shutil.rmtree(scratch, ignore_errors=True); report_leftover(scratch)
        if isinstance(e, KeyboardInterrupt): raise
        refuse_tree(type(e).__name__)
    return scratch                      # still 0700: call open_to_build once nothing more will be written


def open_to_build(scratch):
    os.chmod(scratch, 0o2770)           # the ckbuild group (ckrunner runs the Gradle tests) must read and write it


def script_for(role, cmd, cls, scratch):
    if role in ("ck-code", "ck-mutant"): return [TOOLCHAIN + "/sb_compile.sh", scratch]
    if cmd == "compile": return [TOOLCHAIN + "/sb_compile_tests.sh", scratch]
    if cmd == "test-all": return [TOOLCHAIN + "/sb_build.sh", scratch]
    return [TOOLCHAIN + "/sb_build.sh", scratch, "--tests", "*." + cls]


def run_build(role, cmd, cls, scratch, runid):
    env = dict(os.environ, M=M)
    if STUB:
        p = subprocess.run([STUB, role, cmd, cls or "-", scratch, M], capture_output=True, text=True, env=env, timeout=TIMEOUT)
        name = os.path.basename(scratch)
        return p.returncode, os.path.join(M, "compile-%s.log" % name), os.path.join(M, "build-%s.log" % name), os.path.join(M, "results", name)
    script = script_for(role, cmd, cls, scratch)
    try:
        p = subprocess.run(script, capture_output=True, text=True, env=env, timeout=TIMEOUT, pass_fds=tuple(LOCK_FDS))
        rc = p.returncode                      # the script exits with the build's own status; its stdout is never parsed for it
    except subprocess.TimeoutExpired:
        rc = 124
    name = os.path.basename(scratch)
    return rc, os.path.join(M, "compile-%s.log" % name), os.path.join(M, "build-%s.log" % name), os.path.join(M, "results", name)


def mask(text):
    return "member is not accessible" if PRIVATE_RE.fullmatch(text.strip()) or PRIVATE_RE.search(text) else text


MAX_DIAG_SHOWN = 60                      # the agent sees at most this many diagnostics; later ones are never cleaned or shown


def visible_tests(ws, rule):
    """Paths of the workspace's test files; with a rule, only those the role may read (H8). The same link guard as the pruning."""
    real_ws = os.path.realpath(ws)
    for dp, _, fs in os.walk(os.path.join(ws, "app/src/test")):
        for f in fs:
            p = os.path.join(dp, f)
            if rule is None or (os.path.realpath(p) == os.path.join(real_ws, os.path.relpath(p, ws)) and role_hook.check_path(rule, p, False)[0]):
                yield p


def typed_tokens(ws, rule=None):
    """Identifiers that occur in the test files the agent can see (its own typing). A compile message may echo these back;
    the deny list still wins over them."""
    toks = set()
    for p in visible_tests(ws, rule):
        if p.endswith((".kt", ".java")):
            try: toks |= set(redact.IDENT.findall((sb_ws.read_regular(p) or b"").decode("utf-8", "replace")))
            except OSError: pass
    return toks


def make_cleaner(guard, ws, ref, rule=None):
    """Returns clean(msg, n) for ck-test compile diagnostics, n = the 1-based number of the shown diagnostic. Same rules as the
    test-result messages: mask the private-access wording, redact every non-public name the agent did not type itself, withhold
    the message when too much was redacted or leakcheck still hits, and cut to length only AFTER redaction. guard is None when
    the lists could not be built: then no message text is shown at all."""
    typed = typed_tokens(ws, rule) if guard is not None else set()
    def clean(msg, n):
        if guard is None: return "message withheld (redaction lists unavailable)"
        allow, allow_fqn, deny, work = guard
        masked = mask(msg)
        if masked != msg: return masked
        out, hits = redact.redact(msg, allow | typed, deny)
        if hits > redact.MAX_REDACTIONS or (out and redact.leak_hit(out, work)):
            return "message withheld (ref %s#%d)" % (ref, n)
        return out[:400]
    return clean


def one_line(text):
    return CONTROL_RE.sub(" ", text)


def filter_diagnostics(log, scratch, role, clean=None, flat=False):
    """Returns (kept lines, number omitted). ck-test keeps test-file diagnostics only; ck-code keeps production diagnostics.
    For ck-test every message goes through clean(); with no cleaner it is withheld (fail closed). ck-code and ck-mutant work
    on the production source, so the test agent's deny list does not apply to them and their messages are unchanged.
    flat (H10, test reports): only a line feed ends a log line, and control characters become spaces before cleaning."""
    kept, omitted = [], 0
    if not os.path.exists(log): return kept, omitted
    root = os.path.realpath(scratch)
    for line in open(log, errors="replace", newline="\n" if flat else None):
        line = line.rstrip("\n")
        if flat and line.endswith("\r"): line = line[:-1]
        m = DIAG_RE.match(line)
        if not m: continue
        lvl, path, ln, col, msg = m.groups()
        if flat: msg = one_line(msg)
        rel = os.path.relpath(os.path.realpath(path), root) if os.path.realpath(path).startswith(root + os.sep) else None
        is_test = rel is not None and rel.startswith("app/src/test/")
        if rel is None or (role == "ck-test" and not is_test) or (role in ("ck-code", "ck-mutant") and is_test):
            omitted += 1; continue
        if role == "ck-test":
            n = len(kept) + 1
            if n > MAX_DIAG_SHOWN: msg = ""                                  # never shown (main prints the first MAX_DIAG_SHOWN)
            else: msg = clean(msg, n) if clean is not None else "message withheld (redaction lists unavailable)"
        kept.append("%s %s:%s:%s %s" % ("error" if lvl == "e" else "warning", rel, ln, col, msg))
    return kept, omitted


def test_basenames(ws, rule=None):
    return {os.path.basename(p) for p in visible_tests(ws, rule)}


def production_basenames(rev):
    """Basenames of every production source file at rev. A test file with one of these names must never make a frame look like a test frame."""
    out = sb_ws.git("ls-tree", "-r", "--name-only", rev, "--", "app/src/main").decode("utf-8", "replace")
    return {os.path.basename(p) for p in out.splitlines() if p}


def allowed_names(ws, rule):
    """H10: the names a test report may print: words and backtick names of the test sources the role may read (the same check as
    visible_tests), plus the fixed JUnit names. A word that starts with a digit gives nothing. Backticks pair from left to right, so
    the text between two backtick names does not count. Without a rule nothing was typed as far as this function knows."""
    found = set(FIXED_NAMES)
    if rule is None: return found
    for p in visible_tests(ws, rule):
        if not p.lower().endswith(TEST_SOURCE_EXT): continue
        try: text = (sb_ws.read_regular(p) or b"").decode("utf-8", "replace")      # b"": a FIFO or other special file
        except OSError: continue
        for word in WORD_RE.findall(text):
            word = word.lstrip("$")
            if word and not word[0].isdigit(): found.add(word)
        for line in re.split(r"[\r\n]", text):
            found.update(s for s in line.split("`")[1:-1:2] if s)
    return found


def name_ok(name, allowed):
    """Judged on the text as the result file has it: a name with a control character or tab is never shown."""
    return len(name) <= MAX_NAME and name in allowed and not CONTROL_RE.search(name)


def shown_class(cls, allowed):
    nested = "$" in cls and len(cls) <= MAX_NAME and all(name_ok(piece, allowed) for piece in cls.split("$"))
    return cls if nested or name_ok(cls, allowed) else WITHHELD_NAME


def shown_test(name, allowed):
    """Head and suffix (from the first '[') are judged separately; only a plain parameter index survives as a suffix."""
    head, bracket, rest = name.partition("[")
    head = head if name_ok(head, allowed) else WITHHELD_NAME
    if not bracket: return head
    return head + (bracket + rest if INDEX_SUFFIX_RE.fullmatch(bracket + rest) else WITHHELD_SUFFIX)


class UnreadableResults(Exception):
    pass


def parse_results(resdir):
    """All result files or none. The parser's own words (path, line, column) go nowhere."""
    try: return [ET.parse(f).getroot() for f in sorted(glob.glob(os.path.join(resdir, "TEST-*.xml")))]
    except Exception: raise UnreadableResults() from None


# Structured failures (H12): ck-structured-failures.init.gradle writes this file next to the TEST-*.xml, and handoff.copy_results brings it to the run
# folder. Frames and causes then come from the exception objects, never from the trace text. Missing or unusable data means today's text parsing,
# per failure, and the path each failure took goes to the coordinator-only record.json (never to the agent-visible report).
SF_NAME = "ck-failures.json"
SF_VERSION = 2
SF_MAX_BYTES = 8 * 1024 * 1024                            # 8 MiB = 8,388,608: the same limit as handoff.MAX_FAILURES (exactly this size is accepted by both, one byte more by neither)
SF_MAX_DEPTH = 30
SF_MAX_LINE = 10_000_000                                  # a frame's line number: anything beyond this is a hostile or broken value (it would print in `at:`)
SF_MAX_FRAMES_TOTAL = 100_000                             # per node; the JVM itself stops a trace at 1024 frames by default
SF_MIN_MTIME = 0                                         # main() ALWAYS sets it to the start of the run before filter_results is used: an older file is stale. The default 0 (no check) is for direct callers only.
SF_TASK = ":app:testDebugUnitTest"                        # the one Test task a production run executes (the wrapper's whitelist); main() passes it as expected_task
SF_FILE_RE = re.compile(r"[^():]+\.(?:kt|java)")           # a file name the text path accepts in a frame
SF_TYPE_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+")   # same shape CAUSE_RE accepts: a type WITH a package
LINE_BREAK_RE = re.compile(r"\r\n|\r|\n")
SF_NO_RECORDS_WHY = "task failed and the listener recorded nothing (test JVM killed or hung?)"   # coordinator-only reason (failure_paths)
SF_STOPS = ("timeout", "process_exit", "other")           # the closed set of task_stop values
SF_DEFAULT_TIMEOUT_S = 1200                               # must equal DEFAULT_TIMEOUT_SECONDS of the listener
SF_MAX_CAUSE_ROWS = 3                                     # rows of `causes:`
SF_CAUSE_CHARS = 300                                      # characters of one cause row
# OD5: the four fixed "TEST DID NOT FINISH" sentences (owner-approved wording; a constant is the only thing ever printed, no raw value is echoed)
SF_SENTENCE_TIMEOUT = "TEST DID NOT FINISH: the tests were stopped at the time limit (%d minutes unless the project sets its own); later results are missing." % (SF_DEFAULT_TIMEOUT_S // 60)
SF_SENTENCE_EXIT = "TEST DID NOT FINISH: the process running the tests ended early (for example System.exit or Runtime.halt); later results are missing."
SF_SENTENCE_GENERIC = "TEST DID NOT FINISH: the test run stopped before it ended normally; later results are missing."
SF_SENTENCE_RUNNER = "TEST DID NOT FINISH: the build was stopped at the runner's time limit; no test results were collected."


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def sf_str_ok(d, key):
    """key is None or a string; key_len / key_sha, when present, are a non-negative int and a string."""
    if not (d.get(key) is None or isinstance(d[key], str)): return False
    n, h = d.get(key + "_len"), d.get(key + "_sha")
    return (n is None or (_is_int(n) and n >= 0)) and (h is None or isinstance(h, str))


def sf_node_ok(n, depth=0):
    """Schema check of one exception node. Any violation makes the whole file unusable (text parsing is used instead)."""
    if depth > SF_MAX_DEPTH or not isinstance(n, dict): return False
    if not isinstance(n.get("type"), str) or not sf_str_ok(n, "message"): return False
    if not isinstance(n.get("frames"), list) or not isinstance(n.get("suppressed"), list) or not isinstance(n.get("partial"), bool): return False
    ft, ic = n.get("frames_total"), n.get("in_common")
    if not (_is_int(ft) and _is_int(ic) and len(n["frames"]) <= ft and 0 <= ic <= ft <= SF_MAX_FRAMES_TOTAL): return False
    for fr in n["frames"]:
        if not (isinstance(fr, dict) and isinstance(fr.get("c"), str) and isinstance(fr.get("m"), str)
                and (fr.get("f") is None or isinstance(fr["f"], str)) and _is_int(fr.get("l")) and -SF_MAX_LINE <= fr["l"] <= SF_MAX_LINE): return False
    return all(sf_node_ok(x, depth + 1) for x in n["suppressed"]) and (n.get("cause") is None or sf_node_ok(n["cause"], depth + 1))


def sf_record_ok(r):
    if not (isinstance(r, dict) and r.get("kind") in ("test", "suite") and isinstance(r.get("class"), str) and isinstance(r.get("test"), str)
            and isinstance(r.get("failures"), list)): return False
    for f in r["failures"]:
        if not (isinstance(f, dict) and isinstance(f.get("dtype"), (str, type(None))) and sf_str_ok(f, "dmsg") and sf_str_ok(f, "xm") and sf_str_ok(f, "ts") and sf_node_ok(f.get("top"))): return False
    return True


def load_structured(resdir, min_mtime=0, flags=None, expected_task=None):
    """(data, why): data is {(class, test): [record, ...]} for the records of kind "test", or None with a short reason when the file is missing,
    a link, not a plain file, too big, older than min_mtime, not JSON, of another version, not marked complete, of the wrong shape, or (when
    expected_task is a string) written for another task. None means: every failure uses today's text parsing. Suite-level records are never
    used (class-level failures take the text path).
    flags: an optional dict, filled ONLY for a valid file: flags["no_records"] = True when it says no_records_for_failed_task (the task failed and
    the listener collected nothing); flags["task_stop"] = the value when it is one of timeout, process_exit, other, else "unknown" (a wrong type,
    null or any other value; never echoed), when the file has the key. A bad task_stop never refuses the file."""
    p = os.path.join(resdir, SF_NAME)
    try:
        if os.path.islink(p): return None, "link"
        if not os.path.lexists(p): return None, "no file"
        st = os.stat(p)
        if not os.path.isfile(p): return None, "not a plain file"
        if st.st_size > SF_MAX_BYTES: return None, "too big"
        if st.st_mtime < int(min_mtime): return None, "stale"
        with open(p, "rb") as fh: data = json.loads(fh.read().decode("utf-8"))
        if not isinstance(data, dict): return None, "bad shape"
        if not _is_int(data.get("v")) or data["v"] != SF_VERSION: return None, "wrong version"
        if data.get("complete") is not True: return None, "incomplete"
        if not isinstance(data.get("records"), list) or not all(sf_record_ok(r) for r in data["records"]): return None, "bad shape"
        # OPEN: expected_task is a fourth keyword of load_structured (INTERFACE.md lists it only for filter_results); the check comes after the shape check and before any flag is set
        if expected_task is not None and data.get("task") != expected_task: return None, "wrong task"   # also: missing, or not a string
        out = {}
        for r in data["records"]:
            if r["kind"] == "test": out.setdefault((r["class"], r["test"]), []).append(r)
        if flags is not None:
            if data.get("no_records_for_failed_task") is True: flags["no_records"] = True
            if "task_stop" in data:
                ts = data["task_stop"]
                flags["task_stop"] = ts if isinstance(ts, str) and ts in SF_STOPS else "unknown"
        return out, ""
    except Exception:                                  # unreadable, bad UTF-8, bad JSON, too deep, anything: fail back to the text path
        return None, "bad json"


def sf_norm(s):
    """CR, CRLF and LF are all one line end."""
    return LINE_BREAK_RE.sub("\n", s)


def sf_digest(s):
    b = s.encode("utf-8", "replace")                   # (length in UTF-8 bytes, sha256 hex) of the line-end-normalised text: the listener computes the same
    return len(b), hashlib.sha256(b).hexdigest()


def sf_fold(s):
    return re.sub(r"\s+", " ", s or "").strip()


def sf_full(d, key):
    """The whole text of d[key] when the stored prefix is complete, else None."""
    t = d.get(key)
    if t is None: return None
    n = d.get(key + "_len")
    return t if n is None or n == len(sf_norm(t).encode("utf-8", "replace")) else None


def sf_same(d, key, xml_norm, xml_dig):
    """True when the XML text is the field. A field stored as prefix + length + hash is compared by length and hash (a long text still matches)."""
    t = d.get(key)
    if t is None: return False
    n, h = d.get(key + "_len"), d.get(key + "_sha")
    if n is not None and h is not None: return xml_norm.startswith(sf_norm(t)) and xml_dig == (n, h)
    return xml_norm == sf_norm(t)


def sf_pick(rec, bad):
    """(top node, tag) of the failure of the record that the XML failure element describes, else (None, why); the failure then uses the text path.
    What a real Gradle 9.3.1 run shows: the XML message attribute is the exception TYPE + ": " + Gradle's detail message (just the type when the
    detail message is null), NOT Throwable.toString(). So the first form tried is that one (the listener stores it as `xm`; built from dtype and dmsg
    when `xm` is missing). The others are older guesses, kept as fallbacks: toString(), the detail message alone, the plain message, "<type>:
    <message>" built here, and last the same texts with white space folded."""
    raw = bad.get("message") or ""; xml_type = bad.get("type")
    xn = sf_norm(raw); xd = sf_digest(xn); xf = sf_fold(raw)
    typed = False
    for f in rec["failures"]:
        top = f["top"]
        if xml_type is not None and xml_type not in (f["dtype"], top["type"]): continue
        typed = True
        built = None                                    # dtype + ": " + dmsg, only when the record has no xm and dmsg is whole
        if f.get("xm") is None and f["dtype"] is not None and sf_full(f, "dmsg") is not None: built = f["dtype"] + ": " + sf_norm(f["dmsg"])
        if sf_same(f, "xm", xn, xd) or (built is not None and xn == built): tag = "type: detail message"
        elif sf_same(f, "ts", xn, xd): tag = "toString"
        elif sf_same(f, "dmsg", xn, xd): tag = "detail message"
        elif sf_same(top, "message", xn, xd): tag = "message"
        elif sf_full(top, "message") is not None and xn == top["type"] + ": " + sf_norm(top["message"]): tag = "type: message"
        elif any(sf_full(src, k) is not None and sf_fold(src[k]) == xf for src, k in ((f, "xm"), (f, "ts"), (f, "dmsg"), (top, "message"))): tag = "folded"
        else: continue
        return top, tag
    return None, ("message mismatch" if typed else "type mismatch")


def sf_partial(n):
    return n["partial"] or any(sf_partial(s) for s in n["suppressed"]) or (n.get("cause") is not None and sf_partial(n["cause"]))


def sf_frames(n, out):
    """(cut count) and, in `out`, the frames in the order printStackTrace prints them: own frames (the listener already left out those shared with
    the enclosing trace, the '... N more' ones: frames_total - in_common are the own ones), then suppressed, then the cause. The cut count is the
    own frames the listener did not keep."""
    own = n["frames_total"] - n["in_common"]
    out.extend(n["frames"][:own]); cut = max(0, own - len(n["frames"]))
    for s in n["suppressed"]: cut += sf_frames(s, out)
    if n.get("cause") is not None: cut += sf_frames(n["cause"], out)
    return cut


def sf_rows(top, names, clean):
    """(frames, causes, omitted) from the exception fields. No message text is ever looked at for a frame or a cause.
    (Spelled differently from the text path on purpose: the H10 mutants anchor on the text path's wording, which must occur once.)"""
    shown, flat = [], []
    omitted = sf_frames(top, flat)                      # frames the listener cut are omitted frames (no silent cuts)
    for fr in flat:
        fname, num = fr.get("f"), fr["l"]
        if fname is not None and fname in names and SF_FILE_RE.fullmatch(fname) and num > 0: shown.append("%s:%d" % (fname, num))
        else: omitted = omitted + 1                     # a frame in a file the agent cannot see, native, or without file info
    causes, link = [], top.get("cause")
    while link is not None and len(causes) < SF_MAX_CAUSE_ROWS:       # chain only: suppressed exceptions and their causes are not shown
        if SF_TYPE_RE.fullmatch(link["type"]):          # a type without a package is ignored (as the text path does)
            text = link.get("message")
            head = LINE_BREAK_RE.split(text, 1)[0] if text else ""     # first line only; "" counts as no message
            row = link["type"] + (": " + one_line(head) if head else "")
            causes += [clean(row.strip())[:SF_CAUSE_CHARS]]
        link = link.get("cause")
    return shown, causes, omitted


def did_not_finish_line(stop, failed, build_ok, runner_timeout):
    """The ONE fixed OD5 sentence for the report, or None (truth table of the spec). runner_timeout: rc 124 of a ck-test test run: the runner's own
    sentence, which never comes with another (no results were copied, so there is no file). Otherwise L = the build did not succeed and the file was
    valid (stop is filled only from a valid file): the timeout or process_exit value prints its sentence (any failed count); else the generic one
    when the listener recorded nothing for a failed task and failed == 0. `other`, an unknown value and an absent one print nothing on their own."""
    if runner_timeout: return SF_SENTENCE_RUNNER
    if build_ok: return None
    specific = {"timeout": SF_SENTENCE_TIMEOUT, "process_exit": SF_SENTENCE_EXIT}.get(stop.get("task_stop")) if stop else None
    if specific: return specific
    if stop and stop.get("no_records") and failed == 0: return SF_SENTENCE_GENERIC
    return None


def filter_results(resdir, ws, guard, ref, prod_names, rule=None, paths=None, stop=None, expected_task=None):
    """guard = (allow, allow_fqn, deny, work) for the exact revision, or None when the lists could not be built: then no
    message or cause text is shown at all. Frames are kept only for test files (unchanged). Names: see allowed_names (H10);
    they depend on neither guard nor deny list. Raises UnreadableResults when any result file is not XML.
    paths: when a list is passed, one dict per failed test is appended: {"class", "test", "path": "structured" or "text", "why"}. For the coordinator's
    record only; nothing of it is ever put into the returned lines.
    stop: when a dict is passed it is FILLED (an output): stop["task_stop"] = the validated value or "unknown" (only from a valid file that has the
    key) and stop["no_records"] = True (valid file with the flag). It is not read here. expected_task: when a string, a valid file for another
    task (or without a string task) sends the whole run to the text path."""
    names = test_basenames(ws, rule) - prod_names; lines, run, failed, skipped = [], 0, 0, 0
    roots = parse_results(resdir)
    allowed = allowed_names(ws, rule)
    sf_flags = {}
    sf, sf_why = load_structured(resdir, SF_MIN_MTIME, sf_flags, expected_task)
    if sf is None and sf_why == "no file" and SF_COPY_WHY: sf_why = SF_COPY_WHY[0]   # round 2: a refusal at copy time keeps its own reason
    if stop is not None: stop.update(sf_flags)
    want = {}                                           # failed XML cases per (class, test) key
    if sf is not None:
        for case in (c for r in roots for c in r.iter("testcase")):
            if case.find("failure") is not None or case.find("error") is not None:
                key = (case.get("classname", ""), case.get("name") or ""); want[key] = want.get(key, 0) + 1
    for root in roots:
        for tc in root.iter("testcase"):
            run += 1
            fl = tc.find("failure"); er = tc.find("error"); sk = tc.find("skipped"); bad = fl if fl is not None else er
            if sk is not None: skipped += 1
            if bad is None: continue
            failed += 1
            raw = bad.get("message") or ""; msg = one_line(raw)
            body = bad.text or ""
            def clean(text):
                if guard is None: return "message withheld (redaction lists unavailable)"
                allow, allow_fqn, deny, work = guard
                out, withheld = redact.redact_type_and_message(text, allow, allow_fqn, deny)
                if withheld or (out and redact.leak_hit(out, work)):
                    return "message withheld (ref %s#%d)" % (ref, failed)
                return out
            lines.append("FAIL %s > %s: %s" % (shown_class(tc.get("classname", "").split(".")[-1], allowed), shown_test(tc.get("name") or "", allowed), clean(msg)[:400]))
            # item 13: a copy of the top-level message at the start of the trace is skipped (CRLF, CR, LF alike); otherwise nothing is.
            # Fallback (owner, ArrayComparisonFailure): a copy without the attribute's leading "<type>: " counts too.
            tail = re.sub(r"^[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)*: ", "", raw, count=1)
            pats = []
            for cand in (raw, tail):
                if cand: pats.append(re.compile("(?:\r\n|\r|\n)".join(re.escape(p) for p in re.split(r"\r\n|\r|\n", cand))))
            def copy_end(pos):
                for pat in pats:
                    m0 = pat.match(body, pos)
                    if m0: return m0.end()
                return None
            top, pick_why = None, sf_why
            if sf is not None:
                k = (tc.get("classname", ""), tc.get("name") or "")
                if k not in sf: pick_why = SF_NO_RECORDS_WHY if sf_flags.get("no_records") else "no record for this test"
                elif want.get(k) != 1 or len(sf[k]) != 1: pick_why = "duplicate (class, test) key: not provably unique"   # R7: one record and one failed case, else the text path
                else:
                    top, pick_why = sf_pick(sf[k][0], bad)
                    if top is not None and sf_partial(top): top, pick_why = None, "record is partial (cut node or failed getter)"
            if top is not None: body = ""               # a usable record: the trace text is not parsed at all
            frames, causes, dropped = [], [], 0
            pos = copy_end(0) or 0
            while pos < len(body):
                eol = body.find("\n", pos); eol = len(body) if eol < 0 else eol
                flat = one_line(body[pos:eol]).rstrip(); s = flat.lstrip(); nxt = eol + 1
                if FRAME_RE.fullmatch(s):
                    m = re.match(r"at .*\(([^():]+\.(?:kt|java)):(\d+)\)", s)
                    if m and m.group(1) in names: frames.append("%s:%s" % (m.group(1), m.group(2)))
                    else: dropped += 1                  # a frame in any file the agent cannot see, or without file info
                else:
                    mc = CAUSE_RE.match(flat)
                    if mc:
                        # reviewer decision: a nested cause whose text is a verbatim copy of the top message (after "Caused by: " or after
                        # "Caused by: <type>: ") gives no frame, cause or omitted count from its continuation lines; the cause line stays,
                        # also when the 3 slots are full. Its entry shows the copy's FIRST line only (CR, CRLF, LF all end a line);
                        # whatever follows the copy is handled where it sits.
                        entry = flat
                        starts = [pos + len("Caused by: ")]
                        if mc.group(0).endswith(": "): starts.append(pos + mc.end())
                        for st in starts:
                            e = copy_end(st)
                            if e is not None:
                                brk = re.search(r"[\r\n]", body[st:e])
                                if brk: entry = one_line(body[pos:st + brk.start()]).rstrip()
                                nxt = e; break
                        if len(causes) < 3: causes.append(clean(entry.lstrip()[len("Caused by:"):].strip())[:300])
                pos = nxt
            if top is not None: frames, causes, dropped = sf_rows(top, names, clean)
            if paths is not None:
                paths.append({"class": tc.get("classname", ""), "test": tc.get("name") or "", "path": "structured" if top is not None else "text",
                              "why": ("matched on " + pick_why) if top is not None else pick_why})
            more = " (+%d more)" % (len(frames) - 10) if len(frames) > 10 else ""
            # items 9, 11: always exactly these three rows after the FAIL line (2 + 4 leading spaces once main adds its own 2)
            lines.append("    at: " + (", ".join(frames[:10]) + more if frames else "-"))
            lines.append("    causes: " + (" | ".join(causes) if causes else "-"))
            lines.append("    omitted frames: %d" % dropped)
    return lines, run, failed, skipped


def count_all(text, sub):
    """Occurrences of sub in text, overlapping ones included (so an anchor 'aa' in 'aaa' counts 2, not 1)."""
    n, i = 0, text.find(sub)
    while i != -1:
        n += 1; i = text.find(sub, i + 1)
    return n


def rev_file(rev, rel):
    """(text, error) of a production file at the revision, read from git (never from the workspace)."""
    if not rel.startswith(MUTANT_ROOT) or rel.startswith("/") or "\\" in rel or ".." in rel.split("/") or "\0" in rel:
        return None, "file %r is not inside %s" % (rel, MUTANT_ROOT)
    p = subprocess.run(["git", "--git-dir", sb_ws.GIT_DIR, "ls-tree", rev, "--", rel], capture_output=True)
    line = p.stdout.decode("utf-8", "replace").strip()
    if p.returncode != 0 or not line: return None, "file %s does not exist at the revision" % rel
    mode, typ = line.split(None, 2)[:2]
    if typ != "blob" or mode not in ("100644", "100755"): return None, "file %s is not a regular file" % rel
    q = subprocess.run(["git", "--git-dir", sb_ws.GIT_DIR, "show", "%s:%s" % (rev, rel)], capture_output=True)
    try: return q.stdout.decode("utf-8"), None
    except UnicodeDecodeError: return None, "file %s is not UTF-8" % rel


def mutant_problem(m, rev, cache):
    """None when the mutant is well formed and every anchor is exact; else the reason. Edits apply in order."""
    if not (isinstance(m.get("edits"), list) and m["edits"]): return "edits must be a non-empty list"
    if len(m["edits"]) > MAX_EDITS: return "more than %d edits" % MAX_EDITS
    cur = {}
    for k, e in enumerate(m["edits"], 1):
        if not (isinstance(e, dict) and set(e) == {"file", "old", "new"} and all(isinstance(e[x], str) for x in e)): return "edit %d: needs exactly the string keys file, old, new" % k
        if e["old"] == "": return "edit %d: old is empty" % k
        if e["old"] == e["new"]: return "edit %d: old and new are equal (no change)" % k
        f = e["file"]
        if f not in cache: cache[f] = rev_file(rev, f)
        orig, err = cache[f]
        if err: return "edit %d: %s" % (k, err)
        n0 = count_all(orig, e["old"])
        if n0 != 1: return "edit %d: old occurs %d times in %s at the revision (must be exactly 1)" % (k, n0, f)
        text = cur.get(f, orig); n = count_all(text, e["old"])
        if n != 1: return "edit %d: old occurs %d times in %s after the earlier edits of this mutant (must be exactly 1)" % (k, n, f)
        cur[f] = text.replace(e["old"], e["new"], 1)
    return None


def check_mutants(ws, rev, acc):
    """(list of (id or None, problem or None), fatal message or None) for the accepted mutants/MUTANTS.json."""
    if MUTANT_FILE not in [a[1] for a in acc]:
        return [], "no %s among the accepted changes (write it with the Write tool; nothing else is accepted)" % MUTANT_FILE
    try: data = json.loads(sb_ws.checked_bytes(ws, MUTANT_FILE).decode("utf-8"))
    except ValueError as e: return [], "%s is not valid JSON: %s" % (MUTANT_FILE, str(e)[:200])
    if not isinstance(data, list) or not data: return [], "%s must be a non-empty JSON list of mutants" % MUTANT_FILE
    ids = [m.get("id") for m in data if isinstance(m, dict)]
    cache, out = {}, []
    for i, m in enumerate(data, 1):
        name = m.get("id") if isinstance(m, dict) and isinstance(m.get("id"), str) else "#%d" % i
        if not isinstance(m, dict): out.append((name, "mutant is not an object")); continue
        if set(m) != {"id", "description", "expected_effect", "edits"}: out.append((name, "keys must be exactly id, description, expected_effect, edits")); continue
        if not (isinstance(m["id"], str) and MUTANT_ID_RE.fullmatch(m["id"])): out.append((name, "id must match [A-Za-z0-9_]{1,60}")); continue
        if not all(isinstance(m[x], str) and m[x].strip() for x in ("description", "expected_effect")): out.append((name, "description and expected_effect must be non-empty strings")); continue
        if ids.count(m["id"]) > 1: out.append((name, "duplicate id (ids must be unique)")); continue
        out.append((name, mutant_problem(m, rev, cache)))
    return out, None


def apply_mutant(m, scratch):
    for e in m["edits"]:
        p = os.path.join(scratch, e["file"]); text = open(p, encoding="utf-8").read()
        if count_all(text, e["old"]) != 1: raise SystemExit("internal error: anchor not unique in the scratch tree")
        open(p, "w", encoding="utf-8").write(text.replace(e["old"], e["new"], 1))


def mutant_main(cmd, mid):
    man, ws, base_tmp, base, acc, rej, dele = sb_ws.classify("ck-mutant")
    scratch = None
    try:
        head = "RUNNER ck-mutant %s%s @ %s: %d rejected workspace change(s) ignored" % (cmd, " " + mid if mid else "", man["rev"][:12], len(rej))
        results, fatal = check_mutants(ws, man["rev"], acc)
        if fatal:
            print(head + "\nCHECK FAILED: " + fatal); sys.exit(1)
        if cmd == "check":
            bad = [r for r in results if r[1]]
            out = [head] + ["  %s: %s" % (n, "OK" if p is None else "FAILED: " + p) for n, p in results]
            out.append("CHECK %s: %d mutant(s), %d OK, %d failed" % ("FAILED" if bad else "OK", len(results), len(results) - len(bad), len(bad)))
            print("\n".join(out)); sys.exit(1 if bad else 0)
        data = json.loads(sb_ws.checked_bytes(ws, MUTANT_FILE).decode("utf-8"))
        sel = [m for m in data if isinstance(m, dict) and m.get("id") == mid]
        if not sel:
            print(head + "\nCOMPILE REFUSED: no mutant with id %s in %s" % (mid, MUTANT_FILE)); sys.exit(1)
        prob = [p for n, p in results if n == mid][0]
        if prob:
            print(head + "\nCOMPILE REFUSED: mutant %s is invalid: %s (run `check`)" % (mid, prob)); sys.exit(1)
        runid, rundir = new_run_dir("ck-mutant-%s-%s" % (mid, datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")))
        lock = run_lock()
        if not runner_clear(): refuse_survivors("before the build")
        scratch = prepare_tree("ck-mutant", ws, man["rev"], [], base_tmp)          # the revision without app/src/test; the workspace is not overlaid
        apply_mutant(sel[0], scratch)
        open_to_build(scratch)
        rc, clog, blog, resdir = run_build("ck-mutant", "compile", mid, scratch, runid)
        if not runner_clear(): refuse_survivors("after the build")
        clog, blog = collect_outputs(clog, blog, None, rundir)
        diags, omitted = filter_diagnostics(clog, scratch, "ck-mutant")
        text = open(clog, errors="replace").read() if os.path.exists(clog) else ""
        ok = ("BUILD SUCCESSFUL" in text) and rc == 0
        out = [head, "BUILD %s (exit %s)" % ("SUCCESSFUL" if ok else "FAILED", rc)] + ["  " + d for d in diags[:60]]
        if omitted: out.append("  (%d diagnostic(s) in files you cannot see were omitted)" % omitted)
        print("\n".join(out[:MAX_LINES + 40]))
        json.dump({"run": runid, "role": "ck-mutant", "cmd": "compile", "mutant": mid, "rev": man["rev"], "exit": rc}, open(os.path.join(rundir, "record.json"), "w"), indent=1)
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(base_tmp, ignore_errors=True)
        if scratch:
            name = os.path.basename(scratch)
            for leftover in ("compile-%s.log" % name, "build-%s.log" % name):
                try: os.remove(os.path.join(M, leftover))
                except OSError: pass
            shutil.rmtree(os.path.join(M, "results", name), ignore_errors=True)
            shutil.rmtree(scratch, ignore_errors=True)
            report_leftover(scratch)


def main():
    global SF_MIN_MTIME
    SF_MIN_MTIME = int(time.time())                     # H12: a ck-failures.json older than this run is never used
    role, cmd, cls = parse(sys.argv[1:])
    if role == "ck-mutant": return mutant_main(cmd, cls)
    man, ws, base_tmp, base, acc, rej, dele = sb_ws.classify(role)
    assert re.fullmatch(r"[0-9a-f]{40}", man["rev"]), "revision is not a full commit SHA"   # the lists and the tree must share one exact revision
    runid, rundir = new_run_dir("%s-%s" % (role, datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")))
    scratch = None; work = None; failure_paths = []; stop_info = {}
    try:
        rule = test_read_rule(man) if role == "ck-test" else None
        lock = run_lock()
        if not runner_clear(): refuse_survivors("before the build")
        scratch = prepare_tree(role, ws, man["rev"], acc, base_tmp, rule)
        open_to_build(scratch)
        rc, clog, blog, resdir = run_build(role, cmd, cls, scratch, runid)
        if not runner_clear(): refuse_survivors("after the build")
        clog, blog = collect_outputs(clog, blog, None if rc == 124 else resdir, rundir, SF_MIN_MTIME)   # H5: no results after a timeout
        guard, guard_note, cleaner = None, None, None
        if role == "ck-test":
            work = tempfile.mkdtemp(prefix="ckguard_", dir=M)     # on the build disk, never in /tmp; created only AFTER the ckrunner build has finished (it holds the full forbidden list); removed in the finally below
            try:
                guard = redact.build_lists(man["rev"], sb_ws.GIT_DIR, work) + (work,)
            except Exception as e:                      # any failure, not only GuardError: fail closed, never crash with messages
                guard = None; guard_note = "  (redaction lists unavailable: %s; messages withheld)" % type(e).__name__
            cleaner = make_cleaner(guard, ws, runid, rule)
        log = blog if os.path.exists(blog) and cmd != "compile" else clog
        tests = role == "ck-test" and cmd != "compile"
        diags, omitted = filter_diagnostics(log if os.path.exists(log) else clog, scratch, role, cleaner, flat=tests)
        out = ["RUNNER %s %s%s @ %s: applied %d accepted change(s) to a fresh copy of the revision; %d rejected change(s) ignored; %d deletion(s) ignored" % (
            role, cmd, " " + cls if cls else "", man["rev"][:12], len(acc), len(rej), len(dele))]
        out += ["  rejected: %s (%s)" % (r, w) for _, r, w in rej]
        text = open(log, errors="replace").read() if os.path.exists(log) else ""
        ok = ("BUILD SUCCESSFUL" in text) and rc == 0
        out.append("BUILD %s (exit %s)" % ("SUCCESSFUL" if ok else "FAILED", rc))
        out += ["  " + d for d in diags[:MAX_DIAG_SHOWN]]
        if guard_note: out.append(guard_note)
        if omitted: out.append("  (%d diagnostic(s) in files you cannot see were omitted)" % omitted)
        if tests:
            run = failed = skipped = 0                    # (the values when the results are unreadable)
            try:
                # H12 / OD6: the extra keyword arguments go through a partial, so that the call text below stays as the H8 mutation anchor
                # (mutate_h8.py line 17: the argument list that ends with the rule) and occurs exactly once
                collect = functools.partial(filter_results, paths=failure_paths, stop=stop_info, expected_task=SF_TASK)
                lines, run, failed, skipped = collect(os.path.join(rundir, "results"), ws, guard, runid, production_basenames(man["rev"]), rule)
                status = "TESTS: run %d, failed %d, skipped %d" % (run, failed, skipped)
            except UnreadableResults:
                lines, status = [], UNREADABLE_RESULTS
            dnf = did_not_finish_line(stop_info, failed, ok, rc == 124)    # OD5: at most ONE fixed sentence; a constant, so it needs no cleaning
            del out[MAX_LINES + 40 - 5:]                  # H10: the caps never remove the status line, and room stays for one whole failure block
            if dnf: del out[MAX_LINES + 40 - 6:]          # OD5: one more line is reserved for the sentence, so the cap can neither drop it nor take a failure block's room
            out.append(status)
            if dnf: out.append(dnf)
            room = (MAX_LINES + 40 - len(out)) // 4       # whole failure blocks (4 rows each) that fit under the total cap
            out += ["  " + l for l in lines[:4 * min(room, MAX_LINES // 4)]]   # item 12: never splits a block; at most 30 blocks
            out = [one_line(l) for l in out]              # H10: rejected file names, diagnostics, result text
        print("\n".join(out[:MAX_LINES + 40]))
        json.dump({"run": runid, "role": role, "cmd": cmd, "class": cls, "rev": man["rev"], "exit": rc, "accepted": [a[1] for a in acc], "rejected": rej,
                   "failure_paths": failure_paths, **COPY_OUTCOME, **({"task_stop": stop_info["task_stop"]} if "task_stop" in stop_info else {})},
                  open(os.path.join(rundir, "record.json"), "w"), indent=1)
        sys.exit(0 if ok else 1)
    finally:
        shutil.rmtree(base_tmp, ignore_errors=True)
        if work: shutil.rmtree(work, ignore_errors=True)
        if scratch:
            name = os.path.basename(scratch)            # the raw copies are in the run folder; remove the build disk leftovers
            for leftover in ("compile-%s.log" % name, "build-%s.log" % name):
                try: os.remove(os.path.join(M, leftover))
                except OSError: pass
            shutil.rmtree(os.path.join(M, "results", name), ignore_errors=True)
            shutil.rmtree(scratch, ignore_errors=True)
            report_leftover(scratch)


if __name__ == "__main__":
    main()

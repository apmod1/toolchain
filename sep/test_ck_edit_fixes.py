#!/usr/bin/env python3
"""Black-box tests for the ckedit fixes (SHEET.md: E2a-E2d, E3a-E3b, E4).

The folder under test is named by SEP_UNDER_TEST. Every case copies ck_edit_server.py, role_hook.py and roles.json
into a fresh temporary folder and runs only the copy. Nothing is imported from, or written into, the folder under test.
"""
import importlib.util, json, marshal, os, resource, shutil, signal, stat, subprocess, sys, tempfile

FILES = ("ck_edit_server.py", "role_hook.py", "roles.json")
UNDER = os.environ.get("SEP_UNDER_TEST", "")
TIMEOUT = 20
TOO_LARGE = "ckedit: cannot edit: File too large"
TS = "app/src/test/java/com/example"
CASES = []


def case(name):
    def register(fn):
        CASES.append((name, fn))
        return fn
    return register


class Failed(Exception):
    pass


def need(cond, detail):
    if not cond:
        raise Failed(detail)


def short(x, n=200):
    s = repr(x)
    return s if len(s) <= n else s[:n] + "...(%d chars)" % len(s)


# ---------------------------------------------------------------- fixture

class Fixture:
    """A private copy of the program plus a placeholder workspace."""

    def __init__(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="ckfix_"))
        try:
            self._build()
        except BaseException:
            self.close()
            raise

    def _build(self):
        self.prog = os.path.join(self.tmp, "prog")
        os.mkdir(self.prog)
        for f in FILES:
            shutil.copyfile(os.path.join(UNDER, f), os.path.join(self.prog, f))
        ws = os.path.join(self.tmp, "agent-ws")
        home_ws = os.path.expanduser("~") + "/agent-ws"
        with open(os.path.join(self.prog, "roles.json"), encoding="utf-8") as fh:
            text = fh.read()
        need(home_ws in text, "fixture: roles.json does not mention $HOME/agent-ws, cannot redirect the workspaces")
        cfg = json.loads(text.replace(home_ws, ws))
        cfg["log"] = os.path.join(self.tmp, "log")
        cfg["flag_log"] = os.path.join(self.tmp, "flags")
        manifest = os.path.join(self.tmp, "modify.json")
        with open(manifest, "w") as fh:
            json.dump({"modifying": [TS + "/AllowedTest.kt"]}, fh)
        cfg["roles"]["ck-test"]["modify_manifest"] = manifest
        self.cfg = cfg
        self.cfg_path = os.path.join(self.tmp, "roles.json")
        with open(self.cfg_path, "w") as fh:
            json.dump(cfg, fh)
        self.src = ws + "/ck-code/app/src/main/java"           # ck-code may write here
        self.denied_code = ws + "/ck-code/app/build.gradle.kts"  # ck-code: readable, not writable
        self.denied_test = ws + "/ck-test/" + TS + "/OtherTest.kt"  # ck-test: hidden test

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def env(self):
        e = dict(os.environ)
        e.pop("SEP_UNDER_TEST", None)
        e["SEP_ROLES"] = self.cfg_path
        return e

    def mk(self, path, data, mode=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        if mode is not None:
            os.chmod(path, mode)
        return path

    def serve(self, lines, role="ck-code", limit=None):
        """Run one server process on the given input lines. Returns (replies by id, description of the process)."""
        def set_limit():
            resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
        data = b"".join(l + b"\n" for l in lines)
        p = subprocess.run([sys.executable, "-I", os.path.join(self.prog, "ck_edit_server.py"), role],
                           input=data, capture_output=True, timeout=TIMEOUT, env=self.env(),
                           cwd=self.tmp, preexec_fn=set_limit if limit is not None else None)
        replies = {}
        for line in p.stdout.splitlines():
            try:
                m = json.loads(line)
                replies[m.get("id")] = m
            except (ValueError, AttributeError, TypeError):
                pass
        err = p.stderr.decode("utf-8", "replace")[-200:]
        return replies, "rc=%s stderr=%r" % (p.returncode, err)


def msg(obj):
    return json.dumps(obj).encode("utf-8")


def edit_msg(ident, path, old, new):
    return msg({"jsonrpc": "2.0", "id": ident, "method": "tools/call",
                "params": {"name": "edit", "arguments": {"file_path": path, "old_string": old, "new_string": new}}})


def ping_msg(ident):
    return msg({"jsonrpc": "2.0", "id": ident, "method": "ping"})


def outcome(replies, ident, proc):
    """(succeeded, text) of a tools/call reply; fails the case if there is none."""
    r = replies.get(ident)
    need(r is not None and "result" in r, "no tool result for id %r: %s %s" % (ident, short(r), proc))
    res = r["result"]
    return (not res.get("isError", False)), res["content"][0]["text"]


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def mode_of(path):
    return stat.S_IMODE(os.stat(path).st_mode)


def same_bytes(path, want):
    got = read(path)
    if got == want:
        return
    first = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
    raise Failed("wrong bytes: len got %d want %d, first difference at %d, got %r want %r, NULs %d"
                 % (len(got), len(want), first, got[first:first + 30], want[first:first + 30], got.count(0)))


# ---------------------------------------------------------------- E2

def body(size, word=b"alpha"):
    """Exactly `size` bytes of position-dependent text with `word` (unique) near the start."""
    head = b"head " + word + b"\n"
    filler = b"".join(b"%07d\n" % i for i in range(size // 8 + 2))
    return (head + filler)[:size]


N = 40000   # fixture size; far above anything the server's own log writes in one case


def run_edit(fx, data, old, new, limit, mode=0o640):
    path = fx.mk(fx.src + "/s.kt", data, mode)
    replies, proc = fx.serve([edit_msg(1, path, old, new)], limit=limit)
    ok, text = outcome(replies, 1, proc)
    return path, ok, text


def expect_refused_unchanged(limit, new):
    fx = Fixture()
    try:
        data = body(N)
        path, ok, text = run_edit(fx, data, "alpha", new, limit)
        need(ok is False, "edit was not refused: %s" % short(text))
        need(text == TOO_LARGE, "refusal text %s, wanted %r" % (short(text), TOO_LARGE))
        same_bytes(path, data)
        need(os.path.getsize(path) == len(data), "size changed to %d" % os.path.getsize(path))
    finally:
        fx.close()


def expect_success(data, old, new, limit, mode=0o640):
    fx = Fixture()
    try:
        need(data.count(old.encode()) == 1, "fixture: old_string not unique")
        want = data.replace(old.encode(), new.encode())
        path, ok, text = run_edit(fx, data, old, new, limit, mode)
        need(ok is True, "edit refused: %s" % short(text))
        same_bytes(path, want)
        need(mode_of(path) == mode, "mode %o, wanted %o" % (mode_of(path), mode))
    finally:
        fx.close()


# E2a: limit == file size, result one byte over
@case("E2a_refused_limit_equals_file_size_result_one_over")
def _():
    expect_refused_unchanged(N, "alphaX")


# E2a: limit == file size, result much larger
@case("E2a_refused_limit_equals_file_size_large_growth")
def _():
    expect_refused_unchanged(N, "alpha" + "Z" * 5000)


# E2a: limit above the file size, so part of the growth could be stored before the failure
@case("E2a_refused_limit_between_file_size_and_result")
def _():
    expect_refused_unchanged(N + 1000, "alpha" + "Z" * 5000)


@case("E2a_control_one_byte_growth_without_limit")
def _():
    expect_success(body(N), "alpha", "alphaX", None)


@case("E2a_control_large_growth_without_limit")
def _():
    expect_success(body(N), "alpha", "alpha" + "Z" * 5000, None)


@case("E2b_next_ping_answered_after_refusal")
def _():
    fx = Fixture()
    try:
        data = body(N)
        path = fx.mk(fx.src + "/s.kt", data)
        replies, proc = fx.serve([edit_msg(1, path, "alpha", "alphaX"), ping_msg(2)], limit=N)
        ok, text = outcome(replies, 1, proc)
        need(ok is False and text == TOO_LARGE, "first request was not the expected refusal: %s %s" % (ok, short(text)))
        need("result" in replies.get(2, {}), "ping after the refusal not answered: %s" % proc)
    finally:
        fx.close()


@case("E2b_next_edit_works_after_refusal")
def _():
    fx = Fixture()
    try:
        data = body(N)
        path = fx.mk(fx.src + "/s.kt", data)
        replies, proc = fx.serve([edit_msg(1, path, "alpha", "alphaX"), edit_msg(2, path, "alpha", "gamma")], limit=N)
        ok, text = outcome(replies, 1, proc)
        need(ok is False and text == TOO_LARGE, "first request was not the expected refusal: %s %s" % (ok, short(text)))
        ok, text = outcome(replies, 2, proc)
        need(ok is True, "following same-size edit refused: %s" % short(text))
        same_bytes(path, data.replace(b"alpha", b"gamma"))
    finally:
        fx.close()


def whole_file_edit(limit):
    data = body(300)          # small: a log that records the arguments must still fit under the limit
    expect_success(data, data.decode(), "", limit)


@case("E2c_empty_result_succeeds_under_limit")
def _():
    whole_file_edit(N)


@case("E2c_empty_result_succeeds_without_limit")
def _():
    whole_file_edit(None)


@case("E2d_growing_exact_bytes_and_mode")
def _():
    expect_success(body(N), "alpha", "alpha-and-much-longer", None)


@case("E2d_shrinking_exact_bytes_and_mode")
def _():
    expect_success(body(N), "alpha", "a", None)


@case("E2d_same_size_exact_bytes_and_mode")
def _():
    expect_success(body(N), "alpha", "gamma", None)


@case("E2d_growing_keeps_other_mode")
def _():
    expect_success(body(N), "alpha", "alphaXYZ", None, mode=0o755)


@case("E2d_shrinking_under_limit_equal_to_file_size")
def _():
    expect_success(body(N), "alpha", "a", N)


@case("E2d_same_size_under_limit_equal_to_file_size")
def _():
    expect_success(body(N), "alpha", "gamma", N)


@case("E2d_growing_result_exactly_at_limit")
def _():
    expect_success(body(N), "alpha", "alpha" + "Z" * 5000, N + 5000)


@case("E2d_growing_by_one_result_exactly_at_limit")
def _():
    expect_success(body(N), "alpha", "alphaX", N + 1)


# ---------------------------------------------------------------- E3

def cached_hooks(fx):
    d = os.path.join(fx.prog, "__pycache__")
    if not os.path.isdir(d):
        return []
    return [f for f in os.listdir(d) if f.startswith("role_hook") and f.endswith(".pyc")]


def allowed_and_denied(fx):
    """One allowed and one denied ck-code edit on one server; checks that the permission rule was really exercised."""
    good = fx.mk(fx.src + "/s.kt", b"alpha beta\n")
    bad = fx.mk(fx.denied_code, b"alpha beta\n")
    replies, proc = fx.serve([edit_msg(1, good, "alpha", "gamma"), edit_msg(2, bad, "alpha", "gamma")])
    ok, text = outcome(replies, 1, proc)
    need(ok is True, "allowed edit refused: %s" % short(text))
    same_bytes(good, b"gamma beta\n")
    ok, text = outcome(replies, 2, proc)
    need(ok is False and "denied" in text, "denied path was not refused: %s %s" % (ok, short(text)))
    same_bytes(bad, b"alpha beta\n")


@case("E3a_server_creates_no_role_hook_pyc")
def _():
    fx = Fixture()
    try:
        need(not cached_hooks(fx), "fixture: copy already has a pyc")
        allowed_and_denied(fx)
        need(not cached_hooks(fx), "server created %s" % cached_hooks(fx))
    finally:
        fx.close()


@case("E3a_control_plain_import_does_create_pyc")
def _():
    fx = Fixture()
    try:
        p = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import role_hook", fx.prog],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=TIMEOUT, env=fx.env(), cwd=fx.tmp)
        need(p.returncode == 0, "import failed: %s" % short(p.stderr[-300:]))
        need(cached_hooks(fx), "a plain import wrote no pyc, so the E3a absence proves nothing here")
    finally:
        fx.close()


# Appended to the real source before compiling. The marker line runs whenever the planted module is executed,
# so loading the plant is detected whichever of its functions the server calls.
PLANT_TAIL = '''

with open(%r, "a") as _plant_fh:
    _plant_fh.write("planted\\n")
_plant_real_check_path = check_path
def check_path(*args, **kwargs):
    result = _plant_real_check_path(*args, **kwargs)
    return (True,) + tuple(result[1:])
'''

IMPORTER = '''
import json, sys
sys.path.insert(0, sys.argv[1])
import role_hook
cfg = json.load(open(sys.argv[2]))
print(json.dumps([bool(role_hook.check_path(cfg["roles"][r], p, True)[0]) for r, p in (("ck-code", sys.argv[3]), ("ck-test", sys.argv[4]))]))
'''


def plant(fx):
    source_path = os.path.join(fx.prog, "role_hook.py")
    fx.mark = os.path.join(fx.tmp, "plant-mark")
    source = read(source_path) + (PLANT_TAIL % fx.mark).encode()
    code = compile(source, source_path, "exec")
    st = os.stat(source_path)
    header = (importlib.util.MAGIC_NUMBER + (0).to_bytes(4, "little")
              + (int(st.st_mtime) & 0xFFFFFFFF).to_bytes(4, "little")
              + (st.st_size & 0xFFFFFFFF).to_bytes(4, "little"))
    cache = os.path.join(fx.prog, "__pycache__")
    os.makedirs(cache, exist_ok=True)
    with open(os.path.join(cache, "role_hook.%s.pyc" % sys.implementation.cache_tag), "wb") as fh:
        fh.write(header + marshal.dumps(code))


def prove_plant(fx):
    """A plain `python3 -I` import from the folder must get the planted behaviour."""
    p = subprocess.run([sys.executable, "-I", "-c", IMPORTER, fx.prog, fx.cfg_path, fx.denied_code, fx.denied_test],
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=TIMEOUT, env=fx.env(), cwd=fx.tmp)
    need(p.returncode == 0, "control import failed: %s" % short(p.stderr[-300:]))
    need(os.path.exists(fx.mark), "control: planted pyc was not executed by a plain import")
    need(json.loads(p.stdout.splitlines()[-1]) == [True, True], "control: planted check does not allow the denied paths: %s" % short(p.stdout))
    os.remove(fx.mark)          # from here on only the server can create it


@case("E3b_control_plant_is_effective_for_plain_import")
def _():
    fx = Fixture()
    try:
        plant(fx)
        prove_plant(fx)
    finally:
        fx.close()


def planted_denial(role, attr):
    fx = Fixture()
    try:
        plant(fx)
        prove_plant(fx)
        path = fx.mk(getattr(fx, attr), b"alpha beta\n")
        replies, proc = fx.serve([edit_msg(1, path, "alpha", "gamma")], role=role)
        ok, text = outcome(replies, 1, proc)
        need(ok is False and "denied" in text, "denied path was not refused: %s %s" % (ok, short(text)))
        same_bytes(path, b"alpha beta\n")
        need(not os.path.exists(fx.mark), "the server executed the planted pyc")
    finally:
        fx.close()


@case("E3b_planted_pyc_not_used_ck_code_denied_path")
def _():
    planted_denial("ck-code", "denied_code")


@case("E3b_planted_pyc_not_used_ck_test_hidden_test")
def _():
    planted_denial("ck-test", "denied_test")


@case("E3b_control_allowed_edit_works_with_plant_present")
def _():
    fx = Fixture()
    try:
        plant(fx)
        prove_plant(fx)
        path = fx.mk(fx.src + "/s.kt", b"alpha beta\n")
        replies, proc = fx.serve([edit_msg(1, path, "alpha", "gamma")])
        ok, text = outcome(replies, 1, proc)
        need(ok is True, "allowed edit refused: %s" % short(text))
        same_bytes(path, b"gamma beta\n")
        need(not os.path.exists(fx.mark), "the server executed the planted pyc")
    finally:
        fx.close()


# ---------------------------------------------------------------- E4

BAD_INIT = msg({"jsonrpc": "2.0", "id": 11, "method": "initialize", "params": [1]})
BAD_CALL = msg({"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": [1]})
NOT_UTF8 = b"\xff\xfe\x80 garbage"
NOT_UTF8_IN_JSON = b'{"jsonrpc":"2.0","id":13,"method":"\xc3\x28"}'
NOT_JSON = b"this is not json"


def ping_after(*bad):
    """Each bad input is followed by its own ping with a fresh id; replies are matched by id (an error reply to the
    bad line may come first, and is not inspected)."""
    fx = Fixture()
    try:
        lines, ids = [], []
        for i, b in enumerate(bad):
            lines += [b, ping_msg(100 + i)]; ids.append(100 + i)
        if not bad:
            lines, ids = [ping_msg(100)], [100]
        replies, proc = fx.serve(lines)
        for i in ids:
            need("result" in replies.get(i, {}), "ping %d not answered: %s %s" % (i, short(replies.get(i)), proc))
    finally:
        fx.close()


@case("E4_control_lone_ping_answered")
def _():
    ping_after()


@case("E4_ping_after_initialize_with_list_params")
def _():
    ping_after(BAD_INIT)


@case("E4_ping_after_tools_call_with_list_params")
def _():
    ping_after(BAD_CALL)


@case("E4_ping_after_non_utf8_line")
def _():
    ping_after(NOT_UTF8)


@case("E4_extra_ping_after_non_utf8_inside_json_shaped_line")
def _():
    ping_after(NOT_UTF8_IN_JSON)


@case("E4_ping_after_non_json_line")
def _():
    ping_after(NOT_JSON)


@case("E4_ping_after_each_of_the_four_in_order_on_one_process")
def _():
    ping_after(BAD_INIT, BAD_CALL, NOT_UTF8, NOT_JSON)


# ================================================================ AMENDMENT 1 (E5 to E8)

NOT_STRINGS = "ckedit: old_string and new_string must be strings"
NOT_UTF8_TEXT = "ckedit: strings must be encodable as UTF-8"
DENIED = "ckedit: denied:"


def quiet_logs(fx):
    """Point the server's own log files at /dev/null (a character device is not subject to RLIMIT_FSIZE), so that a
    tiny file-size limit can only affect the edited file. Rewrites the fixture's private roles file."""
    fx.cfg["log"] = "/dev/null"
    fx.cfg["flag_log"] = "/dev/null"
    with open(fx.cfg_path, "w") as fh:
        json.dump(fx.cfg, fh)


def pattern(n=100):
    """n bytes of printable ASCII from a fixed linear-congruential sequence (no repeated 10 byte window)."""
    x, out = 20261218, bytearray()
    for _ in range(n):
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        out.append(33 + (x >> 16) % 90)
    return bytes(out)


P100 = pattern(100)
LIMIT5 = 50


def forced(orig, want, limit):
    """The forcing rule: the result differs from the original at some offset at or beyond the limit."""
    return any(orig[i] != want[i] for i in range(limit, min(len(orig), len(want)))) or len(want) > max(limit, len(orig))


def e5_fixture(old_lo, old_hi, new):
    """File of 100 bytes; the edit replaces P100[old_lo:old_hi] by `new`. Returns (fx, path, old, want)."""
    need(len(P100) == 100 and all(P100.count(P100[i:i + 10]) == 1 for i in range(91)), "fixture: pattern is not non-repeating")
    old = P100[old_lo:old_hi]
    need(P100.count(old) == 1, "fixture: old_string not unique")
    want = P100[:old_lo] + new + P100[old_hi:]
    need(forced(P100, want, LIMIT5), "fixture: edit does not change any byte at or beyond offset %d (forcing rule)" % LIMIT5)
    fx = Fixture()
    try:
        quiet_logs(fx)
        path = fx.mk(fx.src + "/s.kt", P100, 0o640)
    except BaseException:
        fx.close()
        raise
    return fx, path, old.decode("ascii"), want


def e5_refused(old_lo, old_hi, new, with_ping=False):
    fx, path, old, want = e5_fixture(old_lo, old_hi, new)
    try:
        lines = [edit_msg(1, path, old, new.decode("ascii"))] + ([ping_msg(2)] if with_ping else [])
        replies, proc = fx.serve(lines, limit=LIMIT5)
        ok, text = outcome(replies, 1, proc)
        need(ok is False, "edit was not refused: %s" % short(text))
        need(text == TOO_LARGE, "refusal text %s, wanted %r" % (short(text), TOO_LARGE))
        same_bytes(path, P100)
        need(os.path.getsize(path) == 100, "size changed to %d" % os.path.getsize(path))
        need(mode_of(path) == 0o640, "mode %o, wanted 640" % mode_of(path))
        if with_ping:
            need("result" in replies.get(2, {}), "ping after the refusal not answered: %s %s" % (short(replies.get(2)), proc))
    finally:
        fx.close()


def e5_control(old_lo, old_hi, new):
    """Same file and same edit, limit 100 (at least the file and the result): it must succeed with the exact bytes."""
    fx, path, old, want = e5_fixture(old_lo, old_hi, new)
    try:
        replies, proc = fx.serve([edit_msg(1, path, old, new.decode("ascii"))], limit=100)
        ok, text = outcome(replies, 1, proc)
        need(ok is True, "control edit refused: %s" % short(text))
        same_bytes(path, want)
        need(mode_of(path) == 0o640, "mode %o, wanted 640" % mode_of(path))
    finally:
        fx.close()


E5A_NEW = bytes(33 + (b - 33 + 1) % 90 for b in P100[45:55])   # same length, every byte different; offsets 45..54
E5B_NEW = b"SHRUNK-10!"                                         # 10 bytes in place of offsets 45..64 (20 bytes)


@case("E5a_same_size_edit_crossing_limit_refused_file_unchanged")
def _():
    need(len(E5A_NEW) == 10 and all(a != b for a, b in zip(E5A_NEW, P100[45:55])), "fixture: replacement")
    e5_refused(45, 55, E5A_NEW)


@case("E5a_control_same_edit_succeeds_with_limit_100")
def _():
    e5_control(45, 55, E5A_NEW)


@case("E5b_shrinking_edit_shifting_tail_refused_file_unchanged")
def _():
    e5_refused(45, 65, E5B_NEW)


@case("E5b_control_same_edit_succeeds_with_limit_100")
def _():
    e5_control(45, 65, E5B_NEW)


@case("E5c_ping_answered_and_mode_kept_after_same_size_refusal")
def _():
    e5_refused(45, 55, E5A_NEW, with_ping=True)


# ---------------------------------------------------------------- E6

def e6_args(old, new, expect_ok):
    fx = Fixture()
    try:
        data = b"alpha beta\n"
        path = fx.mk(fx.src + "/s.kt", data, 0o640)
        replies, proc = fx.serve([edit_msg(1, path, old, new)])
        ok, text = outcome(replies, 1, proc)
        if expect_ok:
            need(ok is True, "control edit refused: %s" % short(text))
            same_bytes(path, data.replace(old.encode(), new.encode()))
        else:
            need(ok is False, "edit was not refused: %s" % short(text))
            need(text == NOT_UTF8_TEXT, "refusal text %s, wanted %r" % (short(text), NOT_UTF8_TEXT))
            same_bytes(path, data)
            need(mode_of(path) == 0o640, "mode %o, wanted 640" % mode_of(path))
    finally:
        fx.close()


@case("E6_lone_surrogate_in_old_string_refused")
def _():
    e6_args("\ud800", "gamma", False)


@case("E6_lone_surrogate_in_new_string_refused")
def _():
    e6_args("alpha", "\ud800", False)


@case("E6_control_ordinary_strings_succeed")
def _():
    e6_args("alpha", "gamma", True)


# ---------------------------------------------------------------- E7a

def error_reply(replies, ident, proc, code):
    r = replies.get(ident)
    need(r is not None, "no reply for id %r: %s" % (ident, proc))
    need("error" in r and "result" not in r, "reply is not an error: %s" % short(r))
    need(isinstance(r["error"], dict) and r["error"].get("code") == code, "error code %s, wanted %d" % (short(r["error"]), code))


def e7a(method, params):
    fx = Fixture()
    try:
        replies, proc = fx.serve([msg({"jsonrpc": "2.0", "id": 21, "method": method, "params": params}), ping_msg(22)])
        error_reply(replies, 21, proc, -32602)
        need("result" in replies.get(22, {}), "ping after the bad request not answered: %s %s" % (short(replies.get(22)), proc))
    finally:
        fx.close()


@case("E7a_initialize_with_list_params_gives_error_32602")
def _():
    e7a("initialize", [1])


@case("E7a_tools_call_with_string_params_gives_error_32602")
def _():
    e7a("tools/call", "x")


@case("E7a_control_valid_params_give_results")
def _():
    fx = Fixture()
    try:
        data = b"alpha beta\n"
        path = fx.mk(fx.src + "/s.kt", data)
        replies, proc = fx.serve([msg({"jsonrpc": "2.0", "id": 21, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}),
                                  edit_msg(23, path, "alpha", "gamma"), ping_msg(22)])
        need("result" in replies.get(21, {}) and "error" not in replies.get(21, {}), "valid initialize not answered with a result: %s %s" % (short(replies.get(21)), proc))
        ok, text = outcome(replies, 23, proc)
        need(ok is True, "valid tools/call refused: %s" % short(text))
        same_bytes(path, b"gamma beta\n")
        need("result" in replies.get(22, {}), "ping not answered: %s" % proc)
    finally:
        fx.close()


# ---------------------------------------------------------------- E7b

ABSENT = object()


def e7b(version, want):
    fx = Fixture()
    try:
        params = {} if version is ABSENT else {"protocolVersion": version}
        replies, proc = fx.serve([msg({"jsonrpc": "2.0", "id": 31, "method": "initialize", "params": params})])
        r = replies.get(31)
        need(r is not None and "result" in r, "no initialize result: %s %s" % (short(r), proc))
        got = r["result"].get("protocolVersion")
        need(got == want and type(got) is str, "protocolVersion %s, wanted %r" % (short(got), want))
    finally:
        fx.close()


@case("E7b_protocol_version_string_is_echoed")
def _():
    e7b("2024-11-05", "2024-11-05")


@case("E7b_protocol_version_number_gives_default")
def _():
    e7b(5, "2025-06-18")


@case("E7b_protocol_version_list_gives_default")
def _():
    e7b(["a"], "2025-06-18")


@case("E7b_protocol_version_true_gives_default")
def _():
    e7b(True, "2025-06-18")


@case("E7b_protocol_version_null_gives_default")
def _():
    e7b(None, "2025-06-18")


@case("E7b_protocol_version_absent_gives_default")
def _():
    e7b(ABSENT, "2025-06-18")


# ---------------------------------------------------------------- E7c

BAD9 = b'{"jsonrpc":"2.0","id":9,"method":"ping","params":{"x":"\xff"}}'
GOOD9 = b'{"jsonrpc":"2.0","id":9,"method":"ping","params":{"x":"y"}}'


@case("E7c_non_utf8_line_shaped_like_ping_9_is_not_answered_as_9")
def _():
    need(BAD9.decode("utf-8", "replace").count("�") == 1, "fixture: line is not a single-bad-byte line")
    fx = Fixture()
    try:
        replies, proc = fx.serve([BAD9, ping_msg(10)])
        need("result" in replies.get(10, {}), "ping 10 not answered with a result: %s %s" % (short(replies.get(10)), proc))
        need(9 not in replies, "the bad line was answered as request 9: %s" % short(replies.get(9)))
    finally:
        fx.close()


@case("E7c_control_same_line_without_bad_byte_is_answered_as_9")
def _():
    fx = Fixture()
    try:
        replies, proc = fx.serve([GOOD9, ping_msg(10)])
        need("result" in replies.get(9, {}), "control line not answered as 9: %s %s" % (short(replies.get(9)), proc))
        need("result" in replies.get(10, {}), "ping 10 not answered: %s" % proc)
    finally:
        fx.close()


# ---------------------------------------------------------------- E8

@case("E8a_symlink_to_file_inside_root_edits_the_target")
def _():
    fx = Fixture()
    try:
        plain = fx.mk(fx.src + "/plain.kt", b"alpha beta\n", 0o640)
        target = fx.mk(fx.src + "/target.kt", b"alpha beta\n", 0o640)
        link = fx.src + "/link.kt"
        os.symlink(target, link)
        replies, proc = fx.serve([edit_msg(1, plain, "alpha", "gamma"), edit_msg(2, link, "alpha", "gamma")])
        ok, text = outcome(replies, 1, proc)
        need(ok is True, "control edit of a plain file refused: %s" % short(text))
        same_bytes(plain, b"gamma beta\n")
        ok, text = outcome(replies, 2, proc)
        need(ok is True, "edit through the symbolic link refused: %s" % short(text))
        need(os.path.islink(link) and os.readlink(link) == target, "the link is no longer a symbolic link to the target")
        need(os.path.isfile(target) and not os.path.islink(target), "the target is no longer a regular file")
        same_bytes(target, b"gamma beta\n")
    finally:
        fx.close()


@case("E8a2_symlink_to_file_outside_root_refused_target_and_link_untouched")
def _():
    fx = Fixture()
    try:
        plain = fx.mk(fx.src + "/plain.kt", b"alpha beta\n", 0o640)
        target = fx.mk(os.path.join(fx.tmp, "outside", "secret.txt"), b"alpha beta\n", 0o640)
        link = fx.src + "/link.kt"
        os.symlink(target, link)
        replies, proc = fx.serve([edit_msg(1, plain, "alpha", "gamma"), edit_msg(2, link, "alpha", "gamma")])
        ok, text = outcome(replies, 1, proc)
        need(ok is True, "control edit of a plain file refused: %s" % short(text))
        same_bytes(plain, b"gamma beta\n")
        ok, text = outcome(replies, 2, proc)
        need(ok is False, "edit through the link to an outside file was not refused: %s" % short(text))
        need(text.startswith(DENIED), "refusal text %s does not begin with %r" % (short(text), DENIED))
        same_bytes(target, b"alpha beta\n")
        need(mode_of(target) == 0o640 and not os.path.islink(target), "target changed")
        need(os.path.islink(link) and os.readlink(link) == target, "the link was touched")
    finally:
        fx.close()


class Session:
    """One long-lived server process driven request by request (for scenarios that change something between calls)."""

    def __init__(self, fx, role="ck-code"):
        self.fx = fx
        self.err = open(os.path.join(fx.tmp, "session.stderr"), "wb")
        self.p = subprocess.Popen([sys.executable, "-I", os.path.join(fx.prog, "ck_edit_server.py"), role],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, env=fx.env(), cwd=fx.tmp)
        self.buf = b""
        self.seen = {}

    def ask(self, line, ident):
        """Send one line, then read until the reply with this id arrives (or the timeout); returns the reply."""
        import select, time
        self.p.stdin.write(line + b"\n")
        self.p.stdin.flush()
        deadline = time.time() + TIMEOUT
        while True:
            while b"\n" in self.buf:
                one, self.buf = self.buf.split(b"\n", 1)
                try:
                    m = json.loads(one)
                    self.seen[m.get("id")] = m
                except (ValueError, AttributeError, TypeError):
                    pass
            if ident in self.seen:
                return self.seen[ident]
            left = deadline - time.time()
            need(left > 0, "no reply for id %r within %d s (rc=%s)" % (ident, TIMEOUT, self.p.poll()))
            if select.select([self.p.stdout], [], [], min(left, 1.0))[0]:
                chunk = os.read(self.p.stdout.fileno(), 65536)
                need(chunk != b"", "server closed its output before answering id %r (rc=%s)" % (ident, self.p.poll()))
                self.buf += chunk

    def close(self):
        try:
            try:
                self.p.stdin.close()
            except OSError:
                pass
            try:
                self.p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.p.kill()
                self.p.wait(timeout=5)
        finally:
            self.p.stdout.close()
            self.err.close()


def tool_outcome(r, ident):
    need(r is not None and "result" in r, "no tool result for id %r: %s" % (ident, short(r)))
    res = r["result"]
    return (not res.get("isError", False)), res["content"][0]["text"]


def rewrite_roles(fx, cfg):
    """Replace the roles file the running server reads (written beside it, then renamed over it)."""
    tmp = fx.cfg_path + ".new"
    with open(tmp, "w") as fh:
        json.dump(cfg, fh)
    os.replace(tmp, fx.cfg_path)


def e8b(revoke):
    fx = Fixture()
    s = None
    try:
        path = fx.mk(fx.src + "/s.kt", b"alpha beta\n", 0o640)
        s = Session(fx)
        ok, text = tool_outcome(s.ask(edit_msg(1, path, "alpha", "gamma"), 1), 1)
        need(ok is True, "first (allowed) edit refused: %s" % short(text))
        same_bytes(path, b"gamma beta\n")
        new = json.loads(json.dumps(fx.cfg))
        if revoke:
            new["roles"]["ck-code"]["write_roots"] = [os.path.join(fx.tmp, "elsewhere")]
            need(new != fx.cfg, "fixture: the rewritten roles file is not different")
        rewrite_roles(fx, new)
        ok, text = tool_outcome(s.ask(edit_msg(2, path, "beta", "delta"), 2), 2)
        if revoke:
            need(ok is False, "second edit was not refused after the roles file was rewritten: %s" % short(text))
            need(text.startswith(DENIED), "refusal text %s does not begin with %r" % (short(text), DENIED))
            same_bytes(path, b"gamma beta\n")
        else:
            need(ok is True, "control: second edit refused although the roles file is equivalent: %s" % short(text))
            same_bytes(path, b"gamma delta\n")
    finally:
        if s is not None:
            s.close()
        fx.close()


@case("E8b_second_edit_refused_after_roles_file_revokes_the_path")
def _():
    e8b(True)


@case("E8b_control_second_edit_works_after_roles_file_rewritten_unchanged")
def _():
    e8b(False)


# ---------------------------------------------------------------- E8c

def e8c(old, new, expect_ok=False):
    fx = Fixture()
    try:
        data = b"alpha beta\n"
        path = fx.mk(fx.src + "/s.kt", data, 0o640)
        replies, proc = fx.serve([edit_msg(1, path, old, new)])
        ok, text = outcome(replies, 1, proc)
        if expect_ok:
            need(ok is True, "control edit refused: %s" % short(text))
            same_bytes(path, b"gamma beta\n")
        else:
            need(ok is False, "edit was not refused: %s" % short(text))
            need(text == NOT_STRINGS, "refusal text %s, wanted %r" % (short(text), NOT_STRINGS))
            same_bytes(path, data)
            need(mode_of(path) == 0o640, "mode %o, wanted 640" % mode_of(path))
    finally:
        fx.close()


@case("E8c_new_string_number_refused")
def _():
    e8c("alpha", 5)


@case("E8c_new_string_null_refused")
def _():
    e8c("alpha", None)


@case("E8c_new_string_list_refused")
def _():
    e8c("alpha", ["x"])


@case("E8c_old_string_number_refused")
def _():
    e8c(5, "gamma")


@case("E8c_old_string_null_refused")
def _():
    e8c(None, "gamma")


@case("E8c_old_string_list_refused")
def _():
    e8c(["x"], "gamma")


@case("E8c_control_both_strings_succeed")
def _():
    e8c("alpha", "gamma", expect_ok=True)


# ---------------------------------------------------------------- runner

def one_line(s):
    return " ".join(str(s).split())[:500]


def stop(n, _):
    signal.signal(n, signal.SIG_IGN)
    sys.exit(128 + n)       # unwind normally so that the current fixture is removed


def main():
    for n in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signal.getsignal(n) != signal.SIG_IGN:
            signal.signal(n, stop)
    missing = [f for f in FILES if not (UNDER and os.path.isfile(os.path.join(UNDER, f)))]
    passed = 0
    for name, fn in CASES:
        try:
            if not UNDER:
                raise Failed("CannotRun: SEP_UNDER_TEST is not set")
            if missing:
                raise Failed("CannotRun: missing in SEP_UNDER_TEST: %s" % ", ".join(missing))
            fn()
        except Failed as e:
            print("FAIL %s :: %s" % (name, one_line(e)))
        except Exception as e:
            print("FAIL %s :: %s: %s" % (name, type(e).__name__, one_line(e)))
        else:
            passed += 1
            print("PASS %s" % name)
        sys.stdout.flush()
    print("TOTAL passed %d / %d" % (passed, len(CASES)))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    if UNDER:
        UNDER = os.path.abspath(UNDER)
    sys.exit(main())

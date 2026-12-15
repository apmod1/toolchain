import os, sys, tempfile, io, contextlib
sys.path[:0] = ["/home/vboxuser/toolchain/sep", "/home/vboxuser/toolchain/sep/runner"]
tmp = tempfile.mkdtemp(); os.environ.update(CK_RUN_M=tmp, CK_RUN_RUNS=tmp + "/runs", SB_LOCK_DIR=tmp + "/lk", PYTHONDONTWRITEBYTECODE="1")
import sb_ws, ck_run
ck_run.M = tmp
sb_ws.archive_into = lambda rev, paths, dest, *a, **k: open(os.path.join(dest, "f"), "w").write("x")
sb_ws.git = lambda *a, **k: b"f\n"
ck_run.check_source_sets = lambda rev: None
ck_run.prune_for_test_role = lambda scratch, rule: None
left = lambda: [d for d in os.listdir(tmp + "/ck-run")] if os.path.isdir(tmp + "/ck-run") else []
def run(role, breaker):
    real = {"chown": os.chown, "checked": getattr(sb_ws, "checked_bytes", None)}
    if breaker == "chown": os.chown = lambda *a, **k: (_ for _ in ()).throw(OSError("boom /secret/path"))
    if breaker == "overlay": sb_ws.checked_bytes = lambda ws, rel: (_ for _ in ()).throw(SystemExit(2))
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            ck_run.prepare_tree(role, "/nonexistent-ws", "a" * 40, [("A", "app/src/test/java/com/example/agent/T.kt", None)], tmp, {"workspace": "/x"})
        res = "returned"
    except SystemExit as e: res = "SystemExit(%s)" % e.code
    except BaseException as e: res = "%s: %s" % (type(e).__name__, e)
    finally:
        os.chown = real["chown"]
        if real["checked"]: sb_ws.checked_bytes = real["checked"]
    line = [l for l in out.getvalue().splitlines() if l.startswith("RUNNER REFUSED:")]
    leftover = left()
    for d in leftover: __import__("shutil").rmtree(tmp + "/ck-run/" + d, ignore_errors=True)
    print("%-8s break=%-8s -> %-34s refusal=%s leftover_scratch=%d" % (role, breaker, res, line[:1] and line[0][:80] or "-", len(leftover)))
for role in ("ck-test", "ck-code"):
    for b in ("none", "chown", "overlay"):
        run(role, b)

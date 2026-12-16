#!/usr/bin/env python3
"""O3 mutation round driver. Modes: list | plan N | baseline | shard I N | summarize DIR
Env: CK_ROOT (checkout, default .), CK_RESULTS (output folder, default ./results), CK_BUILD_TIMEOUT (seconds per suite run)."""
import os, re, shutil, subprocess, sys, tempfile, glob

ROOT = os.path.abspath(os.environ.get("CK_ROOT", "."))
O3 = os.path.join(ROOT, "scripts/ci/mutation/o3")
RESULTS = os.path.abspath(os.environ.get("CK_RESULTS", "results"))
TIMEOUT = int(os.environ.get("CK_BUILD_TIMEOUT", "900"))


def ids():
    return sorted(d for d in os.listdir(os.path.join(O3, "mutants")) if os.path.isfile(os.path.join(O3, "mutants", d, "ck_testjvm.c")))


def suite(source, name):
    """Run the unmodified suite on a private folder holding `source` as ck_testjvm.c plus the frozen header."""
    os.makedirs(RESULTS, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(source, os.path.join(d, "ck_testjvm.c"))
        shutil.copy(os.path.join(O3, "ck_grants.h"), d)
        try:
            p = subprocess.run([sys.executable, "-B", os.path.join(O3, "test_o3_blind.py")], env=dict(os.environ, O3_SRC=d),
                               cwd=d, capture_output=True, text=True, errors="replace", timeout=TIMEOUT)
            out, rc = p.stdout + p.stderr, p.returncode
        except subprocess.TimeoutExpired:
            out, rc = "TIMEOUT\n", -1
    with open(os.path.join(RESULTS, name + ".out"), "w") as f:
        f.write(out + "\nEXIT %d\n" % rc)
    return verdict(out)


def verdict(out):
    total = re.search(r"^TOTAL passed (\d+) / (\d+)", out, re.M)
    fails = re.findall(r"^FAIL (\S+) :: (.*)$", out, re.M)
    notrun = re.findall(r"^NOTRUN (\S+)", out, re.M)
    if not total:
        kind = "NO-RESULT"
    elif not fails:
        kind = "SURVIVED"
    elif all("CannotRun" in m or "error:" in m for _, m in fails):
        kind = "KILLED-ONLY-CANNOTRUN-OR-COMPILE"
    else:
        kind = "KILLED"
    return kind, total.group(0) if total else "no TOTAL", [n for n, _ in fails], notrun


def show(name, v):
    print("%s %s | %s | FAIL %s | NOTRUN %s" % (name, v[0], v[1], " ".join(v[2]) or "-", " ".join(v[3]) or "-"), flush=True)


def baseline():
    bad = 0
    for n in (1, 2):
        v = suite(os.path.join(O3, "ck_testjvm.c"), "ORIGINAL-%d" % n)
        show("ORIGINAL-%d" % n, v)
        bad += v[0] != "SURVIVED" or not set(v[3]) <= {"J11-1"}   # green = TOTAL, no FAIL, nothing NOTRUN except possibly J11-1
    return 1 if bad else 0


def shard(i, n):
    for m in ids()[i::n]:
        show(m, suite(os.path.join(O3, "mutants", m, "ck_testjvm.c"), m))
    return 0


def summarize(folder):
    rows = {}
    for p in glob.glob(os.path.join(folder, "**/*.out"), recursive=True):
        rows[os.path.basename(p)[:-4]] = verdict(open(p, errors="replace").read())
    base = rows.get("ORIGINAL-1")
    for name in sorted(rows):
        v = rows[name]
        if v[0] == "SURVIVED" and (base is None or set(v[3]) != set(base[3])):
            rows[name] = ("SURVIVED-BUT-NOTRUN-DIFFERS",) + v[1:]
        show(name, rows[name])
    missing = [m for m in ids() if m not in rows]
    for kind in ("KILLED", "SURVIVED", "KILLED-ONLY-CANNOTRUN-OR-COMPILE", "SURVIVED-BUT-NOTRUN-DIFFERS", "NO-RESULT"):
        names = [k for k in sorted(rows) if not k.startswith("ORIGINAL") and rows[k][0] == kind]
        print(kind, len(names), " ".join(names))
    print("MISSING", len(missing), " ".join(missing))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["list"]: print("\n".join(ids()))
    elif len(a) == 2 and a[0] == "plan":
        for i in range(int(a[1])): print(i, " ".join(ids()[i::int(a[1])]))
    elif a == ["baseline"]: sys.exit(baseline())
    elif len(a) == 3 and a[0] == "shard": sys.exit(shard(int(a[1]), int(a[2])))
    elif len(a) == 2 and a[0] == "summarize": sys.exit(summarize(a[1]))
    else: sys.exit(__doc__)

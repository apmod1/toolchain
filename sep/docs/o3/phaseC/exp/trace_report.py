#!/usr/bin/env python3
"""Reads the per-process strace files of the traced java processes and prints what the O3 steps ask for. Read only."""
import glob, re, sys, collections
B = "/media/temp_storage/strongbox-build"
T = B + "/tmp/worker"
CWD = B + "/ck-run/o3-full/app"
OLD = (".cache/JNA", ".robolectric-download-lock", "/tmp/ffi", "/tmp/hsperfdata_", "/.m2/")
CHANGE = ("creat", "mkdir", "mkdirat", "mknod", "mknodat", "rename", "renameat", "renameat2", "link", "linkat", "symlink", "symlinkat", "unlink", "unlinkat", "rmdir", "truncate")
line_re = re.compile(r"^(\w+)\((.*)\)\s+= (-?\d+|\?)(.*)$")
sec = collections.defaultdict(collections.Counter)
files = glob.glob(sys.argv[1] + "/t.*")
for f in files:
    for line in open(f, errors="replace"):
        m = line_re.match(line.rstrip("\n"))
        if not m: continue
        call, args, ret, rest = m.groups()
        paths = re.findall(r'"((?:[^"\\]|\\.)*)"', args)
        dirs = re.findall(r"(?:AT_FDCWD|\b\d+)<([^>]*)>", args)
        full = [p if p.startswith("/") or not p else (dirs[min(i, len(dirs) - 1)] + "/" + p if dirs else "(relative) " + p) for i, p in enumerate(paths)]
        where = " -> ".join(full) or args[:120]
        err = rest.split()[0] if ret == "-1" and rest.split() else ""
        for o in OLD:
            if any(o in p for p in full): sec["E12(2) attempts at old places"][call + " " + where + " " + err] += 1
        if call == "execve": sec["E8 programs started"][where.split(" -> ")[0] + " " + (err or "ok")] += 1
        if call == "connect": sec["E6 connects"][args[args.find("{"):][:120] + " " + (err or "ok")] += 1
        if err == "EXDEV": sec["E7 cross-directory rename or link"][call + " " + where] += 1
        if err in ("EACCES", "EPERM"):
            p = full[0] if full else ""
            group = "cwd" if p == CWD or p.startswith(CWD + "/") else "/proc" if p.startswith("/proc") else "hsperfdata" if "hsperfdata" in p else "other"
            sec["E3 denied (%s)" % group][call + " " + where + " " + err] += 1
        if full and full[0].startswith("/proc"): sec["Q12 /proc results"][re.sub(r"/proc/\d+", "/proc/N", full[0]) + " " + (err or "ok")] += 1
        wrote = ret not in ("-1", "?") and (call in CHANGE or (call.startswith("open") and re.search(r"O_WRONLY|O_RDWR|O_CREAT|O_TRUNC", args)))
        if wrote and not all(p == T or p.startswith(T + "/") for p in full):
            group = "devices" if all(p.startswith("/dev/") for p in full) else "other"
            sec["E12(1) successful writes outside <T> (%s)" % group][call + " " + where] += 1
print("trace files:", len(files))
if not files: sys.exit("NO TRACE FILES: nothing was measured, this is not a pass")
for name in sorted(sec):
    print("\n== %s (%d distinct)" % (name, len(sec[name])))
    for k, n in sorted(sec[name].items())[:200]: print("%5d  %s" % (n, k))
    if len(sec[name]) > 200: print("  ... %d more" % (len(sec[name]) - 200))

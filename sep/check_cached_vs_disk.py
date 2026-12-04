#!/usr/bin/env python3
"""For each file: hash of the page-cache read vs hash after dropping its cache and reading the disk. A difference means the disk copy is wrong
while the cached copy is (probably) right. usage: check_cached_vs_disk.py [--fix] PATH...   (--fix rewrites such a file from the cached bytes, with fsync, and re-verifies)"""
import os, sys, hashlib
fix = "--fix" in sys.argv; paths = [a for a in sys.argv[1:] if a != "--fix"]
files = []
for p in paths:
    if os.path.isdir(p):
        for a, ds, fs in os.walk(p):
            if "/.git/" in a + "/" or "gradle-home" in a: continue
            files += [os.path.join(a, f) for f in fs]
    else: files.append(p)
bad = 0; n = 0
for f in files:
    try:
        if os.path.islink(f) or os.path.getsize(f) > 20_000_000: continue
        cached = open(f, "rb").read(); n += 1
        fd = os.open(f, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)
        disk = open(f, "rb").read()
    except OSError: continue
    if cached != disk:
        bad += 1; print("DIFFERS (disk copy wrong):", f)
        if fix:
            tmp = f + ".fixtmp"; fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644); os.write(fd, cached); os.fsync(fd); os.close(fd)
            os.replace(tmp, f); fd = os.open(f, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)
            print("   rewritten; now reads back %s" % ("OK" if open(f, "rb").read() == cached else "STILL WRONG"))
print("files checked: %d, disk copy differs from cached copy: %d" % (n, bad))
sys.exit(1 if bad else 0)

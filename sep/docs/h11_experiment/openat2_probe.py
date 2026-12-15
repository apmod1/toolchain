#!/usr/bin/env python3
"""O3 probe (2026-12-15): what does openat2 do with symlinks and missing paths when the flags are O_PATH|O_CLOEXEC
with RESOLVE_NO_SYMLINKS, with and without O_NOFOLLOW? Measured on kernel 7.0.0-48 (x86_64); it decides J4 of docs/O3_SPEC.md.
Run: python3 -I openat2_probe.py   (uses a temporary folder; writes nothing else)

Result of the run on 2026-12-15 (see BOX_PROBE_RESULTS_2026-12-15.txt):
  O_PATH|O_CLOEXEC:               missing ENOENT; regular OK; dangling final ELOOP; valid link final ELOOP; link in middle ELOOP; missing under dir ENOENT
  O_PATH|O_CLOEXEC|O_NOFOLLOW:    missing ENOENT; regular OK; dangling final OK (!); valid link final OK (!); link in middle ELOOP; missing under dir ENOENT
So the launcher must NOT pass O_NOFOLLOW: it would open a last-component symlink successfully as the link itself.
"""
import ctypes, os, tempfile, errno

libc = ctypes.CDLL(None, use_errno=True)
SYS_openat2 = 437  # x86_64


class OpenHow(ctypes.Structure):
    _fields_ = [("flags", ctypes.c_uint64), ("mode", ctypes.c_uint64), ("resolve", ctypes.c_uint64)]


RESOLVE_NO_SYMLINKS = 0x04
O_PATH = 0o10000000
O_CLOEXEC = 0o2000000
O_NOFOLLOW = 0o400000


def try_open(path, flags, resolve=RESOLVE_NO_SYMLINKS):
    how = OpenHow(flags, 0, resolve)
    fd = libc.syscall(SYS_openat2, -100, path.encode(), ctypes.byref(how), ctypes.sizeof(how))
    e = ctypes.get_errno()
    if fd >= 0:
        os.close(fd)
        return "OK"
    return errno.errorcode.get(e, e)


d = tempfile.mkdtemp()
open(d + "/real", "w").write("x")
os.mkdir(d + "/dir")
open(d + "/dir/f", "w").write("x")
os.symlink(d + "/nonexistent", d + "/dangling")
os.symlink(d + "/real", d + "/okLink")
os.symlink(d + "/dir", d + "/dirLink")
cases = {"missing": d + "/missing", "regular": d + "/real", "dangling final": d + "/dangling", "valid link final": d + "/okLink",
         "link in middle": d + "/dirLink/f", "missing under dir": d + "/dir/none"}
for flags_name, flags in (("O_PATH|O_CLOEXEC", O_PATH | O_CLOEXEC), ("O_PATH|O_CLOEXEC|O_NOFOLLOW", O_PATH | O_CLOEXEC | O_NOFOLLOW)):
    print(flags_name)
    for k, p in cases.items():
        print("   %-20s %s" % (k, try_open(p, flags)))

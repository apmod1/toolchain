#!/usr/bin/env python3
"""Moving files from places the build user (ckrunner) can write to places the owner reads, without following anything it planted
(review items H1, H2, H5). stdlib only. Paths are walked by file descriptor with O_NOFOLLOW at every step below `root`.
usage: handoff.py results <root> <rel dir> <dst> <newer-than epoch seconds>"""
import os, pwd, re, shutil, stat, sys

NAME = re.compile(r"TEST-[A-Za-z0-9_.$-]{1,200}\.xml")
FAILURES_NAME = "ck-failures.json"                         # H12: written by the structured-failures init script next to the XML files
MAX_FILES, MAX_FILE, MAX_TOTAL, MAX_LOG = 500, 5 * 1024 * 1024, 50 * 1024 * 1024, 50 * 1024 * 1024
MAX_FAILURES = 8 * 1024 * 1024


def _dir_beneath(root, rel):
    """File descriptor of root/rel, or None. root itself must be a folder the build user cannot replace."""
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    for part in [p for p in rel.split("/") if p]:
        try:
            if part in (".", ".."): raise OSError("refused path part")
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        except OSError:
            os.close(fd); return None
        os.close(fd); fd = nxt
    return fd


def _read_regular(dirfd, name, cap, newer_than=0, with_mtime=False):
    """Bytes of a plain file no larger than cap and not older than newer_than, else None (with_mtime: (bytes, st_mtime_ns) or None).
    A FIFO cannot block (O_NONBLOCK)."""
    try: fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dirfd)
    except OSError: return None
    st = os.fstat(fd)                                      # before fdopen: it raises on a folder
    if not stat.S_ISREG(st.st_mode) or st.st_size > cap or st.st_mtime < int(newer_than):
        os.close(fd); return None
    with os.fdopen(fd, "rb") as fh: data = fh.read(cap + 1)
    if len(data) > cap: return None
    return (data, st.st_mtime_ns) if with_mtime else data


def _write_new(path, data, dir_fd=None):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o640, dir_fd=dir_fd)
    with os.fdopen(fd, "wb") as fh: fh.write(data)


def copy_results(root, rel, dst, newer_than=0, max_files=MAX_FILES, max_file=MAX_FILE, max_total=MAX_TOTAL, json_newer_than=None, max_failures=MAX_FAILURES):
    """Copies root/rel/TEST-*.xml into a freshly created dst. Returns (number copied, names rejected).
    Also copies ck-failures.json when it is there: a plain file (no link, FIFO or folder), not larger than max_failures, not older than
    json_newer_than (default: newer_than, the rule of the XML files), counted in the total size but not in the file count, and with its
    modification time kept, so that the reader can check freshness again. A missing file is no error and not listed; a present file that is
    refused is listed in the rejected names."""
    if os.path.islink(dst) or os.path.isfile(dst): os.remove(dst)
    elif os.path.isdir(dst): shutil.rmtree(dst)
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    os.mkdir(dst, 0o750)                                   # fails if something reappears: never write into a planted folder
    out = os.open(dst, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    src = _dir_beneath(root, rel)
    copied, total, bad = 0, 0, []
    try:
        if src is None: return 0, []
        for name in sorted(os.listdir(src)):
            if not NAME.fullmatch(name): continue
            data = _read_regular(src, name, max_file, newer_than) if copied < max_files else None
            if data is None or total + len(data) > max_total: bad.append(name); continue
            _write_new(name, data, dir_fd=out); copied += 1; total += len(data)
        try:
            present = FAILURES_NAME in os.listdir(src)
        except OSError:
            present = False
        if present:
            got = _read_regular(src, FAILURES_NAME, max_failures, newer_than if json_newer_than is None else json_newer_than, with_mtime=True)
            if got is None or total + len(got[0]) > max_total: bad.append(FAILURES_NAME)
            else:
                _write_new(FAILURES_NAME, got[0], dir_fd=out); total += len(got[0])
                try: os.utime(FAILURES_NAME, ns=(got[1], got[1]), dir_fd=out)
                except OSError: os.remove(FAILURES_NAME, dir_fd=out); bad.append(FAILURES_NAME); total -= len(got[0])   # no usable time: better no file
    finally:
        os.close(out)
        if src is not None: os.close(src)
    return copied, bad


def copy_file(root, rel, dst, cap=MAX_LOG):
    """Copies one plain file root/rel to dst (replacing dst). False when it is missing, a link, not a plain file or too big."""
    head, name = os.path.split(rel)
    src = _dir_beneath(root, head)
    if src is None: return False
    try: data = _read_regular(src, name, cap)
    finally: os.close(src)
    if data is None: return False
    if os.path.lexists(dst): os.remove(dst)
    _write_new(dst, data)
    return True


def runner_pids(user="ckrunner", proc="/proc"):
    """PIDs of every process with that user as real, effective, saved or filesystem uid."""
    try: uid = str(pwd.getpwnam(user).pw_uid)
    except KeyError: return []
    found = []
    for name in os.listdir(proc) if os.path.isdir(proc) else []:
        if not name.isdigit(): continue
        try:
            with open(os.path.join(proc, name, "status"), errors="replace") as fh:
                ids = [ln.split()[1:] for ln in fh if ln.startswith("Uid:")]
        except OSError:
            continue                                       # it exited while we looked
        if ids and uid in ids[0]: found.append(int(name))
    return sorted(found)


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] != "results": sys.exit(__doc__)
    n, rejected = copy_results(sys.argv[2], sys.argv[3], sys.argv[4], newer_than=float(sys.argv[5]))
    if rejected: print("handoff: rejected %d result file(s) (not a plain, fresh, small file)" % len(rejected))

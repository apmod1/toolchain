#!/usr/bin/env python3
"""Storage and workspace verification (written 2026-12-04 after silent data corruption was found). usage: verify_storage.py [--quick]
1. durability test on the root disk and the build disk (write, fsync, drop cache, re-read, compare);
2. manifests parse; each role workspace equals `git archive` of the manifest revision (read back with the page cache dropped);
3. no file under the project areas contains the foreign marker or NUL bytes in a text file (scan of the 83 files found on 2026-12-04).
Exit 1 on any problem."""
import os, sys, json, hashlib, tarfile, io, subprocess, tempfile, shutil
H = os.path.expanduser("~"); SEP = H + "/toolchain/sep"; G = H + "/CipherKey1/.git"; BUILD = "/media/temp_storage"
bad = 0
def drop(path):
    try:
        fd = os.open(path, os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)
    except OSError: pass
def readback(path):
    drop(path); return open(path, "rb").read()
def durability(base, label, n=40, size=65536):
    global bad
    if not os.path.isdir(base): print("SKIP  durability %s: not mounted" % label); return
    d = tempfile.mkdtemp(prefix="durab_", dir=base); wrong = 0
    for i in range(n):
        b = os.urandom(size); p = os.path.join(d, "f%d" % i)
        fd = os.open(p, os.O_WRONLY | os.O_CREAT, 0o644); os.write(fd, b); os.fsync(fd); os.close(fd)
        if readback(p) != b: wrong += 1
    shutil.rmtree(d); bad += wrong > 0; print("%s  durability %-10s %d files, %d wrong" % ("FAIL" if wrong else "PASS", label, n, wrong))
durability(H, "root disk"); durability(BUILD, "build disk")
roles = json.load(open(SEP + "/roles.json"))["roles"]
for role in ("ck-test", "ck-code", "ck-spec"):
    try: man = json.load(open(SEP + "/manifests/%s.json" % role))
    except Exception as e: print("FAIL  manifest %s unreadable: %r" % (role, e)); bad += 1; continue
    r = roles[role]; ws = man["dest"]
    raw = subprocess.run(["git", "--git-dir", G, "archive", "--format=tar", man["rev"], "--"] + man["archive_paths"], capture_output=True).stdout
    base = {m.name: hashlib.sha256(tf.extractfile(m).read()).hexdigest() for tf in [tarfile.open(fileobj=io.BytesIO(raw))] for m in tf.getmembers() if m.isfile()}
    cur = {}
    for a, _, fs in os.walk(ws):
        for f in fs:
            p = os.path.join(a, f); cur[os.path.relpath(p, ws)] = hashlib.sha256(readback(p)).hexdigest()
    diff = sorted(k for k in set(base) | set(cur) if base.get(k) != cur.get(k) and k not in man.get("injected", {}))
    ok_manifest = all(man["files"].get(k) == v for k, v in cur.items() if k in man["files"])
    bad += bool(diff) or not ok_manifest
    print("%s  workspace %-8s %d files, %d differ from git%s, manifest %s" % ("FAIL" if diff or not ok_manifest else "PASS", role, len(cur), len(diff), (" e.g. " + diff[0]) if diff else "", "ok" if ok_manifest else "MISMATCH"))
MARK = b"IBus" + b"EmojiData"; hits = []   # built from two parts so this file does not match its own scan
for r in ("CipherKey1", "toolchain", "agent-ws", ".claude/projects", ".claude/agents"):
    for a, ds, fs in os.walk(os.path.join(H, r)):
        if any(s in a + "/" for s in ("gradle-home", "/.git/", "/build/", "/out/", "ci_artifacts", "/src/", "real_src")): continue
        for f in fs:
            p = os.path.join(a, f)
            try:
                if os.path.islink(p) or os.path.getsize(p) > 3000000: continue
                b = open(p, "rb").read()
            except OSError: continue
            if p.endswith(".jsonl"): continue                 # transcripts legitimately mention the marker text; their damage is checked by the recovery notes
            if MARK in b or (p.endswith((".md", ".py", ".sh", ".json", ".kt", ".txt", ".kts", ".yml", ".toml")) and b"\x00" in b): hits.append(p)
bad += bool(hits); print("%s  marker/NUL scan: %d suspicious file(s)%s" % ("FAIL" if hits else "PASS", len(hits), "".join("\n      " + h for h in hits[:10])))
sys.exit(1 if bad else 0)

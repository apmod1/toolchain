#!/usr/bin/env python3
"""Role workspaces for the CipherKey agents: build one from a git revision, and collect an agent's changes. stdlib only.

  sb_ws.py build   <role> [--rev REV] [--dest DIR] [--force] [--inject SRC=REL ...]
  sb_ws.py status  <role>
  sb_ws.py collect <role> [--check-against WORKTREE]

build:   `git archive` of the role's pathspecs (roles.json "archive_paths") into DEST. No .git, no symlinks (the build
         fails if the archive holds a symlink or hard link). A manifest (revision, every file's sha256) is written OUTSIDE
         the workspace, in ~/toolchain/sep/manifests/. DEST must be empty (or --force, which empties it) and must lie
         under ~/agent-ws/ (SEP_WS_ANY_DEST=1 lifts this, for the offline test only).
collect: compares the workspace with a baseline rebuilt from git (not from the workspace), and sorts every difference:
         ACCEPT only an added or modified text file inside the role's write roots and outside its deny and deny_write
         lists; REJECT everything else (outside the write roots, denied path, symlink, binary, over 1 MiB); a DELETION is
         listed and never put in the patch. It writes patch.diff (accepted files only), report.txt and accepted.json to
         ~/toolchain/sep/collected/<role>-<UTC time>/. It never applies anything; with --check-against it runs
         `git apply --check` in the given worktree (never the main checkout or the -tests checkout). Exit 1 if anything
         was rejected.
CipherKey only: GIT_DIR and the protected checkouts below are fixed for this project."""
import sys, os, json, hashlib, subprocess, tarfile, io, tempfile, shutil, datetime, difflib, argparse, stat
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/runner")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python3 -I (the production invocation) does not put the script folder on the path
import redact
import spec_gate

SEP = os.path.dirname(os.path.abspath(__file__))
ROLES = os.environ.get("SEP_ROLES", SEP + "/roles.json")
GIT_DIR = os.environ.get("SEP_GIT_DIR", "/home/vboxuser/CipherKey1/.git")
MANIFESTS = os.environ.get("SEP_MANIFESTS", SEP + "/manifests")
COLLECTED = os.environ.get("SEP_COLLECTED", SEP + "/collected")
AGENT_WS = os.path.realpath(os.path.expanduser("~/agent-ws"))
PROTECTED = [os.path.realpath(p) for p in ("/home/vboxuser/CipherKey1", "/home/vboxuser/CipherKey1-tests")]
MAX_BYTES = 1024 * 1024
LEAK_GATED_INJECT = ("ck-test",)    # roles whose --inject files must pass the leak check (the test side must never see private names)
LEAK_GATED_COLLECT = ("ck-spec",)   # roles whose collected files must pass it too (the spec file is what gets injected into ck-test)


def die(msg, code=2):
    sys.stderr.write("sb_ws: %s\n" % msg)
    sys.exit(code)


def git(*args, inp=None):
    p = subprocess.run(["git", "--git-dir", GIT_DIR] + list(args), input=inp, capture_output=True)
    if p.returncode != 0:
        die("git %s failed: %s" % (" ".join(args[:2]), p.stderr.decode("utf-8", "replace").strip()[:300]))
    return p.stdout


def load_role(role):
    try:
        cfg = json.load(open(ROLES))
        r = cfg["roles"][role]
    except Exception as e:
        die("cannot read role %s from roles.json: %r" % (role, e))
    for k in ("workspace", "archive_paths"):
        if k not in r:
            die("role %s has no %s in roles.json" % (role, k))
    return r


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_regular(path):
    """Bytes of a plain file, else None (link, FIFO, socket, device). Never blocks and never follows a link at the last step."""
    try: fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        if stat.S_ISREG(os.lstat(path).st_mode): raise       # a plain file that cannot be opened stays an error
        return None
    if not stat.S_ISREG(os.fstat(fd).st_mode):             # before fdopen: it raises on a folder
        os.close(fd); return None
    with os.fdopen(fd, "rb") as fh: return fh.read()


def walk(root):
    """{relpath: sha256, '<SYMLINK>' or '<SPECIAL>'}; never follows links, never blocks on a FIFO."""
    out = {}
    for d, dirs, files in os.walk(root, followlinks=False):
        for name in list(dirs):
            p = os.path.join(d, name)
            if os.path.islink(p):
                out[os.path.relpath(p, root)] = "<SYMLINK>"
                dirs.remove(name)
        for name in files:
            p = os.path.join(d, name)
            rel = os.path.relpath(p, root)
            if os.path.islink(p): out[rel] = "<SYMLINK>"
            else:
                data = read_regular(p)
                out[rel] = "<SPECIAL>" if data is None else sha(data)
    return out


def archive_into(rev, pathspecs, dest):
    existing = [p for p in pathspecs if git("ls-tree", rev, "--", p).strip()]
    if not existing:
        die("none of the archive paths exist at %s" % rev)
    raw = git("archive", "--format=tar", rev, "--", *existing)
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
        for m in tf.getmembers():
            if m.issym() or m.islnk():
                die("the archive holds a link (%s): refused" % m.name)
            if m.name.startswith("/") or ".." in m.name.split("/"):
                die("unsafe member name %s" % m.name)
            if not (m.isfile() or m.isdir()):
                die("unsupported member type %s" % m.name)
        tf.extractall(dest)
    return existing


def gate(items, rev, spec_rel):
    """items: [(name, rel, text)]. Returns ({name: [reasons]}, {name: spec_gate.Result}). The leak check runs on every item; the spec file (rel ==
    spec_rel) also goes through spec_gate. Raises if the lists or the context cannot be built or leakcheck cannot run: callers must
    treat that as a refusal, never as 'nothing found'."""
    work = tempfile.mkdtemp(prefix="sbws_leak_")   # mode 700
    try:
        lists = redact.build_lists(rev, GIT_DIR, work)
        bad, results, ctx = {}, {}, None
        for name, rel, text in items:
            why = []
            if redact.leak_hit(text, work): why.append("leak check hit")
            if rel == spec_rel:
                if ctx is None: ctx = spec_gate.build_context(rev, GIT_DIR, work, lists=lists)
                results[name] = spec_gate.validate(text, ctx); why += ["spec gate: " + x for x in results[name].problems]
            if why: bad[name] = why
        return bad, results
    finally:
        shutil.rmtree(work, ignore_errors=True)


def why_not(e):
    """A refusal reason for an exception. The text of a GateError is safe to show (it names the policy file, never a forbidden token)."""
    return type(e).__name__ + (": " + str(e) if isinstance(e, spec_gate.GateError) else "")


def build(a):
    r = load_role(a.role)
    dest = os.path.realpath(a.dest or r["workspace"])
    if any(dest == p or dest.startswith(p + os.sep) for p in PROTECTED):
        die("dest lies inside a protected checkout: %s" % dest)
    if not (os.environ.get("SEP_WS_ANY_DEST") == "1" or dest.startswith(AGENT_WS + os.sep)):
        die("dest must lie under %s: %s" % (AGENT_WS, dest))
    rev = git("rev-parse", "--verify", a.rev + "^{commit}").decode().strip()   # resolved once: archive, leak lists and manifest all use this SHA
    if a.role == "ck-spec":   # every cited document (security spec, README, reviews) must reach the spec agent, even after a rename: archive_into silently skips a pathspec that does not exist
        try:
            docs = spec_gate.resolve_documents(git("ls-tree", "-r", "--name-only", rev).decode("utf-8", "replace").split("\n"), spec_gate.load_policy())
        except spec_gate.GateError as e:
            die("refused: %s" % e)
        for kind, doc in docs.items():
            if not any(doc == q or doc.startswith(q.rstrip("/") + "/") for q in r["archive_paths"]):
                die("refused: the %s document at %s is not in the archive_paths of role ck-spec, so the spec agent would not get it; update roles.json (root-owned) and sep/spec_policy.json together" % (kind, doc))
    items = []   # (src, rel, bytes): every source is read once; those bytes are checked, written and hashed
    for item in a.inject or []:
        src, _, rel = item.partition("=")
        if not rel or rel.startswith("/") or ".." in rel.split("/"):
            die("bad --inject %r (use SRC=RELATIVE_PATH)" % item)
        if os.path.islink(src) or not os.path.isfile(src):
            die("inject source must be a regular file: %s" % src)
        items.append((src, rel, open(src, "rb").read()))
    if items and a.role in LEAK_GATED_INJECT:   # before anything on disk changes; all items or none
        texts = []
        for src, rel, data in items:
            try: texts.append((src, rel, data.decode("utf-8")))
            except UnicodeDecodeError: die("refused: %s is not valid UTF-8 (a file injected into %s must be text)" % (src, a.role))
        try:
            spec_rel = spec_gate.load_policy()["spec_rel"]
            for src, rel, data in items:   # the owner reads the spec file before anything further happens; the hash they read must be quoted
                if rel == spec_rel and a.spec_approved != sha(data):
                    die("refused: %s is the spec file: the owner must read it first; re-run with --spec-approved <sha256 of the file the owner reviewed>" % src)
            bad, _ = gate(texts, rev, spec_rel)
        except SystemExit:
            raise
        except Exception as e:
            die("refused: the leak check or spec gate could not run for %s (%s); nothing was changed" % (rev[:12], why_not(e)))
        if bad:
            die("refused: injected file(s) failed the gate; nothing was changed: %s" % " / ".join("%s: %s" % (n, "; ".join(w)) for n, w in bad.items()))
    for root in rel_roots(r, "new_file_roots"):   # H7: the agent folder must be empty at build time, or reading and writing it would
        held = git("ls-tree", "-r", "--name-only", rev, "--", root).decode().split("\n")   # depend on what already exists there
        if any(held):
            die("refused: the revision already tracks files in the agent folder %s (%s); move them out of it first" % (root, held[0]))
    mpath0 = os.path.join(MANIFESTS, a.role + ".json")
    if a.force and os.path.exists(mpath0):   # --force must not silently drop a file injected earlier (the sheet, the approved spec)
        prev = json.load(open(mpath0))
        if os.path.realpath(prev.get("dest", "")) == dest:
            prior, given, drop = set(prev.get("injected", {})), {rel for _, rel, _ in items}, set(a.drop_injected or [])
            if drop - prior:
                die("refused: --drop-injected names file(s) that were never injected into this workspace: %s" % ", ".join(sorted(drop - prior)))
            lost = sorted(prior - given - drop)
            if lost:
                die("refused: --force would silently drop the injected file(s) %s; pass them again with --inject (`sb_ws.py injected-args %s` prints the arguments that carry them forward) or name them with --drop-injected"
                    % (", ".join(lost), a.role))
    if os.path.isdir(dest) and os.listdir(dest):
        if not a.force:
            die("dest is not empty (use --force to empty it): %s" % dest)
        # --force must not destroy uncollected agent work: refuse if anything is in the workspace that the manifest does not know
        known = set()
        try:
            prev = json.load(open(os.path.join(MANIFESTS, a.role + ".json")))
            known = set(prev.get("files", {})) | set(prev.get("injected", {}))
        except (OSError, ValueError):
            pass
        unknown = sorted(k for k in walk(dest) if k not in known)
        if unknown and not a.discard_uncollected:
            die("refused: %d file(s) in %s are not in the manifest (uncollected work?): %s; collect them first or pass --discard-uncollected"
                % (len(unknown), dest, ", ".join(unknown[:5])))
        for n in os.listdir(dest):
            p = os.path.join(dest, n)
            shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    os.makedirs(dest, exist_ok=True)
    used = archive_into(rev, r["archive_paths"], dest)
    injected = {}
    for src, rel, data in items:
        os.makedirs(os.path.dirname(os.path.join(dest, rel)), exist_ok=True)
        open(os.path.join(dest, rel), "wb").write(data); injected[rel] = sha(data)
    files = walk(dest)
    if "<SYMLINK>" in files.values():
        die("workspace holds a symlink after the build: refused")
    modifying = set()
    for rel in a.modify or []:
        if not rel.startswith("app/src/test/") or ".." in rel.split("/") or rel.startswith("/"):
            die("--modify must be a relative path under app/src/test/: %s" % rel)
        if not os.path.isfile(os.path.join(dest, rel)):
            die("--modify file is not in the workspace: %s" % rel)
        modifying.add(rel)
    os.makedirs(MANIFESTS, mode=0o700, exist_ok=True)
    mpath = os.path.join(MANIFESTS, a.role + ".json")
    json.dump({"role": a.role, "rev": rev, "rev_committed_at": git("log", "-1", "--format=%cI", rev).decode().strip(), "dest": dest,   # the commit time, not the clock: same revision -> same manifest
               "archive_paths": used, "files": files, "injected": injected, "modifying": sorted(modifying)}, open(mpath, "w"), indent=1)
    if injected:
        inj_dir = mpath[:-5] + ".injected"; shutil.rmtree(inj_dir, ignore_errors=True)
        for rel in injected:
            os.makedirs(os.path.dirname(os.path.join(inj_dir, rel)), exist_ok=True); shutil.copyfile(os.path.join(dest, rel), os.path.join(inj_dir, rel))
    print("built %s: %d files at %s from %s; manifest %s" % (a.role, len(files), dest, rev[:12], mpath))


def load_manifest(role):
    try:
        return json.load(open(os.path.join(MANIFESTS, role + ".json")))
    except Exception as e:
        die("no manifest for %s: %r" % (role, e))


def baseline(man, tmp):
    archive_into(man["rev"], man["archive_paths"], tmp)
    inj_dir = os.path.join(MANIFESTS, man["role"] + ".injected")
    for rel in man.get("injected", {}):
        os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True); shutil.copyfile(os.path.join(inj_dir, rel), os.path.join(tmp, rel))
    return walk(tmp)


def rel_roots(r, key):
    ws = os.path.realpath(r["workspace"])
    out = []
    for p in r.get(key, []):
        rp = os.path.realpath(p)
        if rp == ws or rp.startswith(ws + os.sep):
            out.append(os.path.relpath(rp, ws))
    return out


def within(rel, roots):
    return any(rel == x or rel.startswith(x + os.sep) for x in roots)


CHECKED = {}   # (workspace, rel) -> the bytes that passed classify's checks. The patch and the overlay use THESE bytes, never a second read of the workspace.


def checked_bytes(ws, rel):
    try: return CHECKED[(ws, rel)]
    except KeyError: raise RuntimeError("no checked bytes for %s (classify did not accept it)" % rel)


def classify(role):
    r = load_role(role); man = load_manifest(role); ws = man["dest"]
    wr, dn, dw = rel_roots(r, "write_roots"), rel_roots(r, "deny"), rel_roots(r, "deny_write")
    hidden, listed = rel_roots(r, "hidden_reads"), set(man.get("modifying", []))
    new_roots = rel_roots(r, "new_file_roots")
    for k in [k for k in CHECKED if k[0] == ws]: del CHECKED[k]
    tmp = tempfile.mkdtemp(prefix="sbws_base_")
    try:
        base = baseline(man, tmp); cur = walk(ws)
        added = sorted(set(cur) - set(base)); deleted = sorted(set(base) - set(cur))
        modified = sorted(k for k in set(cur) & set(base) if cur[k] != base[k])
        accepted, rejected = [], []
        for rel in added + modified:
            kind = "added" if rel in added else "modified"; why = None
            # H7: under a hidden root the answer depends only on the path and the owner's list, never on whether the file exists.
            if within(rel, hidden) and not (within(rel, new_roots) or rel in listed):
                kind, why = "refused", "not available to this role"
            elif cur[rel] == "<SYMLINK>": why = "symlink"
            elif not within(rel, wr): why = "outside the role's write roots"
            elif within(rel, dn) or within(rel, dw): why = "path is denied for this role"
            else:   # after every check on the path, so a refusal by path reads the same whatever is there
                data = None if cur[rel] == "<SPECIAL>" else read_regular(os.path.join(ws, rel))
                if data is None: why = "not a regular file"
                elif len(data) > MAX_BYTES: why = "larger than 1 MiB"
                elif b"\0" in data: why = "binary (NUL byte)"
                else:
                    try: data.decode("utf-8")
                    except UnicodeDecodeError: why = "not valid UTF-8"
                    if why is None: CHECKED[(ws, rel)] = data
            (rejected if why else accepted).append((kind, rel, why))
        return man, ws, tmp, base, accepted, rejected, deleted
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True); raise


def make_patch(ws, tmp, base, accepted):
    out = []
    for kind, rel, _ in accepted:
        new = checked_bytes(ws, rel).decode("utf-8").splitlines(keepends=True)
        old = open(os.path.join(tmp, rel), encoding="utf-8", errors="replace").read().splitlines(keepends=True) if kind == "modified" else []
        out.append("diff --git a/%s b/%s\n" % (rel, rel))
        if kind == "added": out.append("new file mode 100644\n")
        body = list(difflib.unified_diff(old, new, "/dev/null" if kind == "added" else "a/" + rel, "b/" + rel))
        out += [l if l.endswith("\n") else l + "\n\\ No newline at end of file\n" for l in body]
    return "".join(out)


def status(a):
    man, ws, tmp, base, acc, rej, dele = classify(a.role)
    shutil.rmtree(tmp, ignore_errors=True)
    print("%s @ %s: accepted %d, rejected %d, deleted %d" % (a.role, man["rev"][:12], len(acc), len(rej), len(dele)))
    for k, rel, why in acc: print("  ACCEPT %-8s %s" % (k, rel))
    for k, rel, why in rej: print("  REJECT %-8s %s (%s)" % (k, rel, why))
    for rel in dele: print("  DELETED %s (never in the patch)" % rel)


def injected_args(a):
    """Prints, one token per line, the --inject (and --spec-approved) arguments that carry the injected files of the role's current workspace into the
    next build: each file from the manifest's own copy, verified against the recorded hash. The spec file keeps the hash it was approved with."""
    man = load_manifest(a.role); inj_dir = os.path.join(MANIFESTS, a.role + ".injected"); skip = set(a.except_ or [])
    try: spec_rel = spec_gate.load_policy()["spec_rel"]
    except spec_gate.GateError as e: die("refused: %s" % e)
    out = []
    for rel, h in sorted(man.get("injected", {}).items()):
        if rel in skip: continue
        cp = os.path.join(inj_dir, rel)
        if not os.path.isfile(cp) or sha(open(cp, "rb").read()) != h: die("refused: the recorded copy of the injected file %s is missing or does not match the manifest" % rel)
        out += ["--inject", "%s=%s" % (cp, rel)]
        if rel == spec_rel: out += ["--spec-approved", h]
    if out: print("\n".join(out))   # nothing to carry forward prints nothing (mapfile would turn a lone newline into an empty argument)


def collect(a):
    man, ws, tmp, base, acc, rej, dele = classify(a.role)
    try:
        results, spec_data = {}, {}
        if a.role in LEAK_GATED_COLLECT and acc:   # fail closed: if the lists or the context cannot be built, every accepted file is rejected
            try:
                spec_rel = spec_gate.load_policy()["spec_rel"]
                raw = {rel: checked_bytes(ws, rel) for _, rel, _ in acc}
                bad, results = gate([(rel, rel, raw[rel].decode("utf-8")) for rel in raw], man["rev"], spec_rel)
                spec_data = {rel: raw[rel] for rel in raw if rel == spec_rel and rel not in bad}
            except Exception as e:
                bad = {rel: ["leak check or spec gate could not run (%s)" % why_not(e)] for _, rel, _ in acc}; results = {}
            rej = rej + [(k, rel, "; ".join(bad[rel])) for k, rel, _ in acc if rel in bad]; acc = [x for x in acc if x[1] not in bad]
        out = os.path.join(COLLECTED, "%s-%s" % (a.role, datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).strftime("%Y%m%dT%H%M%SZ")))
        os.makedirs(out, exist_ok=True)
        patch = make_patch(ws, tmp, base, acc)
        open(os.path.join(out, "patch.diff"), "w").write(patch)
        review = []
        for rel, data in spec_data.items():   # the owner reads this exact file before it is injected anywhere
            h = sha(data); r = results[rel]; open(os.path.join(out, os.path.basename(rel)), "wb").write(data)
            review = ["REVIEW REQUIRED: the owner must read %s (sha256 %s) before it is injected into the test workspace; inject only with --spec-approved %s" % (os.path.join(out, os.path.basename(rel)), h, h),
                      "rules: %d (OBSERVED, i.e. supported only by the code: %d%s)" % (len(r.rules), len(r.observed), ": " + ", ".join(r.observed) if r.observed else "")]
            if r.code_only: review.append("rules grounded only in README / REVIEW / HISTORY (they describe the code or its history, not intent): %s" % ", ".join(r.code_only))
            open(os.path.join(out, "review.txt"), "w").write("\n".join(["REVIEW REQUIRED", "file: %s" % rel, "revision: %s" % man["rev"], "sha256: %s" % h] + review) + "\n")
        json.dump({"role": a.role, "rev": man["rev"], "accepted": [x[:2] for x in acc], "rejected": rej, "deleted": dele}, open(os.path.join(out, "accepted.json"), "w"), indent=1)
        lines = ["role %s, revision %s, workspace %s" % (a.role, man["rev"], ws), "accepted %d, rejected %d, deleted %d" % (len(acc), len(rej), len(dele))]
        lines += ["ACCEPT %s %s" % (k, rel) for k, rel, _ in acc] + ["REJECT %s %s (%s)" % (k, rel, why) for k, rel, why in rej] + ["DELETED %s (not in the patch)" % rel for rel in dele]
        check = ""
        if a.check_against:
            wt = os.path.realpath(a.check_against)
            if any(wt == p or wt.startswith(p + os.sep) for p in PROTECTED): die("refusing to check against a protected checkout: %s" % wt)
            if acc:
                p = subprocess.run(["git", "-C", wt, "apply", "--check", os.path.join(out, "patch.diff")], capture_output=True, text=True)
                check = "git apply --check in %s: %s" % (wt, "OK" if p.returncode == 0 else "FAILED " + p.stderr.strip()[:300])
                lines.append(check)
        lines += review
        open(os.path.join(out, "report.txt"), "w").write("\n".join(lines) + "\n")
        print("\n".join(lines)); print("written to", out)
        sys.exit(1 if rej or (check and "FAILED" in check) else 0)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("role"); b.add_argument("--rev", default="origin/main"); b.add_argument("--dest"); b.add_argument("--force", action="store_true"); b.add_argument("--discard-uncollected", action="store_true", help="with --force: also delete files the manifest does not know"); b.add_argument("--modify", action="append", default=[], help="existing test file (app/src/test/...) the agent may read and modify; repeatable"); b.add_argument("--inject", action="append"); b.add_argument("--drop-injected", action="append", default=[], help="REL of a previously injected file that this --force build deliberately drops"); b.add_argument("--spec-approved", default=None, help="sha256 of the spec file the owner reviewed (required to inject spec/SPEC_FOR_AGENTS.md into ck-test)")
    ia = sub.add_parser("injected-args"); ia.add_argument("role"); ia.add_argument("--except", dest="except_", action="append", default=[])
    s = sub.add_parser("status"); s.add_argument("role")
    c = sub.add_parser("collect"); c.add_argument("role"); c.add_argument("--check-against")
    a = ap.parse_args()
    {"build": build, "status": status, "collect": collect, "injected-args": injected_args}[a.cmd](a)


if __name__ == "__main__":
    main()

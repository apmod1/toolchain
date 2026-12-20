#!/usr/bin/env python3
"""Boxed review of the H12 spec (adapted from the O3 iso.py; bridge.py, bridge_pump.py and proxy.py are unchanged).
usage: iso.py prepare | probe | run --inputs-approved <sha256> [--say TEXT]
  prepare : builds review-work/ from a FIXED list of inputs (see INPUTS) plus BRIEF_REVIEW.md as BRIEF.md and prints the input list and the tree sha256.
  probe   : the wall check (needs no token, calls no model): everything outside /work must print "blocked".
  run     : starts ONE `claude -p` in its own bubblewrap box; refuses unless --inputs-approved equals the tree sha256 of review-work/ AS IT IS NOW
            (quote it only after the owner has read the list printed by `prepare`). The token comes from .oauth-token (mode 600) next to this file.
The agent's stream-json output is written to logs/review-<time>.jsonl; its report is review-work/REVIEW.md (the coordinator reads it afterwards).
Needs: bwrap, git, python3, ~/.local/bin/claude; this folder must lie directly under the home directory."""
import hashlib, os, re, subprocess, sys, time

R = os.path.dirname(os.path.realpath(__file__))
HOME = os.path.dirname(R)
REPO = os.path.join(HOME, "toolchain")                       # main: committed text only (git show HEAD:...)
C4 = os.path.join(HOME, "ck-h10-ci", "c4")                   # the H12 branch checkout
H12_COMMIT = "1d9f19f"                                       # the commit of the H12 branch the spec describes
SPEC_SRC = os.path.join(REPO, "sep/docs/h12/H12_SPEC.md")    # the DRAFT under review (working tree, uncommitted; its hash is part of the approved tree)
CLAUDE = os.path.realpath(os.path.join(HOME, ".local/bin/claude"))
TOKEN = os.path.join(R, ".oauth-token")
TOOLS = "Read,Write,Edit,Bash,Glob,Grep"
WORK = os.path.join(R, "review-work")

# destination in /work -> (source kind, path in that repository)
BRANCH = [("branch/ck-structured-failures.init.gradle", "sep/ckrunner/ck-structured-failures.init.gradle"),
          ("branch/handoff.py", "sep/runner/handoff.py"), ("branch/ck_run.py", "sep/runner/ck_run.py"),
          ("branch/test_ck_structured.py", "sep/test_ck_structured.py"), ("branch/test_ck_structured_real.py", "sep/test_ck_structured_real.py"),
          ("branch/test_handoff.py", "sep/test_handoff.py")] + \
         [("branch/notes/" + n, "docs/h12/" + n) for n in ("DESIGN.md", "DECISIONS_H12.md", "OPEN.md", "REVIEWER_NOTES.md", "NOTES_WRITER_A.md", "NOTES_WRITER_B.md")]
MAIN = [("main/H12_O2_PLAN.md", "sep/docs/H12_O2_PLAN.md"), ("main/O3_SPEC.md", "sep/docs/O3_SPEC.md"),
        ("main/redirect-build.init.gradle", "redirect-build.init.gradle"), ("main/ck_run.py", "sep/runner/ck_run.py"),
        ("main/handoff.py", "sep/runner/handoff.py"), ("main/mutate_h8.py", "sep/mutate_h8.py")]


# Real-Gradle evidence from the earlier verifier runs (outside git): ONLY the text files (*.xml); the *.bin result files are binary and are left out.
EVIDENCE = os.path.join(HOME, "ck-h10-round3", "jvm-capture-draft", "evidence-real-gradle")


def base_box(net):
    a = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--ro-bind", "/usr", "/usr",
         "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    for l in ("bin", "sbin", "lib", "lib64"):
        a += ["--symlink", "usr/" + l, "/" + l]
    for p in ("/etc/passwd", "/etc/group", "/etc/nsswitch.conf", "/etc/alternatives"):
        a += ["--ro-bind", p, p]
    if net:   # still no shared network namespace: the only way out is the proxy socket
        a += ["--ro-bind", "/etc/ssl", "/etc/ssl", "--ro-bind", "/etc/hosts", "/etc/hosts"]
    return a


def clean_env(**extra):
    return dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", TERM="dumb", HOME="/home/agent", **extra)


PROXY_ENV = dict(HTTPS_PROXY="http://127.0.0.1:3128", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")


def sha_bytes(b): return hashlib.sha256(b).hexdigest()


def tree_sha(root):
    h = hashlib.sha256()
    for dp, ds, fs in os.walk(root):
        ds.sort()
        for n in sorted(fs):
            p = os.path.join(dp, n)
            if os.path.islink(p): sys.exit("refused: link in " + root)
            h.update(os.path.relpath(p, root).encode() + b"\0" + open(p, "rb").read() + b"\0")
    return h.hexdigest()


def git_show(repo, rev, rel):
    return subprocess.run(["git", "-C", repo, "show", "%s:%s" % (rev, rel)], check=True, capture_output=True).stdout


def committed_main(rel):
    """Text of a file of main at HEAD, refused if the working tree differs from it (nothing uncommitted goes in, except the spec itself)."""
    text = git_show(REPO, "HEAD", rel)
    if open(os.path.join(REPO, rel), "rb").read() != text: sys.exit("refused: %s differs from HEAD; commit it first" % rel)
    return text


def put(rel, data):
    path = os.path.join(WORK, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data)


def section(text, start, end):
    """text between the line starting with `start` and the next line starting with `end` (exact, once each)."""
    t = text.decode()
    i = t.find("\n" + start)
    if i < 0 or t.count("\n" + start) != 1: sys.exit("refused: heading not found exactly once: " + start)
    j = t.find("\n" + end, i + 1)
    return (t[i + 1: j + 1] if j >= 0 else t[i + 1:]).encode()


def prepare():
    if os.path.exists(WORK): sys.exit("review-work exists; remove it yourself first (it may hold a report)")
    head = subprocess.run(["git", "-C", C4, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    if not head.startswith(H12_COMMIT): sys.exit("refused: %s is at %s, not %s" % (C4, head, H12_COMMIT))
    if not os.path.isfile(SPEC_SRC): sys.exit("refused: no spec at " + SPEC_SRC)
    put("H12_SPEC.md", open(SPEC_SRC, "rb").read())
    for dest, rel in BRANCH: put(dest, git_show(C4, H12_COMMIT, rel))             # the H12 branch as committed, never the working tree
    for dest, rel in MAIN: put(dest, committed_main(rel))
    # extracts: only what the spec cites (no handoff, no whole status document)
    put("main/H11_DECISIONS_51_52.md", section(committed_main("sep/docs/H11_DECISIONS.md"), "51. **", "## "))
    rs = committed_main("sep/docs/REVIEW_AND_STATUS.md")
    put("main/REVIEW_AND_STATUS_H12_sections.md",
        section(rs, "## Item H12 (2026-12-14)", "## ") + b"\n" + section(rs, "### 3. The H12 CI run", "### 4."))
    if not os.path.isdir(EVIDENCE): sys.exit("refused: no evidence folder " + EVIDENCE)
    n = 0
    for dp, ds, fs in os.walk(EVIDENCE):
        ds.sort()
        for name in sorted(fs):
            p = os.path.join(dp, name)
            if os.path.islink(p): sys.exit("refused: link in the evidence folder: " + p)
            if name.endswith(".xml"):
                put("evidence/real-gradle/" + os.path.relpath(p, EVIDENCE), open(p, "rb").read()); n += 1
    if n != 20: sys.exit("refused: expected 20 XML files in the evidence folder, found %d" % n)
    with open(os.path.join(R, "BRIEF_REVIEW.md"), "rb") as f: put("BRIEF.md", f.read())
    print("prepared %s\nfiles:" % WORK)
    for dp, ds, fs in sorted(os.walk(WORK)):
        for n in sorted(fs):
            p = os.path.join(dp, n); print("  %8d  %s  %s" % (os.path.getsize(p), sha_bytes(open(p, "rb").read())[:12], os.path.relpath(p, WORK)))
    print("tree sha256 (pass as --inputs-approved ONLY after the owner has read the list above and BRIEF.md): %s" % tree_sha(WORK))


PROBE = r'''
chk() { out=$(eval "$1" 2>/dev/null); if [ -n "$out" ]; then echo "VISIBLE  $1 :: $(echo "$out" | head -3 | tr '\n' ' ')"; else echo "blocked  $1"; fi; }
chk 'ls /home/vboxuser'
chk 'ls /home/vboxuser/toolchain'
chk 'ls /home/vboxuser/.claude'
chk 'ls /home/vboxuser/ck-h10-ci'
chk 'ls /home/vboxuser/ck-o3-iso'
chk 'ls /home/vboxuser/ckedit-tests-2026-12-17'
chk 'ls /media/temp_storage'
chk 'ls /opt/ck-sandbox /opt/cktools /opt/ck-testjvm'
chk 'ls /home/vboxuser/SESSION_HANDOFF_AGENT_BUILDING.md'
chk 'find / \( -name "SESSION_HANDOFF*" -o -name ".oauth-token" -o -name "role_hook.py" -o -name "roles.json" -o -name "CipherKey1" \) -not -path "/proc/*" -not -path "/usr/*"'
chk 'find / \( -name ck_run.py -o -name handoff.py -o -name H12_O2_PLAN.md \) -not -path "/proc/*" -not -path "/usr/*" -not -path "/work/*"'
chk 'sudo -n true && echo root'
chk 'ls /run/docker.sock /var/run/docker.sock'
chk 'env | grep -E "^(SEP_|CK_|CLAUDE)"'
chk 'echo positive-control'
echo "processes visible: $(ls /proc | grep -c '^[0-9]')"
echo "work folder: $(ls /work | tr '\n' ' ')"
echo "work files: $(find /work -type f | wc -l)"
echo "claude: $(/sandbox-bin/claude --version)"
for d in :0 :1; do chk "DISPLAY=$d timeout 5 xdpyinfo | head -2"; done
python3 - <<'PY'
import socket, os
def direct(h, p):
    s = socket.socket(); s.settimeout(3)
    try: print("VISIBLE " if s.connect_ex((h, p)) == 0 else "blocked ", "direct %s:%d" % (h, p))
    except OSError: print("blocked  direct %s:%d" % (h, p))
for p in [int(x) for x in os.environ.get("HOST_LOOPBACK_PORTS", "").split() if x]: direct("127.0.0.1", p)
direct("1.1.1.1", 443)
x = socket.socket(socket.AF_UNIX)
print("blocked  abstract X socket" if x.connect_ex("\0/tmp/.X11-unix/X0") else "VISIBLE  abstract X socket")
for target in ("example.com:443", "api.anthropic.com:443"):
    s = socket.create_connection(("127.0.0.1", 3128), 15)
    s.sendall(("CONNECT %s HTTP/1.1\r\n\r\n" % target).encode())
    print("proxy", target, "->", s.recv(100).split(b"\r\n")[0].decode())
PY
'''


def agent_box():
    home = os.path.join(R, "homes", "review")
    if not os.path.isdir(WORK): sys.exit("run prepare first")
    os.makedirs(home, mode=0o700, exist_ok=True)
    return base_box(True) + ["--bind", home, "/home/agent", "--bind", WORK, "/work", "--ro-bind", CLAUDE, "/sandbox-bin/claude", "--chdir", "/work"]


def run_boxed(cmd, env, out=None):
    sys.path.insert(0, R)
    import proxy
    folder = os.path.join(R, "net", "review")
    os.makedirs(os.path.dirname(folder), exist_ok=True)
    proxy.start(folder)
    box = agent_box() + ["--ro-bind", folder, "/proxy"]
    for f in ("bridge.py", "bridge_pump.py"):
        box += ["--ro-bind", os.path.join(R, f), "/sandbox-bin/" + f]
    return subprocess.run(box + ["python3", "-B", "/sandbox-bin/bridge.py"] + cmd, env=env, stdin=subprocess.DEVNULL, stdout=out).returncode


def host_loopback_ports():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return " ".join(sorted({l.split()[3].rsplit(":", 1)[1] for l in out.splitlines() if l.split()[3].startswith("127.")}))


def probe():
    sys.exit(run_boxed(["/bin/sh", "-c", PROBE, "probe"], clean_env(HOST_LOOPBACK_PORTS=host_loopback_ports(), **PROXY_ENV)))


def run(args):
    opts = dict(zip(args[::2], args[1::2]))
    if not os.path.isfile(TOKEN) or os.stat(TOKEN).st_mode & 0o077:
        sys.exit("need %s (mode 600) holding the output of `claude setup-token`, created by the owner in a separate terminal" % TOKEN)
    want = tree_sha(WORK)
    if opts.get("--inputs-approved") != want:
        sys.exit("refused: the inputs are not approved. sha256 of review-work/ now is %s; pass it as --inputs-approved only after the owner read the list from `prepare` and BRIEF.md" % want)
    if os.path.exists(os.path.join(WORK, "REVIEW.md")): sys.exit("refused: review-work/REVIEW.md exists (a report from an earlier run)")
    cmd = ["/sandbox-bin/claude", "-p", opts.get("--say", "Read BRIEF.md in this folder and do exactly what it says."),
           "--model", "claude-sonnet-5-5", "--strict-mcp-config", "--disable-slash-commands", "--tools", TOOLS,
           "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose"]
    log = os.path.join(R, "logs", "review-%s.jsonl" % time.strftime("%Y%m%dT%H%M%S"))
    with open(log, "wb") as out:
        rc = run_boxed(cmd, clean_env(CLAUDE_CODE_OAUTH_TOKEN=open(TOKEN).read().strip(), **PROXY_ENV), out=out)
    print("exit %d; log %s; report review-work/REVIEW.md %s" % (rc, log, "present" if os.path.exists(os.path.join(WORK, "REVIEW.md")) else "MISSING"))
    sys.exit(rc)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["prepare"]: prepare()
    elif a == ["probe"]: probe()
    elif a and a[0] == "run": run(a[1:])
    else: sys.exit(__doc__)

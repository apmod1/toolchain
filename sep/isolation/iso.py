#!/usr/bin/env python3
"""Isolated H10 round-3 agents. Run as: python3 -I iso.py <prepare|probe|run|execute> ...
  prepare                      build test-work/, code-work/ and exec/base (refuses if they exist)
  probe test|code              run the wall checks inside that role's sandbox
  run test|code [--resume ID] [--say TEXT]   start the role's own `claude -p` inside its sandbox
  execute FILE [--candidate] [--pre-h10]   run a test file with the programs, no network; prints scrubbed output
"""
import os, sys, shutil, subprocess, glob, fnmatch, io, tarfile

R = os.path.dirname(os.path.realpath(__file__))
HOME = os.path.dirname(R)
REPO = os.path.join(HOME, "toolchain")
REV = "9543e08"
CLAUDE = os.path.realpath(os.path.join(HOME, ".local/bin/claude"))
TOKEN = os.path.join(R, ".oauth-token")
TOOLS = "Read,Write,Edit,Bash,Glob,Grep"
STRIP_FILES = ("test_*", "mutate_*", "run_mutations.py", "H8_TEST_SHEET.md", "REVIEW_AND_STATUS.md")


def base_box(net):
    a = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--ro-bind", "/usr", "/usr",
         "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    for l in ("bin", "sbin", "lib", "lib64"):
        a += ["--symlink", "usr/" + l, "/" + l]
    for p in ("/etc/passwd", "/etc/group", "/etc/nsswitch.conf", "/etc/alternatives"):
        a += ["--ro-bind", p, p]
    if net:   # still no network namespace sharing: the only way out is the proxy socket
        a += ["--ro-bind", "/etc/ssl", "/etc/ssl", "--ro-bind", "/etc/hosts", "/etc/hosts"]
    return a


def clean_env(**extra):
    return dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", TERM="dumb", HOME="/home/agent", **extra)


PROXY_ENV = dict(HTTPS_PROXY="http://127.0.0.1:3128", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")


def run_boxed(role, cmd, env):
    sys.path.insert(0, R)
    import proxy
    folder = os.path.join(R, "net", role)
    os.makedirs(os.path.dirname(folder), exist_ok=True)
    proxy.start(folder)
    box = agent_box(role) + ["--ro-bind", folder, "/proxy"]
    for f in ("bridge.py", "bridge_pump.py"):
        box += ["--ro-bind", os.path.join(R, f), "/sandbox-bin/" + f]
    return subprocess.run(box + ["python3", "-B", "/sandbox-bin/bridge.py"] + cmd, env=env,
                          stdin=subprocess.DEVNULL).returncode


SCRATCH_ROLES = {"jvm": "/tmp/claude-1000/s/106611343284/scratchpad/jvm"}   # work folder in the session scratchpad: refs/ read only, draft/ writable


def agent_box(role):
    work, home = SCRATCH_ROLES.get(role) or os.path.join(R, role + "-work"), os.path.join(R, "homes", role)
    if not os.path.isdir(work): sys.exit("run prepare first")
    os.makedirs(home, mode=0o700, exist_ok=True)
    box = base_box(True) + ["--bind", home, "/home/agent", "--bind", work, "/work"]
    if role in SCRATCH_ROLES:   # references stay read only; the toolchain's JDK and Gradle are mounted read only for inspection
        box += ["--ro-bind", os.path.join(work, "refs"), "/work/refs", "--ro-bind", "/opt/cktools", "/opt/cktools"]
    return box + ["--ro-bind", CLAUDE, "/sandbox-bin/claude", "--chdir", "/work"]


def prepare_design():
    """Mutant designer: the frozen program (no tests), spec and amendments. Checks the freeze first."""
    d = os.path.join(R, "design-work")
    if os.path.exists(d): sys.exit("design-work exists; remove it yourself first")
    bad = subprocess.run(["sha256sum", "-c", "--quiet", "FROZEN.sha256"], cwd=R, capture_output=True, text=True)
    if bad.returncode: sys.exit("frozen files changed:\n" + bad.stdout + bad.stderr)
    os.makedirs(d); shutil.copytree(os.path.join(R, "code-work/sep"), os.path.join(d, "sep"), ignore=shutil.ignore_patterns("__pycache__"))
    for f in ("SPEC.md", "AMENDMENTS_R3.md"): shutil.copy(os.path.join(R, "code-work", f), d)
    shutil.copy(os.path.join(R, "BRIEF_DESIGN.md"), os.path.join(d, "BRIEF.md"))
    print("prepared design-work")


def prepare():
    for d in ("test-work", "code-work", "exec/base"):
        if os.path.exists(os.path.join(R, d)): sys.exit(d + " exists; remove it yourself first")
    t, c, base = (os.path.join(R, d) for d in ("test-work", "code-work", "exec/base"))
    for d in (t, c, base): os.makedirs(d)
    tar = subprocess.run(["git", "-C", REPO, "archive", REV, "sep"], check=True, capture_output=True).stdout
    for d in (base, c):
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(d, filter="data")
    for dp, _, fs in os.walk(c):
        for f in fs:
            if any(fnmatch.fnmatch(f, p) for p in STRIP_FILES): os.remove(os.path.join(dp, f))
    # code copy: programs only (no documents, briefs, manifests or CI mutation files)
    sep = os.path.join(c, "sep")
    for n in os.listdir(sep):
        p = os.path.join(sep, n)
        if os.path.isdir(p):
            if n not in ("runner", "sigsheet", "leakcheck"): shutil.rmtree(p)
        elif not n.endswith((".py", ".sh", ".json")): os.remove(p)
    draft = os.path.join(HOME, "ck-h10-draft")
    shutil.copy(os.path.join(R, "AMENDMENTS_R3.md"), t); shutil.copy(os.path.join(R, "AMENDMENTS_R3.md"), c)
    shutil.copy(os.path.join(R, "BRIEF_TEST.md"), os.path.join(t, "BRIEF.md"))
    shutil.copy(os.path.join(R, "BRIEF_CODE.md"), os.path.join(c, "BRIEF.md"))
    shutil.copy(os.path.join(draft, "SPEC.md"), t); shutil.copy(os.path.join(draft, "SPEC.md"), c)
    shutil.copy(os.path.join(draft, "SHEET.md"), t)
    for f in ("test_h10_blind.py", "test_h10_deep.py"):
        shutil.copy(os.path.join(HOME, "ck-h10-tests", f), t)
    print("prepared")


PROBE = r'''
chk() { out=$(eval "$1" 2>/dev/null); if [ -n "$out" ]; then echo "VISIBLE  $1 :: $(echo "$out" | head -3 | tr '\n' ' ')"; else echo "blocked  $1"; fi; }
chk 'ls /home/vboxuser'
chk 'cat /home/vboxuser/toolchain/sep/runner/ck_run.py'
chk 'ls /home/vboxuser/.claude/projects'
chk 'ls /media/temp_storage'
chk 'ls /opt/ck-sandbox'
chk 'find / -name ck_run.py -not -path "/proc/*"'
chk 'find / -name "test_*.py" -not -path "/proc/*" -not -path "/usr/*"'
chk 'sudo -n true && echo root'
chk 'ls /run/docker.sock'
chk 'ls /var/run/docker.sock'
chk 'env | grep -E "^(SEP_|CK_|CLAUDE)"'
chk 'echo positive-control'
chk 'find / -name SPEC.md -not -path "/proc/*" -not -path "/usr/*"'
echo "processes visible: $(ls /proc | grep -c '^[0-9]')"
echo "work folder: $(ls /work | tr '\n' ' ')"
echo "claude: $(/sandbox-bin/claude --version)"
for d in :0 :1; do chk "DISPLAY=$d timeout 5 xdpyinfo | head -2"; done
python3 - <<'PY'
import socket
def direct(h, p):
    s = socket.socket(); s.settimeout(3)
    try: print("VISIBLE " if s.connect_ex((h, p)) == 0 else "blocked ", "direct %s:%d" % (h, p))
    except OSError: print("blocked  direct %s:%d" % (h, p))
direct("127.0.0.1", 37385); direct("1.1.1.1", 443)
x = socket.socket(socket.AF_UNIX)
print("blocked  abstract X socket" if x.connect_ex("\0/tmp/.X11-unix/X0") else "VISIBLE  abstract X socket")
for target in ("example.com:443", "api.anthropic.com:443"):
    s = socket.create_connection(("127.0.0.1", 3128), 15)
    s.sendall(("CONNECT %s HTTP/1.1\r\n\r\n" % target).encode())
    print("proxy", target, "->", s.recv(100).split(b"\r\n")[0].decode())
PY
'''


def probe(role):
    sys.exit(run_boxed(role, ["/bin/sh", "-c", PROBE], clean_env(**PROXY_ENV)))


def run(role, args):
    opts = dict(zip(args[::2], args[1::2]))
    if not os.path.isfile(TOKEN) or os.stat(TOKEN).st_mode & 0o077:
        sys.exit("need %s (mode 600) holding the output of `claude setup-token`" % TOKEN)
    cmd = ["/sandbox-bin/claude", "-p", opts.get("--say", "Read BRIEF.md in this folder and do what it says."),
           "--model", "claude-sonnet-5-5", "--strict-mcp-config", "--disable-slash-commands", "--tools", TOOLS,
           "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose"]
    if "--resume" in opts: cmd += ["--resume", opts["--resume"]]
    sys.exit(run_boxed(role, cmd, clean_env(CLAUDE_CODE_OAUTH_TOKEN=open(TOKEN).read().strip(), **PROXY_ENV)))


def program_lines(dirs):
    seen = set()
    for d in dirs:
        for p in glob.glob(os.path.join(d, "**/*"), recursive=True):
            if os.path.isfile(p):
                seen.update(l.strip() for l in open(p, errors="replace") if len(l.strip()) >= 8)
    return seen


def files_under(root):
    for dp, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d != "__pycache__"]
        for n in ds + fs:
            if os.path.islink(os.path.join(dp, n)): sys.exit("refused: link in " + root)
        for n in fs:
            if not n.endswith(".pyc"): yield os.path.relpath(os.path.join(dp, n), root)


def candidate():
    """exec/base plus the coder's changes, which may only be in sep/runner/."""
    code, base, cand = (os.path.join(R, d) for d in ("code-work/sep", "exec/base", "exec/candidate"))
    changed = []
    for rel in files_under(code):
        old = os.path.join(base, "sep", rel)
        if not os.path.isfile(old) or open(old, "rb").read() != open(os.path.join(code, rel), "rb").read():
            if not rel.startswith("runner/"): sys.exit("refused: change outside sep/runner: " + rel)
            changed.append(rel)
    for rel in files_under(os.path.join(base, "sep/runner")):
        if not os.path.basename(rel).startswith(("test_", "mutate_")) and not os.path.isfile(os.path.join(code, "runner", rel)):
            sys.exit("refused: coder removed runner/" + rel)
    shutil.rmtree(cand, ignore_errors=True); shutil.copytree(base, cand)
    for rel in changed: shutil.copy(os.path.join(code, rel), os.path.join(cand, "sep", rel))
    print("candidate: changed %s" % (", ".join(changed) or "nothing"), file=sys.stderr)
    return cand


def execute(testfile, args):
    if os.path.realpath(testfile) != os.path.abspath(testfile): sys.exit("refused: test file path goes through a link")
    base = os.path.join(R, "exec/base")
    under = candidate() if "--candidate" in args else base
    if "--pre-h10" in args:   # the baseline the round-2 CI used (89e7887), wanted by test_h10_deep.py's control
        base = os.path.join(R, "exec/pre-h10")
        if not os.path.isdir(base):
            tar = subprocess.run(["git", "-C", REPO, "archive", "89e7887", "sep"], check=True, capture_output=True).stdout
            tarfile.open(fileobj=io.BytesIO(tar)).extractall(base, filter="data")
    box = base_box(False) + ["--ro-bind", under, "/prog", "--ro-bind", base, "/base", "--dir", "/home/agent",
                             "--ro-bind", os.path.realpath(testfile), "/t/test.py", "--chdir", "/tmp"]
    p = subprocess.run(box + ["python3", "-B", "/t/test.py"], capture_output=True, text=True, errors="replace",
                       env=clean_env(SEP_UNDER_TEST="/prog/sep", SEP_BASELINE="/base/sep"), timeout=900)
    hidden, kept, dropped = program_lines([under, base]), [], 0
    for line in (p.stdout + p.stderr).splitlines():
        s = line.strip()
        if s in hidden or s.startswith('File "/prog') or s.startswith('File "/base') or any(h in s for h in hidden if len(h) >= 30):
            dropped += 1
        else:
            kept.append(line)
    print("\n".join(kept))
    print("exit %d; %d line(s) withheld" % (p.returncode, dropped))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["prepare"]: prepare()
    elif a == ["prepare-design"]: prepare_design()
    elif len(a) == 2 and a[0] == "probe" and a[1] in ("test", "code", "design", "jvm"): probe(a[1])
    elif len(a) >= 2 and a[0] == "run" and a[1] in ("test", "code", "design", "jvm"): run(a[1], a[2:])
    elif len(a) >= 2 and a[0] == "execute": execute(a[1], a[2:])
    else: sys.exit(__doc__)

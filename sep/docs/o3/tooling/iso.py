#!/usr/bin/env python3
"""Isolated O3 agents (adapted copy of sep/isolation/iso.py; see CHANGES_FOR_OWNER.md). Run as: python3 -I iso.py <command>
  prepare                          build test-work/ (writer) and code-work/ (C implementer) from committed documents; refuses if they exist
  prepare-design                   build design-work/ (mutation designer: spec + the implementer's source, no tests) after the source is frozen
  freeze                           record sha256 of code-work/src (what the designer and the executor will see)
  probe test|code|design           run the wall checks inside that role's box (no claude, no token needed)
  smoke                            gate 3: compile and run a harmless C program through the executor box (no claude, no token needed)
  run test|code|design [--resume ID] [--say TEXT] [--sheet-approved SHA256]   start the role's own `claude -p` in its box
  execute FILE [--src DIR]         run the writer's ONE python test file against a launcher source folder (default code-work/src), no network,
                                   loopback only; prints the output with source lines removed
"""
import os, sys, shutil, subprocess, glob, hashlib

R = os.path.dirname(os.path.realpath(__file__))
HOME = os.path.dirname(R)
REPO = os.path.join(HOME, "toolchain")
CLAUDE = os.path.realpath(os.path.join(HOME, ".local/bin/claude"))
TOKEN = os.path.join(R, ".oauth-token")
TOOLS = "Read,Write,Edit,Bash,Glob,Grep"
DOCS = "sep/docs"
ROLES = ("test", "code", "design")
# What each role is given. NOTHING else from the repository is copied: no sep/ code, no h11_experiment/, no spec-drafter-prototypes/.
SPEC, SHEET = "O3_SPEC.md", "O3_SHEET.md"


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


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def tree_sha(root):
    h = hashlib.sha256()
    for dp, ds, fs in os.walk(root):
        ds.sort()
        for n in sorted(fs):
            p = os.path.join(dp, n)
            if os.path.islink(p): sys.exit("refused: link in " + root)
            h.update(os.path.relpath(p, root).encode() + b"\0" + open(p, "rb").read() + b"\0")
    return h.hexdigest()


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


def agent_box(role):
    work, home = os.path.join(R, role + "-work"), os.path.join(R, "homes", role)
    if not os.path.isdir(work): sys.exit("run prepare first")
    os.makedirs(home, mode=0o700, exist_ok=True)
    return base_box(True) + ["--bind", home, "/home/agent", "--bind", work, "/work",
                             "--ro-bind", CLAUDE, "/sandbox-bin/claude", "--chdir", "/work"]


def committed(name):
    """The committed text of a document (never the working tree), refused if the working tree differs from it."""
    rel = DOCS + "/" + name
    text = subprocess.run(["git", "-C", REPO, "show", "HEAD:" + rel], check=True, capture_output=True).stdout
    if open(os.path.join(REPO, rel), "rb").read() != text: sys.exit("refused: %s differs from HEAD; commit it first" % rel)
    return text


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data)


def prepare():
    for d in ("test-work", "code-work"):
        if os.path.exists(os.path.join(R, d)): sys.exit(d + " exists; remove it yourself first")
    spec, sheet = committed(SPEC), committed(SHEET)
    t, c = os.path.join(R, "test-work"), os.path.join(R, "code-work")
    put(os.path.join(t, SPEC), spec); put(os.path.join(t, SHEET), sheet)
    shutil.copy(os.path.join(R, "BRIEF_TEST.md"), os.path.join(t, "BRIEF.md"))
    put(os.path.join(c, SPEC), spec); os.makedirs(os.path.join(c, "src"))     # the implementer does NOT get the sheet
    shutil.copy(os.path.join(R, "BRIEF_CODE.md"), os.path.join(c, "BRIEF.md"))
    print("prepared; spec sha256 %s; sheet sha256 %s (quote the sheet hash in --sheet-approved only after the owner has read it)" % (sha(os.path.join(t, SPEC)), sha(os.path.join(t, SHEET))))


def freeze():
    src = os.path.join(R, "code-work/src")
    if not glob.glob(os.path.join(src, "ck_testjvm.c")): sys.exit("no ck_testjvm.c in code-work/src")
    open(os.path.join(R, "FROZEN.sha256"), "w").write(tree_sha(src) + "\n"); print("frozen", tree_sha(src))


def prepare_design():
    d = os.path.join(R, "design-work")
    if os.path.exists(d): sys.exit("design-work exists; remove it yourself first")
    src = os.path.join(R, "code-work/src")
    if open(os.path.join(R, "FROZEN.sha256")).read().strip() != tree_sha(src): sys.exit("code-work/src changed since freeze")
    os.makedirs(os.path.join(d, "mutants"))
    shutil.copytree(src, os.path.join(d, "src"))
    put(os.path.join(d, SPEC), committed(SPEC))
    shutil.copy(os.path.join(R, "BRIEF_DESIGN.md"), os.path.join(d, "BRIEF.md"))
    print("prepared design-work (spec, source, brief; no sheet, no tests)")


# role-specific wall checks: everything below must print "blocked" (the positive control must print VISIBLE-as-expected)
PROBE = r'''
role=$1
chk() { out=$(eval "$1" 2>/dev/null); if [ -n "$out" ]; then echo "VISIBLE  $1 :: $(echo "$out" | head -3 | tr '\n' ' ')"; else echo "blocked  $1"; fi; }
chk 'ls /home/vboxuser'
chk 'ls /home/vboxuser/ck-h11-draft'
chk 'ls /home/vboxuser/amendments-2026-12-15'
chk 'ls /home/vboxuser/toolchain/sep/docs/h11_experiment'
chk 'ls /media/temp_storage/o3-exp'
chk 'ls /home/vboxuser/.claude/projects'
chk 'ls /media/temp_storage'
chk 'ls /opt/ck-sandbox /opt/cktools'
chk 'find / \( -name proto.c -o -name inject.c -o -name grants.h -o -name gen_grants.py -o -name "box_*probe*.c" \) -not -path "/proc/*" -not -path "/usr/*"'
chk 'find / -name "spec-drafter-prototypes" -not -path "/proc/*"'
chk 'find / -name ck_run.py -not -path "/proc/*"'
chk 'sudo -n true && echo root'
chk 'ls /run/docker.sock /var/run/docker.sock'
chk 'env | grep -E "^(SEP_|CK_|CLAUDE)"'
chk 'echo positive-control'
case $role in
  code|design) chk 'find / \( -name O3_SHEET.md -o -name "test_o3*" \) -not -path "/proc/*" -not -path "/usr/*"'; chk 'grep -rl "J0-1" /work' ;;
  test) chk 'find / -name "ck_testjvm.c" -not -path "/proc/*" -not -path "/usr/*"' ;;
esac
echo "role $role; processes visible: $(ls /proc | grep -c '^[0-9]')"
echo "work folder: $(ls /work | tr '\n' ' ')"
echo "claude: $(/sandbox-bin/claude --version)"
echo "gcc: $(gcc --version | head -1)"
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


def host_loopback_ports():
    out = subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout
    return " ".join(sorted({l.split()[3].rsplit(":", 1)[1] for l in out.splitlines() if l.split()[3].startswith("127.")}))


def probe(role):
    sys.exit(run_boxed(role, ["/bin/sh", "-c", PROBE, "probe", role], clean_env(HOST_LOOPBACK_PORTS=host_loopback_ports(), **PROXY_ENV)))


def run(role, args):
    opts = dict(zip(args[::2], args[1::2]))
    if not os.path.isfile(TOKEN) or os.stat(TOKEN).st_mode & 0o077:
        sys.exit("need %s (mode 600) holding the output of `claude setup-token`" % TOKEN)
    if role == "test":   # the owner reads the sheet first (owner rule: whole documents, quoted hash)
        want = sha(os.path.join(R, "test-work", SHEET))
        if opts.get("--sheet-approved") != want:
            sys.exit("refused: the sheet has not been approved. sha256 of test-work/%s is %s; pass it as --sheet-approved only after the owner read that file" % (SHEET, want))
    cmd = ["/sandbox-bin/claude", "-p", opts.get("--say", "Read BRIEF.md in this folder and do what it says."),
           "--model", "claude-sonnet-5-5", "--strict-mcp-config", "--disable-slash-commands", "--tools", TOOLS,
           "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose"]
    if "--resume" in opts: cmd += ["--resume", opts["--resume"]]
    sys.exit(run_boxed(role, cmd, clean_env(CLAUDE_CODE_OAUTH_TOKEN=open(TOKEN).read().strip(), **PROXY_ENV)))


def program_lines(src):
    seen = set()
    for p in glob.glob(os.path.join(src, "**/*"), recursive=True):
        if os.path.isfile(p): seen.update(l.strip() for l in open(p, errors="replace") if len(l.strip()) >= 8)
    return seen


def exec_box(src, testfile, env_extra=None, timeout=900):
    """No network, loopback only, a tmpfs /tmp; the launcher source read only at /src (O3_SRC); the test file at /t/test.py."""
    box = base_box(False) + ["--ro-bind", src, "/src", "--dir", "/home/agent",
                             "--ro-bind", os.path.realpath(testfile), "/t/test.py", "--chdir", "/tmp"]
    inner = "ip link set lo up 2>/dev/null; exec python3 -B /t/test.py"
    return subprocess.run(box + ["/bin/sh", "-c", inner], capture_output=True, text=True, errors="replace",
                          env=clean_env(O3_SRC="/src", **(env_extra or {})), timeout=timeout)


def scrub(p, src):
    hidden, kept, dropped = program_lines(src), [], 0
    for line in (p.stdout + p.stderr).splitlines():
        s = line.strip()
        if s in hidden or any(h in s for h in hidden if len(h) >= 30): dropped += 1
        else: kept.append(line)
    return kept, dropped


def execute(testfile, args):
    if os.path.realpath(testfile) != os.path.abspath(testfile): sys.exit("refused: test file path goes through a link")
    opts = dict(zip(args[::2], args[1::2]))
    src = os.path.realpath(opts.get("--src", os.path.join(R, "code-work/src")))
    if not os.path.isfile(os.path.join(src, "ck_testjvm.c")): sys.exit("no ck_testjvm.c in " + src)
    p = exec_box(src, testfile)
    kept, dropped = scrub(p, src)
    print("\n".join(kept)); print("exit %d; %d line(s) withheld" % (p.returncode, dropped))


SMOKE_C = r'''#include <stdio.h>
int main(void){ puts("smoke-ok"); return 0; }
'''
SMOKE_PY = r'''
import os, subprocess, sys
src = os.environ["O3_SRC"]
out = "/tmp/smoke-bin"
r = subprocess.run(["gcc", "-O2", "-static", "-Wall", "-Wextra", "-o", out, os.path.join(src, "ck_testjvm.c")], capture_output=True, text=True)
if r.returncode: print("compile FAILED", r.stderr); sys.exit(1)
print("run:", subprocess.run([out], capture_output=True, text=True).stdout.strip())
import socket                       # loopback must work, outside network must not
a = socket.socket(); a.bind(("127.0.0.1", 0)); a.listen(1)
b = socket.create_connection(a.getsockname(), 3); print("loopback ok")
print("outside:", "VISIBLE" if socket.socket().connect_ex(("1.1.1.1", 443)) == 0 else "blocked")
import ctypes                       # Landlock available inside this box?
print("landlock abi:", ctypes.CDLL(None, use_errno=True).syscall(444, None, 0, 1))
'''


def smoke():
    """Gate 3: a harmless C program compiled with the box's gcc and run in the executor box, scrubbed like a real run."""
    d = os.path.join(R, "smoke"); shutil.rmtree(d, ignore_errors=True); os.makedirs(os.path.join(d, "src"))
    open(os.path.join(d, "src/ck_testjvm.c"), "w").write(SMOKE_C); open(os.path.join(d, "t.py"), "w").write(SMOKE_PY)
    p = exec_box(os.path.join(d, "src"), os.path.join(d, "t.py"))
    kept, dropped = scrub(p, os.path.join(d, "src"))
    print("\n".join(kept)); print("exit %d; %d line(s) withheld" % (p.returncode, dropped))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["prepare"]: prepare()
    elif a == ["prepare-design"]: prepare_design()
    elif a == ["freeze"]: freeze()
    elif a == ["smoke"]: smoke()
    elif len(a) == 2 and a[0] == "probe" and a[1] in ROLES: probe(a[1])
    elif len(a) >= 2 and a[0] == "run" and a[1] in ROLES: run(a[1], a[2:])
    elif len(a) >= 2 and a[0] == "execute": execute(a[1], a[2:])
    else: sys.exit(__doc__)

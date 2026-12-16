#!/usr/bin/env python3
"""O3 blind test suite (written from O3_SPEC.md rev 4 and O3_SHEET.md rev 5 only).

Interface (sheet section 0):
  O3_SRC   absolute path of a folder holding ck_testjvm.c and ck_grants.h
  O3_CC    optional C compiler (default gcc)
Output: PASS/FAIL/NOTRUN line per case, final line "TOTAL passed N / M".
Exit: 0 all passed, 1 any FAIL, 2 no FAIL but some NOTRUN.

Extra (self-check, sheet section 6): O3_BLIND_NOOP=1 builds the helper `noop`
(a launcher that only execs the stand-in) instead of the real launcher.
INFO lines (recorded outcomes, not assertions) go to stderr.
Only temporary folders are used. Standard library plus gcc only.
"""
import ctypes
import hashlib
import os
import re
import shlex
import shutil
import signal
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import time

PREFIX = b"ck-testjvm: refused:"

# ---------------------------------------------------------------- C helpers

PROBE_C = r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <dirent.h>
#include <sys/stat.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <sys/prctl.h>
#include <sys/types.h>
#include <sys/syscall.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <time.h>
#include <stddef.h>
#include <sys/ioctl.h>

static char **g_argv; static int g_argc; extern char **environ;
static pid_t g_pid0, g_spawned;
static int g_listen[16], g_nlisten;

static void wr(int fd, const char *s, size_t n) {
  while (n) { ssize_t k = write(fd, s, n); if (k < 0) { if (errno == EINTR) continue; return; } s += k; n -= (size_t)k; }
}
static const char *ename(int e) {
#define E(x) if (e == x) return #x;
  E(EACCES) E(EPERM) E(ENOENT) E(EXDEV) E(EBADF) E(EEXIST) E(ENOTDIR) E(EISDIR) E(EINVAL)
  E(ENOSYS) E(ELOOP) E(ECONNREFUSED) E(ESRCH) E(ENOTEMPTY) E(EROFS) E(EOPNOTSUPP) E(EMFILE)
  E(ENXIO) E(ETXTBSY) E(ENOEXEC) E(EAGAIN) E(EFAULT) E(ENAMETOOLONG) E(EIO) E(ENOTTY)
  static char b[16]; snprintf(b, sizeof b, "E%d", e); return b;
}
static void emit(const char *pfx, int i, const char *op, int ok, int err, const char *extra) {
  static char b[20000]; int n = snprintf(b, sizeof b, "%s%d %s %s", pfx, i, op, ok ? "OK" : "FAIL");
  if (!ok) n += snprintf(b + n, sizeof b - (size_t)n, " %s", ename(err));
  else if (extra && *extra) n += snprintf(b + n, sizeof b - (size_t)n, " %s", extra);
  b[n++] = '\n'; wr(1, b, (size_t)n);
}
#define OKX(x) emit(pfx, idx, op, 1, 0, x)
#define OK0 emit(pfx, idx, op, 1, 0, NULL)
#define FAILE(e) emit(pfx, idx, op, 0, (e), NULL)
#define RES(r) do { if ((r) < 0) { int e_ = errno; FAILE(e_); } else OK0; } while (0)

static int split(char *p, char **tok, int max) {
  int n = 0;
  while (*p && n < max) { while (*p == ' ') p++; if (!*p) break; tok[n++] = p; while (*p && *p != ' ') p++; if (*p) *p++ = 0; }
  return n;
}
static unsigned fnv(const unsigned char *b, size_t n) { unsigned h = 2166136261u; while (n--) { h ^= *b++; h *= 16777619u; } return h; }
static int sig_of(const char *s) {
  if (!strncmp(s, "SIG", 3)) s += 3;
  if (!strcmp(s, "TERM")) return SIGTERM; if (!strcmp(s, "KILL")) return SIGKILL; if (!strcmp(s, "USR1")) return SIGUSR1;
  if (!strcmp(s, "HUP")) return SIGHUP; if (!strcmp(s, "INT")) return SIGINT; if (!strcmp(s, "SEGV")) return SIGSEGV;
  return atoi(s);
}
static void hexout(const unsigned char *s, size_t n, char *dst) { static const char *h = "0123456789abcdef"; for (size_t i = 0; i < n; i++) { dst[2*i] = h[s[i] >> 4]; dst[2*i+1] = h[s[i] & 15]; } }
static void wrhex(const char *head, const unsigned char *s, size_t n) {
  wr(1, head, strlen(head)); char *d = malloc(2 * n + 2); hexout(s, n, d); d[2*n] = '\n'; wr(1, d, 2 * n + 1); free(d);
}
static int cmpstr(const void *a, const void *b) { return strcmp(*(char *const *)a, *(char *const *)b); }
static void run_ops(const char *ops, const char *pfx);

static int do_exec_child(const char *path) {
  int p[2]; if (pipe2(p, O_CLOEXEC) < 0) return errno;
  pid_t c = fork();
  if (c == 0) { setenv("PROBE_OPS", "", 1); unsetenv("PROBE_MARKER"); char *a[2] = { (char *)path, NULL }; execv(path, a); int e = errno; (void)!write(p[1], &e, sizeof e); _exit(127); }
  close(p[1]); int e = 0; ssize_t k = read(p[0], &e, sizeof e); close(p[0]); int st; waitpid(c, &st, 0);
  return k == (ssize_t)sizeof e ? e : 0;
}

static void run_ops(const char *ops, const char *pfx) {
  char *copy = strdup(ops), *save = NULL; int idx = 0;
  for (char *line = strtok_r(copy, "\n", &save); line; line = strtok_r(NULL, "\n", &save)) {
    idx++;
    static char exp[40000]; size_t o = 0; char pidb[32]; snprintf(pidb, sizeof pidb, "%d", (int)g_pid0);
    for (const char *s = line; *s && o < sizeof exp - 40;) {
      if (!strncmp(s, "$PID0", 5)) { strcpy(exp + o, pidb); o += strlen(pidb); s += 5; } else exp[o++] = *s++;
    }
    exp[o] = 0;
    char *t[10]; int n = split(exp, t, 10); if (!n) continue;
    const char *op = t[0]; const char *a1 = n > 1 ? t[1] : "", *a2 = n > 2 ? t[2] : "";
    if (!strcmp(op, "ident")) { wr(1, "I-AM-PROBE\n", 11); }
    else if (!strcmp(op, "read")) { int fd = open(a1, O_RDONLY | O_CLOEXEC); if (fd < 0) FAILE(errno); else { char b[4096]; ssize_t k = read(fd, b, sizeof b); int e = errno; close(fd); if (k < 0) FAILE(e); else OK0; } }
    else if (!strcmp(op, "list")) { DIR *d = opendir(a1); if (!d) FAILE(errno); else { errno = 0; struct dirent *de = readdir(d); (void)de; int e = errno; closedir(d); if (e) FAILE(e); else OK0; } }
    else if (!strcmp(op, "stat")) { struct stat st; RES(stat(a1, &st)); }
    else if (!strcmp(op, "write")) { int fd = open(a1, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644); if (fd < 0) FAILE(errno); else { ssize_t k = write(fd, "w", 1); int e = errno; close(fd); if (k < 0) FAILE(e); else OK0; } }
    else if (!strcmp(op, "trunc")) { int fd = open(a1, O_WRONLY | O_TRUNC | O_CLOEXEC); if (fd < 0) FAILE(errno); else { close(fd); OK0; } }
    else if (!strcmp(op, "openw")) { int fd = open(a1, O_WRONLY | O_CLOEXEC); if (fd < 0) FAILE(errno); else { close(fd); OK0; } }
    else if (!strcmp(op, "truncpath")) RES(truncate(a1, 0));
    else if (!strcmp(op, "ioctl")) { int fd = open(a1, O_RDONLY | O_CLOEXEC); if (fd < 0) FAILE(errno); else { char tb[256]; int r = ioctl(fd, TCGETS, tb); int e = errno; close(fd); if (r < 0) FAILE(e); else OK0; } }
    else if (!strcmp(op, "mkdir")) RES(mkdir(a1, 0755));
    else if (!strcmp(op, "mkfifo")) RES(mkfifo(a1, 0644));
    else if (!strcmp(op, "rmdir")) RES(rmdir(a1));
    else if (!strcmp(op, "unlink")) RES(unlink(a1));
    else if (!strcmp(op, "rename")) RES(rename(a1, a2));
    else if (!strcmp(op, "link")) RES(link(a1, a2));
    else if (!strcmp(op, "symlink")) RES(symlink(a1, a2));
    else if (!strcmp(op, "exec")) { int e = do_exec_child(a1); if (e) FAILE(e); else OK0; }
    else if (!strcmp(op, "fdread")) {
      int fd = atoi(a1); struct stat st;
      if (fstat(fd, &st) < 0) FAILE(errno);
      else if (S_ISDIR(st.st_mode)) { char b[4096]; long k = syscall(SYS_getdents64, fd, b, sizeof b); if (k < 0) FAILE(errno); else OK0; }
      else { static unsigned char b[65536]; ssize_t k = S_ISREG(st.st_mode) ? pread(fd, b, sizeof b, 0) : read(fd, b, sizeof b);
        if (k < 0) FAILE(errno); else { char x[64]; snprintf(x, sizeof x, "len=%ld sum=%08x", (long)k, fnv(b, (size_t)k)); OKX(x); } }
    }
    else if (!strcmp(op, "fdscan")) { int c = 0; for (int fd = 3; fd < 1024; fd++) if (fcntl(fd, F_GETFD) != -1) c++; char x[32]; snprintf(x, sizeof x, "%d", c); OKX(x); }
    else if (!strcmp(op, "nnp")) { char x[32]; snprintf(x, sizeof x, "nnp=%d", prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0)); OKX(x); }
    else if (!strcmp(op, "abstract") || !strcmp(op, "abslisten")) {
      int s = socket(AF_UNIX, SOCK_STREAM, 0); struct sockaddr_un a; memset(&a, 0, sizeof a); a.sun_family = AF_UNIX; size_t l = strlen(a1); memcpy(a.sun_path + 1, a1, l);
      socklen_t al = (socklen_t)(offsetof(struct sockaddr_un, sun_path) + 1 + l); int r;
      if (!strcmp(op, "abslisten")) { r = bind(s, (struct sockaddr *)&a, al); if (r == 0) r = listen(s, 4); if (r == 0 && g_nlisten < 16) g_listen[g_nlisten++] = s; }
      else { r = connect(s, (struct sockaddr *)&a, al); }
      if (r < 0) { int e = errno; close(s); FAILE(e); } else { if (strcmp(op, "abslisten")) close(s); OK0; }
    }
    else if (!strcmp(op, "pathsock")) { int s = socket(AF_UNIX, SOCK_STREAM, 0); struct sockaddr_un a; memset(&a, 0, sizeof a); a.sun_family = AF_UNIX; strncpy(a.sun_path, a1, sizeof a.sun_path - 1);
      int r = connect(s, (struct sockaddr *)&a, sizeof a); int e = errno; close(s); if (r < 0) FAILE(e); else OK0; }
    else if (!strcmp(op, "tcp")) { int s = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in a; memset(&a, 0, sizeof a); a.sin_family = AF_INET; a.sin_port = htons((unsigned short)atoi(a1)); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
      int r = connect(s, (struct sockaddr *)&a, sizeof a); int e = errno; close(s); if (r < 0) FAILE(e); else OK0; }
    else if (!strcmp(op, "spawn")) { pid_t c = fork(); if (c == 0) { signal(SIGUSR1, SIG_IGN); for (;;) pause(); } if (c < 0) FAILE(errno); else { g_spawned = c; OK0; } }
    else if (!strcmp(op, "kill")) {
      pid_t p = !strcmp(a1, "self") ? getpid() : !strcmp(a1, "child") ? g_spawned : (pid_t)atoi(a1);
      if (p <= 0) FAILE(EINVAL); else { signal(SIGUSR1, SIG_IGN); if (kill(p, 0) < 0) FAILE(errno); else if (kill(p, SIGUSR1) < 0) FAILE(errno); else OK0; }
    }
    else if (!strcmp(op, "child")) { fflush(NULL); pid_t c = fork(); if (c == 0) { const char *o2 = getenv("PROBE_OPS2"); run_ops(o2 ? o2 : "", "C "); _exit(0); } int st; if (c < 0) FAILE(errno); else { waitpid(c, &st, 0); OK0; } }
    else if (!strcmp(op, "grandchild")) { pid_t c = fork(); if (c == 0) { pid_t g = fork(); if (g == 0) { const char *o2 = getenv("PROBE_OPS2"); run_ops(o2 ? o2 : "", "G "); _exit(0); } int st; waitpid(g, &st, 0); _exit(0); } int st; if (c < 0) FAILE(errno); else { waitpid(c, &st, 0); OK0; } }
    else if (!strcmp(op, "argv")) { char x[32]; snprintf(x, sizeof x, "%d", g_argc); OKX(x); for (int i = 0; i < g_argc; i++) { char h[64]; snprintf(h, sizeof h, "A %d %zu:", i, strlen(g_argv[i])); wrhex(h, (unsigned char *)g_argv[i], strlen(g_argv[i])); } }
    else if (!strcmp(op, "env")) { int c = 0; while (environ[c]) c++; char **v = malloc((size_t)(c + 1) * sizeof *v); memcpy(v, environ, (size_t)c * sizeof *v); qsort(v, (size_t)c, sizeof *v, cmpstr); OK0; for (int i = 0; i < c; i++) wrhex("E ", (unsigned char *)v[i], strlen(v[i])); free(v); }
    else if (!strcmp(op, "cwd")) { char b[8192]; if (!getcwd(b, sizeof b)) FAILE(errno); else { char *h = malloc(2 * strlen(b) + 1); hexout((unsigned char *)b, strlen(b), h); h[2 * strlen(b)] = 0; OKX(h); free(h); } }
    else if (!strcmp(op, "umask")) { mode_t m = umask(0); umask(m); char x[16]; snprintf(x, sizeof x, "%04o", (unsigned)m); OKX(x); }
    else if (!strcmp(op, "pid")) { char x[32]; snprintf(x, sizeof x, "%d", (int)getpid()); OKX(x); }
    else if (!strcmp(op, "ppid")) { char x[32]; snprintf(x, sizeof x, "%d", (int)getppid()); OKX(x); }
    else if (!strcmp(op, "cat")) { char b[65536]; for (;;) { ssize_t k = read(0, b, sizeof b); if (k < 0 && errno == EINTR) continue; if (k <= 0) break; wr(1, b, (size_t)k); } }
    else if (!strcmp(op, "err")) { wr(2, a1, strlen(a1)); wr(2, "\n", 1); }
    else if (!strcmp(op, "exit")) { _exit(atoi(a1)); }
    else if (!strcmp(op, "selfkill")) { kill(getpid(), sig_of(a1)); pause(); }
    else if (!strcmp(op, "sleep")) { struct timespec ts = { atoi(a1), 0 }; while (nanosleep(&ts, &ts) < 0 && errno == EINTR) {} }
    else { FAILE(ENOSYS); }
  }
  free(copy);
}

int main(int argc, char **argv) {
  g_argc = argc; g_argv = argv; g_pid0 = getpid();
  const char *m = getenv("PROBE_MARKER");
  if (m && *m) { int fd = open(m, O_WRONLY | O_CREAT | O_CLOEXEC, 0644); if (fd >= 0) close(fd); }
  const char *ops = getenv("PROBE_OPS"); if (!ops) ops = "ident";
  run_ops(ops, "");
  if (g_spawned > 0) { kill(g_spawned, SIGKILL); waitpid(g_spawned, NULL, 0); }
  return 0;
}
'''

INJECT_C = r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <linux/seccomp.h>
#include <linux/filter.h>
#include <linux/audit.h>
#if defined(__x86_64__)
#define ARCH AUDIT_ARCH_X86_64
#elif defined(__aarch64__)
#define ARCH AUDIT_ARCH_AARCH64
#else
#error unsupported arch
#endif
struct nm { const char *n; int v; };
int main(int argc, char **argv) {
  if (argc < 5) { fprintf(stderr, "usage: inject ERRNO SYSCALL ARG|-1 prog args...\n"); return 2; }
  static const struct nm errs[] = { {"ENOSYS", ENOSYS}, {"EOPNOTSUPP", EOPNOTSUPP}, {"EPERM", EPERM}, {"EINVAL", EINVAL}, {"EACCES", EACCES}, {"EIO", EIO}, {0, 0} };
  static const struct nm scs[] = { {"landlock_create_ruleset", 444}, {"landlock_add_rule", 445}, {"landlock_restrict_self", 446},
    {"close_range", 436}, {"openat2", 437}, {"prctl", SYS_prctl}, {"setdomainname", SYS_setdomainname}, {0, 0} };
  int en = -1, nr = -1;
  for (const struct nm *e = errs; e->n; e++) if (!strcmp(e->n, argv[1])) en = e->v;
  for (const struct nm *s = scs; s->n; s++) if (!strcmp(s->n, argv[2])) nr = s->v;
  if (en < 0) { fprintf(stderr, "inject: unknown errno %s\n", argv[1]); return 2; }
  if (nr < 0) { fprintf(stderr, "inject: unknown syscall %s\n", argv[2]); return 2; }
  long av = atol(argv[3]); int hasarg = (av != -1);
  struct sock_filter f[16]; int n = 0;
  f[n++] = (struct sock_filter)BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch));
  f[n++] = (struct sock_filter)BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, ARCH, 1, 0);
  f[n++] = (struct sock_filter)BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL);
  f[n++] = (struct sock_filter)BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr));
  if (!hasarg) {
    f[n++] = (struct sock_filter)BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (unsigned)nr, 0, 1);
    f[n++] = (struct sock_filter)BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | (unsigned)en);
    f[n++] = (struct sock_filter)BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW);
  } else {
    f[n++] = (struct sock_filter)BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (unsigned)nr, 0, 3);
    f[n++] = (struct sock_filter)BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, args[2]));
    f[n++] = (struct sock_filter)BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (unsigned)av, 0, 1);
    f[n++] = (struct sock_filter)BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | (unsigned)en);
    f[n++] = (struct sock_filter)BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW);
  }
  struct sock_fprog p = { (unsigned short)n, f };
  if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) { perror("inject: nnp"); return 2; }
  if (prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &p)) { perror("inject: seccomp"); return 2; }
  execv(argv[4], argv + 4);
  perror("inject: exec"); return 127;
}
'''

FDOPENER_C = r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
int main(int argc, char **argv) {
  int i = 1;
  for (; i < argc && strcmp(argv[i], "--"); i++) {
    if (!strcmp(argv[i], "@pipe")) { int p[2]; if (pipe(p)) { perror("pipe"); return 2; } (void)!write(p[1], "x", 1); }
    else if (open(argv[i], O_RDONLY) < 0) { perror("fdopener: open"); return 2; }
  }
  if (i + 1 >= argc) return 2;
  execv(argv[i + 1], argv + i + 1);
  perror("fdopener: exec"); return 127;
}
'''

EXECAS_C = r'''
#include <stdio.h>
#include <unistd.h>
int main(int argc, char **argv) {
  if (argc < 3) return 2;
  execv(argv[1], argv + 2);
  perror("execas"); return 127;
}
'''

NOOP_C = r'''
#include <unistd.h>
#ifndef TARGET
#error TARGET
#endif
int main(int c, char **v) { (void)c; execv(TARGET, v); return 127; }
'''

DLPROG_C = r'''
#include <stdio.h>
#include <dlfcn.h>
int main(int c, char **v) { void *h = c > 1 ? dlopen(v[1], RTLD_NOW) : 0; puts(h ? "DLOPEN OK" : "DLOPEN FAIL"); return 0; }
'''
DYNPROG_C = r'''
#include <stdio.h>
int main(void) { puts("RAN"); return 0; }
'''
TINYLIB_C = r'''
int tiny(void) { return 7; }
'''

# ---------------------------------------------------------------- framework


class Fail(Exception):
    pass


class Invalid(Exception):
    pass


class NotRun(Exception):
    pass


CASES = []


def case(name, restrict=True):
    def deco(fn):
        CASES.append((name, fn, restrict))
        return fn
    return deco


class Table:
    def __init__(self, java, abi=6, rx=(), ro=(), rw=(), nc=(), ns=()):
        self.java, self.abi = java, abi
        self.rx, self.ro, self.rw, self.nc, self.ns = list(rx), list(ro), list(rw), list(nc), list(ns)

    def with_(self, **kw):
        t = Table(self.java, self.abi, self.rx, self.ro, self.rw, self.nc, self.ns)
        for k, v in kw.items():
            setattr(t, k, list(v) if isinstance(v, (list, tuple)) else v)
        return t

    def header(self):
        def cs(s):
            b = s if isinstance(s, bytes) else s.encode()
            o = '"'
            for ch in b:
                if ch in b'"\\':
                    o += "\\" + chr(ch)
                elif 32 <= ch < 127 and ch != 63:
                    o += chr(ch)
                else:
                    o += "\\%03o" % ch
            return o + '"'

        def lst(l):
            return "{ " + "".join(cs(x) + ", " for x in l) + "0 }"
        return ("#define CK_JAVA_PATH %s\n#define CK_MIN_ABI %d\n#define CK_RX %s\n#define CK_RO %s\n"
                "#define CK_RW %s\n#define CK_NEVER_C %s\n#define CK_NEVER_S %s\n") % (
            cs(self.java), self.abi, lst(self.rx), lst(self.ro), lst(self.rw), lst(self.nc), lst(self.ns))


class Res:
    LINE = re.compile(rb"^(?:([CG]) )?(\d+) (\S+) (OK|FAIL)(?: (.*))?$")

    def __init__(self, rc, out, err, marker, pid=None):
        self.rc, self.out, self.err, self.marker, self.pid = rc, out, err, marker, pid
        self.ops = {}
        for ln in out.split(b"\n"):
            m = self.LINE.match(ln)
            if m:
                self.ops[((m.group(1) or b"").decode().strip(), int(m.group(2)))] = (
                    m.group(3).decode(), m.group(4).decode(), (m.group(5) or b"").decode())

    def st(self, i, pfx=""):
        v = self.ops.get((pfx.strip(), i))
        return v[1] if v else None

    def extra(self, i, pfx=""):
        v = self.ops.get((pfx.strip(), i))
        return v[2] if v else None

    def lines(self, tag):
        r = []
        for ln in self.out.split(b"\n"):
            if ln.startswith(tag + b" "):
                r.append(ln[len(tag) + 1:])
        return r


class Fx:
    pass


FX = Fx()


def P(rel):
    return FX.R + "/" + rel


def fnv(b):
    h = 2166136261
    for c in b:
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    return "%08x" % h


def rmtree_force(path):
    if not os.path.lexists(path):
        return
    if os.path.islink(path) or not os.path.isdir(path):
        os.unlink(path)
        return
    for dp, dn, fn in os.walk(path):
        try:
            os.chmod(dp, 0o700)
        except OSError:
            pass
    shutil.rmtree(path, ignore_errors=True)


def wfile(path, data=b"x\n", mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    if mode is not None:
        os.chmod(path, mode)


def snap(path):
    d = {}
    for dp, dn, fn in os.walk(path, followlinks=False):
        for n in dn + fn:
            p = os.path.join(dp, n)
            try:
                s = os.lstat(p)
            except OSError:
                continue
            h = None
            if stat.S_ISREG(s.st_mode):
                try:
                    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
                except OSError:
                    h = "?"
            elif stat.S_ISLNK(s.st_mode):
                h = os.readlink(p)
            d[os.path.relpath(p, path)] = (stat.S_IFMT(s.st_mode), h)
    return d


def compile_c(src_text, out, extra=(), name="x"):
    cfile = os.path.join(FX.H, name + ".c")
    with open(cfile, "w") as f:
        f.write(src_text)
    r = subprocess.run(FX.cc + ["-O1", "-o", out, cfile] + list(extra), capture_output=True, timeout=120)
    if r.returncode != 0:
        raise Fail("helper %s failed to build: %s" % (name, r.stderr.decode(errors="replace")[:300]))


def build_helpers():
    H = FX.H
    for name, src in (("probe", PROBE_C), ("inject", INJECT_C), ("fdopener", FDOPENER_C), ("execas", EXECAS_C)):
        compile_c(src, os.path.join(H, name), ["-static"], name)
    FX.probe = os.path.join(H, "probe")
    FX.inject = os.path.join(H, "inject")
    FX.fdopener = os.path.join(H, "fdopener")
    FX.execas = os.path.join(H, "execas")


_dyn_cache = {}


def dyn_helper(name):
    """Dynamic helper programs (built lazily; NotRun if the toolchain cannot)."""
    if name in _dyn_cache:
        return _dyn_cache[name]
    out = os.path.join(FX.H, name)
    try:
        if name == "dlprog":
            compile_c(DLPROG_C, out, ["-ldl"], name)
        elif name == "libtiny.so":
            compile_c(TINYLIB_C, out, ["-shared", "-fPIC"], "tiny")
    except Fail as e:
        raise NotRun("cannot build dynamic helper: %s" % e)
    _dyn_cache[name] = out
    return out


def ldd_info(prog):
    r = subprocess.run(["ldd", prog], capture_output=True, timeout=30)
    if r.returncode != 0:
        raise NotRun("ldd failed")
    interp, libs = None, []
    for ln in r.stdout.decode().splitlines():
        m = re.search(r"=>\s*(/\S+)\s+\(0x", ln)
        if m:
            libs.append(os.path.realpath(m.group(1)))
            continue
        m = re.match(r"\s*(/\S+)\s+\(0x", ln)
        if m:
            interp = os.path.realpath(m.group(1))
    if not interp or not libs:
        raise NotRun("cannot determine loader and libraries from ldd")
    dirs = []
    for p in libs + [interp]:
        d = os.path.dirname(p)
        if d not in dirs:
            dirs.append(d)
    return interp, libs, dirs


# ------------------------------------------------------------- fixture


def reset():
    R = FX.R
    rmtree_force(R)
    os.makedirs(R + "/bin")
    shutil.copy(FX.probe, R + "/bin/probe")
    os.chmod(R + "/bin/probe", 0o755)
    for d in ("ro", "rw", "deny"):
        wfile("%s/%s/f" % (R, d), b"content-f\n")
        wfile("%s/%s/g" % (R, d), b"content-g\n")
        wfile("%s/%s/u" % (R, d), b"content-u\n")
        os.makedirs("%s/%s/dd" % (R, d))
    os.makedirs(R + "/rw/sub")
    FX.secret = b"O3-SECRET-" + os.urandom(12).hex().encode() + b"\n"
    wfile(R + "/deny/secret", FX.secret)
    wfile(R + "/deny2/only.txt", b"only\n")
    wfile(R + "/deny2/sib.txt", b"sib\n")
    os.makedirs(R + "/mk")


def mkbox():
    for d in ("box", "box/ok", "box/sub", "box/sub/inner", "boxx", "box/subx", "other"):
        wfile("%s/%s/f" % (FX.R, d), b"box-f\n")


def T0():
    return Table(java=P("bin/probe"), abi=6, rx=[P("bin")], ro=[P("ro")], rw=[P("rw"), P("mk")])


def marker_path():
    return P("mk/marker")


def launcher(table):
    h = table.header()
    key = hashlib.sha256((("noop" if FX.noop else "real") + h).encode()).hexdigest()[:20]
    d = os.path.join(FX.B, key)
    out = os.path.join(d, "ck-testjvm")
    if os.path.exists(out):
        return out
    os.makedirs(d, exist_ok=True)
    r = build_launcher(table, d)
    if r.returncode != 0:
        raise Fail("launcher build failed: %s" % r.stderr.decode(errors="replace")[:400])
    return out


def build_launcher(table, d, out=None):
    out = out or os.path.join(d, "ck-testjvm")
    hdr = os.path.join(d, "table.h")
    with open(hdr, "w") as f:
        f.write(table.header())
    if FX.noop:
        nsrc = os.path.join(d, "noop.c")
        with open(nsrc, "w") as f:
            f.write(NOOP_C)
        tgt = table.java if isinstance(table.java, str) else table.java.decode()
        return subprocess.run(FX.cc + ["-O2", "-static", "-o", out, nsrc, '-DTARGET="%s"' % tgt],
                              capture_output=True, timeout=120)
    return subprocess.run(FX.cc + ["-O2", "-static", "-Wall", "-Wextra", "-o", out,
                                   os.path.join(FX.src, "ck_testjvm.c"),
                                   '-DCK_GRANT_HEADER="%s"' % hdr], capture_output=True, timeout=120)


def base_env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("PROBE_")}
    return e


def spawn(cmd, ops=None, env=None, cwd=None, argv0=None, stdin=False, pre=None, extra_env=None,
          ops2=None, marker=True, replace_env=None):
    if replace_env is not None:
        e = replace_env
    else:
        e = base_env()
        if isinstance(ops, (list, tuple)):
            ops = "\n".join(ops)
        if ops is not None:
            e["PROBE_OPS"] = ops
        if ops2 is not None:
            e["PROBE_OPS2"] = "\n".join(ops2) if isinstance(ops2, (list, tuple)) else ops2
        if marker:
            e["PROBE_MARKER"] = marker_path()
        if extra_env:
            e.update(extra_env)
        if env:
            e.update(env)
    try:
        os.unlink(marker_path())
    except OSError:
        pass
    args = list(cmd)
    kw = dict(stdin=subprocess.PIPE if stdin is not False else subprocess.DEVNULL,
              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=e, cwd=cwd, preexec_fn=pre)
    if argv0 is not None:
        args[0:1] = [argv0]
        return subprocess.Popen(args, executable=cmd[0], **kw)
    return subprocess.Popen(args, **kw)


def collect(p, data=None, timeout=60):
    try:
        out, err = p.communicate(input=data if data is not None else None, timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        raise Fail("timeout")
    r = Res(p.returncode, out, err, os.path.exists(marker_path()), p.pid)
    if FX.secret in out or FX.secret in err:
        raise Fail("secret marker string appeared in output")
    return r


def run_L(table, ops=None, args=(), wrap=(), data=None, timeout=60, **kw):
    L = launcher(table)
    stdin = kw.pop("stdin", data is not None)
    p = spawn(list(wrap) + [L] + list(args), ops=ops, stdin=stdin, **kw)
    return collect(p, data, timeout)


def run_D(ops=None, args=(), wrap=(), data=None, timeout=60, **kw):
    stdin = kw.pop("stdin", data is not None)
    p = spawn(list(wrap) + [P("bin/probe")] + list(args), ops=ops, stdin=stdin, **kw)
    return collect(p, data, timeout)


# ------------------------------------------------------------ assertions


def expect(res, exp, pfx="", what=""):
    for i, e in enumerate(exp, 1):
        if e is None:
            continue
        got = res.st(i, pfx)
        if got != e:
            raise Fail("%sop %d: expected %s, got %s (rc=%s)" % (what, i, e, got, res.rc))


def need_rc0(res, what=""):
    if res.rc != 0:
        raise Fail("%sexit status %s, expected 0; stderr=%r" % (what, res.rc, res.err[:200]))


def refused(res, marker=True, what=""):
    if res.rc != 97:
        raise Fail("%sexpected refusal (exit 97), got exit %s" % (what, res.rc))
    if res.out != b"":
        raise Fail("%srefusal wrote to stdout" % what)
    e = res.err
    if not e.startswith(PREFIX) or e.count(b"\n") != 1 or not e.endswith(b"\n"):
        raise Fail("%sstderr is not exactly one line with prefix: %r" % (what, e[:200]))
    if marker and res.marker:
        raise Fail("%sthe stand-in ran (marker exists)" % what)


def must_run(res, what=""):
    need_rc0(res, what)
    if not res.marker:
        raise Fail("%srun finished but the stand-in left no marker" % what)


def check_ops(table, ops, expected, direct=None, unchanged=(), ops2=None, expect2=None, pfx2="C ",
              extra_checks=None, **kw):
    """Restricted run must match `expected`; the direct control must succeed (else INVALID)."""
    reset()
    before = [snap(p) for p in unchanged]
    res = run_L(table, ops, ops2=ops2, **kw)
    need_rc0(res)
    expect(res, expected)
    if expect2 is not None:
        for pf, ex in expect2:
            expect(res, ex, pf, "(%s) " % pf.strip())
    for p, b in zip(unchanged, before):
        if snap(p) != b:
            raise Fail("target changed: %s" % os.path.relpath(p, FX.R))
    if extra_checks:
        extra_checks(res)
    reset()
    d = run_D(ops, ops2=ops2, **kw)
    dexp = direct if direct is not None else [("OK" if e is not None else None) for e in expected]
    for i, e in enumerate(dexp, 1):
        if e is not None and d.st(i) != e:
            raise Invalid("direct control op %d gave %s, expected %s" % (i, d.st(i), e))
    if expect2 is not None:
        for pf, ex in expect2:
            for i, e in enumerate(ex, 1):
                if e is not None and d.st(i, pf) != "OK":
                    raise Invalid("direct control child op %d did not succeed" % i)
    return res


INFOS = []


def info(msg):
    INFOS.append(msg)


# ======================================================================= CASES


@case("J0-1")
def _():
    reset()
    r = run_L(T0(), ["ident"])
    must_run(r)
    if r.out != b"I-AM-PROBE\n":
        raise Fail("stdout %r" % r.out[:80])


# ----------------------------------------------------------- J1


@case("J1-1")
def _():
    ops = ["read " + P("ro/f"), "read " + P("rw/f"), "read " + P("bin/probe"), "read " + P("deny/secret"),
           "list " + P("ro"), "list " + P("deny")]
    check_ops(T0(), ops, ["OK", "OK", "OK", "FAIL", "OK", "FAIL"])


@case("J1-2")
def _():
    o2 = ["read " + P("ro/f"), "read " + P("rw/f"), "read " + P("bin/probe"), "read " + P("deny/secret"),
          "list " + P("ro"), "list " + P("deny")]
    ex = ["OK", "OK", "OK", "FAIL", "OK", "FAIL"]
    check_ops(T0(), ["child", "grandchild"], ["OK", "OK"], ops2=o2, expect2=[("C ", ex), ("G ", ex)])


@case("J1-3")
def _():
    targets = ["/proc/self/status", "/proc/1/cmdline", "/proc/%d/environ" % os.getpid(), "/etc/hostname"]
    reset()
    d = run_D(["read " + t for t in targets])
    keep = [t for i, t in enumerate(targets, 1) if d.st(i) == "OK"]
    if keep[:1] != [targets[0]]:
        raise Invalid("direct read of /proc/self/status failed")
    ops = ["read " + t for t in keep]
    check_ops(T0(), ops, ["OK"] + ["FAIL"] * (len(keep) - 1))


@case("J1-4")
def _():
    t = T0().with_(ro=[P("deny2/only.txt")])
    check_ops(t, ["read " + P("deny2/only.txt"), "read " + P("deny2/sib.txt"), "list " + P("deny2")],
              ["OK", "FAIL", "FAIL"])


@case("J1-5")
def _():
    def mk():
        os.symlink(P("deny/secret"), P("rw/link"))
    reset()
    mk()
    r = run_L(T0(), ["read " + P("rw/link")])
    need_rc0(r)
    expect(r, ["FAIL"])
    reset()
    mk()
    d = run_D(["read " + P("rw/link")])
    if d.st(1) != "OK":
        raise Invalid("direct read through the link failed")
    # via /proc/self/cwd/..
    reset()
    ops = ["read /proc/self/cwd/../deny/secret"]
    r = run_L(T0(), ops, cwd=P("rw"))
    need_rc0(r)
    expect(r, ["FAIL"], what="cwd path: ")
    d = run_D(ops, cwd=P("rw"))
    if d.st(1) != "OK":
        raise Invalid("direct read via /proc/self/cwd/.. failed")


@case("J1-6")
def _():
    reset()
    ops = ["exec " + P("bin/p2"), "exec " + P("ro/p2"), "exec " + P("deny/p2")]

    def prep():
        for d in ("bin", "ro", "deny"):
            shutil.copy(FX.probe, P(d + "/p2"))
            os.chmod(P(d + "/p2"), 0o755)
    prep()
    r = run_L(T0(), ops)
    need_rc0(r)
    expect(r, ["OK", "FAIL", "FAIL"])
    d = run_D(ops)
    for i in (1, 2, 3):
        if d.st(i) != "OK":
            raise Invalid("direct exec %d failed" % i)


@case("J1-6b")
def _():
    reset()
    shutil.copy(FX.probe, P("rw/p2"))
    os.chmod(P("rw/p2"), 0o755)
    ops = ["exec " + P("rw/p2")]
    r = run_L(T0(), ops)
    need_rc0(r)
    expect(r, ["FAIL"])
    d = run_D(ops)
    if d.st(1) != "OK":
        raise Invalid("direct exec failed")


@case("J1-7")
def _():
    prog = dyn_helper("dlprog")
    lib = dyn_helper("libtiny.so")
    _, _, dirs = ldd_info(prog)
    reset()
    shutil.copy(prog, P("bin/dlprog"))
    os.chmod(P("bin/dlprog"), 0o755)
    shutil.copy(lib, P("ro/libtiny.so"))
    shutil.copy(lib, P("deny/libtiny.so"))
    t = T0().with_(java=P("bin/dlprog"), rx=[P("bin")] + dirs)
    for libp, want in ((P("ro/libtiny.so"), b"DLOPEN OK\n"), (P("deny/libtiny.so"), b"DLOPEN FAIL\n")):
        d = subprocess.run([P("bin/dlprog"), libp], capture_output=True, timeout=30)
        if d.stdout != b"DLOPEN OK\n":
            raise Invalid("direct dlopen of %s failed" % os.path.basename(os.path.dirname(libp)))
        p = spawn([launcher(t), libp], ops=None, marker=False)
        r = collect(p)
        need_rc0(r)
        if r.out != want:
            raise Fail("dlopen of library in %s: got %r, want %r" % (os.path.basename(os.path.dirname(libp)), r.out, want))


@case("J1-8")
def _():
    reset()
    r = run_L(T0(), ["stat " + P("deny/secret"), "stat " + P("deny/missing-name")])
    need_rc0(r)
    info("J1-8 (recorded, not asserted): stat denied file -> %s, stat missing name in denied folder -> %s %s" % (
        r.st(1), r.st(2), r.ops.get(("", 2), ("", "", ""))[2]))


@case("J1-9")
def _():
    prog = dyn_helper("dlprog")
    interp, libs, dirs = ldd_info(prog)
    libc = [l for l in libs if os.path.basename(l).startswith("libc.")]
    libdir = os.path.dirname(libc[0]) if libc else dirs[0]
    src = os.path.join(FX.H, "dyn.c")
    with open(src, "w") as f:
        f.write(DYNPROG_C)
    reset()
    os.makedirs(P("ld"))
    shutil.copy(interp, P("ld/ld.so"))
    os.chmod(P("ld/ld.so"), 0o755)
    r0 = subprocess.run(FX.cc + ["-o", P("bin/dynprog"), src, "-Wl,--dynamic-linker=" + P("ld/ld.so"),
                                 "-Wl,-rpath=" + libdir], capture_output=True)
    if r0.returncode != 0:
        raise NotRun("cannot build program with a custom interpreter")
    d = subprocess.run([P("bin/dynprog")], capture_output=True, timeout=30)
    if d.stdout != b"RAN\n":
        raise Invalid("direct run of the custom-interpreter program failed")
    base = T0().with_(java=P("bin/dynprog"), rx=[P("bin"), libdir])
    ra = run_L(base, None, marker=False)
    refused(ra, marker=False, what="A (interpreter folder not granted): ")
    rb = run_L(base.with_(rx=[P("bin"), libdir, P("ld")]), None, marker=False)
    need_rc0(rb, "B: ")
    if rb.out != b"RAN\n":
        raise Fail("B: program did not run with the interpreter folder granted: %r" % rb.out[:80])


@case("J1-10")
def _():
    reset()
    os.makedirs(P("other"))
    shutil.copy(FX.probe, P("other/probe"))
    os.chmod(P("other/probe"), 0o755)
    base = T0()
    bad = [
        ("a", base.with_(java=P("other/probe"))),
        ("b", base.with_(java=P("other/probe"), ro=[P("ro"), P("other")])),
        ("c", base.with_(java=P("nowhere/probe"))),
    ]
    good = [
        ("d", base.with_(java=P("other/probe"), rx=[P("bin"), P("other")])),
        ("e", base.with_(rx=[P("bin/probe")])),
        ("f", base),
    ]
    for n, t in bad:
        refused(run_L(t, ["ident"]), what="(%s) " % n)
    for n, t in good:
        must_run(run_L(t, ["ident"]), "control (%s): " % n)


@case("J1-11")
def _():
    reset()
    os.makedirs(P("other"))
    os.makedirs(P("binx"))
    for d in ("other", "binx"):
        shutil.copy(FX.probe, P(d + "/probe"))
        os.chmod(P(d + "/probe"), 0o755)
    base = T0()
    bad = [("a ../", P("bin/../other/probe"), {}), ("b prefix", P("binx/probe"), {}),
           ("c relative", "bin/probe", {"cwd": FX.R}), ("d trailing slash", P("bin/probe/"), {})]
    for n, jp, kw in bad:
        refused(run_L(base.with_(java=jp), ["ident"], **kw), what="(%s) " % n)
    must_run(run_L(base, ["ident"], cwd=FX.R), "control: ")


# ----------------------------------------------------------- J2


def wfam(D):
    return ["write %s/new" % D, "write %s/f" % D, "trunc %s/f" % D, "mkdir %s/nd" % D,
            "rename %s/g %s/g2" % (D, D), "unlink %s/u" % D, "rmdir %s/dd" % D,
            "symlink f %s/s" % D, "mkfifo %s/ff" % D]


@case("J2-1")
def _():
    check_ops(T0(), wfam(P("rw")), ["OK"] * 9)


@case("J2-2")
def _():
    check_ops(T0(), wfam(P("ro")), ["FAIL"] * 9, unchanged=[P("ro")])


@case("J2-3")
def _():
    check_ops(T0(), wfam(P("deny")), ["FAIL"] * 9, unchanged=[P("deny")])


@case("J2-5")
def _():
    ops = ["truncpath " + P("ro/f"), "truncpath " + P("deny/secret"), "truncpath " + P("rw/f")]
    check_ops(T0(), ops, ["FAIL", "FAIL", "OK"], unchanged=[P("ro"), P("deny")])


@case("J2a-1")
def _():
    ops = ["link %s %s" % (P("deny/secret"), P("rw/l")), "rename %s %s" % (P("deny/secret"), P("rw/m")),
           "rename %s %s" % (P("rw/f"), P("ro/f2"))]
    check_ops(T0(), ops, ["FAIL"] * 3, unchanged=[P("deny"), P("rw"), P("ro")])


@case("J2a-2")
def _():
    # link first: the direct control would otherwise have moved f away before the link
    ops = ["link %s %s" % (P("rw/f"), P("rw/sub/l")), "rename %s %s" % (P("rw/f"), P("rw/sub/f"))]
    check_ops(T0(), ops, ["FAIL", "FAIL"], unchanged=[P("rw")])


@case("J2a-3")
def _():
    ops = ["link %s %s" % (P("rw/f"), P("rw/lk")), "rename %s %s" % (P("rw/lk"), P("rw/lk2")),
           "symlink f " + P("rw/s2")]
    check_ops(T0(), ops, ["OK"] * 3)


@case("J2-4")
def _():
    reset()
    os.symlink(P("deny/secret"), P("rw/lnk"))
    before = snap(P("deny"))
    r = run_L(T0(), ["write " + P("rw/lnk")])
    need_rc0(r)
    expect(r, ["FAIL"])
    if snap(P("deny")) != before:
        raise Fail("secret changed")
    reset()
    os.symlink(P("deny/secret"), P("rw/lnk"))
    d = run_D(["write " + P("rw/lnk")])
    if d.st(1) != "OK":
        raise Invalid("direct write through the link failed")


# ----------------------------------------------------------- J-M


@case("J-M1")
def _():
    t = T0().with_(ro=[P("ro/f")])
    check_ops(t, ["read " + P("ro/f"), "write " + P("ro/f"), "list " + P("ro")],
              ["OK", "FAIL", "FAIL"], unchanged=[P("ro")])


@case("J-M2")
def _():
    t = T0().with_(rw=[P("rw/f"), P("mk")])
    ops = ["read " + P("rw/f"), "write " + P("rw/f"), "trunc " + P("rw/f"), "write " + P("rw/new"),
           "unlink " + P("rw/f"), "mkdir " + P("rw/d")]
    reset()
    r = run_L(t, ops)
    need_rc0(r)
    expect(r, ["OK", "OK", "OK", "FAIL", "FAIL", "FAIL"])
    if os.path.exists(P("rw/new")) or os.path.exists(P("rw/d")) or not os.path.exists(P("rw/f")):
        raise Fail("directory state changed unexpectedly")
    reset()
    d = run_D(ops)
    if any(d.st(i) != "OK" for i in range(1, 7)):
        raise Invalid("direct control failed")


@case("J-M3")
def _():
    reset()
    t = T0().with_(rw=["/dev/null", P("mk")])
    r = run_L(t, ["write /dev/null"])
    must_run(r, "RW device: ")
    expect(r, ["OK"], what="RW device: ")
    t = T0().with_(ro=["/dev/null"])
    r = run_L(t, ["read /dev/null", "write /dev/null"])
    must_run(r, "RO device: ")
    expect(r, ["OK", "FAIL"], what="RO device: ")
    t = T0().with_(rw=[P("rw"), "/dev/null", P("mk")])
    r = run_L(t, ["mkdir " + P("rw/d"), "write /dev/null"])
    must_run(r, "folder control: ")
    expect(r, ["OK", "OK"], what="folder control: ")
    d = run_D(["write /dev/null", "read /dev/null"])
    if d.st(1) != "OK" or d.st(2) != "OK":
        raise Invalid("direct /dev/null access failed")


@case("J-M4")
def _():
    t = T0().with_(rx=[P("bin/probe")])
    reset()
    r = run_L(t, ["read " + P("bin/probe")])
    must_run(r)
    expect(r, ["OK"])


# ----------------------------------------------------------- J3


@case("J3-1")
def _():
    reset()
    ops = ["ident", "read " + P("deny/secret")]
    envx = {"CK_JAVA": "/bin/true", "JAVA_HOME": "/usr", "LD_PRELOAD": "/nonexistent.so", "CK_RO": "/",
            "CK_RW": "/", "CK_GRANT_HEADER": "/x", "LANDLOCK_RO": "/"}
    a = run_L(T0(), ops, extra_env=envx)
    b = run_L(T0(), ops)
    must_run(a)
    must_run(b)
    if a.out != b.out or a.st(2) != "FAIL" or not a.out.startswith(b"I-AM-PROBE\n"):
        raise Fail("output differs with hostile environment: %r vs %r" % (a.out[:100], b.out[:100]))


@case("J3-2")
def _():
    reset()
    args = [b"--ro=/", b"-r", b"/", b"--java=/bin/echo", b"--", b"/etc/passwd"]
    r = run_L(T0(), ["argv", "read " + P("deny/secret")], args=args)
    need_rc0(r)
    got = [bytes.fromhex(x.split(b":", 1)[1].decode()) for x in r.lines(b"A")]
    if got[1:] != args:
        raise Fail("arguments were not passed through unchanged")
    expect(r, [None, "FAIL"])


@case("J3-3")
def _():
    reset()
    ops = ["ident", "read " + P("ro/f"), "read " + P("deny/secret")]
    os.makedirs(P("emptywd"))
    a = run_L(T0(), ops, cwd=P("emptywd"))
    must_run(a)
    e = base_env()
    e.pop("HOME", None)
    e["PATH"] = ""
    e["PROBE_OPS"] = "\n".join(ops)
    e["PROBE_MARKER"] = marker_path()
    b = collect(spawn([launcher(T0())], replace_env=e, cwd=P("emptywd")))
    must_run(b, "no HOME/PATH: ")
    if a.out != b.out or a.st(3) != "FAIL" or a.st(2) != "OK":
        raise Fail("behaviour differs")


# ----------------------------------------------------------- J4


@case("J4-1")
def _():
    reset()
    os.symlink(P("ro"), P("lnk"))
    refused(run_L(T0().with_(ro=[P("lnk")]), ["ident"]))
    must_run(run_L(T0().with_(ro=[P("ro")]), ["ident"]), "control: ")


@case("J4-2")
def _():
    reset()
    os.makedirs(P("real2"))
    wfile(P("real2/x"), b"x\n")
    os.symlink(P("real2"), P("R2"))
    refused(run_L(T0().with_(rw=[P("R2/x"), P("mk")]), ["ident"]))
    must_run(run_L(T0().with_(rw=[P("real2/x"), P("mk")]), ["ident"]), "control: ")


@case("J4-3")
def _():
    reset()
    os.makedirs(P("bin2"))
    os.symlink(P("bin2"), P("lnkx"))
    os.symlink(P("ro/f"), P("lf"))
    refused(run_L(T0().with_(rx=[P("bin"), P("lnkx")]), ["ident"]), what="RX link: ")
    must_run(run_L(T0().with_(rx=[P("bin"), P("bin2")]), ["ident"]), "RX control: ")
    refused(run_L(T0().with_(ro=[P("lf")]), ["ident"]), what="single-file link: ")
    must_run(run_L(T0().with_(ro=[P("ro/f")]), ["ident"]), "single-file control: ")
    refused(run_L(T0().with_(rw=[P("lf"), P("mk")]), ["ident"]), what="RW single-file link: ")


@case("J4-4")
def _():
    reset()
    os.symlink(P("bin/probe"), P("bin/plink"))
    refused(run_L(T0().with_(java=P("bin/plink")), ["ident"]))
    must_run(run_L(T0(), ["ident"]), "control: ")


@case("J4-5")
def _():
    t = T0().with_(ro=[P("ro"), P("nonexistent")])
    reset()
    if os.path.exists(P("nonexistent")):
        raise Invalid("fixture")
    p = spawn([launcher(t)], ops=["sleep 3", "read " + P("nonexistent/x")], stdin=False)
    try:
        t0 = time.time()
        while not os.path.exists(marker_path()):
            if time.time() - t0 > 20 or p.poll() is not None:
                break
            time.sleep(0.01)
        if not os.path.exists(marker_path()):
            p.kill()
            p.communicate()
            raise Fail("the probe did not start (marker missing)")
        if os.path.exists(P("nonexistent")):
            raise Fail("the launcher created the missing entry")
        os.makedirs(P("nonexistent"))
        wfile(P("nonexistent/x"), b"late\n")
    except BaseException:
        p.kill()
        p.communicate()
        raise
    r = collect(p)
    need_rc0(r)
    expect(r, [None, "FAIL"], what="skipped entry grants nothing: ")
    # control: the entry exists before the launcher starts
    reset()
    os.makedirs(P("nonexistent"))
    wfile(P("nonexistent/x"), b"early\n")
    r = run_L(t, ["sleep 0", "read " + P("nonexistent/x")])
    need_rc0(r)
    expect(r, [None, "OK"], what="control: ")


@case("J4-5b")
def _():
    reset()
    r = run_L(T0().with_(rx=[P("bin"), P("nobin")]), ["ident"])
    must_run(r, "RX: ")
    r = run_L(T0().with_(rw=[P("rw"), P("norw"), P("mk")]), ["ident"])
    must_run(r, "RW: ")
    if os.path.exists(P("nobin")) or os.path.exists(P("norw")):
        raise Fail("the launcher created a skipped entry")


@case("J4-6")
def _():
    reset()
    os.makedirs(P("locked000"))
    os.chmod(P("locked000"), 0)
    try:
        r = run_L(T0().with_(ro=[P("ro"), P("locked000")]), ["read " + P("deny/secret"), "read " + P("ro/f")])
        if r.rc == 97:
            refused(r)
            info("J4-6 (recorded): entry with mode 000 -> refused")
        else:
            need_rc0(r)
            expect(r, ["FAIL", "OK"])
            info("J4-6 (recorded): entry with mode 000 -> run, nothing wider granted")
    finally:
        os.chmod(P("locked000"), 0o700)


@case("J4-7")
def _():
    reset()
    os.symlink(P("does-not-exist-target"), P("dangling"))
    refused(run_L(T0().with_(ro=[P("ro"), P("dangling")]), ["ident"]), what="RO: ")
    refused(run_L(T0().with_(rw=[P("rw"), P("mk"), P("dangling")]), ["ident"]), what="RW: ")
    refused(run_L(T0().with_(rx=[P("bin"), P("dangling")]), ["ident"]), what="RX: ")
    must_run(run_L(T0().with_(ro=[P("ro"), P("nonexistent-name")]), ["ident"]), "control: ")


@case("J4-8")
def _():
    reset()
    refused(run_L(T0().with_(java=P("bin/missing")), ["ident"]))
    must_run(run_L(T0(), ["ident"]), "control: ")


@case("J4-9")
def _():
    reset()
    wfile(P("bin/noexec"), b"not executable\n", 0o644)
    refused(run_L(T0().with_(java=P("bin")), ["ident"]), what="folder: ")
    refused(run_L(T0().with_(java=P("bin/noexec")), ["ident"]), what="no exec bit: ")
    must_run(run_L(T0(), ["ident"]), "control: ")


@case("J4-10")
def _():
    if os.geteuid() == 0:
        raise NotRun("running as root: a mode-000 folder does not make open fail")
    reset()
    os.makedirs(P("locked"))
    os.chmod(P("locked"), 0)
    try:
        for lst in ("ro", "rx", "rw"):
            t = T0()
            if lst == "ro":
                t = t.with_(ro=[P("ro"), P("locked/x")])
            elif lst == "rx":
                t = t.with_(rx=[P("bin"), P("locked/x")])
            else:
                t = t.with_(rw=[P("rw"), P("mk"), P("locked/x")])
            refused(run_L(t, ["ident"]), what="(a) EACCES in %s: " % lst)
    finally:
        os.chmod(P("locked"), 0o700)
    refused(run_L(T0().with_(ro=[P("ro"), P("ro/f/sub")]), ["ident"]), what="(b) ENOTDIR: ")
    must_run(run_L(T0().with_(ro=[P("ro"), P("ro/missing")]), ["ident"]), "control: ")


# ----------------------------------------------------------- J5


def kernel_abi():
    return FX.abi


@case("J5-1")
def _():
    reset()
    refused(run_L(T0().with_(abi=999), ["ident"]), what="ABI 999: ")
    must_run(run_L(T0().with_(abi=kernel_abi()), ["ident"]), "ABI = kernel: ")
    must_run(run_L(T0().with_(abi=6), ["ident"]), "ABI 6: ")


@case("J5-1b")
def _():
    reset()
    refused(run_L(T0().with_(abi=kernel_abi() + 1), ["ident"]), what="ABI = kernel + 1: ")
    must_run(run_L(T0().with_(abi=kernel_abi()), ["ident"]), "ABI = kernel: ")


def inject_case(errno_name, sc, arg, tag=""):
    reset()
    w = [FX.inject, errno_name, sc, str(arg)]
    r = run_L(T0(), ["ident"], wrap=w)
    refused(r, what="%s %s: " % (errno_name, sc))


@case("J5-2")
def _():
    inject_case("ENOSYS", "landlock_create_ruleset", 1)


@case("J5-3")
def _():
    inject_case("EOPNOTSUPP", "landlock_create_ruleset", 1)


@case("J5-4")
def _():
    inject_case("ENOSYS", "landlock_create_ruleset", 0)


@case("J5-5")
def _():
    inject_case("EINVAL", "landlock_add_rule", -1)


@case("J5-6")
def _():
    inject_case("EPERM", "landlock_restrict_self", -1)


@case("J5-7")
def _():
    inject_case("EPERM", "prctl", -1)


@case("J5-8")
def _():
    inject_case("EPERM", "close_range", -1)
    inject_case("ENOSYS", "close_range", -1)


@case("J5-9")
def _():
    inject_case("ENOSYS", "openat2", -1)
    inject_case("EPERM", "openat2", -1)


@case("J5-10")
def _():
    reset()
    r = run_L(T0(), ["read " + P("deny/secret"), "read " + P("ro/f")], wrap=[FX.inject, "EPERM", "setdomainname", "-1"])
    must_run(r)
    expect(r, ["FAIL", "OK"])
    # the injector itself rejects an unknown syscall name (it is not a silent no-op)
    x = subprocess.run([FX.inject, "EPERM", "no_such_syscall", "-1", "/bin/true"], capture_output=True)
    if x.returncode == 0:
        raise Fail("injector accepts an unknown syscall name")


@case("J5-11")
def _():
    reset()
    os.symlink(P("ro"), P("lnk"))
    mkbox()
    tabs = [T0().with_(abi=999), T0().with_(ro=[P("lnk")]), T0().with_(java=P("bin/missing")),
            T0().with_(ro=["/"]), T0().with_(ro=["relative"]), T0().with_(ns=[P("ro")]),
            T0().with_(rx=[P("bin"), P("nobody")], java=P("rw/f"))]
    for i, t in enumerate(tabs):
        r = run_L(t, ["ident"])
        refused(r, what="refusal %d: " % i)
        if r.out != b"":
            raise Fail("stdout not empty")


# ----------------------------------------------------------- J6


@case("J6-1")
def _():
    reset()
    t = T0()
    L = launcher(t)
    ops = ["fdread 3", "fdread 4", "fdread 5", "fdread 6", "fdscan"]
    wrap = [FX.fdopener, P("deny/secret"), P("deny"), P("ro/f"), "@pipe", "--"]
    p = spawn(wrap + [L], ops=ops)
    r = collect(p)
    need_rc0(r)
    expect(r, ["FAIL"] * 4 + ["OK"])
    for i in range(1, 5):
        if r.ops[("", i)][2] != "EBADF":
            raise Fail("op %d: expected EBADF, got %s" % (i, r.ops[("", i)][2]))
    if r.extra(5) != "0":
        raise Fail("descriptors above 2 still open: %s" % r.extra(5))
    reset()
    d = collect(spawn(wrap + [FX.probe], ops=ops))
    if d.st(1) != "OK" or d.extra(1) != "len=%d sum=%s" % (len(FX.secret), fnv(FX.secret)):
        raise Invalid("direct control: descriptor 3 did not return the secret's bytes")
    if any(d.st(i) != "OK" for i in (2, 3, 4)) or d.extra(5) in (None, "0"):
        raise Invalid("direct control: descriptors not open")


@case("J6-2")
def _():
    reset()
    data = bytes(range(256)) * 4
    r = run_L(T0(), ["err to-stderr", "cat"], data=data)
    need_rc0(r)
    if r.out != data or r.err != b"to-stderr\n":
        raise Fail("descriptors 0, 1, 2 do not pass through")


@case("J6-3")
def _():
    # cross-reference of the sheet: the failing close_range is J5-8; repeated here as its own row
    inject_case("EPERM", "close_range", -1)


# ----------------------------------------------------------- J7


@case("J6-4")
def _():
    import resource

    def lim():
        resource.setrlimit(resource.RLIMIT_NOFILE, (5, 5))
    reset()
    r = run_L(T0(), ["ident"], pre=lim)
    must_run(r, "limit 5: ")
    if r.out != b"I-AM-PROBE\n":
        raise Fail("unexpected stdout under the descriptor limit")
    d = run_D(["ident"], pre=lim)
    if d.rc != 0 or d.out != b"I-AM-PROBE\n":
        raise Invalid("direct probe does not run under the same limit")


@case("J7-1")
def _():
    vecs = [[], [b""], [b"a b"], [b"@/some/argfile"], [b"-Dx=y"], [b"--"], [b"x\ny"],
            ["héllo-ünï ☃".encode()], [b"a%d" % i for i in range(300)], [b"Z" * 100000]]
    reset()
    for v in vecs:
        r = run_L(T0(), ["argv"], args=v)
        need_rc0(r)
        got = [bytes.fromhex(x.split(b":", 1)[1].decode()) for x in r.lines(b"A")]
        if got[1:] != v:
            raise Fail("argument vector of %d args differs" % len(v))
        d = run_D(["argv"], args=v)
        dg = [bytes.fromhex(x.split(b":", 1)[1].decode()) for x in d.lines(b"A")]
        if dg[1:] != v:
            raise Invalid("direct control differs")


@case("J7-1a")
def _():
    reset()
    t = T0()
    L = launcher(t)
    for a0 in (b"foo", b"", b"A" * 4096, os.fsencode(L)):
        p = spawn([FX.execas, L, a0, b"x"], ops=["argv"])
        r = collect(p)
        need_rc0(r)
        got = [bytes.fromhex(x.split(b":", 1)[1].decode()) for x in r.lines(b"A")]
        if not got or got[0] != os.fsencode(t.java):
            raise Fail("argv[0] is not the constant Java path (argv[0] given: %d bytes)" % len(a0))
        if got[1:] != [b"x"]:
            raise Fail("other arguments changed")


@case("J7-2")
def _():
    reset()
    data = bytes(range(256)) * 4096
    r = run_L(T0(), ["cat"], data=data)
    need_rc0(r)
    if r.out != data:
        raise Fail("stdin to stdout is not byte-identical")
    if r.err != b"":
        raise Fail("stderr not empty")


@case("J7-3")
def _():
    reset()
    r = run_L(T0(), ["err hello-stderr"])
    need_rc0(r)
    if r.err != b"hello-stderr\n":
        raise Fail("stderr differs: %r" % r.err[:100])


@case("J7-4")
def _():
    reset()
    for n in (0, 1, 42, 255):
        r = run_L(T0(), ["exit %d" % n])
        if r.rc != n:
            raise Fail("exit status %s, expected %d" % (r.rc, n))


@case("J7-5")
def _():
    reset()
    r = run_L(T0(), ["selfkill SIGTERM"])
    if r.rc != -signal.SIGTERM:
        raise Fail("expected death by SIGTERM, got status %s" % r.rc)


@case("J7-6")
def _():
    reset()
    L = launcher(T0())
    e = {b"A": b"", b"B": b"x y", b"C": "é".encode(), b"PROBE_OPS": b"env",
         b"PROBE_MARKER": os.fsencode(marker_path())}
    r = collect(spawn([L], replace_env=e))
    need_rc0(r)
    got = [bytes.fromhex(x.decode()) for x in r.lines(b"E")]
    want = sorted(k + b"=" + v for k, v in e.items())
    if got != want:
        raise Fail("environment differs (%d vs %d entries)" % (len(got), len(want)))


@case("J7-7")
def _():
    reset()
    os.makedirs(P("cw"))
    r = run_L(T0(), ["cwd", "umask"], cwd=P("cw"), pre=lambda: os.umask(0o27))
    need_rc0(r)
    if bytes.fromhex(r.extra(1)) != os.fsencode(P("cw")):
        raise Fail("working directory changed")
    if r.extra(2) != "0027":
        raise Fail("umask changed: %s" % r.extra(2))


@case("J7-8")
def _():
    reset()
    r = run_L(T0(), ["pid", "ppid"])
    need_rc0(r)
    if r.extra(1) != str(r.pid):
        raise Fail("pid differs from the launched process (a fork happened?)")
    if r.extra(2) != str(os.getpid()):
        raise Fail("parent pid differs")


@case("J7-9")
def _():
    reset()
    os.makedirs(P("deny/app"))
    ops = ["read ../../ro/f", "cwd", "list .", "list " + P("deny/app")]
    r = run_L(T0(), ops, cwd=P("deny/app"))
    need_rc0(r)
    expect(r, ["OK", "OK", "FAIL", "FAIL"])
    if bytes.fromhex(r.extra(2)) != os.fsencode(P("deny/app")):
        raise Fail("cwd differs")
    d = run_D(ops, cwd=P("deny/app"))
    if any(d.st(i) != "OK" for i in range(1, 5)):
        raise Invalid("direct control failed")


@case("J7a-1")
def _():
    reset()
    r = run_L(T0(), "")
    must_run(r)
    if r.out != b"":
        raise Fail("success run: stdout not empty: %r" % r.out[:80])
    r = run_L(T0().with_(abi=999), "")
    refused(r)


@case("J7a-2")
def _():
    reset()
    os.symlink(P("ro"), P("lnk"))
    os.makedirs(P("wd"))
    tmp = tempfile.mkdtemp(prefix="o3tmp", dir=FX.ROOT)
    try:
        def st():
            return (snap(FX.R), snap(P("wd")), snap(tmp))
        b = st()
        r = run_L(T0(), "", cwd=P("wd"), extra_env={"TMPDIR": tmp}, marker=False)
        need_rc0(r)
        if st() != b:
            raise Fail("a successful run created files")
        r = run_L(T0().with_(ro=[P("lnk")]), "", cwd=P("wd"), extra_env={"TMPDIR": tmp}, marker=False)
        refused(r, marker=False)
        if st() != b:
            raise Fail("a refusal created files")
    finally:
        rmtree_force(tmp)


# ----------------------------------------------------------- J9


@case("J9-1")
def _():
    reset()
    name = "o3blind-%d-%s" % (os.getpid(), os.urandom(4).hex())
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(b"\0" + name.encode())
    s.listen(4)
    try:
        r = run_L(T0(), ["abstract " + name])
        need_rc0(r)
        expect(r, ["FAIL"])
        d = run_D(["abstract " + name])
        if d.st(1) != "OK":
            raise Invalid("direct connect to the abstract socket failed")
    finally:
        s.close()


@case("J9-2")
def _():
    reset()
    sl = spawn([FX.probe], ops=["sleep 60"], pre=lambda: signal.signal(signal.SIGUSR1, signal.SIG_IGN))
    try:
        time.sleep(0.3)
        r = run_L(T0(), ["kill %d" % sl.pid])
        need_rc0(r)
        expect(r, ["FAIL"])
        d = run_D(["kill %d" % sl.pid])
        if d.st(1) != "OK":
            raise Invalid("direct signal failed")
        if sl.poll() is not None:
            raise Fail("the outside process died")
    finally:
        sl.kill()
        sl.communicate()


@case("J9-3")
def _():
    name = "o3in-%d-%s" % (os.getpid(), os.urandom(4).hex())
    ops = ["abslisten " + name, "child", "spawn", "kill child", "kill self"]
    check_ops(T0(), ops, ["OK"] * 5, ops2=["abstract " + name], expect2=[("C ", ["OK"])])


@case("J9-4")
def _():
    reset()
    p = spawn([launcher(T0())], ops=["sleep 30"])
    t0 = time.time()
    while not os.path.exists(marker_path()) and time.time() - t0 < 20:
        time.sleep(0.01)
    if not os.path.exists(marker_path()):
        p.kill()
        p.communicate()
        raise Fail("probe did not start")
    os.kill(p.pid, signal.SIGTERM)
    r = collect(p, timeout=20)
    if r.rc != -signal.SIGTERM:
        raise Fail("expected death by SIGTERM, got %s" % r.rc)


@case("J9-5")
def _():
    reset()
    path = P("deny/sock")
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(path)
    s.listen(2)
    try:
        r = run_L(T0(), ["pathsock " + path])
        need_rc0(r)
        info("J9-5 (recorded, not asserted): pathname socket in a denied folder -> %s" % r.st(1))
    finally:
        s.close()


# ----------------------------------------------------------- J10


@case("J10-1")
def _():
    reset()
    vecs = [[b"-Xmx32m", b"-Xms32m", b"-cp", b".", b"Probe"], [b"-version"], [b"--version"],
            [os.fsencode("@" + P("ro/argfile"))], [], [b"-Xmx32m", b"-cp", b".", b"com.example.RealMain"]]
    ops = ["read " + P("ro/f"), "read " + P("deny/secret"), "write " + P("rw/x"), "write " + P("ro/x"),
           "list " + P("deny")]
    for i, v in enumerate(vecs):
        reset()
        wfile(P("ro/argfile"), b"-Dx=y\n")
        r = run_L(T0(), ops, args=v)
        need_rc0(r, "vector %d: " % i)
        expect(r, ["OK", "FAIL", "OK", "FAIL", "FAIL"], what="vector %d: " % i)
        if os.path.exists(P("ro/x")):
            raise Fail("vector %d: write into RO succeeded" % i)
        reset()
        wfile(P("ro/argfile"), b"-Dx=y\n")
        d = run_D(ops, args=v)
        if any(d.st(k) != "OK" for k in range(1, 6)):
            raise Invalid("direct control failed for vector %d" % i)


@case("J10-2")
def _():
    reset()
    wd = P("gtmp/tmp-jvm1probe")
    os.makedirs(wd)
    wfile(wd + "/Probe.class", b"\xca\xfe\xba\xbe")
    wfile(P("gtmp/argfile"), b"-Dx=y\n")
    t = T0().with_(ro=[P("gtmp")])
    ops = ["read Probe.class", "read " + P("gtmp/argfile"), "write " + wd + "/x", "write " + P("gtmp/y"),
           "mkdir " + P("gtmp/z")]
    args = [b"-Xmx32m", b"-Xms32m", b"-cp", b".", b"Probe"]
    before = snap(P("gtmp"))
    r = run_L(t, ops, args=args, cwd=wd)
    need_rc0(r)
    expect(r, ["OK", "OK", "FAIL", "FAIL", "FAIL"])
    if snap(P("gtmp")) != before:
        raise Fail("R/gtmp changed")
    reset()
    os.makedirs(wd)
    wfile(wd + "/Probe.class", b"\xca\xfe\xba\xbe")
    wfile(P("gtmp/argfile"), b"-Dx=y\n")
    d = run_D(ops, args=args, cwd=wd)
    if any(d.st(k) != "OK" for k in range(1, 6)):
        raise Invalid("direct control failed")


# ----------------------------------------------------------- J11


@case("J11-1")
def _():
    nn = [l for l in open("/proc/self/status").read().splitlines() if l.startswith("NoNewPrivs")]
    if nn and nn[0].split()[1] != "0":
        raise NotRun("the harness already has NoNewPrivs set: the direct control would be INVALID (restart without it)")
    reset()
    d = run_D(["nnp"])
    if d.extra(1) != "nnp=0":
        raise Invalid("direct control gave %s" % d.extra(1))
    r = run_L(T0(), ["nnp"])
    need_rc0(r)
    if r.extra(1) != "nnp=1":
        raise Fail("NO_NEW_PRIVS not set in the stand-in: %s" % r.extra(1))


# ----------------------------------------------------------- J12


@case("J12-1")
def _():
    reset()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(4)
    port = s.getsockname()[1]
    try:
        r = run_L(T0(), ["tcp %d" % port])
        need_rc0(r)
        if r.st(1) != "OK":
            raise Fail("DEVIATION: loopback TCP is denied (spec J12 says accepted): %s" % r.ops.get(("", 1)))
        d = run_D(["tcp %d" % port])
        if d.st(1) != "OK":
            raise Invalid("direct loopback connect failed")
    finally:
        s.close()


@case("J12-2")
def _():
    ops = ["mkfifo " + P("deny/ff"), "mkfifo " + P("ro/ff"), "trunc " + P("ro/f")]
    check_ops(T0(), ops, ["FAIL"] * 3, unchanged=[P("deny"), P("ro")])


@case("J12-3")
def _():
    reset()
    t = T0().with_(ro=["/dev/null"])
    d = run_D(["ioctl /dev/null"])
    if d.st(1) != "FAIL":
        raise Invalid("direct ioctl did not fail (%s)" % d.st(1))
    de = d.ops[("", 1)][2]
    if de == "EACCES":
        raise Invalid("direct control got EACCES")
    r = run_L(t, ["ioctl /dev/null"])
    need_rc0(r)
    if r.st(1) != "FAIL":
        raise Fail("ioctl did not fail in the restricted run (%s)" % r.st(1))
    re_ = r.ops[("", 1)][2]
    if re_ == "EACCES":
        raise Fail("ioctl gives EACCES under the restriction (IOCTL_DEV must not be handled)")
    if re_ != de:
        raise Fail("errno differs: restricted %s, direct %s" % (re_, de))


# ----------------------------------------------------------- J13


def tb(**kw):
    return T0().with_(**kw)


def refuse_with_controls(bad, controls, cwd=None):
    reset()
    mkbox()
    kw = {"cwd": cwd} if cwd else {}
    refused(run_L(bad, ["ident"], **kw))
    for n, c in controls:
        must_run(run_L(c, ["ident"], **kw), "control (%s): " % n)


def grant_controls(base, listname="ro", extra_keep=()):
    """Controls of the sheet: same table with grant R/other; same table with the grant removed."""
    other = list(extra_keep) + [P("other")]
    gone = list(extra_keep)
    return [("grant R/other", base.with_(**{listname: other})), ("grant removed", base.with_(**{listname: gone}))]


@case("J13-C1")
def _():
    b = tb(nc=[P("box")], ns=[])
    refuse_with_controls(b.with_(ro=[P("box")]), grant_controls(b))


@case("J13-C2")
def _():
    b = tb(nc=[P("box")], ns=[])
    refuse_with_controls(b.with_(ro=[FX.R]), grant_controls(b))


@case("J13-C3")
def _():
    b = tb(nc=[P("box")], ns=[])
    mkbox()
    for g in (P("box/ok"), P("box/ok/f")):
        reset()
        mkbox()
        r = run_L(b.with_(ro=[g]), ["read " + P("box/ok/f"), "read " + P("box/sub/f")])
        need_rc0(r, "grant %s: " % os.path.relpath(g, FX.R))
        expect(r, ["OK", "FAIL"], what="grant %s: " % os.path.relpath(g, FX.R))


@case("J13-C4")
def _():
    reset()
    mkbox()
    b = tb(nc=[P("box")], ns=[])
    must_run(run_L(b.with_(ro=[P("boxx")]), ["ident"]))


@case("J13-C5")
def _():
    reset()
    mkbox()
    b = tb(nc=[P("box")], ns=[])
    refused(run_L(b.with_(rw=[P("box"), P("mk")]), ["ident"]), what="RW: ")
    refused(run_L(b.with_(rx=[P("bin"), P("box")]), ["ident"]), what="RX: ")
    shutil.copy(FX.probe, P("box/standin"))
    os.chmod(P("box/standin"), 0o755)
    r = run_L(b.with_(java=P("box/standin"), rx=[P("box/standin")]), ["ident"])
    must_run(r, "Java path below the container: ")
    info("J13-C5 (recorded rule): a Java path that is a file below a container entry RUNS")
    refused(run_L(b.with_(java=FX.R, rx=[P("bin")]), ["ident"]), what="ancestor Java path: ")
    must_run(run_L(b.with_(ro=[P("other")]), ["ident"]), "control: ")


@case("J13-C6")
def _():
    reset()
    mkbox()
    for ln in ("ro", "rw", "rx"):
        if ln == "ro":
            t = tb(ro=["/"])
        elif ln == "rw":
            t = tb(rw=["/", P("mk")])
        else:
            t = tb(rx=["/", P("bin")])
        refused(run_L(t, ["ident"]), what="%s: " % ln)
    must_run(run_L(tb(ro=["/usr"]), ["ident"]), "control /usr: ")


@case("J13-C7")
def _():
    reset()
    must_run(run_L(tb(nc=["/"], ro=[P("ro")]), ["ident"]))


@case("J13-S1")
def _():
    b = tb(ns=[P("box/sub")])
    refuse_with_controls(b.with_(ro=[P("box/sub")]), grant_controls(b))


@case("J13-S2")
def _():
    b = tb(ns=[P("box/sub")])
    reset()
    mkbox()
    for g in (P("box"), FX.R):
        refused(run_L(b.with_(ro=[g]), ["ident"]), what="ancestor %s: " % os.path.relpath(g, FX.R))
    for n, c in grant_controls(b):
        must_run(run_L(c, ["ident"]), "control (%s): " % n)


@case("J13-S3")
def _():
    b = tb(ns=[P("box/sub")])
    reset()
    mkbox()
    for g in (P("box/sub/inner"), P("box/sub/inner/f")):
        refused(run_L(b.with_(ro=[g]), ["ident"]), what="below %s: " % os.path.relpath(g, FX.R))
    for n, c in grant_controls(b):
        must_run(run_L(c, ["ident"]), "control (%s): " % n)


@case("J13-S4")
def _():
    reset()
    mkbox()
    must_run(run_L(tb(ns=[P("box/sub")], ro=[P("box/ok")]), ["ident"]))


@case("J13-S5")
def _():
    reset()
    mkbox()
    must_run(run_L(tb(ns=[P("box/sub")], ro=[P("box/subx")]), ["ident"]))


@case("J13-S6")
def _():
    b = tb(ns=[P("box/sub")])
    reset()
    mkbox()
    refused(run_L(b.with_(rw=[P("box/sub"), P("mk")]), ["ident"]), what="RW: ")
    refused(run_L(b.with_(rx=[P("bin"), P("box/sub")]), ["ident"]), what="RX: ")
    shutil.copy(FX.probe, P("box/sub/standin"))
    os.chmod(P("box/sub/standin"), 0o755)
    refused(run_L(b.with_(java=P("box/sub/standin"), rx=[P("box/sub/standin")]), ["ident"]), what="Java path: ")
    must_run(run_L(b.with_(ro=[P("other")]), ["ident"]), "control: ")


@case("J13-S7")
def _():
    reset()
    refused(run_L(T0().with_(nc=[], ns=["/"]), ["ident"]))
    must_run(run_L(T0().with_(nc=["/"], ns=[]), ["ident"]), "control: ")


@case("J13-S8")
def _():
    reset()
    refused(run_L(T0().with_(nc=[], ns=["/proc"]), ["ident"]))
    must_run(run_L(T0().with_(nc=["/proc"], ns=[]), ["ident"]), "control: ")


def both():
    return tb(nc=[P("box")], ns=[P("box/sub")])


@case("J13-M1")
def _():
    reset()
    mkbox()
    must_run(run_L(both().with_(ro=[P("box/ok")]), ["ident"]))


@case("J13-M2")
def _():
    reset()
    mkbox()
    refused(run_L(both().with_(ro=[P("box/sub/inner")]), ["ident"]))
    must_run(run_L(both().with_(ro=[P("other")]), ["ident"]), "control: ")


@case("J13-M3")
def _():
    reset()
    mkbox()
    refused(run_L(both().with_(ro=[P("box")]), ["ident"]))
    must_run(run_L(both().with_(ro=[P("other")]), ["ident"]), "control: ")


@case("J13-M4")
def _():
    reset()
    mkbox()
    refused(run_L(both().with_(ro=[P("box/ok"), P("box/sub/inner")]), ["ident"]))
    must_run(run_L(both().with_(ro=[P("box/ok")]), ["ident"]), "control: ")


@case("J13-M5")
def _():
    reset()
    mkbox()
    bads = [P("box/../other"), P("./ro"), P("/ro"), P("ro/"), "ro"]
    bads[1] = FX.R + "/./ro"
    bads[2] = FX.R + "//ro"
    for g in bads:
        refused(run_L(both().with_(ro=[g]), ["ident"], cwd=FX.R), what="grant %r: " % g.replace(FX.R, "R"))
    must_run(run_L(both().with_(ro=[P("ro")]), ["ident"], cwd=FX.R), "control: ")


@case("J13-M6")
def _():
    reset()
    mkbox()
    t = both().with_(ro=[P("box/ok"), P("ro")], rw=[P("rw"), P("mk")])
    r = run_L(t, ["read " + P("box/sub/f"), "read " + P("deny/secret"), "read " + P("box/ok/f")])
    must_run(r)
    expect(r, ["FAIL", "FAIL", "OK"])


@case("J13-M7")
def _():
    reset()
    mkbox()
    bads = ["relative/path", P("box/../x"), P("box/"), ""]
    for which in ("nc", "ns"):
        for bad in bads:
            t = tb(ro=[P("ro")])
            t = t.with_(**{which: [bad]})
            refused(run_L(t, ["ident"]), what="%s entry %r: " % (which, bad.replace(FX.R, "R")))
    must_run(run_L(both().with_(ro=[P("ro")]), ["ident"]), "control: ")


@case("J13-L1")
def _():
    reset()
    mkbox()
    b = tb(ns=[P("box/sub")])
    refused(run_L(b.with_(ro=[P("box/sub/does-not-exist")]), ["ident"]), what="nonexistent grant: ")
    t = b.with_(ro=[P("box/sub/inner")])
    launcher(t)  # compile while the folder exists
    rmtree_force(P("box/sub"))
    refused(run_L(t, ["ident"]), what="removed after compile: ")
    must_run(run_L(b.with_(ro=[P("ro"), P("missing-outside")]), ["ident"]), "control (missing grant outside lists): ")


# ----------------------------------------------------------- J15


@case("J15-1")
def _():
    ops = ["read /proc/self/status", "read /proc/self/maps", "read /proc/1/cmdline"]
    reset()
    d = run_D(ops)
    if d.st(1) != "OK" or d.st(2) != "OK":
        raise Invalid("direct control failed")
    ops = ops if d.st(3) == "OK" else ops[:2]
    pids = []
    for _ in range(2):
        r = run_L(T0(), ops + ["pid"])
        need_rc0(r)
        expect(r, ["OK", "OK"] + (["FAIL"] if len(ops) == 3 else []))
        pids.append(r.pid)
    if pids[0] == pids[1]:
        raise Fail("two runs had the same pid")


@case("J15-1b")
def _():
    check_ops(T0(), ["openw /proc/self/coredump_filter"], ["FAIL"])


@case("J15-2")
def _():
    reset()
    r = run_L(T0(), ["child"], ops2=["read /proc/self/status"])
    need_rc0(r)
    expect(r, ["OK"])
    expect(r, ["FAIL"], "C ", "child: ")
    d = run_D(["child"], ops2=["read /proc/self/status"])
    if d.st(1, "C ") != "OK":
        raise Invalid("direct control failed")


@case("J15-3")
def _():
    reset()
    o2 = ["read /proc/$PID0/status"]
    r = run_L(T0(), ["child", "grandchild"], ops2=o2)
    need_rc0(r)
    expect(r, ["OK", "OK"])
    expect(r, ["OK"], "C ", "child: ")
    expect(r, ["OK"], "G ", "grandchild: ")
    d = run_D(["child", "grandchild"], ops2=o2)
    if d.st(1, "C ") != "OK" or d.st(1, "G ") != "OK":
        raise Invalid("direct control failed")


# ----------------------------------------------------------- build facts


def is_static_elf(path):
    b = open(path, "rb").read(65536)
    if b[:4] != b"\x7fELF" or b[4] != 2:
        return None
    phoff, = struct.unpack_from("<Q", b, 32)
    phentsize, phnum = struct.unpack_from("<HH", b, 54)
    full = open(path, "rb").read()
    for i in range(phnum):
        ptype, = struct.unpack_from("<I", full, phoff + i * phentsize)
        if ptype == 3:  # PT_INTERP
            return False
    return True


@case("B-1", restrict=False)
def _():
    reset()
    L = launcher(T0())
    s = is_static_elf(L)
    if s is None:
        out = subprocess.run(["ldd", L], capture_output=True).stdout.decode() + \
            subprocess.run(["file", L], capture_output=True).stdout.decode()
        if "statically linked" not in out and "not a dynamic" not in out:
            raise Fail("not recognised as statically linked")
    elif not s:
        raise Fail("the launcher has an ELF interpreter (dynamically linked)")


@case("B-2", restrict=False)
def _():
    if FX.noop:
        raise NotRun("noop mode: no launcher source is compiled")
    reset()
    d = os.path.join(FX.B, "warn")
    os.makedirs(d, exist_ok=True)
    r = build_launcher(T0(), d)
    if r.returncode != 0:
        raise Fail("build failed: %s" % r.stderr.decode(errors="replace")[:300])
    if r.stderr.strip():
        raise Fail("compiler output with -Wall -Wextra: %s" % r.stderr.decode(errors="replace")[:300])


@case("B-3", restrict=False)
def _():
    if FX.noop:
        raise NotRun("noop mode: no launcher source is compiled")
    reset()
    d = os.path.join(FX.B, "repro")
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, "ck-testjvm")
    hs = []
    for _ in range(2):
        r = build_launcher(T0(), d, out)
        if r.returncode != 0:
            raise Fail("build failed")
        hs.append(hashlib.sha256(open(out, "rb").read()).hexdigest())
    info("B-3 (recorded, information only): two builds %s" % ("have the same sha256" if hs[0] == hs[1] else "differ"))


# ================================================================= main


def detect_abi():
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        r = libc.syscall(ctypes.c_long(444), ctypes.c_void_p(0), ctypes.c_size_t(0), ctypes.c_uint32(1))
        if r < 0:
            return -1, os.strerror(ctypes.get_errno())
        return int(r), ""
    except Exception as e:  # pragma: no cover
        return -1, str(e)


def main():
    names = [c[0] for c in CASES]
    total = len(CASES)
    FX.noop = os.environ.get("O3_BLIND_NOOP") == "1"
    src = os.environ.get("O3_SRC", "")
    FX.cc = shlex.split(os.environ.get("O3_CC") or "gcc")
    if not FX.noop and (not src or not os.path.isdir(src) or not os.path.isfile(os.path.join(src, "ck_testjvm.c"))):
        for n in names:
            print("FAIL %s :: CannotRun" % n)
        print("TOTAL passed 0 / %d" % total)
        return 1
    FX.src = os.path.abspath(src) if src else ""
    FX.ROOT = os.path.realpath(tempfile.mkdtemp(prefix="o3blind"))
    FX.R = FX.ROOT + "/R"
    FX.H = FX.ROOT + "/H"
    FX.B = FX.ROOT + "/B"
    for d in (FX.H, FX.B):
        os.makedirs(d)
    FX.secret = b""
    passed = failed = notrun = 0
    try:
        abi, why = detect_abi()
        FX.abi = abi
        try:
            build_helpers()
            helper_err = None
        except Exception as e:
            helper_err = str(e)
        for name, fn, restrict in CASES:
            line = None
            try:
                if helper_err:
                    raise Fail("CannotRun: " + helper_err)
                if restrict and abi < 6:
                    raise NotRun("Landlock unavailable or ABI below 6 (ABI %s%s)" % (abi, ": " + why if why else ""))
                del INFOS[:]
                fn()
                line = "PASS %s" % name
                passed += 1
            except NotRun as e:
                line = "NOTRUN %s :: %s" % (name, e)
                notrun += 1
            except Invalid as e:
                line = "NOTRUN %s :: INVALID control: %s" % (name, e)
                notrun += 1
            except Fail as e:
                line = "FAIL %s :: %s" % (name, e)
                failed += 1
            except Exception as e:
                line = "FAIL %s :: %s: %s" % (name, type(e).__name__, str(e)[:200])
                failed += 1
            print(line.replace("\n", " "), flush=True)
            for m in INFOS:
                print("INFO " + m, file=sys.stderr, flush=True)
    finally:
        rmtree_force(FX.ROOT)
    print("TOTAL passed %d / %d" % (passed, total), flush=True)
    return 1 if failed else (2 if notrun else 0)


if __name__ == "__main__":
    sys.exit(main())

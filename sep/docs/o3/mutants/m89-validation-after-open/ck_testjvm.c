/*
 * ck_testjvm.c - ck-testjvm, the test-JVM launcher (O3 spec rev. 4).
 *
 * Applies one Landlock ruleset to itself, then execve()s the real java.
 * All tables are compile-time constants (J3). No arguments are examined
 * (J10). Nothing is written to stdout (J7a).
 *
 * Build: gcc -O2 -static -Wall -Wextra -o ck-testjvm ck_testjvm.c
 * Test table: -DCK_GRANT_HEADER='"/abs/table.h"'
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stddef.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <unistd.h>
#include <linux/landlock.h>
#include <linux/openat2.h>

#ifdef CK_GRANT_HEADER
#include CK_GRANT_HEADER
#else
#include "ck_grants.h"
#endif

#ifndef __NR_openat2
#define __NR_openat2 437
#endif
#ifndef __NR_close_range
#define __NR_close_range 436
#endif
#ifndef __NR_landlock_create_ruleset
#define __NR_landlock_create_ruleset 444
#endif
#ifndef __NR_landlock_add_rule
#define __NR_landlock_add_rule 445
#endif
#ifndef __NR_landlock_restrict_self
#define __NR_landlock_restrict_self 446
#endif

#define CK_EXIT_REFUSED 97

static const char *const rx_list[] = CK_RX;
static const char *const ro_list[] = CK_RO;
static const char *const rw_list[] = CK_RW;
static const char *const never_c[] = CK_NEVER_C;
static const char *const never_s[] = CK_NEVER_S;
static const char java_path[] = CK_JAVA_PATH;

enum kind { K_RX, K_RO, K_RW };

/* ---- refusal (J5, J7a): one stderr line, exit 97, nothing on stdout ---- */

static void refuse(const char *token)
{
    static const char prefix[] = "ck-testjvm: refused: ";
    size_t n = strlen(token);
    char line[128];
    size_t p = sizeof prefix - 1;

    if (n > sizeof line - p - 2)
        n = sizeof line - p - 2;
    memcpy(line, prefix, p);
    memcpy(line + p, token, n);
    p += n;
    line[p++] = '\n';
    /* one write; a failure to report cannot change the outcome */
    if (write(2, line, p) < 0) {
        /* nothing to do */
    }
    _exit(CK_EXIT_REFUSED);
}

/* ---- lexical path helpers (J13, J4; no file is touched) ---- */

/* absolute, normalised: no ".", "..", empty component, trailing slash */
static int path_ok(const char *p)
{
    const char *c;

    if (p == NULL || p[0] != '/' || strlen(p) >= PATH_MAX)
        return 0;
    if (p[1] == '\0')
        return 1; /* "/" */
    c = p + 1;
    for (;;) {
        const char *e = strchr(c, '/');
        size_t len = e ? (size_t)(e - c) : strlen(c);

        if (len == 0)
            return 0; /* empty component or trailing slash */
        if (len == 1 && c[0] == '.')
            return 0;
        if (len == 2 && c[0] == '.' && c[1] == '.')
            return 0;
        if (!e)
            break;
        c = e + 1;
    }
    return 1;
}

/* a equals b, or a lies below b (whole components) */
static int under_or_eq(const char *a, const char *b)
{
    size_t lb = strlen(b);

    if (lb == 1) /* b == "/" */
        return a[0] == '/';
    if (strncmp(a, b, lb) != 0)
        return 0;
    return a[lb] == '\0' || a[lb] == '/';
}

/* J13 for a candidate grant g (already path_ok) */
static const char *never_check(const char *g)
{
    size_t i;

    /* "/" is an implicit container entry: only a grant of "/" itself */
    if (strcmp(g, "/") == 0)
        return "never-list";
    for (i = 0; never_c[i]; i++) {
        /* refused if equal to, or an ancestor of, a container entry */
        if (under_or_eq(never_c[i], g))
            return "never-list";
    }
    for (i = 0; never_s[i]; i++) {
        /* refused if equal, ancestor, or below */
        if (under_or_eq(never_s[i], g) || under_or_eq(g, never_s[i]))
            return "never-list";
    }
    return NULL;
}

static void check_entry(const char *e)
{
    const char *why;

    if (!path_ok(e))
        refuse("bad-entry");
    why = never_check(e);
    if (why)
        refuse(why);
}

static void check_list(const char *const *l)
{
    size_t i;

    for (i = 0; l[i]; i++)
        check_entry(l[i]);
}

/* ---- syscalls ---- */

static long ll_create(const struct landlock_ruleset_attr *a, size_t sz, __u32 fl)
{
    return syscall(__NR_landlock_create_ruleset, a, sz, fl);
}

static int open_nosym(const char *path)
{
    struct open_how how;

    memset(&how, 0, sizeof how);
    how.flags = O_PATH | O_CLOEXEC; /* never O_NOFOLLOW (J4) */
    how.resolve = RESOLVE_NO_SYMLINKS;
    return (int)syscall(__NR_openat2, AT_FDCWD, path, &how, sizeof how);
}

#define FS_FILE_OK (LANDLOCK_ACCESS_FS_READ_FILE | LANDLOCK_ACCESS_FS_WRITE_FILE | \
                    LANDLOCK_ACCESS_FS_EXECUTE | LANDLOCK_ACCESS_FS_TRUNCATE)

#define FS_RO (LANDLOCK_ACCESS_FS_READ_FILE | LANDLOCK_ACCESS_FS_READ_DIR)
#define FS_RX (FS_RO | LANDLOCK_ACCESS_FS_EXECUTE)
#define FS_RW (FS_RO | LANDLOCK_ACCESS_FS_WRITE_FILE | \
               LANDLOCK_ACCESS_FS_REMOVE_DIR | LANDLOCK_ACCESS_FS_REMOVE_FILE | \
               LANDLOCK_ACCESS_FS_MAKE_CHAR | LANDLOCK_ACCESS_FS_MAKE_DIR | \
               LANDLOCK_ACCESS_FS_MAKE_REG | LANDLOCK_ACCESS_FS_MAKE_SOCK | \
               LANDLOCK_ACCESS_FS_MAKE_FIFO | LANDLOCK_ACCESS_FS_MAKE_BLOCK | \
               LANDLOCK_ACCESS_FS_MAKE_SYM | LANDLOCK_ACCESS_FS_TRUNCATE)

/* J12: handled set. REFER, IOCTL_DEV and network are NOT handled. */
#define FS_HANDLED (FS_RW | LANDLOCK_ACCESS_FS_EXECUTE)

/* step 4 helper: open, fstat, pick mask, add rule, close at once */
static void add_path_rule(int rs, const char *path, __u64 dir_mask,
                          int skip_missing)
{
    struct landlock_path_beneath_attr pb;
    struct stat st;
    int fd;
    long r;

    fd = open_nosym(path);
    if (fd < 0) {
        if (skip_missing && errno == ENOENT)
            return; /* J4: missing entry grants nothing */
        refuse("entry-open");
    }
    if (fstat(fd, &st) < 0)
        refuse("entry-stat");

    memset(&pb, 0, sizeof pb);
    pb.allowed_access = dir_mask;
    if (!S_ISDIR(st.st_mode))
        pb.allowed_access &= FS_FILE_OK; /* directory-only bits give EINVAL */
    pb.parent_fd = fd;
    r = syscall(__NR_landlock_add_rule, rs, LANDLOCK_RULE_PATH_BENEATH, &pb, 0);
    if (r < 0)
        refuse("add-rule");
    (void)close(fd); /* close_range at step 7 is the backstop */
}

static void add_list(int rs, const char *const *l, enum kind k)
{
    size_t i;
    __u64 m = (k == K_RX) ? FS_RX : (k == K_RO) ? FS_RO : FS_RW;

    for (i = 0; l[i]; i++)
        add_path_rule(rs, l[i], m, 1);
}

/* is java_path equal to, or below, an entry of CK_RX (lexical) */
static int java_covered(void)
{
    size_t i;

    for (i = 0; rx_list[i]; i++)
        if (under_or_eq(java_path, rx_list[i]))
            return 1;
    return 0;
}

int main(int argc, char **argv, char **envp)
{
    char procdir[32];
    char *nargv[2];
    char **xargv = argv;
    struct landlock_ruleset_attr attr;
    long abi;
    int rs, pid, fd;
    size_t n;
    struct stat st;

    /* step 1 */
    pid = (int)getpid();
    abi = ll_create(NULL, 0, LANDLOCK_CREATE_RULESET_VERSION);
    if (abi < 0)
        refuse("abi-query");
    if (abi < (long)CK_MIN_ABI)
        refuse("abi-too-low");

    /* step 2: lexical validation only */
    for (n = 0; never_s[n]; n++)
        if (!path_ok(never_s[n]))
            refuse("bad-never-entry");
    for (n = 0; never_c[n]; n++)
        if (!path_ok(never_c[n]))
            refuse("bad-never-entry");
    check_entry(java_path);
    check_list(rx_list);
    check_list(ro_list);
    check_list(rw_list);
    if (!java_covered())
        refuse("java-not-covered");
    {
        /* "/proc/<pid>" built by hand (no allocation, no stdio) */
        char digits[16];
        size_t d = 0, p = 0;
        unsigned v = (unsigned)pid;

        do {
            digits[d++] = (char)('0' + v % 10);
            v /= 10;
        } while (v && d < sizeof digits);
        memcpy(procdir, "/proc/", 6);
        p = 6;
        while (d)
            procdir[p++] = digits[--d];
        procdir[p] = '\0';
    }
    check_entry(procdir);

    if (path_ok(java_path)) { int tfd = open_nosym(java_path); if (tfd >= 0) (void)close(tfd); }
    /* step 3 */
    memset(&attr, 0, sizeof attr);
    attr.handled_access_fs = FS_HANDLED;
    attr.scoped = LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET | LANDLOCK_SCOPE_SIGNAL;
    rs = (int)ll_create(&attr, sizeof attr, 0);
    if (rs < 0)
        refuse("ruleset-create");

    /* step 4 (a): java path must exist and be a regular file; no rule */
    fd = open_nosym(java_path);
    if (fd < 0)
        refuse("java-open");
    if (fstat(fd, &st) < 0 || !S_ISREG(st.st_mode))
        refuse("java-not-regular");
    (void)close(fd);

    /* step 4 (b): /proc/<pid>, read + list; any error refuses */
    add_path_rule(rs, procdir, FS_RO, 0);

    /* step 4 (c) */
    add_list(rs, rx_list, K_RX);
    add_list(rs, ro_list, K_RO);
    add_list(rs, rw_list, K_RW);

    /* step 5 */
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) < 0)
        refuse("no-new-privs");

    /* step 6 */
    if (syscall(__NR_landlock_restrict_self, rs, 0) < 0)
        refuse("restrict-self");

    /* step 7: one call; also drops the ruleset descriptor */
    if (syscall(__NR_close_range, 3U, ~0U, 0U) < 0)
        refuse("close-range");

    /* step 8: argv[0] is the constant Java path (Q3) */
    if (argc >= 1 && argv[0] != NULL) {
        argv[0] = (char *)java_path;
    } else {
        nargv[0] = (char *)java_path;
        nargv[1] = NULL;
        xargv = nargv;
    }
    execve(java_path, xargv, envp);
    refuse("exec");
    return CK_EXIT_REFUSED;
}

/* Which operations does a Landlock filesystem restriction (all fs rights handled, NO grants) still allow? Also ptrace across domains. */
#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/ptrace.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <sys/xattr.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <signal.h>
#include <time.h>
#define ALLFS (LANDLOCK_ACCESS_FS_EXECUTE|LANDLOCK_ACCESS_FS_WRITE_FILE|LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR|LANDLOCK_ACCESS_FS_REMOVE_DIR|LANDLOCK_ACCESS_FS_REMOVE_FILE|LANDLOCK_ACCESS_FS_MAKE_CHAR|LANDLOCK_ACCESS_FS_MAKE_DIR|LANDLOCK_ACCESS_FS_MAKE_REG|LANDLOCK_ACCESS_FS_MAKE_SOCK|LANDLOCK_ACCESS_FS_MAKE_FIFO|LANDLOCK_ACCESS_FS_MAKE_BLOCK|LANDLOCK_ACCESS_FS_MAKE_SYM|LANDLOCK_ACCESS_FS_TRUNCATE)
static void r(const char *what, int rc) { printf("  %-34s %s\n", what, rc == 0 ? "ALLOWED" : strerror(errno)); }
int main(int argc, char **argv) {
  setvbuf(stdout, NULL, _IONBF, 0);
  const char *dir = argv[1]; char f[256]; snprintf(f, sizeof f, "%s/victim", dir);
  int fd = open(f, O_CREAT | O_WRONLY, 0644); write(fd, "x", 1); close(fd);
  pid_t outside = getpid();
  pid_t kid = fork();
  if (!kid) {
    struct landlock_ruleset_attr ra = {.handled_access_fs = ALLFS};
    int rs = syscall(SYS_landlock_create_ruleset, &ra, sizeof ra, 0);
    prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);
    if (syscall(SYS_landlock_restrict_self, rs, 0)) { perror("restrict"); _exit(2); }
    printf("restricted (all fs rights handled, no grants):\n");
    int w = open(f, O_WRONLY); printf("  %-34s %s\n", "open for write (control)", w < 0 ? strerror(errno) : "ALLOWED (!)"); if (w >= 0) close(w);
    r("chmod 0600", chmod(f, 0600));
    struct timespec ts[2] = {{1, 0}, {1, 0}}; r("utimensat", utimensat(AT_FDCWD, f, ts, 0));
    r("setxattr user.x", setxattr(f, "user.x", "1", 1, 0));
    r("chown to self (no-op)", chown(f, getuid(), getgid()));
    errno = 0; long pr = ptrace(PTRACE_ATTACH, outside, 0, 0); printf("  %-34s %s\n", "ptrace ATTACH a process outside", pr == 0 ? "ALLOWED (!)" : strerror(errno));
    _exit(0);
  }
  int st; waitpid(kid, &st, 0); return 0;
}

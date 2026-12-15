/* Landlock grant on /proc/<pid> (read file + read dir): what do a child and a grandchild see? */
#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
static void rd(const char *who, const char *p) { int fd = open(p, O_RDONLY); printf("  %-12s open %-30s %s\n", who, p, fd < 0 ? strerror(errno) : "OK"); if (fd >= 0) close(fd); }
int main(void) {
  setvbuf(stdout, NULL, _IONBF, 0);
  pid_t me = getpid(); char dir[64], path[96], self[] = "/proc/self/status";
  snprintf(dir, sizeof dir, "/proc/%d", me); snprintf(path, sizeof path, "/proc/%d/status", me);
  struct landlock_ruleset_attr ra = {.handled_access_fs = LANDLOCK_ACCESS_FS_READ_FILE | LANDLOCK_ACCESS_FS_READ_DIR};
  int rs = syscall(SYS_landlock_create_ruleset, &ra, sizeof ra, 0);
  struct landlock_path_beneath_attr pb = {.allowed_access = ra.handled_access_fs, .parent_fd = open(dir, O_PATH | O_CLOEXEC)};
  syscall(SYS_landlock_add_rule, rs, LANDLOCK_RULE_PATH_BENEATH, &pb, 0);
  prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);
  if (syscall(SYS_landlock_restrict_self, rs, 0)) { perror("restrict"); return 2; }
  printf("restricted launcher pid=%d (granted: %s)\n", me, dir);
  rd("launcher", self); rd("launcher", path);
  if (!fork()) {
    printf("child pid=%d\n", getpid()); rd("child", self); rd("child", path);
    if (!fork()) { printf("grandchild pid=%d\n", getpid()); rd("grandchild", self); rd("grandchild", path); _exit(0); }
    wait(0); _exit(0);
  }
  wait(0); return 0;
}

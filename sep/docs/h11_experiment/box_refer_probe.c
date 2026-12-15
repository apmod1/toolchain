/* Landlock REFER: with all of the write-family rights handled and granted on a folder, but REFER NOT handled:
   which link/rename operations still work? */
#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <stdlib.h>
#define RW (LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR|LANDLOCK_ACCESS_FS_WRITE_FILE|LANDLOCK_ACCESS_FS_REMOVE_DIR|LANDLOCK_ACCESS_FS_REMOVE_FILE|LANDLOCK_ACCESS_FS_MAKE_DIR|LANDLOCK_ACCESS_FS_MAKE_REG|LANDLOCK_ACCESS_FS_MAKE_SYM|LANDLOCK_ACCESS_FS_TRUNCATE)
static void r(const char *w, int rc) { printf("  %-48s %s\n", w, rc == 0 ? "ALLOWED" : strerror(errno)); }
int main(int argc, char **argv) {
  setvbuf(stdout, NULL, _IONBF, 0);
  char d[300], p1[320], p2[320], sub[320]; snprintf(d, sizeof d, "%s", argv[1]);
  snprintf(sub, sizeof sub, "%s/sub", d); mkdir(sub, 0755);
  snprintf(p1, sizeof p1, "%s/a", d); close(open(p1, O_CREAT | O_WRONLY, 0644));
  struct landlock_ruleset_attr ra = {.handled_access_fs = RW}; /* REFER deliberately NOT handled */
  int rs = syscall(SYS_landlock_create_ruleset, &ra, sizeof ra, 0);
  struct landlock_path_beneath_attr pb = {.allowed_access = RW, .parent_fd = open(d, O_PATH | O_CLOEXEC)};
  syscall(SYS_landlock_add_rule, rs, LANDLOCK_RULE_PATH_BENEATH, &pb, 0);
  prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);
  if (syscall(SYS_landlock_restrict_self, rs, 0)) { perror("restrict"); return 2; }
  printf("restricted: RW granted on the folder, REFER not handled\n");
  char q[320];
  snprintf(q, sizeof q, "%s/a2", d); r("hard link a -> a2 (same directory)", link(p1, q));
  snprintf(p2, sizeof p2, "%s/a3", d); r("rename a2 -> a3 (same directory)", rename(q, p2));
  snprintf(q, sizeof q, "%s/sub/a3", d); r("rename a3 -> sub/a3 (different directory)", rename(p2, q));
  snprintf(q, sizeof q, "%s/sub/a4", d); r("hard link a -> sub/a4 (different directory)", link(p1, q));
  snprintf(q, sizeof q, "%s/sym", d); r("symlink sym -> a (same directory)", symlink("a", q));
  return 0;
}

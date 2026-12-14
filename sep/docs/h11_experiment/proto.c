/* EXPERIMENT ONLY. Throwaway prototype of the O3 launcher, to test the grant list from the 2026-12-14 recording
 * and the init-script prerequisites on a real Gradle run. NOT the deliverable, NOT reviewed, NOT for installation.
 * Applies one Landlock ruleset (allowlist) to itself, closes descriptors above 2, sets NO_NEW_PRIVS, execs the real java. */
#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "grants.h"

#define F(x) LANDLOCK_ACCESS_FS_##x
#define RIGHTS_RO (F(READ_FILE) | F(READ_DIR))
#define RIGHTS_RX (RIGHTS_RO | F(EXECUTE))
#define RIGHTS_W  (F(WRITE_FILE) | F(REMOVE_DIR) | F(REMOVE_FILE) | F(MAKE_CHAR) | F(MAKE_DIR) | F(MAKE_REG) | F(MAKE_SOCK) | F(MAKE_FIFO) | F(MAKE_BLOCK) | F(MAKE_SYM) | F(TRUNCATE))
#define HANDLED (RIGHTS_RX | RIGHTS_W)
#define FILE_OK (F(READ_FILE) | F(EXECUTE) | F(WRITE_FILE) | F(TRUNCATE))

static void refuse(const char *why, const char *what){
  dprintf(2, "ck-proto: refused: %s %s\n", why, what ? what : ""); _exit(97);
}
static void add(int rs, const char *path, unsigned long long rights, int must_exist_check){
  struct stat st; char rp[PATH_MAX];
  int fd = open(path, O_PATH | O_NOFOLLOW | O_CLOEXEC);
  if (fd < 0) { if (errno == ENOENT) return; /* missing entry: skipped, grants nothing */ refuse("open", path); }
  if (fstat(fd, &st)) refuse("fstat", path);
  if (!realpath(path, rp) || strcmp(rp, path)) refuse("symlink-in-path", path);
  if (!S_ISDIR(st.st_mode)) rights &= FILE_OK;
  struct landlock_path_beneath_attr pb = { .allowed_access = rights, .parent_fd = fd };
  if (syscall(SYS_landlock_add_rule, rs, LANDLOCK_RULE_PATH_BENEATH, &pb, 0)) refuse("add_rule", path);
  close(fd);
}
int main(int argc, char **argv){
  const char *dbg = getenv("CK_PROTO_STRACE"); /* debug only: re-run self under strace (outside the restriction) */
  if (dbg && *dbg) {
    char self[PATH_MAX]; ssize_t n = readlink("/proc/self/exe", self, sizeof self - 1); if (n < 0) refuse("readlink", "self"); self[n] = 0;
    unsetenv("CK_PROTO_STRACE");
    char base[PATH_MAX]; snprintf(base, sizeof base, "%s-%d", dbg, (int)getpid());
    char **nv = calloc(argc + 12, sizeof *nv); int k = 0;
    nv[k++]="strace"; nv[k++]="-f"; nv[k++]="-ff"; nv[k++]="--seccomp-bpf"; nv[k++]="-e"; nv[k++]="trace=%file"; nv[k++]="-s"; nv[k++]="300"; nv[k++]="-o"; nv[k++]=base; nv[k++]=self;
    for (int i = 1; i < argc; i++) nv[k++] = argv[i];
    execv("/usr/bin/strace", nv); refuse("exec-strace", 0);
  }
  long abi = syscall(SYS_landlock_create_ruleset, NULL, 0, LANDLOCK_CREATE_RULESET_VERSION);
  if (abi < CK_MIN_ABI) refuse("abi-too-low", 0);
  struct landlock_ruleset_attr ra = { .handled_access_fs = HANDLED,
    .scoped = LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET | LANDLOCK_SCOPE_SIGNAL };
  int rs = syscall(SYS_landlock_create_ruleset, &ra, sizeof ra, 0); if (rs < 0) refuse("create_ruleset", 0);
  for (int i = 0; CK_RX[i]; i++) add(rs, CK_RX[i], RIGHTS_RX, 0);
  for (int i = 0; CK_RO[i]; i++) add(rs, CK_RO[i], RIGHTS_RO, 0);
  for (int i = 0; CK_RW[i]; i++) add(rs, CK_RW[i], RIGHTS_RX | RIGHTS_W, 0);
  char pd[64]; snprintf(pd, sizeof pd, "/proc/%d", (int)getpid()); add(rs, pd, RIGHTS_RO, 0);
  if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) refuse("no_new_privs", 0);
  if (syscall(SYS_landlock_restrict_self, rs, 0)) refuse("restrict_self", 0);
  if (syscall(SYS_close_range, 3U, ~0U, 0)) refuse("close_range", 0);   /* after restrict (rs itself is closed here), before exec */
  argv[0] = (char *)CK_JAVA_PATH;
  execv(CK_JAVA_PATH, argv);
  refuse("exec-java", CK_JAVA_PATH);
  return 97;
}

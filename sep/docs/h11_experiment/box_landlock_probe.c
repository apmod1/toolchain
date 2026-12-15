/* Probe: does Landlock (fs + the two scopes) work in this environment? Prints one line per check. */
#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <signal.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#ifndef LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET
#define LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET (1ULL << 0)
#define LANDLOCK_SCOPE_SIGNAL (1ULL << 1)
#endif
struct rs6 { __u64 handled_access_fs, handled_access_net, scoped; };
int main(void) { setvbuf(stdout, NULL, _IONBF, 0);
  int abi = syscall(SYS_landlock_create_ruleset, NULL, 0, LANDLOCK_CREATE_RULESET_VERSION);
  printf("abi=%d (errno %s)\n", abi, abi < 0 ? strerror(errno) : "-");
  if (abi < 6) return 3;
  /* an abstract socket created BEFORE the restriction (outside the future domain) */
  int srv = socket(AF_UNIX, SOCK_STREAM, 0); struct sockaddr_un a = {.sun_family = AF_UNIX};
  memcpy(a.sun_path, "\0ckprobe-sock", 14);
  if (bind(srv, (void *)&a, offsetof(struct sockaddr_un, sun_path) + 14) || listen(srv, 4)) { perror("bind"); return 4; }
  pid_t parent = getpid();
  pid_t kid = fork();
  if (!kid) {
    struct rs6 r = {.handled_access_fs = LANDLOCK_ACCESS_FS_READ_FILE, .scoped = LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET | LANDLOCK_SCOPE_SIGNAL};
    int rs = syscall(SYS_landlock_create_ruleset, &r, sizeof r, 0); if (rs < 0) { printf("create_ruleset: %s\n", strerror(errno)); _exit(5); }
    prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);
    if (syscall(SYS_landlock_restrict_self, rs, 0)) { printf("restrict_self: %s\n", strerror(errno)); _exit(6); }
    printf("restrict_self: ok\n");
    int fd = open("/etc/passwd", O_RDONLY); printf("read /etc/passwd (no grant): %s\n", fd < 0 ? strerror(errno) : "SUCCEEDED (not restricted!)");
    int c = socket(AF_UNIX, SOCK_STREAM, 0);
    int rc = connect(c, (void *)&a, offsetof(struct sockaddr_un, sun_path) + 14);
    printf("connect to abstract socket outside the domain: %s\n", rc ? strerror(errno) : "SUCCEEDED (scope not working!)");
    rc = kill(parent, 0); printf("signal a process outside the domain: %s\n", rc ? strerror(errno) : "SUCCEEDED (scope not working!)");
    _exit(0);
  }
  int st; waitpid(kid, &st, 0); return 0;
}

/* Does Landlock itself restrict ptrace? Yama is neutralised: the target allows any tracer (PR_SET_PTRACER_ANY),
   so an UNRESTRICTED tracer succeeds (control) and only the Landlock domain can make the restricted tracer fail. */
#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/ptrace.h>
#include <sys/wait.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <signal.h>
#ifndef PR_SET_PTRACER
#define PR_SET_PTRACER 0x59616d61
#endif
static const char *try_attach(pid_t t) {
  errno = 0; if (ptrace(PTRACE_ATTACH, t, 0, 0) != 0) return strerror(errno);
  waitpid(t, 0, 0); ptrace(PTRACE_DETACH, t, 0, 0); return "ALLOWED";
}
int main(void) {
  setvbuf(stdout, NULL, _IONBF, 0);
  pid_t target = fork();
  if (!target) { prctl(PR_SET_PTRACER, (unsigned long)-1, 0, 0, 0); for (;;) pause(); }
  usleep(200000);
  pid_t tracer = fork();
  if (!tracer) {
    printf("unrestricted tracer -> target outside any domain: %s\n", try_attach(target));
    struct landlock_ruleset_attr ra = {.handled_access_fs = LANDLOCK_ACCESS_FS_READ_FILE};
    int rs = syscall(SYS_landlock_create_ruleset, &ra, sizeof ra, 0);
    prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0);
    if (syscall(SYS_landlock_restrict_self, rs, 0)) { perror("restrict"); _exit(2); }
    printf("RESTRICTED tracer   -> same target outside the domain: %s\n", try_attach(target));
    _exit(0);
  }
  int st; waitpid(tracer, &st, 0); kill(target, SIGKILL); waitpid(target, &st, 0); return 0;
}

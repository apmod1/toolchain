#define _GNU_SOURCE
#include <linux/seccomp.h>
#include <linux/filter.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
/* inject <errno-name> <syscall-name> <arg2|-1> prog args...: makes that syscall fail with errno (when its 3rd argument equals arg2, if arg2 != -1), then execs prog. Unprivileged. */
int main(int argc,char**argv){
  if(argc<5){fprintf(stderr,"usage\n");return 2;}
  int en=!strcmp(argv[1],"ENOSYS")?ENOSYS:!strcmp(argv[1],"EOPNOTSUPP")?EOPNOTSUPP:!strcmp(argv[1],"EPERM")?EPERM:EINVAL;
  int nr=!strcmp(argv[2],"create")?SYS_landlock_create_ruleset:!strcmp(argv[2],"add")?SYS_landlock_add_rule:!strcmp(argv[2],"restrict")?SYS_landlock_restrict_self:
         !strcmp(argv[2],"prctl")?SYS_prctl:!strcmp(argv[2],"close_range")?SYS_close_range:SYS_setdomainname;
  long a2=atol(argv[3]);
  struct sock_filter f[8]; int n=0;
  f[n++]=(struct sock_filter)BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr));
  f[n++]=(struct sock_filter)BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,nr,0,a2>=0?3:1);       /* not our syscall -> allow */
  if(a2>=0){
    f[n++]=(struct sock_filter)BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,args[2]));
    f[n++]=(struct sock_filter)BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(unsigned)a2,0,1);    /* arg differs -> allow */
  }
  f[n++]=(struct sock_filter)BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|(en&0xffff));
  f[n++]=(struct sock_filter)BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW);
  struct sock_fprog p={.len=n,.filter=f};
  prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0);
  if(prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p)){perror("seccomp");return 2;}
  execv(argv[4],argv+4); perror("exec"); return 2; }

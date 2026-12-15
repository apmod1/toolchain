#define _GNU_SOURCE
#include <linux/seccomp.h>
#include <linux/filter.h>
#include <linux/audit.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <stddef.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
/* usage: sc <errno> <syscall-nr> <arg2-must-equal|-1> prog args */
int main(int c,char**v){
  int e=atoi(v[1]), nr=atoi(v[2]), a2=atoi(v[3]);
  struct sock_filter f[]={
   BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
   BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,AUDIT_ARCH_X86_64,1,0), BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW),
   BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
   BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,nr,0,3),
   BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,args[2])),
   BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,a2>=0?a2:0,0,1),
   BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|e),
   BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW)};
  /* when a2<0 the jump above lands wrongly; handle by using a2 check only if >=0 */
  struct sock_fprog p={.len=sizeof f/sizeof f[0],.filter=f};
  if(a2<0){ /* unconditional on nr: patch */ f[4].jt=2; f[4].jf=3; }
  prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0);
  if(prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p)){perror("seccomp");return 1;}
  execv(v[4],v+4); perror("exec"); return 1; }

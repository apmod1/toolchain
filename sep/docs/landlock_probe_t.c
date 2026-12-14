#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <dirent.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
static char base[512];
static void r(const char*what,int rc){printf("%-62s %s\n",what,rc>=0?"OK":strerror(errno));}
static char*p(const char*rel){static char b[4][700];static int i;i=(i+1)&3;snprintf(b[i],700,"%s/%s",base,rel);return b[i];}
int main(int argc,char**argv){
  strncpy(base,argv[1],511);
  /* before restriction: inherited descriptors */
  int fd_pre=open(p("deny/secret.txt"),O_RDONLY);
  int dir_pre=open(p("deny"),O_RDONLY|O_DIRECTORY);
  struct landlock_ruleset_attr ra={.handled_access_fs=LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR};
  int rs=syscall(SYS_landlock_create_ruleset,&ra,sizeof ra,0); if(rs<0){perror("create");return 2;}
  int pf=open(p("allow"),O_PATH|O_DIRECTORY);
  struct landlock_path_beneath_attr pb={.allowed_access=LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR,.parent_fd=pf};
  if(syscall(SYS_landlock_add_rule,rs,LANDLOCK_RULE_PATH_BENEATH,&pb,0)){perror("add");return 2;}
  prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0);
  if(syscall(SYS_landlock_restrict_self,rs,0)){perror("restrict");return 2;}
  printf("restricted: handled READ_FILE|READ_DIR only; granted: allow/ (read file+dir)\n\n");
  int fd;
  fd=open(p("allow/ok.txt"),O_RDONLY); r("1  open granted file for read",fd);
  fd=open(p("deny/secret.txt"),O_RDONLY); r("2  open NOT-granted file for read",fd);
  DIR*d=opendir(p("deny")); r("3a list NOT-granted dir",d?0:-1); d=opendir(p("allow")); r("3b list granted dir",d?0:-1);
  fd=open(p("deny/nosuch.txt"),O_RDONLY); r("4  open NONEXISTENT file in not-granted dir (oracle?)",fd);
  struct stat st; r("5  stat() of NOT-granted file (metadata)",stat(p("deny/secret.txt"),&st));
  fd=open(p("deny/new.txt"),O_WRONLY|O_CREAT,0644); r("6  CREATE+write a file in NOT-granted dir (write unhandled)",fd);
  r("7  hardlink not-granted file into granted dir",link(p("deny/secret.txt"),p("allow/linked.txt")));
  r("8  rename file from not-granted dir into granted dir",rename(p("deny/new.txt"),p("allow/moved.txt")));
  r("9a create symlink in granted dir -> secret",symlink(p("deny/secret.txt"),p("allow/sl")));
  fd=open(p("allow/sl"),O_RDONLY); r("9b open through that symlink",fd);
  fd=open(p("allow/ok.txt"),O_WRONLY|O_APPEND); r("10 open granted file for append (write unhandled)",fd);
  char b[64]={0};
  r("11 read via descriptor opened BEFORE restriction",fd_pre>=0?(int)read(fd_pre,b,63):-1); printf("     -> content: %s",b);
  fd=openat(dir_pre,"secret.txt",O_RDONLY); r("12 openat(dirfd opened before, 'secret.txt')",fd);
  chdir(p("allow")); fd=open("/proc/self/cwd/../deny/secret.txt",O_RDONLY); r("13 via /proc/self/cwd/../deny/secret.txt",fd);
  fd=open("/proc/self/environ",O_RDONLY); r("14 open /proc/self/environ (proc not granted)",fd);
  char pp[64]; snprintf(pp,64,"/proc/%d/environ",getppid()); fd=open(pp,O_RDONLY); r("15 open parent's /proc/<ppid>/environ",fd);
  fd=open("/etc/hostname",O_RDONLY); r("16 open /etc/hostname (system file, not granted)",fd);
  pid_t k=fork(); if(!k){ execl(p("bin/scat"),"scat",p("deny/secret.txt"),(char*)0); printf("exec failed: %s\n",strerror(errno)); _exit(9);} int stt; waitpid(k,&stt,0);
  printf("17 (above) child exec'd from NOT-granted bin/ (EXECUTE unhandled) and tried to read secret\n");
  fflush(stdout); return 0; }

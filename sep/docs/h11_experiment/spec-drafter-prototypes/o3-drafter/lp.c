#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include <limits.h>
#define R (LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR)
#define X LANDLOCK_ACCESS_FS_EXECUTE
#define W (0x7ffeULL & ~(LANDLOCK_ACCESS_FS_EXECUTE|LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR)) /* write family incl REFER, TRUNCATE */
static void die(const char*m){fprintf(stderr,"lp: %s: %s\n",m,strerror(errno));_exit(97);}
int main(int c,char**v){
  int i=1; struct landlock_ruleset_attr ra={0};
  int abi=syscall(SYS_landlock_create_ruleset,NULL,0,LANDLOCK_CREATE_RULESET_VERSION); if(abi<0)die("abi");
  ra.handled_access_fs=R|X|(0x7ffeULL&~(X|R)); /* all fs 0..14 */
  ra.handled_access_fs=getenv("LP_REFER_UNHANDLED")?(0x7fffULL&~LANDLOCK_ACCESS_FS_REFER):0x7fffULL;
  if(getenv("LP_NOREFER")) {}
  ra.scoped=LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET|LANDLOCK_SCOPE_SIGNAL;
  int rs=syscall(SYS_landlock_create_ruleset,&ra,sizeof ra,0); if(rs<0)die("create");
  char pp[64]; snprintf(pp,64,"/proc/%d",getpid());
  const char*pfx; 
  /* /proc/self symlink check */
  int t=open("/proc/self",O_PATH|O_NOFOLLOW); struct {int x;} dummy; (void)dummy;
  char lb[64]; ssize_t n=readlinkat(AT_FDCWD,"/proc/self",lb,63); if(n>0){lb[n]=0; fprintf(stderr,"lp: /proc/self is symlink -> %s\n",lb);} (void)t;(void)pfx;
  struct {const char*p;unsigned long long a;} g[32]; int ng=0;
  g[ng].p=pp; g[ng++].a=R;
  for(;i<c;i++){ if(!strcmp(v[i],"--")){i++;break;}
    unsigned long long a= !strcmp(v[i],"-r")?R: !strcmp(v[i],"-w")?(R|W|LANDLOCK_ACCESS_FS_WRITE_FILE)&~((getenv("LP_NOREFERGRANT")||getenv("LP_REFER_UNHANDLED"))?LANDLOCK_ACCESS_FS_REFER:0ULL)&~(getenv("LP_NOREFERGRANT")?LANDLOCK_ACCESS_FS_REFER:0ULL): !strcmp(v[i],"-x")?X: !strcmp(v[i],"-rx")?(R|X): !strcmp(v[i],"-wr")?(R|W): 0;
    if(!a)die("opt"); g[ng].p=v[++i]; g[ng++].a=a; }
  for(int k=0;k<ng;k++){ int f=open(g[k].p,O_PATH|O_NOFOLLOW|O_CLOEXEC); if(f<0)die(g[k].p);
    struct landlock_path_beneath_attr pb={.allowed_access=g[k].a,.parent_fd=f};
    /* mask file-only rules: directories-only rights on files are EINVAL */
    if(syscall(SYS_landlock_add_rule,rs,LANDLOCK_RULE_PATH_BENEATH,&pb,0))die(g[k].p); }
  if(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0))die("nnp");
  if(syscall(SYS_landlock_restrict_self,rs,0))die("restrict");
  if(syscall(SYS_close_range,3,~0U,0))die("close_range");
  execv(v[i],v+i); die("exec"); }

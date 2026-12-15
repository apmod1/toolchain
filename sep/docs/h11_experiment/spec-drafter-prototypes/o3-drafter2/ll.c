#define _GNU_SOURCE
#include <linux/landlock.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
static void grant(int rs,const char*p){int fd=open(p,O_PATH|O_CLOEXEC);if(fd<0){perror(p);exit(2);}
 struct landlock_path_beneath_attr a={.allowed_access=LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR|LANDLOCK_ACCESS_FS_EXECUTE,.parent_fd=fd};
 if(syscall(SYS_landlock_add_rule,rs,LANDLOCK_RULE_PATH_BENEATH,&a,0)){perror("add");exit(2);}close(fd);}
int main(int c,char**v){ /* ll withld prog */
 struct landlock_ruleset_attr r={.handled_access_fs=LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR|LANDLOCK_ACCESS_FS_EXECUTE};
 int rs=syscall(SYS_landlock_create_ruleset,&r,sizeof r,0);
 grant(rs,"/tmp/o3-drafter2/bin");grant(rs,"/usr/lib/x86_64-linux-gnu");
 if(!strcmp(v[1],"withld"))grant(rs,"/tmp/o3-drafter2/ld");
 prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0);
 if(syscall(SYS_landlock_restrict_self,rs,0)){perror("rs");return 2;}
 execv(v[2],v+2);printf("exec failed: %s\n",strerror(errno));return 1;}

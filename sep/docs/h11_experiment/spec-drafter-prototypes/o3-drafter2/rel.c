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
int main(){
 struct landlock_ruleset_attr r={.handled_access_fs=LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR};
 int rs=syscall(SYS_landlock_create_ruleset,&r,sizeof r,0);
 int fd=open("/tmp/o3-drafter2/cwdt/granted",O_PATH);
 struct landlock_path_beneath_attr a={.allowed_access=LANDLOCK_ACCESS_FS_READ_FILE|LANDLOCK_ACCESS_FS_READ_DIR,.parent_fd=fd};
 syscall(SYS_landlock_add_rule,rs,LANDLOCK_RULE_PATH_BENEATH,&a,0);
 chdir("/tmp/o3-drafter2/cwdt/denied/app");
 prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0);
 if(syscall(SYS_landlock_restrict_self,rs,0)){perror("rs");return 2;}
 char b[256];
 printf("getcwd: %s\n",getcwd(b,sizeof b)?b:strerror(errno));
 int x=open("../../granted/f",O_RDONLY);printf("relative via denied cwd to granted file: %s\n",x>=0?"OK":strerror(errno));
 x=open(".",O_RDONLY);printf("open('.') of denied cwd: %s\n",x>=0?"OK":strerror(errno));
 x=open("/tmp/o3-drafter2/cwdt/denied/app",O_RDONLY|O_DIRECTORY);printf("open cwd absolute: %s\n",x>=0?"OK":strerror(errno));
 return 0;}

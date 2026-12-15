#define _GNU_SOURCE
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/stat.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <signal.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
static void r(const char*w,int rc){printf("%-34s %s\n",w,rc>=0?"OK":strerror(errno));}
int main(int c,char**v){
  const char*op=v[1];
  if(!strcmp(op,"read")){r(v[2],open(v[2],O_RDONLY));}
  else if(!strcmp(op,"write")){r(v[2],open(v[2],O_WRONLY|O_CREAT|O_APPEND,0644));}
  else if(!strcmp(op,"trunc")){r(v[2],open(v[2],O_WRONLY|O_TRUNC));}
  else if(!strcmp(op,"rename")){r("rename",rename(v[2],v[3]));}
  else if(!strcmp(op,"link")){r("link",link(v[2],v[3]));}
  else if(!strcmp(op,"mkdir")){r("mkdir",mkdir(v[2],0755));}
  else if(!strcmp(op,"unlink")){r("unlink",unlink(v[2]));}
  else if(!strcmp(op,"fd")){char b[8]; r("fd read",read(atoi(v[2]),b,8));}
  else if(!strcmp(op,"exec")){execl(v[2],v[2],(char*)0);r("exec",-1);}
  else if(!strcmp(op,"nnp")){printf("nnp=%d\n",prctl(PR_GET_NO_NEW_PRIVS,0,0,0,0));}
  else if(!strcmp(op,"abstract")){int s=socket(AF_UNIX,SOCK_STREAM,0);struct sockaddr_un a={.sun_family=AF_UNIX};
     size_t n=strlen(v[2]);memcpy(a.sun_path+1,v[2],n);r("connect abstract",connect(s,(void*)&a,offsetof(struct sockaddr_un,sun_path)+1+n));}
  else if(!strcmp(op,"pathsock")){int s=socket(AF_UNIX,SOCK_STREAM,0);struct sockaddr_un a={.sun_family=AF_UNIX};strcpy(a.sun_path,v[2]);r("connect pathname sock",connect(s,(void*)&a,sizeof a));}
  else if(!strcmp(op,"kill")){r("kill",kill(atoi(v[2]),0));}
  else if(!strcmp(op,"tcp")){int s=socket(AF_INET,SOCK_STREAM,0);struct sockaddr_in a={.sin_family=AF_INET,.sin_port=htons(atoi(v[2]))};inet_pton(AF_INET,"127.0.0.1",&a.sin_addr);r("connect tcp loopback",connect(s,(void*)&a,sizeof a));}
  else if(!strcmp(op,"stat")){struct stat s;r("stat",stat(v[2],&s));}
  return 0;}

#include <stdio.h>
#include <fcntl.h>
#include <errno.h>
#include <string.h>
#include <unistd.h>
int main(int c,char**v){int fd=open(v[1],O_RDONLY);if(fd<0){printf("scat open %s: %s\n",v[1],strerror(errno));return 1;}char b[64]={0};read(fd,b,63);printf("scat read ok: %s",b);return 0;}

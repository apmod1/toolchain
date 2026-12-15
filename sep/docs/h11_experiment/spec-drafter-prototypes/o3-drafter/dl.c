#include <dlfcn.h>
#include <stdio.h>
int main(int c,char**v){void*h=dlopen(v[1],RTLD_NOW);printf("dlopen: %s\n",h?"OK":dlerror());return 0;}

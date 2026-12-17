import glob,re,collections,os
for d in ("logs","logs2"):
    c=collections.Counter(); fs=[f for f in glob.glob("/media/temp_storage/o3-exp/%s/*"%d) if os.path.isfile(f)]
    for f in fs:
        for l in open(f,errors="replace"):
            m=re.search(r'\b(open|openat|openat2)\((?:[^"]*?)"(/(?:dev|proc|sys)(?:/[^"]*)?)", ([A-Z_|]+).*\)\s+= (-?\d+)(?:<[^>]*>)?\s*([A-Z]*)',l)
            if not m: continue
            p=re.sub(r"/proc/\d+","/proc/N",m.group(2)); p=re.sub(r"/task/\d+","/task/N",p)
            mode="WRITE" if re.search("O_WRONLY|O_RDWR",m.group(3)) else "read"
            c[(p,mode,"ok" if int(m.group(4))>=0 else m.group(5))]+=1
    print("=====",d,"files:",len(fs))
    for k,n in sorted(c.items()): print("%5d  %s %s %s"%(n,*k))

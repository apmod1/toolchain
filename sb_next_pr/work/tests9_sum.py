import glob,re,sys,os
base=os.path.expanduser('~/toolchain/sb_next_pr/work/evidence_final_tree_order')
for d in sorted(x for x in os.listdir(base) if os.path.isdir(base+'/'+x)):
    T=F=E=S=0; per={}; fails=[]
    for f in glob.glob(f'{base}/{d}/TEST-*.xml'):
        s=open(f).read()
        m=re.search(r'<testsuite name="([^"]+)" tests="(\d+)" skipped="(\d+)" failures="(\d+)" errors="(\d+)"',s)
        n,t,sk,fa,er=m.groups(); T+=int(t);S+=int(sk);F+=int(fa);E+=int(er);per[n.split('.')[-1]]=int(t)
        for c in re.finditer(r'<testcase name="([^"]+)" classname="([^"]+)"[^>]*>\s*<(failure|error) message="([^"]{0,200})',s): fails.append(c.groups())
    log=open(glob.glob(f'{base}/{d}/build-*.log')[0]).read()
    print(d,'tests',T,'fail',F,'err',E,'skip',S,'files',len(per),'BUILD OK' if 'BUILD SUCCESSFUL' in log else 'BUILD NOT OK','nospace' if 'No space left' in log else '', 'IMMUTABLE' if 'immutable workspace' in log else '')
    for x in fails: print('  FAIL',x)
    print('  ',sorted(per.items()))

import glob,os,xml.etree.ElementTree as ET
def tally(files):
    t=f=e=s=0
    for x in files:
        r=ET.parse(x).getroot()
        for c in r.iter('testcase'):
            t+=1; f+=c.find('failure') is not None; e+=c.find('error') is not None; s+=c.find('skipped') is not None
    return len(files),t,f,e,s
W='/home/vboxuser/toolchain/sb_next_pr/work/'
for d in ('evidence_order_runs/*','evidence_final_tree_order/*','evidence_first_class/ff*'):
    for p in sorted(glob.glob(W+d)):
        fs=glob.glob(p+'/**/TEST-*.xml',recursive=True)
        if fs: print(p.replace(W,''),'files,tests,fail,err,skip =',tally(fs))
for p in sorted(glob.glob('/home/vboxuser/toolchain/ci_artifacts/reports_*')):
    fs=glob.glob(p+'/**/TEST-*.xml',recursive=True)
    if fs:
        print(os.path.basename(p),tally(fs))
        k=[x for x in fs]
        for nm in ('KeyProtectionTruthfulnessTest',):
            ts=sorted(fs,key=lambda x:ET.parse(x).getroot().get('timestamp') or '')
            idx=[i for i,x in enumerate(ts) if nm in x]; print('  ',nm,'position',[i+1 for i in idx],'of',len(ts))

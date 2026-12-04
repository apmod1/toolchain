import glob,re,xml.etree.ElementTree as ET
D='/home/vboxuser/toolchain/ci_artifacts/reports_f5bc291/'
fs=sorted(glob.glob(D+'test-results/**/TEST-*.xml',recursive=True)); names=[];f=e=s=0;tm=0.0;ts=[]
for x in fs:
    r=ET.parse(x).getroot(); ts.append((r.get('timestamp') or '',x.split('TEST-')[1][:-4]))
    tm+=float(r.get('time') or 0)
    for c in r.iter('testcase'):
        names.append(c.get('classname')+'#'+c.get('name')); f+=c.find('failure') is not None; e+=c.find('error') is not None; s+=c.find('skipped') is not None
print('files',len(fs),'executions',len(names),'distinct',len(set(names)),'failures',f,'errors',e,'skipped',s,'sum of class times %.0fs'%tm)
ts.sort(); print('KeyProtectionTruthfulnessTest position',[i+1 for i,(t,n) in enumerate(ts) if n.endswith('KeyProtectionTruthfulnessTest')],'of',len(ts))
print('Guarantees class tests:',[n.split('#')[1][:2] for n in names if 'TearDownKeyStateGuaranteesTest' in n])
for t in glob.glob(D+'reports/lint-results-ciDebug.txt'):
    print([l.strip() for l in open(t) if re.search(r'\d+ errors?, \d+ warnings?|No issues',l)][:2])

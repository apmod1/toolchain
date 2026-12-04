import glob,os,xml.etree.ElementTree as ET,json
W='/home/vboxuser/toolchain/sb_next_pr/work'
E=W+'/evidence_helper_gaps'
print('== helper-gap runs (per dir: tests, failures, errors, failing names)')
for d in sorted(glob.glob(E+'/*/')):
    for f in glob.glob(d+'TEST-*.xml'):
        r=ET.parse(f).getroot(); fl=[c.get('name')[:4] for c in r.iter('testcase') if c.find('failure') is not None or c.find('error') is not None]
        print(os.path.basename(d[:-1]),r.get('tests'),r.get('failures'),r.get('errors'),fl)
print('== diffs'); 
for f in sorted(glob.glob(E+'/diff_*.txt')): print(os.path.basename(f), open(f).read().strip().replace('\n',' | ')[:200])
print('missing diff for G1:',not os.path.exists(E+'/diff_s_G1.txt'))
print('== final full run on b5629e4 tree')
R='/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build/results/CipherKey1-sb-tests8'
names=[];t=f_=e=s=0;n=0
for f in glob.glob(R+'/**/TEST-*.xml',recursive=True):
    r=ET.parse(f).getroot(); n+=1
    for c in r.iter('testcase'):
        names.append(c.get('classname')+'#'+c.get('name'))
        if c.find('failure') is not None: f_+=1
        if c.find('error') is not None: e+=1
        if c.find('skipped') is not None: s+=1
print('xml files',n,'executions',len(names),'distinct',len(set(names)),'failures',f_,'errors',e,'skipped',s)

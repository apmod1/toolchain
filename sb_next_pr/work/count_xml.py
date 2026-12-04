import glob,sys,xml.etree.ElementTree as ET
R=sys.argv[1]; names=[];f=e=s=0;fs=glob.glob(R+'/**/TEST-*.xml',recursive=True)
for x in fs:
    for c in ET.parse(x).getroot().iter('testcase'):
        names.append(c.get('classname')+'#'+c.get('name')); f+=c.find('failure') is not None; e+=c.find('error') is not None; s+=c.find('skipped') is not None
print('files',len(fs),'executions',len(names),'distinct',len(set(names)),'failures',f,'errors',e,'skipped',s)
print([n.split('#')[1][:3] for n in names if 'Guarantees' in n])

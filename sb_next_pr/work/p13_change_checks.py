import subprocess,runpy,os,re
R='/home/vboxuser/CipherKey1-sb-docs'
g=lambda *a:subprocess.run(['git','-C',R]+list(a),capture_output=True,text=True).stdout
# working tree vs origin/main
d=g('diff','-U0','origin/main','--','app/src/main').split('\n')
rem=[l for l in d if l.startswith('-') and not l.startswith('---')]; add=[l[1:] for l in d if l.startswith('+') and not l.startswith('+++')]
print('production: removed',len(rem),'added',len(add),'all added are // comments:',all(x.strip().startswith('//') for x in add))
new=open(R+'/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt',encoding='utf-8').read(); old=g('show','origin/main:app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt')
code=lambda s:[l for l in s.split('\n') if not l.strip().startswith('//')]
print('code lines identical when // lines are dropped:',code(new)==code(old))
M=runpy.run_path(os.path.expanduser('~/toolchain/sb14_mutants.py'))
for k,v in M.items():
    if isinstance(v,(list,tuple)) and v and isinstance(v[0],(list,tuple)):
        for e in v:
            if str(e[0]).startswith('P13'): print('P13 anchor matches in the new file:',new.count(e[2][0][0]),'time(s)')
t=g('diff','-U0','origin/main','--','app/src/test').split('\n')
m=[l[1:] for l in t if l.startswith('-') and not l.startswith('---')]; p=[l[1:] for l in t if l.startswith('+') and not l.startswith('+++')]
print('test: changed lines',len(m),len(p),'| both are test-name lines:',m[0].lstrip().startswith('fun `B3 -') and p[0].lstrip().startswith('fun `B3 -'))

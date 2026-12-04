import subprocess,re
def g(*a): return subprocess.run(['git']+list(a),capture_output=True,text=True).stdout
cs=g('rev-list','--reverse','e160d5a..822a067').split()
print('commits',len(cs),[c[:7] for c in cs])
print('app/src/main diff lines e160d5a..822a067:',len(g('diff','e160d5a','822a067','--','app/src/main').splitlines()))
ok=True
for c in cs:
    an=g('log','-1','--format=%an <%ae>',c).strip(); body=g('log','-1','--format=%B',c).rstrip('\n').split('\n')
    subj_blank = len(body)>1 and body[1]==''
    trailers=[l for l in body if re.match(r'(Co-Authored-By|Claude-Session):',l)]
    auth=any(l.startswith('Authorship: Claude co-wrote this commit.') for l in body)
    last=body[-1]=='Co-Authored by Claude' and body[-2]==''
    r=(an.startswith('Apurva Mody <87587380+apmod1@users.noreply.github.com>'),subj_blank,not trailers,auth,last)
    ok&=all(r); print(c[:7],r)
# c6ac189 changed lines
d=g('diff','-U0','c6ac189~1','c6ac189').split('\n')
m=[l[1:] for l in d if l.startswith('-') and not l.startswith('---')]; p=[l[1:] for l in d if l.startswith('+') and not l.startswith('+++')]
bad=0
for a,b in zip(m,p):
    s=a.strip(); kind=s.startswith('fun `G') or s.startswith('//') or s.startswith('*') or s.startswith('/*')
    if not kind or re.sub(r'\bG([1-6])\b',r'H\1',a)!=b: bad+=1
print('c6ac189 files:',g('diff','--name-only','c6ac189~1','c6ac189').split(),'changed',len(m),len(p),'bad',bad)
print('822a067 files:',g('diff','--name-only','822a067~1','822a067').split(),'deleted lines',sum(1 for l in g('diff','-U0','822a067~1','822a067').split('\n') if l.startswith('-') and not l.startswith('---')))
print('540b761 files:',g('diff','--name-only','540b761~1','540b761').split())
print('ALL commit checks OK' if ok and bad==0 else 'PROBLEM')

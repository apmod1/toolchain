import subprocess,re
g=lambda *a: subprocess.run(['git']+list(a),capture_output=True,text=True).stdout
print('G1..G6 occurrences added by 540b761 in history:',len(re.findall(r'\bG[1-6]\b','\n'.join(l for l in g('show','540b761','--','docs/SECURITY_REVIEW_HISTORY_B1-B6.md').split('\n') if l.startswith('+') and not l.startswith('+++')))))
for f in ('AdoptionAfterFailedCommitTest','DiscardNeverForConfiguredVaultTest'):
    t=g('show','c6ac189~1:app/src/test/java/com/example/%s.kt'%f)
    from collections import Counter
    print(f,dict(Counter(re.findall(r'fun `(G\d+b?) -',t))))
r=g('show','822a067:docs/SECURITY_REVIEW_B1-B6.md')
print('review A.2 rows citing AdoptionAfterFailedCommitTest::G:',len(re.findall(r'AdoptionAfterFailedCommitTest::G',r)),'| rows citing a G4 of Discard class:',len(re.findall(r'DiscardNeverForConfiguredVaultTest::G4',r)))
print('test files:',len(g('ls-tree','--name-only','822a067','app/src/test/java/com/example/').split()),'; *Test.kt using tearDownKeyState:',sum('tearDownKeyState' in g('show','822a067:'+f) for f in g('ls-tree','--name-only','-r','822a067','app/src/test').split() if f.endswith('Test.kt')),'of',sum(f.endswith('Test.kt') for f in g('ls-tree','--name-only','-r','822a067','app/src/test').split()))
print('fun lines added 3b6c43c..e160d5a:',g('diff','3b6c43c','e160d5a','-U0','--','app/src/test').count('\n+')-0 and sum(1 for l in g('diff','3b6c43c','e160d5a','-U0','--','app/src/test').split('\n') if l.startswith('+') and 'fun `' in l),'removed:',sum(1 for l in g('diff','3b6c43c','e160d5a','-U0','--','app/src/test').split('\n') if l.startswith('-') and 'fun `' in l))

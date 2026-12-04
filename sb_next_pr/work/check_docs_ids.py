import json,re
W='/home/vboxuser/toolchain/sb_next_pr/work/'
H='/home/vboxuser/CipherKey1-sb-tests8/docs/SECURITY_REVIEW_HISTORY_B1-B6.md'
t=open(H).read(); i=t.index('(10) *Per-mutant record'); p10=t[i:]
a=json.load(open(W+'round4_summary_run1.json'))['parts']; b=json.load(open(W+'round4b_summary_run1.json'))['parts']
def ids(seg): return set(re.findall(r'\b[mM]\d{1,2}\b|\b[RS]\d\d\b|\b(?:P06|D04|F02)_\w+',seg))
def seg(after,before): 
    s=p10.index(after); e=p10.index(before,s); return p10[s:e]
ok=True
def chk(name,got,exp):
    global ok; r=got==set(exp); ok&=r; print('OK ' if r else 'BAD',name,len(got),len(exp), '' if r else (got^set(exp)))
A=a['A']['groups']; B=a['B']['groups']
chk('r4 A g1',ids(seg('group 1 (10)','group 4 (24)')),A['1'])
chk('r4 A g4',ids(seg('group 4 (24)','Round 4 Part B')),A['4'])
chk('r4 B g1',ids(seg('Round 4 Part B: group 1 (1)','group 4 (3)')),[x if x=='M19' else x for x in B['1']])
chk('r4 B g4',ids(seg('group 4 (3)','Round 4 Part C')),B['4'])
# part C from regroup out
out=open(W+'regroup_round4_partC.out').read()
def cg(n): return [x.split('_')[0] for x in re.search(r'group %d :(.*)'%n,out).group(1).split()]
chk('r4 C g1',ids(seg('group 1 (18)','group 2 (4)')),cg(1)); chk('r4 C g2',ids(seg('group 2 (4)','group 3 (2)')),cg(2)); chk('r4 C g3',ids(seg('group 3 (2)','group 4 (0)')),cg(3))
Bb=b['A']['groups']
chk('4b g1',ids(seg('Round 4b Part A: group 1 (25)','groups 2 and 3')),Bb['1'])
s4=seg('group 4 (9)','The 15 survivors'); chk('4b g4 (set of ids in text)',ids(s4),Bb['4'])
gap=ids(seg('The 15 survivors','all 15 were killed')); print('gap ids',len(gap)); chk('gap subset of 4b g1',gap&set(Bb['1']),gap); chk('gap subset of r4 A g4',gap&set(A['4']),gap)
print('ALL OK' if ok else 'PROBLEM')

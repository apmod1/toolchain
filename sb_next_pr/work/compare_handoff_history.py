import re,subprocess,sys
G='/home/vboxuser/CipherKey1-tests/.git'
hist=subprocess.run(['git','-C','/home/vboxuser/CipherKey1-tests','show','origin/main:docs/SECURITY_REVIEW_HISTORY_B1-B6.md'],capture_output=True,text=True).stdout
H=open('/home/vboxuser/toolchain/sb_next_pr/SESSION_HANDOFF_2026-12-02.md',encoding='utf-8').read().split('\n')
norm=lambda s:re.sub(r'\s+',' ',s.replace('`','').replace('*','')).strip()
hn=norm(hist)
# sections
idx=[i for i,l in enumerate(H) if l.startswith('## ')]; idx.append(len(H))
secs=[('(header)',H[:idx[0]])]+[(H[idx[k]][:70],H[idx[k]:idx[k+1]]) for k in range(len(idx)-1)]
tok=lambda s:set(re.findall(r'\b[0-9a-f]{7,40}\b',s))
print('history chars',len(hist))
for name,lines in secs:
    body=[l for l in lines if l.strip()]
    if not body: continue
    ex=sum(1 for l in body if len(norm(l))>20 and norm(l) in hn); long=sum(1 for l in body if len(norm(l))>20)
    # sentence-level coverage
    sents=[norm(x) for l in body for x in re.split(r'(?<=[.;:]) ',l) if len(norm(x))>40]
    cov=sum(1 for x in sents if x in hn)
    hs=tok('\n'.join(body)); hh={h for h in hs if h in hist}
    print(f'{name:70s} lines {len(body):3d} exact-lines {ex}/{long} | sentences present {cov}/{len(sents)} | hashes in section {len(hs)} found in history {len(hh)}')

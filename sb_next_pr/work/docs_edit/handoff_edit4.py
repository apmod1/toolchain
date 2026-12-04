import os,hashlib
P='/home/vboxuser/CipherKey1/HANDOFF.md'
orig=open(P,'rb').read(); h0=hashlib.sha256(orig).hexdigest(); t=orig.decode('utf-8')
anchor="root disk 65 MB free (the two uploaded zips take 43 MB; delete only on the owner's word)."
assert t.count(anchor)==1
new=anchor+" CLEANUP DONE 2026-12-03 with the owner's word (supersedes the sentence before this one): worktrees `CipherKey1-sb-tests8` and `CipherKey1-sb-next` removed; local branches `hardening/sb-plan-completion-all` (`git branch -d`) and `hardening/strongbox-inspection-lock` (`git branch -D` after `git merge-base --is-ancestor` showed it is contained in `origin/main`) deleted; the two uploaded zips deleted (the owner's screenshot `f236d83d-image.png` is still in `~/.claude/uploads/855e656c-.../`); root disk 120 MB free. Remaining worktrees: `/home/vboxuser/CipherKey1` and `/home/vboxuser/CipherKey1-tests` (other sessions', untouched). Remaining local `hardening/*` branch: `hardening/strongbox-keystore-manager`; local `ci/mutation-round3`, `-3b`, `-4`, `-4b` kept (the remote ci/ branches are the owner's to delete)."
t2=t.replace(anchor,new)
assert hashlib.sha256(open(P,'rb').read()).hexdigest()==h0
tmp=P+'.tmp'; open(tmp,'wb').write(t2.encode('utf-8')); os.replace(tmp,P)
after=open(P,'rb').read().decode('utf-8')
nw=lambda s:s[s.index('## NEWEST'):s.index('## RESUME HERE')]
print('undo ok:',hashlib.sha256(after.replace(new,anchor).encode('utf-8')).hexdigest()==h0,'| NEWEST identical:',nw(after)==nw(t))

import os,hashlib
P='/home/vboxuser/CipherKey1/HANDOFF.md'
orig=open(P,'rb').read(); h0=hashlib.sha256(orig).hexdigest(); t=orig.decode('utf-8')
anchor="Memory notes updated to point to the history instead of the deleted file."
assert t.count(anchor)==1
new=anchor+""" STATE 2026-12-03 (P13; supersedes 'P13 status: still OPEN' just above): P13 is DECIDED as an accepted limit (owner's yes, after an outside review and the advisor); the analysis, decision and result are in the history file, section 12.13 (read it first). Local branch `hardening/p13-accepted-limit` (worktree `/home/vboxuser/CipherKey1-sb-docs`, on `origin/main` `747ed8f`, 4 commits, NOT pushed, no PR): `ae2a684` test rename (the first B3 test, name only: it parks seal inside its adoption commit), `5399ed6` comment-only note above the critical section in `seal()`, `f34bafa` review and history notes with the prediction, `50ecad8` the result note. Throw-away `ci/mutation-p13` (worktree `/home/vboxuser/CipherKey1-sb-ci13`, pushed with the owner's word, tip `defcf4e`, never merged, owner deletes it later) ran P13 alone twice: baselines green twice (491 tests), run 1 survived, run 2 killed by one outcome assertion of the second B3 test (line 210, after the gate opens), not by its BLOCKED assertion: Part B groups 1/2/3/4 = 0 / n/a / 0 / 0 with 1 flaky_unresolved (0+0+0+0+0+1 = 1), as the prediction allowed; artifacts in `~/toolchain/ci_artifacts/p13_run1/`, summary in `p13_run1_summary/`, scripts `work/p13_change_checks.py`, `work/p13_run1_check.py`. Waiting for the owner's word: push `hardening/p13-accepted-limit` (plain) and open a PR (the owner opens PRs). The assertion message in the renamed test still says 'between lookup and adoption' (a string literal; optional follow-up). Not verified: real KeyStore behaviour with a deleted key handle."""
t2=t.replace(anchor,new)
assert hashlib.sha256(open(P,'rb').read()).hexdigest()==h0
tmp=P+'.tmp'; open(tmp,'wb').write(t2.encode('utf-8')); os.replace(tmp,P)
after=open(P,'rb').read().decode('utf-8')
nw=lambda s:s[s.index('## NEWEST'):s.index('## RESUME HERE')]
print('undo ok:',hashlib.sha256(after.replace(new,anchor).encode('utf-8')).hexdigest()==h0,'| NEWEST identical:',nw(after)==nw(t))

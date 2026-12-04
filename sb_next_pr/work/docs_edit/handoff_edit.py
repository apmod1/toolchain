import os,hashlib,sys
P='/home/vboxuser/CipherKey1/HANDOFF.md'
orig=open(P,'rb').read(); h0=hashlib.sha256(orig).hexdigest()
t=orig.decode('utf-8')
anchor="The docs commit, the PR fast-forward and any push to PR #31 still wait for round 4b."
assert t.count(anchor)==1
new=anchor+""" STATE 2026-12-02 (LATER, after round 4b; supersedes the 'still wait for round 4b' and 'IN PROGRESS' wording just above): ROUND 4b CAME BACK as predicted: Part A 25 / 0 / 0 / 9 (groups 1 / 2 / 3 / 4; timeouts, flaky, invalid, missing 0; survivors exactly m07 m08 m11 m19 m21 m26 m32 m33 m34, so 7 equivalent candidates and 2 timing-only, by reading); artifacts from commit `51a0cfd`, first run, no earlier failure (the owner's word); baselines green twice (targeted 134, full 491, holder 2); summary `~/toolchain/sb_next_pr/work/round4b_summary_run1.md` and `.json`, check script `check_4b.py`. Local commits on `hardening/sb-plan-completion-all` (worktree `CipherKey1-sb-tests8`), all UNPUSHED, on top of the pushed PR tip `e160d5a` (7 commits): `bb6189e`, `8b5bf63`, `f3406c3`, `a2c1129`, `b5629e4`, `540b761` (docs: diary paragraph at the end of 12.11 and notes in the review, with the round 4 and 4b results in all four groups per part, the per-mutant record, counts 491 executions / 489 distinct), `c6ac189` (test: the helper guarantee tests of `TearDownKeyStateGuaranteesTest` renamed G1..G6 -> H1..H6 because the label clashed with the G-series of `AdoptionAfterFailedCommitTest` and `DiscardNeverForConfiguredVaultTest`; names and comments only), `822a067` (docs: dated note with the old -> new mapping at the end of 12.11). In this handoff and in the round 4 and 4b files the helper-test labels G1 to G6 mean H1 to H6 (the 4b result files cite the old names; not re-run, the tests changed only their names). Full uncached suite on `c6ac189`'s tree: 491 executions, 489 distinct, 0 failures, 0 errors, 0 skipped (counted from the result XML); the class alone 7 tests, 0 failures. The G1 red-run change was not stored (the run is in `evidence_helper_gaps/s_G1`). Owner decisions: the summary files are not committed (their content is in the history and the commit message); the owner handles the merge with `origin/main` (`2b67e144`, dependency bumps incl. composeBom 2026.01 may break the PR's CI); NOTHING is pushed and PR #31 is not fast-forwarded until the owner says. Remaining: this block and the memory notes are updated; scratch cleanup (ask first); P13 and the other open items as before."""
t2=t.replace(anchor,new)
cur=open(P,'rb').read()
assert hashlib.sha256(cur).hexdigest()==h0,'file changed under us'
tmp=P+'.tmp'; open(tmp,'wb').write(t2.encode('utf-8')); os.replace(tmp,P)
# prove undo restores byte for byte and NEWEST block unchanged
after=open(P,'rb').read().decode('utf-8')
undone=after.replace(new,anchor)
print('undo restores original byte for byte:',hashlib.sha256(undone.encode('utf-8')).hexdigest()==h0)
def newest(s):
    a=s.index('## NEWEST'); b=s.index('## RESUME HERE'); return s[a:b]
print('NEWEST block identical:',newest(after)==newest(t))
print('lines',len(orig.decode().split('\n')),'->',len(after.split('\n')))

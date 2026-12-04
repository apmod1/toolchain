import json,glob,sys
R='/home/vboxuser/toolchain/ci_artifacts/round4b_run1'
for b in sorted(glob.glob(R+'/mutation-baseline/*/baseline.json')):
    print(b.split('/')[-2], json.dumps(json.load(open(b)))[:600])
recs=[]
for f in sorted(glob.glob(R+'/mutation-shard-*/shard-*/shard-*.jsonl')):
    recs+= [json.loads(l) for l in open(f) if l.strip()]
print('records',len(recs))
print('keys',sorted(recs[0].keys()))
from collections import Counter
ids=Counter(r['id'] for r in recs); print('distinct',len(ids),'multi',{k:v for k,v in ids.items() if v>1})
print('parts',Counter(r['part'] for r in recs))
for r in recs:
    for k in ('targeted','full'):
        v=r.get(k)
        if v and (v.get('exit') is None or v.get('compile_error') or v.get('task_executed') is False): print('odd',r['id'],k,{x:v.get(x) for x in('exit','compile_error','task_executed','status')})
fulls=[r['id'] for r in recs if r.get('full') and r['full'].get('status')=='PASSED' and r['full'].get('tests_run')==491]
print('survived full 491:',sorted(set(fulls)))
s=json.load(open('/home/vboxuser/toolchain/ci_artifacts/round4b_run1_summary/summary.json')); print(json.dumps(s)[:300])

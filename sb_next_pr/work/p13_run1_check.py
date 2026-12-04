import json,glob
R='/home/vboxuser/toolchain/ci_artifacts/p13_run1/'
for b in sorted(glob.glob(R+'mutation-baseline/*/baseline.json')):
    j=json.load(open(b)); print(b.split('/')[-2],{k:(v['status'],v['tests_run'],v['exit'],v['task_executed'],v['seconds']) for k,v in j.items() if isinstance(v,dict) and 'status' in v})
for l in open(R+'mutation-shard-0/shard-0/shard-0.jsonl'):
    r=json.loads(l); print('record id',r['id'],'part',r['part'],'run',r['run'],'seconds',r['seconds'],'git_status',repr(r['git_status'])[:40])
    f=r['full']; print({k:(v if k not in ('log','failing','teardown','cases') else '...') for k,v in f.items()})
    print(' failing:',f.get('failing')); print(' teardown:',f.get('teardown'))

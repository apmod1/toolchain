import json
for n in ('round4_summary_run1','round4b_summary_run1'):
    s=json.load(open(n+'.json')); print(n, list(s.keys()))
    for p,v in s['parts'].items():
        print(' part',p,'total',v['total'],{g:len(x) for g,x in v['groups'].items()}, {k:(len(x) if hasattr(x,'__len__') else x) for k,x in v.items() if k not in('groups','total')})
        print('  g1',' '.join(v['groups']['1'])); print('  g4',' '.join(v['groups']['4']))

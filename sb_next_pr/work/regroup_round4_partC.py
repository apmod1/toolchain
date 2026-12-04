#!/usr/bin/env python3
"""Regroups Part C of the round-4 results with VaultStatusFlowKeyAbsenceTest as the 'new' test (read-only).
usage: regroup_round4_partC.py <results dir that holds mutation-shard-*/shard-*/shard-*.jsonl>"""
import json,glob,sys
rows=[]
for p in glob.glob(sys.argv[1]+"/mutation-shard-*/shard-*/shard-*.jsonl"):
    for l in open(p):
        if l.strip(): rows.append(json.loads(l))
C=[r for r in rows if r["part"]=="C"]
g={1:[],2:[],3:[],4:[]}
for r in C:
    tf=r["targeted"]["failing"] if r.get("targeted") else []; ff=r["full"]["failing"] if r.get("full") else []
    new=lambda ts:any(t.startswith("VaultStatusFlowKeyAbsenceTest") for t in ts)
    if new(tf) or new(ff): g[1].append(r["id"])
    elif tf: g[2].append(r["id"])
    elif ff: g[3].append(r["id"])
    else: g[4].append(r["id"])
print("records",len(rows),"| Part C:",len(C))
print("groups (1 killed by VaultStatusFlowKeyAbsenceTest, 2 only other targeted, 3 only full suite, 4 survived):",{k:len(v) for k,v in g.items()},"sum",sum(len(v) for v in g.values()))
for k in (1,2,3,4): print("group",k,":"," ".join(sorted(g[k])))

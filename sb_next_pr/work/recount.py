#!/usr/bin/env python3
"""Recomputes every number quoted for the key-absence work from files. Read-only."""
import glob, re, os, time, collections
import xml.etree.ElementTree as ET
B="/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build/results"
W=os.path.expanduser("~/toolchain/sb_next_pr/work")
def tally(d):
    t=f=e=s=0; per={}
    for p in glob.glob(d+"/*.xml"):
        r=ET.parse(p).getroot(); a=int(r.get("tests"));b=int(r.get("skipped"));c=int(r.get("failures"));x=int(r.get("errors"))
        t+=a;s+=b;f+=c;e+=x; per[r.get("name").split(".")[-1]]=a
    return t,s,f,e,per
t,s,f,e,per=tally(B+"/CipherKey1-sb-tests3")
print("tests3 full suite (on disk now): files %d tests %d skipped %d failures %d errors %d"%(len(per),t,s,f,e))
print("  VaultStatusFlowKeyAbsenceTest tests:",per.get("VaultStatusFlowKeyAbsenceTest"))
print("  PendingAdoptionFlagSurvivesProviderResetTest tests:",per.get("PendingAdoptionFlagSurvivesProviderResetTest"))
def groups(path):
    g={}
    for m in re.finditer(r"^- ([SR]\d+_[a-z_0-9]+): group (\d)",open(path).read(),re.M): g[m.group(1)]=int(m.group(2))
    return g
first=groups(W+"/mutants_results_repo_absence.md"); rer=groups(W+"/mutants_results_repo_absence_rerun.md")
c1=collections.Counter(first.values()); print("first run (3-test class): n=%d"%len(first),dict(sorted(c1.items())))
print("rerun (7-test class):",rer)
final=dict(first); final.update(rer)
c2=collections.Counter(final.values()); print("final tally: n=%d"%len(final),dict(sorted(c2.items())),"sum",sum(c2.values()))
print("groups: 1=new class, 2=only other two classes, 3=only full suite, 4=survived full suite")
print("changed by rerun:",{k:(first[k],rer[k]) for k in rer})

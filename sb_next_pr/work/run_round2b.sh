#!/bin/bash
cd ~/toolchain && python3 sb13_round2b.py BASE M7b M11 > ~/toolchain/sb_next_pr/work/mut2b/driver.out 2>&1
for i in 1 2 3; do
  ~/toolchain/sb_build.sh /home/vboxuser/CipherKey1-sb-next --tests com.example.KeyInspectionOneUnitTest --tests com.example.AdoptionAfterFailedCommitTest | tail -1 | cut -c1-8
  M=/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build
  python3 - <<PY
import glob
import xml.etree.ElementTree as ET
t=0;bad=[]
for p in glob.glob("$M/results/CipherKey1-sb-next/*.xml"):
    for c in ET.parse(p).getroot().iter("testcase"):
        t+=1
        if c.find("failure") is not None or c.find("error") is not None: bad.append(c.get("name")[:70])
print("flaky run $i:",t,len(bad),bad)
PY
done > ~/toolchain/sb_next_pr/work/mut2b/flaky.out 2>&1

#!/bin/bash
# prints per-run: counts and failing testcase + first message line
python3 -I - "$1" <<'PY'
import sys,glob,xml.etree.ElementTree as ET
for f in glob.glob(sys.argv[1]+"/TEST-*.xml"):
    r=ET.parse(f).getroot(); print(r.get("tests"),"tests",r.get("failures"),"fail",r.get("errors"),"err")
    for tc in r.iter("testcase"):
        for k in list(tc.findall("failure"))+list(tc.findall("error")):
            print(" FAIL:",tc.get("name")[:60],"|",(k.get("message") or "")[:150].replace("\n"," "))
PY

import glob, xml.etree.ElementTree as ET
# usage: count.py <listing file>   writes one line per test case (class::name::outcome), prints totals and failures
import sys
rows = []
for p in glob.glob("/media/temp_storage/strongbox-build/out/app/test-results/testDebugUnitTest/TEST-*.xml"):
    for c in ET.parse(p).getroot().findall("testcase"):
        out = "failed" if c.find("failure") is not None or c.find("error") is not None else "skipped" if c.find("skipped") is not None else "passed"
        rows.append("%s::%s::%s" % (c.get("classname"), c.get("name"), out))
rows.sort()
open(sys.argv[1], "w").write("".join(r + "\n" for r in rows))
n = {k: sum(r.endswith("::" + k) for r in rows) for k in ("passed", "failed", "skipped")}
print("discovered", len(rows), "executed", n["passed"] + n["failed"], "failed", n["failed"], "skipped", n["skipped"])
print("\n".join(r for r in rows if r.endswith("::failed")))

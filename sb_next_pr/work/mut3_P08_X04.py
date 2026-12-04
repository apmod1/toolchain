import hashlib, os, runpy, subprocess, glob, sys
import xml.etree.ElementTree as ET
W="/home/vboxuser/CipherKey1-sb-mut3"
BUILD="/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
MUT={x[0]:x for x in runpy.run_path(os.path.expanduser("~/toolchain/sb14_mutants.py"))["M"]}
orig=open(F).read(); h0=hashlib.sha256(orig.encode()).hexdigest()
for mid in sys.argv[1:]:
    _,desc,edits=MUT[mid]
    s=orig
    for old,new in edits:
        assert s.count(old)==1, (mid, old[:60]); s=s.replace(old,new)
    assert s!=orig
    open(F,"w").write(s)
    try:
        p=subprocess.run(["bash","-c","~/toolchain/sb_build.sh %s --tests com.example.PendingAdoptionFlagSurvivesProviderResetTest"%W],capture_output=True,text=True)
    finally:
        open(F,"w").write(orig)
        assert hashlib.sha256(open(F).read().encode()).hexdigest()==h0
    d="%s/results/%s"%(BUILD,os.path.basename(W)); rows=[]
    for f in glob.glob(d+"/*PendingAdoptionFlag*.xml"):
        for tc in ET.parse(f).getroot().iter("testcase"):
            bad=tc.find("failure"); bad=bad if bad is not None else tc.find("error")
            rows.append((tc.get("name")[:70], "FAIL: "+(bad.get("message") or "")[:90] if bad is not None else "pass"))
    print("###",mid,desc,"| build rc",p.returncode,flush=True)
    for r in rows: print("  ",r,flush=True)
print("restored, hash ok")

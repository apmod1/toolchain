#!/usr/bin/env python3
# sb4: 2fe554a ensureForeignInstallMarker accepts only 32 lowercase hex (create-only). Control + S1-S7; class InstallIdFormatTest.
# Usage: python3 sb4_mutate.py   (no arguments; run from anywhere, edits the worktree file in place and restores it).
# Worktree /home/vboxuser/CipherKey1-strongbox; builds use GRADLE_USER_HOME on /media/temp_storage and the redirect init script.
# Results land in /home/vboxuser/toolchain/sb4_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb4_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
REQ='        require(FOREIGN_INSTALL_ID_REGEX.matches(installId)) { "installId must be 32 lowercase hex characters" }\n'
GUARD='        if (installId.isEmpty()) return\n'
COMMENT='        // Enforced when a marker is created only: deleting stays unvalidated so a leftover marker of any shape can be removed.\n'
TAIL='        // Report-only, as for the rate-limit keys.\n        getOrCreateRateLimitKey(alias)\n'
DELHEAD=GUARD+'        val keyStore = loadKeyStore()\n'
muts={
 "C0_control":orig,
 "S1_check_removed":sub(REQ,""),
 "S2_uppercase_allowed":sub('Regex("^[0-9a-f]{32}$")','Regex("^[0-9a-fA-F]{32}$")'),
 "S3_length_loosened":sub('Regex("^[0-9a-f]{32}$")','Regex("^[0-9a-f]{1,64}$")'),
 "S4_containsMatchIn":sub(REQ,'        require(FOREIGN_INSTALL_ID_REGEX.containsMatchIn(installId)) { "x" }\n'),
 "S5_validated_on_delete":sub(DELHEAD,DELHEAD+REQ),
 "S6_check_before_empty_guard":sub(GUARD+COMMENT+REQ,COMMENT+REQ+GUARD),
 "S7_check_after_key_created":sub(REQ,"").replace(TAIL,TAIL+REQ) if orig.count(TAIL)==1 else None,
}
res=[]
try:
  for name,src in muts.items():
    open(F,"w").write(src)
    cmd=f'cd {W} && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner && install -d -m 700 /media/temp_storage/owner-build /media/temp_storage/owner-build/out /media/temp_storage/owner-build/tmp && rm -rf /tmp/resource-loader* /media/temp_storage/owner-build/out/app/test-results; ./gradlew -I $HOME/toolchain/owner-build.init.gradle :app:testDebugUnitTest --tests com.example.InstallIdFormatTest --no-build-cache --no-daemon'
    p=subprocess.run(["bash","-c",cmd],capture_output=True,text=True)
    out=p.stdout+p.stderr
    open(f"{S}/{name}.log","w").write(out)
    failed=re.findall(r"InstallIdFormatTest > (.*) FAILED",out)
    res.append((name,p.returncode,failed,bool(re.search(r"^e: ",out,re.M)),"No space left" in out,"immutable workspace" in out,("testDebugUnitTest FROM-CACHE" in out) or ("testDebugUnitTest UP-TO-DATE" in out)))
    open(F,"w").write(orig)
    assert hashlib.sha256(open(F).read().encode()).hexdigest()==h0
finally:
  open(F,"w").write(orig)
with open(S+"/RESULT.txt","w") as r:
  r.write("file restored: %s\n"%(hashlib.sha256(open(F).read().encode()).hexdigest()==h0))
  for x in res: r.write(repr(x)+"\n")
  r.write("DONE\n")

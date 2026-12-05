#!/usr/bin/env python3
# sb1: c5341c1 legacy v1 key: deleteAliasVerified vs runCatching. Control + M1-M3; class LegacyKeyCleanupTest.
# Usage: python3 sb1_mutate.py   (no arguments; run from anywhere, edits the worktree file in place and restores it).
# Worktree /home/vboxuser/CipherKey1-strongbox; builds use GRADLE_USER_HOME on /media/temp_storage and the redirect init script.
# Results land in /home/vboxuser/toolchain/sb1_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, sys, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb1_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/StrongBoxKeyStoreManager.kt.edited")
new="        deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)\n"
assert orig.count(new)==1
muts={
 "C0_control_edited_unmutated":new,
 "M1_original_runCatching":"        if (keyStore.containsAlias(LEGACY_KEY_ALIAS)) {\n            runCatching { keyStore.deleteEntry(LEGACY_KEY_ALIAS) }\n        }\n",
 "M2_verified_but_swallowed":"        runCatching { deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS) }\n",
 "M3_cleanup_removed":"",
}
env=dict(os.environ)
res=[]
try:
  for name,rep in muts.items():
    open(F,"w").write(orig.replace(new,rep))
    cmd=f'cd {W} && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner && install -d -m 700 /media/temp_storage/owner-build /media/temp_storage/owner-build/out /media/temp_storage/owner-build/tmp && rm -rf /tmp/resource-loader* ; ./gradlew -I $HOME/toolchain/owner-build.init.gradle :app:testDebugUnitTest --tests com.example.LegacyKeyCleanupTest --no-build-cache --no-daemon'
    p=subprocess.run(["bash","-c",cmd],capture_output=True,text=True)
    out=p.stdout+p.stderr
    open(f"{S}/{name}.log","w").write(out)
    tests_done=re.findall(r"(\d+) tests completed",out)
    failed=re.findall(r"LegacyKeyCleanupTest > (.*) FAILED",out)
    compile_err=bool(re.search(r"^e: ",out,re.M))
    nospace="No space left" in out
    cached=("testDebugUnitTest FROM-CACHE" in out) or ("testDebugUnitTest UP-TO-DATE" in out)
    res.append((name,p.returncode,failed,compile_err,nospace,cached,"immutable workspace" in out))
    open(F,"w").write(orig)
    assert hashlib.sha256(open(F).read().encode()).hexdigest()==h0
finally:
  open(F,"w").write(orig)
with open(S+"/RESULT.txt","w") as r:
  r.write("file hash restored: %s\n"%(hashlib.sha256(open(F).read().encode()).hexdigest()==h0))
  for x in res: r.write(repr(x)+"\n")
  r.write("DONE\n")

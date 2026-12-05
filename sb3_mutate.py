#!/usr/bin/env python3
# sb3: c97a9f8 rateLimitKeyAlias rejects a bucketId ending in _g<digits>. Control + R1-R6; class RateLimitAliasCollisionTest.
# Usage: python3 sb3_mutate.py   (no arguments; run from anywhere, edits the worktree file in place and restores it).
# Worktree /home/vboxuser/CipherKey1-strongbox; builds use GRADLE_USER_HOME on /media/temp_storage and the redirect init script.
# Results land in /home/vboxuser/toolchain/sb3_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb3_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
REQ='            require(!VERSIONED_SUFFIX_REGEX.matches(bucketId)) { "bucketId must not end in _g<digits>" }\n'
muts={
 "C0_control":orig,
 "R1_check_removed":sub(REQ,""),
 "R2_only_above_gen0":sub(REQ,'            require(keyGen == 0L || !VERSIONED_SUFFIX_REGEX.matches(bucketId)) { "x" }\n'),
 "R3_only_at_gen0":sub(REQ,'            require(keyGen != 0L || !VERSIONED_SUFFIX_REGEX.matches(bucketId)) { "x" }\n'),
 "R4_overbroad_contains_g":sub(REQ,'            require(!bucketId.contains("_g")) { "x" }\n'),
 "R5_no_end_anchor":sub(REQ,'            require(!Regex("_g\\\\d+").containsMatchIn(bucketId)) { "x" }\n'),
 "R6_misses_empty_prefix":sub(REQ,'            require(!Regex("^.+_g\\\\d+$").matches(bucketId)) { "x" }\n'),
}
res=[]
try:
  for name,src in muts.items():
    open(F,"w").write(src)
    cmd=f'cd {W} && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner && install -d -m 700 /media/temp_storage/owner-build /media/temp_storage/owner-build/out /media/temp_storage/owner-build/tmp && rm -rf /tmp/resource-loader* /media/temp_storage/owner-build/out/app/test-results; ./gradlew -I $HOME/toolchain/owner-build.init.gradle :app:testDebugUnitTest --tests com.example.RateLimitAliasCollisionTest --no-build-cache --no-daemon'
    p=subprocess.run(["bash","-c",cmd],capture_output=True,text=True)
    out=p.stdout+p.stderr
    open(f"{S}/{name}.log","w").write(out)
    failed=re.findall(r"RateLimitAliasCollisionTest > (.*) FAILED",out)
    res.append((name,p.returncode,failed,bool(re.search(r"^e: ",out,re.M)),"No space left" in out,"immutable workspace" in out,("testDebugUnitTest FROM-CACHE" in out) or ("testDebugUnitTest UP-TO-DATE" in out)))
    open(F,"w").write(orig)
    assert hashlib.sha256(open(F).read().encode()).hexdigest()==h0
finally:
  open(F,"w").write(orig)
with open(S+"/RESULT.txt","w") as r:
  r.write("file restored: %s\n"%(hashlib.sha256(open(F).read().encode()).hexdigest()==h0))
  for x in res: r.write(repr(x)+"\n")
  r.write("DONE\n")

#!/usr/bin/env python3
# sb11: the repository call that discards the unadopted wrapping key on a Policy A refusal (SecureVaultRepository.configurePassword).
# Control + E1-E4; class VaultCreationKeyPolicyTest. Mutates SecureVaultRepository.kt (NOT StrongBoxKeyStoreManager.kt).
# Usage: python3 sb11_mutate.py   (all);  ONLY=C0_control,E1_call_removed TAG=name python3 sb11_mutate.py   (subset).
# Worktree /home/vboxuser/CipherKey1-strongbox; results in ~/toolchain/sb11_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/SecureVaultRepository.kt"
S="/home/vboxuser/toolchain/sb11_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
CALL = "                    runCatching { vaultSealer.discardUnadoptedWrappingKey() }\n"
LEVEL = "                val level = vaultSealer.getHardwareBackingLevel()\n                if (!level.isVerifiedHardware) {\n"
SECOND = ("                        runCatching { vaultSealer.deleteRateLimitBucketKeys(newForeignBucketId) }\n"
          "                        passwordChars.fill('\\u0000')\n")
MAIN=["VaultCreationKeyPolicyTest"]
def sub2(o,n,text):
    assert text.count(o)==1, o
    return text.replace(o,n)
muts={
 "C0_control":(orig,MAIN),
 "E1_call_removed":(sub(CALL,""),MAIN),
 "E2_discard_before_the_level_check":(sub2(LEVEL,"                val level = vaultSealer.getHardwareBackingLevel()\n                runCatching { vaultSealer.discardUnadoptedWrappingKey() }\n                if (!level.isVerifiedHardware) {\n",sub(CALL,"")),MAIN),
 "E3_extra_call_at_the_second_refusal_point":(sub(SECOND,"                        runCatching { vaultSealer.deleteRateLimitBucketKeys(newForeignBucketId) }\n                        runCatching { vaultSealer.discardUnadoptedWrappingKey() }\n                        passwordChars.fill('\\u0000')\n"),MAIN),
 "E4_call_not_wrapped_in_runCatching":(sub(CALL,"                    vaultSealer.discardUnadoptedWrappingKey()\n"),MAIN),
}
res=[]
try:
  for name,(src,classes) in muts.items():
    if os.environ.get('ONLY') and name not in os.environ['ONLY'].split(','): continue
    open(F,"w").write(src)
    flt=" ".join(f"--tests com.example.{c}" for c in classes)
    cmd=f'cd {W} && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner && install -d -m 700 /media/temp_storage/owner-build /media/temp_storage/owner-build/out /media/temp_storage/owner-build/tmp && rm -rf /tmp/resource-loader* /media/temp_storage/owner-build/out/app/test-results; ./gradlew -I $HOME/toolchain/owner-build.init.gradle :app:testDebugUnitTest {flt} --no-build-cache --no-daemon'
    p=subprocess.run(["bash","-c",cmd],capture_output=True,text=True)
    out=p.stdout+p.stderr
    open(f"{S}/{name}.log","w").write(out)
    failed=re.findall(r"\w+Test > (.*) FAILED",out)
    res.append((name,p.returncode,failed,bool(re.search(r"^e: ",out,re.M)),"No space left" in out,"immutable workspace" in out,("testDebugUnitTest FROM-CACHE" in out) or ("testDebugUnitTest UP-TO-DATE" in out)))
    open(F,"w").write(orig)
    assert hashlib.sha256(open(F).read().encode()).hexdigest()==h0
finally:
  open(F,"w").write(orig)
with open(S+("/RESULT_%s.txt" % os.environ["TAG"] if os.environ.get("TAG") else "/RESULT.txt"),"w") as r:
  r.write("file restored: %s\n"%(hashlib.sha256(open(F).read().encode()).hexdigest()==h0))
  for x in res: r.write(repr(x)+"\n")
  r.write("DONE\n")

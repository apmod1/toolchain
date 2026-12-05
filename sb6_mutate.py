#!/usr/bin/env python3
# sb6: 6177e8b same, rerun after the two regression pins were added. Control + T1-T4b, all killed; class KeyGenInvalidParamsFallbackTest.
# Usage: python3 sb6_mutate.py   (no arguments; run from anywhere, edits the worktree file in place and restores it).
# Worktree /home/vboxuser/CipherKey1-strongbox; builds use GRADLE_USER_HOME on /media/temp_storage and the redirect init script.
# Results land in /home/vboxuser/toolchain/sb6_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb6_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
C1='            } catch (_: InvalidAlgorithmParameterException) {\n                // init() rejected the StrongBox spec itself (a checked exception Kotlin does not make us catch)\n                // Fall through to TEE with unlockedDeviceRequired = true\n            }'
C2='            } catch (_: InvalidAlgorithmParameterException) {\n                // init() rejected the TEE + unlockedDeviceRequired spec itself; fall through to the surfaced downgrade\n            }'
INIT4='        keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = false))\n'
MAIN=["KeyGenInvalidParamsFallbackTest"]
EXT=["KeyGenInvalidParamsFallbackTest","KeyProtectionTruthfulnessTest","VaultCreationKeyPolicyTest","ExampleRobolectricTest","HardwareVaultSealerContractTest"]
muts={
 "C0_control":(orig,MAIN),
 "T1_step1_catch_removed":(sub(C1,"            }"),MAIN),
 "T2_step2_catch_removed":(sub(C2,"            }"),MAIN),
 "T3_step4_rethrows_other_type":(sub(INIT4,'        try {\n            keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = false))\n        } catch (e: InvalidAlgorithmParameterException) {\n            throw IllegalStateException("x", e)\n        }\n'),MAIN),
 "T4_step1_catch_broadened_to_Exception":(sub(C1,C1.replace("(_: InvalidAlgorithmParameterException)","(_: Exception)")),MAIN),
 "T4b_step2_catch_broadened_to_Exception":(sub(C2,C2.replace("(_: InvalidAlgorithmParameterException)","(_: Exception)")),MAIN),
}
res=[]
try:
  for name,(src,classes) in muts.items():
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
with open(S+"/RESULT.txt","w") as r:
  r.write("file restored: %s\n"%(hashlib.sha256(open(F).read().encode()).hexdigest()==h0))
  for x in res: r.write(repr(x)+"\n")
  r.write("DONE\n")

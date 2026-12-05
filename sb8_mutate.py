#!/usr/bin/env python3
# sb8: de3f329 SealedBlob compares by content, toString prints lengths, not a data class. Control + V1-V11; class SealedBlobEqualityTest.
# Usage: python3 sb8_mutate.py   (no arguments; run from anywhere, edits the worktree file in place and restores it).
# Worktree /home/vboxuser/CipherKey1-strongbox; builds use GRADLE_USER_HOME on /media/temp_storage and the redirect init script.
# Results land in /home/vboxuser/toolchain/sb8_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb8_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
TYPE='        if (other !is SealedBlob) return false\n'
EQ='        return iv.contentEquals(other.iv) && ciphertext.contentEquals(other.ciphertext)\n'
HASH='    override fun hashCode(): Int = 31 * iv.contentHashCode() + ciphertext.contentHashCode()\n'
TOSTR='    override fun toString(): String = "SealedBlob(iv=${iv.size} bytes, ciphertext=${ciphertext.size} bytes)"\n'
MAIN=["SealedBlobEqualityTest"]
muts={
 "C0_control":(orig,MAIN),
 "V1_toString_override_removed":(sub(TOSTR,""),MAIN),
 "V2_toString_prints_iv_bytes":(sub(TOSTR,'    override fun toString(): String = "SealedBlob(iv=${iv.contentToString()}, ciphertext=${ciphertext.size} bytes)"\n'),MAIN),
 "V3_toString_prints_ciphertext_bytes":(sub(TOSTR,'    override fun toString(): String = "SealedBlob(iv=${iv.size} bytes, ciphertext=${ciphertext.contentToString()})"\n'),MAIN),
 "V4_equals_casts_instead_of_is_check":(sub(TYPE,'        other as SealedBlob\n'),MAIN),
 "V5_equals_only_iv":(sub(EQ,'        return iv.contentEquals(other.iv)\n'),MAIN),
 "V6_equals_only_ciphertext":(sub(EQ,'        return ciphertext.contentEquals(other.ciphertext)\n'),MAIN),
 "V7_equals_reference_for_iv":(sub(EQ,'        return iv == other.iv && ciphertext.contentEquals(other.ciphertext)\n'),MAIN),
 "V8_hashCode_ignores_ciphertext":(sub(HASH,'    override fun hashCode(): Int = iv.contentHashCode()\n'),MAIN),
 "V9_hashCode_ignores_iv":(sub(HASH,'    override fun hashCode(): Int = ciphertext.contentHashCode()\n'),MAIN),
 "V10_hashCode_identity":(sub(HASH,'    override fun hashCode(): Int = System.identityHashCode(this)\n'),MAIN),
 "V11_data_modifier_restored":(sub("\nclass SealedBlob(\n","\ndata class SealedBlob(\n"),MAIN),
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

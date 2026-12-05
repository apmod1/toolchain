#!/usr/bin/env python3
# sb7: 1a11657 unseal/unsealRateLimit refuse a non-12-byte IV. Control + U1-U9; class SealedBlobIvLengthTest.
# Usage: python3 sb7_mutate.py   (no arguments; run from anywhere, edits the worktree file in place and restores it).
# Worktree /home/vboxuser/CipherKey1-strongbox; builds use GRADLE_USER_HOME on /media/temp_storage and the redirect init script.
# Results land in /home/vboxuser/toolchain/sb7_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb7_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
UNSEAL_HEAD='    override fun unseal(blob: SealedBlob, associatedData: ByteArray): ByteArray {\n        requireGcmIvLength(blob)\n'
UNSEAL_LOOKUP='        val keyStore = loadKeyStore()\n        val key = keyStore.getKey(KEY_ALIAS, null) as? SecretKey\n            ?: error("KeyStore wrapping key not found")\n'
RL_CALL='        requireGcmIvLength(blob)\n        val alias = rateLimitKeyAlias(bucketId, keyGen)\n'
RL_LOOKUP='        val keyStore = loadKeyStore()\n        val key = keyStore.getKey(alias, null) as? SecretKey\n            ?: error("KeyStore rate-limit key not found for $alias")\n'
CHECK='        require(blob.iv.size == GCM_IV_BYTES) { "GCM IV must be $GCM_IV_BYTES bytes" }\n'
MAIN=["SealedBlobIvLengthTest"]
muts={
 "C0_control":(orig,MAIN),
 "U1_check_removed_in_unseal":(sub(UNSEAL_HEAD,UNSEAL_HEAD.replace("        requireGcmIvLength(blob)\n","")),MAIN),
 "U2_check_removed_in_unsealRateLimit":(sub(RL_CALL,RL_CALL.replace("        requireGcmIvLength(blob)\n","")),MAIN),
 "U3_ge_instead_of_eq":(sub(CHECK,CHECK.replace("==",">=")),MAIN),
 "U4_le_instead_of_eq":(sub(CHECK,CHECK.replace("==","<=")),MAIN),
 "U5_wrong_constant_16":(sub("private const val GCM_IV_BYTES = 12","private const val GCM_IV_BYTES = 16"),MAIN),
 "U6_unseal_checks_after_key_lookup":(sub(UNSEAL_HEAD+UNSEAL_LOOKUP,UNSEAL_HEAD.replace("        requireGcmIvLength(blob)\n","")+UNSEAL_LOOKUP+"        requireGcmIvLength(blob)\n"),MAIN),
 "U7_unsealRateLimit_checks_after_key_lookup":(sub(RL_CALL+RL_LOOKUP,RL_CALL.replace("        requireGcmIvLength(blob)\n","")+RL_LOOKUP+"        requireGcmIvLength(blob)\n"),MAIN),
 "U8_only_rejects_empty":(sub(CHECK,'        require(blob.iv.isNotEmpty()) { "x" }\n'),MAIN),
 "U9_message_echoes_iv":(sub(CHECK,'        require(blob.iv.size == GCM_IV_BYTES) { "GCM IV must be $GCM_IV_BYTES bytes, got ${blob.iv.joinToString()}" }\n'),MAIN),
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

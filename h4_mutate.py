import subprocess,shutil,hashlib,re,glob,sys
F='/home/vboxuser/CipherKey1/app/src/main/java/com/example/crypto/SecureVaultRepository.kt'
orig=open(F,encoding='utf-8').read()
h=hashlib.sha256(orig.encode()).hexdigest()
start=orig.index('private suspend fun completeLocalPassphraseDecrypt(')
def mut(old,new):
    seg=orig[start:]
    assert seg.count(old)==1,old
    return orig[:start]+seg.replace(old,new)
LO='AuthLockDecision.LOCK_OVERTAKEN -> DecryptionResult.Failure(\n                reason = "Decryption aborted — vault was locked while verifying passphrase",\n                isAuthFailure = false\n            )'
M={
 'BASE_unmutated': orig,
 'H4_msg_and_flag': mut(LO,'AuthLockDecision.LOCK_OVERTAKEN -> DecryptionResult.Failure(\n                reason = "Authentication failed — incorrect passphrase",\n                isAuthFailure = true\n            )'),
 'H4c_msg_only': mut(LO,'AuthLockDecision.LOCK_OVERTAKEN -> DecryptionResult.Failure(\n                reason = "Authentication failed — incorrect passphrase",\n                isAuthFailure = false\n            )'),
 'H4d_flag_only': mut(LO,'AuthLockDecision.LOCK_OVERTAKEN -> DecryptionResult.Failure(\n                reason = "Decryption aborted — vault was locked while verifying passphrase",\n                isAuthFailure = true\n            )'),
}
env='. /home/vboxuser/toolchain/env.sh;'
try:
    for name,src in M.items():
        open(F,'w',encoding='utf-8').write(src)
        r=subprocess.run(env+'cd /home/vboxuser/CipherKey1 && ./gradlew testDebugUnitTest --tests com.example.TemporaryLeaseScrubTest --no-build-cache -q',shell=True,executable='/bin/bash',capture_output=True,text=True)
        fails=[]
        for x in glob.glob('/home/vboxuser/CipherKey1/app/build/test-results/testDebugUnitTest/*TemporaryLeaseScrubTest.xml'):
            fails=re.findall(r'<testcase name="([^"]+)"[^>]*>\s*<failure',open(x).read())
        comp='compil' in (r.stdout+r.stderr).lower() and 'error' in (r.stdout+r.stderr).lower() and not fails
        print(name,'KILLED' if fails else ('COMPILE?' if comp else ('PASSED' if name.startswith('BASE') else 'SURVIVED')),len(fails),[f[:60] for f in fails[:3]],flush=True)
finally:
    open(F,'w',encoding='utf-8').write(orig)
    print('restored',hashlib.sha256(open(F,encoding='utf-8').read().encode()).hexdigest()==h,flush=True)

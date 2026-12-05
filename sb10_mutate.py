#!/usr/bin/env python3
# sb10: removal of a key whose status cannot be persisted; unadopted marker, adoption in seal, discardUnadoptedWrappingKey.
# Control + Z1-Z6 (removal), A1-A7 (marker and adoption), D1-D7 (discard); classes UnadoptedWrappingKeyTest + ProtectionStatusCommitFailureTest.
# Usage: python3 sb10_mutate.py   (all);  ONLY=C0_control,A4_adopt_after_encrypting TAG=name python3 sb10_mutate.py   (subset, writes RESULT_<TAG>.txt).
# Worktree /home/vboxuser/CipherKey1-strongbox; results in ~/toolchain/sb10_results. Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb10_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
HELP = ("        try {\n            recordProtectionStatus(unlockedRequired, warning)\n        } catch (failure: Throwable) {\n"
        "            try {\n                deleteAliasVerified(loadKeyStore(), alias)\n            } catch (removal: Throwable) {\n"
        "                failure.addSuppressed(removal)\n            }\n            throw failure\n        }\n")
REC_TAIL = ("            .putString(PREF_PROTECTION_WARNING, warning)\n            .putBoolean(PREF_KEY_PROVISIONAL, true)\n            .commit()\n")
SEAL = ("        val key = getOrCreateKey()\n        adoptWrappingKey()\n        val cipher = Cipher.getInstance(TRANSFORMATION)\n"
        "        cipher.init(Cipher.ENCRYPT_MODE, key)\n        cipher.updateAAD(associatedData)\n        val encrypted = cipher.doFinal(plaintext)\n")
ADOPT_GUARD = "        if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)) return\n        val committed = metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, false).commit()\n"
ADOPT_THROW = ('        if (!committed) {\n            throw IllegalStateException("Failed to record that the wrapping key is in use")\n        }\n')
DISC_GUARD = ("        // Only a key this sealer generated and has not yet used. Anything else cannot be proven unused: leave it alone.\n"
              "        if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)) return\n")
DISC_BODY = ("        // The key goes first: if removing it fails this throws with the marker intact, and a later call tries again.\n"
             "        deleteAliasVerified(loadKeyStore(), KEY_ALIAS)\n        cachedUnlockedDeviceRequired = null\n        cachedWarning = null\n"
             "        val cleared = metaPrefs.edit().clear().commit()\n"
             "        if (!cleared || metaPrefs.all.isNotEmpty()) {\n"
             "            throw IllegalStateException(\"Failed to clear KeyStore protection metadata preferences\")\n        }\n")
CACHE = "        cachedUnlockedDeviceRequired = null\n        cachedWarning = null\n"
DELETE = "        deleteAliasVerified(loadKeyStore(), KEY_ALIAS)\n"
CLEAR = ("        val cleared = metaPrefs.edit().clear().commit()\n"
         "        if (!cleared || metaPrefs.all.isNotEmpty()) {\n"
         "            throw IllegalStateException(\"Failed to clear KeyStore protection metadata preferences\")\n        }\n")
MAIN=["UnadoptedWrappingKeyTest","ProtectionStatusCommitFailureTest"]
muts={
 "C0_control":(orig,MAIN),
 # ---- removal of a key whose status cannot be persisted (recordProtectionStatusOrRemoveKey)
 "Z1_removal_gone":(sub(HELP,HELP.replace("                deleteAliasVerified(loadKeyStore(), alias)\n","                Unit\n")),MAIN),
 "Z2_original_failure_swallowed":(sub(HELP,HELP.replace("            throw failure\n","")),MAIN),
 "Z3_removal_even_when_commit_succeeds":(sub(HELP,"        recordProtectionStatus(unlockedRequired, warning)\n        deleteAliasVerified(loadKeyStore(), alias)\n"),MAIN),
 "Z4_removal_of_wrong_alias":(sub(HELP,HELP.replace("deleteAliasVerified(loadKeyStore(), alias)","deleteAliasVerified(loadKeyStore(), LEGACY_KEY_ALIAS)")),MAIN),
 "Z5_removal_failure_not_attached":(sub(HELP,HELP.replace("                failure.addSuppressed(removal)\n","                Unit\n")),MAIN),
 "Z6_removal_failure_masks_original":(sub(HELP,"        try {\n            recordProtectionStatus(unlockedRequired, warning)\n        } catch (failure: Throwable) {\n            deleteAliasVerified(loadKeyStore(), alias)\n            throw failure\n        }\n"),MAIN),
 # ---- marker written with the status
 "A1_marker_not_written":(sub(REC_TAIL,REC_TAIL.replace("            .putBoolean(PREF_KEY_PROVISIONAL, true)\n","")),MAIN),
 "A1b_marker_written_false":(sub(REC_TAIL,REC_TAIL.replace("PREF_KEY_PROVISIONAL, true","PREF_KEY_PROVISIONAL, false")),MAIN),
 "A2_marker_in_a_separate_commit":(sub(REC_TAIL,REC_TAIL.replace("            .putBoolean(PREF_KEY_PROVISIONAL, true)\n","")).replace("        cachedWarning = warning\n    }\n","        cachedWarning = warning\n        metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, true).commit()\n    }\n",1),MAIN),
 # ---- adoption in seal
 "A3_seal_does_not_adopt":(sub(SEAL,SEAL.replace("        adoptWrappingKey()\n","")),MAIN),
 "A4_adopt_after_encrypting":(sub(SEAL,SEAL.replace("        adoptWrappingKey()\n","")+"        adoptWrappingKey()\n"),MAIN),
 "A5_adopt_commits_on_every_seal":(sub(ADOPT_GUARD,"        val committed = metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, false).commit()\n"),MAIN),
 "A6_adopt_treats_missing_marker_as_unadopted":(sub(ADOPT_GUARD,ADOPT_GUARD.replace("PREF_KEY_PROVISIONAL, false)) return","PREF_KEY_PROVISIONAL, true)) return",1)),MAIN),
 "A7_adopt_commit_failure_ignored":(sub(ADOPT_THROW,""),MAIN),
 # ---- discardUnadoptedWrappingKey
 "D1_key_not_deleted":(sub(DELETE,""),MAIN),
 "D2_marker_ignored":(sub(DISC_GUARD,""),MAIN),
 "D2b_missing_marker_counts_as_unadopted":(sub(DISC_GUARD,DISC_GUARD.replace("PREF_KEY_PROVISIONAL, false)) return","PREF_KEY_PROVISIONAL, true)) return")),MAIN),
 "D3_metadata_cleared_before_delete":(sub(DISC_BODY,CLEAR+DELETE+CACHE),MAIN),
 "D4_cache_not_reset":(sub(DISC_BODY,DISC_BODY.replace(CACHE,"")),MAIN),
 "D5_metadata_not_cleared":(sub(DISC_BODY,DISC_BODY.replace(CLEAR,"")),MAIN),
 "D6_failed_removal_swallowed":(sub(DISC_BODY,DISC_BODY.replace(DELETE,"        runCatching { deleteAliasVerified(loadKeyStore(), KEY_ALIAS) }\n")),MAIN),
 "D7_discards_the_legacy_alias":(sub(DISC_BODY,DISC_BODY.replace("KEY_ALIAS)","LEGACY_KEY_ALIAS)")),MAIN),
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

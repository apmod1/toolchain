#!/usr/bin/env python3
# sb9: metaPrefs commit failure must not steer generateKeyForAlias(): record status outside every fall-through try,
# step 3 catch narrowed to the helper's two exception types, cache written only after commit() returned true.
# Control + Y1-Y12; classes ProtectionStatusCommitFailureTest + KeyGenInvalidParamsFallbackTest.
# Usage: python3 sb9_mutate.py   (all);  ONLY=C0_control,Y11b_step2_records_for_rate_limit_keys TAG=name python3 sb9_mutate.py   (subset, writes RESULT_<TAG>.txt). Worktree /home/vboxuser/CipherKey1-strongbox; results in ~/toolchain/sb9_results.
# Check `git diff -- app/src/main` afterwards if the run was killed.
import subprocess, hashlib, shutil, re, os
W="/home/vboxuser/CipherKey1-strongbox"
F=W+"/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S="/home/vboxuser/toolchain/sb9_results"
orig=open(F).read()
h0=hashlib.sha256(orig.encode()).hexdigest()
shutil.copy(F,S+"/edited.kt")
def sub(old,new):
    assert orig.count(old)==1, old
    return orig.replace(old,new)
def blk(strongbox, bound, tel, warn):
    return ("            val key = generateKeyOrNull(keyGenerator, buildKeyGenSpec(alias, useStrongBox = %s, requireUnlockedDevice = %s))\n"
            "            if (key != null) {\n"
            "                if (%s) {\n"
            "                    recordProtectionStatus(unlockedRequired = %s, warning = %s)\n"
            "                }\n"
            "                return key\n"
            "            }\n") % (strongbox, bound, tel, "true" if bound=="true" else "false", warn)
S1 = blk("true","true","recordTelemetry","null")
S2 = blk("false","true","recordTelemetry","null")
S3 = blk("true","false","recordTelemetry","warningMsg")
def inside(strongbox, bound, warn, catch_all=False):
    tail = "            } catch (_: Throwable) {\n            }\n" if catch_all else "            } catch (_: ProviderException) {\n            } catch (_: InvalidAlgorithmParameterException) {\n            }\n"
    return ("            try {\n"
            "                keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = %s, requireUnlockedDevice = %s))\n"
            "                return keyGenerator.generateKey().also {\n"
            "                    if (recordTelemetry) {\n"
            "                        recordProtectionStatus(unlockedRequired = %s, warning = %s)\n"
            "                    }\n"
            "                }\n") % (strongbox, bound, "true" if bound=="true" else "false", warn) + tail
Y5_NEW = ("            val key = try {\n"
          "                keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = true, requireUnlockedDevice = false))\n"
          "                keyGenerator.generateKey()\n"
          "            } catch (_: Throwable) {\n"
          "                null\n"
          "            }\n"
          "            if (key != null) {\n"
          "                if (recordTelemetry) {\n"
          "                    recordProtectionStatus(unlockedRequired = false, warning = warningMsg)\n"
          "                }\n"
          "                return key\n"
          "            }\n")
REC_OLD = ("        val committed = metaPrefs.edit()\n"
           "            .putBoolean(PREF_UNLOCKED_DEVICE_REQUIRED, unlockedRequired)\n"
           "            .putString(PREF_PROTECTION_WARNING, warning)\n"
           "            .commit()\n"
           "        if (!committed) {\n"
           "            throw IllegalStateException(\"Failed to persist KeyStore protection telemetry\")\n"
           "        }\n"
           "        cachedUnlockedDeviceRequired = unlockedRequired\n"
           "        cachedWarning = warning\n")
Y6_NEW = ("        cachedUnlockedDeviceRequired = unlockedRequired\n"
          "        cachedWarning = warning\n"
          "        val committed = metaPrefs.edit()\n"
          "            .putBoolean(PREF_UNLOCKED_DEVICE_REQUIRED, unlockedRequired)\n"
          "            .putString(PREF_PROTECTION_WARNING, warning)\n"
          "            .commit()\n"
          "        if (!committed) {\n"
          "            throw IllegalStateException(\"Failed to persist KeyStore protection telemetry\")\n"
          "        }\n")
STEP4_OLD = ("        keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = false))\n"
             "        return keyGenerator.generateKey().also {\n")
STEP4_NEW = ("        return (generateKeyOrNull(keyGenerator, buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = false))\n"
             "            ?: throw ProviderException(\"no key\")).also {\n")
HELP_OLD = ("        } catch (_: ProviderException) {\n            null\n"
            "        } catch (_: InvalidAlgorithmParameterException) {\n            null\n        }\n")
MAIN=["ProtectionStatusCommitFailureTest","KeyGenInvalidParamsFallbackTest"]
muts={
 "C0_control":(orig,MAIN),
 "Y1_step3_record_inside_try_narrow":(sub(S3,inside("true","false","warningMsg")),MAIN),
 "Y2_step1_record_inside_try_narrow":(sub(S1,inside("true","true","null")),MAIN),
 "Y3_step2_record_inside_try_narrow":(sub(S2,inside("false","true","null")),MAIN),
 "Y4_step3_record_inside_try_Throwable":(sub(S3,inside("true","false","warningMsg",True)),MAIN),
 "Y5_step3_catch_Throwable_record_outside":(sub(S3,Y5_NEW),MAIN),
 "Y6_cache_written_before_commit":(sub(REC_OLD,Y6_NEW),MAIN),
 "Y7_step4_through_helper":(sub(STEP4_OLD,STEP4_NEW),MAIN),
 "Y8_helper_without_IAPE":(sub(HELP_OLD,"        } catch (_: ProviderException) {\n            null\n        }\n"),MAIN),
 "Y9_helper_catches_Exception":(sub(HELP_OLD,"        } catch (_: Exception) {\n            null\n        }\n"),MAIN),
 "Y10_failed_commit_ignored":(sub(REC_OLD,REC_OLD.replace("if (!committed) {","if (false) {")),MAIN),
 "Y11_step1_records_for_rate_limit_keys":(sub(S1,S1.replace("if (recordTelemetry) {","if (true) {")),MAIN),
 "Y11b_step2_records_for_rate_limit_keys":(sub(S2,S2.replace("if (recordTelemetry) {","if (true) {")),MAIN),
 "Y11c_step3_records_for_rate_limit_keys":(sub(S3,S3.replace("if (recordTelemetry) {","if (true) {")),MAIN),
 "Y12_step3_does_not_record":(sub(S3,S3.replace("                    recordProtectionStatus(unlockedRequired = false, warning = warningMsg)\n","                    Unit\n")),MAIN),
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

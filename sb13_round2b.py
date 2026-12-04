import hashlib, os, re, subprocess, sys, json, glob
import xml.etree.ElementTree as ET
W = os.environ.get("W", "/home/vboxuser/CipherKey1-sb-mut")
M = "/run/media/vboxuser/c7421b78-f98c-4980-b5e3-8d02f79bcc88/strongbox-build"
F = W + "/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
OUT = "/home/vboxuser/toolchain/sb_next_pr/work/mut2b"
CLASSES = "ReadOnlyKeyInspectionTest AdoptionAfterFailedCommitTest KeyInspectionConcurrencyTest DiscardNeverForConfiguredVaultTest RateLimitLastStepGuardTest UnadoptedWrappingKeyTest ProtectionMetadataOnDeleteTest ProtectionStatusCommitFailureTest KeyProtectionTruthfulnessTest VaultCreationKeyPolicyTest HardwareVaultSealerContractTest StatusCommitFailureViewsTest KeyInspectionGapTest KeyInspectionOneUnitTest".split()
orig = open(F).read()
h0 = hashlib.sha256(orig.encode()).hexdigest()

def rep(src, old, new, count=1):
    assert src.count(old) == count, (old, src.count(old))
    return src.replace(old, new)

G = "inspectWrappingKey().level == HardwareBackingLevel.UNKNOWN"
def m1(getter_sig):
    return lambda s: rep(s, getter_sig, getter_sig.replace("=", "= run { if (%s) prepareWrappingKey(); " % G, 1) ) if False else None
def getter_mut(s, name):
    if name == "level":
        return rep(s, "override fun getHardwareBackingLevel(): HardwareBackingLevel = inspectWrappingKey().level",
                   "override fun getHardwareBackingLevel(): HardwareBackingLevel { if (%s) prepareWrappingKey(); return inspectWrappingKey().level }" % G)
    if name == "bound":
        return rep(s, "override fun isUnlockedDeviceRequired(): Boolean = inspectWrappingKey().unlockedRequired",
                   "override fun isUnlockedDeviceRequired(): Boolean { if (%s) prepareWrappingKey(); return inspectWrappingKey().unlockedRequired }" % G)
    return rep(s, "override fun getKeyProtectionWarning(): String? {\n        val inspection = inspectWrappingKey()",
               "override fun getKeyProtectionWarning(): String? {\n        if (%s) prepareWrappingKey()\n        val inspection = inspectWrappingKey()" % G)

MUT = {}
MUT["M1a"] = ("getHardwareBackingLevel calls prepareWrappingKey when the key is absent", lambda s: getter_mut(s, "level"))
MUT["M1b"] = ("isUnlockedDeviceRequired calls prepareWrappingKey when the key is absent", lambda s: getter_mut(s, "bound"))
MUT["M1c"] = ("getKeyProtectionWarning calls prepareWrappingKey when the key is absent", lambda s: getter_mut(s, "warn"))
MUT["M2"] = ("inspectWrappingKey (all getters) deletes the legacy v1 key", lambda s: rep(s,
    "        try {\n            var keyExists = true", "        try {\n            deleteAliasVerified(loadKeyStore(), LEGACY_KEY_ALIAS)\n            var keyExists = true"))
MUT["M3"] = ("absent-key guard removed in readProtectionStatusLocked", lambda s: rep(s, "        if (!keyExists) return false to null\n", ""))
MUT["M4"] = ("wrapping monitor per instance", lambda s: rep(rep(s, "synchronized(WrappingMonitor)", "synchronized(instanceWrappingMonitor)", s.count("synchronized(WrappingMonitor)")),
    "    private val metaPrefs by lazy {", "    private val instanceWrappingMonitor = Any()\n\n    private val metaPrefs by lazy {"))
MUT["M5"] = ("one shared monitor for wrapping and rate-limit", lambda s: rep(s, "synchronized(RateLimitMonitor)", "synchronized(WrappingMonitor)", s.count("synchronized(RateLimitMonitor)")))
MUT["M6"] = ("deleteKeysExcept takes rate-limit monitor before wrapping monitor", lambda s: rep(s,
    "        synchronized(WrappingMonitor) {\n            synchronized(RateLimitMonitor) {\n                val keyStore = loadKeyStore()\n                val primaryAliases",
    "        synchronized(RateLimitMonitor) {\n            synchronized(WrappingMonitor) {\n                val keyStore = loadKeyStore()\n                val primaryAliases"))
MUT["M7"] = ("synchronized removed from inspectWrappingKey", lambda s: rep(s, "private fun inspectWrappingKey(): WrappingInspection = synchronized(WrappingMonitor) {", "private fun inspectWrappingKey(): WrappingInspection = run {"))
MUT["M8"] = ("synchronized removed from seal's lookup-and-adopt block", lambda s: rep(s, "val key = synchronized(WrappingMonitor) {\n            val wrappingKey", "val key = run {\n            val wrappingKey"))
def m9(s):
    s = rep(s, "        private var pendingAdoption = false\n", "")
    return rep(s, "    private val metaPrefs by lazy {", "    private var pendingAdoption = false\n\n    private val metaPrefs by lazy {")
MUT["M9"] = ("pendingAdoption per instance instead of companion", m9)
MUT["M10"] = ("pendingAdoption never set", lambda s: rep(s, "            pendingAdoption = true\n", "            pendingAdoption = false\n"))
MUT["M11"] = ("retry rule without metaPrefs.contains(PREF_KEY_PROVISIONAL)", lambda s: rep(s, "pendingAdoption && metaPrefs.contains(PREF_KEY_PROVISIONAL)", "pendingAdoption"))
MUT["M12"] = ("flag not cleared after successful adoption commit", lambda s: rep(s, "        }\n        pendingAdoption = false\n    }", "        }\n    }"))
MUT["M13"] = ("discard also acts when pendingAdoption is set", lambda s: rep(s, "if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)) return\n            // The key goes first", "if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false) && !pendingAdoption) return\n            // The key goes first"))
MUT["M14"] = ("fallback warning frozen on first read (per-instance field)", lambda s: rep(rep(s,
    '        val warning = if (isDeviceSecure()) {\n            "Key protection state unknown; re-seal recommended"\n        } else {\n            "No secure lock screen; unlocked-device key binding disabled"\n        }\n        return false to warning',
    '        val warning = frozenFallback ?: (if (isDeviceSecure()) {\n            "Key protection state unknown; re-seal recommended"\n        } else {\n            "No secure lock screen; unlocked-device key binding disabled"\n        }).also { frozenFallback = it }\n        return false to warning'),
    "    private val metaPrefs by lazy {", "    private var frozenFallback: String? = null\n\n    private val metaPrefs by lazy {"))
MUT["M15"] = ("rate-limit path: recordTelemetry guard removed at last step of generateKeyForAlias", lambda s: rep(s,
    "        return keyGenerator.generateKey().also {\n            if (recordTelemetry) {\n                recordProtectionStatusOrRemoveKey(alias, unlockedRequired = false, warning = warningMsg)\n            }\n        }",
    "        return keyGenerator.generateKey().also {\n            recordProtectionStatusOrRemoveKey(alias, unlockedRequired = false, warning = warningMsg)\n        }"))
MUT["M16"] = ("inspectWrappingKey outer catch returns UNKNOWN", lambda s: rep(s, "WrappingInspection(HardwareBackingLevel.UNVERIFIABLE, false, null)", "WrappingInspection(HardwareBackingLevel.UNKNOWN, false, null)"))
MUT["M17"] = ("prepareWrappingKey returns UNKNOWN on failure", lambda s: rep(s, "        } catch (_: Throwable) {\n            HardwareBackingLevel.UNVERIFIABLE\n        }\n    }\n\n    /** Inspection only: UNKNOWN when", "        } catch (_: Throwable) {\n            HardwareBackingLevel.UNKNOWN\n        }\n    }\n\n    /** Inspection only: UNKNOWN when"))
MUT["M18"] = ("warning has no level note for UNVERIFIABLE", lambda s: rep(s, 'HardwareBackingLevel.UNVERIFIABLE -> "Key protection level could not be verified"', "HardwareBackingLevel.UNVERIFIABLE -> null"))
MUT["M19"] = ("deleteKeysExcept does not clear pendingAdoption", lambda s: rep(s, "                    pendingAdoption = false\n                    val prefsCleared", "                    val prefsCleared"))
MUT["M20"] = ("adoption commit result ignored", lambda s: rep(s, "        val committed = metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, false).commit()\n        if (!committed) {", "        val committed = metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, false).commit()\n        if (false && !committed) {"))

MUT["M7b"] = ("inspectWrappingKey: only the key read is inside the monitor", lambda s: rep(rep(s,
    "private fun inspectWrappingKey(): WrappingInspection = synchronized(WrappingMonitor) {", "private fun inspectWrappingKey(): WrappingInspection = run {"),
    "                (loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey).also { keyExists = it != null }",
    "                synchronized(WrappingMonitor) { (loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey).also { keyExists = it != null } }"))
def g(tail, a, w):
    old = "                if (recordTelemetry) {\n                    recordProtectionStatusOrRemoveKey(alias, unlockedRequired = %s, warning = %s)\n                }\n                return key\n            }\n            // %s" % (a, w, tail)
    new = "                recordProtectionStatusOrRemoveKey(alias, unlockedRequired = %s, warning = %s)\n                return key\n            }\n            // %s" % (a, w, tail)
    return lambda s: rep(s, old, new)
MUT["M15-1"] = ("recordTelemetry guard removed at step 1", g("Fall through to TEE with unlockedDeviceRequired = true", "true", "null"))
MUT["M15-2"] = ("recordTelemetry guard removed at step 2", g("Device lacks a secure lock screen", "true", "null"))
MUT["M15-3"] = ("recordTelemetry guard removed at step 3", g("Fall through to TEE/Software without", "false", "warningMsg"))

def run(name, src):
    open(F, "w").write(src)
    args = ["--tests", ] 
    cl = []
    for c in CLASSES: cl += ["--tests", "com.example." + c]
    p = subprocess.run([os.path.expanduser("~/toolchain/sb_build.sh"), W] + cl, capture_output=True, text=True)
    open(F, "w").write(orig)
    assert hashlib.sha256(open(F).read().encode()).hexdigest() == h0
    log = open("%s/build-%s.log" % (M, os.path.basename(W)), errors="replace").read()
    open("%s/%s.log" % (OUT, name), "w").write(log[-6000:])
    failed, total, skipped = [], 0, 0
    for x in glob.glob("%s/results/%s/*.xml" % (M, os.path.basename(W))):
        for tc in ET.parse(x).getroot().iter("testcase"):
            total += 1
            if tc.find("failure") is not None or tc.find("error") is not None:
                failed.append(tc.get("classname").split(".")[-1] + " :: " + tc.get("name"))
            if tc.find("skipped") is not None: skipped += 1
    invalid = [k for k in ("immutable workspace", "No space left") if k in log] + (["compile error"] if re.search(r"^e: ", log, re.M) else [])
    r = dict(name=name, total=total, skipped=skipped, failed=sorted(failed), invalid=invalid, rc=p.stdout.strip()[:40])
    open(OUT + "/results.jsonl", "a").write(json.dumps(r) + "\n")
    return r

try:
    which = sys.argv[1:] or ["BASE"] + list(MUT)
    for n in which:
        if n == "BASE":
            run("BASE", orig); continue
        src = MUT[n][1](orig)
        assert src != orig
        run(n, src)
finally:
    open(F, "w").write(orig)

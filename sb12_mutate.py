import hashlib, os, re, subprocess
# sb12: VERSIONED_SUFFIX_REGEX must match across line terminators (RegexOption.DOT_MATCHES_ALL).
# Mutants: L1 MULTILINE instead of the flag; L2 flag on the creation check only; L3 flag on the parser only.
# The "flag removed" mutant is the unchanged code before the fix (5 of the 6 new tests failed there).
# Set M to the mount point of the build disk (the init script and test results live there).
W = os.environ.get("W", "/home/vboxuser/CipherKey1-sb-next")
M = os.environ.get("M", "/media/temp_storage/strongbox-build")
F = W + "/app/src/main/java/com/example/crypto/StrongBoxKeyStoreManager.kt"
S = "/home/vboxuser/toolchain/sb12_results"
os.makedirs(S, exist_ok=True)
orig = open(F).read()
h0 = hashlib.sha256(orig.encode()).hexdigest()
DEF = 'private val VERSIONED_SUFFIX_REGEX = Regex("^(.*)_g(\\\\d+)$", RegexOption.DOT_MATCHES_ALL)'
assert orig.count(DEF) == 1
CHECK = "require(!VERSIONED_SUFFIX_REGEX.matches(bucketId))"
PARSE = "VERSIONED_SUFFIX_REGEX.matchEntire(rest)"
assert orig.count(CHECK) == 1 and orig.count(PARSE) == 1
PLAIN = 'Regex("^(.*)_g(\\\\d+)$")'
muts = {
    "L1_multiline_instead_of_dotall": orig.replace(DEF, DEF.replace("RegexOption.DOT_MATCHES_ALL", "RegexOption.MULTILINE")),
    "L2_dotall_on_creation_check_only": orig.replace(PARSE, PLAIN + ".matchEntire(rest)"),
    "L3_dotall_on_parser_only": orig.replace(CHECK, "require(!" + PLAIN + ".matches(bucketId))"),
}
res = []
try:
    for name, src in muts.items():
        assert src != orig, name
        open(F, "w").write(src)
        cmd = ("cd %s && . ~/toolchain/env.sh && export GRADLE_USER_HOME=/media/temp_storage/gradle-home-owner && "
               "install -d -m 700 /media/temp_storage/owner-build /media/temp_storage/owner-build/out /media/temp_storage/owner-build/tmp && "
               "rm -rf /tmp/resource-loader* /media/temp_storage/owner-build/out/app/test-results; "
               "./gradlew -I $HOME/toolchain/owner-build.init.gradle :app:testDebugUnitTest "
               "--tests com.example.RateLimitAliasCollisionTest --no-build-cache --no-daemon --console=plain") % (W,)
        p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True)
        out = p.stdout + p.stderr
        open("%s/%s.log" % (S, name), "w").write(out)
        failed = re.findall(r"\w+Test > (.*) FAILED", out)
        res.append((name, p.returncode, failed, bool(re.search(r"^e: ", out, re.M)),
                    "No space left" in out, "immutable workspace" in out,
                    ("testDebugUnitTest FROM-CACHE" in out) or ("testDebugUnitTest UP-TO-DATE" in out)))
        open(F, "w").write(orig)
        assert hashlib.sha256(open(F).read().encode()).hexdigest() == h0
finally:
    open(F, "w").write(orig)
with open(S + "/RESULT.txt", "w") as r:
    r.write("file restored: %s\n" % (hashlib.sha256(open(F).read().encode()).hexdigest() == h0))
    for x in res:
        r.write(repr(x) + "\n")
    r.write("DONE\n")

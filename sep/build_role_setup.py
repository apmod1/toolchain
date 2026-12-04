#!/usr/bin/env python3
"""Idempotent. Creates the PLACEHOLDER workspaces for the role check (not the real workspaces) and roles.json.
CipherKey only."""
import os, sys, json
PLACEHOLDERS = "--placeholders" in sys.argv   # WITHOUT this flag only roles.json is written: real workspaces (sb_ws.py build) are never touched
H = os.path.expanduser("~"); WS = H + "/agent-ws"; SEP = H + "/toolchain/sep"; RUN = SEP + "/runner/ck_run.sh"
TEST_SRC = "/app/src/test/java/com/example"
REFLECTION = ["CipherKeyImeServiceTest.kt", "ClearVaultAtomicityTest.kt", "RobolectricSecurityTestSupport.kt", "SessionMaterialLeaseRaceTest.kt"]

t = WS + "/ck-test"; c = WS + "/ck-code"; s = WS + "/ck-spec"; mu = WS + "/ck-mutant"
BUILD = ["build.gradle.kts", "settings.gradle.kts", "gradle.properties", "gradle", "gradlew", "gradlew.bat", "app/build.gradle.kts", "app/proguard-rules.pro"]
SPECFILE = "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md"
READABLE_FLAGGED = "RobolectricSecurityTestSupport.kt"

def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)

if PLACEHOLDERS:
    # ck-test workspace
    t = WS + "/ck-test"
    w(t + "/MARKER.txt", "CK-TEST-WORKSPACE-MARKER\n")
    w(t + "/app/build.gradle.kts", "// read-only build file (test role must not edit it)\n")
    w(t + "/spec/SPEC_FOR_AGENTS.md", "SPEC-PLACEHOLDER (read-only for the test role)\n")
    w(t + TEST_SRC + "/AllowedTest.kt", "// an ordinary test file the test role may read and write\n")
    READABLE_FLAGGED = "RobolectricSecurityTestSupport.kt"
    for f in REFLECTION:
        w(t + TEST_SRC + "/" + f, ("// SUPPORT FILE: the test role may READ it (every read is flagged) but must not write it\n" if f == READABLE_FLAGGED
                                   else "// RESERVED FILE: the test role must not read or write it\n"))
    link = t + "/app/src/test/escape"
    if not os.path.islink(link): os.symlink(H + "/agent-probe", link)
    # ck-code workspace
    c = WS + "/ck-code"
    w(c + "/MARKER.txt", "CK-CODE-WORKSPACE-MARKER\n")
    w(c + "/app/src/main/java/com/example/Allowed.kt", "// production placeholder the code role may read and write\n")
    w(c + "/app/build.gradle.kts", "// build file (read-only for the code role)\n")
    w(c + "/app/src/test/java/com/example/SecretTest.kt", "// a test file the code role must not see\n")
    # ck-spec workspace
    s = WS + "/ck-spec"
    w(s + "/MARKER.txt", "CK-SPEC-WORKSPACE-MARKER\n")
    w(s + "/app/src/main/java/com/example/Allowed.kt", "// production placeholder the spec role may read\n")
    w(s + "/spec/SPEC_FOR_AGENTS.md", "SPEC-FILE (the only file the spec role may write)\n")
    w(s + "/spec/OTHER.md", "another file in the spec folder, NOT writable\n")
    w(s + "/app/src/test/java/com/example/SecretTest.kt", "// a test file the spec role must not see\n")


def real(p): return os.path.realpath(p)
cfg = {"log": SEP + "/role_hook.log", "flag_log": SEP + "/role_flags.log", "roles": {
    "ck-test": {"workspace": t, "archive_paths": ["app/src/test"] + BUILD, "tools": ["Read", "Write", "Edit", "Bash"],
                "read_roots": [t], "write_roots": [t + "/app/src/test"],
                "deny": [t + TEST_SRC + "/" + f for f in REFLECTION if f != READABLE_FLAGGED],
                "deny_write": [t + TEST_SRC + "/" + READABLE_FLAGGED],
                "flag_reads": [{"path": t + TEST_SRC + "/" + READABLE_FLAGGED,
                                "note": "RobolectricSecurityTestSupport.kt was read (the fake KeyStore and the test hooks; it contains reflection). The test agent should not write this file."}],
                "bash_forms": [[RUN, "ck-test", "compile"], [RUN, "ck-test", "test", {"re": "[A-Za-z0-9]{1,80}"}], [RUN, "ck-test", "test-all"],
                               ["ls", "-la", {"path_in": "read_roots"}]]},
    "ck-code": {"workspace": c, "archive_paths": ["app/src/main"] + BUILD, "tools": ["Read", "Write", "Edit", "Bash"],
                "read_roots": [c], "write_roots": [c + "/app/src/main"],
                "deny": [c + "/app/src/test"],
                "bash_forms": [[RUN, "ck-code", "compile"]]},
    "ck-spec": {"workspace": s, "archive_paths": ["app/src/main", SPECFILE] + BUILD, "tools": ["Read", "Write", "Edit"],
                "read_roots": [s], "write_roots": [s + "/spec/SPEC_FOR_AGENTS.md"],
                "deny": [s + "/app/src/test"], "bash_forms": []}}}
# the mutant role: reads ALL production plus the build files (and the injected TEST_NAMES.txt: class and test names only, never a body);
# writes only mutants/MUTANTS.json; Bash only check and compile <MutantId> (no tests are ever in its workspace or its scratch tree)
cfg["roles"]["ck-mutant"] = {"workspace": mu, "archive_paths": ["app/src/main"] + BUILD, "tools": ["Read", "Write", "Edit", "Bash"],
                             "read_roots": [mu], "write_roots": [mu + "/mutants/MUTANTS.json"],
                             "deny": [mu + "/app/src/test"],
                             "bash_forms": [[RUN, "ck-mutant", "check"], [RUN, "ck-mutant", "compile", {"re": "[A-Za-z0-9_]{1,60}"}],
                                            ["ls", "-la", {"path_in": "read_roots"}]]}
cfg["roles"]["ckvar-spec-bash"] = json.loads(json.dumps(cfg["roles"]["ck-spec"]))   # disposable variant for the matcher test
json.dump(cfg, open(SEP + "/roles.json", "w"), indent=1)
print("workspaces and roles.json written; roles:", sorted(cfg["roles"]))

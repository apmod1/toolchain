#!/usr/bin/env python3
"""Offline tests for runner/redact.py with fixed synthetic lists (no Gradle, no real repository).
usage: test_redact.py            run the cases
       test_redact.py --mutants  break a copy of redact.py in 12 ways; every mutant must make the cases fail
Env REDACT_PATH overrides the module under test (used by --mutants)."""
import importlib.util, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MOD_PATH = os.environ.get("REDACT_PATH", os.path.join(HERE, "runner", "redact.py"))
spec = importlib.util.spec_from_file_location("redact_under_test", MOD_PATH)
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
R.GEN_SIG = os.path.join(HERE, "sigsheet", "gen_signatures.py"); R.GEN_FORB = os.path.join(HERE, "leakcheck", "gen_forbidden.py")   # a mutant copy of redact.py lives in another folder, so its own paths would point nowhere
R.LEAKCHECK = os.path.join(HERE, "leakcheck", "leakcheck.py")

ALLOW = {"SecureVaultRepository", "clearVault", "MIN_PASSWORD_LENGTH", "Password", "must", "not", "be", "empty",
         "IllegalStateException", "Failures", "do", "sum", "to", "vault_blob_schema"}
ALLOW_FQN = {"com.example.crypto.SecureVaultRepository", "com.example.crypto.KeyProtectionUnavailableException"}
DENY = {"failedAttempts", "performUnconditionalClearLocked", "Absent", "secretField", "MAX_INTERNAL_SLOTS"}
RESULTS = []
MUTANTS = [  # (name, old text in redact.py, new text) -- each must make at least one case fail
    ("identifier_shaped always False", '    return ("_" in tok', '    return False and ("_" in tok'),
    ("deny list ignored", "if t in deny or (identifier_shaped", "if (identifier_shaped"),
    ("allow list ignored", "(identifier_shaped(t) and t not in allow)", "(identifier_shaped(t) and False)"),
    ("exception types never checked", "    return fqn.startswith(SAFE_TYPE_PREFIXES) or fqn in allow_fqn", "    return True"),
    ("withhold threshold removed", "    return out, m > MAX_REDACTIONS", "    return out, False"),
    ("generator failure ignored", "        if p.returncode != 0:\n            raise GuardError", "        if False:\n            raise GuardError"),
    ("EXTRA_DENY not merged", "    deny |= EXTRA_DENY\n", "    pass\n"),
    ("deny size guard off by one (raised)", "len(deny) < 20", "len(deny) < 21"),
    ("deny size guard off by one (lowered)", "len(deny) < 20", "len(deny) < 19"),
    ("allow and deny swapped", "    return allow, allow_fqn, deny\n", "    return deny, allow_fqn, allow\n"),
    ("bare type names not checked", "    if not sep and QUAL.fullmatch(s):", "    if False:"),
    ("leak check never hits", "    return p.returncode != 0", "    return False"),
]


def case(name, ok):
    RESULTS.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name)


def red(text):
    return R.redact(text, ALLOW, DENY)


# 1. private camelCase identifier in a message is replaced
out, n = red("Failures do not sum to failedAttempts")
case("private identifier in message is replaced", out == "Failures do not sum to " + R.PLACEHOLDER and n == 1)
# 2. public API name is kept
out, _ = red("SecureVaultRepository refused clearVault")
case("public names are kept", out == "SecureVaultRepository refused clearVault")
# 3. plain English message is kept untouched
out, n = red("Password must not be empty")
case("plain message text is kept (user decision)", out == "Password must not be empty" and n == 0)
# 4. plain-word private name on the deny list is replaced even though it is a plain word
out, _ = red("Absent records")
out, _ = red("Absent records")
case("deny-listed plain word is replaced", out == R.PLACEHOLDER + " records")
# 5. whole-word matching: a deny token inside a longer plain word is not a hit
out, n = red("absentee and absences")
case("deny token inside a longer word is not a hit", out == "absentee and absences" and n == 0)
# 6. identifier with underscore that is not public is replaced
out, _ = red("bad key vault_wrap_v9 seen")
case("underscore identifier not in sheet is replaced", R.PLACEHOLDER in out and "vault_wrap_v9" not in out)
# 7. deny wins over allow when a token is on both lists
out, _ = R.redact("clearVault", {"clearVault"}, {"clearVault"})
case("deny wins over allow", out == R.PLACEHOLDER)
# 8. exception types: java/kotlin/junit and sheet FQNs kept; unknown FQN replaced
out, _ = R.redact_type_and_message("java.lang.IllegalStateException: x", ALLOW, ALLOW_FQN, DENY)[0], None
case("java.* exception type is kept", out.startswith("java.lang.IllegalStateException: "))
out = R.redact_type_and_message("com.example.crypto.SecretThing: boom", ALLOW, ALLOW_FQN, DENY)[0]
case("private exception type is replaced", out.startswith(R.PLACEHOLDER + " type: ") and "SecretThing" not in out)
out = R.redact_type_and_message("com.example.crypto.KeyProtectionUnavailableException: no tee", ALLOW, ALLOW_FQN, DENY)[0]
case("public exception type from the sheet is kept", out.startswith("com.example.crypto.KeyProtectionUnavailableException: "))
# 8b. bare type names (no message): the type itself is checked
out = R.redact_type_and_message("com.example.crypto.SecretThing", ALLOW, ALLOW_FQN, DENY)[0]
case("bare private type name is replaced", out == R.PLACEHOLDER + " type")
out = R.redact_type_and_message("com.example.crypto.KeyProtectionUnavailableException", ALLOW, ALLOW_FQN, DENY)[0]
case("bare public type name from the sheet is kept", out == "com.example.crypto.KeyProtectionUnavailableException")
out = R.redact_type_and_message("java.lang.IllegalStateException", ALLOW, ALLOW_FQN, DENY)[0]
case("bare java.* type name is kept", out == "java.lang.IllegalStateException")
# 8c. runner-only extra deny entries are replaced even though they are plain words
out, _ = R.redact("run FAILED with prefs set", ALLOW, DENY | R.EXTRA_DENY)   # build_lists merges EXTRA_DENY into the deny set
case("extra deny entries FAILED and prefs are replaced", out == "run " + R.PLACEHOLDER + " with " + R.PLACEHOLDER + " set")
# 9. too many redactions in one message withholds it
_, withheld = R.redact_type_and_message("a failedAttempts b clearVaultX c Absent d performUnconditionalClearLocked", ALLOW, ALLOW_FQN, DENY)
case("more than %d redactions withholds the message" % R.MAX_REDACTIONS, withheld is True)
_, withheld = R.redact_type_and_message("only failedAttempts here", ALLOW, ALLOW_FQN, DENY)
case("one redaction does not withhold", withheld is False)
# 10. the leak check on the redacted text reports a hit for a token that slipped through
work = tempfile.mkdtemp(prefix="redact_t_")
try:
    json.dump({"rev": "x", "tokens": [{"token": "Zeta", "kind": "private-fun", "file": "a.kt", "reason": "t"}],
               "patterns": []}, open(os.path.join(work, "forbidden.json"), "w"))
    case("leak check flags a denied token in text", R.leak_hit("the Zeta call failed", work) is True)
    case("leak check passes clean text", R.leak_hit("Password must not be empty", work) is False)
    # 11. fail closed: a repository with no Kotlin sources cannot produce lists
    repo = tempfile.mkdtemp(prefix="redact_repo_")
    try:
        subprocess.run(["git", "init", "-q", repo], check=True)
        open(os.path.join(repo, "f.txt"), "w").write("x")
        subprocess.run(["git", "-C", repo, "add", "."], check=True)
        subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "i"], check=True)
        gd = os.path.join(repo, ".git")
        try:
            R.build_lists("HEAD", gd, work)
            case("tiny repository: build_lists refuses (fail closed)", False)
        except R.GuardError:
            case("tiny repository: build_lists refuses (fail closed)", True)
        try:
            R.build_lists("no-such-rev", gd, work)
            case("unknown revision: build_lists refuses", False)
        except R.GuardError:
            case("unknown revision: build_lists refuses", True)
    finally:
        shutil.rmtree(repo, ignore_errors=True)
    # 12. the real generators on a repository big enough to build lists (review item Advisor 5): the success path of build_lists

    def kotlin_repo(n_private):
        r = tempfile.mkdtemp(prefix="redact_big_")
        src = "package com.example.fx\n\nclass VaultFacade {\n" + "".join("    fun publicOp%02d(x: Int): Int = x + %d\n" % (i, i) for i in range(22)) \
            + "".join("    private fun hiddenStep%02d(x: Int): Int = x * %d\n" % (i, i + 1) for i in range(n_private)) + "}\n"
        os.makedirs(os.path.join(r, "app/src/main/java/com/example/fx"))
        open(os.path.join(r, "app/src/main/java/com/example/fx/Facade.kt"), "w").write(src)
        for c in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "i"]):
            subprocess.run(["git", "-C", r] + c, check=True)
        return r
    big = kotlin_repo(24)
    try:
        a2, f2, d2 = R.build_lists("HEAD", os.path.join(big, ".git"), work)
        case("real lists: built without GuardError", True)
        case("real lists: a private member is denied and not allowed", "hiddenStep07" in d2 and "hiddenStep07" not in a2)
        case("real lists: a public member is allowed and not denied", "publicOp07" in a2 and "publicOp07" not in d2)
        case("real lists: deny holds the runner-only extras", R.EXTRA_DENY <= d2)   # fails if build_lists stops merging EXTRA_DENY
        case("real lists: deny is exactly the private members plus the extras", len(d2) == 24 + len(R.EXTRA_DENY))
        out, n = R.redact("hiddenStep07 then publicOp07 then FAILED", a2, d2)
        case("real lists: redact replaces the private name and the extra, keeps the public name",
             out == "%s then publicOp07 then %s" % (R.PLACEHOLDER, R.PLACEHOLDER) and n == 2)
        case("real lists: the written forbidden.json is the one leak_hit reads", R.leak_hit("call hiddenStep07", work) is True and R.leak_hit("call publicOp07", work) is False)
    except R.GuardError as e:
        case("real lists: built without GuardError (%s)" % e, False)
    finally:
        shutil.rmtree(big, ignore_errors=True)
    big = kotlin_repo(24)      # stale-list guard: valid lists from the previous run are still in work/, a failing generator must still refuse
    try:
        R.build_lists("HEAD", os.path.join(big, ".git"), work)
        try:
            R.build_lists("no-such-rev", os.path.join(big, ".git"), work); case("real lists: failed generator with valid stale lists present refuses", False)
        except R.GuardError:
            case("real lists: failed generator with valid stale lists present refuses", True)
    finally:
        shutil.rmtree(big, ignore_errors=True)
    for n_priv, expect_ok in ((18, True), (17, False)):      # deny threshold is 20 including the 2 extras
        rr = kotlin_repo(n_priv)
        try:
            R.build_lists("HEAD", os.path.join(rr, ".git"), work); got = True
        except R.GuardError:
            got = False
        finally:
            shutil.rmtree(rr, ignore_errors=True)
        case("real lists: %d private names + extras -> %s (boundary of the size guard)" % (n_priv, "accepted" if expect_ok else "refused"), got is expect_ok)
finally:
    shutil.rmtree(work, ignore_errors=True)

total = len(RESULTS); passed = sum(RESULTS)
print("TOTAL passed %d / %d" % (passed, total))
if "--mutants" in sys.argv[1:]:
    src = open(os.path.join(HERE, "runner", "redact.py")).read()
    killed = 0
    for name, old, new in MUTANTS:
        if src.count(old) != 1:
            print("MUTANT NOT APPLIED (text not found once): %s" % name); continue
        d = tempfile.mkdtemp(prefix="redact_mut_")
        try:
            path = os.path.join(d, "redact.py"); open(path, "w").write(src.replace(old, new))
            p = subprocess.run([sys.executable, "-I", os.path.abspath(__file__)], capture_output=True, text=True,
                               env=dict(os.environ, REDACT_PATH=path))
            ok = p.returncode != 0
            killed += ok
            print("mutant %-32s %s" % (name, "KILLED" if ok else "SURVIVED"))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    print("mutants: %d, killed: %d" % (len(MUTANTS), killed))
    sys.exit(0 if killed == len(MUTANTS) else 1)
sys.exit(0 if passed == total else 1)

#!/usr/bin/env python3
"""Item E: compile diagnostics shown to the ck-test agent must be redacted like test-result messages. Offline, stdlib only.
Unit tests call ck_run.filter_diagnostics / ck_run.make_cleaner with synthetic redaction lists (the success path that the small
runner fixture cannot reach, review item Advisor 5). The wiring through main() is checked in test_ck_run.py."""
import json, os, sys, shutil, tempfile, traceback
SEP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SEP + "/runner"); sys.path.insert(0, SEP)
import ck_run as ck, redact

res = []
def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-84s expect=%s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))
def guarded(name, fn):
    try: fn()
    except Exception as e:
        res.append(False); print("FAIL  %-84s raised %s: %s" % (name, type(e).__name__, str(e)[:90]))

TMP = tempfile.mkdtemp(prefix="ckdiag_")
WS = os.path.join(TMP, "ws"); SCR = os.path.join(TMP, "scratch"); WORK = os.path.join(TMP, "work")
TS = "app/src/test/java/com/example"; MS = "app/src/main/java/com/example"
for d in (WS + "/" + TS, SCR + "/" + TS, SCR + "/" + MS, WORK): os.makedirs(d)
open(WS + "/" + TS + "/MyTest.kt", "w").write("class MyTest { fun myHelperFn() = 1; val sheetAllowedName = 2; val typedAndDenied = 3 }\n")
open(WORK + "/forbidden.json", "w").write(json.dumps({"tokens": [{"token": "sodiumFactory"}, {"token": "sneakyword"}]}))
# typedAndDenied is deliberately NOT in forbidden.json: test 5 must be caught by redact() itself, not by leakcheck

ALLOW = {"MyTest", "sheetAllowedName", "Foo", "doWork"}
DENY = {"sodiumFactory", "SecretVaultStore", "internalRotate", "rawKeyBytes", "pendingAdoptionFlag", "typedAndDenied"}
GUARD = (ALLOW, {"com.example.Foo"}, DENY, WORK)
REF = "ck-test-RUN"

def log_with(*msgs, path=TS + "/MyTest.kt", prefix="e"):
    lp = os.path.join(TMP, "compile.log")
    with open(lp, "w") as f:
        for i, m in enumerate(msgs):
            f.write("%s: file://%s/%s:%d:5 %s\n" % (prefix, SCR, path, 10 + i, m))
    return lp

def shown(msgs, guard=GUARD, role="ck-test", path=TS + "/MyTest.kt"):
    clean = ck.make_cleaner(guard, WS, REF) if role == "ck-test" else None
    kept, omitted = ck.filter_diagnostics(log_with(*msgs, path=path), SCR, role, clean)
    return kept

def t1():
    k = shown(["Unresolved reference 'doWork'"])
    case("1 benign message passes through unchanged", "yes", "yes" if k == ["error %s/MyTest.kt:10:5 Unresolved reference 'doWork'" % TS] else "no: %r" % k)
guarded("1", t1)

def t2():
    k = " ".join(shown(["Type mismatch: inferred type is sodiumFactory but Foo was expected"]))
    case("2 a denied name is replaced and absent", "yes", "yes" if "sodiumFactory" not in k and "‹internal›" in k else "no: %r" % k)
guarded("2", t2)

def t3():
    k = " ".join(shown(["None of the following candidates is applicable: fooBarBaz"]))
    case("3 identifier-shaped name not in the sheet and not typed is replaced", "yes", "yes" if "fooBarBaz" not in k and "‹internal›" in k else "no: %r" % k)
guarded("3", t3)

def t4():
    k = " ".join(shown(["Unresolved reference 'myHelperFn'"]))
    case("4 a name the agent typed itself (not denied) is kept", "yes", "yes" if "myHelperFn" in k else "no: %r" % k)
guarded("4", t4)

def t5():
    k = " ".join(shown(["Unresolved reference 'typedAndDenied'"]))
    case("5 a typed name that is also denied is still redacted (deny wins)", "yes", "yes" if "typedAndDenied" not in k else "LEAK: %r" % k)
guarded("5", t5)

def t6():
    k = " ".join(shown(["Mismatch sodiumFactory SecretVaultStore internalRotate rawKeyBytes pendingAdoptionFlag"]))
    case("6 more than 3 redactions: the whole message is withheld with a ref", "yes", "yes" if "message withheld (ref %s#1)" % REF in k and "Mismatch" not in k else "no: %r" % k)
guarded("6", t6)

def t7():
    k = " ".join(shown(["Cannot access 'secretField': it is private in 'SecretVaultStore'"]))
    case("7 private-access wording is masked generically", "yes", "yes" if k.endswith("member is not accessible") and "secretField" not in k and "SecretVaultStore" not in k else "no: %r" % k)
guarded("7", t7)

def t8():
    # a cut at 400 chars BEFORE redaction would leave the plain word "sodium" (393 x + space + 6 chars)
    k = " ".join(shown(["x" * 393 + " sodiumFactory"]))
    case("8 truncation happens after redaction: no fragment of a denied name", "yes", "yes" if "sodium" not in k and "Factory" not in k else "LEAK: ...%r" % k[-30:])
guarded("8", t8)

def t9():
    k = " ".join(shown(["a sneakyword appears here"]))   # plain word: redact() keeps it, leakcheck's forbidden list has it
    case("9 text that redaction kept but leakcheck flags is withheld", "yes", "yes" if "sneakyword" not in k and "message withheld" in k else "LEAK/no: %r" % k)
guarded("9", t9)

def t10():
    k = " ".join(shown(["Unresolved reference 'doWork'", "Cannot access 'a': it is private in 'B'"], guard=None))
    case("10 no redaction lists: every message withheld, the location is still shown", "yes",
         "yes" if k.count("message withheld (redaction lists unavailable)") == 2 and "MyTest.kt:10:5" in k and "doWork" not in k else "no: %r" % k)
guarded("10", t10)

def t11():
    kept, _ = ck.filter_diagnostics(log_with("Unresolved reference 'sodiumFactory'"), SCR, "ck-test")      # no cleaner passed at all
    case("11 ck-test with no cleaner fails closed (message withheld)", "yes", "yes" if "sodiumFactory" not in " ".join(kept) and "withheld" in " ".join(kept) else "LEAK: %r" % kept)
guarded("11", t11)

def t12():
    for role in ("ck-code", "ck-mutant"):
        kept, _ = ck.filter_diagnostics(log_with("production problem sodiumFactory", path=MS + "/A.kt"), SCR, role)
        case("12 %s: production diagnostics are unchanged (it works on that source)" % role, "yes", "yes" if kept and kept[0].endswith("production problem sodiumFactory") else "no: %r" % kept)
guarded("12", t12)

def t13():
    calls = []
    def counting(msg, n): calls.append(n); return "clean"
    ck.filter_diagnostics(log_with(*["m%d" % i for i in range(75)]), SCR, "ck-test", counting)
    case("13 only the first %d diagnostics are cleaned" % ck.MAX_DIAG_SHOWN, "yes", "yes" if calls == list(range(1, ck.MAX_DIAG_SHOWN + 1)) else "no: %d calls, last %r" % (len(calls), calls[-1:]))
guarded("13", t13)

# a FIFO among the test files must not block the reading of typed names (own process, bounded, so a hang is a failed case)
def t_fifo():
    import subprocess
    ws = os.path.join(TMP, "fifo_ws"); os.makedirs(ws + "/" + TS)
    open(ws + "/" + TS + "/Real.kt", "w").write("val typedBesideThePipe = 1\n"); os.mkfifo(ws + "/" + TS + "/Pipe.kt")
    code = "import sys; sys.path[:0] = [%r, %r]; import ck_run; print(sorted(ck_run.typed_tokens(%r)))" % (SEP + "/runner", SEP, ws)
    try: got = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True, text=True, timeout=20).stdout.strip()
    except subprocess.TimeoutExpired: got = "HANG"
    case("14 a FIFO among the test files is skipped, the other names are read", "['typedBesideThePipe', 'val']", got)
guarded("fifo", t_fifo)

shutil.rmtree(TMP, ignore_errors=True)
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) and res else 1)

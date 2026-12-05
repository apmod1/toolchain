#!/usr/bin/env python3
"""Offline unit test of spec_gate.py (the fixed-structure, citation, allow-list and overlap gate for SPEC_FOR_AGENTS.md).
Synthetic sheet, security spec and production source: no git, no generators. Prints one line per case and a total."""
import json, os, sys, re
SEP = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SEP); sys.path.insert(0, SEP + "/runner")
res = []
def case(name, expect, got):
    ok = expect == got; res.append(ok); print("%s  %-96s expect=%s got=%s" % ("PASS" if ok else "FAIL", name, expect, got))
try:
    import spec_gate as sg
except Exception as e:
    case("spec_gate imports", "yes", "no: %s: %s" % (type(e).__name__, e)); print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(1)

POLICY = json.load(open(SEP + "/spec_policy.json"))
SHEET = """# CipherKey observable signature sheet

## com.example.Vault

- Kind: class
- Constructor: `(Int, label: String = ...)`

### Functions

- `fun open(): Int`
- `fun lockVault()`

### Guarantees
- `Vault.lockVault`: Locking wipes every key held in memory before the call returns and never leaves a copy behind.

## com.example.Clock

- Kind: interface
"""
DOC = """# Security plan

## 0. Executive decision

### Invariants

| ID | Required invariant |
| --- | --- |
| S1 — Authorized wipe | text |
| S2 — Secure lock | text |

## 1. B1 — Only authorized vault wipes

### 4.1 Repository lock sequence

### A1 — S2 and S3 refined

- **S10 — Foreign throttle persistence.** text
"""
PROD = ["""package com.example
// The key is wrapped with a fresh random nonce before it is ever written to disk and never reused.
// Locking wipes every key held in memory before the call returns and never leaves a copy behind.
class Vault(private val engineHandle: Int) { private val hiddenQuokkaMarker = 1 }
"""]
tok = lambda t: set(re.findall(r"[A-Za-z_][A-Za-z0-9_$]*", t))
README_TXT = "# CipherKey\n\n## High-Level Overview\n\n### 2. Cryptographic Engine\n"
REVIEW_TXT = "# CipherKey security review\n\n### B1 - Authorized wipe only\n\n## 4. Lock hierarchy\n"
HISTORY_TXT = "# CipherKey security review record\n\n## 9. Test evidence\n\n### Mutation checks\n"
DOCS = {"SPEC": ("public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", DOC), "README": ("README.md", README_TXT),
        "REVIEW": ("docs/SECURITY_REVIEW_B1-B6.md", REVIEW_TXT), "HISTORY": ("docs/SECURITY_REVIEW_HISTORY_B1-B6.md", HISTORY_TXT)}
CTX = sg.Context(sheet_text=SHEET, doc_text=DOC, doc_path=DOCS["SPEC"][0], docs=DOCS, prod_texts=PROD,
                 allow=tok(SHEET), deny={"hiddenQuokkaMarker", "engineHandle", "clearEpoch"}, platform={"IllegalArgumentException"}, policy=POLICY)
VALID = """# SPEC FOR AGENTS

## com.example.Vault
- [R01] Opening the vault returns one. (cite: SIG com.example.Vault.open; SPEC S1)
- [R02] Locking wipes keys and a lock when already locked still invalidates earlier requests. (cite: SPEC S2; SIG com.example.Vault.lockVault)

## General
- [R03] A wrong passphrase must raise IllegalArgumentException after B1 rules apply. (cite: SPEC B1)
- [R04] Open returns one today and that is all the code shows. (cite: OBSERVED)
"""
def v(text, ctx=CTX): return sg.validate(text, ctx)
def bad(text, needle, ctx=CTX):
    try: r = v(text, ctx)
    except Exception as e: return "no: crash %s" % type(e).__name__
    return "yes" if r.problems and any(needle in p for p in r.problems) else "no: %r" % r.problems
def swap(a, b):
    assert a in VALID, "no-op swap in the test: %r" % a
    return VALID.replace(a, b)

# ---- the happy path
r = v(VALID)
case("valid spec passes with no problems", "yes", "yes" if r.problems == [] else "no: %r" % r.problems)
case("the OBSERVED rule is reported (and allowed through)", "yes", "yes" if r.observed == ["R04"] and r.rules == ["R01", "R02", "R03", "R04"] else "no: %r %r" % (r.observed, r.rules))

# ---- fixed structure
case("missing title is refused", "yes", bad(VALID.replace("# SPEC FOR AGENTS\n", ""), "title"))
case("a free prose paragraph is refused", "yes", bad(VALID + "\nThis is a free paragraph about how the vault works.\n", "line"))
case("a fenced code block is refused", "yes", bad(VALID + "\n```kotlin\nval x = 1\n```\n", "line"))
case("a markdown table row is refused", "yes", bad(VALID + "\n| a | b |\n", "line"))
case("a plain bullet without a rule id is refused", "yes", bad(VALID + "- just a bullet\n", "line"))
case("a rule before any section is refused", "yes", bad("# SPEC FOR AGENTS\n- [R01] Opening returns one. (cite: SPEC S1)\n", "section"))
case("an unknown section subject is refused", "yes", bad(swap("## com.example.Vault", "## com.example.Nope"), "section"))
case("a duplicate rule id is refused", "yes", bad(swap("[R02]", "[R01]"), "duplicate"))
case("an empty spec (no rules) is refused", "yes", bad("# SPEC FOR AGENTS\n\n## General\n", "no rules"))
case("a statement over the length cap is refused", "yes", bad(swap("Opening the vault returns one.", "Opening " + "the vault returns one " * 20), "too long"))
case("more rules than the cap is refused", "yes", bad("# SPEC FOR AGENTS\n\n## General\n" + "".join("- [R%03d] Opening returns one. (cite: SPEC S1)\n" % i for i in range(1, 400)), "rules"))
case("a file over the size cap is refused", "yes", bad(VALID + "\n" + "x" * 70000, "size"))
case("non-ASCII control characters are refused", "yes", bad(swap("returns one.", "returns one.\x07"), "line"))

# ---- citations
case("no citation is refused", "yes", bad(swap(" (cite: SPEC B1)", ""), "line"))
case("an empty citation is refused", "yes", bad(swap("(cite: SPEC S2; SIG com.example.Vault.lockVault)", "(cite: )"), "line"))
case("an unknown citation kind is refused", "yes", bad(swap("SPEC S1", "BLOG S1"), "citation"))
case("SPEC to an id that is not in the document is refused", "yes", bad(swap("SPEC S1", "SPEC S99"), "S99"))
for ref in ("S1", "S2", "S10", "B1", "4.1", "0", "1", "A1"):
    case("SPEC %s resolves against the document" % ref, "yes", "yes" if not v(VALID.replace("SPEC S1", "SPEC " + ref)).problems else "no: %r" % v(VALID.replace("SPEC S1", "SPEC " + ref)).problems)
case("SIG to a class that is not in the sheet is refused", "yes", bad(swap("SIG com.example.Vault.open", "SIG com.example.Ghost.open"), "Ghost"))
case("SIG to a member that is not in that class's block is refused", "yes", bad(swap("SIG com.example.Vault.open", "SIG com.example.Vault.nothing"), "nothing"))
case("SIG by unique simple class name resolves", "yes", "yes" if not v(swap("SIG com.example.Vault.open", "SIG Vault.open")).problems else "no")
case("OBSERVED combined with another citation is refused", "yes", bad(swap("(cite: OBSERVED)", "(cite: OBSERVED; SPEC S1)"), "OBSERVED"))

# ---- the other grounding documents: README, the current security review, the review history (each id is scoped to its own document)
def cites(c):
    try: return v(swap("(cite: SPEC B1)", "(cite: %s)" % c)).problems
    except Exception as e: return ["crash: %s" % type(e).__name__]
for c in ("README 2", "README High-Level-Overview", "REVIEW Lock-Hierarchy", "README high-level-overview", "README cryptographic-engine", "REVIEW B1", "REVIEW 4", "REVIEW lock-hierarchy", "HISTORY 9", "HISTORY test-evidence", "HISTORY mutation-checks", "SPEC S1; README 2; REVIEW B1"):
    case("citation '%s' resolves" % c, "yes", "yes" if not cites(c) else "no: %r" % cites(c))
for c, needle in (("README 99", "README 99"), ("REVIEW S1", "REVIEW S1"), ("HISTORY B1", "HISTORY B1"), ("SPEC high-level-overview", "SPEC high-level-overview"), ("BLOG 2", "citation")):
    case("citation '%s' is refused (ids are scoped to their own document)" % c, "yes", "yes" if any(needle in p for p in cites(c)) else "no: %r" % cites(c))
case("a configured document kind is read from the policy, not from code", "yes", "yes" if set(POLICY["documents"]) == {"SPEC", "README", "REVIEW", "HISTORY"} else "no: %r" % list(POLICY.get("documents", {})))

# ---- rules grounded only in README / REVIEW / HISTORY describe the code or its history, not intent: the result lists them
WK = v(swap("(cite: SPEC B1)", "(cite: README 2; REVIEW B1)"))
case("rules citing only README/REVIEW/HISTORY are listed as code-derived", "yes", "yes" if WK.code_only == ["R03"] else "no: %r" % getattr(WK, "code_only", None))
case("a rule with a SPEC or SIG citation is not listed (R01, R02) and neither is OBSERVED (it has its own list)", "yes", "yes" if "R01" not in WK.code_only and "R02" not in WK.code_only and "R04" not in WK.code_only else "no: %r" % WK.code_only)
WK2 = v(swap("(cite: SPEC B1)", "(cite: README 2; SPEC S1)"))
case("README plus SPEC is grounded (not listed)", "yes", "yes" if WK2.code_only == [] else "no: %r" % WK2.code_only)

# ---- allow-list tokens (names the sheet, the platform imports or a finding id do not cover are refused)
case("a name the sheet does not list is refused", "yes", bad(swap("Opening the vault returns one.", "Opening the vault calls unlistedHelperName and returns one."), "unlistedHelperName"))
case("a platform type from the production imports is allowed", "yes", "yes" if not v(VALID).problems else "no")
case("finding ids (B1, S10, A13, N1b) are allowed", "yes", "yes" if not v(swap("Opening the vault returns one.", "Opening the vault returns one as S10, A13 and N1b require.")).problems else "no")
case("a deny-listed name is refused and NOT echoed in the message", "yes",
     "yes" if v(swap("Opening the vault returns one.", "Opening the vault reads hiddenQuokkaMarker and returns one.")).problems and not any("hiddenQuokkaMarker" in p for p in v(swap("Opening the vault returns one.", "Opening the vault reads hiddenQuokkaMarker and returns one.")).problems) else "no")
case("a deny-listed name that also looks allowed (in the sheet allow set) is still refused", "yes",
     bad(swap("Opening the vault returns one.", "Opening the vault reads clearEpoch and returns one."), "denied", sg.Context(**dict(CTX.__dict__, allow=CTX.allow | {"clearEpoch"}))))
case("a public term on the policy's extra_vocabulary list is allowed", "yes", "yes" if not v(swap("Opening the vault returns one.", "Opening the vault returns one using Argon2."), sg.Context(**dict(CTX.__dict__, policy=dict(POLICY, extra_vocabulary=["Argon2"])))).problems else "no")
case("... and without it the same text is refused", "yes", bad(swap("Opening the vault returns one.", "Opening the vault returns one using Argon2."), "Argon2"))
case("the extra_vocabulary list cannot launder a deny-listed name", "yes", bad(swap("Opening the vault returns one.", "Opening the vault reads clearEpoch."), "denied", sg.Context(**dict(CTX.__dict__, policy=dict(POLICY, extra_vocabulary=["clearEpoch"])))))
case("hex hashes and colour codes are refused (not vocabulary)", "yes", bad(swap("returns one.", "returns one per c5341c1."), "c5341c1"))
case("plain English words are not gated", "yes", "yes" if not v(swap("Opening the vault returns one.", "Opening the vault quickly and quietly returns one.")).problems else "no")

# ---- verbatim-overlap tripwire (8 tokens), with the public sheet exempt
RUN8 = "wrapped with a fresh random nonce before it"
case("8 consecutive tokens copied from the production source are refused", "yes", bad(swap("Opening the vault returns one.", "Keys are %s here." % RUN8), "repeats"))
case("7 consecutive tokens are allowed", "yes", "yes" if not v(swap("Opening the vault returns one.", "Keys are wrapped with a fresh random nonce before here.")).problems else "no")
case("a run that also appears in the public sheet is allowed", "yes", "yes" if not v(swap("Opening the vault returns one.", "Locking wipes every key held in memory before the call returns.")).problems else "no")

# ---- the specification document is configurable (a rename must not silently break citations)
FILES = ["app/src/main/A.kt", "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", "README.md"]
case("document: the configured path is used when it exists", "yes", "yes" if sg.resolve_spec_document(FILES, POLICY) == POLICY["documents"]["SPEC"]["path"] else "no")
RENAMED = ["app/src/main/A.kt", "public/assets/aistudio/CipherKey_Security_Spec_B1-B7.md"]
try: got = "yes" if sg.resolve_spec_document(RENAMED, POLICY) == "public/assets/aistudio/CipherKey_Security_Spec_B1-B7.md" else "no"
except Exception as e: got = "crash: %s" % type(e).__name__
case("document: after a rename the single glob match is used", "yes", got)
try: sg.resolve_spec_document(RENAMED + ["public/assets/aistudio/Other_Security_Spec.md"], POLICY); got = "ACCEPTED"
except sg.GateError: got = "refused"
case("document: several glob matches are refused (ambiguous)", "refused", got)
try: sg.resolve_spec_document(["app/src/main/A.kt"], POLICY); got = "ACCEPTED"
except sg.GateError as e: got = "refused" if "spec_policy.json" in str(e) else "refused-without-hint"
case("document: none found is refused, and the message says where to fix it", "refused", got)
ALLF = ["app/src/main/A.kt", "README.md", "docs/SECURITY_REVIEW_B1-B6.md", "docs/SECURITY_REVIEW_HISTORY_B1-B6.md", "public/assets/aistudio/CipherKey_Security_Spec_B1-B6.md", "docs/Other.md"]
got = sg.resolve_documents(ALLF, POLICY)
case("documents: every configured kind resolves to its own path (REVIEW and HISTORY do not collide)", "yes", "yes" if got == {k: v_["path"] for k, v_ in POLICY["documents"].items()} else "no: %r" % got)
def resolve_try(files):
    try: return sg.resolve_documents(files, POLICY)
    except sg.GateError as e: return "refused: " + str(e)
r_ = resolve_try([f for f in ALLF if f != "README.md"] + ["README.rst"])
case("documents: README renamed to README.rst resolves through the glob", "yes", "yes" if isinstance(r_, dict) and r_["README"] == "README.rst" else "no: %r" % r_)
r_ = resolve_try([f for f in ALLF if f != "docs/SECURITY_REVIEW_B1-B6.md"] + ["docs/SECURITY_REVIEW_B1-B7.md"])
case("documents: the review renamed to ..._B7 resolves, and the history is not mistaken for it", "yes", "yes" if isinstance(r_, dict) and r_["REVIEW"].endswith("B1-B7.md") and r_["HISTORY"].endswith("HISTORY_B1-B6.md") else "no: %r" % r_)
r_ = resolve_try(ALLF + ["docs/SECURITY_REVIEW_B1-B7.md"] + [])
case("documents: after a rename a SECOND candidate makes the kind ambiguous: refused", "yes", "yes" if isinstance(resolve_try([f for f in ALLF if f != "docs/SECURITY_REVIEW_B1-B6.md"] + ["docs/SECURITY_REVIEW_B1-B7.md", "docs/SECURITY_REVIEW_X.md"]), str) else "no")
r_ = resolve_try([f for f in ALLF if f != "docs/SECURITY_REVIEW_HISTORY_B1-B6.md"])
case("documents: a configured document that is missing is refused, naming the kind and the policy", "yes", "yes" if isinstance(r_, str) and "HISTORY" in r_ and "spec_policy.json" in r_ else "no: %r" % r_)
rl = json.load(open(SEP + "/roles.json"))["roles"]["ck-spec"]["archive_paths"]
miss = [d["path"] for d in POLICY["documents"].values() if d["path"] not in rl]
case("policy and roles.json agree: every document in the policy is in ck-spec's archive_paths", "yes", "yes" if not miss else "no, roles.json lacks: %r" % miss)
case("the policy keeps the spec file path the role can write", "yes", "yes" if POLICY["spec_rel"] == "spec/SPEC_FOR_AGENTS.md" and any(w.endswith(POLICY["spec_rel"]) for w in json.load(open(SEP + "/roles.json"))["roles"]["ck-spec"]["write_roots"]) else "no")
print("TOTAL passed %d / %d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

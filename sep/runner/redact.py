#!/usr/bin/env python3
"""Redaction of test-result text before it reaches a test agent. stdlib only.

Two lists, both generated for the exact revision of the run (never reused from an earlier run):
  allow  = every identifier in the signature sheet (public API names, persisted keys) for that revision
  deny   = every token in the forbidden list (private/internal names) for that revision

A token in a message is kept only if it is NOT in deny AND (it is not identifier-shaped OR it is in allow).
Identifier-shaped = camelCase, contains '_' or '$', or mixes letters and digits. Plain words are kept unless denied.
An exception type is kept only if it is a java./kotlin./junit. type or its full name is in the sheet.

If either list cannot be generated or parsed, build_lists raises GuardError and the caller must withhold all messages.
"""
import json, os, re, subprocess, sys

SEP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAKCHECK = SEP + "/leakcheck/leakcheck.py"
GEN_SIG = SEP + "/sigsheet/gen_signatures.py"
GEN_FORB = SEP + "/leakcheck/gen_forbidden.py"
PLACEHOLDER = "‹internal›"        # ‹internal›
# Extra runner-only deny entries (not in forbidden.json: short/plain words would cause leak-check false hits there).
# Measured 2026-12-05: zero whole-word matches in production message strings and app string literals; no logging path found.
EXTRA_DENY = {"FAILED", "prefs"}
SAFE_TYPE_PREFIXES = ("java.", "kotlin.", "org.junit.", "junit.")
MAX_REDACTIONS = 3                           # more than this in one message -> the whole message is withheld
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
QUAL = re.compile(r"^[A-Za-z_][\w$]*(?:\.[A-Za-z_][\w$]*)+$")


class GuardError(Exception):
    pass


def identifier_shaped(tok):
    return ("_" in tok or "$" in tok or re.search(r"[a-z][A-Z]", tok) is not None
            or re.search(r"[A-Za-z]\d|\d[A-Za-z]", tok) is not None)


def build_lists(rev, git_dir, work):
    """Generate the signature sheet and the forbidden list for rev into work/. Returns (allow, allow_fqn, deny)."""
    sig = os.path.join(work, "SIGNATURES.md"); forb = os.path.join(work, "forbidden.json")
    for cmd in ([sys.executable, "-I", GEN_SIG, "--rev", rev, "--out", sig, "--git-dir", git_dir],
                [sys.executable, "-I", GEN_FORB, "--rev", rev, "--git-dir", git_dir, "--out", forb]):
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            raise GuardError("generator failed: %s" % os.path.basename(cmd[2]))
    try:
        text = open(sig, encoding="utf-8").read()
        data = json.load(open(forb, encoding="utf-8"))
        deny = {t["token"] for t in data["tokens"] if isinstance(t.get("token"), str)}
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise GuardError("unreadable list: %s" % type(e).__name__)
    allow = set(IDENT.findall(text))
    allow_fqn = set(re.findall(r"[A-Za-z_][\w$]*(?:\.[A-Za-z_][\w$]*)+", text))
    deny |= EXTRA_DENY
    if len(allow) < 20 or len(deny) < 20:
        raise GuardError("list suspiciously small (allow %d, deny %d)" % (len(allow), len(deny)))
    return allow, allow_fqn, deny


def redact(text, allow, deny):
    """Returns (redacted text, number of tokens replaced)."""
    n = [0]

    def rep(m):
        t = m.group(0)
        if t in deny or (identifier_shaped(t) and t not in allow):
            n[0] += 1
            return PLACEHOLDER
        return t
    return IDENT.sub(rep, text), n[0]


def type_ok(fqn, allow_fqn):
    return fqn.startswith(SAFE_TYPE_PREFIXES) or fqn in allow_fqn


def redact_type_and_message(s, allow, allow_fqn, deny):
    """s is '<fqn>: <message>' or '<message>'. Returns (text, withheld)."""
    head, sep, rest = s.partition(": ")
    n = 0
    if not sep and QUAL.fullmatch(s):            # a bare type name (no message, e.g. "Caused by: com.example.Foo"): check the type too
        return (s if type_ok(s, allow_fqn) else PLACEHOLDER + " type"), False
    if sep and QUAL.match(head):
        if type_ok(head, allow_fqn):
            head_out = head                       # checked as a whole type name; not re-tokenised
        else:
            head_out = PLACEHOLDER + " type"; n += 1
        rest_out, m = redact(rest, allow, deny); n += m
        return head_out + sep + rest_out, n > MAX_REDACTIONS
    out, m = redact(s, allow, deny)
    return out, m > MAX_REDACTIONS


def leak_hit(text, work):
    """Runs leakcheck on the redacted message text. True when it reports a hit (or cannot run)."""
    forb = os.path.join(work, "forbidden.json")
    p = subprocess.run([sys.executable, "-I", LEAKCHECK, "--forbidden", forb, "-"], input=text,
                       capture_output=True, text=True)
    return p.returncode != 0


if __name__ == "__main__":
    print("library module: used by runner/ck_run.py; see test_redact.py")

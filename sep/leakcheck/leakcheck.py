#!/usr/bin/env python3 -I
"""leakcheck.py - report internal names (and line-number patterns) in texts.

    python3 -I leakcheck.py [--forbidden PATH] [--allow-file ALLOW.txt] FILE [FILE...]
    ... | python3 -I leakcheck.py -

Exit codes: 0 no hits, 1 hits, 2 usage or input error.
Whole-word, case-sensitive matching.  Only tokens that were HIT are printed.
ALLOW.txt: one token (or pattern name) per line, then '#' and a mandatory comment.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CTX = 40  # characters of context around a hit (including the hit itself if shorter)


def die(msg):
    sys.stderr.write("leakcheck: error: %s\n" % msg)
    sys.exit(2)


def load_forbidden(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as e:
        die("cannot read forbidden list %s: %s" % (path, e.strerror))
    except ValueError as e:
        die("forbidden list %s is not valid JSON: %s" % (path, e))
    if not isinstance(data, dict) or not isinstance(data.get("tokens"), list):
        die("forbidden list %s has no 'tokens' list" % path)
    return data


def load_allow(path):
    allowed = {}
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
    except OSError as e:
        die("cannot read allow file %s: %s" % (path, e.strerror))
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "#" not in line:
            die("allow file %s line %d: a '# comment' giving the reason is required" % (path, n))
        tok, comment = line.split("#", 1)
        tok, comment = tok.strip(), comment.strip()
        if not tok or not comment:
            die("allow file %s line %d: token and non-empty comment required" % (path, n))
        allowed[tok] = comment
    return allowed


def build_matchers(data):
    toks = {}
    for t in data["tokens"]:
        tok = t.get("token") if isinstance(t, dict) else None
        if tok:
            toks.setdefault(tok, t.get("kind", "token"))
    token_re = None
    if toks:
        alts = "|".join(re.escape(k) for k in sorted(toks, key=len, reverse=True))
        token_re = re.compile(r"(?<![A-Za-z0-9_$])(?:" + alts + r")(?![A-Za-z0-9_$])")
    pats = []
    for p in data.get("patterns", []):
        try:
            pats.append((p["name"], p.get("kind", "pattern"), re.compile(p["regex"])))
        except (KeyError, re.error) as e:
            die("bad pattern entry in forbidden list: %s" % e)
    return toks, token_re, pats


def context(line, start, end):
    """A window of about CTX characters of the line around the match."""
    total = max(CTX, end - start)
    a = max(0, start - (total - (end - start)) // 2)
    b = min(len(line), a + total)
    a = max(0, b - total)
    return line[a:b]


def scan(name, text, toks, token_re, pats):
    hits = []
    for ln, line in enumerate(text.split("\n"), 1):
        if token_re:
            for m in token_re.finditer(line):
                hits.append((name, ln, m.start(), m.group(0), toks[m.group(0)], context(line, m.start(), m.end())))
        for pname, pkind, rx in pats:
            for m in rx.finditer(line):
                hits.append((name, ln, m.start(), pname, pkind, context(line, m.start(), m.end())))
    return hits


def main(argv):
    forbidden = os.path.join(HERE, "forbidden.json")
    allow_path = None
    files = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--forbidden", "--allow-file"):
            if i + 1 >= len(argv):
                die("%s needs a value" % a)
            if a == "--forbidden":
                forbidden = argv[i + 1]
            else:
                allow_path = argv[i + 1]
            i += 2
            continue
        if a in ("-h", "--help"):
            print(__doc__)
            return 0
        if a.startswith("--") or (a.startswith("-") and a != "-"):
            die("unknown option %s" % a)
        files.append(a)
        i += 1
    if not files:
        die("no input files (use - for stdin)")
    data = load_forbidden(forbidden)
    allowed = load_allow(allow_path) if allow_path else {}
    toks, token_re, pats = build_matchers(data)
    texts = []
    for f in files:
        if f == "-":
            raw = sys.stdin.buffer.read()
            name = "<stdin>"
        else:
            try:
                with open(f, "rb") as fh:
                    raw = fh.read()
            except OSError as e:
                die("cannot read %s: %s" % (f, e.strerror))
            name = f
        texts.append((name, raw.decode("utf-8", errors="replace")))
    hits, silenced = [], {}
    for name, text in texts:
        for h in scan(name, text, toks, token_re, pats):
            if h[3] in allowed:
                silenced[h[3]] = silenced.get(h[3], 0) + 1
            else:
                hits.append(h)
    for name, ln, col, what, kind, ctx in hits:
        print("%s:%d:%d: HIT %s [%s] ...%s..." % (name, ln, col + 1, what, kind, ctx.replace("\t", " ")))
    for tok, n in sorted(silenced.items()):
        print("allowed: %s x%d (%s)" % (tok, n, allowed[tok]))
    print("leakcheck: %d hit(s)" % len(hits))
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

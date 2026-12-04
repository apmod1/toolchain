#!/usr/bin/env python3 -I
"""gen_forbidden.py - build forbidden.json (internal names that must not leak).

Reads app/src/main/**/*.kt of one git revision through read-only git
(`ls-tree` + `show`), never through a working tree.

    python3 -I gen_forbidden.py [--rev origin/main] [--git-dir PATH] [--out PATH]
                                [--prefix app/src/main] [--include-local-vals]

The git dir comes from --git-dir, else the environment variable SEP_GIT_DIR,
else /home/vboxuser/CipherKey1/.git.  See README.md for the rules and the
stop-list.  The output is PRIVATE (it lists internal names): never hand
forbidden.json, nor the console summary with --verbose, to a restricted agent.
"""
import argparse
import json
import os
import re
import subprocess
import sys

DEFAULT_GIT_DIR = "/home/vboxuser/CipherKey1/.git"
HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------
# STOP-LIST (documented in README.md).  A candidate token is dropped when:
#   1. its name is shorter than MIN_LEN characters
#   2. its name (case-insensitive) is in STOP_WORDS (generic English/Kotlin/
#      Android words that would cause false positives in ordinary prose)
#   3. its name is a plain single lowercase word (no camelCase, no digits, no
#      underscore) - these read as ordinary English ("current", "pending")
#   4. its name equals a name declared public anywhere in the production code
# Rules 1-3 are reported as "short", "stop-word", "plain-word"; rule 4 as
# "public-name".
# ----------------------------------------------------------------------------
MIN_LEN = 6
STOP_WORDS = """
value result state context key data name index count size list map string error message
length offset buffer bytes array callback handler builder config options params status
source target parent child current previous default factory helper manager mapper logger
mutex lock scope thread executor timeout delay token tokens flag flags entry entries item
items input output reader writer stream bundle intent view views event events action
actions mode type types kind kinds label title text content body header footer format
parse parser encode decode encoder decoder create destroy start stop reset clear close
open read write update delete remove insert append prepend release acquire apply invoke
execute compute convert handle process validate verify check ensure require assert
unwrap wrap lazy empty blank first last next first second third before after
total number digits digit chars char letters letter prefix suffix marker version
current pending active expired locked unlocked enabled disabled valid invalid
success failure failed succeeded cancelled canceled finished complete completed
snapshot instance companion holder wrapper delegate provider listener observer
""".split()
STOP_SET = {w.lower() for w in STOP_WORDS}

# Persisted-state heuristic: a private constant whose NAME matches this is
# treated as persisted state (SharedPreferences / DataStore key, KeyStore alias)
PERSIST_NAME_RE = re.compile(r"(?i)(PREFS?\b|PREFS?_|_PREFS?|PREFERENCE|KEY_|_KEY\b|_KEY_|ALIAS)")
# ... or when one of its USAGE lines (same file) matches this
PERSIST_USAGE_RE = re.compile(
    r"(?i)(sharedpreferences|datastore|preferences|prefs\b|metaprefs|keystore\b|containsalias|"
    r"deleteentry|\balias\b|getkey\(|setentry|preferenceskey|PreferencesKey)")

MODS = (r"public|private|protected|internal|override|open|abstract|final|sealed|data|enum|"
        r"annotation|inner|const|lateinit|suspend|inline|operator|infix|tailrec|external|"
        r"expect|actual|vararg|value|companion|fun(?=\s+interface)")
DECL_RE = re.compile(
    r"^\s*(?:@[\w.:]+(?:\([^)]*\))?\s+)*((?:(?:" + MODS + r")\s+)*)"
    r"(fun|val|var|class|interface|object|typealias)\b\s*(.*)$")
FUN_NAME_RE = re.compile(r"(\w+)\s*\(")
PROP_NAME_RE = re.compile(r"^(?:<[^>]*>\s*)?(?:[\w<>?,]+\.)?(\w+)")
CLASS_NAME_RE = re.compile(r"^(\w+)")
STR_INIT_RE = re.compile(r'=\s*"((?:[^"\\$]|\\.)*)"\s*(?://.*)?$')
PREFS_KEY_LITERAL_RE = re.compile(r'\w*PreferencesKey\(\s*"((?:[^"\\$]|\\.)*)"\s*\)')
SHARED_PREFS_LITERAL_RE = re.compile(r'getSharedPreferences\(\s*"((?:[^"\\$]|\\.)*)"')
ENTRY_RE = re.compile(r"^\s*([A-Z][A-Za-z0-9_]*)\s*(?:\(.*)?[,;{]?\s*$")

PATTERNS = [
    {"name": "kt-file-with-line", "regex": r"[\w$]+\.kt:\d+",
     "kind": "pattern", "reason": "source file name with a line number"},
    {"name": "kt-file-github-line", "regex": r"[\w$]+\.kt#L\d+",
     "kind": "pattern", "reason": "source file link with a line anchor"},
    {"name": "line-after-kt", "regex": r"\.kt\b[^\n]{0,80}?\bline \d+\b",
     "kind": "pattern", "reason": "'line N' close behind a .kt file name"},
    {"name": "line-before-kt", "regex": r"\bline \d+\b[^\n]{0,80}?\b[\w$]+\.kt\b",
     "kind": "pattern", "reason": "'line N' close before a .kt file name"},
    {"name": "stack-frame", "regex": r"\bat com\.example\.[\w.$]+\(",
     "kind": "pattern", "reason": "stack trace frame"},
]


def git(git_dir, *args):
    p = subprocess.run(["git", "--git-dir=" + git_dir] + list(args),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("git %s failed: %s" % (" ".join(args), p.stderr.decode(errors="replace").strip()))
    return p.stdout


def clean_kotlin(text):
    """Return text with comments and the insides of string/char literals blanked
    (same length, newlines kept), so brace and declaration scanning is safe."""
    out = []
    i, n = 0, len(text)
    modes = []  # 'str', 'raw', 'tmpl' (with depth in tdepth)
    tdepth = []
    block = 0
    while i < n:
        c = text[i]
        two = text[i:i + 2]
        if block:
            if two == "/*":
                block += 1; out.append("  "); i += 2; continue
            if two == "*/":
                block -= 1; out.append("  "); i += 2; continue
            out.append("\n" if c == "\n" else " "); i += 1; continue
        mode = modes[-1] if modes else None
        if mode in ("str", "raw"):
            if mode == "str" and c == "\\":
                out.append("  "); i += 2; continue
            if mode == "str" and c == '"':
                modes.pop(); out.append('"'); i += 1; continue
            if mode == "raw" and text[i:i + 3] == '"""':
                modes.pop(); out.append('"""'); i += 3; continue
            if two == "${":
                modes.append("tmpl"); tdepth.append(1); out.append("  "); i += 2; continue
            out.append("\n" if c == "\n" else " "); i += 1; continue
        if mode == "tmpl":
            if c == "{":
                tdepth[-1] += 1
            elif c == "}":
                tdepth[-1] -= 1
                if tdepth[-1] == 0:
                    modes.pop(); tdepth.pop(); out.append(" "); i += 1; continue
            if c == '"':
                if text[i:i + 3] == '"""':
                    modes.append("raw"); out.append('"""'); i += 3; continue
                modes.append("str"); out.append('"'); i += 1; continue
            out.append("\n" if c == "\n" else " "); i += 1; continue
        # code
        if two == "//":
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i)); i = j; continue
        if two == "/*":
            block = 1; out.append("  "); i += 2; continue
        if text[i:i + 3] == '"""':
            modes.append("raw"); out.append('"""'); i += 3; continue
        if c == '"':
            modes.append("str"); out.append('"'); i += 1; continue
        if c == "'":
            m = re.match(r"'(?:\\.[^']*|[^\\'])'", text[i:i + 12])
            if m:
                out.append("'" + " " * (len(m.group(0)) - 2) + "'"); i += len(m.group(0)); continue
        out.append(c); i += 1
    return "".join(out)


class Block:
    __slots__ = ("kind", "restricted", "enum")

    def __init__(self, kind, restricted=False, enum=False):
        self.kind, self.restricted, self.enum = kind, restricted, enum


def scan_file(path, text, include_local_vals):
    """Return (decls, public_names, str_consts, observable_values, usage_lines)."""
    raw_lines = text.split("\n")
    cl_lines = clean_kotlin(text).split("\n")
    decls, public = [], set()
    observable_values = set()
    for m in PREFS_KEY_LITERAL_RE.finditer(text):
        observable_values.add(m.group(1))
    for m in SHARED_PREFS_LITERAL_RE.finditer(text):
        observable_values.add(m.group(1))
    stack = []
    pending = None   # [kind, restricted, enum, paren_depth_ok]
    in_enum_entries = []
    for ln, (raw, line) in enumerate(zip(raw_lines, cl_lines), 1):
        top = stack[-1] if stack else None
        class_level = (top is None) or top.kind == "class"
        m = DECL_RE.match(line)
        if m:
            mods = set(m.group(1).split())
            kw, rest = m.group(2), m.group(3)
            vis = next((v for v in ("private", "protected", "internal") if v in mods), None)
            header_restricted = bool(pending and pending[0] == "class" and pending[1])
            inherited = (top.restricted if (top and top.kind == "class") else False) or header_restricted
            name = None
            if kw == "fun":
                mm = FUN_NAME_RE.search(rest)
                name = mm.group(1) if mm else None
            elif kw in ("val", "var"):
                if not rest.startswith("("):
                    mm = PROP_NAME_RE.match(rest)
                    name = mm.group(1) if mm else None
            else:
                mm = CLASS_NAME_RE.match(rest)
                name = mm.group(1) if mm else None
            restricted_here = vis is not None or inherited
            what = {"val": "val", "var": "val"}.get(kw, kw)
            if kw in ("val", "var") and "const" in mods:
                what = "const"
            if kw in ("class", "interface", "object", "typealias"):
                pending = ["class", restricted_here, "enum" in mods, 0]
            elif kw == "fun":
                pending = ["fun", restricted_here, False, 0]
            if kw == "class" and "(" in rest:
                # constructor properties declared on the class line itself
                for pm in re.finditer(r"(?:\b(private|protected|internal)\s+)?\b(?:override\s+)?(?:val|var)\s+(\w+)",
                                      rest[rest.index("("):]):
                    pv = pm.group(1)
                    if pv or restricted_here:
                        decls.append({"name": pm.group(2), "vis": pv or "inherited", "what": "val",
                                      "file": path, "line": ln, "raw": raw, "next": ""})
                    else:
                        public.add(pm.group(2))
                if not restricted_here:
                    # constructor parameter names of a PUBLIC class are part of its public signature (sheet shows them)
                    hdr = rest[rest.index("("):]; depth = hdr.count("(") - hdr.count(")")
                    k = ln
                    while depth > 0 and k < len(cl_lines) and k - ln < 20:
                        hdr += " " + cl_lines[k]; depth = hdr.count("(") - hdr.count(")"); k += 1
                    for pm in re.finditer(r"((?:private|protected|internal)\s+)?(?:(?:val|var)\s+)?(\w+)\s*:", hdr):
                        if not pm.group(1):          # a private/protected/internal parameter is not public
                            public.add(pm.group(2))
            if name:
                if class_level:
                    if "override" in mods or not restricted_here:
                        public.add(name)
                        if kw == "fun" and "override" not in mods:
                            # parameter names of a public function are observable (named arguments)
                            hdr, depth = rest, rest.count("(") - rest.count(")")
                            k = ln
                            while depth > 0 and k < len(cl_lines) and k - ln < 20:
                                hdr += " " + cl_lines[k]; depth = hdr.count("(") - hdr.count(")"); k += 1
                            for pm in re.finditer(r"(\w+)\s*:", hdr):
                                public.add(pm.group(1))
                    else:
                        decls.append({"name": name, "vis": vis or "inherited", "what": what,
                                      "file": path, "line": ln, "raw": raw,
                                      "next": raw_lines[ln] if ln < len(raw_lines) else ""})
                elif "override" in mods:
                    public.add(name)
                elif kw == "fun" or kw in ("class", "interface", "object"):
                    decls.append({"name": name, "vis": "local", "what": kw, "file": path,
                                  "line": ln, "raw": raw, "next": ""})
                elif include_local_vals:
                    decls.append({"name": name, "vis": "local", "what": "val", "file": path,
                                  "line": ln, "raw": raw, "next": ""})
        elif top is not None and top.kind == "class" and top.enum and in_enum_entries and in_enum_entries[-1]:
            em = ENTRY_RE.match(line)
            if em and line.strip():
                if top.restricted:
                    decls.append({"name": em.group(1), "vis": "inherited", "what": "enum-entry",
                                  "file": path, "line": ln, "raw": raw, "next": ""})
                else:
                    public.add(em.group(1))
                if ";" in line:
                    in_enum_entries[-1] = False
        # brace tracking (a '{' inside the header's parentheses, e.g. a lambda
        # default argument, does not open the body)
        for ch in line:
            if ch == "(" and pending:
                pending[3] += 1
            elif ch == ")" and pending:
                pending[3] -= 1
            elif ch == "{":
                if pending and pending[3] <= 0:
                    b = Block(pending[0], pending[1] or (bool(stack) and stack[-1].kind == "class"
                                                         and stack[-1].restricted and pending[0] == "class"),
                              pending[2])
                    pending = None
                else:
                    b = Block("other")
                stack.append(b)
                in_enum_entries.append(b.enum)
            elif ch == "}":
                if stack:
                    stack.pop(); in_enum_entries.pop()
        if pending and pending[3] <= 0 and line.strip():
            # header complete without a body on this line: clear unless it continues
            if not re.search(r"[,(:&|+\-*/<=]\s*$", line) and not re.search(r"\b(by|extends|implements)\s*$", line):
                nxt = cl_lines[ln].strip() if ln < len(cl_lines) else ""
                if not nxt.startswith("{") and not nxt.startswith(":"):
                    pending = None
    return decls, public, observable_values


def string_value(d, lines_text):
    """Single-line plain string literal initialiser of a declaration, or None."""
    raw = d["raw"]
    m = STR_INIT_RE.search(raw)
    if not m and raw.rstrip().endswith("=") and d["next"]:
        m = re.match(r'\s*"((?:[^"\\$]|\\.)*)"\s*(?://.*)?$', d["next"])
    if not m:
        return None
    return m.group(1)


def stop_reason(name):
    if len(name) < MIN_LEN:
        return "short"
    if name.lower() in STOP_SET:
        return "stop-word"
    if re.fullmatch(r"[a-z]+", name):
        return "plain-word"
    return None


def build(args):
    git_dir = args.git_dir or os.environ.get("SEP_GIT_DIR") or DEFAULT_GIT_DIR
    names = git(git_dir, "ls-tree", "-r", "--name-only", args.rev, "--", args.prefix).decode().split("\n")
    files = sorted(f for f in names if f.endswith(".kt"))
    if not files:
        raise SystemExit("no .kt files under %s at %s" % (args.prefix, args.rev))
    all_decls, public, observable = [], set(), set()
    texts = {}
    for f in files:
        text = git(git_dir, "show", "%s:%s" % (args.rev, f)).decode("utf-8", errors="replace")
        texts[f] = text
        d, p, ov = scan_file(f, text, args.include_local_vals)
        all_decls += d; public |= p; observable |= ov

    tokens, removed, seen = [], [], {}
    candidates_by_kind = {}

    def add_candidate(tok, kind, f, reason, reason_stop=None):
        candidates_by_kind[kind] = candidates_by_kind.get(kind, 0) + 1
        if tok in public:
            removed.append({"token": tok, "kind": kind, "file": f, "why": "public-name"}); return
        if reason_stop:
            removed.append({"token": tok, "kind": kind, "file": f, "why": reason_stop}); return
        if tok in seen:
            return
        seen[tok] = True
        tokens.append({"token": tok, "kind": kind, "file": f, "reason": reason})

    borderline, persisted = [], []
    const_values = []
    for d in all_decls:
        kind = "%s-%s" % (d["vis"], d["what"])
        add_candidate(d["name"], kind, d["file"],
                      "%s %s declared in %s" % (d["vis"], d["what"], d["file"].split("/")[-1]),
                      stop_reason(d["name"]))
        # string values of private constants / vals
        if d["what"] in ("const", "val") and d["vis"] in ("private", "internal", "protected", "inherited"):
            val = string_value(d, None)
            if val is None:
                continue
            f, nm = d["file"], d["name"]
            by_name = bool(PERSIST_NAME_RE.search(nm))
            usage = [l for l in texts[f].split("\n")
                     if re.search(r"(?<![\w$])" + re.escape(nm) + r"(?![\w$])", l) and l != d["raw"]
                     and PERSIST_USAGE_RE.search(l)]
            by_usage = bool(usage)
            if by_name or by_usage:
                observable.add(val)
                persisted.append({"name": nm, "file": f, "value": val,
                                  "evidence": "name+usage" if (by_name and by_usage) else ("name" if by_name else "usage")})
                if by_name != by_usage:
                    borderline.append({"name": nm, "file": f, "value": val,
                                       "decided": "persisted (observable, value NOT forbidden)",
                                       "evidence": "name pattern only" if by_name else "usage line only"})
                continue
            const_values.append((val, nm, f))
    # ordinary string values: drop observable strings, short ones, numerics
    for val, nm, f in const_values:
        kind = "const-value"
        candidates_by_kind[kind] = candidates_by_kind.get(kind, 0) + 1
        why = None
        if val in observable or val in public:
            why = "observable-value"
        elif len(val) < MIN_LEN:
            why = "short"
        elif val.lower() in STOP_SET:
            why = "stop-word"
        elif re.fullmatch(r"[\d._ -]+", val):
            why = "numeric"
        elif "\\" in val:
            why = "escape"
        if why:
            removed.append({"token": val, "kind": kind, "file": f, "why": why}); continue
        if val in seen:
            continue
        seen[val] = True
        tokens.append({"token": val, "kind": kind, "file": f,
                       "reason": "string value of private constant %s (not persisted state)" % nm})
    # a name token may equal an observable persisted string: drop it from tokens
    final = []
    for t in tokens:
        if t["kind"] != "const-value" and t["token"] in observable:
            removed.append({"token": t["token"], "kind": t["kind"], "file": t["file"], "why": "observable-value"})
        else:
            final.append(t)
    tokens = sorted(final, key=lambda t: (t["kind"], t["token"]))
    by_kind = {}
    for t in tokens:
        by_kind[t["kind"]] = by_kind.get(t["kind"], 0) + 1
    removed_by_reason = {}
    for r in removed:
        removed_by_reason[r["why"]] = removed_by_reason.get(r["why"], 0) + 1
    return {
        "rev": args.rev,
        "tokens": tokens,
        "patterns": PATTERNS,
        "removed": removed,
        "borderline": borderline,
        "persisted_string_constants": persisted,
        "stats": {
            "files": len(files),
            "public_names": len(public),
            "candidates_by_kind": candidates_by_kind,
            "tokens_by_kind": by_kind,
            "tokens_total": len(tokens),
            "persisted_string_constants": len(persisted),
            "removed_total": len(removed),
            "removed_by_reason": removed_by_reason,
            "stop_words": len(STOP_SET), "min_len": MIN_LEN,
        },
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--rev", default="origin/main")
    ap.add_argument("--git-dir", default=None)
    ap.add_argument("--out", default=os.path.join(HERE, "forbidden.json"))
    ap.add_argument("--prefix", default="app/src/main")
    ap.add_argument("--include-local-vals", action="store_true",
                    help="also forbid local val/var names (very noisy, off by default)")
    ap.add_argument("--verbose", action="store_true", help="print token lists (PRIVATE output)")
    args = ap.parse_args()
    res = build(args)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
        fh.write("\n")
    s = res["stats"]
    print("rev %s: %d files, %d public names, %d tokens written to %s" %
          (res["rev"], s["files"], s["public_names"], s["tokens_total"], args.out))
    print("tokens by kind:", json.dumps(s["tokens_by_kind"], sort_keys=True))
    print("removed by reason:", json.dumps(s["removed_by_reason"], sort_keys=True))
    if args.verbose:
        for t in res["tokens"]:
            print("%-22s %s" % (t["kind"], t["token"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

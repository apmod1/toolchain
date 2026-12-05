#!/usr/bin/env python3
"""Signature sheet generator for the CipherKey Kotlin sources (observable surface only).

Usage: gen_signatures.py [--rev origin/main] [--out SIGNATURES.md] [--git-dir DIR]
                         [--root app/src/main] [--date YYYY-MM-DD] [--stats FILE]
       gen_signatures.py --selfcheck [--out SIGNATURES.md] [--rev ...] [--git-dir DIR]

Reads Kotlin sources only through read-only git commands (ls-tree, show, rev-parse).
Line based / regex based parser, no compiler. See README.md for the limits.
"""
import argparse
import bisect
import datetime
import json
import os
import re
import subprocess
import sys

DEFAULT_GIT_DIR = "/home/vboxuser/CipherKey1/.git"

MODWORDS = {
    "public", "private", "protected", "internal", "abstract", "open", "override", "final",
    "sealed", "data", "enum", "inner", "annotation", "value", "lateinit", "const", "suspend",
    "inline", "tailrec", "operator", "infix", "external", "expect", "actual", "vararg",
    "companion", "noinline", "crossinline", "reified", "out", "in",
}
VISWORDS = {"public", "private", "protected", "internal"}
KEEP_FUN_MODS = ["override", "abstract", "open", "suspend", "operator", "infix", "inline", "tailrec"]
KEEP_PROP_MODS = ["override", "abstract", "open", "lateinit"]
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
DECL_WORD = re.compile(
    r"(?:(?:public|private|protected|internal|abstract|open|override|final|sealed|data|enum|inner|"
    r"annotation|value|lateinit|const|suspend|inline|tailrec|operator|infix|external|expect|actual|"
    r"companion)\s+[A-Za-z@]|(?:fun|val|var|class|interface|typealias|constructor|init|import|package)\b"
    r"|object\s+[A-Za-z_]|@[A-Za-z])")

# ----------------------------------------------------------------------------- git access


def git(git_dir, *args):
    return subprocess.run(["git", "--git-dir", git_dir] + list(args), check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode("utf-8")


def read_sources(git_dir, rev, root):
    names = git(git_dir, "ls-tree", "-r", "--name-only", rev, root).split("\n")
    out = {}
    for n in sorted(x for x in names if x.endswith(".kt")):
        out[n] = git(git_dir, "show", "%s:%s" % (rev, n))
    sha = git(git_dir, "rev-parse", "--short=12", rev).strip()
    return out, sha

# ----------------------------------------------------------------------------- lexical scan


class Scan:
    """Produces M (comments removed, string/char interiors blanked), T (comments removed,
    strings intact) and the KDoc blocks, all index-aligned with the source."""

    def __init__(self, src):
        self.src = src
        self.n = len(src)
        self.M = list(src)
        self.T = list(src)
        self.kdocs = []  # (end_index, text)
        self.scan_code(0, False)
        self.M = "".join(self.M)
        self.T = "".join(self.T)
        self.kdoc_ends = [k[0] for k in self.kdocs]

    def blank(self, arr, a, b):
        for k in range(a, b):
            if arr[k] != "\n":
                arr[k] = " "

    def scan_string(self, i):
        s, n = self.src, self.n
        if s.startswith('"""', i):
            j = i + 3
            while j < n:
                if s.startswith('"""', j):
                    while s.startswith('"', j + 3):
                        j += 1
                    end = j + 3
                    self.blank(self.M, i + 3, j)
                    return end
                if s.startswith("${", j):
                    j = self.scan_code(j + 2, True) + 1
                else:
                    j += 1
            return n
        j = i + 1
        while j < n and s[j] != '"':
            if s[j] == "\\":
                j += 2
            elif s.startswith("${", j):
                j = self.scan_code(j + 2, True) + 1
            elif s[j] == "\n":
                break
            else:
                j += 1
        self.blank(self.M, i + 1, min(j, n))
        return j + 1

    def scan_code(self, i, in_template):
        s, n = self.src, self.n
        depth = 0
        while i < n:
            c = s[i]
            if s.startswith("//", i):
                j = s.find("\n", i)
                j = n if j < 0 else j
                self.blank(self.M, i, j)
                self.blank(self.T, i, j)
                i = j
            elif s.startswith("/*", i):
                lvl, j = 1, i + 2
                while j < n and lvl:
                    if s.startswith("/*", j):
                        lvl += 1
                        j += 2
                    elif s.startswith("*/", j):
                        lvl -= 1
                        j += 2
                    else:
                        j += 1
                if s.startswith("/**", i) and not s.startswith("/**/", i):
                    self.kdocs.append((j, s[i + 3:j - 2]))
                self.blank(self.M, i, j)
                self.blank(self.T, i, j)
                i = j
            elif c == '"':
                i = self.scan_string(i)
            elif c == "'":
                if i + 1 < n and s[i + 1] == "\\":
                    k = s.find("'", i + 3)
                else:
                    k = i + 2
                if k < 0 or k >= n or k - i > 12:
                    i += 1
                    continue
                self.blank(self.M, i + 1, k)
                i = k + 1
            elif in_template and c == "{":
                depth += 1
                i += 1
            elif in_template and c == "}":
                if depth == 0:
                    return i
                depth -= 1
                i += 1
            else:
                i += 1
        return n

    def kdoc_before(self, pos):
        """KDoc text whose block ends before pos with only whitespace in between."""
        k = bisect.bisect_right(self.kdoc_ends, pos) - 1
        if k < 0:
            return None
        end, text = self.kdocs[k]
        if self.M[end:pos].strip() == "":
            return text
        return None


def kdoc_first_paragraph(text):
    lines = []
    for ln in text.split("\n"):
        ln = ln.strip()
        if ln.startswith("*"):
            ln = ln[1:]
        lines.append(ln.strip())
    para = []
    started = False
    for ln in lines:
        if ln.startswith("@") and started:
            break
        if ln.startswith("@"):
            break
        if ln == "":
            if started:
                break
            continue
        started = True
        para.append(ln)
    return " ".join(para).strip()

# ----------------------------------------------------------------------------- helpers on M


def skip_ws(M, i, end):
    while i < end and M[i].isspace():
        i += 1
    return i


def match(M, i, end):
    """M[i] is an opening ( [ {; returns the index after the matching closer."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    stack = [pairs[M[i]]]
    j = i + 1
    while j < end and stack:
        c = M[j]
        if c in pairs:
            stack.append(pairs[c])
        elif c in ")]}":
            if c == stack[-1]:
                stack.pop()
        j += 1
    return j


def match_angle(M, i, end):
    d = 0
    j = i
    while j < end:
        c = M[j]
        if c == "<":
            d += 1
        elif c == ">" and M[j - 1] not in "-=":
            d -= 1
            if d == 0:
                return j + 1
        elif c == "\n" and d == 0:
            break
        j += 1
    return i + 1


def split_top(text, sep=","):
    out, d, cur, prev = [], 0, [], ""
    for c in text:
        if c in "([{" or (c == "<"):
            d += 1
        elif c in ")]}" or (c == ">" and prev not in "-=" and d > 0):
            d -= 1
        if c == sep and d == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        prev = c
    out.append("".join(cur))
    return [x.strip() for x in out if x.strip()]


def norm(t):
    return re.sub(r"\s+", " ", t).strip()


def next_code_starts(M, j, end):
    k = skip_ws(M, j, end)
    return k


def end_of_expr(M, i, end):
    d, j = 0, i
    while j < end:
        c = M[j]
        if c in "({[":
            d += 1
        elif c in ")}]":
            d -= 1
            if d < 0:
                return j
        elif c == "\n" and d == 0:
            k = skip_ws(M, j + 1, end)
            if k >= end:
                return j
            if DECL_WORD.match(M, k):
                return j
        j += 1
    return end


def read_type(M, i, end, stops):
    """Read a type starting at i until a stop char at depth 0 (angle aware) or a newline
    that is not continued. Returns (type_text, index)."""
    d, j = 0, i
    while j < end:
        c = M[j]
        if c in "([{":
            if c == "{" and d == 0 and "{" in stops:
                break
            d += 1
        elif c in ")]}":
            d -= 1
        elif c == "<":
            d += 1
        elif c == ">" and M[j - 1] not in "-=":
            d -= 1
        elif d == 0 and c == "=" and "=" in stops:
            break
        elif d == 0 and c == "\n":
            k = skip_ws(M, j, end)
            if k < end and (M[k] in "{=" or M.startswith("by ", k) or M.startswith("where ", k)):
                j = k
                continue
            break
        elif d == 0 and M.startswith(" by ", j) and "by" in stops:
            break
        j += 1
    t = norm(M[i:j])
    t = re.split(r"\swhere\s", t)[0]
    return t, j

# ----------------------------------------------------------------------------- model


class Decl:
    def __init__(self, kind, name):
        self.kind = kind          # package class fun prop ctor
        self.name = name
        self.mods = set()
        self.vis = "public"
        self.eff = "public"       # effective visibility (inherits hiding from container)
        self.doc = None
        self.members = []
        self.params = []          # [(name, type, has_default, vararg)]
        self.supers = []
        self.ret = None
        self.type = None
        self.generics = ""
        self.recv = ""
        self.is_const = False
        self.value = None
        self.init = None
        self.mutable = False
        self.setter_private = False
        self.expr_body = False
        self.ckind = ""
        self.entries = []
        self.fqn = ""
        self.from_ctor = False
        self.ctor_public = True
        self.span = (0, 0)
        self.parent = None
        self.is_enum = False
        self.delegated = False


class FileParser:
    def __init__(self, path, src):
        self.path = path
        sc = Scan(src)
        self.sc = sc
        self.M, self.T = sc.M, sc.T
        m = re.search(r"^[ \t]*package[ \t]+([\w.]+)", self.M, re.M)
        self.package = m.group(1) if m else ""
        self.root = Decl("package", self.package)
        self.root.fqn = self.package
        self.classes = []   # all class decls (for innermost lookup)
        self.consts = []    # all prop decls with init text
        self.parse_scope(0, len(self.M), self.root)

    # -- modifiers
    def read_mods(self, i, end):
        M = self.M
        mods = []
        while True:
            i = skip_ws(M, i, end)
            if i >= end:
                break
            if M[i] == "@":
                j = i + 1
                if M.startswith("[", j):
                    i = match(M, j, end)
                    continue
                m = re.compile(r"(?:[A-Za-z_]+:)?[\w.]+").match(M, j)
                j = m.end() if m else j + 1
                k = j
                if k < end and M[k] == "(":
                    j = match(M, k, end)
                i = j
                continue
            m = WORD.match(M, i)
            if not m:
                break
            w = m.group(0)
            if w in MODWORDS:
                k = skip_ws(M, m.end(), end)
                if k < end and (M[k].isalpha() or M[k] in "@_"):
                    mods.append(w)
                    i = m.end()
                    continue
            break
        return i, mods

    # -- scope
    def parse_scope(self, i, end, parent):
        M = self.M
        while True:
            i = skip_ws(M, i, end)
            if i >= end:
                break
            start = i
            i, mods = self.read_mods(i, end)
            m = WORD.match(M, i)
            w = m.group(0) if m else ""
            doc = self.sc.kdoc_before(start)
            if w in ("package", "import"):
                i = end_of_expr(M, i, end)
            elif w in ("class", "interface", "object"):
                i = self.parse_class(i, end, parent, mods, doc, start)
            elif w == "fun":
                k = skip_ws(M, m.end(), end)
                if M.startswith("interface", k) and not M[k + 9:k + 10].isalnum():
                    i = self.parse_class(k, end, parent, mods + ["fun"], doc, start)
                else:
                    i = self.parse_fun(i, end, parent, mods, doc, start)
            elif w in ("val", "var"):
                i = self.parse_prop(i, end, parent, mods, doc, start)
            elif w == "typealias":
                i = max(end_of_expr(M, i, end), i + 1)
            elif w == "init":
                k = skip_ws(M, m.end(), end)
                i = match(M, k, end) if k < end and M[k] == "{" else max(end_of_expr(M, i, end), i + 1)
            elif w == "constructor":
                i = self.parse_ctor(i, end, parent, mods, doc, start)
            else:
                i = max(end_of_expr(M, i, end), i + 1)

    def vis_of(self, mods):
        for v in ("private", "protected", "internal"):
            if v in mods:
                return v
        return "public"

    def add(self, parent, d, mods, start):
        d.mods = set(mods)
        d.vis = self.vis_of(mods)
        d.parent = parent
        d.span = (start, start)
        parent.members.append(d)
        return d

    # -- parameters
    def parse_params(self, text):
        """Returns list of dicts for a parameter list text (without the parentheses)."""
        out = []
        for p in split_top(text):
            p = norm(p)
            pm = []
            while True:
                p = p.lstrip()
                if p.startswith("@"):
                    m = re.match(r"@(?:[A-Za-z_]+:)?[\w.]+(\([^)]*\))?\s*", p)
                    p = p[m.end():] if m else p[1:]
                    continue
                m = re.match(r"(public|private|protected|internal|override|vararg|noinline|crossinline|val|var|final|open)\s+", p)
                if m:
                    pm.append(m.group(1))
                    p = p[m.end():]
                    continue
                break
            if ":" not in p:
                continue
            name, rest = p.split(":", 1)
            name = name.strip()
            # default value: first top-level '=' in rest
            tpart, default = rest, False
            d = 0
            prev = ""
            for k, c in enumerate(rest):
                if c in "([{<":
                    d += 1
                elif c in ")]}" or (c == ">" and prev not in "-=" and d > 0):
                    d -= 1
                elif c == "=" and d == 0 and prev not in "!<>=" and rest[k + 1:k + 2] != "=":
                    tpart, default = rest[:k], True
                    break
                prev = c
            out.append({"name": name, "type": norm(tpart), "default": default,
                        "vararg": "vararg" in pm, "mods": pm})
        return out

    # -- class
    def parse_class(self, i, end, parent, mods, doc, start):
        M = self.M
        kw = WORD.match(M, i).group(0)
        i += len(kw)
        i = skip_ws(M, i, end)
        if kw == "object" and "companion" in mods:
            m = WORD.match(M, i)
            if m and m.group(0) not in ("by",) and M[i:i + 1] != ":" and M[i:i + 1] != "{":
                name = m.group(0)
                i = m.end()
            else:
                name = "Companion"
        else:
            m = WORD.match(M, i)
            if not m:
                return i + 1
            name = m.group(0)
            i = m.end()
        d = Decl("class", name)
        d.generics = ""
        j = skip_ws(M, i, end)
        if j < end and M[j] == "<":
            k = match_angle(M, j, end)
            d.generics = norm(M[j:k])
            i = k
        d = self.add(parent, d, mods, start)
        d.doc = doc
        d.fqn = parent.fqn + "." + name if parent.fqn else name
        kindwords = [w for w in ("sealed", "abstract", "open", "data", "enum", "annotation", "value", "inner", "fun")
                     if w in mods]
        d.ckind = " ".join(kindwords + (["companion object"] if "companion" in mods else [kw]))
        d.is_enum = "enum" in mods
        # constructor
        j = skip_ws(M, i, end)
        cvis, k = "public", j
        while k < end:
            k = skip_ws(M, k, end)
            if M[k:k + 1] == "@":
                mm = re.compile(r"@(?:[A-Za-z_]+:)?[\w.]+").match(M, k)
                k = mm.end() if mm else k + 1
                if M[k:k + 1] == "(":
                    k = match(M, k, end)
                continue
            mm = WORD.match(M, k)
            if mm and mm.group(0) in VISWORDS:
                cvis = mm.group(0)
                k = mm.end()
                continue
            if mm and mm.group(0) == "constructor":
                k = mm.end()
                continue
            break
        k = skip_ws(M, k, end)
        if k < end and M[k] == "(":
            ke = match(M, k, end)
            plist = self.parse_params(self.T[k + 1:ke - 1])
            d.params = plist
            d.ctor_public = cvis == "public"
            d.ctor_vis = cvis
            for p in plist:
                pm = p["mods"]
                if "val" in pm or "var" in pm:
                    pd = Decl("prop", p["name"])
                    pd = self.add(d, pd, [x for x in pm if x in VISWORDS] + (["override"] if "override" in pm else []), start)
                    pd.type = p["type"]
                    pd.mutable = "var" in pm
                    pd.from_ctor = True
                    pd.fqn = d.fqn
            i = ke
        # supertypes
        j = skip_ws(M, i, end)
        if j < end and M[j] == ":":
            j += 1
            s0 = j
            dd = 0
            while j < end:
                c = M[j]
                if c in "([":
                    dd += 1
                elif c in ")]":
                    dd -= 1
                elif c == "<":
                    dd += 1
                elif c == ">" and M[j - 1] not in "-=":
                    dd -= 1
                elif c == "{" and dd == 0:
                    break
                elif c == "\n" and dd == 0:
                    seg = M[s0:j].rstrip()
                    k2 = skip_ws(M, j, end)
                    if seg == "" or seg.endswith(",") or M[k2:k2 + 1] in (",", "{") or M[k2:k2 + 1] == ":":
                        pass
                    else:
                        break
                j += 1
            seg = re.split(r"\swhere\s", norm(M[s0:j]))[0]
            for st in split_top(seg):
                st = re.sub(r"\s+by\s+.*$", "", st)
                st = re.sub(r"\(.*\)\s*$", "", st).strip()
                if st:
                    d.supers.append(st)
            i = j
        # body
        j = skip_ws(M, i, end)
        if j < end and M[j] == "{":
            be = match(M, j, end)
            inner_start, inner_end = j + 1, be - 1
            if d.is_enum:
                inner_start = self.parse_enum_entries(inner_start, inner_end, d)
            d.span = (start, be)
            self.parse_scope(inner_start, inner_end, d)
            i = be
        else:
            d.span = (start, i)
        self.classes.append(d)
        return i

    def parse_enum_entries(self, i, end, d):
        M = self.M
        while True:
            i = skip_ws(M, i, end)
            if i >= end:
                return end
            if M[i] == ";":
                return i + 1
            j = i
            while M[j:j + 1] == "@":
                mm = re.compile(r"@(?:[A-Za-z_]+:)?[\w.]+").match(M, j)
                j = skip_ws(M, mm.end() if mm else j + 1, end)
                if M[j:j + 1] == "(":
                    j = skip_ws(M, match(M, j, end), end)
            m = WORD.match(M, j)
            if not m:
                return j
            d.entries.append(m.group(0))
            i = skip_ws(M, m.end(), end)
            if i < end and M[i] == "(":
                i = skip_ws(M, match(M, i, end), end)
            if i < end and M[i] == "{":
                i = skip_ws(M, match(M, i, end), end)
            if i < end and M[i] == ",":
                i += 1
                continue
            if i < end and M[i] == ";":
                return i + 1
            return i

    # -- function
    def parse_fun(self, i, end, parent, mods, doc, start):
        M = self.M
        i += 3
        i = skip_ws(M, i, end)
        generics = ""
        if M[i:i + 1] == "<":
            k = match_angle(M, i, end)
            generics = norm(M[i:k])
            i = k
        j = i
        while j < end and M[j] != "(":
            j += 1
        head = norm(M[i:j])
        recv = ""
        name = head.strip("`")
        d0 = 0
        cut = -1
        for k, c in enumerate(head):
            if c in "<([":
                d0 += 1
            elif c in ">)]" and not (c == ">" and k > 0 and head[k - 1] == "-"):
                d0 -= 1
            elif c == "." and d0 == 0:
                cut = k
        if cut >= 0:
            recv, name = head[:cut], head[cut + 1:]
        d = Decl("fun", name.strip("`"))
        d.generics = generics
        d.recv = recv
        if j >= end:
            return end
        pe = match(M, j, end)
        d.params = self.parse_params(self.T[j + 1:pe - 1])
        d = self.add(parent, d, mods, start)
        d.doc = doc
        d.fqn = parent.fqn
        k = skip_ws(M, pe, end)
        i = pe
        if M[k:k + 1] == ":":
            t, i = read_type(M, k + 1, end, "{=")
            d.ret = t
        k = skip_ws(M, i, end)
        if M[k:k + 1] == "{":
            return match(M, k, end)
        if M[k:k + 1] == "=":
            d.expr_body = True
            return max(end_of_expr(M, k + 1, end), k + 1)
        return i if i > pe else pe

    def parse_ctor(self, i, end, parent, mods, doc, start):
        M = self.M
        i += len("constructor")
        k = skip_ws(M, i, end)
        if M[k:k + 1] != "(":
            return max(end_of_expr(M, i, end), i + 1)
        pe = match(M, k, end)
        d = Decl("ctor", "<init>")
        d.params = self.parse_params(self.T[k + 1:pe - 1])
        d = self.add(parent, d, mods, start)
        d.doc = doc
        d.fqn = parent.fqn
        j = skip_ws(M, pe, end)
        if M[j:j + 1] == ":":  # delegation this(...)/super(...)
            j = skip_ws(M, j + 1, end)
            mm = WORD.match(M, j)
            if mm:
                j = skip_ws(M, mm.end(), end)
                if M[j:j + 1] == "(":
                    j = match(M, j, end)
        j = skip_ws(M, j, end)
        if M[j:j + 1] == "{":
            return match(M, j, end)
        return max(j, pe)

    # -- property
    def parse_prop(self, i, end, parent, mods, doc, start):
        M, T = self.M, self.T
        mutable = M.startswith("var", i)
        i += 3
        i = skip_ws(M, i, end)
        if M[i:i + 1] == "<":
            i = match_angle(M, i, end)
            i = skip_ws(M, i, end)
        if M[i:i + 1] == "(":  # destructuring: not a member
            return max(end_of_expr(M, i, end), i + 1)
        j = i
        while j < end and (M[j].isalnum() or M[j] in "_.<>?,` ") and M[j] != "\n":
            if M[j] == ":" or M[j] == "=":
                break
            j += 1
        head = norm(M[i:j])
        # head may be "Receiver.name" or "name"
        mm = re.match(r"^(.*)\.([A-Za-z_`][\w`]*)$", head)
        recv, name = ("", head)
        if mm:
            recv, name = mm.group(1), mm.group(2)
        else:
            m2 = WORD.match(M, i)
            name = m2.group(0) if m2 else head
            j = m2.end() if m2 else j
        d = Decl("prop", name.strip("`"))
        d.recv = recv
        d.mutable = mutable
        d = self.add(parent, d, mods, start)
        d.doc = doc
        d.fqn = parent.fqn
        d.is_const = "const" in mods
        k = skip_ws(M, j, end)
        if M[k:k + 1] == ":":
            t, k = read_type(M, k + 1, end, "=")
            d.type = t
            k = skip_ws(M, k, end)
        init_start = None
        if M[k:k + 1] == "=":
            init_start = k + 1
            e = max(end_of_expr(M, k + 1, end), k + 1)
            d.init = norm(T[k + 1:e])
            k = e
        elif M.startswith("by", k) and not M[k + 2:k + 3].isalnum():
            e = max(end_of_expr(M, k + 2, end), k + 2)
            d.init = norm(T[k + 2:e])
            d.delegated = True
            k = e
        # accessors
        while True:
            q = skip_ws(M, k, end)
            am = re.compile(r"(?:(private|protected|internal|public)\s+)?(get|set)\b").match(M, q)
            if not am:
                break
            if am.group(2) == "set" and am.group(1) in ("private", "protected", "internal"):
                d.setter_private = True
            k = am.end()
            q = skip_ws(M, k, end)
            if M[q:q + 1] == "(":
                q = match(M, q, end)
                k = q
                q = skip_ws(M, q, end)
            if M[q:q + 1] == ":":
                _, q = read_type(M, q + 1, end, "{=")
                k = q
                q = skip_ws(M, q, end)
            if M[q:q + 1] == "{":
                k = match(M, q, end)
            elif M[q:q + 1] == "=":
                k = max(end_of_expr(M, q + 1, end), q + 1)
        if d.init is not None:
            self.consts.append(d)
        return max(k, i + 1)

# ----------------------------------------------------------------------------- model analysis


def walk(decl, fn, parent_eff="public"):
    for m in decl.members:
        m.eff = m.vis if m.vis != "public" else parent_eff
        fn(m)
        if m.kind == "class":
            walk(m, fn, m.eff)


def all_decls(files):
    res = []
    for f in files:
        walk(f.root, res.append)
    return res


def sig_tokens(d):
    toks = set()
    parts = [d.name, d.generics, d.recv, d.ret or "", d.type or ""] + d.supers
    for p in d.params:
        parts += [p["name"], p["type"]]
    for x in parts:
        toks.update(IDENT.findall(x))
    return toks


def compute_sets(files):
    """private_only names, public names, public signature tokens."""
    private, public = set(), set()
    decls = all_decls(files)
    for d in decls:
        if d.kind == "ctor":
            continue
        if d.eff != "public":
            private.add(d.name)
            if d.kind == "class":
                private.update(d.entries)
        else:
            public.update(sig_tokens(d))
            if d.kind == "class":
                public.update(d.entries)
                for p in d.params:
                    public.update(sig_tokens_param(p))
            if d.kind == "ctor":
                pass
    for d in decls:
        if d.kind == "ctor" and d.eff == "public":
            for p in d.params:
                public.update(sig_tokens_param(p))
    # a private class name used as supertype is dropped; a public class name never private
    return private - public, public


def sig_tokens_param(p):
    return set(IDENT.findall(p["name"] + " " + p["type"]))

# ----------------------------------------------------------------------------- values


def eval_const(init, strings):
    if init is None:
        return None
    t = init.strip()
    m = re.fullmatch(r'"((?:[^"\\$]|\\.)*)"', t)
    if m:
        return '"%s"' % m.group(1)
    m = re.fullmatch(r'"((?:[^"\\]|\\.)*)"', t)
    if m and "$" in m.group(1):
        s = m.group(1)

        def rep(mm):
            nm = mm.group(1) or mm.group(2)
            v = strings.get(nm)
            if v is None:
                return "{...}"
            return v[1:-1] if v.startswith('"') else v
        s = re.sub(r"\$\{(\w+)\}|\$(\w+)", rep, s)
        return '"%s"' % s
    if IDENT.fullmatch(t) and t in strings:
        return strings[t]
    if t in ("true", "false"):
        return t
    if re.fullmatch(r"'(?:[^'\\]|\\.)+'", t):
        return t
    u = re.sub(r"(?<=\d)[LlUu]+\b", "", t).replace("_", "")
    if re.fullmatch(r"[0-9xXa-fA-F+*\-() /.]+", u) and re.search(r"\d", u):
        try:
            v = eval(compile(u.replace("/", "//"), "<c>", "eval"), {"__builtins__": {}}, {})
            if isinstance(v, (int, float)):
                return str(v)
        except Exception:
            return None
    return None


def file_cmap(f):
    cm = {}
    for _ in range(3):
        for d in f.consts:
            if d.init is not None and d.name not in cm:
                v = eval_const(d.init, cm)
                if v is not None:
                    cm[d.name] = v
    return cm


def literal_type(init):
    if init is None:
        return None
    t = init.strip()
    if re.fullmatch(r"[0-9_ *+()\-LlxX/]+", t) and re.search(r"\d", t):
        return "Long" if re.search(r"\dL", t) else "Int"
    if t.startswith('"'):
        return "String"
    if t in ("true", "false"):
        return "Boolean"
    if re.fullmatch(r"-?[\d_]+[Ll]", t):
        return "Long"
    if re.fullmatch(r"-?[\d_]+", t):
        return "Int"
    if re.fullmatch(r"-?[\d_.]+[fF]", t):
        return "Float"
    if re.fullmatch(r"-?[\d_]+\.[\d_]+", t):
        return "Double"
    return None

# ----------------------------------------------------------------------------- persisted state

PK_TYPES = {"string": "String", "int": "Int", "long": "Long", "boolean": "Boolean",
            "float": "Float", "double": "Double", "stringSet": "Set<String>"}
SP_API = r"(?:getString|putString|getBoolean|putBoolean|getInt|putInt|getLong|putLong|getFloat|putFloat|getStringSet|putStringSet|contains|remove)"
KS_API = r"(?:getKey|getEntry|setEntry|setKeyEntry|containsAlias|deleteEntry|getCertificate|Builder)"


def outer_fqn(q):
    return q[:-len(".Companion")] if q.endswith(".Companion") else q


def persisted_entries(files, stats_extra):
    entries = {}   # (kind, value, owner) -> True
    considered = []
    for f in files:
        T, M = f.T, f.M
        starts = sorted((c.span[0], c.span[1], c.fqn) for c in f.classes)

        def owner_at(pos):
            best = None
            for s, e, q in starts:
                if s <= pos < e and (best is None or s >= best[0]):
                    best = (s, q)
            return best[1] if best else f.package

        for m in re.finditer(r'\b(string|int|long|boolean|float|double|stringSet)PreferencesKey\(\s*"([^"$]*)"\s*\)', T):
            entries[("DataStore key (%s)" % PK_TYPES[m.group(1)], m.group(2), outer_fqn(owner_at(m.start())))] = True
        for m in re.finditer(r'\bpreferencesDataStore\(\s*(?:name\s*=\s*)?"([^"$]*)"', T):
            entries[("DataStore file name", m.group(1), outer_fqn(owner_at(m.start())))] = True
        for m in re.finditer(r'\bgetSharedPreferences\(\s*"([^"$]*)"', T):
            entries[("SharedPreferences file name", m.group(1), outer_fqn(owner_at(m.start())))] = True
        # string constants of this file
        strs = {k: v[1:-1] for k, v in file_cmap(f).items() if v.startswith('"')}
        # api argument usage
        usage = {}
        for kind, api in (("SharedPreferences key", SP_API), ("KeyStore alias", KS_API),
                          ("SharedPreferences file name", r"getSharedPreferences")):
            for m in re.finditer(r"\b%s\s*\(" % api, M):
                op = M.index("(", m.start())
                cl = match(M, op, len(M))
                arg = T[op:cl]
                for nm in strs:
                    if re.search(r"(?<![\w])%s(?![\w])" % re.escape(nm), arg):
                        usage.setdefault(nm, kind)
        for d in f.consts:
            nm = d.name
            if nm not in strs or d.init is None:
                continue
            kind = None
            if "ALIAS" in nm:
                kind = "KeyStore alias"
            elif re.search(r"(^|_)PREFS($|_)", nm):
                kind = "SharedPreferences file name"
            elif nm.startswith("PREF_"):
                kind = "SharedPreferences key"
            elif nm in usage:
                kind = usage[nm]
            elif "MARKER" in nm and re.search(r"_PREFIX$", nm):
                kind = "KeyStore alias prefix"
            elif re.search(r"BUCKET_ID$|_VAULT_ID$", nm):
                kind = "Id used inside keys and aliases"
            elif re.search(r"_PREFIX$", nm) and not d.eff == "public":
                kind = "Key or alias prefix"
            if kind is None:
                considered.append((outer_fqn(d.parent.fqn if d.parent else f.package), nm, d.eff))
                continue
            if "alias" in kind and re.search(r"_PREFIX$", nm):
                kind = "KeyStore alias prefix"
            val = strs[nm]
            if kind.startswith("Key or alias") and not val:
                continue
            owner = outer_fqn(d.parent.fqn) if d.parent is not None and d.parent.kind == "class" else f.package
            entries[(kind, val, owner)] = True
    stats_extra["unclassified_string_consts"] = sorted(set("%s.%s (%s)" % (a.rstrip("."), b, c) for a, b, c in considered))
    return sorted(entries)

# ----------------------------------------------------------------------------- rendering


def render_param(p):
    s = ("vararg " if p["vararg"] else "") + "%s: %s" % (p["name"], p["type"])
    if p["default"]:
        s += " = ..."
    return s


def render_fun(d):
    mods = [m for m in KEEP_FUN_MODS if m in d.mods]
    s = " ".join(mods + ["fun"])
    if d.generics:
        s += " " + d.generics
    s += " " + ((d.recv + ".") if d.recv else "") + d.name
    s += "(" + ", ".join(render_param(p) for p in d.params if not (set(p["mods"]) & {"private", "protected", "internal"})) + ")"
    if d.ret:
        s += ": " + d.ret
    elif d.expr_body:
        s += ": (inferred)"
    return s


def render_prop(d):
    mods = [m for m in KEEP_PROP_MODS if m in d.mods]
    mutable = d.mutable and not d.setter_private
    s = " ".join(mods + ["var" if mutable else "val"])
    s += " " + ((d.recv + ".") if d.recv else "") + d.name
    t = d.type or literal_type(d.init) or "(inferred)"
    return s + ": " + t


HIDDEN_TYPE = "\u2039hidden type\u203a"
NONPUBLIC_MODS = {"private", "protected", "internal"}


def render_ctor_param(p, hidden):
    """A constructor property declared private, protected or internal is still a required constructor ARGUMENT, so a test must be
    able to pass it. Its TYPE is listed, in position; its NAME is withheld (option C, owner decision 2026-12-05). If the type
    itself names a class or name that is not public, the type is withheld too and shown as the placeholder."""
    if not (set(p["mods"]) & NONPUBLIC_MODS):
        return render_param(p)
    ty = HIDDEN_TYPE if set(IDENT.findall(p["type"])) & hidden else p["type"]
    return ("vararg " if p["vararg"] else "") + ty + (" = ..." if p["default"] else "")


def render_ctor(d, hidden=frozenset()):
    return "(" + ", ".join(render_ctor_param(p, hidden) for p in d.params) + ")"


def esc(t):
    return t.replace("|", "\\|")


class Rendered:
    pass


def collect_public(cls, hidden_types, private_names, doc_skipped, counts):
    """Collect the public surface of one class-like Decl."""
    r = Rendered()
    r.cls = cls
    r.funs, r.props, r.consts, r.ctors, r.companions = [], [], [], [], []
    r.guarantees = []
    for m in cls.members:
        if m.eff != "public":
            continue
        if m.kind == "fun":
            r.funs.append(m)
        elif m.kind == "prop":
            (r.consts if m.is_const else r.props).append(m)
        elif m.kind == "ctor":
            r.ctors.append(m)
    return r


def build(files):
    private_only, public_names = compute_sets(files)
    hidden_classes, declared_public = set(), set()
    for f in files:
        walk(f.root, lambda d: hidden_classes.add(d.name) if d.kind == "class" and d.eff != "public" else None)
        walk(f.root, lambda d: declared_public.add(d.name) if d.kind == "class" and d.eff == "public" else None)
    # a name is un-hidden only if some class of that name is DECLARED public. Tokens that merely appear in a public
    # signature (e.g. an internal supertype of a public class) must not un-hide it.
    hidden_classes -= declared_public
    return private_only, public_names, hidden_classes


def kdoc_clean(d, private_only):
    if not d.doc:
        return None, False
    para = kdoc_first_paragraph(d.doc)
    if not para:
        return None, False
    para = re.sub(r"\s+", " ", para)
    toks = set(IDENT.findall(para))
    if toks & private_only or re.search(r"\.kt\b", para):
        return None, True
    return para, False


def generate(sources, rev, sha, date):
    files = [FileParser(p, s) for p, s in sorted(sources.items())]
    private_only, public_names, hidden_classes = build(files)
    stats = {"classes": 0, "functions": 0, "properties": 0, "constants": 0, "constructors": 0,
             "excluded": {"private": 0, "protected": 0, "internal": 0},
             "excluded_by_scope": {}, "doc_skipped": [], "doc_listed": 0}
    sections = []   # (fqn, text)
    guarantees = {}
    toplevel = {}
    # statistics on exclusions
    for d in all_decls(files):
        if d.eff != "public" and d.kind in ("class", "fun", "prop", "ctor"):
            stats["excluded"][d.eff] += 1
            anc = d.parent
            while anc is not None and anc.kind == "class" and anc.eff != "public":
                anc = anc.parent
            if anc is None or anc.kind != "class":
                scope = (anc.fqn if anc is not None else "") + " (package-level)"
            else:
                scope = outer_fqn(anc.fqn)
            stats["excluded_by_scope"].setdefault(scope, {"private": 0, "protected": 0, "internal": 0})
            stats["excluded_by_scope"][scope][d.eff] += 1

    def doc_for(label, d, bucket):
        para, skipped = kdoc_clean(d, private_only)
        if skipped:
            stats["doc_skipped"].append(label)
        elif para:
            bucket.append((label, para))
            stats["doc_listed"] += 1

    def render_class(c, bucket_key):
        out = []
        pub = [m for m in c.members if m.eff == "public"]
        funs = sorted((m for m in pub if m.kind == "fun"), key=lambda m: (m.name, render_fun(m)))
        props = sorted((m for m in pub if m.kind == "prop" and not m.is_const), key=lambda m: m.name)
        consts = sorted((m for m in pub if m.kind == "prop" and m.is_const), key=lambda m: m.name)
        ctors = [m for m in pub if m.kind == "ctor"]
        comps = [m for m in pub if m.kind == "class" and "companion" in m.mods]
        strings = {}
        for f in files:
            if c in f.classes or c.parent is f.root:
                strings = file_cmap(f)
                break
        out.append("## %s" % c.fqn)
        out.append("")
        out.append("- Kind: %s" % c.ckind)
        sup = [s for s in c.supers if IDENT.match(s) and IDENT.match(s).group(0) not in hidden_classes]
        if sup:
            out.append("- Supertypes: " + ", ".join("`%s`" % s for s in sup))
        if c.generics:
            out.append("- Type parameters: `%s`" % c.generics)
        cl = []
        if c.params and c.ctor_public and c.ckind.split()[-1] == "class":
            cl.append("`%s`" % render_ctor(c, hidden_classes | private_only))
        for k in ctors:
            cl.append("`%s`" % render_ctor(k, hidden_classes | private_only))
        for line in cl:
            out.append("- Constructor: " + line)
        if getattr(c, "entries", None):
            out.append("- Entries: " + ", ".join(c.entries))
        stats["classes"] += 1
        stats["constructors"] += len(cl)
        pr = [m for m in props]
        if pr:
            out += ["", "### Properties", ""] + ["- `%s`" % render_prop(m) for m in pr]
            stats["properties"] += len(pr)
        if funs:
            out += ["", "### Functions", ""] + ["- `%s`" % render_fun(m) for m in funs]
            stats["functions"] += len(funs)
        if consts:
            out += ["", "### Constants", ""]
            for m in consts:
                v = eval_const(m.init, strings)
                t = m.type or literal_type(m.init) or "(inferred)"
                out.append("- `const val %s: %s`%s" % (m.name, t, (" = `%s`" % v) if v is not None else " = (not a literal)"))
            stats["constants"] += len(consts)
        for cp in comps:
            cpub = [m for m in cp.members if m.eff == "public"]
            cfuns = sorted((m for m in cpub if m.kind == "fun"), key=lambda m: (m.name, render_fun(m)))
            cprops = sorted((m for m in cpub if m.kind == "prop" and not m.is_const), key=lambda m: m.name)
            cconsts = sorted((m for m in cpub if m.kind == "prop" and m.is_const), key=lambda m: m.name)
            if not (cfuns or cprops or cconsts):
                continue
            out += ["", "### Companion object (accessed as `%s.<name>`)" % c.name, ""]
            for m in cprops:
                out.append("- `%s`" % render_prop(m))
            for m in cfuns:
                out.append("- `%s`" % render_fun(m))
            for m in cconsts:
                v = eval_const(m.init, strings)
                t = m.type or literal_type(m.init) or "(inferred)"
                out.append("- `const val %s: %s`%s" % (m.name, t, (" = `%s`" % v) if v is not None else " = (not a literal)"))
            stats["properties"] += len(cprops)
            stats["functions"] += len(cfuns)
            stats["constants"] += len(cconsts)
            for m in cfuns:
                doc_for("%s: %s" % (c.fqn, render_fun(m)), m, bucket_key)
        doc_for(c.fqn, c, bucket_key)
        for m in funs:
            doc_for("%s: %s" % (c.fqn, render_fun(m)), m, bucket_key)
        out.append("")
        return out

    body = []
    guar = []

    def visit(container):
        for m in sorted(container.members, key=lambda x: (x.fqn, x.name)):
            if m.kind == "class" and m.eff == "public" and "companion" not in m.mods:
                key = []
                body.extend(render_class(m, key))
                if key:
                    guar.append((m.fqn, key))
                visit(m)

    for f in files:
        visit(f.root)
    # top-level
    tl = {}
    for f in files:
        for m in f.root.members:
            if m.eff == "public" and m.kind in ("fun", "prop"):
                tl.setdefault(f.package, []).append(m)
    for pkg in sorted(tl):
        items = tl[pkg]
        out = ["## %s (package-level declarations)" % pkg, ""]
        key = []
        funs = sorted((m for m in items if m.kind == "fun"), key=lambda m: (m.name, render_fun(m)))
        props = sorted((m for m in items if m.kind == "prop" and not m.is_const), key=lambda m: m.name)
        consts = sorted((m for m in items if m.kind == "prop" and m.is_const), key=lambda m: m.name)
        if props:
            out += ["### Properties", ""] + ["- `%s`" % render_prop(m) for m in props] + [""]
            stats["properties"] += len(props)
        if funs:
            out += ["### Functions", ""] + ["- `%s`" % render_fun(m) for m in funs] + [""]
            stats["functions"] += len(funs)
        if consts:
            out += ["### Constants", ""]
            for m in consts:
                v = eval_const(m.init, file_cmap(next(f for f in files if m in f.root.members)))
                t = m.type or literal_type(m.init) or "(inferred)"
                out.append("- `const val %s: %s`%s" % (m.name, t, (" = `%s`" % v) if v is not None else " = (not a literal)"))
            out.append("")
            stats["constants"] += len(consts)
        for m in funs:
            doc_for("%s: %s" % (pkg, render_fun(m)), m, key)
        if key:
            guar.append((pkg, key))
        body.extend(out)

    extra = {}
    pe = persisted_entries(files, extra)
    stats["unclassified_string_consts"] = extra["unclassified_string_consts"]
    stats["persisted"] = [list(e) for e in pe]
    head = ["# CipherKey observable signature sheet", "",
            "GENERATED FILE - do not edit. Regenerate with gen_signatures.py.", "",
            "- Revision: %s (%s)" % (rev, sha),
            "- Generated: %s" % date, "",
            "Scope: public names and signatures, persisted state, documented guarantees. "
            "Nothing else is observable.", "",
            "Constructor parameters shown as a bare type are positional: pass them in the order listed, their names are not "
            "part of the sheet. A bare type marked \u2039hidden type\u203a is not public, so that class cannot be constructed from a test.", ""]
    parts = head + body
    parts += ["## Persisted state", "",
              "Preference key strings, preference file names and KeyStore aliases that the code reads or writes. "
              "Strings are exact. The last column gives the class or package that declares each row.", ""]
    parts += ["| Kind | Value | Declared in |", "|---|---|---|"]
    for k, v, o in pe:
        parts.append("| %s | `%s` | %s |" % (esc(k), esc(v), esc(o)))
    parts.append("")
    parts += ["## Documented guarantees", "",
              "First KDoc paragraph of each public class and public function that has one.", ""]
    for owner, items in guar:
        for label, para in items:
            parts.append("- `%s`: %s" % (esc(label), para))
    parts.append("")
    return "\n".join(parts), stats, (private_only, public_names)

# ----------------------------------------------------------------------------- selfcheck


def selfcheck(sheet_text, sources):
    files = [FileParser(p, s) for p, s in sorted(sources.items())]
    private_only, _, _ = build(files)
    hits = []
    for no, ln in enumerate(sheet_text.split("\n"), 1):
        for w in set(IDENT.findall(ln)):
            if w in private_only:
                hits.append("private/protected/internal name in sheet: %s" % w)
        if re.search(r"\.kt\b", ln):
            hits.append("file reference '.kt' in sheet")
        if re.search(r"app/src/|src/main", ln):
            hits.append("path in sheet")
    return sorted(set(hits))

# ----------------------------------------------------------------------------- cli


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rev", default="origin/main")
    ap.add_argument("--out", default="SIGNATURES.md")
    ap.add_argument("--git-dir", default=DEFAULT_GIT_DIR)
    ap.add_argument("--root", default="app/src/main")
    ap.add_argument("--date", default=None)
    ap.add_argument("--stats", default=None)
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args(argv)
    sources, sha = read_sources(a.git_dir, a.rev, a.root)
    if a.selfcheck:
        with open(a.out, encoding="utf-8") as fh:
            text = fh.read()
        hits = selfcheck(text, sources)
        if hits:
            print("SELFCHECK FAILED (%d hits)" % len(hits))
            for h in hits:
                print("  " + h)
            return 1
        print("SELFCHECK OK: %s" % a.out)
        return 0
    date = a.date or datetime.date.today().isoformat()
    text, stats, _ = generate(sources, a.rev, sha, date)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text)
    if a.stats:
        stats["sheet_bytes"] = len(text.encode("utf-8"))
        stats["files"] = len(sources)
        with open(a.stats, "w", encoding="utf-8") as fh:
            json.dump(stats, fh, indent=1, sort_keys=True)
    print("wrote %s (%d bytes)" % (a.out, len(text.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())

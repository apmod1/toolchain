#!/usr/bin/env python3
"""Writes TEST_NAMES.txt for the mutant agent: the test CLASS names and the test FUNCTION names, and nothing else.

  gen_test_names.py [--git-dir DIR] [--rev REV] [--out FILE]

Reads the Kotlin (.kt) test sources of a git revision (git ls-tree / git show only; no checkout is opened) under app/src/test. A small lexer
drops comments, string and character literals and everything that is not a token, then finds every function annotated @Test
(also @org.junit.Test, and with arguments) and the class that encloses it. Output format:

    ClassName
      test name one
      test name two

A class without a @Test function is not listed (support classes, fakes, helpers never appear). Nothing from a test body, a
comment, a string or a support file is copied; only identifiers after `class` and after `fun` are. Nested classes are written
as Outer.Inner. Tests inherited from a base class are listed under the class that declares them."""
import sys, os, re, subprocess, argparse

DEFAULT_GIT_DIR = os.environ.get("SEP_GIT_DIR", "/home/vboxuser/CipherKey1/.git")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def tokens(src):
    """Yields (kind, value): 'id', 'bt' (backtick name), or 'p' (one punctuation character). Comments and literals are skipped."""
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == "/" and src.startswith("//", i):
            j = src.find("\n", i); i = n if j < 0 else j; continue
        if c == "/" and src.startswith("/*", i):
            depth, i = 1, i + 2
            while i < n and depth:
                if src.startswith("/*", i): depth += 1; i += 2
                elif src.startswith("*/", i): depth -= 1; i += 2
                else: i += 1
            continue
        if src.startswith('"""', i):
            j = src.find('"""', i + 3)
            if j < 0: return
            while src.startswith('"', j + 3): j += 1                  # a raw string may end with extra quotes
            i = j + 3; continue
        if c == '"':
            i += 1
            while i < n and src[i] != '"' and src[i] != "\n":
                i += 2 if src[i] == "\\" else 1
            i += 1; continue
        if c == "'":
            i += 1
            while i < n and src[i] != "'" and src[i] != "\n":
                i += 2 if src[i] == "\\" else 1
            i += 1; continue
        if c == "`":
            j = src.find("`", i + 1); k = src.find("\n", i + 1)
            if j < 0 or (0 <= k < j): i += 1; continue
            yield "bt", src[i + 1:j]; i = j + 1; continue
        m = IDENT.match(src, i)
        if m: yield "id", m.group(); i = m.end(); continue
        if not c.isspace(): yield "p", c
        i += 1


def tests_in(src):
    """[(class path, test name)] in declaration order."""
    toks = list(tokens(src)); out = []; stack = []; pending = None; want_fun = False; i = 0
    while i < len(toks):
        k, v = toks[i]
        if k == "id" and v == "class" and i + 1 < len(toks) and toks[i + 1][0] == "id":
            pending = toks[i + 1][1]; want_fun = False; i += 2; continue
        if k == "id" and v in ("object", "interface"):
            pending = None; want_fun = False
        elif k == "p" and v == "@":
            j = i + 1; last = None                                      # a dotted name: id ( . id )*
            while j < len(toks) and toks[j][0] == "id":
                last = toks[j][1]; j += 1
                if j + 1 < len(toks) and toks[j] == ("p", ".") and toks[j + 1][0] == "id": j += 1
                else: break
            if last == "Test": want_fun = True
            i = j; continue
        elif k == "id" and v == "fun":
            j = i + 1
            if want_fun:
                if j < len(toks) and toks[j] == ("p", "<"):
                    d = 0
                    while j < len(toks):
                        d += (toks[j] == ("p", "<")) - (toks[j] == ("p", ">")); j += 1
                        if d == 0: break
                if j + 2 < len(toks) and toks[j][0] in ("id", "bt") and toks[j + 1] == ("p", "."): j += 2   # extension receiver
                if j < len(toks) and toks[j][0] in ("id", "bt") and stack:
                    cls = [c for c in stack if c]
                    if cls: out.append((".".join(cls), toks[j][1]))
            want_fun = False; pending = None
        elif k == "p" and v == "{":
            stack.append(pending); pending = None; want_fun = False
        elif k == "p" and v == "}":
            if stack: stack.pop()
            pending = None; want_fun = False
        i += 1
    return out


def git(gd, *args):
    p = subprocess.run(["git", "--git-dir", gd] + list(args), capture_output=True)
    if p.returncode != 0: sys.exit("gen_test_names: git %s failed: %s" % (args[0], p.stderr.decode("utf-8", "replace").strip()[:200]))
    return p.stdout


def generate(gd, rev):
    files = [f for f in git(gd, "ls-tree", "-r", "--name-only", rev, "--", "app/src/test").decode().split("\n") if f.endswith(".kt")]
    by_class = {}
    for f in sorted(files):
        for cls, name in tests_in(git(gd, "show", "%s:%s" % (rev, f)).decode("utf-8", "replace")):
            by_class.setdefault(cls, []).append(name)
    lines = []
    for cls in sorted(by_class):
        lines.append(cls)
        lines += ["  " + n for n in by_class[cls]]
    return "\n".join(lines) + ("\n" if lines else ""), len(by_class), sum(len(v) for v in by_class.values())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--git-dir", default=DEFAULT_GIT_DIR); ap.add_argument("--rev", default="origin/main"); ap.add_argument("--out", default="TEST_NAMES.txt")
    a = ap.parse_args()
    text, nc, nt = generate(a.git_dir, a.rev)
    open(a.out, "w", encoding="utf-8").write(text)
    print("wrote %s: %d class(es), %d test name(s)" % (a.out, nc, nt))


if __name__ == "__main__":
    main()

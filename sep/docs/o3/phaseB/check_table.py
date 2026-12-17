#!/usr/bin/env python3
"""Read-only static check of a grant table. Runs no launcher. Usage: python3 -I check_table.py <header.h>"""
import os, re, subprocess, sys

header = os.path.abspath(sys.argv[1])
names = ("CK_JAVA_PATH", "CK_RX", "CK_RO", "CK_RW", "CK_NEVER_C", "CK_NEVER_S")
src = '#include "%s"\n' % header + "".join("@@ tag%d %s\n" % (i, n) for i, n in enumerate(names))
out = subprocess.run(["gcc", "-E", "-P", "-"], input=src, capture_output=True, text=True, check=True).stdout

table = {}
for chunk in out.split("@@")[1:]:
    tag, body = chunk.split(None, 1)
    name = names[int(tag[3:])]
    # adjacent string literals are one path; entries are separated by commas
    table[name] = ["".join(re.findall(r'"([^"]*)"', part)) for part in body.split(",") if '"' in part]


def under(a, b):
    return b == "/" and a == "/" or a == b or a.startswith(b.rstrip("/") + "/") and b != "/"


def never(g):
    if g == "/": return "grant of /"
    for c in table["CK_NEVER_C"]:
        if g == c or c.startswith(g.rstrip("/") + "/"): return "equals or is above container " + c
    for s in table["CK_NEVER_S"]:
        if g == s or s.startswith(g + "/") or g.startswith(s + "/"): return "touches subtree " + s
    return None


problems = 0
java = table["CK_JAVA_PATH"][0]
grants = [(k, p) for k in ("CK_RX", "CK_RO", "CK_RW") for p in table[k]]
for kind, p in grants + [("CK_JAVA_PATH", java), ("(proc grant)", "/proc/12345")]:
    notes = []
    if kind != "(proc grant)":
        if not os.path.exists(p): notes.append("MISSING (skipped at run time)")
        if os.path.realpath(p) != p: notes.append("LINK in path, real " + os.path.realpath(p) + " (launcher would REFUSE)")
    if not p.startswith("/") or os.path.normpath(p) != p: notes.append("not normalised")
    why = never(p)
    if why: notes.append(why)
    if notes:
        problems += any("MISSING" not in n for n in notes)
        print("%-13s %s: %s" % (kind, p, "; ".join(notes)))
covered = any(java == e or java.startswith(e + "/") for e in table["CK_RX"])
print("java path covered by RX:", covered)
print("entries: RX %d, RO %d, RW %d, never-container %d, never-subtree %d" % tuple(len(table[n]) for n in names[1:]))
print("problems (not counting missing entries):", problems + (not covered))

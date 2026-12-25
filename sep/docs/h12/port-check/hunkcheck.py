#!/usr/bin/env python3
"""hunkcheck.py BASE SIDE TARGET [label]
For every hunk of diff(BASE -> SIDE) (git diff -U0, histogram), report whether its post-image
is present in TARGET:
  STRICT  = 2 context lines before + added lines + 2 context lines after occur contiguously in TARGET
  BLOCK   = the added lines occur contiguously in TARGET (context differs: something next to it changed)
  PARTIAL = only k of n added lines occur anywhere in TARGET (multiset)
  ABSENT  = none of the added lines occur in TARGET
For a pure deletion hunk, STRICT means ctx_before+ctx_after are adjacent in TARGET (the deleted lines are gone there),
and 'DEL-KEPT' means the deleted block still occurs contiguously in TARGET.
Read-only; prints one row per hunk."""
import sys, subprocess, re, collections

def lines(p):
    return open(p, encoding="utf-8").read().split("\n")

def hunks(a, b):
    out = subprocess.run(["git", "diff", "--no-index", "--histogram", "-U0", "--", a, b], capture_output=True, text=True).stdout
    hs = []
    for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", out, re.M):
        os_, oc, ns, nc = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
        hs.append((os_, oc, ns, nc))
    return hs

def find(seq, sub):
    if not sub: return True
    n = len(sub)
    return any(seq[i:i + n] == sub for i in range(len(seq) - n + 1))

def main():
    base, side, target = sys.argv[1:4]
    A, B, T = lines(base), lines(side), lines(target)
    tcount = collections.Counter(T)
    rows = collections.Counter()
    for (os_, oc, ns, nc) in hunks(base, side):
        new = B[ns - 1: ns - 1 + nc] if nc else []
        old = A[os_ - 1: os_ - 1 + oc] if oc else []
        # context taken from SIDE around the post-image
        start = ns - 1 if nc else ns          # for nc == 0, git's ns is the line BEFORE the deletion point
        end = start + nc
        cb, ca = B[max(0, start - 2): start], B[end: end + 2]
        if nc and find(T, cb + new + ca): st = "STRICT"
        elif nc and find(T, new): st = "BLOCK"
        elif not nc:
            st = "STRICT" if find(T, cb + ca) else ("DEL-KEPT" if find(T, old) else "DEL-CTX-CHANGED")
        else:
            k = sum(1 for l in new if tcount[l] > 0)
            st = "PARTIAL %d/%d" % (k, nc) if k else "ABSENT"
        old_left = sum(1 for l in old if l.strip() and tcount[l] > 0 and l not in B)   # removed lines still in TARGET (that SIDE does not have elsewhere)
        rows[st.split()[0]] += 1
        print("%-16s side %4d+%-3d base %4d-%-3d removed-but-in-target %d | %s" % (
            st, ns, nc, os_, oc, old_left, (new[0] if new else ("DEL: " + (old[0] if old else "")))[:90].strip()))
    print("SUMMARY", dict(rows))

main()

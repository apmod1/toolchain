#!/usr/bin/env python3
"""Compares two H12 mutant lists with the change record between them (stdlib only).
usage: compare_lists.py V1.json V2.json CHANGE_RECORD.json

CHANGE_RECORD.json: {"v1_sha256", "v2_sha256", "v1_ids": [...], "changes": [{"id", "kind": "reanchored"|"text"|"new"|"retired", "reason", ...}]}.
`reanchored` covers a difference in `edits`; `text` covers a difference in `description` or `expected_effect`; one id may have one entry of each.
A difference in any other field of a mutant, or in the order of the ids both lists have, has no kind and is always refused. An entry that records no difference is refused too.
For every changed edit the part that differs between `old` and `new` is printed for v1 and for v2 side by side, one hunk per separate change, so that
a re-anchored mutant that now makes two faults is visible. It is for a reader: the exit code does not judge it.
Exit 0: every difference is recorded. 1: at least one problem (one PROBLEM line each). 2: usage, or a file that cannot be read.
"""
import difflib, hashlib, itertools, json, re, sys, textwrap

KINDS = ("reanchored", "text", "new", "retired")
TEXT_FIELDS = ("description", "expected_effect")
WIDTH = 72


def load(path):
    with open(path, "rb") as fh: data = fh.read()
    return json.loads(data.decode("utf-8")), hashlib.sha256(data).hexdigest()


def by_id(lst, label, problems):
    out = {}
    for m in lst:
        if m["id"] in out: problems.append("%s: duplicate id %s" % (label, m["id"]))
        out[m["id"]] = m
    return out


def hunks(edit):
    """The separate changed parts between old and new, token by token (not one span from the first to the last difference)."""
    if edit is None: return ["(no such edit)"]
    old, new = (re.findall(r"\w+|\s+|[^\w\s]", edit[k]) for k in ("old", "new"))
    ops = difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
    return ["%r -> %r" % ("".join(old[i:j]), "".join(new[k:l])) for tag, i, j, k, l in ops if tag != "equal"]


def side_by_side(left, right):
    a = [x for h in left for x in textwrap.wrap(h, WIDTH, subsequent_indent="    ", drop_whitespace=False)]
    b = [x for h in right for x in textwrap.wrap(h, WIDTH, subsequent_indent="    ", drop_whitespace=False)]
    for l, r in itertools.zip_longest(a, b, fillvalue=""): print("    %-*s | %s" % (WIDTH, l, r))


def show_text(mid, field, x, y):
    print("\n%s, field %s" % (mid, field))
    for label, v in (("v1", x), ("v2", y)):
        print("    %s: %s" % (label, textwrap.fill(repr(v), WIDTH * 2, subsequent_indent="        ")))


def show(mid, e1, e2):
    for n, (a, b) in enumerate(itertools.zip_longest(e1, e2), 1):
        if a == b: continue
        h1, h2 = hunks(a), hunks(b)
        print("\n%s, edit %d, v1 file %s, v2 file %s" % (mid, n, *(x["file"] if x else "(no such edit)" for x in (a, b))))
        print("    %-*s | %s" % (WIDTH, "v1: %d hunk(s)" % len(h1), "v2: %d hunk(s)%s" % (len(h2), "" if h1 == h2 else "   <-- the changed part differs from v1")))
        side_by_side(h1, h2)
        o1, o2 = (x["old"] if x else "(no such edit)" for x in (a, b))
        if o1 != o2:
            print("    the old text differs:")
            side_by_side([repr(o1)], [repr(o2)])


def compare(v1_path, v2_path, record_path):
    (l1, sha1), (l2, sha2), (rec, _) = load(v1_path), load(v2_path), load(record_path)
    problems = []
    a, b = by_id(l1, "v1", problems), by_id(l2, "v2", problems)
    for key, got in (("v1_sha256", sha1), ("v2_sha256", sha2)):
        if rec.get(key) != got: problems.append("%s in the record is %s, the file is %s" % (key, rec.get(key), got))
    ids = rec.get("v1_ids")
    if not isinstance(ids, list) or sorted(ids) != sorted(m["id"] for m in l1): problems.append("v1_ids in the record are not the ids of v1")
    recorded = {}
    for c in rec.get("changes", []):
        mid, kind = c.get("id"), c.get("kind")
        if kind not in KINDS: problems.append("%s: unknown kind %r" % (mid, kind)); continue
        if not (isinstance(c.get("reason"), str) and c["reason"].strip()): problems.append("%s: the %s entry has no reason" % (mid, kind))
        if kind in recorded.setdefault(mid, set()): problems.append("%s: two %s entries" % (mid, kind))
        recorded[mid].add(kind)
    if [i for i in a if i in b] != [i for i in b if i in a]: problems.append("the ids present in both lists are in a different order; no kind covers it")
    for mid in sorted(set(a) | set(b) | set(recorded), key=str):
        kinds = recorded.get(mid, set()); need = set()
        if mid in a and mid in b:
            m1, m2 = a[mid], b[mid]
            for k in sorted(set(m1) | set(m2)):
                if k in m1 and k in m2 and m1[k] == m2[k]: continue
                if k == "edits": need.add("reanchored"); show(mid, m1.get(k, []), m2.get(k, []))
                elif k in TEXT_FIELDS: need.add("text"); show_text(mid, k, m1.get(k), m2.get(k))
                else: problems.append("%s: field %s differs (%r -> %r); no kind covers it" % (mid, k, m1.get(k), m2.get(k)))
        elif mid in a: need.add("retired")
        elif mid in b: need.add("new")
        else: problems.append("%s: in the record but in neither list" % mid); continue
        for k in sorted(need - kinds): problems.append("%s: %s, not recorded" % (mid, {"reanchored": "edits differ", "text": "description or expected_effect differs",
                                                                                   "retired": "in v1 and missing from v2", "new": "in v2 and not in v1"}[k]))
        for k in sorted(kinds - need): problems.append("%s: recorded as %s, but the lists do not show that" % (mid, k))
    print("\n%d mutants in v1, %d in v2, %d ids with a record entry" % (len(a), len(b), len(recorded)))
    for p in problems: print("PROBLEM " + p)
    print("compare: %s" % ("%d problem(s)" % len(problems) if problems else "every difference is recorded"))
    return 1 if problems else 0


def main():
    if len(sys.argv) != 4: print(__doc__); return 2
    try:
        return compare(*sys.argv[1:])
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print("cannot compare: %s: %s" % (type(e).__name__, e)); return 2


if __name__ == "__main__":
    sys.exit(main())

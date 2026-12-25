#!/usr/bin/env python3
"""astcmp.py A.py B.py : top-level definitions compared by AST (comments, docstrings and layout ignored; order ignored).
Prints, per top-level name: SAME, CHANGED, ONLY-A, ONLY-B; and whether the top-level ORDER differs. Read-only."""
import ast, sys

def strip_doc(node):
    for n in ast.walk(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and n.body \
           and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
    return node

def defs(path):
    tree = strip_doc(ast.parse(open(path, encoding="utf-8").read()))
    out, order, k = {}, [], 0
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)): name = n.name
        elif isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name): name = n.targets[0].id
        elif isinstance(n, (ast.Import, ast.ImportFrom)): name = "<import %d>" % k; k += 1
        else: name = "<stmt %d: %s>" % (k, type(n).__name__); k += 1
        out[name] = ast.dump(n, include_attributes=False); order.append(name)
    return out, order

a, oa = defs(sys.argv[1]); b, ob = defs(sys.argv[2])
for name in sorted(set(a) | set(b), key=lambda x: (oa + ob).index(x)):
    st = "SAME" if a.get(name) == b.get(name) else ("ONLY-A" if name not in b else "ONLY-B" if name not in a else "CHANGED")
    if st != "SAME" or "-v" in sys.argv: print("%-8s %s" % (st, name))
common = [x for x in oa if x in b]; commonb = [x for x in ob if x in a]
print("same top-level order of common names:", common == commonb)
if common != commonb:
    moved = [x for i, x in enumerate(common) if commonb.index(x) != i]
    print("  first names whose position differs:", moved[:8])
print("counts: SAME %d, CHANGED %d, ONLY-A %d, ONLY-B %d" % (
    sum(1 for n in set(a) & set(b) if a[n] == b[n]), sum(1 for n in set(a) & set(b) if a[n] != b[n]), len(set(a) - set(b)), len(set(b) - set(a))))

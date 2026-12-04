#!/usr/bin/env python3
"""Mutation sanity: break gen_signatures.py in several ways and show test_sigsheet.py fails each time."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "gen_signatures.py")).read()

MUTANTS = [
    ("M1 list private members", 'pub = [m for m in c.members if m.eff == "public"]', "pub = list(c.members)"),
    ("M2 drop persisted-state filter", '            kind = None\n            if "ALIAS" in nm:',
     '            kind = "Const"\n            if "ALIAS" in nm:'),
    ("M3 include function bodies", "            return match(M, k, end)\n        if M[k:k + 1] == \"=\":\n            d.expr_body = True",
     "            d.body = T_[k:match(M, k, end)]\n            return match(M, k, end)\n        if M[k:k + 1] == \"=\":\n            d.expr_body = True"),
    ("M4 leak file paths", 'out.append("## %s" % c.fqn)', 'out.append("## %s  (app/src/main/java/%s.kt:12)" % (c.fqn, c.name))'),
    ("M5 treat internal as public", 'for v in ("private", "protected", "internal"):', 'for v in ("private", "protected"):'),
    ("M6 no KDoc private-name skip", "if toks & private_only or re.search", "if re.search"),
    ("M7 selfcheck never fails", "            if w in private_only:", "            if False:"),
]


def main():
    fails = 0
    for name, old, new in MUTANTS:
        text = SRC
        assert text.count(old) == 1, (name, text.count(old))
        text = text.replace(old, new)
        if name.startswith("M3"):
            text = text.replace("    return s\n\n\ndef render_prop", "    return s + getattr(d, 'body', '')\n\n\ndef render_prop")
            text = text.replace("d.body = T_[", "d.body = self.T[")
            assert "getattr(d, 'body'" in text
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "gen_signatures.py")
            open(p, "w").write(text)
            r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "test_sigsheet.py")],
                               env=dict(os.environ, SIGSHEET_GEN=p), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = r.stdout.decode()
        failed = [l for l in out.split("\n") if l.startswith(("FAIL:", "ERROR:"))]
        killed = r.returncode != 0
        print("%s: %s (%d failing tests)" % (name, "KILLED" if killed else "SURVIVED", len(failed)))
        for l in failed[:4]:
            print("    " + l)
        if not killed:
            fails += 1
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

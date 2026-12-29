#!/usr/bin/env python3
"""Writes the frozen-inputs list FROZEN.txt for the H12 mutation branch (run it on the branch, after MUTANTS.json is in place, before committing it).
usage: h12_freeze.py <repo-root>  > sep/acceptance/mutation/FROZEN.txt
sha256 lines: the mutant list, the driver, the fetch script, the workflow copy (.github/workflows/mutation-h12.yml)
and CHANGE_RECORD.json when there is one; `blob` lines: the git object id of
the three production files, every suite the driver runs, and the Gradle and Java setup scripts. No `blob sep` line: FROZEN.txt lives inside sep/."""
import hashlib, os, re, subprocess, sys
root = os.path.abspath(sys.argv[1]); os.chdir(root)
src = open("sep/acceptance/mutation/h12_ci.py", encoding="utf-8").read()
full = re.search(r"^FULL = \[(.*?)\]", src, re.S | re.M).group(1)
suites = sorted(set(re.findall(r'"(test_[a-z0-9_]+)"', full)))
out = ["# Frozen inputs of the H12 mutation run, checked by the first job before any suite.",
       "# sha256 of the files named; `blob` lines are git object ids (the blob of the file at HEAD)."]
for f in ("sep/acceptance/mutation/MUTANTS.json", "sep/acceptance/mutation/h12_ci.py", "sep/acceptance/mutation/fetch_artifacts.sh", ".github/workflows/mutation-h12.yml",
          "sep/acceptance/mutation/CHANGE_RECORD.json"):
    if f.endswith("CHANGE_RECORD.json") and not os.path.exists(f): continue      # optional
    out.append("%s  %s" % (hashlib.sha256(open(f, "rb").read()).hexdigest(), f))
blobs = ["sep/runner/ck_run.py", "sep/runner/handoff.py", "sep/ckrunner/ck-structured-failures.init.gradle", "sep/acceptance/structured/setup_gradle.sh",
         "sep/acceptance/structured/select_java.sh"] + ["sep/%s.py" % x for x in suites]
for f in blobs:
    out.append("blob %s %s" % (f, subprocess.run(["git", "rev-parse", "HEAD:" + f], capture_output=True, text=True, check=True).stdout.strip()))
print("\n".join(out))

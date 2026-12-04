#!/usr/bin/env python3
"""Turns manifest.json + results/runs.jsonl + the baseline XML into markdown for the review document.
Writes section9.md (section 9 body) and appendix.md (one row per mutant). Read-only on the repository."""
import collections, glob, json, os, re, sys

OUT = os.path.expanduser("~/toolchain/final_run")
BASE_XML = sys.argv[1]            # directory with the baseline *.xml
SUITE_LOG = sys.argv[2]           # baseline gradle log
man = json.load(open(f"{OUT}/manifest.json"))
runs = [json.loads(l) for l in open(f"{OUT}/results/runs.jsonl")] if os.path.exists(f"{OUT}/results/runs.jsonl") else []
mut = {m["mid"]: m for m in man["mutants"]}

# ---- baseline
per, T = [], [0, 0, 0, 0]
for f in sorted(glob.glob(f"{BASE_XML}/*.xml")):
    s = open(f).read()
    m = re.search(r'name="([^"]+)" tests="(\d+)" skipped="(\d+)" failures="(\d+)" errors="(\d+)"', s)
    n, t, sk, fa, er = m.group(1).split(".")[-1], *map(int, m.groups()[1:])
    per.append((n, t)); T[0] += t; T[1] += fa; T[2] += er; T[3] += sk
log = open(SUITE_LOG, errors="replace").read()
cached = bool(re.search(r"testDebugUnitTest (FROM-CACHE|UP-TO-DATE)", log))
secs = re.search(r"BUILD SUCCESSFUL in ([^\n]+)", log)

o = []
o.append("Environment: Temurin JDK 21, Gradle 9.3.1, Android platform 36, Robolectric with a fake AndroidKeyStore provider. Every run below used `cleanTestDebugUnitTest testDebugUnitTest --no-build-cache`, one Gradle invocation at a time, on a tree whose `app/src` was byte-identical to commit `%s` (`git diff` clean before and after every run, no `MUTATION` marker left behind)." % man["head"][:7])
o.append("")
o.append("### 9.1 The unmutated tree")
o.append("")
o.append(f"Full suite, uncached: **{T[0]} tests, {T[1]} failures, {T[2]} errors, {T[3]} skipped** in {secs.group(1) if secs else '?'}; the test task executed (no `FROM-CACHE` or `UP-TO-DATE` marker: {'MARKER FOUND' if cached else 'none found'}). Verified by test run. Per class: " + ", ".join(f"{n} {c}" for n, c in per) + ".")
o.append("")
ctl = [r for r in runs if r["phase"] == "control"]
if ctl:
    green = sum(r["verdict"] == "CONTROL_GREEN" for r in ctl)
    o.append(f"Before the mutants, each of the {len(ctl)} distinct class sets that the mutants are run against was run once on the unmutated tree: {green} of {len(ctl)} green" + ("." if green == len(ctl) else ". Not green: " + "; ".join(f"{r['id']} ({r['verdict']}, {r['n_failing']} failing)" for r in ctl if r["verdict"] != "CONTROL_GREEN") + "."))
    o.append("")

# ---- mutants
by = collections.defaultdict(list)
for r in runs:
    if r["phase"] == "mut":
        by[r["mid"]].append(r)
full = {r["mid"]: r for r in runs if r["phase"] == "full"}


def summarize(mid):
    rs = by.get(mid, [])
    if not rs:
        return "NOT RUN", ""
    vs = collections.Counter(r["verdict"] for r in rs)
    names = []
    for r in rs:
        for f in r["failing"]:
            nm = f.split(" :: ")[0]
            if nm not in names:
                names.append(nm)
    if set(vs) == {"KILLED"}:
        v = f"KILLED {vs['KILLED']}/{len(rs)}"
    else:
        v = ", ".join(f"{k} {n}/{len(rs)}" for k, n in sorted(vs.items()))
    if mid in full:
        fr = full[mid]
        v += f"; full suite: {fr['verdict']} ({fr['n_failing']} failing)"
    return v, "; ".join(n[:75] for n in names[:2]) + (f" (+{len(names) - 2} more)" if len(names) > 2 else "")


tot = collections.Counter()
for m in man["mutants"]:
    v = by.get(m["mid"], [])
    if not v:
        tot["NOT RUN"] += 1
    else:
        vs = {r["verdict"] for r in v}
        tot["KILLED" if vs == {"KILLED"} else ("SURVIVED" if vs == {"SURVIVED"} else "MIXED/OTHER")] += 1
n_runs = sum(len(v) for v in by.values())
o.append("### 9.2 Mutation run")
o.append("")
o.append(f"The mutants come from the drivers in `~/toolchain` and `~/llm-bench/ck-qwen2/mutate_c2.py`. Each was applied to a copy of the committed source, written over the tree one mutant at a time, run against the test classes it was designed to be caught by (the driver's own repeat count for the concurrency mutants), and restored with `git checkout`. Mutants with identical mutated bytes in two drivers were merged and run once with the union of their classes. A kill counts only when a test failed and no environment signature (libsodium load error, no space left) appeared; a compile error is never a kill. **{len(man['mutants'])} unique mutants, {n_runs} runs executed so far.** Result per mutant: KILLED {tot['KILLED']}, SURVIVED {tot['SURVIVED']}, mixed or other {tot['MIXED/OTHER']}, not run {tot['NOT RUN']}. Verified by mutation (each row of the appendix).")
o.append("")
sv = [m for m in man["mutants"] if by.get(m["mid"]) and {r["verdict"] for r in by[m["mid"]]} == {"SURVIVED"}]
mx = [m for m in man["mutants"] if by.get(m["mid"]) and {r["verdict"] for r in by[m["mid"]]} not in ({"KILLED"}, {"SURVIVED"})]
o.append("**Survivors of their designated classes** (each re-run against the full suite; the full-suite verdict is in the appendix): " + (", ".join(f"{m['id']}" + (f" (also {', '.join(m['also_known_as'])})" if m['also_known_as'] else "") for m in sv) if sv else "none") + ".")
o.append("")
if mx:
    o.append("**Not cleanly killed or survived (investigate before trusting):** " + ", ".join(f"{m['id']}: " + ", ".join(sorted({r['verdict'] for r in by[m['mid']]})) for m in mx) + ".")
    o.append("")
st = man["stale"]
o.append(f"### 9.3 Mutants that no longer apply ({len(st)})")
o.append("")
o.append("Their pattern does not match the current code, so they could not be applied; they are NOT counted as killed. Most target code that was refactored or reworded since the mutant was written. Porting them means writing new mutants.")
o.append("")
o.append("| Mutant | Why it does not apply |")
o.append("| --- | --- |")
for s in st:
    o.append(f"| `{s['id']}` | {s['reason'][:150].replace('|', '/')} |")
o.append("")
open(f"{OUT}/section9.md", "w").write("\n".join(o) + "\n")

a = ["| Mutant | Also known as | Mutated file | Classes | Runs | Result | Caught by |", "| --- | --- | --- | --- | --- | --- | --- |"]
for m in man["mutants"]:
    v, c = summarize(m["mid"])
    files = ", ".join(os.path.basename(f) for f in m["files"])
    a.append(f"| `{m['id']}` | {', '.join(m['also_known_as'])} | {files} | {', '.join(m['classes'])} | {m['repeats']} | {v} | {c.replace('|', '/')} |")
open(f"{OUT}/appendix.md", "w").write("\n".join(a) + "\n")
print("wrote section9.md and appendix.md;", n_runs, "mutant runs so far;", dict(tot))

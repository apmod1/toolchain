#!/usr/bin/env python3
"""Builds manifest.json for the final mutation run. READ-ONLY with respect to the repository.

Every mutant of every legacy driver in ~/toolchain (and ~/llm-bench/ck-qwen2/mutate_c2.py) is applied to a COPY of the
HEAD source (git archive), never to the working tree. A mutant becomes a full mutated file (or several) stored under
files/<id>/..., plus the test classes it was designed to be caught by. A mutant whose pattern no longer matches the
current code is recorded as STALE with the reason; it is never reported as killed.
Mutants whose mutated bytes are identical (same files, same content) are merged: one run, union of classes, max repeats.
"""
import ast, glob, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile

HOME = os.path.expanduser("~")
TC = f"{HOME}/toolchain"
OUT = f"{TC}/final_run"
REPO = f"{HOME}/CipherKey1"
MAIN = "app/src/main/java/com/example"
os.makedirs(f"{OUT}/files", exist_ok=True)

# ---- base tree: HEAD copy
HEAD = tempfile.mkdtemp(prefix="headtree_", dir=OUT)
subprocess.run(f"cd {REPO} && git archive HEAD app/src/main | tar -x -C {HEAD}", shell=True, check=True)
head_rev = subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"]).decode().strip()


def head_text(rel):
    return open(f"{HEAD}/{rel}", encoding="utf-8").read()


def to_rel(path):
    """Absolute real-tree path (or already relative) -> repo-relative path."""
    if path.startswith(REPO + "/"):
        return path[len(REPO) + 1:]
    return path


entries = []   # dict(id, driver, key, files{rel:text}, classes[list simple names|'ALL'], repeats, note)
stale = []     # dict(id, driver, key, reason)


def simple(c):
    return c.split(".")[-1]


def add(driver, key, files, classes, repeats=1, note=""):
    entries.append(dict(id=f"{driver}:{key}", driver=driver, key=key, files=files, classes=[simple(c) for c in classes],
                        repeats=repeats, note=note))


def add_stale(driver, key, reason):
    stale.append(dict(id=f"{driver}:{key}", driver=driver, key=key, reason=reason))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def hist_repeats(results_dir, key):
    best = 1
    if os.path.isdir(results_dir):
        for n in os.listdir(results_dir):
            mm = re.fullmatch(re.escape(key) + r"-(\d+)", n)
            if mm:
                best = max(best, int(mm.group(1)))
    return best


# ---- family 1: dict drivers (path, old, new) edits, shared f2-style MUTANTS / CLASSES
DICT_DRIVERS = ["f2", "f3", "pt", "p21", "p21h", "p22", "p23", "p23c", "p25", "p26", "p27", "p28", "p29"]
RESULT_DIR = {"f2": "f2_results", "f3": "f3_results", "pt": "pt_results", "p21": "p21_results", "p21h": "p21h_results",
              "p22": "p22_results", "p23": "p23_results", "p23c": "p23c_results", "p25": "p25_results",
              "p26": "p26_results", "p27": "p27_results", "p28": "p28_results", "p29": "p29_results"}
for d in DICT_DRIVERS:
    try:
        mod = load(f"{TC}/{d}_mutate.py", f"drv_{d}")
    except Exception as e:  # noqa
        add_stale(d, "*", f"driver does not import: {e!r}")
        continue
    ns = getattr(mod, "m", mod)
    muts, classes = ns.MUTANTS, ns.CLASSES
    for job, edits in muts.items():
        if job == "fixed":
            continue
        texts, reason = {}, None
        for (path, old, new) in edits:
            rel = to_rel(path)
            if rel not in texts:
                texts[rel] = head_text(rel)
            c = texts[rel].count(old)
            if c != 1:
                reason = f"pattern matches {c} times in HEAD {os.path.basename(rel)}"
                break
            texts[rel] = texts[rel].replace(old, new)
        if reason:
            add_stale(d, job, reason)
        else:
            add(d, job, texts, classes, hist_repeats(f"{TC}/{RESULT_DIR[d]}", job))

# ---- family 2: f1 (own MUTANTS: list of (old,new) on one file)
f1 = load(f"{TC}/f1_mutate.py", "drv_f1")
f1rel = to_rel(f1.FILE)
for job, edits in f1.MUTANTS.items():
    if job == "fixed":
        continue
    txt, reason = head_text(f1rel), None
    for old, new in edits:
        c = txt.count(old)
        if c != 1:
            reason = f"pattern matches {c} times in HEAD {os.path.basename(f1rel)}"
            break
        txt = txt.replace(old, new)
    if reason:
        add_stale("f1", job, reason)
    else:
        add("f1", job, {f1rel: txt}, [f1.CLS], hist_repeats(f"{TC}/f1_results", job))

# ---- family 3: CLI drivers r3 / r4 / r5 / r6 (python script mutates the file it is given)
CLI = []  # (driver, script, key, relfile, classes, repeats)
r3 = [("M1", "crypto/SecureVaultRepository.kt", "ClearVaultAtomicityTest"), ("M2", "ui/screens/PlaygroundScreen.kt", "PlaygroundClipboardTest"),
      ("M3", "ime/EphemeralPeekController.kt", "ProductionSourceHygieneTest"), ("M4", "crypto/SecureVaultRepository.kt", "InFlightInvalidationTest"),
      ("M5", "ime/EphemeralPeekController.kt", "InFlightInvalidationTest"), ("M6", "ime/CipherKeyImeService.kt", "CipherKeyImeServiceTest"),
      ("M7", "ime/EphemeralPeekController.kt", "InFlightInvalidationTest"), ("M8", "ime/EphemeralPeekController.kt", "InFlightInvalidationTest"),
      ("M9", "crypto/SecureVaultRepository.kt", "InFlightInvalidationTest")]
for k, f, c in r3:
    CLI.append(("r3", "r3_mutate.py", k, f, [c], 1))
r4 = [("M1", "crypto/SecureVaultRepository.kt", ["ClearVaultAtomicityTest"]), ("M2", "ui/screens/PlaygroundScreen.kt", ["PlaygroundClipboardTest"]),
      ("M3", "ime/EphemeralPeekController.kt", ["ProductionSourceHygieneTest"]), ("M4", "crypto/SecureVaultRepository.kt", ["InFlightInvalidationTest"]),
      ("M5", "ime/EphemeralPeekController.kt", ["InFlightInvalidationTest"]), ("M6", "ime/CipherKeyImeService.kt", ["CipherKeyImeServiceTest"]),
      ("M7", "ime/EphemeralPeekController.kt", ["InFlightInvalidationTest"]), ("M8", "ime/EphemeralPeekController.kt", ["InFlightInvalidationTest"]),
      ("M9", "crypto/SecureVaultRepository.kt", ["InFlightInvalidationTest"]), ("M10", "ime/EphemeralPeekController.kt", ["InFlightInvalidationTest"]),
      ("N1", "ime/EphemeralPeekController.kt", ["SecurityAuditRegressionTest"]), ("N2", "crypto/SecureVaultRepository.kt", ["SecurityAuditRegressionTest"]),
      ("N3", "ime/ImeKeyboardUi.kt", ["CipherKeyImeServiceTest"]),
      ("N4", "crypto/SecureVaultRepository.kt", ["SecurityAuditRegressionTest", "InFlightInvalidationTest", "CipherKeyImeServiceTest"])]
for k, f, cs in r4:
    CLI.append(("r4", "r4_mutate.py", k, f, cs, 1))
AUD = "SecurityAuditRegressionTest"
r5 = [("F1a", "crypto/StrongBoxKeyStoreManager.kt", [AUD, "ClearVaultAtomicityTest", "HardwareVaultSealerContractTest"]),
      ("F1b", "crypto/StrongBoxKeyStoreManager.kt", [AUD, "ClearVaultAtomicityTest", "HardwareVaultSealerContractTest"]),
      ("F5a", "ime/EphemeralPeekController.kt", [AUD, "CipherKeyImeServiceTest"]), ("F5b", "ime/EphemeralPeekController.kt", [AUD, "CipherKeyImeServiceTest"]),
      ("F6a", "ime/EphemeralPeekController.kt", [AUD, "CipherKeyImeServiceTest"]), ("F6b", "ime/EphemeralPeekController.kt", [AUD, "CipherKeyImeServiceTest"]),
      ("F6c", "ime/EphemeralPeekController.kt", [AUD, "CipherKeyImeServiceTest"]),
      ("F7a", "crypto/SecureVaultRepository.kt", [AUD, "UltraSecureDecryptionTest"]),
      ("F9a", "crypto/StrongBoxKeyStoreManager.kt", [AUD, "HardwareVaultSealerContractTest"]),
      ("F9b", "crypto/StrongBoxKeyStoreManager.kt", [AUD, "HardwareVaultSealerContractTest"]),
      ("N2", "crypto/SecureVaultRepository.kt", ["ALL"])]
for k, f, cs in r5:
    CLI.append(("r5", "r5_mutate.py", k, f, cs, 1))
R6C = ["StalePromptKeyCommitTest", "ClearAuthorizationRaceTest", "TemporaryLeaseScrubTest"]
r6 = [("F6a", "ime/EphemeralPeekController.kt", 2), ("F6d", "ime/EphemeralPeekController.kt", 4), ("F6e", "ime/EphemeralPeekController.kt", 4),
      ("F8a", "crypto/SecureVaultRepository.kt", 4), ("F8b", "crypto/SecureVaultRepository.kt", 3), ("F10a", "crypto/SecureVaultRepository.kt", 4),
      ("F10b", "crypto/SecureVaultRepository.kt", 4), ("F10c", "crypto/SecureVaultRepository.kt", 4), ("F10d", "crypto/SecureVaultRepository.kt", 2),
      ("F10e", "crypto/SecureVaultRepository.kt", 2)]
for k, f, n in r6:
    CLI.append(("r6", "r6_mutate.py", k, f, R6C, n))

for drv, script, key, relf, classes, reps in CLI:
    rel = f"{MAIN}/{relf}"
    work = tempfile.mkdtemp(prefix="cli_", dir=OUT)
    p = f"{work}/{os.path.basename(relf)}"
    shutil.copy(f"{HEAD}/{rel}", p)
    r = subprocess.run(["python3", "-I", f"{TC}/{script}", p, key], capture_output=True, text=True)
    if r.returncode != 0:
        add_stale(drv, key, ("driver failed: " + (r.stderr.strip().splitlines() or ["?"])[-1])[:200])
    else:
        new = open(p, encoding="utf-8").read()
        if new == head_text(rel):
            add_stale(drv, key, "driver ran but changed nothing")
        else:
            add(drv, key, {rel: new}, classes, reps)
    shutil.rmtree(work)

# ---- family 4: scripts that build a dict M of full mutated sources (h2, h4, refactor, c2)
EXEC = [("h2", f"{TC}/h2_mutate.py"), ("h4", f"{TC}/h4_mutate.py"), ("refactor", f"{TC}/refactor_mutate.py"),
        ("c2", f"{HOME}/llm-bench/ck-qwen2/mutate_c2.py")]
SVR_REL = f"{MAIN}/crypto/SecureVaultRepository.kt"
for drv, path in EXEC:
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    pre, dict_node = [], None
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "M" and isinstance(node.value, ast.Dict):
            dict_node = node
            break
        pre.append(node)
    ns = {}
    # the scripts read the real (clean) tree at exec time; this runs before any mutation
    exec(compile(ast.Module(body=pre, type_ignores=[]), path, "exec"), ns)
    orig = ns["orig"]
    for k_node, v_node in zip(dict_node.value.keys, dict_node.value.values):
        name = k_node.value
        if name.startswith("BASE"):
            continue
        try:
            val = eval(compile(ast.Expression(v_node), path, "eval"), ns)
        except AssertionError as e:
            add_stale(drv, name, f"pattern no longer matches exactly once: {str(e)[:120]!r}")
            continue
        if val == orig:
            add_stale(drv, name, "mutation changed nothing")
        else:
            add(drv, name, {SVR_REL: val}, ["TemporaryLeaseScrubTest"], 1)

# ---- family 5: clear_mutate.sh (A, B, D) and b5_mutate.sh (mut1, mut2), as INDEPENDENT mutants
def one_edit(rel, old, new, count=1):
    t = head_text(rel)
    return t.replace(old, new) if t.count(old) == count else None


svr_t = head_text(SVR_REL)
clear_edits = {
    "A": [('        dataStore.edit { mutablePrefs ->\n            mutablePrefs.clear()\n            mutablePrefs[KEY_COMPLETED_IME_ENCRYPT] = false',
           '        if (false) dataStore.edit { mutablePrefs ->\n            mutablePrefs.clear()\n            mutablePrefs[KEY_COMPLETED_IME_ENCRYPT] = false'),
          ('        vaultSealer.deleteKey()\n\n        highestSequenceByVault.clear()',
           '        dataStore.edit { it.clear() }\n        vaultSealer.deleteKey()\n\n        highestSequenceByVault.clear()')],
    "B": [('        val installId = prefs[KEY_FOREIGN_INSTALL_ID] ?: anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null)\n\n        dataStore.edit',
           '        val installId = prefs[KEY_FOREIGN_INSTALL_ID] ?: anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null)\n        highestSequenceByVault.clear()\n\n        dataStore.edit')],
    "D": [('authorizeAndInvalidateForClearInGate(requireUnlockedSession = sessionRequired)',
           'authorizeAndInvalidateForClearInGate(requireUnlockedSession = false)')],
}
for key, edits in clear_edits.items():
    t, reason = svr_t, None
    for old, new in edits:
        c = t.count(old)
        if c != 1:
            reason = f"pattern matches {c} times in HEAD SecureVaultRepository.kt"
            break
        t = t.replace(old, new)
    if reason:
        add_stale("clear", key, reason)
    else:
        add("clear", key, {SVR_REL: t}, ["ClearVaultAtomicityTest"], 1)

b5_src = open(f"{TC}/b5_mutate.sh", encoding="utf-8").read()
heredocs = re.findall(r"python3 -I - <<EOF\n(.*?)\nEOF", b5_src, re.S)
for key, code in zip(["mut1", "mut2"], heredocs):
    work = tempfile.mkdtemp(prefix="b5_", dir=OUT)
    for f in ("EphemeralPeekController.kt", "ImeKeyboardUi.kt"):
        shutil.copy(f"{HEAD}/{MAIN}/ime/{f}", f"{work}/{f}")
    r = subprocess.run(["python3", "-I", "-"], input=code.replace("$I", work), capture_output=True, text=True)
    if r.returncode != 0:
        add_stale("b5", key, "driver failed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
    else:
        files = {}
        for f in ("EphemeralPeekController.kt", "ImeKeyboardUi.kt"):
            nt = open(f"{work}/{f}", encoding="utf-8").read()
            if nt != head_text(f"{MAIN}/ime/{f}"):
                files[f"{MAIN}/ime/{f}"] = nt
        if files:
            add("b5", key, files, ["PromptCloseSequenceTest"], 1)
        else:
            add_stale("b5", key, "driver ran but changed nothing")
    shutil.rmtree(work)

# ---- dedupe by mutated bytes
by_hash, merged = {}, []
for e in entries:
    h = hashlib.sha256(json.dumps(sorted((k, hashlib.sha256(v.encode()).hexdigest()) for k, v in e["files"].items())).encode()).hexdigest()
    if h in by_hash:
        t = by_hash[h]
        t["also_known_as"].append(e["id"])
        t["classes"] = sorted(set(t["classes"]) | set(e["classes"]))
        if "ALL" in t["classes"]:
            t["classes"] = ["ALL"]
        t["repeats"] = max(t["repeats"], e["repeats"])
    else:
        e["also_known_as"] = []
        e["hash"] = h[:12]
        by_hash[h] = e
        merged.append(e)

manifest = []
for i, e in enumerate(merged, 1):
    mid = f"m{i:03d}"
    d = f"{OUT}/files/{mid}"
    os.makedirs(d, exist_ok=True)
    fl = {}
    for rel, txt in e["files"].items():
        fn = rel.replace("/", "__")
        open(f"{d}/{fn}", "w", encoding="utf-8").write(txt)
        fl[rel] = f"files/{mid}/{fn}"
    manifest.append(dict(mid=mid, id=e["id"], also_known_as=e["also_known_as"], files=fl, classes=e["classes"],
                         repeats=e["repeats"], hash=e["hash"]))

json.dump(dict(head=head_rev, mutants=manifest, stale=stale), open(f"{OUT}/manifest.json", "w"), indent=1)
shutil.rmtree(HEAD)
print("HEAD", head_rev[:7], "| applicable", len(entries), "| unique", len(manifest), "| stale", len(stale))
print("run-count estimate (sum of repeats):", sum(m["repeats"] for m in manifest))
for s in stale:
    print("STALE", s["id"], "-", s["reason"])

#!/usr/bin/env python3
"""Gate for the spec agent's output file (spec/SPEC_FOR_AGENTS.md), which is the one channel from the code side to the test side. stdlib only.

Leakcheck (names on the forbidden list) is a separate gate. This module checks what leakcheck cannot: that the file has the fixed structure
below, that every rule is grounded (cites the specification document or the signature sheet, or says it is only OBSERVED in the code), that
it uses only vocabulary the test side may know, and that it does not copy the production source.

  # SPEC FOR AGENTS
  ## <fully qualified heading of the signature sheet, or General>
  - [R01] <one statement, plain English> (cite: SPEC <id>; SIG <class>[.<member>])
  - [R02] <statement> (cite: OBSERVED)

SPEC <id>: a section or invariant id of the specification document ("S1", "B1", "A13", "4.1"). The document's PATH comes from spec_policy.json
(never from code); if it was renamed the single glob match is used; none or several refuse. OBSERVED: a rule that only the code supports; it
is passed on to the test agent and flagged for the owner. Fails closed: callers treat GateError as a refusal."""
import fnmatch, json, os, re, subprocess, sys

SEP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SEP + "/runner")
import redact

TITLE = "# SPEC FOR AGENTS"
RULE_RE = re.compile(r"^- \[R(\d{2,3})\] (.+) \(cite: ([^()]+)\)$")
FINDING = re.compile(r"[A-Z]{1,2}\d{1,3}[a-z]?")
WORD = re.compile(r"[a-z0-9_]+")


class GateError(Exception):
    pass


def load_policy(path=None):
    try:
        pol = json.load(open(path or SEP + "/spec_policy.json", encoding="utf-8"))
        for k in ("spec_rel", "ngram", "max_file_bytes", "max_rules", "max_statement_chars"):
            pol[k]
        docs = pol["documents"]
        if "SPEC" not in docs or not all(isinstance(d.get("path"), str) and isinstance(d.get("glob"), str) for d in docs.values()):
            raise ValueError("documents")
        return pol
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise GateError("spec_policy.json unreadable: %s" % type(e).__name__)


def resolve_document(files, entry, kind="SPEC"):
    """One cited document at a revision: the configured path, else the single glob match. Anything else refuses."""
    if entry["path"] in files:
        return entry["path"]
    hits = sorted(f for f in files if fnmatch.fnmatch(f, entry["glob"]))
    if len(hits) == 1:
        return hits[0]
    raise GateError("%s document not found: %s is missing and %d file(s) match %s; update sep/spec_policy.json (and roles.json)"
                    % (kind, entry["path"], len(hits), entry["glob"]))


def resolve_documents(files, policy):
    return {kind: resolve_document(files, entry, kind) for kind, entry in policy["documents"].items()}


def resolve_spec_document(files, policy):
    return resolve_document(files, policy["documents"]["SPEC"], "SPEC")


def section_ids(doc):
    """Ids a rule may cite: heading numbers (4.1), the first finding id of a heading (B1, A13), and ids that start a table row or list item (S1, T29)."""
    ids = set()
    for line in doc.splitlines():
        h = re.match(r"#{1,6}\s+(.*)", line)
        if h:
            head = h.group(1)
            ids.add(re.sub(r"[^a-z0-9]+", "-", re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", head).lower()).strip("-"))   # a heading can also be cited by its slug
            n = re.match(r"(\d+(?:\.\d+)*)\.?(?:\s|$)", head)
            if n: ids.add(n.group(1))
            f = re.search(r"\b([A-Z]{1,2}\d{1,3}[a-z]?)\b", head)
            if f: ids.add(f.group(1))
            continue
        m = re.match(r"^[|>\-*\s]*\**([A-Z]{1,2}\d{1,3}[a-z]?)\b\s*(?:—|\||:)", line)
        if m: ids.add(m.group(1))
    return ids


def sheet_blocks(sheet):
    blocks, key = {}, None
    for line in sheet.splitlines():
        if line.startswith("## "):
            key = line[3:].strip(); blocks[key] = []
        elif key is not None:
            blocks[key].append(line)
    return {k: "\n".join(v) for k, v in blocks.items()}


def grams(text, n):
    w = WORD.findall(text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


class Context:
    def __init__(self, sheet_text, doc_text, doc_path, prod_texts, allow, deny, platform, policy, docs=None, **_derived):
        self.sheet_text, self.doc_text, self.doc_path, self.prod_texts = sheet_text, doc_text, doc_path, prod_texts
        self.docs = docs or {"SPEC": (doc_path, doc_text)}                      # kind -> (path, text): everything a rule may cite
        self.allow, self.deny, self.platform, self.policy = set(allow), set(deny), set(platform), policy
        self.blocks, self.ids = sheet_blocks(sheet_text), {k: section_ids(t) for k, (_, t) in self.docs.items()}
        n = policy["ngram"]
        self.prod_grams = set().union(*[grams(t, n) for t in prod_texts]) - grams(sheet_text, n) if prod_texts else set()   # the sheet is public: exempt

    def sig_ok(self, ref):
        parts = ref.split(".")
        for i in range(len(parts), 0, -1):
            cls, member = ".".join(parts[:i]), ".".join(parts[i:])
            keys = [k for k in self.blocks if k == cls or k.endswith("." + cls)]
            exact = [k for k in keys if k == cls]
            keys = exact or keys
            if len(keys) == 1:
                if member and not re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(member), self.blocks[keys[0]]):
                    return "SIG %s: %s is not in the signature sheet entry for %s" % (ref, member, keys[0])
                return None
            if len(keys) > 1:
                return "SIG %s is ambiguous (%d sheet entries)" % (ref, len(keys))
        return "SIG %s is not in the signature sheet" % ref


class Result:
    def __init__(self):
        self.problems, self.rules, self.observed, self.code_only, self.statements = [], [], [], [], {}


def validate(text, ctx):
    pol, R = ctx.policy, Result()
    P = R.problems
    if len(text.encode("utf-8", "replace")) > pol["max_file_bytes"]:
        P.append("size: the file is over %d bytes" % pol["max_file_bytes"])
    lines = text.split("\n")
    first = next((i for i, l in enumerate(lines) if l.strip()), None)
    if first is None or lines[first].strip() != TITLE:
        P.append("title: the first line must be exactly '%s'" % TITLE)
    section, seen = None, set()
    for n, l in enumerate(lines, 1):
        if any(ord(c) < 32 and c not in "\t\r" for c in l):
            P.append("line %d has a control character" % n); continue
        if not l.strip() or (first is not None and n - 1 == first and l.strip() == TITLE):
            continue
        if l.startswith("## "):
            section = l[3:].strip()
            if section != "General" and section not in ctx.blocks:
                P.append("line %d: unknown section subject (use General or a '## ' heading of the signature sheet)" % n)
            continue
        m = RULE_RE.match(l)
        if not m:
            P.append("line %d is not a rule, a section heading or the title (free prose, tables, code and plain bullets are not allowed)" % n); continue
        if section is None:
            P.append("line %d: a rule before any section" % n); continue
        rid, stmt, cite = "R" + m.group(1), m.group(2), m.group(3)
        if rid in seen:
            P.append("line %d: duplicate rule id %s" % (n, rid))
        seen.add(rid); R.rules.append(rid); R.statements[rid] = stmt
        if len(stmt) > pol["max_statement_chars"]:
            P.append("%s: statement too long (%d characters, cap %d)" % (rid, len(stmt), pol["max_statement_chars"]))
        items = [c.strip() for c in cite.split(";")]
        kinds = []
        for c in items:
            if c == "OBSERVED":
                kinds.append("OBSERVED")
            elif re.fullmatch(r"(%s) \S+" % "|".join(re.escape(k) for k in ctx.docs), c):
                kind, ref = c.split(" ", 1); kinds.append(kind)
                if ref not in ctx.ids[kind] and ref.lower() not in ctx.ids[kind]: P.append("%s: %s %s is not a section or invariant id of %s" % (rid, kind, ref, ctx.docs[kind][0]))
            elif re.fullmatch(r"SIG \S+", c):
                kinds.append("SIG"); why = ctx.sig_ok(c[4:])
                if why: P.append("%s: %s" % (rid, why))
            else:
                P.append("%s: unknown citation '%s' (use <%s> <id>, SIG <class[.member]> or OBSERVED)" % (rid, c[:40], "|".join(ctx.docs)))
        if kinds and all(k in ctx.docs and k != "SPEC" for k in kinds):
            R.code_only.append(rid)   # grounded only in README / REVIEW / HISTORY: these describe the code or its history, not intent
        if "OBSERVED" in kinds:
            R.observed.append(rid)
            if len(kinds) > 1: P.append("%s: OBSERVED cannot be combined with another citation" % rid)
        denied, unknown = 0, []
        for t in redact.IDENT.findall(stmt):
            if t in ctx.deny: denied += 1
            elif redact.identifier_shaped(t) and t not in ctx.allow and t not in ctx.platform and t not in pol.get("extra_vocabulary", []) and not FINDING.fullmatch(t) and t not in unknown: unknown.append(t)
        if denied: P.append("%s: uses %d denied name(s) (not shown here)" % (rid, denied))
        if unknown: P.append("%s: name(s) outside the vocabulary the test side may know: %s" % (rid, ", ".join(unknown[:8])))
        if grams(stmt, pol["ngram"]) & ctx.prod_grams:
            P.append("%s: repeats %d or more consecutive tokens of the production source" % (rid, pol["ngram"]))
    if not R.rules:
        P.append("no rules")
    if len(R.rules) > pol["max_rules"]:
        P.append("more than %d rules" % pol["max_rules"])
    return R


def build_context(rev, git_dir, work, policy=None, lists=None):
    """Everything validate() needs, for one revision. Raises GateError (or redact.GuardError) when anything cannot be established.
    lists: the (allow, allow_fqn, deny) that redact.build_lists already returned for this work dir (it also wrote work/SIGNATURES.md)."""
    policy = policy or load_policy()
    def git(*a):
        p = subprocess.run(["git", "--git-dir", git_dir] + list(a), capture_output=True)
        if p.returncode != 0: raise GateError("git %s failed" % a[0])
        return p.stdout
    try:
        allow, _fqn, deny = lists if lists is not None else redact.build_lists(rev, git_dir, work)
        sheet = open(os.path.join(work, "SIGNATURES.md"), encoding="utf-8").read()
    except (redact.GuardError, OSError) as e:
        raise GateError("redaction lists unavailable: %s" % type(e).__name__)
    files = git("ls-tree", "-r", "--name-only", rev).decode("utf-8", "replace").split("\n")
    paths = resolve_documents(files, policy)
    docs = {k: (pth, git("show", "%s:%s" % (rev, pth)).decode("utf-8", "replace")) for k, pth in paths.items()}
    doc_path, doc = docs["SPEC"]
    prod, platform = [], set()
    for f in files:
        if f.startswith("app/src/main/") and f.endswith((".kt", ".java")):
            t = git("show", "%s:%s" % (rev, f)).decode("utf-8", "replace"); prod.append(t)
            platform |= {m.group(2) for m in re.finditer(r"^import\s+((?:java|javax|kotlin|kotlinx|android|androidx)[\w.]*)\.(\w+)\s*$", t, re.M)}
    return Context(sheet, doc, doc_path, prod, allow, deny, platform, policy, docs=docs)

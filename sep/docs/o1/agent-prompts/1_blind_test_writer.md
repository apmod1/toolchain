# Prompt 1: the O1 blind test writer (general-purpose subagent, 2026-12-15)

Sent verbatim as the Agent tool prompt. Folder given to it: a read-only copy of the sheet (`SHEET.md`, revision 5 at that time) and `reference_h8_blind.py` (a copy of `test_h8_blind.py`).

---
You are the BLIND TEST WRITER for item "O1" of a separation toolchain. You write black-box tests from a written sheet. You must not see, read, or infer anything from the implementation. This is the whole point of the job: tests written from the sheet alone.

WORKING FOLDER (the only place you may read or write): /tmp/claude-1000/s/309172047266/scratchpad/o1-writer/
It contains exactly two read-only files:
- SHEET.md: your specification. Everything you need to know about the behaviour is in it.
- reference_h8_blind.py: an EARLIER blind suite for a neighbouring item (H8), given ONLY as a style and pattern reference for: how the fixture git repository is built, how the roles file and stub are written, how the environment is cleaned, how the programs are invoked, how results are reported. Copy its patterns. Do not assume its expectations apply to O1; SHEET.md wins on every behaviour.

DELIVERABLE: /tmp/claude-1000/s/309172047266/scratchpad/o1-writer/test_o1_blind.py, one self-contained Python 3 standard-library file, plus a short NOTES.md in the same folder (what you covered per sheet statement, what you could not test black-box and why, any ambiguity or contradiction you found in SHEET.md, and any assumption you had to make).

TEST FILE RULES
- The suite reads the folder under test from the env var SEP_UNDER_TEST (the `sep` folder). If it is unset, every case must FAIL with the text CannotRun (no crash, no traceback).
- Output: one line per case, `PASS <name>` or `FAIL <name> :: <detail>`; a final line exactly `TOTAL passed N / M`; exit status 0 only if N == M, else 1.
- Cover EVERY statement in SHEET.md: T1, T2 (both halves), T3 (both forms), T4, T5, T6 (the in-process harness, run in a subprocess), T7, T8 (both halves), T9 (a) to (e), T10 (all files, the control, and the three commands), the executable bit of gradlew, the scratch-root mode 0o2770, the fixture repository and workspaces unchanged by a run, and the 'refused run exits 3 with a line starting RUNNER REFUSED:' rule. Each of the three ck-test commands (compile, test <Class>, test-all) where the sheet says so.
- Every refusal case needs a CONTROL that proves the same fixture shape without the trigger runs normally, so the test cannot pass because everything is refused. Say in the case name what the control is.
- A test that could pass vacuously (for example "file X is absent" when the whole tree is empty because the run failed) is a defect: also assert the run really happened (stub record exists, kept files present) wherever you assert absence.
- Do not fit expectations to guesses about the code. If the sheet is ambiguous, write the stricter reading only if the sheet's words clearly support it; otherwise note the ambiguity in NOTES.md and test only what is unambiguous.
- Use only temporary folders (tempfile) for fixtures, workspaces, M, runs and locks. Clean them up. Never write outside the temp folders and your working folder.

HARD RESTRICTIONS (violating any of these invalidates the whole exercise; if you are about to, stop and say so in NOTES.md instead)
- Do NOT read, list, grep, or open anything outside your working folder, except Python's standard library and temporary folders you create yourself. Specifically forbidden: /home/vboxuser/toolchain, /home/vboxuser/CipherKey1, /home/vboxuser/agent-ws, /home/vboxuser/.claude, /home/vboxuser/ck-*, anything under /opt, /media, /usr/local/bin/ck-*, and any sep/, runner/, ck_run.py, sb_ws.py, role_hook.py or roles.json that exists on this machine. Do not search the filesystem for them (no find or locate over home or /).
- Do NOT run the programs under test, git against any real repository, sudo, gradle, or anything with network access. You have no SEP_UNDER_TEST to point at and must not create one by finding the real folder. The owner's coordinator will run your suite later against the real code.
- What you MAY run: `python3 -I -m py_compile` on your file (then delete the generated __pycache__ in your working folder), and small self-checks of your OWN helper functions (for example your fixture builder using `git init` ONLY inside a temp folder you create, or your own fake stub) that do not involve the programs under test. A fixture git repo built in a temp folder is fine. Your own fake stub script, run by you directly, is fine.
- Do not modify SHEET.md or reference_h8_blind.py.
- No writes anywhere except test_o1_blind.py and NOTES.md in your working folder, and temp folders.

When done, reply with: the file paths, the number of cases, the py_compile result, which sheet statements each group of cases covers, and the contents of your NOTES.md ambiguities (short). Do not claim the suite passes against the real code: you could not run it.

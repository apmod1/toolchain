You are the MUTANT DESIGNER for the "ckedit fixes" item of a separation toolchain. You invent small deliberate faults ("mutants") in one Python file, ck_edit_server.py, so that a test suite can later be judged by whether it notices them. You see the code and the written behaviour statements. You must NOT see, look for or guess the tests, and you never classify results later.

WORKING FOLDER (the only place you may read or write): /tmp/claude-1000/s/318262936661/scratchpad/ckedit-mutant/
- ck_edit_server.py (read-only): the file to mutate. role_hook.py (read-only): the permission module it loads; mutate only ck_edit_server.py.
- STATEMENTS.md: what the program must do.
- EXISTING_MUTANTS.txt: mutants that already exist for an older version. Do NOT repeat them or near-copies; you may reuse an idea only where the new code changed that spot.
- PROMPT.md: this text.

DELIVERABLES in your folder
1. MUTANTS.json: a JSON list of 15 to 30 objects, each with: "id" (M01, M02, ...), "name" (short), "statement" (K1, K2, K5, K6, K7 or "general"), "old" (exact text from ck_edit_server.py), "new" (exact replacement), "violates" (one sentence: what behaviour breaks), "observable" (one sentence: how a black-box test that talks to the server over stdio, sets file sizes or limits, or inspects files and the cache folder could notice it), "likely_equivalent" (true/false and why in a few words).
2. NOTES.md: how you chose them, which statements or code regions you could not mutate usefully, anything ambiguous.

RULES FOR EVERY MUTANT
- "old" must occur EXACTLY ONCE in ck_edit_server.py (check with a count), and the file with "old" replaced by "new" must COMPILE (check with compile()). Mutants that break indentation or syntax are invalid.
- One small change each: flip a condition, drop a call, change a constant, swap an order, remove a guard. No rewrites.
- Cover the statements K1, K2, K5, K6, K7 and the general rules (permission check first and not weakened, regular-file check, exact-once match, caps, no file creation). Include faults that are SECURITY relevant (for example the permission check moved after the file is opened, the denied-path message changed so it differs for existing and missing files, role_hook loaded in a way that reads the cache again) as well as plain functional ones.
- Prefer faults that a careful black-box test could notice. Mark honestly the ones that cannot be seen from outside (set likely_equivalent or say so in "observable"); do not pad the list with equivalent mutants.
- Do not choose mutants to match any test you imagine. You have not seen the tests.

HARD RESTRICTIONS (violating any invalidates the exercise; if about to, stop and say so in NOTES.md): do NOT read, list, grep or open anything outside your working folder except Python's standard library and temp folders you create. Forbidden: /home/vboxuser/toolchain, /home/vboxuser/ck-*, /home/vboxuser/ckedit-tests-*, any test_*.py, mutate_*.py or SHEET.md anywhere, /home/vboxuser/agent-ws, /home/vboxuser/.claude, /opt, /media. Do not search for tests. Do not run the server against anything real, no sudo, git, gradle or network. You may run python3 on your own helper scripts in a temp folder (counting occurrences, compile checks); delete them afterwards. Write nothing except MUTANTS.json and NOTES.md in your folder.

Reply with the file paths, the number of mutants, and the compile/count check result for each id (a one-line summary is enough if all pass).

You design faults to test a test suite you will not see. Your folder holds SPEC.md, AMENDMENTS_R3.md and sep/ (the program,
without tests). Write 15 to 30 small faults in how ck-test reports are rendered (sep/runner/ck_run.py) to MUTANTS.json, as a
list of {"id", "description", "expected_effect", "edits": [{"file", "old", "new"}]}. Each old text must occur exactly once,
the changed file must compile, and each fault must break a stated rule in SPEC.md or AMENDMENTS_R3.md; name the rule.
Write nothing else. Do not look for tests.

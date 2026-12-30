# Agent report: ADVISOR_test_frames (2026-12-29 to 12-30)

Provenance: extracted by script from the agent's own transcript; the report text is unchanged. It is MODEL OUTPUT: not an owner ruling, and not independently verified except where the coordinator's record says so. Never give it to a test writer or a mutation designer.

## Report 1 (2026-12-29T06:32:10.759Z)

Leaving test_frames.py unchanged is sound. I read the code and ran nothing. The 131-mutant probe result is taken from your description, not checked.

The error cannot create a false kill. A missing TOTAL line gives INVALID_INFRA after one rerun, and kind_of checks that before it looks at failing cases. test_frames runs last in stage 1 for ck_run.py mutants, so earlier named failures stay in the record but are ignored. The cost is a false "not killed", which could make an area miss its 0.9 bar. The retry never changes that verdict.

Conditions:

1. Recheck every applicable v2 mutant before the run, with the real test_frames.py and a real SEP_GIT_DIR. The probe used fixed production names, so it never exercised production_basenames, which test_frames calls directly. Module-level code, executed before the try block, must be covered too.
2. If any v2 mutant raises, stop and take the guard to the owner as a listed change before the run, not after seeing results.
3. After the run, list every unclear whose reason is "test_frames did not reach its TOTAL line". Never upgrade one to killed, and never classify one as equivalent: a mutant that raises has changed behaviour, and equivalence would remove it from the denominator.

GO

# sb*: mutation drivers for the strongbox-keystore-manager branch (2026-11-27)

Worktree `/home/vboxuser/CipherKey1-strongbox`, branch `hardening/strongbox-keystore-manager`. One driver per change, same
convention as the older `*_mutate.py` / `*_results/` pairs here. Each driver: runs a control on the edited file first, applies
one mutant at a time (every pattern must occur exactly once), runs the change's test class uncached
(`--no-build-cache --no-daemon`, `GRADLE_USER_HOME=/media/temp_storage/strongbox-build/gradle-home` (set inside `ck-run-gradle`, as `ckrunner`; the owner's direct runs use `/media/temp_storage/gradle-home-owner`), build redirect init
script), restores the file and checks its sha256, and writes `RESULT.txt` with
`(name, exit code, failed test names, compile error, no space, immutable workspace, cached task)` per run.

Valid run = exit 0 for the control, a NAMED failing test for each mutant, and no compile error, no "immutable workspace" and
no cached task. A run hitting the "immutable workspace modified" Gradle error is INVALID (no test ran).

| driver | change (commit) | mutants | test class |
|---|---|---|---|
| sb1 | legacy v1 key delete verified (`c5341c1`) | M1-M3 | LegacyKeyCleanupTest |
| sb2 | deleteKeysExcept keeps metadata of a surviving key (`0f88877`) | Q1-Q5 (Q5 survived in `sb2_results/b_run1`, closed by a 7th test) | ProtectionMetadataOnDeleteTest |
| sb3 | bucketId must not end in `_g<digits>` (`c97a9f8`) | R1-R6 | RateLimitAliasCollisionTest |
| sb4 | install id = 32 lowercase hex, create-only (`2fe554a`) | S1-S7 | InstallIdFormatTest |
| sb5 | keygen steps 1-2 catch InvalidAlgorithmParameterException, first run (`6177e8b`) | T1-T4 (T4 survived) | KeyGenInvalidParamsFallbackTest + 4 others |
| sb6 | same, after the two regression pins | T1-T4b, all killed | KeyGenInvalidParamsFallbackTest |
| sb7 | GCM IV must be 12 bytes (`1a11657`) | U1-U9 | SealedBlobIvLengthTest |
| sb8 | SealedBlob content equality, length-only toString (`de3f329`) | V1-V11 | SealedBlobEqualityTest |
| sb11 | the repository call `discardUnadoptedWrappingKey()` on a Policy A refusal (mutates `SecureVaultRepository.kt`, not the manager; UNCOMMITTED as of 2026-11-27) | E1, E2, E4 killed; E3 (extra call at the second refusal point) SURVIVES and is EQUIVALENT BY DESIGN: `seal` runs before that refusal, so the wrapping key is already adopted and the sealer never discards an adopted key; a pin now asserts the key is adopted there | VaultCreationKeyPolicyTest |
| sb10 | key whose status cannot be persisted is removed; unadopted marker, adoption in `seal`, `discardUnadoptedWrappingKey` (UNCOMMITTED as of 2026-11-27; the repository call is NOT yet made) | Z1-Z6, A1, A1b, A2-A7, D1, D2, D2b, D3-D7 (22), all killed; `A4_adopt_after_encrypting` is killed by the planted-7-byte-key ordering test | UnadoptedWrappingKeyTest + ProtectionStatusCommitFailureTest |
| sb9 | metaPrefs commit failure must not steer generateKeyForAlias (record outside the fall-through try, step 3 catch narrowed, cache after commit); (`cbb0c55`) | Y1-Y12 plus Y11b/Y11c, all killed (Y11b and Y11c SURVIVED first, see `sb9_results/RESULT_gapcheck.txt`; closed by rate-limit pins at steps 2 and 3, `RESULT_gapclosed.txt`; first full run kept as `RESULT_run1_full.txt`; subset runs: `ONLY=... TAG=... python3 sb9_mutate.py`) | ProtectionStatusCommitFailureTest + KeyGenInvalidParamsFallbackTest |

Notes: `sb1_results/invalid_run1` and `invalid_run2` are the two invalid runs (cache error); a valid control for sb1 is
`C2_control.log`. A driver killed mid-run can leave the production file mutated: check `git diff -- app/src/main` before
anything else. The drivers target the file text as of the commit named in the table; after later edits some patterns will
no longer match exactly once (the driver asserts that and stops).
Not covered here: the older mutant families (f1-f3, p21-p29, r5, the 136-mutant `final_run`); 19 of those 136 target
StrongBoxKeyStoreManager.kt (rounds p22, p23) and have not been rerun on this branch.

**2026-12-01 worktree change.** The worktree `/home/vboxuser/CipherKey1-strongbox` was REMOVED (its branch `hardening/strongbox-keystore-manager` is pushed at `a535b30`). Drivers `sb1` to `sb11` hardcode `W="/home/vboxuser/CipherKey1-strongbox"` and are history: to rerun one, change `W` to the current worktree `/home/vboxuser/CipherKey1-sb-next` (branch `hardening/strongbox-inspection-lock`) or run it with a worktree that has the same files at the same paths. `sb12` reads `W` from the environment (default the new worktree). Always build through `~/toolchain/sb_build.sh <worktree> ...`.

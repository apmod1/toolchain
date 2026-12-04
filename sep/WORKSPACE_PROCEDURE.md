# Role workspaces (built 2026-12-04). CipherKey only. Tool: ~/toolchain/sep/sb_ws.py, test: test_sb_ws.py (48/48, 5 of 6 mutations caught; the 6th, the archive link check, is covered by a second check after the build)

Build (coordinator, before an agent job):  python3 -I ~/toolchain/sep/sb_ws.py build <ck-test|ck-code|ck-spec> [--rev origin/main] [--force] [--inject SRC=REL]
  - `git archive` of the role's pathspecs (roles.json "archive_paths"): test = app/src/test + build files; code = app/src/main + build files;
    spec = app/src/main + the tracked spec + build files. No .git, no symlinks (build fails on any link), no docs, README, HANDOFF.
  - manifest (revision + sha256 of every file) in ~/toolchain/sep/manifests/, OUTSIDE every workspace and outside every write root.
  - --inject puts a generated file into the workspace (for example SIGNATURES.md or the spec file for the test role); it is recorded as injected.
  - dest must be under ~/agent-ws/ and empty (--force empties it); never the main checkout or -tests.
Status:   sb_ws.py status <role>      what changed since the build, sorted ACCEPT / REJECT / DELETED, nothing written
Collect:  sb_ws.py collect <role> [--check-against WORKTREE]
  - baseline is rebuilt from git (not from the workspace); accepts only added or modified UTF-8 text files up to 1 MiB inside the role's write roots and
    outside its deny and deny_write lists; rejects everything else (symlink, binary, outside the roots, denied path); a deletion is listed, never in the patch.
  - writes patch.diff (accepted files only), report.txt, accepted.json to ~/toolchain/sep/collected/<role>-<UTC>/ ; never applies; exit 1 if anything was rejected.
  - the coordinator reviews the patch, applies it in a real worktree (never the main checkout or -tests), runs the build, commits with explicit paths.
Built now (from origin/main 747ed8f, which does NOT yet contain the P13 PR): ck-test 68 files, ck-code 53, ck-spec 54, all leak-checked (no forbidden path present, 0 symlinks), status = no changes.
Rebuild after any change of main:  sb_ws.py build <role> --force   (this wipes the workspace: collect first).
Not built: the real runner (compile and run behind the output filter), the leak-check script, the signature sheet generator, the mutant role.
Role ck-mutant (added 2026-12-04, not built yet): archive = app/src/main + build files, plus an injected TEST_NAMES.txt; write root = mutants/MUTANTS.json only. See RUNNER_PROCEDURE.md and mutantrole/README.md.

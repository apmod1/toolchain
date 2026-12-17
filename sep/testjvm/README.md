# O3 test-JVM launcher (production source)

The root-owned Landlock launcher that the unit-test worker JVM runs under. Spec: `../docs/O3_SPEC.md`; decisions: `../docs/H11_DECISIONS.md`.

| Path | What it is |
|---|---|
| `src/ck_testjvm.c` | the launcher |
| `include/ck_grants.h` | the production grant table (approved by the owner 2026-12-17) |
| `Makefile` | `make` builds `build/ck-testjvm` |

The installed copies are in `/opt/ck-testjvm/src/` (both files in one folder, root-owned) and must equal these. A test table can replace the header at build time with `-DCK_GRANT_HEADER=...`.

Any change to the grant table or a reinstall of the launcher requires the live probe again (J18 in the spec). The install also needs the fake Java home `/opt/ck-testjvm/jhome`; those steps are not in this folder.

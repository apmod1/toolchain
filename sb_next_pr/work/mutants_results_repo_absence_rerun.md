# Repository key-absence mutants: results

Baseline (three classes): 30 tests, failed: [], invalid markers: []

Baseline (full suite): 478 tests, failed: [], invalid markers: []

- R03_configured_requires_key: group 1 killed by the new class (30 tests) isConfigured additionally requires the wrapping key to be present (level != UNKNOWN)
  - VaultStatusFlowKeyAbsenceTest > T5 - with a created vault whose key was deleted from the KeyStore, collecting the status flow leaves the key absent and the status configured
- R04_level_unknown_when_unconfigured: group 1 killed by the new class (30 tests) the status reports level UNKNOWN whenever the vault is not configured, without asking the sealer
  - VaultStatusFlowKeyAbsenceTest > T4 - with a key and no vault, collecting the status flow leaves the key present, the status not configured and reports the key's level
- R10_public_level_prepares: group 1 killed by the new class (30 tests) the repository's public getHardwareBackingLevel() calls prepareWrappingKey()
  - VaultStatusFlowKeyAbsenceTest > T6a - the repository's getHardwareBackingLevel with no key returns UNKNOWN and leaves the key absent

?? app/src/test/java/com/example/VaultStatusFlowKeyAbsenceTest.kt


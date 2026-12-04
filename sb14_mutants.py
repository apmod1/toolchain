# Round 3 mutants for StrongBoxKeyStoreManager.kt. Each mutant: id, description, list of (old, new) edits (each old must match once).
# Anchors are plain source text, so they carry their own indentation.
M = []
def m(i, d, *edits): M.append((i, d, list(edits)))

# ---- inspection getters
m("G01_absent_reads_prefs", "no-key early return in readProtectionStatusLocked removed: stale metadata is reported for an absent key",
  ("        if (!keyExists) return false to null\n", ""))
m("G02_absent_level_unverifiable", "absent wrapping key reports UNVERIFIABLE instead of UNKNOWN",
  ("!keyExists -> HardwareBackingLevel.UNKNOWN", "!keyExists -> HardwareBackingLevel.UNVERIFIABLE"))
m("G03_getter_creates_key", "inspection looks the key up with getOrCreateKeyLocked (a getter generates a key)",
  ("(loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey).also { keyExists = it != null }",
   "getOrCreateKeyLocked().also { keyExists = it != null }"))
m("G04_getter_deletes_legacy", "inspection removes the legacy v1 key",
  ("            var keyExists = true\n", "            var keyExists = true\n            deleteAliasVerified(loadKeyStore(), LEGACY_KEY_ALIAS)\n"))
m("G05_getter_commits_fallback", "inspection of a key without stored status commits the fallback status to the preferences",
  ("        val warning = if (isDeviceSecure()) {\n",
   "        metaPrefs.edit().putBoolean(PREF_UNLOCKED_DEVICE_REQUIRED, false).commit()\n        val warning = if (isDeviceSecure()) {\n"))
m("G06_getter_no_wrapping_monitor", "inspectWrappingKey locks a private object instead of the wrapping monitor",
  ("private fun inspectWrappingKey(): WrappingInspection = synchronized(WrappingMonitor) {",
   "private fun inspectWrappingKey(): WrappingInspection = synchronized(Any()) {"))
m("G07_getter_rate_limit_monitor", "inspectWrappingKey locks the rate-limit monitor instead of the wrapping monitor",
  ("private fun inspectWrappingKey(): WrappingInspection = synchronized(WrappingMonitor) {",
   "private fun inspectWrappingKey(): WrappingInspection = synchronized(RateLimitMonitor) {"))
m("G08_fallback_frozen_per_manager", "the fallback warning is computed once per manager and reused (a per-instance cache)",
  ("    private val metaPrefs by lazy {\n",
   "    private var frozenFallback: String? = null\n\n    private val metaPrefs by lazy {\n"),
  ("        val warning = if (isDeviceSecure()) {\n            \"Key protection state unknown; re-seal recommended\"\n        } else {\n            \"No secure lock screen; unlocked-device key binding disabled\"\n        }\n        return false to warning",
   "        val warning = frozenFallback ?: (if (isDeviceSecure()) {\n            \"Key protection state unknown; re-seal recommended\"\n        } else {\n            \"No secure lock screen; unlocked-device key binding disabled\"\n        }).also { frozenFallback = it }\n        return false to warning"))
m("G09_fallback_inverted", "the fallback text is chosen with the lock screen test negated",
  ("val warning = if (isDeviceSecure()) {", "val warning = if (!isDeviceSecure()) {"))
m("G10_stored_binding_recomputed", "the stored unlocked-device boolean is replaced by the current lock screen state",
  ("return metaPrefs.getBoolean(PREF_UNLOCKED_DEVICE_REQUIRED, false) to", "return isDeviceSecure() to"))
m("G11_level_cached_per_manager", "the KeyInfo level is cached in a per-instance field after the first read",
  ("    private val metaPrefs by lazy {\n",
   "    private var cachedLevel: HardwareBackingLevel? = null\n\n    private val metaPrefs by lazy {\n"),
  ("else -> inspectKeyBackingLevel(key)\n            }\n            WrappingInspection(level, unlockedRequired, warning)",
   "else -> cachedLevel ?: inspectKeyBackingLevel(key).also { cachedLevel = it }\n            }\n            WrappingInspection(level, unlockedRequired, warning)"))
m("G12_unverifiable_note_dropped", "the warning for an UNVERIFIABLE level carries no level note",
  ('HardwareBackingLevel.UNVERIFIABLE -> "Key protection level could not be verified"', "HardwareBackingLevel.UNVERIFIABLE -> null"))
m("G13_unknown_gets_note", "an absent key (UNKNOWN) gets the could-not-be-verified note, so its warning is not null",
  ("HardwareBackingLevel.UNVERIFIABLE -> \"Key protection level could not be verified\"",
   "HardwareBackingLevel.UNVERIFIABLE, HardwareBackingLevel.UNKNOWN -> \"Key protection level could not be verified\""))
m("G14_note_replaces_stored_warning", "the level note replaces the stored warning instead of being appended to it",
  ('if (baseWarning.isNullOrEmpty()) levelNote else "$baseWarning · $levelNote"', "levelNote"))
m("G15_unreadable_key_reads_absent", "a key lookup that throws is treated as an absent key (UNKNOWN) instead of UNVERIFIABLE",
  ("            } catch (_: Throwable) {\n                null\n            }\n            val (unlockedRequired",
   "            } catch (_: Throwable) {\n                keyExists = false\n                null\n            }\n            val (unlockedRequired"))
m("G16_outer_failure_unknown", "when reading the status preferences throws, the inspection reports UNKNOWN instead of UNVERIFIABLE",
  ("WrappingInspection(HardwareBackingLevel.UNVERIFIABLE, false, null)", "WrappingInspection(HardwareBackingLevel.UNKNOWN, false, null)"))
m("G17_keyinfo_outside_lock", "lookup and status read are locked separately and KeyInfo is read with no monitor held",
  ("private fun inspectWrappingKey(): WrappingInspection = synchronized(WrappingMonitor) {", "private fun inspectWrappingKey(): WrappingInspection = run {"),
  ("(loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey).also { keyExists = it != null }",
   "synchronized(WrappingMonitor) { loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey }.also { keyExists = it != null }"),
  ("val (unlockedRequired, warning) = readProtectionStatusLocked(keyExists)",
   "val (unlockedRequired, warning) = synchronized(WrappingMonitor) { readProtectionStatusLocked(keyExists) }"))
m("G18_everything_outside_lock_but_lookup", "only the key lookup is locked; the status read and the KeyInfo read run unlocked",
  ("private fun inspectWrappingKey(): WrappingInspection = synchronized(WrappingMonitor) {", "private fun inspectWrappingKey(): WrappingInspection = run {"),
  ("(loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey).also { keyExists = it != null }",
   "synchronized(WrappingMonitor) { loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey }.also { keyExists = it != null }"))
m("G19_keyinfo_unknown_is_software", "a security level the code does not know is reported as SOFTWARE",
  ("                    else -> HardwareBackingLevel.UNVERIFIABLE\n", "                    else -> HardwareBackingLevel.SOFTWARE\n"))
m("G20_keyinfo_failure_is_software", "a failed KeyInfo inspection is reported as SOFTWARE",
  ("        } catch (_: Throwable) {\n            // The inspection itself failed: that says nothing about the key, so it is NOT reported as software-backed.\n            HardwareBackingLevel.UNVERIFIABLE\n",
   "        } catch (_: Throwable) {\n            // The inspection itself failed: that says nothing about the key, so it is NOT reported as software-backed.\n            HardwareBackingLevel.SOFTWARE\n"))

# ---- prepare / seal / adoption
m("P01_prepare_unknown_on_failure", "prepareWrappingKey returns UNKNOWN when anything fails",
  ("inspectKeyBackingLevel(getOrCreateKeyLocked())\n            }\n        } catch (_: Throwable) {\n            HardwareBackingLevel.UNVERIFIABLE",
   "inspectKeyBackingLevel(getOrCreateKeyLocked())\n            }\n        } catch (_: Throwable) {\n            HardwareBackingLevel.UNKNOWN"))
m("P02_prepare_rethrows", "prepareWrappingKey rethrows instead of returning UNVERIFIABLE",
  ("inspectKeyBackingLevel(getOrCreateKeyLocked())\n            }\n        } catch (_: Throwable) {\n            HardwareBackingLevel.UNVERIFIABLE",
   "inspectKeyBackingLevel(getOrCreateKeyLocked())\n            }\n        } catch (t: Throwable) {\n            throw t"))
m("P03_existing_key_regenerated", "getOrCreateKeyLocked deletes the existing wrapping key before the lookup, so every call regenerates it",
  ("        deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)\n", "        deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)\n        deleteAliasVerified(keyStore, KEY_ALIAS)\n"))
m("P04_legacy_delete_dropped", "the legacy v1 key is no longer removed when the wrapping key is created",
  ("        deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)\n", ""))
m("P05_legacy_delete_failure_swallowed", "a failing legacy delete is swallowed and the manager goes on to create the current key",
  ("        deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)\n",
   "        try {\n            deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)\n        } catch (_: Throwable) {\n        }\n"))
m("P06_pending_kept_for_new_key", "a newly generated wrapping key no longer resets the pending adoption flag",
  ("        pendingAdoption = false\n        return generateKeyForAlias(KEY_ALIAS, recordTelemetry = true)", "        return generateKeyForAlias(KEY_ALIAS, recordTelemetry = true)"))
m("P07_retry_flag_ignored", "adoption never retries after a failed adoption commit (retryFailedCommit is always false)",
  ("val retryFailedCommit = pendingAdoption && metaPrefs.contains(PREF_KEY_PROVISIONAL)", "val retryFailedCommit = false"))
m("P08_pending_not_set_on_failure", "a failed adoption commit does not set the pending flag",
  ("            pendingAdoption = true\n", ""))
m("P09_pending_not_cleared_on_success", "a successful adoption commit does not clear the pending flag",
  ("        pendingAdoption = false\n    }\n\n    /**\n     * The protection status of the wrapping key as stored",
   "    }\n\n    /**\n     * The protection status of the wrapping key as stored"))
m("P10_retry_without_marker_entry", "the retry no longer requires the marker entry to exist in the preferences",
  ("val retryFailedCommit = pendingAdoption && metaPrefs.contains(PREF_KEY_PROVISIONAL)", "val retryFailedCommit = pendingAdoption"))
m("P11_adopt_commit_result_ignored", "a failed adoption commit is not detected (the result is replaced by true)",
  ("val committed = metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, false).commit()",
   "val committed = metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, false).commit().let { true }"))
m("P12_adopt_writes_true", "adoption writes the marker as true again, so the key stays unadopted",
  ("putBoolean(PREF_KEY_PROVISIONAL, false).commit()", "putBoolean(PREF_KEY_PROVISIONAL, true).commit()"))
m("P13_adopt_after_lookup_gap", "seal adopts the key in a second critical section after the lookup section has ended",
  ("            adoptWrappingKeyLocked()\n            wrappingKey\n        }\n", "            wrappingKey\n        }\n        synchronized(WrappingMonitor) { adoptWrappingKeyLocked() }\n"))
m("P14_seal_never_adopts", "seal does not call adoptWrappingKeyLocked",
  ("            adoptWrappingKeyLocked()\n", ""))
m("P15_pending_per_instance", "the pending adoption flag is an instance field instead of process-wide",
  ("        private var pendingAdoption = false\n", ""),
  ("    private val metaPrefs by lazy {\n", "    private var pendingAdoption = false\n\n    private val metaPrefs by lazy {\n"))
m("P16_wrapping_monitor_per_instance", "the wrapping monitor is a per-manager object instead of one shared by every manager",
  ("        private object WrappingMonitor\n", ""),
  ("    private val metaPrefs by lazy {\n", "    private val WrappingMonitor = Any()\n\n    private val metaPrefs by lazy {\n"))
m("P17_unseal_takes_wrapping_monitor", "unseal looks the wrapping key up inside the wrapping monitor",
  ("        val keyStore = loadKeyStore()\n        val key = keyStore.getKey(KEY_ALIAS, null) as? SecretKey\n            ?: error(\"KeyStore wrapping key not found\")",
   "        val key = synchronized(WrappingMonitor) { loadKeyStore().getKey(KEY_ALIAS, null) as? SecretKey }\n            ?: error(\"KeyStore wrapping key not found\")"))
m("P18_prepare_rate_limit_takes_wrapping_monitor", "prepareRateLimitKey takes the wrapping monitor first (a rate-limit operation waits behind wrapping-key work)",
  ("        synchronized(RateLimitMonitor) { getOrCreateRateLimitKeyLocked(alias) }\n    }\n\n    override fun sealRateLimit",
   "        synchronized(WrappingMonitor) { synchronized(RateLimitMonitor) { getOrCreateRateLimitKeyLocked(alias) } }\n    }\n\n    override fun sealRateLimit"))

# ---- key generation chain and status commit
m("K01_step1_record_failure_falls_through", "a failure to record the status at step 1 is read as a rejected spec and the chain continues to step 2",
  ("                if (recordTelemetry) {\n                    recordProtectionStatusOrRemoveKey(alias, unlockedRequired = true, warning = null)\n                }\n                return key\n            }\n            // Fall through to TEE with unlockedDeviceRequired = true",
   "                val recorded = !recordTelemetry || try {\n                    recordProtectionStatusOrRemoveKey(alias, unlockedRequired = true, warning = null)\n                    true\n                } catch (_: IllegalStateException) {\n                    false\n                }\n                if (recorded) return key\n            }\n            // Fall through to TEE with unlockedDeviceRequired = true"))
m("K02_step4_record_without_removal", "step 4 records the status with recordProtectionStatus, so a failed commit leaves the key in place",
  ("recordProtectionStatusOrRemoveKey(alias, unlockedRequired = false, warning = warningMsg)\n            }\n        }\n    }",
   "recordProtectionStatus(false, warningMsg)\n            }\n        }\n    }"))
m("K03_step3_records_bound", "step 3 records the downgraded key as unlocked-device bound",
  ("recordProtectionStatusOrRemoveKey(alias, unlockedRequired = false, warning = warningMsg)\n                }\n                return key",
   "recordProtectionStatusOrRemoveKey(alias, unlockedRequired = true, warning = warningMsg)\n                }\n                return key"))
m("K04_step1_records_unbound", "step 1 records the StrongBox key as not bound",
  ("recordProtectionStatusOrRemoveKey(alias, unlockedRequired = true, warning = null)\n                }\n                return key\n            }\n            // Fall through to TEE with",
   "recordProtectionStatusOrRemoveKey(alias, unlockedRequired = false, warning = null)\n                }\n                return key\n            }\n            // Fall through to TEE with"))
m("K05_rate_limit_key_records_status", "rate-limit keys are generated with recordTelemetry = true",
  ("return generateKeyForAlias(alias, recordTelemetry = false)", "return generateKeyForAlias(alias, recordTelemetry = true)"))
m("K06_step4_guard_lost", "step 4 records the status for every non-empty alias, not only for the wrapping key",
  ("        return keyGenerator.generateKey().also {\n            if (recordTelemetry) {", "        return keyGenerator.generateKey().also {\n            if (alias.isNotEmpty()) {"))
m("K07_record_failure_keeps_key", "recordProtectionStatusOrRemoveKey no longer removes the key when the commit fails",
  ("                deleteAliasVerified(loadKeyStore(), alias)\n", "                Unit\n"))
m("K08_removal_failure_masks_commit_failure", "a failing removal replaces the commit failure instead of being attached to it",
  ("failure.addSuppressed(removal)", "throw removal"))
m("K09_record_commit_result_ignored", "a status commit that returns false is not treated as a failure",
  ("        if (!committed) {\n            throw IllegalStateException(\"Failed to persist KeyStore protection telemetry\")", "        if (false && !committed) {\n            throw IllegalStateException(\"Failed to persist KeyStore protection telemetry\")"))
m("K10_status_and_marker_two_commits", "the unadopted marker is written in a second commit after the status commit",
  ("            .putBoolean(PREF_KEY_PROVISIONAL, true)\n            .commit()\n        if (!committed) {",
   "            .commit()\n        metaPrefs.edit().putBoolean(PREF_KEY_PROVISIONAL, true).commit()\n        if (!committed) {"))
m("K11_marker_not_written", "the new key is recorded without the unadopted marker",
  ("            .putBoolean(PREF_KEY_PROVISIONAL, true)\n", ""))
m("K12_runtime_failure_swallowed", "generateKeyOrNull swallows any RuntimeException, not only ProviderException",
  ("} catch (_: ProviderException) {", "} catch (_: RuntimeException) {"))
m("K13_invalid_params_not_caught", "generateKeyOrNull no longer catches InvalidAlgorithmParameterException",
  ("        } catch (_: InvalidAlgorithmParameterException) {\n            null\n        }", "        }"))
m("K14_delete_verify_dropped", "deleteAliasVerified no longer checks that the alias is gone after deleteEntry",
  ("        if (keyStore.containsAlias(alias)) {\n            throw IllegalStateException(\"KeyStore alias '$alias' remained present after deleteEntry()\")\n        }\n", ""))

# ---- discard
m("D01_discard_ignores_marker_entry", "discard removes any key whose marker entry exists, adopted or not",
  ("if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)) return", "if (!metaPrefs.contains(PREF_KEY_PROVISIONAL)) return"))
m("D02_discard_consults_pending", "discard also proceeds when an adoption commit is pending",
  ("if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false)) return", "if (!metaPrefs.getBoolean(PREF_KEY_PROVISIONAL, false) && !pendingAdoption) return"))
m("D03_discard_delete_failure_swallowed", "discard swallows a failing key delete and goes on to clear the metadata",
  ("            deleteAliasVerified(loadKeyStore(), KEY_ALIAS)\n            pendingAdoption = false",
   "            try {\n                deleteAliasVerified(loadKeyStore(), KEY_ALIAS)\n            } catch (_: Throwable) {\n            }\n            pendingAdoption = false"))
m("D04_discard_pending_kept", "discard does not reset the pending adoption flag",
  ("            pendingAdoption = false\n            val cleared", "            val cleared"))
m("D05_discard_clear_failure_ignored", "discard does not report a failed clear of the metadata",
  ("if (!cleared || metaPrefs.all.isNotEmpty()) {", "if (false && (!cleared || metaPrefs.all.isNotEmpty())) {"))
m("D06_discard_no_monitor", "discard runs without the wrapping monitor",
  ("    override fun discardUnadoptedWrappingKey() {\n        synchronized(WrappingMonitor) {", "    override fun discardUnadoptedWrappingKey() {\n        synchronized(Any()) {"))

# ---- deleteKeysExcept
m("X01_lock_order_inverted", "deleteKeysExcept takes the rate-limit monitor first and the wrapping monitor second",
  ("        synchronized(WrappingMonitor) {\n            synchronized(RateLimitMonitor) {\n                val keyStore = loadKeyStore()",
   "        synchronized(RateLimitMonitor) {\n            synchronized(WrappingMonitor) {\n                val keyStore = loadKeyStore()"))
m("X02_delete_without_wrapping_monitor", "deleteKeysExcept does not take the wrapping monitor",
  ("        synchronized(WrappingMonitor) {\n            synchronized(RateLimitMonitor) {\n                val keyStore = loadKeyStore()",
   "        run {\n            synchronized(RateLimitMonitor) {\n                val keyStore = loadKeyStore()"))
m("X03_delete_without_rate_limit_monitor", "deleteKeysExcept does not take the rate-limit monitor",
  ("        synchronized(WrappingMonitor) {\n            synchronized(RateLimitMonitor) {\n                val keyStore = loadKeyStore()",
   "        synchronized(WrappingMonitor) {\n            run {\n                val keyStore = loadKeyStore()"))
m("X04_pending_kept_on_delete", "deleteKeysExcept does not reset the pending adoption flag when the wrapping key is gone",
  ("                    pendingAdoption = false\n                    val prefsCleared", "                    val prefsCleared"))
m("X05_metadata_cleared_though_key_survives", "deleteKeysExcept treats the wrapping key as gone without checking",
  ("!keyStore.containsAlias(KEY_ALIAS)\n", "true\n"))
m("X06_clear_by_apply", "deleteKeysExcept clears the metadata with apply, so a failed disk write is not seen",
  ("val prefsCleared = metaPrefs.edit().clear().commit()", "val prefsCleared = metaPrefs.edit().clear().apply().let { true }"))
m("X07_presence_check_failure_ignored", "a failure of the final presence check is not reported",
  ("                    failures.add(t)\n                    false\n", "                    false\n"))
m("X08_stop_at_first_failure", "deleteKeysExcept stops at the first failing delete instead of trying every alias",
  ("                    } catch (t: Throwable) {\n                        failures.add(t)\n                    }\n                }\n                // The protection metadata",
   "                    } catch (t: Throwable) {\n                        throw t\n                    }\n                }\n                // The protection metadata"))
m("X09_preserved_markers_deleted", "deleteKeysExcept deletes the install markers it was told to preserve and keeps the others",
  ("if (alias.removePrefix(FOREIGN_INSTALL_MARKER_PREFIX) !in preserveForeignInstallIds) {", "if (alias.removePrefix(FOREIGN_INSTALL_MARKER_PREFIX) in preserveForeignInstallIds) {"))

# ---- round 3, revision 1: rate-limit monitor operations
RL = "        synchronized(RateLimitMonitor) {\n"
m("R01_retire_keeps_boundary_gen", "retireOlderRateLimitKeys also removes the key at keepMinKeyGen (< becomes <=)",
  ("parsed.first == bucketId && parsed.second < keepMinKeyGen", "parsed.first == bucketId && parsed.second <= keepMinKeyGen"))
m("R02_retire_ignores_bucket", "retireOlderRateLimitKeys retires older generations of every bucket",
  ("if (parsed.first == bucketId && parsed.second < keepMinKeyGen) {", "if (parsed.second < keepMinKeyGen) {"))
m("R03_retire_failure_swallowed", "retireOlderRateLimitKeys does not report failed deletes",
  ("            if (failures.isNotEmpty()) {\n                throw IllegalStateException(\n                    \"Failed to retire", "            if (false && failures.isNotEmpty()) {\n                throw IllegalStateException(\n                    \"Failed to retire"))
m("R04_delete_bucket_failure_swallowed", "deleteRateLimitBucketKeys does not report failed deletes",
  ("            if (failures.isNotEmpty()) {\n                throw IllegalStateException(\n                    \"Failed to delete ${failures.size} rate-limit", "            if (false && failures.isNotEmpty()) {\n                throw IllegalStateException(\n                    \"Failed to delete ${failures.size} rate-limit"))
m("R05_delete_bucket_stops_at_first_failure", "deleteRateLimitBucketKeys stops at the first failing delete",
  ("if (parsed.first == bucketId) {\n                    toDelete.add(alias)\n                }\n            }\n            val failures = mutableListOf<Throwable>()\n            for (alias in toDelete) {\n                try {\n                    deleteAliasVerified(keyStore, alias)\n                } catch (t: Throwable) {\n                    failures.add(t)",
   "if (parsed.first == bucketId) {\n                    toDelete.add(alias)\n                }\n            }\n            val failures = mutableListOf<Throwable>()\n            for (alias in toDelete) {\n                try {\n                    deleteAliasVerified(keyStore, alias)\n                } catch (t: Throwable) {\n                    throw t"))
m("R06_delete_bucket_no_monitor", "deleteRateLimitBucketKeys runs without the rate-limit monitor",
  ("override fun deleteRateLimitBucketKeys(bucketId: String) {\n        synchronized(RateLimitMonitor) {", "override fun deleteRateLimitBucketKeys(bucketId: String) {\n        synchronized(Any()) {"))
m("R07_retire_no_monitor", "retireOlderRateLimitKeys runs without the rate-limit monitor",
  ("override fun retireOlderRateLimitKeys(bucketId: String, keepMinKeyGen: Long) {\n        synchronized(RateLimitMonitor) {", "override fun retireOlderRateLimitKeys(bucketId: String, keepMinKeyGen: Long) {\n        synchronized(Any()) {"))
m("R08_generations_no_monitor", "getRateLimitKeyGenerations runs without the rate-limit monitor",
  ("override fun getRateLimitKeyGenerations(bucketId: String): Set<Long> {\n        synchronized(RateLimitMonitor) {", "override fun getRateLimitKeyGenerations(bucketId: String): Set<Long> {\n        synchronized(Any()) {"))
m("R09_list_buckets_no_monitor", "listRateLimitBuckets runs without the rate-limit monitor",
  ("override fun listRateLimitBuckets(): Set<String> {\n        synchronized(RateLimitMonitor) {", "override fun listRateLimitBuckets(): Set<String> {\n        synchronized(Any()) {"))
m("R10_registered_ids_no_monitor", "getRegisteredForeignInstallIds runs without the rate-limit monitor",
  ("override fun getRegisteredForeignInstallIds(): Set<String> {\n        synchronized(RateLimitMonitor) {", "override fun getRegisteredForeignInstallIds(): Set<String> {\n        synchronized(Any()) {"))
m("R11_delete_marker_no_monitor", "deleteForeignInstallMarker runs without the rate-limit monitor",
  ("        if (installId.isEmpty()) return\n        synchronized(RateLimitMonitor) {\n            val keyStore = loadKeyStore()\n            val alias = \"$FOREIGN_INSTALL_MARKER_PREFIX$installId\"", "        if (installId.isEmpty()) return\n        synchronized(Any()) {\n            val keyStore = loadKeyStore()\n            val alias = \"$FOREIGN_INSTALL_MARKER_PREFIX$installId\""))
m("R12_ensure_marker_no_monitor", "ensureForeignInstallMarker creates the marker without the rate-limit monitor",
  ("        synchronized(RateLimitMonitor) { getOrCreateRateLimitKeyLocked(alias) }\n    }\n\n    override fun getRegisteredForeignInstallIds", "        getOrCreateRateLimitKeyLocked(alias)\n    }\n\n    override fun getRegisteredForeignInstallIds"))
m("R13_seal_rate_limit_lookup_no_monitor", "sealRateLimit looks up or creates its key without the rate-limit monitor",
  ("val key = synchronized(RateLimitMonitor) { getOrCreateRateLimitKeyLocked(alias) }", "val key = getOrCreateRateLimitKeyLocked(alias)"))
m("R14_prepare_rate_limit_no_monitor", "prepareRateLimitKey creates its key without the rate-limit monitor",
  ("        synchronized(RateLimitMonitor) { getOrCreateRateLimitKeyLocked(alias) }\n    }\n\n    override fun sealRateLimit", "        getOrCreateRateLimitKeyLocked(alias)\n    }\n\n    override fun sealRateLimit"))
m("R15_list_buckets_includes_empty", "listRateLimitBuckets also lists the empty (legacy shared key) bucket",
  ("if (parsed.first.isNotEmpty()) {", "if (true) {"))
m("R16_max_gen_is_min", "getMaxRateLimitKeyGen returns the smallest generation",
  ("return gens.maxOrNull()", "return gens.minOrNull()"))
m("R17_marker_validation_dropped", "ensureForeignInstallMarker no longer validates the install id shape",
  ("        require(FOREIGN_INSTALL_ID_REGEX.matches(installId)) { \"installId must be 32 lowercase hex characters\" }\n", ""))
m("R18_delete_marker_failure_swallowed", "deleteForeignInstallMarker swallows a failing delete",
  ("            deleteAliasVerified(keyStore, alias)\n        }\n    }\n\n    override fun discardUnadoptedWrappingKey", "            try {\n                deleteAliasVerified(keyStore, alias)\n            } catch (_: Throwable) {\n            }\n        }\n    }\n\n    override fun discardUnadoptedWrappingKey"))
m("R19_sweep_keeps_unparsable_aliases", "deleteKeysExcept keeps rate-limit-prefixed aliases that do not parse to a bucket",
  ("if (bucket == null || bucket !in preserveRateLimitBuckets) {", "if (bucket != null && bucket !in preserveRateLimitBuckets) {"))
m("R20_sweep_preserves_inverted", "deleteKeysExcept deletes the preserved rate-limit buckets and keeps the others",
  ("if (bucket == null || bucket !in preserveRateLimitBuckets) {", "if (bucket == null || bucket in preserveRateLimitBuckets) {"))
m("R21_sweep_keeps_shared_rate_limit_key", "deleteKeysExcept no longer deletes the shared legacy rate-limit key",
  ("                        alias == RATE_LIMIT_KEY_ALIAS -> rateLimitAliases.add(alias)\n", "                        alias == RATE_LIMIT_KEY_ALIAS -> Unit\n"))
m("R22_sweep_keeps_legacy_v1", "deleteKeysExcept no longer deletes the legacy v1 key",
  ("alias == KEY_ALIAS || alias == LEGACY_KEY_ALIAS -> primaryAliases.add(alias)", "alias == KEY_ALIAS -> primaryAliases.add(alias)"))

# ---- cipher work and unseal outside the locks
m("C01_seal_cipher_inside_wrapping_monitor", "seal runs the Cipher work inside the wrapping monitor",
  ("        val key = synchronized(WrappingMonitor) {\n            val wrappingKey = getOrCreateKeyLocked()\n            adoptWrappingKeyLocked()\n            wrappingKey\n        }\n        val cipher = Cipher.getInstance(TRANSFORMATION)\n        cipher.init(Cipher.ENCRYPT_MODE, key)\n        cipher.updateAAD(associatedData)\n        val encrypted = cipher.doFinal(plaintext)\n        return SealedBlob(\n            iv = cipher.iv,\n            ciphertext = encrypted\n        )\n    }\n",
   "        return synchronized(WrappingMonitor) {\n            val wrappingKey = getOrCreateKeyLocked()\n            adoptWrappingKeyLocked()\n            val cipher = Cipher.getInstance(TRANSFORMATION)\n            cipher.init(Cipher.ENCRYPT_MODE, wrappingKey)\n            cipher.updateAAD(associatedData)\n            val encrypted = cipher.doFinal(plaintext)\n            SealedBlob(iv = cipher.iv, ciphertext = encrypted)\n        }\n    }\n"))
m("C02_seal_rate_limit_cipher_inside_monitor", "sealRateLimit runs the Cipher work inside the rate-limit monitor",
  ("        val key = synchronized(RateLimitMonitor) { getOrCreateRateLimitKeyLocked(alias) }\n        val cipher = Cipher.getInstance(TRANSFORMATION)\n        cipher.init(Cipher.ENCRYPT_MODE, key)\n        cipher.updateAAD(associatedData)\n        val encrypted = cipher.doFinal(plaintext)\n        return SealedBlob(\n            iv = cipher.iv,\n            ciphertext = encrypted\n        )\n",
   "        return synchronized(RateLimitMonitor) {\n            val key = getOrCreateRateLimitKeyLocked(alias)\n            val cipher = Cipher.getInstance(TRANSFORMATION)\n            cipher.init(Cipher.ENCRYPT_MODE, key)\n            cipher.updateAAD(associatedData)\n            val encrypted = cipher.doFinal(plaintext)\n            SealedBlob(iv = cipher.iv, ciphertext = encrypted)\n        }\n"))
m("C03_unseal_rate_limit_lookup_inside_monitor", "unsealRateLimit looks its key up inside the rate-limit monitor",
  ("        val keyStore = loadKeyStore()\n        val key = keyStore.getKey(alias, null) as? SecretKey\n            ?: error(\"KeyStore rate-limit key not found for $alias\")",
   "        val key = synchronized(RateLimitMonitor) { loadKeyStore().getKey(alias, null) as? SecretKey }\n            ?: error(\"KeyStore rate-limit key not found for $alias\")"))
m("C04_unseal_cipher_inside_wrapping_monitor", "unseal runs its Cipher work inside the wrapping monitor",
  ("        cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(GCM_TAG_BITS, blob.iv))\n        cipher.updateAAD(associatedData)\n        return cipher.doFinal(blob.ciphertext)\n    }\n\n    override fun prepareRateLimitKey",
   "        return synchronized(WrappingMonitor) {\n            cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(GCM_TAG_BITS, blob.iv))\n            cipher.updateAAD(associatedData)\n            cipher.doFinal(blob.ciphertext)\n        }\n    }\n\n    override fun prepareRateLimitKey"))
m("C05_unseal_rate_limit_cipher_inside_monitor", "unsealRateLimit runs its Cipher work inside the rate-limit monitor",
  ("        cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(GCM_TAG_BITS, blob.iv))\n        cipher.updateAAD(associatedData)\n        return cipher.doFinal(blob.ciphertext)\n    }\n\n    override fun retireOlderRateLimitKeys",
   "        return synchronized(RateLimitMonitor) {\n            cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(GCM_TAG_BITS, blob.iv))\n            cipher.updateAAD(associatedData)\n            cipher.doFinal(blob.ciphertext)\n        }\n    }\n\n    override fun retireOlderRateLimitKeys"))

# ---- complete generation failure, and delete/commit failure paths
m("F01_step4_records_before_generating", "step 4 commits the status before it generates the key, so a total generation failure leaves metadata and the unadopted marker for a key that does not exist",
  ("        return keyGenerator.generateKey().also {\n            if (recordTelemetry) {\n                recordProtectionStatusOrRemoveKey(alias, unlockedRequired = false, warning = warningMsg)\n            }\n        }\n    }",
   "        if (recordTelemetry) {\n            recordProtectionStatus(false, warningMsg)\n        }\n        return keyGenerator.generateKey()\n    }"))
m("F02_generation_failure_sets_pending", "a total generation failure sets the pending adoption flag",
  ("        keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = false))\n        return keyGenerator.generateKey().also {",
   "        keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = false))\n        if (recordTelemetry) pendingAdoption = true\n        return keyGenerator.generateKey().also {"))
m("F03_legacy_delete_after_generation", "the legacy v1 key is deleted only after the wrapping key was generated (and not at all when generation fails)",
  ("        deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)\n\n        val existing", "\n        val existing"),
  ("        return generateKeyForAlias(KEY_ALIAS, recordTelemetry = true)\n    }", "        return generateKeyForAlias(KEY_ALIAS, recordTelemetry = true).also { deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS) }\n    }"))
m("V01_delete_failure_swallowed", "deleteAliasVerified swallows an exception from deleteEntry (the later presence check still applies)",
  ("            throw IllegalStateException(\"KeyStore failed to delete key alias '$alias'\", t)\n", "            Unit\n"))
m("V02_delete_presence_precheck_missing_alias_throws", "deleteAliasVerified treats a missing alias as a failure",
  ("        if (!keyStore.containsAlias(alias)) return\n", "        if (!keyStore.containsAlias(alias)) throw IllegalStateException(\"missing\")\n"))
m("V03_delete_all_failures_not_thrown", "deleteKeysExcept does not throw after the loop when deletions failed",
  ("                if (failures.isNotEmpty()) {\n                    throw IllegalStateException(\n                        \"KeyStore key destruction failed", "                if (false && failures.isNotEmpty()) {\n                    throw IllegalStateException(\n                        \"KeyStore key destruction failed"))
m("V04_clear_failure_not_recorded", "deleteKeysExcept does not record a failed clear of the metadata",
  ("failures.add(IllegalStateException(\"Failed to clear KeyStore protection metadata preferences\"))", "Unit"))
m("V05_delete_clear_not_verified_in_memory", "deleteKeysExcept trusts the commit result and does not check that the preferences are empty",
  ("if (!prefsCleared || metaPrefs.all.isNotEmpty()) {", "if (!prefsCleared) {"))
m("V06_discard_clear_by_apply", "discard clears the metadata with apply, so a failed disk write is not seen",
  ("val cleared = metaPrefs.edit().clear().commit()", "val cleared = metaPrefs.edit().clear().apply().let { true }"))
m("V07_discard_clear_not_verified_in_memory", "discard trusts the commit result and does not check that the preferences are empty",
  ("if (!cleared || metaPrefs.all.isNotEmpty()) {", "if (!cleared) {"))
m("V08_discard_clears_before_delete", "discard clears the metadata first and deletes the key afterwards (a failing delete leaves the key without its marker)",
  ("            deleteAliasVerified(loadKeyStore(), KEY_ALIAS)\n            pendingAdoption = false\n            val cleared = metaPrefs.edit().clear().commit()",
   "            val cleared = metaPrefs.edit().clear().commit()\n            deleteAliasVerified(loadKeyStore(), KEY_ALIAS)\n            pendingAdoption = false"))
m("V09_adopt_failure_does_not_throw", "a failed adoption commit sets the pending flag but seal goes on to produce a blob",
  ("            pendingAdoption = true\n            throw IllegalStateException(\"Failed to record that the wrapping key is in use\")", "            pendingAdoption = true"))
m("V10_record_by_apply", "the status commit uses apply, so its result is always true and a failed disk write is not seen",
  ("            .putBoolean(PREF_KEY_PROVISIONAL, true)\n            .commit()\n        if (!committed) {", "            .putBoolean(PREF_KEY_PROVISIONAL, true)\n            .apply().let { true }\n        if (!committed) {"))

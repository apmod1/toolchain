package com.example.crypto

import android.app.KeyguardManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyInfo
import android.security.keystore.KeyProperties
import java.nio.charset.StandardCharsets
import java.security.InvalidAlgorithmParameterException
import java.security.KeyStore
import java.security.ProviderException
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.GCMParameterSpec

/**
 * An AES-GCM IV and its ciphertext.
 *
 * This is deliberately NOT a data class: a generated `copy()` would share the two array references, and the generated
 * `toString()` would print the byte values. Equality and hashing are by CONTENT (`contentEquals` / `contentHashCode`), and
 * `toString()` shows only the lengths.
 *
 * Mutability contract: the arrays are NOT copied on construction, and callers own them and wipe them (the repository
 * zeroes the arrays it passed in once it has unsealed). So a blob must not outlive its bytes, and must not be used as a
 * long-lived hash key (its hash changes when the bytes are wiped). `equals` is not constant-time and must never be used to
 * compare authentication tags; GCM verifies those inside the Cipher.
 */
class SealedBlob(
    val iv: ByteArray,
    val ciphertext: ByteArray
) {
    override fun equals(other: Any?): Boolean {
        if (this === other) return true
        if (other !is SealedBlob) return false
        return iv.contentEquals(other.iv) && ciphertext.contentEquals(other.ciphertext)
    }

    override fun hashCode(): Int = 31 * iv.contentHashCode() + ciphertext.contentHashCode()

    override fun toString(): String = "SealedBlob(iv=${iv.size} bytes, ciphertext=${ciphertext.size} bytes)"
}

interface HardwareVaultSealer {
    fun getHardwareBackingLevel(): HardwareBackingLevel

    /**
     * The protection level of an EXISTING rate-limit key. UNVERIFIABLE if the key does not exist or cannot be inspected.
     * Used when a new vault is created, to apply the key-protection policy to the keys that vault will use.
     */
    fun getRateLimitKeyBackingLevel(bucketId: String, keyGen: Long): HardwareBackingLevel
    /**
     * Whether the key protecting the vault is bound to the device being unlocked. No default body: an implementation
     * must say what it does, so none can claim protection by omission.
     */
    fun isUnlockedDeviceRequired(): Boolean

    /** A user-facing warning about a weaker key protection, or null if there is none. No default body, for the same reason. */
    fun getKeyProtectionWarning(): String?
    fun seal(plaintext: ByteArray): SealedBlob = seal(plaintext, DEFAULT_AAD)
    fun unseal(blob: SealedBlob): ByteArray = unseal(blob, DEFAULT_AAD)
    fun seal(plaintext: ByteArray, associatedData: ByteArray): SealedBlob
    fun unseal(blob: SealedBlob, associatedData: ByteArray): ByteArray

    /**
     * Explicit (bucketId, keyGen) rate-limit key management and AEAD operations.
     * Avoids extracting key aliases from AAD suffixes so generation numbers (e.g. g5)
     * never collide across distinct buckets.
     */
    fun prepareRateLimitKey(bucketId: String, keyGen: Long)

    fun sealRateLimit(
        bucketId: String,
        keyGen: Long,
        plaintext: ByteArray,
        associatedData: ByteArray
    ): SealedBlob

    fun unsealRateLimit(
        bucketId: String,
        keyGen: Long,
        blob: SealedBlob,
        associatedData: ByteArray
    ): ByteArray

    fun retireOlderRateLimitKeys(bucketId: String, keepMinKeyGen: Long)
    fun deleteRateLimitBucketKeys(bucketId: String)
    fun getMaxRateLimitKeyGen(bucketId: String): Long?
    fun getRateLimitKeyGenerations(bucketId: String): Set<Long>
    fun listRateLimitBuckets(): Set<String>

    fun ensureForeignInstallMarker(installId: String)
    fun getRegisteredForeignInstallIds(): Set<String>
    fun deleteForeignInstallMarker(installId: String)

    /**
     * Deletes every sealer key (the vault wrapping keys, the shared legacy rate-limit key, every rate-limit bucket key
     * and every foreign install marker) EXCEPT the rate-limit buckets named in [preserveRateLimitBuckets] and the install
     * markers named in [preserveForeignInstallIds] (follow-up Finding 3). Passing two empty sets deletes everything;
     * there is no separate delete-all method. An authorized wipe uses it to keep the foreign-token throttle it has just
     * carried into a fresh bucket. It tries every alias, clears the protection metadata only when the wrapping key is gone
     * (a surviving key keeps the metadata that describes it), and throws after the loop if any deletion failed. No default body: every implementation must say what it does.
     */
    fun deleteKeysExcept(preserveRateLimitBuckets: Set<String>, preserveForeignInstallIds: Set<String>)

    companion object {
        val DEFAULT_AAD: ByteArray = "cipherkey_vault_seal_v2".toByteArray(StandardCharsets.UTF_8)
    }
}

class StrongBoxKeyStoreManager(
    private val context: Context
) : HardwareVaultSealer {

    companion object {
        const val KEYSTORE_PROVIDER = "AndroidKeyStore"
        private const val LEGACY_KEY_ALIAS = "cipherkey_strongbox_wrap_v1"
        const val KEY_ALIAS = "cipherkey_strongbox_wrap_v2"
        const val RATE_LIMIT_KEY_ALIAS = "cipherkey_ratelimit_wrap_v1"
        private const val RATE_LIMIT_BUCKET_PREFIX = "${RATE_LIMIT_KEY_ALIAS}_"
        const val FOREIGN_INSTALL_MARKER_PREFIX = "cipherkey_foreign_install_marker_v1_"

        /** The shape of every install id the repository creates (16 random bytes as lowercase hex); it filters ids it reads back the same way. */
        private val FOREIGN_INSTALL_ID_REGEX = Regex("^[0-9a-f]{32}$")
        private const val TRANSFORMATION = "AES/GCM/NoPadding"
        private const val GCM_TAG_BITS = 128

        /** The only GCM IV length the sealer produces and accepts (Android Keystore GCM takes 12 bytes; the length is not left to the provider). */
        private const val GCM_IV_BYTES = 12

        private const val META_PREFS = "cipherkey_keystore_meta"
        private const val PREF_UNLOCKED_DEVICE_REQUIRED = "unlocked_device_required_v2"
        private const val PREF_PROTECTION_WARNING = "key_protection_warning_v2"

        private val VERSIONED_SUFFIX_REGEX = Regex("^(.*)_g(\\d+)$")

        internal fun rateLimitKeyAlias(bucketId: String, keyGen: Long): String {
            require(keyGen >= 0L) { "keyGen must not be negative" }
            // A bucket id that itself ends in "_g<digits>" would build the alias of a shorter bucket at that
            // generation (("a_g5", 0) and ("a", 5) are both "...a_g5"), and parseRateLimitAlias would read it as
            // that shorter bucket. Refuse exactly what the parser would misread; every other id is unaffected.
            require(!VERSIONED_SUFFIX_REGEX.matches(bucketId)) { "bucketId must not end in _g<digits>" }
            return if (keyGen == 0L) {
                if (bucketId.isEmpty()) RATE_LIMIT_KEY_ALIAS else "${RATE_LIMIT_BUCKET_PREFIX}$bucketId"
            } else {
                require(bucketId.isNotEmpty()) { "bucketId must not be empty for versioned rate-limit key" }
                "${RATE_LIMIT_BUCKET_PREFIX}${bucketId}_g$keyGen"
            }
        }

        internal fun parseRateLimitAlias(alias: String): Pair<String, Long>? {
            if (alias == RATE_LIMIT_KEY_ALIAS) {
                return "" to 0L
            }
            if (!alias.startsWith(RATE_LIMIT_BUCKET_PREFIX)) {
                return null
            }
            val rest = alias.removePrefix(RATE_LIMIT_BUCKET_PREFIX)
            if (rest.isEmpty()) return null
            val match = VERSIONED_SUFFIX_REGEX.matchEntire(rest)
            return if (match != null) {
                val bucket = match.groupValues[1]
                val gen = match.groupValues[2].toLongOrNull() ?: return null
                if (bucket.isEmpty()) null else (bucket to gen)
            } else {
                rest to 0L
            }
        }
    }

    private val metaPrefs by lazy {
        context.applicationContext.getSharedPreferences(META_PREFS, Context.MODE_PRIVATE)
    }

    @Volatile
    private var cachedUnlockedDeviceRequired: Boolean? = null

    @Volatile
    private var cachedWarning: String? = null

    private fun loadKeyStore(): KeyStore =
        KeyStore.getInstance(KEYSTORE_PROVIDER).apply { load(null) }

    private fun getOrCreateKey(): SecretKey {
        val keyStore = loadKeyStore()
        // Remove any legacy v1 key that was generated without device-unlock constraints. A delete that fails or
        // leaves the alias behind throws, so no wrapping key is returned or created while the legacy key remains.
        deleteAliasVerified(keyStore, LEGACY_KEY_ALIAS)

        val existing = keyStore.getKey(KEY_ALIAS, null) as? SecretKey
        if (existing != null) {
            if (cachedUnlockedDeviceRequired == null) {
                if (metaPrefs.contains(PREF_UNLOCKED_DEVICE_REQUIRED)) {
                    cachedUnlockedDeviceRequired = metaPrefs.getBoolean(PREF_UNLOCKED_DEVICE_REQUIRED, false)
                    cachedWarning = metaPrefs.getString(PREF_PROTECTION_WARNING, null)
                } else {
                    val deviceSecure = isDeviceSecure()
                    cachedUnlockedDeviceRequired = false
                    cachedWarning = if (deviceSecure) {
                        "Key protection state unknown; re-seal recommended"
                    } else {
                        "No secure lock screen; unlocked-device key binding disabled"
                    }
                }
            }
            return existing
        }

        return generateKeyForAlias(KEY_ALIAS, recordTelemetry = true)
    }

    private fun getOrCreateRateLimitKey(alias: String): SecretKey {
        val keyStore = loadKeyStore()
        val existing = keyStore.getKey(alias, null) as? SecretKey
        if (existing != null) {
            return existing
        }
        return generateKeyForAlias(alias, recordTelemetry = false)
    }

    private fun generateKeyForAlias(alias: String, recordTelemetry: Boolean): SecretKey {
        val keyGenerator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, KEYSTORE_PROVIDER)
        val hasStrongBoxFeature = Build.VERSION.SDK_INT >= Build.VERSION_CODES.P &&
            context.packageManager.hasSystemFeature(PackageManager.FEATURE_STRONGBOX_KEYSTORE)

        // Steps 1-3 only GENERATE inside generateKeyOrNull. The protection status is recorded after it returns a key,
        // outside every try that can fall through, so a failure to persist the status can never be read as "this spec
        // was rejected" and make the chain generate a weaker key over the one just created.

        // 1. Prefer StrongBox + unlockedDeviceRequired = true
        if (hasStrongBoxFeature && Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            val key = generateKeyOrNull(keyGenerator, buildKeyGenSpec(alias, useStrongBox = true, requireUnlockedDevice = true))
            if (key != null) {
                if (recordTelemetry) {
                    recordProtectionStatus(unlockedRequired = true, warning = null)
                }
                return key
            }
            // Fall through to TEE with unlockedDeviceRequired = true
        }

        // 2. Prefer TEE + unlockedDeviceRequired = true before relaxing unlockedDeviceRequired
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            val key = generateKeyOrNull(keyGenerator, buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = true))
            if (key != null) {
                if (recordTelemetry) {
                    recordProtectionStatus(unlockedRequired = true, warning = null)
                }
                return key
            }
            // Device lacks a secure lock screen or the spec was rejected; fall through to the surfaced downgrade
        }

        // 3. Fallback to StrongBox without unlockedDeviceRequired, explicitly surfacing downgrade
        val warningMsg = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            "Downgraded: unlocked-device requirement disabled (no lock screen or unsupported)"
        } else {
            "API < 28: unlocked-device hardware key binding unavailable"
        }

        if (hasStrongBoxFeature && Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            val key = generateKeyOrNull(keyGenerator, buildKeyGenSpec(alias, useStrongBox = true, requireUnlockedDevice = false))
            if (key != null) {
                if (recordTelemetry) {
                    recordProtectionStatus(unlockedRequired = false, warning = warningMsg)
                }
                return key
            }
            // Fall through to TEE/Software without unlockedDeviceRequired
        }

        // 4. Final fallback: TEE/Software without unlockedDeviceRequired, explicitly surfaced
        keyGenerator.init(buildKeyGenSpec(alias, useStrongBox = false, requireUnlockedDevice = false))
        return keyGenerator.generateKey().also {
            if (recordTelemetry) {
                recordProtectionStatus(unlockedRequired = false, warning = warningMsg)
            }
        }
    }

    /**
     * Initialises [keyGenerator] with [spec] and generates the key, or returns null when the platform cannot do that for
     * this spec: [ProviderException] (which includes StrongBoxUnavailableException, and a missing secure lock screen or a
     * Keymaster rejection of the unlocked-device requirement) or [InvalidAlgorithmParameterException] (init() rejected the
     * spec itself; a checked exception Kotlin does not make us catch). Nothing else is caught, and nothing after
     * generation is done here, so a failure of the caller's own follow-up work cannot be mistaken for a rejected spec.
     */
    private fun generateKeyOrNull(keyGenerator: KeyGenerator, spec: KeyGenParameterSpec): SecretKey? =
        try {
            keyGenerator.init(spec)
            keyGenerator.generateKey()
        } catch (_: ProviderException) {
            null
        } catch (_: InvalidAlgorithmParameterException) {
            null
        }

    /**
     * Persists the protection status of a freshly generated key and only then updates the in-memory cache, so the cache
     * never holds a claim that was not persisted. A commit that returns false throws; the key stays in the KeyStore
     * without metadata, and the existing-key path then reports it as unbound with a warning ("state unknown", or "no
     * secure lock screen" on a device without one).
     */
    private fun recordProtectionStatus(unlockedRequired: Boolean, warning: String?) {
        val committed = metaPrefs.edit()
            .putBoolean(PREF_UNLOCKED_DEVICE_REQUIRED, unlockedRequired)
            .putString(PREF_PROTECTION_WARNING, warning)
            .commit()
        if (!committed) {
            throw IllegalStateException("Failed to persist KeyStore protection telemetry")
        }
        cachedUnlockedDeviceRequired = unlockedRequired
        cachedWarning = warning
    }

    private fun isDeviceSecure(): Boolean {
        val kg = context.getSystemService(Context.KEYGUARD_SERVICE) as? KeyguardManager
        return kg?.isDeviceSecure == true
    }

    private fun buildKeyGenSpec(
        alias: String,
        useStrongBox: Boolean,
        requireUnlockedDevice: Boolean
    ): KeyGenParameterSpec {
        val builder = KeyGenParameterSpec.Builder(
            alias,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setRandomizedEncryptionRequired(true)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            if (requireUnlockedDevice) {
                builder.setUnlockedDeviceRequired(true)
            }
            if (useStrongBox) {
                builder.setIsStrongBoxBacked(true)
            }
        }
        return builder.build()
    }

    private fun inspectKeyBackingLevel(secretKey: SecretKey): HardwareBackingLevel {
        return try {
            val factory = SecretKeyFactory.getInstance(secretKey.algorithm, KEYSTORE_PROVIDER)
            val keyInfo = factory.getKeySpec(secretKey, KeyInfo::class.java) as KeyInfo

            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                when (keyInfo.securityLevel) {
                    KeyProperties.SECURITY_LEVEL_STRONGBOX -> HardwareBackingLevel.STRONGBOX
                    KeyProperties.SECURITY_LEVEL_TRUSTED_ENVIRONMENT -> HardwareBackingLevel.TRUSTED_ENVIRONMENT
                    KeyProperties.SECURITY_LEVEL_SOFTWARE -> HardwareBackingLevel.SOFTWARE
                    // Everything else is NOT a verified level, and must not be called software either: the platform
                    // cannot tell (SECURITY_LEVEL_UNKNOWN), says only that the key is secure somewhere
                    // (SECURITY_LEVEL_UNKNOWN_SECURE: it could be a StrongBox, a TEE or something else, so it is not
                    // accepted as a trusted environment), or reports a value this code does not know.
                    else -> HardwareBackingLevel.UNVERIFIABLE
                }
            } else {
                @Suppress("DEPRECATION")
                if (keyInfo.isInsideSecureHardware) {
                    HardwareBackingLevel.TRUSTED_ENVIRONMENT
                } else {
                    HardwareBackingLevel.SOFTWARE
                }
            }
        } catch (_: Throwable) {
            // The inspection itself failed: that says nothing about the key, so it is NOT reported as software-backed.
            HardwareBackingLevel.UNVERIFIABLE
        }
    }

    private fun deleteAliasVerified(keyStore: KeyStore, alias: String) {
        if (!keyStore.containsAlias(alias)) return
        try {
            keyStore.deleteEntry(alias)
        } catch (t: Throwable) {
            throw IllegalStateException("KeyStore failed to delete key alias '$alias'", t)
        }
        if (keyStore.containsAlias(alias)) {
            throw IllegalStateException("KeyStore alias '$alias' remained present after deleteEntry()")
        }
    }

    override fun getRateLimitKeyBackingLevel(bucketId: String, keyGen: Long): HardwareBackingLevel {
        return try {
            val key = loadKeyStore().getKey(rateLimitKeyAlias(bucketId, keyGen), null) as? SecretKey
                ?: return HardwareBackingLevel.UNVERIFIABLE
            inspectKeyBackingLevel(key)
        } catch (_: Throwable) {
            HardwareBackingLevel.UNVERIFIABLE
        }
    }

    override fun getHardwareBackingLevel(): HardwareBackingLevel {
        return try {
            val secretKey = getOrCreateKey()
            inspectKeyBackingLevel(secretKey)
        } catch (_: Throwable) {
            HardwareBackingLevel.UNVERIFIABLE
        }
    }

    override fun isUnlockedDeviceRequired(): Boolean {
        if (cachedUnlockedDeviceRequired == null) {
            runCatching { getOrCreateKey() }
        }
        return cachedUnlockedDeviceRequired == true
    }

    override fun getKeyProtectionWarning(): String? {
        if (cachedUnlockedDeviceRequired == null) {
            runCatching { getOrCreateKey() }
        }
        val baseWarning = cachedWarning
        val level = getHardwareBackingLevel()
        val levelNote = when (level) {
            // Only what the KeyStore reported is known; the fallback chain can end in a software-backed key when the key
            // cannot be created in StrongBox or TEE, so this says nothing about what the device is capable of.
            HardwareBackingLevel.SOFTWARE -> "Android KeyStore reported a software-backed key, not StrongBox or TEE"
            HardwareBackingLevel.UNVERIFIABLE -> "Key protection level could not be verified"
            else -> null
        }
        return if (levelNote != null) {
            if (baseWarning.isNullOrEmpty()) levelNote else "$baseWarning · $levelNote"
        } else {
            baseWarning
        }
    }

    override fun seal(plaintext: ByteArray, associatedData: ByteArray): SealedBlob {
        val key = getOrCreateKey()
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.ENCRYPT_MODE, key)
        cipher.updateAAD(associatedData)
        val encrypted = cipher.doFinal(plaintext)
        return SealedBlob(
            iv = cipher.iv,
            ciphertext = encrypted
        )
    }

    /**
     * The IV of a stored blob comes from Base64 in DataStore or SharedPreferences, which a local attacker can edit. A wrong
     * length is refused here, before any KeyStore access, so its meaning is never left to the crypto provider. The message
     * says nothing about the IV bytes.
     */
    private fun requireGcmIvLength(blob: SealedBlob) {
        require(blob.iv.size == GCM_IV_BYTES) { "GCM IV must be $GCM_IV_BYTES bytes" }
    }

    override fun unseal(blob: SealedBlob, associatedData: ByteArray): ByteArray {
        requireGcmIvLength(blob)
        val keyStore = loadKeyStore()
        val key = keyStore.getKey(KEY_ALIAS, null) as? SecretKey
            ?: error("KeyStore wrapping key not found")
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(GCM_TAG_BITS, blob.iv))
        cipher.updateAAD(associatedData)
        return cipher.doFinal(blob.ciphertext)
    }

    override fun prepareRateLimitKey(bucketId: String, keyGen: Long) {
        val alias = rateLimitKeyAlias(bucketId, keyGen)
        // Report-only at use time: a key whose protection level cannot be inspected is still used, because an
        // inspection error must never refuse an authentication. The level is checked when a vault is CREATED.
        getOrCreateRateLimitKey(alias)
    }

    override fun sealRateLimit(
        bucketId: String,
        keyGen: Long,
        plaintext: ByteArray,
        associatedData: ByteArray
    ): SealedBlob {
        val alias = rateLimitKeyAlias(bucketId, keyGen)
        val key = getOrCreateRateLimitKey(alias)
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.ENCRYPT_MODE, key)
        cipher.updateAAD(associatedData)
        val encrypted = cipher.doFinal(plaintext)
        return SealedBlob(
            iv = cipher.iv,
            ciphertext = encrypted
        )
    }

    override fun unsealRateLimit(
        bucketId: String,
        keyGen: Long,
        blob: SealedBlob,
        associatedData: ByteArray
    ): ByteArray {
        requireGcmIvLength(blob)
        val alias = rateLimitKeyAlias(bucketId, keyGen)
        val keyStore = loadKeyStore()
        val key = keyStore.getKey(alias, null) as? SecretKey
            ?: error("KeyStore rate-limit key not found for $alias")
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(GCM_TAG_BITS, blob.iv))
        cipher.updateAAD(associatedData)
        return cipher.doFinal(blob.ciphertext)
    }

    override fun retireOlderRateLimitKeys(bucketId: String, keepMinKeyGen: Long) {
        val keyStore = loadKeyStore()
        val toDelete = mutableListOf<String>()
        val aliases = keyStore.aliases()
        while (aliases.hasMoreElements()) {
            val alias = aliases.nextElement()
            val parsed = parseRateLimitAlias(alias) ?: continue
            if (parsed.first == bucketId && parsed.second < keepMinKeyGen) {
                toDelete.add(alias)
            }
        }
        val failures = mutableListOf<Throwable>()
        for (alias in toDelete) {
            try {
                deleteAliasVerified(keyStore, alias)
            } catch (t: Throwable) {
                failures.add(t)
            }
        }
        if (failures.isNotEmpty()) {
            throw IllegalStateException(
                "Failed to retire ${failures.size} older rate-limit KeyStore key(s) for bucket '$bucketId'",
                failures.first()
            )
        }
    }

    override fun deleteRateLimitBucketKeys(bucketId: String) {
        val keyStore = loadKeyStore()
        val toDelete = mutableListOf<String>()
        val aliases = keyStore.aliases()
        while (aliases.hasMoreElements()) {
            val alias = aliases.nextElement()
            val parsed = parseRateLimitAlias(alias) ?: continue
            if (parsed.first == bucketId) {
                toDelete.add(alias)
            }
        }
        val failures = mutableListOf<Throwable>()
        for (alias in toDelete) {
            try {
                deleteAliasVerified(keyStore, alias)
            } catch (t: Throwable) {
                failures.add(t)
            }
        }
        if (failures.isNotEmpty()) {
            throw IllegalStateException(
                "Failed to delete ${failures.size} rate-limit KeyStore key(s) for bucket '$bucketId'",
                failures.first()
            )
        }
    }

    override fun getMaxRateLimitKeyGen(bucketId: String): Long? {
        val gens = getRateLimitKeyGenerations(bucketId)
        return gens.maxOrNull()
    }

    override fun getRateLimitKeyGenerations(bucketId: String): Set<Long> {
        val keyStore = loadKeyStore()
        val result = mutableSetOf<Long>()
        val aliases = keyStore.aliases()
        while (aliases.hasMoreElements()) {
            val alias = aliases.nextElement()
            val parsed = parseRateLimitAlias(alias) ?: continue
            if (parsed.first == bucketId) {
                result.add(parsed.second)
            }
        }
        return result
    }

    override fun listRateLimitBuckets(): Set<String> {
        val keyStore = loadKeyStore()
        val result = mutableSetOf<String>()
        val aliases = keyStore.aliases()
        while (aliases.hasMoreElements()) {
            val alias = aliases.nextElement()
            val parsed = parseRateLimitAlias(alias) ?: continue
            if (parsed.first.isNotEmpty()) {
                result.add(parsed.first)
            }
        }
        return result
    }

    override fun ensureForeignInstallMarker(installId: String) {
        if (installId.isEmpty()) return
        // Enforced when a marker is created only: deleting stays unvalidated so a leftover marker of any shape can be removed.
        require(FOREIGN_INSTALL_ID_REGEX.matches(installId)) { "installId must be 32 lowercase hex characters" }
        val alias = "$FOREIGN_INSTALL_MARKER_PREFIX$installId"
        // Report-only, as for the rate-limit keys.
        getOrCreateRateLimitKey(alias)
    }

    override fun getRegisteredForeignInstallIds(): Set<String> {
        val keyStore = loadKeyStore()
        val result = mutableSetOf<String>()
        val aliases = keyStore.aliases()
        while (aliases.hasMoreElements()) {
            val alias = aliases.nextElement()
            if (alias.startsWith(FOREIGN_INSTALL_MARKER_PREFIX)) {
                val id = alias.removePrefix(FOREIGN_INSTALL_MARKER_PREFIX)
                if (id.isNotEmpty()) {
                    result.add(id)
                }
            }
        }
        return result
    }

    override fun deleteForeignInstallMarker(installId: String) {
        if (installId.isEmpty()) return
        val keyStore = loadKeyStore()
        val alias = "$FOREIGN_INSTALL_MARKER_PREFIX$installId"
        deleteAliasVerified(keyStore, alias)
    }

    override fun deleteKeysExcept(preserveRateLimitBuckets: Set<String>, preserveForeignInstallIds: Set<String>) {
        val keyStore = loadKeyStore()
        val primaryAliases = mutableListOf<String>()
        val rateLimitAliases = mutableListOf<String>()
        val aliases = keyStore.aliases()
        while (aliases.hasMoreElements()) {
            val alias = aliases.nextElement()
            when {
                alias == KEY_ALIAS || alias == LEGACY_KEY_ALIAS -> primaryAliases.add(alias)
                alias == RATE_LIMIT_KEY_ALIAS -> rateLimitAliases.add(alias)
                alias.startsWith(FOREIGN_INSTALL_MARKER_PREFIX) -> {
                    if (alias.removePrefix(FOREIGN_INSTALL_MARKER_PREFIX) !in preserveForeignInstallIds) {
                        rateLimitAliases.add(alias)
                    }
                }
                alias.startsWith(RATE_LIMIT_BUCKET_PREFIX) -> {
                    val bucket = parseRateLimitAlias(alias)?.first
                    if (bucket == null || bucket !in preserveRateLimitBuckets) {
                        rateLimitAliases.add(alias)
                    }
                }
            }
        }
        val toDelete = primaryAliases + rateLimitAliases
        val failures = mutableListOf<Throwable>()
        for (alias in toDelete) {
            try {
                deleteAliasVerified(keyStore, alias)
            } catch (t: Throwable) {
                failures.add(t)
            }
        }
        cachedUnlockedDeviceRequired = null
        cachedWarning = null
        // The protection metadata describes the wrapping key, so it is cleared only once that key is really gone. If the
        // key survived a failed delete (or its presence cannot be checked), the metadata stays: erasing it would make a
        // fresh manager report the surviving key as unbound with a generic "state unknown" warning.
        val wrappingKeyGone = try {
            !keyStore.containsAlias(KEY_ALIAS)
        } catch (t: Throwable) {
            failures.add(t)
            false
        }
        if (wrappingKeyGone) {
            val prefsCleared = metaPrefs.edit().clear().commit()
            if (!prefsCleared || metaPrefs.all.isNotEmpty()) {
                failures.add(IllegalStateException("Failed to clear KeyStore protection metadata preferences"))
            }
        }
        if (failures.isNotEmpty()) {
            throw IllegalStateException(
                "KeyStore key destruction failed for ${failures.size} entry/entries",
                failures.first()
            )
        }
    }
}

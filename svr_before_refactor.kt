package com.example.crypto

import android.content.Context
import android.content.SharedPreferences
import android.os.SystemClock
import android.util.Base64
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.MutablePreferences
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.longPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.example.crypto.LibsodiumEngine.Companion.toHexString
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.transformLatest
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.DataOutputStream
import java.io.IOException
import java.lang.ref.WeakReference
import java.nio.charset.StandardCharsets
import java.security.MessageDigest
import java.security.SecureRandom
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.min
import kotlin.math.pow

/**
 * Participant registered with [SecureVaultRepository]'s non-suspending Sensitive-State Security Gate
 * (Finding B6 / Invariants S2 & S3).
 *
 * When [SecureVaultRepository.lockVault], session expiry, or an authorized [SecureVaultRepository.clearVault]
 * occurs, [onSynchronousSecurityGateInvalidationLocked] is invoked synchronously under the gate's
 * non-suspending mutual-exclusion lock BEFORE `lockVault()` returns. Implementations MUST only perform
 * bounded, non-suspending in-memory array zeroization and state invalidation while holding the gate,
 * returning any coroutines/jobs to cancel after the gate lock is released.
 */
internal interface SensitiveStateGateParticipant {
    fun onSynchronousSecurityGateInvalidationLocked(): List<Job>
}

private val Context.vaultDataStore: DataStore<Preferences> by preferencesDataStore(name = "cipherkey_vault")

class SecureVaultRepository(
    private val context: Context,
    private val cryptoProvider: SodiumCryptoProvider = LibsodiumEngine(),
    private val vaultSealer: HardwareVaultSealer = StrongBoxKeyStoreManager(context.applicationContext),
    private val sessionTimeoutMillis: Long = DEFAULT_SESSION_TIMEOUT_MILLIS,
    private val clockMillis: () -> Long = { SystemClock.elapsedRealtime() },
    private val wallClockMillis: () -> Long = { System.currentTimeMillis() },
    private val dataStore: DataStore<Preferences> = context.applicationContext.vaultDataStore,
    private val anchorSharedPreferences: SharedPreferences =
        context.applicationContext.getSharedPreferences(ANCHOR_PREFS_NAME, Context.MODE_PRIVATE),
    private val workDispatcher: CoroutineDispatcher = Dispatchers.Default,
    private val ioDispatcher: CoroutineDispatcher = Dispatchers.IO,
    private val bootIdProvider: () -> String = { resolveDefaultBootId(context.applicationContext) }
) {

    companion object {
        const val MIN_PASSWORD_LENGTH = 12
        const val DEFAULT_SESSION_TIMEOUT_MILLIS = 5 * 60 * 1000L // 5 minutes

        private const val FREE_AUTH_ATTEMPTS = 2
        private const val BASE_LOCKOUT_SECONDS = 5L
        private const val MAX_LOCKOUT_SECONDS = 900L // 15 minutes
        private const val MAX_LOCKOUT_MILLIS = MAX_LOCKOUT_SECONDS * 1_000L

        private val KEY_BLOB_SCHEMA = intPreferencesKey("vault_blob_schema")
        private val KEY_VAULT_ID = stringPreferencesKey("vault_id_hex")
        private val KEY_SEALED_IV = stringPreferencesKey("sealed_iv_b64")
        private val KEY_SEALED_BLOB = stringPreferencesKey("sealed_blob_b64")
        private val KEY_FINGERPRINT = stringPreferencesKey("key_fingerprint_hex")
        private val KEY_UPDATED_AT = longPreferencesKey("vault_updated_at")
        private val KEY_RATE_LIMIT_IV = stringPreferencesKey("sealed_rate_limit_iv_b64")
        private val KEY_RATE_LIMIT_BLOB = stringPreferencesKey("sealed_rate_limit_blob_b64")
        private val KEY_RATE_LIMIT_KEY_GEN = longPreferencesKey("sealed_rate_limit_key_gen")
        private val KEY_FOREIGN_RATE_LIMIT_IV = stringPreferencesKey("sealed_foreign_rate_limit_iv_b64")
        private val KEY_FOREIGN_RATE_LIMIT_BLOB = stringPreferencesKey("sealed_foreign_rate_limit_blob_b64")
        private val KEY_FOREIGN_RATE_LIMIT_KEY_GEN = longPreferencesKey("sealed_foreign_rate_limit_key_gen")
        private val KEY_FOREIGN_INSTALL_ID = stringPreferencesKey("foreign_install_id_hex")
        private val KEY_COMPLETED_IME_ENCRYPT = booleanPreferencesKey("completed_ime_encrypt_v1")
        private val KEY_COMPLETED_IME_DECRYPT_PEEK = booleanPreferencesKey("completed_ime_decrypt_peek_v1")

        // Legacy unauthenticated preference keys removed on write
        private val LEGACY_KEY_SALT_HEX = stringPreferencesKey("argon2_salt_hex")
        private val LEGACY_KEY_FAILED_ATTEMPTS = intPreferencesKey("failed_auth_attempts")
        private val LEGACY_KEY_LOCKOUT_UNTIL = longPreferencesKey("lockout_until_millis")

        private const val VAULT_BLOB_VERSION = 3
        private const val LEGACY_RATE_LIMIT_SCHEMA_VERSION_2 = 2
        private const val RATE_LIMIT_SCHEMA_VERSION = 3

        const val ANCHOR_PREFS_NAME = "cipherkey_ratelimit_anchor"
        const val ANCHOR_KEY_PREFIX = "anchor_"
        const val JOURNAL_KEY_PREFIX = "journal_"
        const val ANCHOR_FOREIGN_INSTALL_ID_KEY = "foreign_install_id_hex"
        private const val TAMPERED_FALLBACK_VAULT_ID = "tampered_vault"
        const val FOREIGN_BUCKET_ID = "foreign_ck2_bucket"
        private const val UNCONFIGURED_FOREIGN_PREFIX = "${FOREIGN_BUCKET_ID}_unconfigured_"

        private val DURABLE_INSTALL_ID_REGEX = Regex("^[0-9a-f]{32}$")

        /** At most this many tokens get an entry of their own; further tokens share the overflow entry. No eviction. */
        internal const val FOREIGN_FAILURE_ENTRY_CAP = 8
        internal const val FOREIGN_FAILURE_OVERFLOW_KEY = "*"
        private val FOREIGN_TOKEN_DIGEST_REGEX = Regex("^[0-9a-f]{32}$")

        internal fun isForeignBucket(bucketId: String): Boolean = bucketId.startsWith(FOREIGN_BUCKET_ID)

        /**
         * The plaintext of a sealed rate-limit blob (schema 3). Pure, so a test can feed it bad bytes directly. For a
         * foreign bucket the per-token failures must sum to `failedAttempts`; a local bucket must carry none.
         */
        internal fun encodeRateLimitPayload(bucketId: String, state: RateLimitState): ByteArray {
            val failures = state.foreignFailures
            if (isForeignBucket(bucketId)) {
                require(failures.values.sumOf { it.toLong() } == state.failedAttempts.toLong()) {
                    "Foreign per-token failures must sum to failedAttempts"
                }
            } else {
                require(failures.isEmpty()) { "A local rate-limit state must not carry per-token failures" }
            }
            require(failures.keys.count { it != FOREIGN_FAILURE_OVERFLOW_KEY } <= FOREIGN_FAILURE_ENTRY_CAP)
            require(failures.all { (key, value) ->
                value >= 1 && (key == FOREIGN_FAILURE_OVERFLOW_KEY || FOREIGN_TOKEN_DIGEST_REGEX.matches(key))
            })
            val baos = ByteArrayOutputStream()
            DataOutputStream(baos).use { out ->
                out.writeInt(RATE_LIMIT_SCHEMA_VERSION)
                out.writeUTF(state.vaultId)
                out.writeLong(state.prevSequence)
                out.writeLong(state.prevKeyGen)
                out.writeLong(state.sequence)
                out.writeLong(state.keyGen)
                out.writeInt(state.failedAttempts)
                out.writeLong(state.lockoutDurationMillis)
                out.writeLong(state.lockoutStartMonotonicMillis)
                out.writeLong(state.lockoutUntilMonotonicMillis)
                out.writeUTF(state.lockoutBootId)
                out.writeInt(failures.size)
                for ((key, value) in failures.toSortedMap()) {
                    out.writeUTF(key)
                    out.writeInt(value)
                }
            }
            return baos.toByteArray()
        }

        /**
         * Parses the plaintext of a sealed rate-limit blob; throws on anything malformed (the caller maps that to
         * "unreadable", which heals fail-closed). A schema-3 blob WITHOUT the trailing failures block, and a schema-2 blob,
         * are legacy: a foreign one with failures puts them all in the overflow entry. A blob WITH the block is checked
         * strictly, even when the block is empty.
         */
        internal fun decodeRateLimitPayload(bucketId: String, keyGen: Long, raw: ByteArray): RateLimitState =
            DataInputStream(ByteArrayInputStream(raw)).use { input ->
                when (val ver = input.readInt()) {
                    RATE_LIMIT_SCHEMA_VERSION -> {
                        val vaultId = input.readUTF()
                        val prevSequence = input.readLong()
                        val prevKeyGen = input.readLong()
                        val sequence = input.readLong()
                        val payloadKeyGen = input.readLong()
                        val failedAttempts = input.readInt()
                        val lockoutDurationMillis = input.readLong()
                        val lockoutStartMonotonicMillis = input.readLong()
                        val lockoutUntilMonotonicMillis = input.readLong()
                        val lockoutBootId = if (input.available() > 0) {
                            runCatching { input.readUTF() }.getOrDefault("")
                        } else {
                            ""
                        }
                        require(vaultId == bucketId)
                        require(payloadKeyGen == keyGen)
                        require(sequence >= 1L && keyGen >= 1L)
                        require(prevSequence >= 0L && prevKeyGen >= 0L)
                        require(prevSequence < Long.MAX_VALUE && prevKeyGen < Long.MAX_VALUE)
                        require(sequence == prevSequence + 1L && keyGen == prevKeyGen + 1L)
                        val foreignFailures = if (input.available() > 0) {
                            readFailuresBlock(input, bucketId, failedAttempts)
                        } else {
                            legacyFailures(bucketId, failedAttempts)
                        }
                        RateLimitState(
                            vaultId = vaultId,
                            prevSequence = prevSequence,
                            prevKeyGen = prevKeyGen,
                            sequence = sequence,
                            keyGen = payloadKeyGen,
                            failedAttempts = failedAttempts,
                            lockoutDurationMillis = lockoutDurationMillis,
                            lockoutStartMonotonicMillis = lockoutStartMonotonicMillis,
                            lockoutUntilMonotonicMillis = lockoutUntilMonotonicMillis,
                            lockoutBootId = lockoutBootId,
                            foreignFailures = foreignFailures
                        )
                    }
                    LEGACY_RATE_LIMIT_SCHEMA_VERSION_2 -> {
                        require(keyGen == 0L)
                        val vaultId = input.readUTF()
                        val sequence = input.readLong()
                        val failedAttempts = input.readInt()
                        val lockoutDurationMillis = input.readLong()
                        val lockoutStartMonotonicMillis = input.readLong()
                        val lockoutUntilMonotonicMillis = input.readLong()
                        require(vaultId == bucketId)
                        RateLimitState(
                            vaultId = vaultId,
                            prevSequence = (sequence - 1L).coerceAtLeast(0L),
                            prevKeyGen = 0L,
                            sequence = sequence,
                            keyGen = 0L,
                            failedAttempts = failedAttempts,
                            lockoutDurationMillis = lockoutDurationMillis,
                            lockoutStartMonotonicMillis = lockoutStartMonotonicMillis,
                            lockoutUntilMonotonicMillis = lockoutUntilMonotonicMillis,
                            foreignFailures = legacyFailures(bucketId, failedAttempts)
                        )
                    }
                    else -> error("Unsupported rate-limit schema version: $ver")
                }
            }

        private fun legacyFailures(bucketId: String, failedAttempts: Int): Map<String, Int> =
            if (isForeignBucket(bucketId) && failedAttempts > 0) {
                mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to failedAttempts)
            } else {
                emptyMap()
            }

        private fun readFailuresBlock(input: DataInputStream, bucketId: String, failedAttempts: Int): Map<String, Int> {
            val count = input.readInt()
            require(count in 0..(FOREIGN_FAILURE_ENTRY_CAP + 1)) { "Per-token failure count out of range" }
            val failures = LinkedHashMap<String, Int>()
            repeat(count) {
                val key = input.readUTF()
                val value = input.readInt()
                require(key == FOREIGN_FAILURE_OVERFLOW_KEY || FOREIGN_TOKEN_DIGEST_REGEX.matches(key)) { "Bad token key" }
                require(value >= 1) { "Per-token failure count must be positive" }
                require(failures.put(key, value) == null) { "Duplicate token key" }
            }
            require(failures.keys.count { it != FOREIGN_FAILURE_OVERFLOW_KEY } <= FOREIGN_FAILURE_ENTRY_CAP) { "Too many tokens" }
            require(input.available() == 0) { "Trailing bytes after the failures block" }
            if (isForeignBucket(bucketId)) {
                require(failures.values.sumOf { it.toLong() } == failedAttempts.toLong()) { "Failures do not sum to failedAttempts" }
            } else {
                require(failures.isEmpty()) { "A local bucket must not carry per-token failures" }
            }
            return failures
        }

        @Volatile
        private var instance: SecureVaultRepository? = null

        fun getInstance(context: Context): SecureVaultRepository {
            return instance ?: synchronized(this) {
                instance ?: SecureVaultRepository(context.applicationContext).also {
                    instance = it
                }
            }
        }

        internal fun resolveDefaultBootId(context: Context): String {
            val kernelBootId = runCatching {
                java.io.File("/proc/sys/kernel/random/boot_id")
                    .takeIf { it.exists() && it.canRead() }
                    ?.readText()
                    ?.trim()
                    ?.takeIf { it.isNotEmpty() }
            }.getOrNull()
            if (!kernelBootId.isNullOrEmpty()) {
                return kernelBootId
            }
            val bootCount = runCatching {
                android.provider.Settings.Global.getInt(
                    context.contentResolver,
                    android.provider.Settings.Global.BOOT_COUNT,
                    -1
                )
            }.getOrDefault(-1)
            return if (bootCount >= 0) "boot_count_$bootCount" else "boot_default"
        }
    }

    /**
     * Hardware-sealed vault bundle.
     * Contains NO plaintext password and NO raw master key.
     */
    private data class SealedKeyEnvelope(
        val vaultId: String,
        val salt: ByteArray,
        val keyVerifier: ByteArray,
        val wrappedEncryptionSubkey: ByteArray
    ) {
        fun wipe() {
            salt.fill(0)
            keyVerifier.fill(0)
            wrappedEncryptionSubkey.fill(0)
        }
    }

    internal data class RateLimitState(
        val vaultId: String = "",
        val prevSequence: Long = 0L,
        val prevKeyGen: Long = 0L,
        val sequence: Long = 0L,
        val keyGen: Long = 0L,
        val failedAttempts: Int = 0,
        val lockoutDurationMillis: Long = 0L,
        val lockoutStartMonotonicMillis: Long = 0L,
        val lockoutUntilMonotonicMillis: Long = 0L,
        val lockoutBootId: String = "",
        /**
         * Foreign-token buckets only (empty for the local bucket). Failures per token, keyed by the 32-hex envelope digest
         * (see `CiphertextMetadata.envelopeDigestHex`), plus [FOREIGN_FAILURE_OVERFLOW_KEY] for failures that have no entry of
         * their own. For a foreign bucket the values always sum to [failedAttempts] (enforced when sealing and when parsing),
         * so `failedAttempts` stays the total that drives escalation. A success clears only its own token's entry; the
         * overflow entry is never cleared by a success.
         */
        val foreignFailures: Map<String, Int> = emptyMap()
    )

    private data class StagedJournalEntry(
        val bucketId: String,
        val state: RateLimitState,
        val dsIvB64: String,
        val dsBlobB64: String,
        val anchorIvB64: String,
        val anchorBlobB64: String
    )

    private sealed class JournalReadResult {
        data object Absent : JournalReadResult()
        data class Valid(val entry: StagedJournalEntry) : JournalReadResult()
        data object Corrupted : JournalReadResult()
    }

    private sealed class BucketEvaluation {
        data class Clean(val state: RateLimitState, val needsKeyRetirement: Boolean = false) : BucketEvaluation()
        data class RollForward(val journal: StagedJournalEntry, val needsDataStoreWrite: Boolean) : BucketEvaluation()
        data class NeedsHeal(val healedState: RateLimitState) : BucketEvaluation()
    }

    private data class ForeignIdentityResolution(
        val bucketId: String,
        val installId: String,
        val isTampered: Boolean
    )

    private data class SessionSnapshot(
        val isUnlocked: Boolean = false,
        val expiresAtMillis: Long = 0L,
        val saltPreviewHex: String = ""
    )

    private data class CombinedStatusInput(
        val prefs: Preferences,
        val session: SessionSnapshot,
        val rateLimit: RateLimitState,
        val foreignRateLimit: RateLimitState
    )

    /**
     * Documented Concurrency & Lock Hierarchy (Findings B4 & B6 / Gate B):
     * 1. [authMutex] (`kotlinx.coroutines.sync.Mutex`) — outermost suspending lock serializing
     *    authentication, two-phase rate-limit ratcheting, milestone persistence, and `clearVault()`.
     * 2. [sessionLock] (Process-Local Sensitive-State Security Gate) — non-suspending monitor shared
     *    by [SecureVaultRepository] and [com.example.ime.EphemeralPeekController]. Serializes
     *    `lockVault()`, session subkey/salt access and expiry checks, `lockEventSequence` and
     *    `clearEpochSequence` transitions, live secret-lease registration/revocation, and atomic
     *    request validation + peek/prompt publication.
     *    INVARIANT: Never acquire [authMutex], invoke suspending functions, perform disk/DataStore/KeyStore
     *    I/O, call host `InputConnection` IPC, or run slow cryptography while holding [sessionLock].
     */
    private val repoScope = CoroutineScope(SupervisorJob() + workDispatcher)
    private val sessionLock = Any()
    private val authMutex = Mutex()
    private val secureRandom = SecureRandom()
    private val highestSequenceByVault = ConcurrentHashMap<String, Long>()
    private val pendingUnpersistedByBucket = ConcurrentHashMap<String, RateLimitState>()
    private val lockEventSequence = AtomicLong(0L)
    private val _vaultLockEventFlow = MutableStateFlow(0L)
    val vaultLockEventFlow: StateFlow<Long> = _vaultLockEventFlow.asStateFlow()
    private val clearEpochSequence = AtomicLong(0L)
    private val gateParticipants = ArrayList<WeakReference<SensitiveStateGateParticipant>>()
    private val activeTemporaryByteLeases = ArrayList<ByteArray>()
    private val currentBootId: String
        get() = bootIdProvider()

    @Volatile
    private var cachedForeignInstallId: String? = null

    private var activeEncryptionSubkey: ByteArray? = null
    private var activeVaultSalt: ByteArray? = null
    private var sessionExpiryJob: Job? = null
    private val sessionStateFlow = MutableStateFlow(SessionSnapshot())
    private val rateLimitStateFlow = MutableStateFlow(RateLimitState())
    private val foreignRateLimitStateFlow = MutableStateFlow(RateLimitState())

    init {
        repoScope.launch(ioDispatcher) {
            authMutex.withLock {
                val prefs = dataStore.data.first()
                // Only run eager startup heal/migration if this DataStore already has state
                // or if no other active anchor exists, avoiding cross-talk when tests instantiate
                // a blank second DataStore in the same JVM before calling configurePassword.
                if (prefs.asMap().isNotEmpty()) {
                    val localState = runCatching { loadOrHealRateLimitStateLocked() }.getOrDefault(RateLimitState())
                    val foreignState = runCatching { loadOrHealForeignRateLimitStateLocked() }.getOrDefault(RateLimitState())
                    rateLimitStateFlow.value = localState
                    foreignRateLimitStateFlow.value = foreignState
                }
            }
        }
    }

    fun currentLockEventSequence(): Long = synchronized(sessionLock) { _vaultLockEventFlow.value }

    fun currentClearEpochSequence(): Long = synchronized(sessionLock) { clearEpochSequence.get() }

    internal fun registerTemporaryByteLease(bytes: ByteArray) {
        synchronized(sessionLock) {
            if (!activeTemporaryByteLeases.any { it === bytes }) {
                activeTemporaryByteLeases.add(bytes)
            }
        }
    }

    internal fun unregisterAndWipeTemporaryByteLease(bytes: ByteArray) {
        synchronized(sessionLock) {
            bytes.fill(0)
            val iterator = activeTemporaryByteLeases.iterator()
            while (iterator.hasNext()) {
                if (iterator.next() === bytes) {
                    iterator.remove()
                }
            }
        }
    }

    internal fun registerSensitiveStateParticipant(participant: SensitiveStateGateParticipant) {
        synchronized(sessionLock) {
            val iterator = gateParticipants.iterator()
            var alreadyRegistered = false
            while (iterator.hasNext()) {
                val existing = iterator.next().get()
                if (existing == null) {
                    iterator.remove()
                } else if (existing === participant) {
                    alreadyRegistered = true
                }
            }
            if (!alreadyRegistered) {
                gateParticipants.add(WeakReference(participant))
            }
        }
    }

    internal fun unregisterSensitiveStateParticipant(participant: SensitiveStateGateParticipant) {
        synchronized(sessionLock) {
            val iterator = gateParticipants.iterator()
            while (iterator.hasNext()) {
                val existing = iterator.next().get()
                if (existing == null || existing === participant) {
                    iterator.remove()
                }
            }
        }
    }

    /**
     * Executes [block] inside the non-suspending Sensitive-State Security Gate ([sessionLock]).
     * When [enforceSessionExpiry] is true, any expired local session is synchronously locked and
     * invalidated through the gate before evaluating [block].
     */
    internal fun <T> withSecurityGate(
        enforceSessionExpiry: Boolean = false,
        block: (lockSeq: Long, clearEpoch: Long, isLocalSessionUnlocked: Boolean) -> T
    ): T {
        var jobsToCancel: List<Job> = emptyList()
        val outcome = synchronized(sessionLock) {
            val localUnlocked = if (enforceSessionExpiry) {
                val pair = checkLocalSessionUnlockedAndExpireLocked()
                jobsToCancel = pair.second
                pair.first
            } else {
                isLocalSessionUnlockedPureLocked()
            }
            block(_vaultLockEventFlow.value, clearEpochSequence.get(), localUnlocked)
        }
        for (job in jobsToCancel) {
            job.cancel()
        }
        return outcome
    }

    internal suspend fun recordImeEncryptCompleted(
        expectedClearEpoch: Long
    ) = withContext(ioDispatcher) {
        if (currentClearEpochSequence() != expectedClearEpoch) return@withContext
        authMutex.withLock {
            if (currentClearEpochSequence() != expectedClearEpoch) return@withLock
            val prefs = dataStore.data.first()
            if (prefs[KEY_COMPLETED_IME_ENCRYPT] != true) {
                dataStore.edit { mutablePrefs ->
                    if (currentClearEpochSequence() == expectedClearEpoch) {
                        mutablePrefs[KEY_COMPLETED_IME_ENCRYPT] = true
                    }
                }
            }
        }
    }

    /**
     * Returns true when the decrypt-peek milestone is recorded (newly, or already was) for
     * [expectedClearEpoch], and false when the epoch is stale and nothing was written. The caller uses
     * the result to decide whether a retry should be allowed.
     */
    internal suspend fun recordImeDecryptPeekCompleted(
        expectedClearEpoch: Long
    ): Boolean = withContext(ioDispatcher) {
        if (currentClearEpochSequence() != expectedClearEpoch) return@withContext false
        authMutex.withLock {
            if (currentClearEpochSequence() != expectedClearEpoch) return@withLock false
            val prefs = dataStore.data.first()
            if (prefs[KEY_COMPLETED_IME_DECRYPT_PEEK] != true) {
                dataStore.edit { mutablePrefs ->
                    if (currentClearEpochSequence() == expectedClearEpoch) {
                        mutablePrefs[KEY_COMPLETED_IME_DECRYPT_PEEK] = true
                    }
                }
            }
            true
        }
    }

    private fun buildVaultStatusSnapshot(input: CombinedStatusInput, now: Long): VaultStatus {
        val prefs = input.prefs
        val session = input.session
        val rateLimit = input.rateLimit
        val foreignRateLimit = input.foreignRateLimit

        val schema = prefs[KEY_BLOB_SCHEMA] ?: 0
        val vaultId = prefs[KEY_VAULT_ID]
        val sealedBlob = prefs[KEY_SEALED_BLOB]
        val sealedIv = prefs[KEY_SEALED_IV]
        val isConfigured = schema == VAULT_BLOB_VERSION &&
            !vaultId.isNullOrEmpty() &&
            !sealedBlob.isNullOrEmpty() &&
            !sealedIv.isNullOrEmpty()

        val currentlyUnlocked = isConfigured &&
            session.isUnlocked &&
            session.expiresAtMillis > now

        val remainingLockout = computeRemainingLockoutMillis(rateLimit, now)
        val remainingForeignLockout = computeRemainingLockoutMillis(foreignRateLimit, now)
        val hardwareBacking = vaultSealer.getHardwareBackingLevel()
        val unlockedDeviceRequired = vaultSealer.isUnlockedDeviceRequired()
        val protectionWarning = vaultSealer.getKeyProtectionWarning()

        return VaultStatus(
            isConfigured = isConfigured,
            isUnlocked = currentlyUnlocked,
            sessionExpiresAtMillis = if (currentlyUnlocked) session.expiresAtMillis else 0L,
            hardwareBacking = hardwareBacking,
            isUnlockedDeviceRequired = unlockedDeviceRequired,
            keyProtectionWarning = protectionWarning,
            keyFingerprintHex = if (isConfigured) prefs[KEY_FINGERPRINT].orEmpty() else "",
            saltPreviewHex = if (currentlyUnlocked) session.saltPreviewHex else "Sealed in Hardware",
            updatedAtMillis = if (isConfigured) (prefs[KEY_UPDATED_AT] ?: 0L) else 0L,
            failedAuthAttempts = rateLimit.failedAttempts,
            lockoutUntilMillis = rateLimit.lockoutUntilMonotonicMillis,
            lockoutRemainingMillis = remainingLockout,
            foreignFailedAuthAttempts = foreignRateLimit.failedAttempts,
            foreignLockoutRemainingMillis = remainingForeignLockout,
            hasCompletedImeEncrypt = prefs[KEY_COMPLETED_IME_ENCRYPT] == true,
            hasCompletedImeDecryptPeek = prefs[KEY_COMPLETED_IME_DECRYPT_PEEK] == true
        )
    }

    @OptIn(ExperimentalCoroutinesApi::class)
    val vaultStatusFlow: Flow<VaultStatus> = combine(
        dataStore.data,
        sessionStateFlow,
        rateLimitStateFlow,
        foreignRateLimitStateFlow
    ) { prefs, session, rateLimit, foreignRateLimit ->
        CombinedStatusInput(
            prefs = prefs,
            session = session,
            rateLimit = rateLimit,
            foreignRateLimit = foreignRateLimit
        )
    }.transformLatest { input ->
        while (true) {
            val now = clockMillis()
            val status = buildVaultStatusSnapshot(input, now)
            emit(status)
            val maxRemaining = maxOf(status.lockoutRemainingMillis, status.foreignLockoutRemainingMillis)
            if (maxRemaining <= 0L) {
                break
            }
            delay(minOf(1_000L, maxRemaining))
        }
    }.distinctUntilChanged()

    suspend fun getHardwareBackingLevel(): HardwareBackingLevel = withContext(ioDispatcher) {
        vaultSealer.getHardwareBackingLevel()
    }

    suspend fun getLockoutRemainingMillis(): Long = withContext(ioDispatcher) {
        authMutex.withLock {
            val state = try {
                loadOrHealRateLimitStateLocked()
            } catch (_: Throwable) {
                rateLimitStateFlow.value
            }
            rateLimitStateFlow.value = state
            computeRemainingLockoutMillis(state, clockMillis())
        }
    }

    suspend fun getForeignLockoutRemainingMillis(): Long = withContext(ioDispatcher) {
        authMutex.withLock {
            val state = try {
                loadOrHealForeignRateLimitStateLocked()
            } catch (_: Throwable) {
                foreignRateLimitStateFlow.value
            }
            foreignRateLimitStateFlow.value = state
            computeRemainingLockoutMillis(state, clockMillis())
        }
    }

    /**
     * The refusal for a new vault whose keys cannot be given a verified hardware protection level (distinct messages).
     * Never throws: the caller wraps the result in Result.failure. Exhaustive over [HardwareBackingLevel] with no else branch.
     */
    private fun keyProtectionRefusal(level: HardwareBackingLevel): Throwable {
        return when (level) {
            HardwareBackingLevel.UNVERIFIABLE -> KeyProtectionUnavailableException(level, "The Android KeyStore did not report StrongBox or TEE for a key this vault requires, so its protection could not be verified and the vault was not created.")
            // What the KeyStore reported, not what the device can do.
            HardwareBackingLevel.SOFTWARE -> KeyProtectionUnavailableException(level, "The Android KeyStore reported a key this vault needs as software-backed, not StrongBox or TEE, so the vault was not created. The KeyStore falls back to a software-backed key when it cannot create one in StrongBox or TEE.")
            // Not a refusal level; only a fake sealer can return UNKNOWN.
            HardwareBackingLevel.STRONGBOX, HardwareBackingLevel.TRUSTED_ENVIRONMENT, HardwareBackingLevel.UNKNOWN -> IllegalArgumentException("Internal error: key protection level ${level.name} is not a refusal level, so the vault was not created.")
        }
    }

    suspend fun configurePassword(passwordChars: CharArray): Result<VaultStatus> = withContext(workDispatcher) {
        if (passwordChars.size < MIN_PASSWORD_LENGTH) {
            passwordChars.fill('\u0000')
            return@withContext Result.failure(
                IllegalArgumentException("Master password must be at least $MIN_PASSWORD_LENGTH characters")
            )
        }

        val (lockSeqAtRequestStart, clearEpochAtRequestStart) = withSecurityGate { lockSeq, clearEpoch, _ ->
            lockSeq to clearEpoch
        }

        authMutex.withLock {
            try {
                flushAllPendingUnpersistedStatesLocked()
            } catch (t: Throwable) {
                passwordChars.fill('\u0000')
                return@withLock Result.failure(
                    IllegalStateException("Security storage unavailable — cannot record authentication state", t)
                )
            }

            val currentPrefs = dataStore.data.first()
            val currentLocalState = if (hasConfiguredVaultMaterial(currentPrefs)) {
                loadOrHealRateLimitStateLocked().also { rateLimitStateFlow.value = it }
            } else {
                RateLimitState()
            }
            val lockoutRemaining = computeRemainingLockoutMillis(currentLocalState, clockMillis())
            if (lockoutRemaining > 0L) {
                passwordChars.fill('\u0000')
                val sec = ((lockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                return@withLock Result.failure(
                    IllegalStateException("Too many failed attempts. Wait ${sec}s before modifying vault.")
                )
            }

            // Confirmed Decision 5 (Finding A1): If a vault is already configured, rotating the master
            // password strictly requires an active unlocked session.
            val isConfiguredBefore = hasConfiguredVaultMaterial(currentPrefs)
            if (isConfiguredBefore && !isSessionUnlocked()) {
                passwordChars.fill('\u0000')
                return@withLock Result.failure(
                    IllegalStateException("Vault session is locked — unlock the vault first to rotate master password.")
                )
            }

            // Key-protection policy (policy A): a NEW vault needs a verified hardware key protection level. It is decided
            // before Argon2 and before anything persistent is written. Rotating an existing vault is never refused because
            // of the key level, and neither is any use of an existing vault.
            if (!isConfiguredBefore) {
                val level = vaultSealer.getHardwareBackingLevel()
                if (!level.isVerifiedHardware) {
                    passwordChars.fill('\u0000')
                    return@withLock Result.failure(keyProtectionRefusal(level))
                }
            }

            var passwordBytes: ByteArray? = null
            var derived: DerivedSecrets? = null
            var wrappedSubkey: ByteArray? = null
            var packedPlain: ByteArray? = null

            try {
                passwordBytes = ZeroizableUtf8Codec.encodeCharsToUtf8Bytes(passwordChars).also {
                    registerTemporaryByteLease(it)
                }
                derived = cryptoProvider.deriveFromPassword(passwordBytes).also {
                    registerTemporaryByteLease(it.masterKey)
                    registerTemporaryByteLease(it.encryptionSubkey)
                    registerTemporaryByteLease(it.vaultWrapSubkey)
                }
                wrappedSubkey = cryptoProvider.sealSubkey(
                    subkeyToWrap = derived.encryptionSubkey,
                    vaultWrapSubkey = derived.vaultWrapSubkey
                )

                val newVaultId = generateVaultId()
                packedPlain = serializeEnvelope(
                    vaultId = newVaultId,
                    salt = derived.salt,
                    keyVerifier = derived.keyVerifier,
                    wrappedEncryptionSubkey = wrappedSubkey
                ).also {
                    registerTemporaryByteLease(it)
                }
                val sealed = vaultSealer.seal(packedPlain, envelopeAad(newVaultId))
                val ivB64 = Base64.encodeToString(sealed.iv, Base64.NO_WRAP)
                val blobB64 = Base64.encodeToString(sealed.ciphertext, Base64.NO_WRAP)

                // Never infer a fresh foreign bucket just because DataStore was erased.
                // The previous unconfigured bucket may still exist in AndroidKeyStore, in
                // which case recovery MUST impose and transfer its 15-minute lockout.
                val currentForeign = loadOrHealForeignRateLimitStateLocked()

                val newForeignBucketId = "${FOREIGN_BUCKET_ID}_$newVaultId"
                val resetRateLimit = RateLimitState(
                    vaultId = newVaultId,
                    prevSequence = 0L,
                    prevKeyGen = 0L,
                    sequence = 1L,
                    keyGen = 1L,
                    failedAttempts = 0,
                    lockoutDurationMillis = 0L,
                    lockoutStartMonotonicMillis = 0L,
                    lockoutUntilMonotonicMillis = 0L,
                    lockoutBootId = currentBootId
                )
                // This is a NEW bucket/KeyStore ratchet. Carry the foreign failure counter and cooldown, but start its
                // independently authenticated sequence at (0 -> 1). Shared with the wipe (follow-up Finding 3).
                val nextForeign = carriedForeignState(newForeignBucketId, currentForeign)

                // If rotating an already-configured vault and an explicit lockVault() intervened during
                // Argon2id derivation, abort before committing the rotated master password.
                if (isConfiguredBefore &&
                    (currentLockEventSequence() != lockSeqAtRequestStart ||
                        currentClearEpochSequence() != clearEpochAtRequestStart ||
                        !isSessionUnlocked())
                ) {
                    return@withLock Result.failure(
                        IllegalStateException("Vault session was locked during master password rotation.")
                    )
                }

                // Phase 1: Stage new hardware keys and commit both journals to anchorPrefs
                vaultSealer.prepareRateLimitKey(newVaultId, resetRateLimit.keyGen)
                vaultSealer.prepareRateLimitKey(newForeignBucketId, nextForeign.keyGen)
                if (!isConfiguredBefore) {
                    // The same policy for the keys this vault will use. Nothing persistent has been written yet (the journals
                    // come next), so a refusal deletes only the two keys that were just prepared, never the foreign throttle.
                    val weakest = listOf(newVaultId to resetRateLimit.keyGen, newForeignBucketId to nextForeign.keyGen)
                        .map { (bucket, gen) -> vaultSealer.getRateLimitKeyBackingLevel(bucket, gen) }
                        .firstOrNull { !it.isVerifiedHardware }
                    if (weakest != null) {
                        runCatching { vaultSealer.deleteRateLimitBucketKeys(newVaultId) }
                        runCatching { vaultSealer.deleteRateLimitBucketKeys(newForeignBucketId) }
                        passwordChars.fill('\u0000')
                        return@withLock Result.failure(keyProtectionRefusal(weakest))
                    }
                }
                val sealedRateLimit = sealRateLimitBlob(newVaultId, resetRateLimit, isAnchor = false)
                val sealedAnchor = sealRateLimitBlob(newVaultId, resetRateLimit, isAnchor = true)
                val sealedForeignDs = sealRateLimitBlob(newForeignBucketId, nextForeign, isAnchor = false)
                val sealedForeignAnchor = sealRateLimitBlob(newForeignBucketId, nextForeign, isAnchor = true)

                writeJournalChecked(newVaultId, resetRateLimit, sealedRateLimit, sealedAnchor)
                writeJournalChecked(newForeignBucketId, nextForeign, sealedForeignDs, sealedForeignAnchor)

                val fingerprint = derived.fingerprintHex
                val saltPreview = formatMaskedSalt(derived.salt)
                val wallNow = wallClockMillis()

                var previousVaultId: String? = null
                var previousInstallId: String? = null
                // Phase 2: Commit DataStore
                dataStore.edit { prefs ->
                    previousVaultId = prefs[KEY_VAULT_ID]
                    previousInstallId = prefs[KEY_FOREIGN_INSTALL_ID]
                    prefs.remove(LEGACY_KEY_SALT_HEX)
                    prefs.remove(LEGACY_KEY_FAILED_ATTEMPTS)
                    prefs.remove(LEGACY_KEY_LOCKOUT_UNTIL)
                    prefs[KEY_BLOB_SCHEMA] = VAULT_BLOB_VERSION
                    prefs[KEY_VAULT_ID] = newVaultId
                    prefs[KEY_SEALED_IV] = ivB64
                    prefs[KEY_SEALED_BLOB] = blobB64
                    prefs[KEY_FINGERPRINT] = fingerprint
                    prefs[KEY_UPDATED_AT] = wallNow
                    writeSealedRateLimit(prefs, resetRateLimit.keyGen, sealedRateLimit)
                    writeSealedForeignRateLimit(prefs, nextForeign.keyGen, sealedForeignDs)
                }

                // Promote both anchors and clear journals with checked commit()
                promoteAnchorAndClearJournalChecked(newVaultId, resetRateLimit.keyGen, sealedAnchor)
                promoteAnchorAndClearJournalChecked(newForeignBucketId, nextForeign.keyGen, sealedForeignAnchor)

                // Phase 3: Retire previous vault and unconfigured foreign keys/anchors owned by this DataStore
                previousVaultId?.takeIf { it.isNotEmpty() && it != newVaultId }?.let { oldId ->
                    removeAnchorAndJournal(oldId)
                    vaultSealer.deleteRateLimitBucketKeys(oldId)
                    highestSequenceByVault.remove(oldId)
                    pendingUnpersistedByBucket.remove(oldId)
                    val oldForeignId = "${FOREIGN_BUCKET_ID}_$oldId"
                    removeAnchorAndJournal(oldForeignId)
                    vaultSealer.deleteRateLimitBucketKeys(oldForeignId)
                    highestSequenceByVault.remove(oldForeignId)
                    pendingUnpersistedByBucket.remove(oldForeignId)
                }
                previousInstallId?.takeIf { it.isNotEmpty() }?.let { oldInstallId ->
                    val oldUnconfiguredBucket = "$UNCONFIGURED_FOREIGN_PREFIX$oldInstallId"
                    removeAnchorAndJournal(oldUnconfiguredBucket)
                    vaultSealer.deleteRateLimitBucketKeys(oldUnconfiguredBucket)
                    vaultSealer.deleteForeignInstallMarker(oldInstallId)
                    highestSequenceByVault.remove(oldUnconfiguredBucket)
                    pendingUnpersistedByBucket.remove(oldUnconfiguredBucket)
                }

                highestSequenceByVault[newVaultId] = resetRateLimit.sequence
                highestSequenceByVault[newForeignBucketId] = nextForeign.sequence
                rateLimitStateFlow.value = resetRateLimit
                foreignRateLimitStateFlow.value = nextForeign

                val expiresAt = tryActivateSessionIfRequestValid(
                    subkey = derived.encryptionSubkey,
                    salt = derived.salt,
                    saltPreview = saltPreview,
                    expectedLockSeq = lockSeqAtRequestStart,
                    expectedClearEpoch = clearEpochAtRequestStart
                )
                val sessionActivated = expiresAt != null
                val updatedPrefs = dataStore.data.first()

                Result.success(
                    VaultStatus(
                        isConfigured = true,
                        isUnlocked = sessionActivated,
                        sessionExpiresAtMillis = expiresAt ?: 0L,
                        hardwareBacking = vaultSealer.getHardwareBackingLevel(),
                        isUnlockedDeviceRequired = vaultSealer.isUnlockedDeviceRequired(),
                        keyProtectionWarning = vaultSealer.getKeyProtectionWarning(),
                        keyFingerprintHex = fingerprint,
                        saltPreviewHex = if (sessionActivated) saltPreview else "Sealed in Hardware",
                        updatedAtMillis = wallNow,
                        foreignFailedAuthAttempts = nextForeign.failedAttempts,
                        foreignLockoutRemainingMillis = computeRemainingLockoutMillis(nextForeign, clockMillis()),
                        hasCompletedImeEncrypt = updatedPrefs[KEY_COMPLETED_IME_ENCRYPT] == true,
                        hasCompletedImeDecryptPeek = updatedPrefs[KEY_COMPLETED_IME_DECRYPT_PEEK] == true
                    )
                )
            } catch (t: Throwable) {
                Result.failure(t)
            } finally {
                passwordChars.fill('\u0000')
                passwordBytes?.let { unregisterAndWipeTemporaryByteLease(it) }
                derived?.let {
                    unregisterAndWipeTemporaryByteLease(it.masterKey)
                    unregisterAndWipeTemporaryByteLease(it.encryptionSubkey)
                    unregisterAndWipeTemporaryByteLease(it.vaultWrapSubkey)
                    it.wipe()
                }
                wrappedSubkey?.fill(0)
                packedPlain?.let { unregisterAndWipeTemporaryByteLease(it) }
            }
        }
    }

    /**
     * Verifies candidate password in constant time with persisted exponential backoff lockout
     * and unlocks the local vault session on match.
     */
    suspend fun verifyStoredPassword(candidateChars: CharArray): Result<Boolean> =
        verifyStoredPasswordInternal(candidateChars = candidateChars, unlockOnSuccess = true)

    /**
     * Confirmed Decision 6 (Finding A4): Diagnostic KDF verification used by VaultScreen's
     * "Verify Key Derivation" check enforces the exact same strict rate-limiting and immediate
     * session lock on mismatch as unlockVault.
     */
    suspend fun verifyPasswordDiagnostic(candidateChars: CharArray): Result<Boolean> =
        verifyStoredPasswordInternal(candidateChars = candidateChars, unlockOnSuccess = false)

    private suspend fun verifyStoredPasswordInternal(
        candidateChars: CharArray,
        unlockOnSuccess: Boolean
    ): Result<Boolean> = withContext(workDispatcher) {
        if (candidateChars.isEmpty()) {
            return@withContext Result.success(false)
        }
        val (lockSeqAtRequestStart, clearEpochAtRequestStart) = withSecurityGate { lockSeq, clearEpoch, _ ->
            lockSeq to clearEpoch
        }
        authMutex.withLock {
            try {
                flushAllPendingUnpersistedStatesLocked()
            } catch (t: Throwable) {
                candidateChars.fill('\u0000')
                return@withLock Result.failure(
                    IllegalStateException("Security storage unavailable — cannot record authentication state", t)
                )
            }

            val state = try {
                loadOrHealRateLimitStateLocked().also { rateLimitStateFlow.value = it }
            } catch (t: Throwable) {
                candidateChars.fill('\u0000')
                return@withLock Result.failure(
                    IllegalStateException("Security storage unavailable — cannot verify rate-limit state", t)
                )
            }
            val lockoutRemaining = computeRemainingLockoutMillis(state, clockMillis())
            if (lockoutRemaining > 0L) {
                candidateChars.fill('\u0000')
                val sec = ((lockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                return@withLock Result.failure(
                    IllegalStateException("Locked out due to repeated failures. Try again in ${sec}s.")
                )
            }

            var candidateBytes: ByteArray? = null
            try {
                candidateBytes = ZeroizableUtf8Codec.encodeCharsToUtf8Bytes(candidateChars).also {
                    registerTemporaryByteLease(it)
                }
                verifyStoredPasswordBytesLocked(
                    candidateBytes = candidateBytes,
                    unlockOnSuccess = unlockOnSuccess,
                    expectedLockSeq = lockSeqAtRequestStart,
                    expectedClearEpoch = clearEpochAtRequestStart
                )
            } finally {
                candidateChars.fill('\u0000')
                candidateBytes?.let { unregisterAndWipeTemporaryByteLease(it) }
            }
        }
    }

    suspend fun unlockVault(passwordChars: CharArray): Result<Boolean> =
        verifyStoredPassword(candidateChars = passwordChars)

    private suspend fun verifyStoredPasswordBytesLocked(
        candidateBytes: ByteArray,
        unlockOnSuccess: Boolean,
        expectedLockSeq: Long,
        expectedClearEpoch: Long
    ): Result<Boolean> {
        var envelope: SealedKeyEnvelope? = null
        var derived: DerivedSecrets? = null
        var unwrappedSubkey: ByteArray? = null

        return try {
            val prefs = dataStore.data.first()
            if (!hasConfiguredVaultMaterial(prefs)) {
                return Result.failure(IllegalStateException("Vault has no password configured"))
            }
            envelope = try {
                unsealHardwareEnvelopeFromPrefs(prefs)
            } catch (_: Throwable) {
                null
            }
            if (envelope == null) {
                val healed = forceHealLocalRateLimitLocked()
                rateLimitStateFlow.value = healed
                return Result.failure(
                    IllegalStateException("Vault integrity check failed. Locked out for ${MAX_LOCKOUT_SECONDS}s.")
                )
            }

            derived = cryptoProvider.deriveFromPassword(
                passwordBytes = candidateBytes,
                existingSalt = envelope.salt
            ).also {
                registerTemporaryByteLease(it.masterKey)
                registerTemporaryByteLease(it.encryptionSubkey)
                registerTemporaryByteLease(it.vaultWrapSubkey)
            }
            // Constant-time comparison of the 32-byte KDF verifier
            val verifierMatches = MessageDigest.isEqual(envelope.keyVerifier, derived.keyVerifier)
            unwrappedSubkey = cryptoProvider.unsealSubkey(
                wrappedPayload = envelope.wrappedEncryptionSubkey,
                vaultWrapSubkey = derived.vaultWrapSubkey
            )?.also {
                registerTemporaryByteLease(it)
            }
            val subkeyMatches = unwrappedSubkey != null &&
                MessageDigest.isEqual(unwrappedSubkey, derived.encryptionSubkey)

            val decision = decideAuthLock(verifierMatches, subkeyMatches, expectedLockSeq, currentLockEventSequence())
            val matched = decision == AuthLockDecision.MATCHED
            when (decision) {
                AuthLockDecision.MATCHED -> {
                    val validKey = checkNotNull(unwrappedSubkey)
                    // If resetting failure counters cannot be durably persisted, do NOT unlock the vault
                    resetAuthFailuresLocked(envelope.vaultId)
                    if (unlockOnSuccess || isSessionUnlocked()) {
                        val activated = tryActivateSessionIfRequestValid(
                            subkey = validKey,
                            salt = envelope.salt,
                            saltPreview = formatMaskedSalt(envelope.salt),
                            expectedLockSeq = expectedLockSeq,
                            expectedClearEpoch = expectedClearEpoch
                        )
                        if (unlockOnSuccess && activated == null) {
                            return Result.failure(
                                IllegalStateException("Vault session was explicitly locked before authentication completed.")
                            )
                        }
                    }
                }
                AuthLockDecision.LOCK_OVERTAKEN -> return Result.failure(IllegalStateException("Vault session was explicitly locked before authentication completed."))
                AuthLockDecision.AUTH_FAILED -> {
                    // Immediately locks active session and increments persisted exponential backoff
                    recordAuthFailureAndLockLocked()
                }
            }
            Result.success(matched)
        } catch (t: Throwable) {
            Result.failure(t)
        } finally {
            envelope?.wipe()
            derived?.let {
                unregisterAndWipeTemporaryByteLease(it.masterKey)
                unregisterAndWipeTemporaryByteLease(it.encryptionSubkey)
                unregisterAndWipeTemporaryByteLease(it.vaultWrapSubkey)
                it.wipe()
            }
            unwrappedSubkey?.let { unregisterAndWipeTemporaryByteLease(it) }
        }
    }

    private fun performSecurityGateLockInvalidationLocked(incrementClearEpoch: Boolean): List<Job> {
        val jobsToCancel = ArrayList<Job>(4)
        sessionExpiryJob?.let { jobsToCancel.add(it) }
        sessionExpiryJob = null
        activeEncryptionSubkey?.fill(0)
        activeEncryptionSubkey = null
        activeVaultSalt?.fill(0)
        activeVaultSalt = null
        for (tempLease in activeTemporaryByteLeases) {
            tempLease.fill(0)
        }
        activeTemporaryByteLeases.clear()
        sessionStateFlow.value = SessionSnapshot(
            isUnlocked = false,
            expiresAtMillis = 0L,
            saltPreviewHex = ""
        )
        if (incrementClearEpoch) {
            clearEpochSequence.incrementAndGet()
        }
        val nextLockSeq = lockEventSequence.incrementAndGet()
        _vaultLockEventFlow.value = nextLockSeq

        val iterator = gateParticipants.iterator()
        while (iterator.hasNext()) {
            val participant = iterator.next().get()
            if (participant == null) {
                iterator.remove()
            } else {
                jobsToCancel.addAll(participant.onSynchronousSecurityGateInvalidationLocked())
            }
        }
        return jobsToCancel
    }

    fun lockVault() {
        val jobsToCancel = synchronized(sessionLock) {
            performSecurityGateLockInvalidationLocked(incrementClearEpoch = false)
        }
        for (job in jobsToCancel) {
            job.cancel()
        }
    }

    /**
     * Authorizes an authorized wipe and starts it, as ONE gate transition (Findings B1 and B6; S1, S7).
     *
     * The local session must be unlocked and unexpired at the instant of invalidation. The session
     * check, the clear-epoch bump, the lock-sequence bump and the wipe of every registered secret lease
     * all happen inside a single `synchronized(sessionLock)` block, so a concurrent `lockVault()` or
     * session expiry cannot slip between "the session was unlocked" and "the wipe began".
     *
     * Returns false, having changed nothing except what an expiry check itself does, when the session
     * is not unlocked. Jobs are cancelled after the gate is released.
     */
    private fun authorizeAndInvalidateForClearInGate(): Boolean {
        val jobsToCancel = ArrayList<Job>(4)
        val authorized = synchronized(sessionLock) {
            val (unlockedNow, expiryJobs) = checkLocalSessionUnlockedAndExpireLocked()
            jobsToCancel.addAll(expiryJobs)
            if (!unlockedNow) return@synchronized false
            jobsToCancel.addAll(performSecurityGateLockInvalidationLocked(incrementClearEpoch = true))
            true
        }
        for (job in jobsToCancel) {
            job.cancel()
        }
        return authorized
    }

    private fun isLocalSessionUnlockedPureLocked(): Boolean {
        val current = activeEncryptionSubkey ?: return false
        if (current.isEmpty()) return false
        val snapshot = sessionStateFlow.value
        return snapshot.isUnlocked && snapshot.expiresAtMillis > clockMillis()
    }

    private fun checkLocalSessionUnlockedAndExpireLocked(): Pair<Boolean, List<Job>> {
        val current = activeEncryptionSubkey ?: return false to emptyList()
        if (current.isEmpty()) return false to emptyList()
        val snapshot = sessionStateFlow.value
        if (!snapshot.isUnlocked || snapshot.expiresAtMillis <= clockMillis()) {
            val jobs = performSecurityGateLockInvalidationLocked(incrementClearEpoch = false)
            return false to jobs
        }
        return true to emptyList()
    }

    fun isLocalVaultSalt(tokenSalt: ByteArray): Boolean {
        if (tokenSalt.size != LibsodiumEngine.ARGON2_SALT_BYTES) return false
        var jobsToCancel: List<Job> = emptyList()
        val matched = synchronized(sessionLock) {
            val currentSalt = activeVaultSalt ?: return@synchronized false
            val (unlocked, jobs) = checkLocalSessionUnlockedAndExpireLocked()
            jobsToCancel = jobs
            if (!unlocked) return@synchronized false
            MessageDigest.isEqual(currentSalt, tokenSalt)
        }
        for (job in jobsToCancel) {
            job.cancel()
        }
        return matched
    }

    internal fun isVaultSessionCurrentlyUnlocked(): Boolean = isSessionUnlocked()

    private fun isSessionUnlocked(): Boolean {
        var jobsToCancel: List<Job> = emptyList()
        val unlocked = synchronized(sessionLock) {
            val (isUnlockedNow, jobs) = checkLocalSessionUnlockedAndExpireLocked()
            jobsToCancel = jobs
            isUnlockedNow
        }
        for (job in jobsToCancel) {
            job.cancel()
        }
        return unlocked
    }

    /**
     * Encrypts [plaintextChars] under the live session key (follow-up Finding 1).
     *
     * The key and salt copies come from [acquireAndRegisterSessionMaterial], which registers them as leases
     * before the gate is released, so a concurrent `lockVault()` always wipes them. That wipe can land while the
     * provider is using the key, and a provider that then reads the zeroed array seals the plaintext under an
     * all-zero key. So the lock/clear stamp is compared again after the provider returns, and a result that a
     * lock overtook is discarded: the caller sees a failure, never a token.
     *
     * Cleanup is in `finally`, so it runs on success, on a provider exception and on cancellation. The
     * acquisition is inside the `try` so that nothing can leak between acquiring and entering it.
     */
    suspend fun encryptText(plaintextChars: CharArray): EncryptionResult = withContext(workDispatcher) {
        var lease: SessionMaterialLease? = null
        try {
            lease = acquireAndRegisterSessionMaterial()
            if (lease == null) {
                return@withContext EncryptionResult.Failure(
                    if (isVaultConfigured()) {
                        "Vault session is locked — unlock CipherKey first"
                    } else {
                        "Set a vault password in CipherKey first"
                    }
                )
            }
            val outcome = try {
                cryptoProvider.encrypt(plaintextChars, lease.subkey, lease.salt)
            } catch (t: Throwable) {
                return@withContext EncryptionResult.Failure(t.message ?: "Encryption failed")
            }
            if (!isSessionMaterialCurrent(lease)) {
                EncryptionResult.Failure("Vault was locked while encrypting — nothing was produced")
            } else {
                outcome
            }
        } finally {
            plaintextChars.fill('\u0000')
            lease?.let { releaseSessionMaterial(it) }
        }
    }

    /**
     * Decrypts a token using the active unlocked session subkey into a zeroizable CharArray buffer.
     * Note: Failures here indicate corrupted/foreign ciphertext on an already-authenticated session
     * and MUST NOT trigger self-DoS vault lockouts or increment password failure counters.
     */
    suspend fun decryptText(ciphertextToken: String): DecryptionResult = withContext(workDispatcher) {
        val lockoutRemaining = getLockoutRemainingMillis()
        if (lockoutRemaining > 0L) {
            val sec = ((lockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
            return@withContext DecryptionResult.Failure(
                reason = "Locked out for ${sec}s due to repeated failures",
                isLockedOut = true,
                lockoutRemainingMillis = lockoutRemaining,
                isAuthFailure = false
            )
        }

        var lease: SessionMaterialLease? = null
        try {
            lease = acquireAndRegisterSessionMaterial()
            if (lease == null) {
                return@withContext DecryptionResult.Failure(
                    reason = if (isVaultConfigured()) {
                        "Vault session is locked — unlock CipherKey first"
                    } else {
                        "Set a vault password in CipherKey first"
                    },
                    isAuthFailure = false
                )
            }
            val outcome = try {
                cryptoProvider.decrypt(ciphertextToken, lease.subkey)
            } catch (t: Throwable) {
                return@withContext DecryptionResult.Failure(t.message ?: "Decryption failed", isAuthFailure = false)
            }
            if (!isSessionMaterialCurrent(lease)) {
                // A lock or clear overtook this request. Whatever the provider produced was computed from a key the
                // lock was wiping, so it is neither trusted nor published, and plaintext is zeroed here because
                // nothing else holds it.
                if (outcome is DecryptionResult.Success) outcome.wipe()
                DecryptionResult.Failure(
                    reason = "Vault was locked while decrypting — nothing was produced",
                    isAuthFailure = false
                )
            } else {
                outcome
            }
        } finally {
            lease?.let { releaseSessionMaterial(it) }
        }
    }

    /**
     * Cross-device & locked-vault decryption from a mutable CharArray passphrase.
     */
    suspend fun decryptWithPassphrase(
        ciphertextToken: String,
        passphraseChars: CharArray
    ): DecryptionResult = withContext(workDispatcher) {
        var passBytes: ByteArray? = null
        var derived: DerivedSecrets? = null
        var envelope: SealedKeyEnvelope? = null
        var unwrappedSubkey: ByteArray? = null

        val (lockSeqAtRequestStart, clearEpochAtRequestStart) = withSecurityGate { lockSeq, clearEpoch, _ ->
            lockSeq to clearEpoch
        }

        try {
            if (passphraseChars.isEmpty()) {
                return@withContext DecryptionResult.Failure("Passphrase cannot be empty", isAuthFailure = false)
            }

            val meta = cryptoProvider.inspectEnvelope(ciphertextToken)
                ?: return@withContext DecryptionResult.Failure("Selection is not a valid CipherKey token", isAuthFailure = false)
            if (!meta.isValidEnvelope) {
                return@withContext DecryptionResult.Failure("Malformed or truncated CipherKey envelope", isAuthFailure = false)
            }

            passBytes = ZeroizableUtf8Codec.encodeCharsToUtf8Bytes(passphraseChars).also {
                registerTemporaryByteLease(it)
            }

            authMutex.withLock {
                try {
                    flushAllPendingUnpersistedStatesLocked()
                } catch (_: Throwable) {
                    return@withLock DecryptionResult.Failure(
                        reason = "Security storage unavailable — cannot record authentication state",
                        isAuthFailure = false
                    )
                }

                val localState = try {
                    loadOrHealRateLimitStateLocked().also { rateLimitStateFlow.value = it }
                } catch (_: Throwable) {
                    return@withLock DecryptionResult.Failure(
                        reason = "Security storage unavailable — cannot verify rate-limit state",
                        isAuthFailure = false
                    )
                }
                val localLockoutRemaining = computeRemainingLockoutMillis(localState, clockMillis())

                val prefs = dataStore.data.first()
                val hasVault = hasConfiguredVaultMaterial(prefs)
                if (hasVault) {
                    envelope = try {
                        unsealHardwareEnvelopeFromPrefs(prefs)
                    } catch (_: Throwable) {
                        null
                    }
                    if (envelope == null) {
                        val healed = forceHealLocalRateLimitLocked()
                        rateLimitStateFlow.value = healed
                        val sec = ((MAX_LOCKOUT_MILLIS + 999L) / 1000L).coerceAtLeast(1L)
                        return@withLock DecryptionResult.Failure(
                            reason = "Vault integrity check failed — locked out for ${sec}s",
                            isLockedOut = true,
                            lockoutRemainingMillis = MAX_LOCKOUT_MILLIS,
                            isAuthFailure = true
                        )
                    }
                }

                if (meta.isPortableV2) {
                    val isLocalSalt = envelope != null && MessageDigest.isEqual(envelope!!.salt, meta.saltBytes)
                    if (isLocalSalt) {
                        if (localLockoutRemaining > 0L) {
                            val sec = ((localLockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                            return@withLock DecryptionResult.Failure(
                                reason = "Locked out for ${sec}s due to repeated failures",
                                isLockedOut = true,
                                lockoutRemainingMillis = localLockoutRemaining,
                                isAuthFailure = false
                            )
                        }

                        val localEnv = checkNotNull(envelope)
                        derived = cryptoProvider.deriveFromPassword(
                            passwordBytes = checkNotNull(passBytes),
                            existingSalt = meta.saltBytes
                        ).also {
                            registerTemporaryByteLease(it.masterKey)
                            registerTemporaryByteLease(it.encryptionSubkey)
                            registerTemporaryByteLease(it.vaultWrapSubkey)
                        }
                        val verifierMatches = MessageDigest.isEqual(localEnv.keyVerifier, derived!!.keyVerifier)
                        unwrappedSubkey = cryptoProvider.unsealSubkey(
                            wrappedPayload = localEnv.wrappedEncryptionSubkey,
                            vaultWrapSubkey = derived!!.vaultWrapSubkey
                        )?.also {
                            registerTemporaryByteLease(it)
                        }
                        val subkeyMatches = unwrappedSubkey != null &&
                            MessageDigest.isEqual(unwrappedSubkey, derived!!.encryptionSubkey)

                        when (decideAuthLock(verifierMatches, subkeyMatches, lockSeqAtRequestStart, currentLockEventSequence())) {
                            AuthLockDecision.LOCK_OVERTAKEN -> DecryptionResult.Failure(
                                reason = "Decryption aborted — vault was locked while verifying passphrase",
                                isAuthFailure = false
                            )
                            AuthLockDecision.AUTH_FAILED -> {
                                val cooldown = recordAuthFailureAndLockLocked()
                                if (cooldown > 0L) {
                                    val sec = ((cooldown + 999L) / 1000L).coerceAtLeast(1L)
                                    DecryptionResult.Failure(
                                        reason = "Authentication failed — incorrect passphrase. Locked out for ${sec}s.",
                                        isLockedOut = true,
                                        lockoutRemainingMillis = cooldown,
                                        isAuthFailure = true
                                    )
                                } else {
                                    DecryptionResult.Failure(
                                        reason = "Authentication failed — incorrect passphrase",
                                        isAuthFailure = true
                                    )
                                }
                            }
                            AuthLockDecision.MATCHED -> {
                                val validKey = checkNotNull(unwrappedSubkey)
                                resetAuthFailuresLocked(localEnv.vaultId)
                                val activated = tryActivateSessionIfRequestValid(
                                    subkey = validKey,
                                    salt = localEnv.salt,
                                    saltPreview = formatMaskedSalt(localEnv.salt),
                                    expectedLockSeq = lockSeqAtRequestStart,
                                    expectedClearEpoch = clearEpochAtRequestStart
                                )
                                if (activated == null) {
                                    DecryptionResult.Failure(
                                        reason = "Decryption aborted — vault was locked while verifying passphrase",
                                        isAuthFailure = false
                                    )
                                } else {
                                    finishLocalDecryptIfCurrent(
                                        cryptoProvider.decrypt(ciphertextToken, validKey),
                                        lockSeqAtRequestStart,
                                        clearEpochAtRequestStart
                                    )
                                }
                            }
                        }
                    } else {
                        // Foreign-salt CK2: token from another device:
                        // If local rate-limit state was tamper-healed (failedAttempts >= 10), block all operations.
                        if (localLockoutRemaining > 0L && localState.failedAttempts >= 10) {
                            val sec = ((localLockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                            return@withLock DecryptionResult.Failure(
                                reason = "Locked out for ${sec}s due to repeated failures",
                                isLockedOut = true,
                                lockoutRemainingMillis = localLockoutRemaining,
                                isAuthFailure = false
                            )
                        }

                        val foreignState = try {
                            loadOrHealForeignRateLimitStateLocked().also {
                                foreignRateLimitStateFlow.value = it
                            }
                        } catch (_: Throwable) {
                            return@withLock DecryptionResult.Failure(
                                reason = "Security storage unavailable — cannot verify foreign rate-limit state",
                                isAuthFailure = false
                            )
                        }
                        val foreignLockoutRemaining = computeRemainingLockoutMillis(foreignState, clockMillis())
                        if (foreignLockoutRemaining > 0L) {
                            val sec = ((foreignLockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                            return@withLock DecryptionResult.Failure(
                                reason = "Cross-device passphrase entry locked out for ${sec}s due to repeated failures",
                                isLockedOut = true,
                                lockoutRemainingMillis = foreignLockoutRemaining,
                                isAuthFailure = false
                            )
                        }

                        derived = cryptoProvider.deriveFromPassword(
                            passwordBytes = checkNotNull(passBytes),
                            existingSalt = meta.saltBytes
                        ).also {
                            registerTemporaryByteLease(it.masterKey)
                            registerTemporaryByteLease(it.encryptionSubkey)
                            registerTemporaryByteLease(it.vaultWrapSubkey)
                        }
                        val foreignOutcome = cryptoProvider.decrypt(ciphertextToken, derived!!.encryptionSubkey)
                        when (foreignOutcome) {
                            is DecryptionResult.Success -> {
                                if (currentLockEventSequence() != lockSeqAtRequestStart ||
                                    currentClearEpochSequence() != clearEpochAtRequestStart
                                ) {
                                    foreignOutcome.wipe()
                                    return@withLock DecryptionResult.Failure(
                                        reason = "Decryption aborted — vault was locked during passphrase verification",
                                        isAuthFailure = false
                                    )
                                }
                                if (foreignState.failedAttempts > 0) {
                                    try {
                                        resetForeignAuthFailuresLocked(meta.envelopeDigestHex)
                                    } catch (t: Throwable) {
                                        foreignOutcome.wipe()
                                        return@withLock DecryptionResult.Failure(
                                            reason = "Security storage unavailable — cannot record authentication state",
                                            isAuthFailure = false
                                        )
                                    }
                                }
                                foreignOutcome
                            }
                            is DecryptionResult.Failure -> {
                                if (foreignOutcome.isAuthFailure) {
                                    val foreignCooldown = recordForeignAuthFailureLocked(meta.envelopeDigestHex)
                                    if (foreignCooldown > 0L) {
                                        val sec = ((foreignCooldown + 999L) / 1000L).coerceAtLeast(1L)
                                        DecryptionResult.Failure(
                                            reason = "Authentication failed — wrong passphrase or corrupted token. Locked out for ${sec}s.",
                                            isLockedOut = true,
                                            lockoutRemainingMillis = foreignCooldown,
                                            isAuthFailure = true
                                        )
                                    } else {
                                        foreignOutcome
                                    }
                                } else {
                                    foreignOutcome
                                }
                            }
                        }
                    }
                } else {
                    if (localLockoutRemaining > 0L) {
                        val sec = ((localLockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                        return@withLock DecryptionResult.Failure(
                            reason = "Locked out for ${sec}s due to repeated failures",
                            isLockedOut = true,
                            lockoutRemainingMillis = localLockoutRemaining,
                            isAuthFailure = false
                        )
                    }

                    val localCk1Env = envelope
                        ?: return@withLock DecryptionResult.Failure(
                            reason = "Set a vault password in CipherKey first",
                            isAuthFailure = false
                        )
                    derived = cryptoProvider.deriveFromPassword(
                        passwordBytes = checkNotNull(passBytes),
                        existingSalt = localCk1Env.salt
                    ).also {
                        registerTemporaryByteLease(it.masterKey)
                        registerTemporaryByteLease(it.encryptionSubkey)
                        registerTemporaryByteLease(it.vaultWrapSubkey)
                    }
                    val verifierMatches = MessageDigest.isEqual(localCk1Env.keyVerifier, derived!!.keyVerifier)
                    unwrappedSubkey = cryptoProvider.unsealSubkey(
                        wrappedPayload = localCk1Env.wrappedEncryptionSubkey,
                        vaultWrapSubkey = derived!!.vaultWrapSubkey
                    )?.also {
                        registerTemporaryByteLease(it)
                    }
                    val subkeyMatches = unwrappedSubkey != null &&
                        MessageDigest.isEqual(unwrappedSubkey, derived!!.encryptionSubkey)

                    when (decideAuthLock(verifierMatches, subkeyMatches, lockSeqAtRequestStart, currentLockEventSequence())) {
                        AuthLockDecision.LOCK_OVERTAKEN -> DecryptionResult.Failure(reason = "Decryption aborted — vault was locked while verifying passphrase", isAuthFailure = false)
                        AuthLockDecision.AUTH_FAILED -> {
                            val cooldown = recordAuthFailureAndLockLocked()
                            if (cooldown > 0L) {
                                val sec = ((cooldown + 999L) / 1000L).coerceAtLeast(1L)
                                DecryptionResult.Failure(
                                    reason = "Authentication failed — incorrect passphrase. Locked out for ${sec}s.",
                                    isLockedOut = true,
                                    lockoutRemainingMillis = cooldown,
                                    isAuthFailure = true
                                )
                            } else {
                                DecryptionResult.Failure(
                                    reason = "Authentication failed — incorrect passphrase",
                                    isAuthFailure = true
                                )
                            }
                        }
                        AuthLockDecision.MATCHED -> {
                            val validKey = checkNotNull(unwrappedSubkey)
                            resetAuthFailuresLocked(localCk1Env.vaultId)
                            val activated = tryActivateSessionIfRequestValid(
                                subkey = validKey,
                                salt = localCk1Env.salt,
                                saltPreview = formatMaskedSalt(localCk1Env.salt),
                                expectedLockSeq = lockSeqAtRequestStart,
                                expectedClearEpoch = clearEpochAtRequestStart
                            )
                            if (activated == null) {
                                DecryptionResult.Failure(
                                    reason = "Decryption aborted — vault was locked while verifying passphrase",
                                    isAuthFailure = false
                                )
                            } else {
                                finishLocalDecryptIfCurrent(
                                    cryptoProvider.decrypt(ciphertextToken, validKey),
                                    lockSeqAtRequestStart,
                                    clearEpochAtRequestStart
                                )
                            }
                        }
                    }
                }
            }
        } catch (t: Throwable) {
            DecryptionResult.Failure(t.message ?: "Passphrase decryption failed", isAuthFailure = false)
        } finally {
            passphraseChars.fill('\u0000')
            passBytes?.let { unregisterAndWipeTemporaryByteLease(it) }
            derived?.let {
                unregisterAndWipeTemporaryByteLease(it.masterKey)
                unregisterAndWipeTemporaryByteLease(it.encryptionSubkey)
                unregisterAndWipeTemporaryByteLease(it.vaultWrapSubkey)
                it.wipe()
            }
            envelope?.wipe()
            unwrappedSubkey?.let { unregisterAndWipeTemporaryByteLease(it) }
        }
    }

    fun inspectEnvelope(token: String): CiphertextMetadata? =
        cryptoProvider.inspectEnvelope(token)

    suspend fun inspectEnvelopeAsync(token: String): CiphertextMetadata? = withContext(workDispatcher) {
        cryptoProvider.inspectEnvelope(token)
    }

    /**
     * Confirmed Decision 5 (Finding A1): wiping requires a configured vault, an active unlocked
     * session, and zero active lockout cooldown. This is the only production wipe path.
     *
     * With no vault configured there is nothing to wipe and nothing to authorize, so the call is
     * rejected before anything is read beyond the DataStore snapshot, flushed, healed or deleted.
     * Allowing it would let an unauthenticated caller reset the foreign-token failure counter and
     * lockout, and delete key-store keys, with no credential at all. After an interrupted wipe the
     * device is also "no vault"; it recovers by configuring a new vault, which needs no wipe, and the
     * leftovers are removed by that vault's next authorized wipe.
     */
    suspend fun clearVault() = withContext(ioDispatcher) {
        authMutex.withLock {
            // Read-only, and deliberately first: a rejected call must change no state.
            if (!hasConfiguredVaultMaterial(dataStore.data.first())) {
                throw IllegalStateException("No vault is configured — there is nothing to wipe.")
            }

            flushAllPendingUnpersistedStatesLocked()
            val currentLocal = loadOrHealRateLimitStateLocked().also { rateLimitStateFlow.value = it }
            val lockoutRemaining = computeRemainingLockoutMillis(currentLocal, clockMillis())
            if (lockoutRemaining > 0L) {
                val sec = ((lockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                throw IllegalStateException("Locked out due to repeated failures. Wait ${sec}s before wiping vault.")
            }

            // Follow-up Finding 3: the foreign-token throttle is carried across the wipe, so it is read and verified
            // BEFORE the session is authorized and invalidated. If it cannot be read, the wipe is refused while
            // nothing has changed. Foreign writers hold authMutex, which is held here, so it cannot change in between.
            val foreignToCarry = try {
                loadOrHealForeignRateLimitStateLocked().also { foreignRateLimitStateFlow.value = it }
            } catch (t: Throwable) {
                throw IllegalStateException(
                    "Security storage unavailable — cannot carry the foreign-token throttle across the wipe",
                    t
                )
            }

            val prefs = dataStore.data.first()
            // The lockout state cannot change between the check above and this point: every writer of
            // local rate-limit state holds authMutex, which is held here. The session check, however,
            // can race with lockVault()/expiry on other threads, so it is made atomic with the
            // invalidation instead of being a separate read.
            if (!authorizeAndInvalidateForClearInGate()) {
                throw IllegalStateException("Vault session is locked — unlock the vault first to wipe it.")
            }

            performUnconditionalClearLocked(prefs, foreignToCarry)
        }
    }

    suspend fun clearVaultResult(): Result<Unit> = runCatching { clearVault() }

    /**
     * Storage phase of an authorized wipe (Finding B1, spec section 5.1; follow-up Finding 3).
     *
     * Precondition: [authorizeAndInvalidateForClearInGate] returned true in the same [authMutex]
     * section. That already bumped the clear epoch and scrubbed every registered secret lease before
     * any suspending I/O below. [foreignToCarry] was read and verified before that, so a wipe that cannot
     * read the foreign throttle was refused with nothing changed.
     *
     * Policy (follow-up Finding 3): the foreign-token throttle (failure counter, cooldown, boot id) is CARRIED
     * across the wipe into a fresh unconfigured bucket. Without that, configuring a vault, which needs no
     * credential and leaves an unlocked session, and wiping it with that session reset the throttle without
     * any passphrase or any waiting. Local state (the vault, its lockout, its milestones) is destroyed as before.
     * The earlier rule "a foreign lockout does not block an authorized wipe" still holds: the wipe proceeds.
     * What no longer holds is that the wipe erases every rate-limit record (review record section 12).
     *
     * Order, and why:
     *  1. Stage, without touching the vault or the vault-bound foreign record: a new install id, key, marker and
     *     journal for the carried state. If anything fails here, what was staged is discarded and the vault is
     *     exactly as it was, so an immediate unlock or a retry works.
     *  2. ONE DataStore edit: clear the vault and write the carried foreign record and its install id. It is the
     *     only atomic step. If it fails, nothing has been destroyed. Anchors going first would instead make the A6
     *     anchor-erasure check lock out a vault that was never wiped.
     *  3. Promote the carried anchor and clear its journal. A crash before this rolls forward from the journal.
     *  4. Remove the old anchors and journals and every anchor key except the carried bucket's and the install id.
     *     Several separate commits, not atomic.
     *  5. Key-store keys last, sparing the carried bucket and its marker. Deleting the wrapping key first would
     *     leave a vault that still looks configured but can never be unlocked, and a configured vault can only be
     *     wiped from an unlocked session, so it could never be wiped either.
     *  6. In-memory anti-replay state and the local rate-limit flow are reset only after every persistent step
     *     succeeded; the foreign flow takes the carried state. On failure the process keeps its high-water marks and
     *     unpersisted failure counts that the surviving disk state still depends on.
     *
     * Not provided: crash atomicity across DataStore, SharedPreferences and the key store. After a failure or crash
     * in step 3, 4 or 5 the vault is already gone and the remaining leftovers are detected by the existing tamper
     * checks, which fail closed to a lockout; the carried foreign record is already durable at that point. A retry
     * of this wipe is refused, because with no vault there is nothing to authorize. The device recovers by
     * configuring a new vault, which needs no lockout wait; the leftovers stay inert and are removed by that vault's
     * next authorized wipe. The IDs below come from the snapshot taken before step 2 so the later steps still target
     * the real buckets.
     */
    private suspend fun performUnconditionalClearLocked(prefs: Preferences, foreignToCarry: RateLimitState) {
        val vaultId = prefs[KEY_VAULT_ID]
        val oldInstallId = prefs[KEY_FOREIGN_INSTALL_ID] ?: anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null)

        // Phase 1 (follow-up Finding 3): stage the foreign-token throttle in a FRESH unconfigured bucket, durably, before
        // anything that holds the current state is destroyed. Everything staged here is separate from the vault and from
        // the vault-bound foreign bucket: new install id, new key, new marker, new journal. The shared DataStore keys for
        // the foreign record are not touched until phase 2, because a wipe that failed here must leave the configured
        // vault's own foreign record exactly as it was.
        val newInstallId = generateVaultId()
        val newBucketId = "$UNCONFIGURED_FOREIGN_PREFIX$newInstallId"
        val carried = carriedForeignState(newBucketId, foreignToCarry)
        // Writing the journal also points the anchor preferences at the new install id, which is what makes a crash after
        // the DataStore edit roll forward cleanly. A failed attempt must put the previous value back, not just remove it.
        val previousAnchorInstallId = anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null)
        var sealedAnchor: Pair<String, String>? = null
        try {
            vaultSealer.prepareRateLimitKey(newBucketId, carried.keyGen)
            vaultSealer.ensureForeignInstallMarker(newInstallId)
            val sealedDs = sealRateLimitBlob(newBucketId, carried, isAnchor = false)
            sealedAnchor = sealRateLimitBlob(newBucketId, carried, isAnchor = true)
            writeJournalChecked(newBucketId, carried, sealedDs, sealedAnchor, installIdToPersist = newInstallId)

            // Phase 2: the one atomic step. It clears the vault and writes the carried foreign record and its install id.
            dataStore.edit { mutablePrefs ->
                mutablePrefs.clear()
                mutablePrefs[KEY_FOREIGN_INSTALL_ID] = newInstallId
                writeSealedForeignRateLimit(mutablePrefs, carried.keyGen, sealedDs)
            }
        } catch (t: Throwable) {
            // If the edit did land, the carried record is already the durable one and must be left alone; otherwise
            // discard everything staged so a retry starts clean and no leftover can read as tampering later.
            val landed = runCatching { dataStore.data.first()[KEY_FOREIGN_INSTALL_ID] == newInstallId }.getOrDefault(false)
            if (!landed) discardStagedForeignBucket(newBucketId, newInstallId, previousAnchorInstallId)
            throw t
        }

        // Phase 3: promote the carried anchor and clear its journal. A crash before this leaves a valid journal that
        // rolls forward on the next load.
        promoteAnchorAndClearJournalChecked(newBucketId, carried.keyGen, checkNotNull(sealedAnchor), newInstallId)

        // Phase 4: destroy the old state, sparing the new bucket.
        if (!vaultId.isNullOrEmpty()) {
            removeAnchorAndJournal(vaultId)
            val foreignBucketId = "${FOREIGN_BUCKET_ID}_$vaultId"
            removeAnchorAndJournal(foreignBucketId)
        }
        if (!oldInstallId.isNullOrEmpty() && oldInstallId != newInstallId) {
            val unconfBucket = "$UNCONFIGURED_FOREIGN_PREFIX$oldInstallId"
            removeAnchorAndJournal(unconfBucket)
        }
        removeAnchorAndJournal(TAMPERED_FALLBACK_VAULT_ID)
        val keepAnchorKeys = setOf(ANCHOR_KEY_PREFIX + newBucketId, ANCHOR_FOREIGN_INSTALL_ID_KEY)
        val anchorEditor = anchorSharedPreferences.edit()
        for (key in anchorSharedPreferences.all.keys) {
            if (key !in keepAnchorKeys) anchorEditor.remove(key)
        }
        val anchorCleared = anchorEditor.commit()
        if (!anchorCleared || anchorSharedPreferences.all.keys != keepAnchorKeys) {
            throw IOException("Failed to clear rate-limit anchor storage during vault wipe")
        }

        vaultSealer.deleteKeysExcept(
            preserveRateLimitBuckets = setOf(newBucketId),
            preserveForeignInstallIds = setOf(newInstallId)
        )

        highestSequenceByVault.clear()
        pendingUnpersistedByBucket.clear()
        cachedForeignInstallId = newInstallId
        rateLimitStateFlow.value = RateLimitState()
        foreignRateLimitStateFlow.value = carried
    }

    /**
     * The foreign-token throttle as it carries into a NEW bucket (a new install id on a wipe, a new vault id on
     * configure). The failure counter, cooldown and boot id are copied; the authenticated sequence restarts at (0 -> 1)
     * because it is a new bucket and a new key-store ratchet. One definition for both paths, so they cannot drift.
     */
    private fun carriedForeignState(newBucketId: String, current: RateLimitState): RateLimitState = RateLimitState(
        vaultId = newBucketId,
        prevSequence = 0L,
        prevKeyGen = 0L,
        sequence = 1L,
        keyGen = 1L,
        failedAttempts = current.failedAttempts,
        lockoutDurationMillis = current.lockoutDurationMillis,
        lockoutStartMonotonicMillis = current.lockoutStartMonotonicMillis,
        lockoutUntilMonotonicMillis = current.lockoutUntilMonotonicMillis,
        lockoutBootId = current.lockoutBootId.ifEmpty { currentBootId },
        foreignFailures = effectiveForeignFailures(current)
    )

    /**
     * The per-token failures of a foreign state. A foreign state with failures and no map (a legacy blob that was never
     * re-parsed, or one built by an older code path) is read as all-overflow, so no site can drop the count by omission.
     */
    private fun effectiveForeignFailures(state: RateLimitState): Map<String, Int> =
        if (state.foreignFailures.isEmpty() && state.failedAttempts > 0) {
            mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to state.failedAttempts)
        } else {
            state.foreignFailures
        }

    /**
     * Removes what phase 1 of a wipe staged, best effort, so a failed attempt leaves nothing behind. The anchor
     * preferences' install id is RESTORED to what it was before staging ([previousInstallId], or absent), not merely
     * removed: staging overwrote it, and a failed attempt must leave the stores exactly as they were.
     */
    private fun discardStagedForeignBucket(bucketId: String, installId: String, previousInstallId: String?) {
        runCatching { removeAnchorAndJournal(bucketId) }
        runCatching {
            if (anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null) == installId) {
                val editor = anchorSharedPreferences.edit()
                if (previousInstallId != null) {
                    editor.putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, previousInstallId)
                } else {
                    editor.remove(ANCHOR_FOREIGN_INSTALL_ID_KEY)
                }
                editor.commit()
            }
        }
        runCatching { vaultSealer.deleteRateLimitBucketKeys(bucketId) }
        runCatching { vaultSealer.deleteForeignInstallMarker(installId) }
    }

    // =========================================================================================
    // RATE-LIMIT TRANSITIONS & TWO-PHASE HARDWARE KEYSTORE / DUAL-STORE RATCHET (A5 & A6)
    // =========================================================================================

    private suspend fun recordAuthFailureAndLockLocked(): Long {
        // Immediately lock active in-memory session on failed local password authentication
        lockVault()
        val current = try {
            loadOrHealRateLimitStateLocked()
        } catch (_: Throwable) {
            rateLimitStateFlow.value
        }
        val prefs = dataStore.data.first()
        val vaultId = current.vaultId.ifEmpty {
            prefs[KEY_VAULT_ID].orEmpty().ifEmpty { TAMPERED_FALLBACK_VAULT_ID }
        }
        val now = clockMillis()
        val attempts = (current.failedAttempts + 1).coerceAtLeast(1)
        var lockoutDurationMillis = 0L
        val lockoutUntil = if (attempts <= FREE_AUTH_ATTEMPTS) {
            0L
        } else {
            val exp = (attempts - 3).coerceAtMost(10)
            val delaySec = min(
                MAX_LOCKOUT_SECONDS,
                (BASE_LOCKOUT_SECONDS * 2.0.pow(exp.toDouble())).toLong()
            )
            lockoutDurationMillis = delaySec * 1_000L
            now + lockoutDurationMillis
        }

        val prevSeq = maxOf(current.sequence, highestSequenceByVault[vaultId] ?: 0L)
        val prevGen = maxOf(current.keyGen, vaultSealer.getMaxRateLimitKeyGen(vaultId) ?: 0L)
        val nextState = RateLimitState(
            vaultId = vaultId,
            prevSequence = prevSeq,
            prevKeyGen = prevGen,
            sequence = prevSeq + 1L,
            keyGen = prevGen + 1L,
            failedAttempts = attempts,
            lockoutDurationMillis = lockoutDurationMillis,
            lockoutStartMonotonicMillis = if (lockoutDurationMillis > 0L) now else 0L,
            lockoutUntilMonotonicMillis = lockoutUntil,
            lockoutBootId = currentBootId
        )

        // Update in-memory state and dirty-persistence gate BEFORE attempting disk/KeyStore writes
        pendingUnpersistedByBucket[vaultId] = nextState
        highestSequenceByVault[vaultId] = nextState.sequence
        rateLimitStateFlow.value = nextState

        // Execute two-phase ratchet; if storage fails, pendingUnpersistedByBucket[vaultId] remains set
        // and blocks any subsequent authentication guess until persisted.
        runCatching {
            executeRateLimitRatchetLocked(
                bucketId = vaultId,
                isForeign = false,
                nextState = nextState
            )
        }
        return lockoutDurationMillis
    }

    private suspend fun resetAuthFailuresLocked(vaultId: String) {
        val current = loadOrHealRateLimitStateLocked()
        val prevSeq = maxOf(current.sequence, highestSequenceByVault[vaultId] ?: 0L)
        val prevGen = maxOf(current.keyGen, vaultSealer.getMaxRateLimitKeyGen(vaultId) ?: 0L)
        val resetState = RateLimitState(
            vaultId = vaultId,
            prevSequence = prevSeq,
            prevKeyGen = prevGen,
            sequence = prevSeq + 1L,
            keyGen = prevGen + 1L,
            failedAttempts = 0,
            lockoutDurationMillis = 0L,
            lockoutStartMonotonicMillis = 0L,
            lockoutUntilMonotonicMillis = 0L,
            lockoutBootId = currentBootId
        )

        pendingUnpersistedByBucket[vaultId] = resetState
        highestSequenceByVault[vaultId] = resetState.sequence
        executeRateLimitRatchetLocked(
            bucketId = vaultId,
            isForeign = false,
            nextState = resetState
        )
        rateLimitStateFlow.value = resetState
    }

    private suspend fun recordForeignAuthFailureLocked(tokenDigest: String): Long {
        // Foreign-salt CK2 failure NEVER locks the active local vault session or mutates local failedAttempts
        val currentForeign = try {
            loadOrHealForeignRateLimitStateLocked()
        } catch (_: Throwable) {
            foreignRateLimitStateFlow.value
        }
        val prefs = dataStore.data.first()
        val identity = resolveOrInitializeForeignIdentityLocked(prefs)
        val foreignBucketId = identity.bucketId

        val now = clockMillis()
        // The failure goes to this token's entry; a token without one gets one only while the map has room, otherwise it
        // shares the overflow entry. Entries are never evicted: eviction would let a flood of other tokens erase a target's.
        val priorFailures = effectiveForeignFailures(currentForeign)
        val failureKey = if (tokenDigest.isNotEmpty() &&
            (priorFailures.containsKey(tokenDigest) ||
                priorFailures.keys.count { it != FOREIGN_FAILURE_OVERFLOW_KEY } < FOREIGN_FAILURE_ENTRY_CAP)
        ) {
            tokenDigest
        } else {
            FOREIGN_FAILURE_OVERFLOW_KEY
        }
        val nextFailures = priorFailures + (failureKey to ((priorFailures[failureKey] ?: 0) + 1))
        // The total is the sum of the entries, so the two cannot disagree.
        val attempts = nextFailures.values.sum().coerceAtLeast(1)
        var lockoutDurationMillis = 0L
        val lockoutUntil = if (attempts <= FREE_AUTH_ATTEMPTS) {
            0L
        } else {
            val exp = (attempts - 3).coerceAtMost(10)
            val delaySec = min(
                MAX_LOCKOUT_SECONDS,
                (BASE_LOCKOUT_SECONDS * 2.0.pow(exp.toDouble())).toLong()
            )
            lockoutDurationMillis = delaySec * 1_000L
            now + lockoutDurationMillis
        }

        val prevSeq = maxOf(currentForeign.sequence, highestSequenceByVault[foreignBucketId] ?: 0L)
        val prevGen = maxOf(currentForeign.keyGen, vaultSealer.getMaxRateLimitKeyGen(foreignBucketId) ?: 0L)
        val nextForeign = RateLimitState(
            vaultId = foreignBucketId,
            prevSequence = prevSeq,
            prevKeyGen = prevGen,
            sequence = prevSeq + 1L,
            keyGen = prevGen + 1L,
            failedAttempts = attempts,
            lockoutDurationMillis = lockoutDurationMillis,
            lockoutStartMonotonicMillis = if (lockoutDurationMillis > 0L) now else 0L,
            lockoutUntilMonotonicMillis = lockoutUntil,
            lockoutBootId = currentBootId,
            foreignFailures = nextFailures
        )

        pendingUnpersistedByBucket[foreignBucketId] = nextForeign
        highestSequenceByVault[foreignBucketId] = nextForeign.sequence
        foreignRateLimitStateFlow.value = nextForeign

        runCatching {
            executeRateLimitRatchetLocked(
                bucketId = foreignBucketId,
                isForeign = true,
                nextState = nextForeign,
                installIdToPersist = identity.installId.takeIf { it.isNotEmpty() }
            )
        }
        return lockoutDurationMillis
    }

    /**
     * A successful decrypt of the token whose envelope digest is [tokenDigest] clears THAT token's failures and nothing
     * else. A token without an entry, an empty digest and the overflow entry change nothing. The lockout timing is zeroed
     * because a success is only reachable once no cooldown is running; escalation is driven by the remaining total.
     */
    private suspend fun resetForeignAuthFailuresLocked(tokenDigest: String) {
        val currentForeign = loadOrHealForeignRateLimitStateLocked()
        val priorFailures = effectiveForeignFailures(currentForeign)
        if (tokenDigest.isEmpty() || (priorFailures[tokenDigest] ?: 0) == 0) return
        val remainingFailures = priorFailures - tokenDigest
        val prefs = dataStore.data.first()
        val identity = resolveOrInitializeForeignIdentityLocked(prefs)
        val foreignBucketId = identity.bucketId
        val prevSeq = maxOf(currentForeign.sequence, highestSequenceByVault[foreignBucketId] ?: 0L)
        val prevGen = maxOf(currentForeign.keyGen, vaultSealer.getMaxRateLimitKeyGen(foreignBucketId) ?: 0L)
        val resetForeign = RateLimitState(
            vaultId = foreignBucketId,
            prevSequence = prevSeq,
            prevKeyGen = prevGen,
            sequence = prevSeq + 1L,
            keyGen = prevGen + 1L,
            failedAttempts = remainingFailures.values.sum(),
            lockoutDurationMillis = 0L,
            lockoutStartMonotonicMillis = 0L,
            lockoutUntilMonotonicMillis = 0L,
            lockoutBootId = currentBootId,
            foreignFailures = remainingFailures
        )

        pendingUnpersistedByBucket[foreignBucketId] = resetForeign
        highestSequenceByVault[foreignBucketId] = resetForeign.sequence
        executeRateLimitRatchetLocked(
            bucketId = foreignBucketId,
            isForeign = true,
            nextState = resetForeign,
            installIdToPersist = identity.installId.takeIf { it.isNotEmpty() }
        )
        foreignRateLimitStateFlow.value = resetForeign
    }

    /**
     * Executes the crash-safe two-phase hardware KeyStore & dual-store ratchet:
     * 1. Prepares the next key generation in AndroidKeyStore without deleting previous generations.
     * 2. Seals both DataStore and Anchor payloads with explicit (bucketId, keyGen) and authenticated
     *    predecessor metadata (prevSequence, prevKeyGen).
     * 3. Writes the self-authenticating journal to anchorSharedPreferences and verifies commit() == true.
     *    (Never deletes nextKeyGen on uncertain commit failure.)
     * 4. Commits the DataStore update.
     * 5. Promotes the anchor and removes the journal in anchorSharedPreferences, verifying commit() == true
     *    and read-back integrity.
     * 6. Retires strictly older (< nextState.keyGen) KeyStore keys and clears the in-memory dirty gate.
     */
    private suspend fun executeRateLimitRatchetLocked(
        bucketId: String,
        isForeign: Boolean,
        nextState: RateLimitState,
        installIdToPersist: String? = null
    ) {
        pendingUnpersistedByBucket[bucketId] = nextState
        highestSequenceByVault[bucketId] = maxOf(highestSequenceByVault[bucketId] ?: 0L, nextState.sequence)

        // Phase 1: Stage next KeyStore generation (keeping previous generation intact)
        vaultSealer.prepareRateLimitKey(bucketId, nextState.keyGen)
        if (!installIdToPersist.isNullOrEmpty()) {
            vaultSealer.ensureForeignInstallMarker(installIdToPersist)
        }

        val sealedDs = sealRateLimitBlob(bucketId, nextState, isAnchor = false)
        val sealedAnchor = sealRateLimitBlob(bucketId, nextState, isAnchor = true)

        writeJournalChecked(bucketId, nextState, sealedDs, sealedAnchor, installIdToPersist)

        // Phase 2: Commit DataStore
        dataStore.edit { mutablePrefs ->
            if (!installIdToPersist.isNullOrEmpty()) {
                mutablePrefs[KEY_FOREIGN_INSTALL_ID] = installIdToPersist
            }
            if (isForeign) {
                writeSealedForeignRateLimit(mutablePrefs, nextState.keyGen, sealedDs)
            } else {
                mutablePrefs.remove(LEGACY_KEY_FAILED_ATTEMPTS)
                mutablePrefs.remove(LEGACY_KEY_LOCKOUT_UNTIL)
                writeSealedRateLimit(mutablePrefs, nextState.keyGen, sealedDs)
            }
        }

        // Promote anchor and remove staged journal with checked commit()
        promoteAnchorAndClearJournalChecked(bucketId, nextState.keyGen, sealedAnchor, installIdToPersist)

        // Phase 3: Retire older KeyStore generations (< nextState.keyGen)
        vaultSealer.retireOlderRateLimitKeys(bucketId, keepMinKeyGen = nextState.keyGen)
        pendingUnpersistedByBucket.remove(bucketId, nextState)
    }

    private suspend fun completeRollForwardLocked(
        bucketId: String,
        isForeign: Boolean,
        journal: StagedJournalEntry,
        needsDataStoreWrite: Boolean,
        installIdToPersist: String? = null
    ): RateLimitState {
        val targetState = journal.state
        pendingUnpersistedByBucket[bucketId] = targetState
        highestSequenceByVault[bucketId] = maxOf(highestSequenceByVault[bucketId] ?: 0L, targetState.sequence)

        if (needsDataStoreWrite || !installIdToPersist.isNullOrEmpty()) {
            dataStore.edit { mutablePrefs ->
                if (!installIdToPersist.isNullOrEmpty()) {
                    mutablePrefs[KEY_FOREIGN_INSTALL_ID] = installIdToPersist
                }
                if (isForeign) {
                    writeSealedForeignRateLimit(mutablePrefs, targetState.keyGen, journal.dsIvB64 to journal.dsBlobB64)
                } else {
                    mutablePrefs.remove(LEGACY_KEY_FAILED_ATTEMPTS)
                    mutablePrefs.remove(LEGACY_KEY_LOCKOUT_UNTIL)
                    writeSealedRateLimit(mutablePrefs, targetState.keyGen, journal.dsIvB64 to journal.dsBlobB64)
                }
            }
        }

        promoteAnchorAndClearJournalChecked(
            bucketId = bucketId,
            keyGen = targetState.keyGen,
            sealedAnchor = journal.anchorIvB64 to journal.anchorBlobB64,
            installIdToPersist = installIdToPersist
        )
        vaultSealer.retireOlderRateLimitKeys(bucketId, keepMinKeyGen = targetState.keyGen)
        pendingUnpersistedByBucket.remove(bucketId, targetState)
        return targetState
    }

    private suspend fun flushAllPendingUnpersistedStatesLocked() {
        val snapshot = ArrayList(pendingUnpersistedByBucket.entries)
        for ((bucketId, pendingState) in snapshot) {
            flushPendingBucketLocked(bucketId, pendingState)
        }
    }

    private suspend fun flushPendingBucketLocked(bucketId: String, pendingState: RateLimitState) {
        val isForeign = isForeignBucket(bucketId)
        val installId = if (bucketId.startsWith(UNCONFIGURED_FOREIGN_PREFIX)) {
            bucketId.removePrefix(UNCONFIGURED_FOREIGN_PREFIX).takeIf { DURABLE_INSTALL_ID_REGEX.matches(it) }
        } else {
            null
        }

        // First check whether a previous attempt whose commit() returned false actually landed on disk
        val prefs = dataStore.data.first()
        val dsStored = if (isForeign) {
            val iv = prefs[KEY_FOREIGN_RATE_LIMIT_IV]
            val blob = prefs[KEY_FOREIGN_RATE_LIMIT_BLOB]
            if (!iv.isNullOrEmpty() && !blob.isNullOrEmpty()) iv to blob else null
        } else {
            val iv = prefs[KEY_RATE_LIMIT_IV]
            val blob = prefs[KEY_RATE_LIMIT_BLOB]
            if (!iv.isNullOrEmpty() && !blob.isNullOrEmpty()) iv to blob else null
        }

        val journalRes = readAndUnsealJournal(bucketId)
        if (journalRes is JournalReadResult.Valid && journalRes.entry.state == pendingState) {
            val dsUnsealed = dsStored?.let { (storedIv, storedBlob) ->
                parseVersionedIv(storedIv)?.let { (gen, rawIv) ->
                    unsealRateLimitFromPair(bucketId, gen, rawIv, storedBlob, isAnchor = false)
                }
            }
            completeRollForwardLocked(
                bucketId = bucketId,
                isForeign = isForeign,
                journal = journalRes.entry,
                needsDataStoreWrite = (dsUnsealed != pendingState),
                installIdToPersist = installId
            )
            return
        }

        val ancUnsealed = readAndUnsealAnchor(bucketId)
        val dsUnsealed = dsStored?.let { (storedIv, storedBlob) ->
            parseVersionedIv(storedIv)?.let { (gen, rawIv) ->
                unsealRateLimitFromPair(bucketId, gen, rawIv, storedBlob, isAnchor = false)
            }
        }
        if (dsUnsealed == pendingState && ancUnsealed == pendingState) {
            if (journalRes !is JournalReadResult.Absent) {
                val cleared = anchorSharedPreferences.edit()
                    .remove(JOURNAL_KEY_PREFIX + bucketId)
                    .commit()
                if (!cleared) {
                    throw IOException("Failed to clear completed rate-limit journal for $bucketId")
                }
                if (anchorSharedPreferences.contains(JOURNAL_KEY_PREFIX + bucketId)) {
                    throw IOException("Rate-limit journal still present after clearing for $bucketId")
                }
            }
            vaultSealer.retireOlderRateLimitKeys(bucketId, keepMinKeyGen = pendingState.keyGen)
            pendingUnpersistedByBucket.remove(bucketId, pendingState)
            return
        }

        // Otherwise retry the full two-phase ratchet for pendingState
        executeRateLimitRatchetLocked(
            bucketId = bucketId,
            isForeign = isForeign,
            nextState = pendingState,
            installIdToPersist = installId
        )
    }

    private suspend fun forceHealLocalRateLimitLocked(): RateLimitState {
        val prefs = dataStore.data.first()
        val vaultId = prefs[KEY_VAULT_ID].orEmpty().ifEmpty { TAMPERED_FALLBACK_VAULT_ID }
        val now = clockMillis()
        val prevSeq = highestSequenceByVault[vaultId] ?: 0L
        val prevGen = vaultSealer.getMaxRateLimitKeyGen(vaultId) ?: 0L
        val healed = RateLimitState(
            vaultId = vaultId,
            prevSequence = prevSeq,
            prevKeyGen = prevGen,
            sequence = prevSeq + 1L,
            keyGen = prevGen + 1L,
            failedAttempts = 10,
            lockoutDurationMillis = MAX_LOCKOUT_MILLIS,
            lockoutStartMonotonicMillis = now,
            lockoutUntilMonotonicMillis = now + MAX_LOCKOUT_MILLIS,
            lockoutBootId = currentBootId
        )
        pendingUnpersistedByBucket[vaultId] = healed
        highestSequenceByVault[vaultId] = healed.sequence
        rateLimitStateFlow.value = healed
        runCatching {
            executeRateLimitRatchetLocked(
                bucketId = vaultId,
                isForeign = false,
                nextState = healed
            )
        }
        return healed
    }

    private suspend fun loadOrHealRateLimitStateLocked(): RateLimitState {
        flushAllPendingUnpersistedStatesLocked()
        val prefs = dataStore.data.first()
        val evaluation = evaluateLocalRateLimitState(prefs)
        return when (evaluation) {
            is BucketEvaluation.Clean -> {
                val state = evaluation.state
                if (state.vaultId.isNotEmpty()) {
                    highestSequenceByVault[state.vaultId] = state.sequence
                    if (evaluation.needsKeyRetirement) {
                        vaultSealer.retireOlderRateLimitKeys(state.vaultId, keepMinKeyGen = state.keyGen)
                    }
                }
                state
            }
            is BucketEvaluation.RollForward -> {
                val rolled = completeRollForwardLocked(
                    bucketId = evaluation.journal.bucketId,
                    isForeign = false,
                    journal = evaluation.journal,
                    needsDataStoreWrite = evaluation.needsDataStoreWrite
                )
                highestSequenceByVault[rolled.vaultId] = rolled.sequence
                rolled
            }
            is BucketEvaluation.NeedsHeal -> {
                val healed = evaluation.healedState
                val vid = healed.vaultId.ifEmpty { TAMPERED_FALLBACK_VAULT_ID }
                pendingUnpersistedByBucket[vid] = healed
                highestSequenceByVault[vid] = healed.sequence
                rateLimitStateFlow.value = healed
                runCatching {
                    executeRateLimitRatchetLocked(
                        bucketId = vid,
                        isForeign = false,
                        nextState = healed
                    )
                }
                healed
            }
        }
    }

    private suspend fun loadOrHealForeignRateLimitStateLocked(): RateLimitState {
        flushAllPendingUnpersistedStatesLocked()
        var prefs = dataStore.data.first()
        val identity = resolveOrInitializeForeignIdentityLocked(prefs)
        if (identity.installId.isNotEmpty()) {
            // The installation marker must exist even before the first failed CK2 attempt.
            // Never authenticate using an unmarked, RAM-only installation identity.
            vaultSealer.ensureForeignInstallMarker(identity.installId)
        }
        if (prefs[KEY_VAULT_ID].isNullOrEmpty() && !identity.isTampered) {
            migrateLegacyUnconfiguredForeignRecordsIfNeededLocked(prefs, identity)
            prefs = dataStore.data.first()
        }

        val evaluation = evaluateForeignRateLimitState(prefs, identity)
        return when (evaluation) {
            is BucketEvaluation.Clean -> {
                val state = evaluation.state
                highestSequenceByVault[identity.bucketId] = state.sequence
                if (evaluation.needsKeyRetirement) {
                    vaultSealer.retireOlderRateLimitKeys(identity.bucketId, keepMinKeyGen = state.keyGen)
                }
                state
            }
            is BucketEvaluation.RollForward -> {
                val rolled = completeRollForwardLocked(
                    bucketId = identity.bucketId,
                    isForeign = true,
                    journal = evaluation.journal,
                    needsDataStoreWrite = evaluation.needsDataStoreWrite,
                    installIdToPersist = identity.installId.takeIf { it.isNotEmpty() }
                )
                highestSequenceByVault[identity.bucketId] = rolled.sequence
                rolled
            }
            is BucketEvaluation.NeedsHeal -> {
                val healed = evaluation.healedState
                pendingUnpersistedByBucket[identity.bucketId] = healed
                highestSequenceByVault[identity.bucketId] = healed.sequence
                foreignRateLimitStateFlow.value = healed
                if (identity.installId.isNotEmpty()) {
                    runCatching {
                        anchorSharedPreferences.edit()
                            .putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, identity.installId)
                            .commit()
                    }
                }
                runCatching {
                    executeRateLimitRatchetLocked(
                        bucketId = identity.bucketId,
                        isForeign = true,
                        nextState = healed,
                        installIdToPersist = identity.installId.takeIf { it.isNotEmpty() }
                    )
                }
                healed
            }
        }
    }

    // =========================================================================================
    // FINDING A5: UNCONFIGURED FOREIGN INSTALLATION IDENTITY & MULTI-LEGACY MIGRATION
    // =========================================================================================

    private suspend fun resolveOrInitializeForeignIdentityLocked(prefs: Preferences): ForeignIdentityResolution {
        val vid = prefs[KEY_VAULT_ID].orEmpty()
        if (vid.isNotEmpty()) {
            return ForeignIdentityResolution(
                bucketId = "${FOREIGN_BUCKET_ID}_$vid",
                installId = "",
                isTampered = false
            )
        }

        val dsId = prefs[KEY_FOREIGN_INSTALL_ID].orEmpty()
        val ancId = anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null).orEmpty()

        val ksBuckets = vaultSealer.listRateLimitBuckets()
        val ksDurableIds = ksBuckets
            .filter { it.startsWith(UNCONFIGURED_FOREIGN_PREFIX) }
            .map { it.removePrefix(UNCONFIGURED_FOREIGN_PREFIX) }
            .filter { DURABLE_INSTALL_ID_REGEX.matches(it) }
            .toSet() + vaultSealer.getRegisteredForeignInstallIds().filter { DURABLE_INSTALL_ID_REGEX.matches(it) }

        // Check for orphaned KeyStore unconfigured bucket whose anchor was erased from anchorSharedPreferences (Checklist #1)
        val orphanedKsIds = ksDurableIds.filter { id ->
            val bId = "$UNCONFIGURED_FOREIGN_PREFIX$id"
            vaultSealer.getMaxRateLimitKeyGen(bId) != null &&
                anchorSharedPreferences.getString(ANCHOR_KEY_PREFIX + bId, null) == null &&
                anchorSharedPreferences.getString(JOURNAL_KEY_PREFIX + bId, null) == null
        }

        if (dsId.isNotEmpty() && ancId.isNotEmpty()) {
            if (dsId != ancId || !DURABLE_INSTALL_ID_REGEX.matches(dsId)) {
                val targetId = when {
                    DURABLE_INSTALL_ID_REGEX.matches(ancId) -> ancId
                    DURABLE_INSTALL_ID_REGEX.matches(dsId) -> dsId
                    else -> generateVaultId()
                }
                cachedForeignInstallId = targetId
                return ForeignIdentityResolution(
                    bucketId = "$UNCONFIGURED_FOREIGN_PREFIX$targetId",
                    installId = targetId,
                    isTampered = true
                )
            }
            val currentBucket = "$UNCONFIGURED_FOREIGN_PREFIX$dsId"
            if (vaultSealer.getMaxRateLimitKeyGen(currentBucket) == null && orphanedKsIds.isNotEmpty() && dsId !in orphanedKsIds) {
                val recoveredId = orphanedKsIds.first()
                cachedForeignInstallId = recoveredId
                return ForeignIdentityResolution(
                    bucketId = "$UNCONFIGURED_FOREIGN_PREFIX$recoveredId",
                    installId = recoveredId,
                    isTampered = true
                )
            }
            cachedForeignInstallId = dsId
            return ForeignIdentityResolution(
                bucketId = currentBucket,
                installId = dsId,
                isTampered = false
            )
        }

        if (dsId.isNotEmpty() || ancId.isNotEmpty()) {
            val surviving = dsId.ifEmpty { ancId }
            if (!DURABLE_INSTALL_ID_REGEX.matches(surviving)) {
                val newId = generateVaultId()
                cachedForeignInstallId = newId
                return ForeignIdentityResolution(
                    bucketId = "$UNCONFIGURED_FOREIGN_PREFIX$newId",
                    installId = newId,
                    isTampered = true
                )
            }
            cachedForeignInstallId = surviving
            // If only one store has the installId, check whether the missing store can be safely synchronized
            if (dsId.isEmpty()) {
                // Synchronize even when DataStore is entirely empty; a missing foreign state is
                // still evaluated separately and fails closed if a previous generation existed.
                dataStore.edit { it[KEY_FOREIGN_INSTALL_ID] = surviving }
            }
            if (ancId.isEmpty()) {
                val committed = anchorSharedPreferences.edit()
                    .putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, surviving).commit()
                if (!committed || anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null) != surviving) {
                    throw IOException("Failed to persist foreign installation ID to anchorPrefs")
                }
            }
            return ForeignIdentityResolution(
                bucketId = "$UNCONFIGURED_FOREIGN_PREFIX$surviving",
                installId = surviving,
                isTampered = false
            )
        }

        // Both dsId and ancId are empty:
        // 1. Check if both stores were erased after rate-limit keys were created in AndroidKeyStore (Checklist #1)
        if (orphanedKsIds.isNotEmpty()) {
            val recoveredId = orphanedKsIds.first()
            cachedForeignInstallId = recoveredId
            return ForeignIdentityResolution(
                bucketId = "$UNCONFIGURED_FOREIGN_PREFIX$recoveredId",
                installId = recoveredId,
                isTampered = true
            )
        }

        // 2. Check if an anchor_foreign_ck2_bucket_unconfigured_<32-hex> exists even though ANCHOR_FOREIGN_INSTALL_ID_KEY was removed
        val existingDurableAnchorIds = anchorSharedPreferences.all.keys
            .filter { it.startsWith("$ANCHOR_KEY_PREFIX$UNCONFIGURED_FOREIGN_PREFIX") }
            .map { it.removePrefix("$ANCHOR_KEY_PREFIX$UNCONFIGURED_FOREIGN_PREFIX") }
            .filter { DURABLE_INSTALL_ID_REGEX.matches(it) }
        if (existingDurableAnchorIds.isNotEmpty()) {
            val recoveredId = existingDurableAnchorIds.first()
            cachedForeignInstallId = recoveredId
            return ForeignIdentityResolution(
                bucketId = "$UNCONFIGURED_FOREIGN_PREFIX$recoveredId",
                installId = recoveredId,
                isTampered = false
            )
        }

        // 3. Recover a sole KeyStore marker even when no rate-limit generation was used yet.
        // A marker alone is not evidence of failed guesses, so it does not trigger a lockout.
        val markerInstallId = ksDurableIds.singleOrNull()

        // 4. Reuse a recoverable ID, a cached ID, or generate a fresh 128-bit installation ID.
        val newInstallId = cachedForeignInstallId?.takeIf { DURABLE_INSTALL_ID_REGEX.matches(it) }
            ?: markerInstallId
            ?: generateVaultId().also { cachedForeignInstallId = it }

        // Fail safely rather than allowing foreign guesses under a RAM-only identity.
        val committed = anchorSharedPreferences.edit()
            .putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, newInstallId)
            .commit()
        if (!committed || anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null) != newInstallId) {
            throw IOException("Failed to persist new foreign installation ID to anchorPrefs")
        }
        dataStore.edit { it[KEY_FOREIGN_INSTALL_ID] = newInstallId }
        cachedForeignInstallId = newInstallId

        return ForeignIdentityResolution(
            bucketId = "$UNCONFIGURED_FOREIGN_PREFIX$newInstallId",
            installId = newInstallId,
            isTampered = false
        )
    }

    /**
     * Discovers and migrates any legacy "foreign_ck2_bucket_unconfigured_<identityHash>" records
     * into the durable installation bucket via the crash-safe two-phase ratchet.
     * Supports multiple legacy bucket IDs, partial/interrupted migrations, and tamper detection.
     */
    private suspend fun migrateLegacyUnconfiguredForeignRecordsIfNeededLocked(
        prefs: Preferences,
        identity: ForeignIdentityResolution
    ) {
        val targetBucketId = identity.bucketId
        val installId = identity.installId
        if (installId.isEmpty()) return

        val legacyAnchorBuckets = anchorSharedPreferences.all.keys
            .filter { it.startsWith("$ANCHOR_KEY_PREFIX$UNCONFIGURED_FOREIGN_PREFIX") }
            .map { it.removePrefix(ANCHOR_KEY_PREFIX) }
            .filter { bucket ->
                val suffix = bucket.removePrefix(UNCONFIGURED_FOREIGN_PREFIX)
                bucket != targetBucketId && !DURABLE_INSTALL_ID_REGEX.matches(suffix)
            }
            .toSet()

        val legacyKsBuckets = vaultSealer.listRateLimitBuckets()
            .filter { it.startsWith(UNCONFIGURED_FOREIGN_PREFIX) }
            .filter { bucket ->
                val suffix = bucket.removePrefix(UNCONFIGURED_FOREIGN_PREFIX)
                bucket != targetBucketId && !DURABLE_INSTALL_ID_REGEX.matches(suffix)
            }
            .toSet()

        val dsForeignIv = prefs[KEY_FOREIGN_RATE_LIMIT_IV]
        val dsForeignBlob = prefs[KEY_FOREIGN_RATE_LIMIT_BLOB]
        val dsHasLegacyV2Blob = !dsForeignIv.isNullOrEmpty() &&
            !dsForeignBlob.isNullOrEmpty() &&
            (parseVersionedIv(dsForeignIv)?.first == 0L)

        val candidateLegacyBuckets = (legacyAnchorBuckets + legacyKsBuckets).toMutableSet()
        if (dsHasLegacyV2Blob) {
            candidateLegacyBuckets.add("${UNCONFIGURED_FOREIGN_PREFIX}${System.identityHashCode(dataStore)}")
        }

        if (candidateLegacyBuckets.isEmpty() && !dsHasLegacyV2Blob) {
            return
        }

        // Check if targetBucketId was ALREADY migrated (e.g. crash occurred after target ratchet, before legacy cleanup)
        val targetMaxGen = vaultSealer.getMaxRateLimitKeyGen(targetBucketId)
        val targetAnchor = readAndUnsealAnchor(targetBucketId)
        val targetJournal = readAndUnsealJournal(targetBucketId)
        if ((targetMaxGen != null && targetMaxGen >= 1L) &&
            (targetAnchor != null || targetJournal is JournalReadResult.Valid)
        ) {
            if (targetJournal is JournalReadResult.Valid) {
                completeRollForwardLocked(
                    bucketId = targetBucketId,
                    isForeign = true,
                    journal = targetJournal.entry,
                    needsDataStoreWrite = true,
                    installIdToPersist = installId
                )
            }
            cleanupLegacyUnconfiguredBuckets(candidateLegacyBuckets)
            return
        }

        // Evaluate all discovered legacy records
        var legacyTampered = false
        val validLegacyStates = mutableListOf<RateLimitState>()

        for (legacyBucket in candidateLegacyBuckets) {
            val hasAnchorInPrefs = anchorSharedPreferences.contains(ANCHOR_KEY_PREFIX + legacyBucket)
            val hasKeyInKs = vaultSealer.getMaxRateLimitKeyGen(legacyBucket) != null
            val unsealedAnchor = if (hasAnchorInPrefs) readAndUnsealAnchor(legacyBucket) else null

            if (hasAnchorInPrefs && (unsealedAnchor == null || unsealedAnchor.vaultId != legacyBucket)) {
                legacyTampered = true
            } else if (!hasAnchorInPrefs && hasKeyInKs) {
                // Legacy key exists in KeyStore, but its anchor was stripped
                legacyTampered = true
            } else if (unsealedAnchor != null) {
                validLegacyStates.add(unsealedAnchor)
            }
        }

        var matchedDsLegacyState: RateLimitState? = null
        if (dsHasLegacyV2Blob) {
            val nonNullIv = dsForeignIv.orEmpty()
            val nonNullBlob = dsForeignBlob.orEmpty()
            val rawIv = parseVersionedIv(nonNullIv)?.second ?: nonNullIv
            for (legacyBucket in candidateLegacyBuckets) {
                val candidate = unsealRateLimitFromPair(
                    bucketId = legacyBucket,
                    keyGen = 0L,
                    ivB64 = rawIv,
                    blobB64 = nonNullBlob,
                    isAnchor = false
                )
                if (candidate != null && candidate.vaultId == legacyBucket) {
                    matchedDsLegacyState = candidate
                    break
                }
            }
            if (matchedDsLegacyState == null) {
                legacyTampered = true
            } else {
                val matchingAnchor = validLegacyStates.firstOrNull { it.vaultId == matchedDsLegacyState.vaultId }
                if (matchingAnchor == null ||
                    matchingAnchor.sequence != matchedDsLegacyState.sequence ||
                    matchingAnchor.failedAttempts != matchedDsLegacyState.failedAttempts
                ) {
                    legacyTampered = true
                }
            }
        } else if (candidateLegacyBuckets.isNotEmpty() && !dsHasLegacyV2Blob) {
            // Legacy anchor/key exists, but DataStore foreign blob is missing
            legacyTampered = true
        }

        val now = clockMillis()
        val bestLegacy = validLegacyStates.maxWithOrNull(
            compareBy<RateLimitState> { it.sequence }.thenBy { it.failedAttempts }
        ) ?: matchedDsLegacyState

        val migratedState = if (legacyTampered || bestLegacy == null) {
            val maxAttempts = maxOf(
                10,
                (bestLegacy?.failedAttempts ?: 0) + 1,
                (matchedDsLegacyState?.failedAttempts ?: 0) + 1
            )
            RateLimitState(
                vaultId = targetBucketId,
                prevSequence = 0L,
                prevKeyGen = 0L,
                // Migration changes bucket identity; the first authenticated transition
                // in this new bucket is always 0 -> 1, regardless of legacy sequence.
                sequence = 1L,
                keyGen = 1L,
                failedAttempts = maxAttempts,
                lockoutDurationMillis = MAX_LOCKOUT_MILLIS,
                lockoutStartMonotonicMillis = now,
                lockoutUntilMonotonicMillis = now + MAX_LOCKOUT_MILLIS,
                lockoutBootId = currentBootId,
                foreignFailures = mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to maxAttempts)
            )
        } else {
            bestLegacy.copy(
                vaultId = targetBucketId,
                prevSequence = 0L,
                prevKeyGen = 0L,
                sequence = 1L,
                keyGen = 1L,
                lockoutBootId = bestLegacy.lockoutBootId.ifEmpty { currentBootId },
                foreignFailures = effectiveForeignFailures(bestLegacy)
            )
        }

        // Persist installId to anchorSharedPreferences before ratcheting migrated state if not already present
        if (anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null) != installId) {
            val idCommitted = anchorSharedPreferences.edit()
                .putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, installId)
                .commit()
            if (!idCommitted) {
                throw IOException("Failed to commit foreign installation ID during legacy migration")
            }
        }

        executeRateLimitRatchetLocked(
            bucketId = targetBucketId,
            isForeign = true,
            nextState = migratedState,
            installIdToPersist = installId
        )

        // Only after durable bucket ratchet commits to both stores, clean up legacy anchors & keys
        cleanupLegacyUnconfiguredBuckets(candidateLegacyBuckets)
    }

    private fun cleanupLegacyUnconfiguredBuckets(legacyBuckets: Set<String>) {
        if (legacyBuckets.isEmpty()) return
        val editor = anchorSharedPreferences.edit()
        for (legacyBucket in legacyBuckets) {
            editor.remove(ANCHOR_KEY_PREFIX + legacyBucket)
            editor.remove(JOURNAL_KEY_PREFIX + legacyBucket)
        }
        editor.commit()
        for (legacyBucket in legacyBuckets) {
            vaultSealer.deleteRateLimitBucketKeys(legacyBucket)
            highestSequenceByVault.remove(legacyBucket)
            pendingUnpersistedByBucket.remove(legacyBucket)
        }
    }

    // =========================================================================================
    // FINDING A6: 8-CASE RECOVERY, ROLL-FORWARD & FAIL-CLOSED EVALUATOR
    // =========================================================================================

    private fun evaluateLocalRateLimitState(prefs: Preferences): BucketEvaluation {
        val schema = prefs[KEY_BLOB_SCHEMA] ?: 0
        val vaultId = prefs[KEY_VAULT_ID].orEmpty()

        if (!hasConfiguredVaultMaterial(prefs)) {
            // Check Case 7 (Dual-File Erasure of a local vault):
            // If DataStore has no vault material, any surviving local-vault ratchet in
            // AndroidKeyStore is evidence of prior state. Erasing JUST DataStore must not
            // bypass this check, even if the surviving anchor has zero failed attempts.
            val orphanedLocalBuckets = vaultSealer.listRateLimitBuckets().filter { bId ->
                !bId.startsWith(FOREIGN_BUCKET_ID) && bId.isNotEmpty()
            }
            for (bId in orphanedLocalBuckets) {
                if (vaultSealer.getMaxRateLimitKeyGen(bId) == null) continue
                val dsIv = prefs[KEY_RATE_LIMIT_IV]
                val dsBlob = prefs[KEY_RATE_LIMIT_BLOB]
                val evaluation = evaluateBucketState(
                    bucketId = bId,
                    dsStored = if (!dsIv.isNullOrEmpty() && !dsBlob.isNullOrEmpty()) dsIv to dsBlob else null,
                    explicitDsKeyGen = prefs[KEY_RATE_LIMIT_KEY_GEN],
                    requireNonEmpty = true
                )
                // A previously persisted tamper-heal is allowed to count down normally;
                // otherwise a lost vault envelope remains evidence of tampering.
                if (evaluation is BucketEvaluation.Clean &&
                    evaluation.state.failedAttempts >= 10 &&
                    evaluation.state.lockoutDurationMillis == MAX_LOCKOUT_MILLIS
                ) return evaluation
                if (evaluation is BucketEvaluation.RollForward &&
                    evaluation.journal.state.failedAttempts >= 10 &&
                    evaluation.journal.state.lockoutDurationMillis == MAX_LOCKOUT_MILLIS
                ) return evaluation
                if (evaluation is BucketEvaluation.NeedsHeal) return evaluation
                return buildHealedEvaluation(
                    bucketId = bId,
                    dsState = (evaluation as? BucketEvaluation.Clean)?.state,
                    anchorState = readAndUnsealAnchor(bId),
                    journalState = (evaluation as? BucketEvaluation.RollForward)?.journal?.state
                )
            }
            return BucketEvaluation.Clean(RateLimitState())
        }

        val effectiveVaultId = vaultId.ifEmpty { TAMPERED_FALLBACK_VAULT_ID }
        if (schema != VAULT_BLOB_VERSION || vaultId.isEmpty()) {
            return buildHealedEvaluation(
                bucketId = effectiveVaultId,
                dsState = null,
                anchorState = readAndUnsealAnchor(effectiveVaultId),
                journalState = null
            )
        }

        val ivB64 = prefs[KEY_RATE_LIMIT_IV]
        val blobB64 = prefs[KEY_RATE_LIMIT_BLOB]
        val dsStored = if (!ivB64.isNullOrEmpty() && !blobB64.isNullOrEmpty()) ivB64 to blobB64 else null
        val explicitKeyGen = prefs[KEY_RATE_LIMIT_KEY_GEN]

        return evaluateBucketState(
            bucketId = effectiveVaultId,
            dsStored = dsStored,
            explicitDsKeyGen = explicitKeyGen,
            requireNonEmpty = true
        )
    }

    private fun evaluateForeignRateLimitState(
        prefs: Preferences,
        identity: ForeignIdentityResolution
    ): BucketEvaluation {
        val foreignBucketId = identity.bucketId
        val ivB64 = prefs[KEY_FOREIGN_RATE_LIMIT_IV]
        val blobB64 = prefs[KEY_FOREIGN_RATE_LIMIT_BLOB]
        val dsStored = if (!ivB64.isNullOrEmpty() && !blobB64.isNullOrEmpty()) ivB64 to blobB64 else null
        val explicitKeyGen = prefs[KEY_FOREIGN_RATE_LIMIT_KEY_GEN]

        if (identity.isTampered) {
            return buildHealedEvaluation(
                bucketId = foreignBucketId,
                dsState = null,
                anchorState = readAndUnsealAnchor(foreignBucketId),
                journalState = null
            )
        }

        return evaluateBucketState(
            bucketId = foreignBucketId,
            dsStored = dsStored,
            explicitDsKeyGen = explicitKeyGen,
            requireNonEmpty = false
        )
    }

    /**
     * Exhaustive 8-case state machine over (DataStore, anchorSharedPreferences, Journal, AndroidKeyStore):
     * - Case 1: Clean Idle (unconfigured bucket with no files, no journal, no KeyStore keys) -> Clean(default)
     * - Case 2: Clean Synced (DS == ANC at g_k, no journal, G_ks == g_k) -> Clean(g_k)
     * - Case 3: Post-Journal Crash, Pre-DS (DS == ANC at g_k, valid JRN at g_{k+1} with authenticated prev == g_k, G_ks == g_{k+1}) -> RollForward
     * - Case 4: Post-DS Crash, Pre-Anchor (DS == JRN at g_{k+1}, ANC at authenticated prev g_k, G_ks == g_{k+1}) -> RollForward
     * - Case 5: Post-Anchor Crash, Pre-Retire (DS == ANC at g_{k+1}, optional JRN at g_{k+1}, G_ks == g_{k+1} with older keys present) -> Clean / RollForward
     * - Case 6: Pre-Journal Crash OR Stripped Journal (DS == ANC at g_k, no valid JRN, G_ks > g_k) -> Fail-Closed 900,000 ms (NeedsHeal)
     * - Case 7: Dual-File Erasure (DS empty, ANC empty, JRN empty, G_ks != null) -> Fail-Closed 900,000 ms (NeedsHeal)
     * - Case 8: Tampering, Replay of Retired Key, or Predecessor Mismatch -> Fail-Closed 900,000 ms (NeedsHeal)
     */
    private fun evaluateBucketState(
        bucketId: String,
        dsStored: Pair<String, String>?,
        explicitDsKeyGen: Long?,
        requireNonEmpty: Boolean
    ): BucketEvaluation {
        val dsPresent = dsStored != null
        val anchorPresent = anchorSharedPreferences.contains(ANCHOR_KEY_PREFIX + bucketId)
        val journalRes = readAndUnsealJournal(bucketId)
        val maxKeyStoreGen = vaultSealer.getMaxRateLimitKeyGen(bucketId)
        val allKeyStoreGens = vaultSealer.getRateLimitKeyGenerations(bucketId)
        val inMemoryMinSeq = highestSequenceByVault[bucketId] ?: 0L

        val dsState: RateLimitState? = if (dsStored != null) {
            val parsedIv = parseVersionedIv(dsStored.first)
            if (parsedIv == null) {
                null
            } else {
                val (ivGen, rawIvB64) = parsedIv
                // If an explicit keyGen preference exists and disagrees with the IV header, a partial snapshot was replayed
                if (explicitDsKeyGen != null && ivGen > 0L && explicitDsKeyGen != ivGen) {
                    null
                } else {
                    unsealRateLimitFromPair(bucketId, ivGen, rawIvB64, dsStored.second, isAnchor = false)
                }
            }
        } else {
            null
        }

        val anchorState: RateLimitState? = if (anchorPresent) {
            readAndUnsealAnchor(bucketId)
        } else {
            null
        }

        // Corrupted journal immediately fails closed (Case 8)
        if (journalRes is JournalReadResult.Corrupted) {
            return buildHealedEvaluation(bucketId, dsState, anchorState, null)
        }

        val journalEntry = (journalRes as? JournalReadResult.Valid)?.entry

        // Case 1: Clean Idle (unconfigured bucket with zero activity)
        if (!requireNonEmpty &&
            !dsPresent &&
            !anchorPresent &&
            journalEntry == null &&
            maxKeyStoreGen == null &&
            inMemoryMinSeq == 0L
        ) {
            return BucketEvaluation.Clean(RateLimitState(vaultId = bucketId))
        }

        // Case 7: Dual-File Erasure (both DataStore and anchorPrefs empty while KeyStore has rate-limit keys or requireNonEmpty)
        if (!dsPresent && !anchorPresent && journalEntry == null) {
            return buildHealedEvaluation(bucketId, null, null, null)
        }

        // Cases 3, 4, 5: Valid Staged Journal Present -> Verify authenticated predecessor/successor linkage
        if (journalEntry != null) {
            val jState = journalEntry.state
            val jGen = jState.keyGen
            val jSeq = jState.sequence
            val pGen = jState.prevKeyGen
            val pSeq = jState.prevSequence

            val keyStoreMatchesJournal = maxKeyStoreGen != null && jGen == maxKeyStoreGen && jSeq >= inMemoryMinSeq
            if (!keyStoreMatchesJournal) {
                return buildHealedEvaluation(bucketId, dsState, anchorState, jState)
            }

            // If a corrupted blob is present in DS or ANC that cannot be unsealed at all, only allow
            // roll-forward if the journal itself is already a fail-closed tamper-heal transition.
            val isHealTransition = jState.failedAttempts >= 10 && jState.lockoutDurationMillis == MAX_LOCKOUT_MILLIS

            // Subcase 5: Both DS and ANC already reached jState
            if (dsState == jState && anchorState == jState) {
                return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = false)
            }

            // Subcase 4: DS already committed jState; ANC is at authenticated predecessor (pSeq, pGen) (or absent if pSeq == 0)
            val ancMatchesPredecessor = (pSeq == 0L && pGen == 0L && !anchorPresent) ||
                (anchorState != null && anchorState.sequence == pSeq && anchorState.keyGen == pGen) ||
                isHealTransition
            if (dsState == jState && ancMatchesPredecessor) {
                return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = false)
            }

            // Subcase 3: Both DS and ANC are at authenticated predecessor (pSeq, pGen) (or absent if pSeq == 0)
            val dsMatchesPredecessor = (pSeq == 0L && pGen == 0L && !dsPresent) ||
                (dsState != null && dsState.sequence == pSeq && dsState.keyGen == pGen) ||
                isHealTransition
            if (dsMatchesPredecessor && (ancMatchesPredecessor || anchorState == jState)) {
                return BucketEvaluation.RollForward(journalEntry, needsDataStoreWrite = true)
            }

            // Predecessor linkage mismatch (e.g. grafted journal from another state) -> Case 8 Fail-Closed!
            return buildHealedEvaluation(bucketId, dsState, anchorState, jState)
        }

        // No Journal Present (Cases 2, 5b, 6, 8):
        // Both DS and ANC must unseal validly and match each other
        val storesMatch = dsState != null &&
            anchorState != null &&
            dsState.vaultId == bucketId &&
            anchorState.vaultId == bucketId &&
            dsState.sequence == anchorState.sequence &&
            dsState.keyGen == anchorState.keyGen &&
            dsState.prevSequence == anchorState.prevSequence &&
            dsState.prevKeyGen == anchorState.prevKeyGen &&
            dsState.failedAttempts == anchorState.failedAttempts &&
            dsState.foreignFailures == anchorState.foreignFailures &&
            dsState.sequence >= inMemoryMinSeq

        if (!storesMatch) {
            return buildHealedEvaluation(bucketId, dsState, anchorState, null)
        }

        val committedState = checkNotNull(dsState)
        val committedGen = committedState.keyGen

        // Case 6: Pre-Journal Crash OR Stripped Journal (KeyStore has higher generation than committed stores and no journal exists)
        if (maxKeyStoreGen != null && maxKeyStoreGen > committedGen) {
            return buildHealedEvaluation(bucketId, dsState, anchorState, null)
        }

        // Case 2 / Case 5b: Clean Synced at committedGen
        val hasOlderKeysToRetire = allKeyStoreGens.any { it < committedGen }
        return BucketEvaluation.Clean(
            state = committedState,
            needsKeyRetirement = hasOlderKeysToRetire
        )
    }

    private fun buildHealedEvaluation(
        bucketId: String,
        dsState: RateLimitState?,
        anchorState: RateLimitState?,
        journalState: RateLimitState?
    ): BucketEvaluation.NeedsHeal {
        val now = clockMillis()
        val inMemoryMinSeq = highestSequenceByVault[bucketId] ?: 0L
        val maxKeyStoreGen = vaultSealer.getMaxRateLimitKeyGen(bucketId) ?: 0L

        val maxAttempts = maxOf(
            10,
            (anchorState?.failedAttempts ?: 0) + 1,
            (dsState?.failedAttempts ?: 0) + 1,
            (journalState?.failedAttempts ?: 0) + 1
        )
        val prevSeq = maxOf(
            anchorState?.sequence ?: 0L,
            dsState?.sequence ?: 0L,
            journalState?.sequence ?: 0L,
            inMemoryMinSeq
        )
        val prevGen = maxOf(
            maxKeyStoreGen,
            anchorState?.keyGen ?: 0L,
            dsState?.keyGen ?: 0L,
            journalState?.keyGen ?: 0L
        )

        val healed = RateLimitState(
            vaultId = bucketId,
            prevSequence = prevSeq,
            prevKeyGen = prevGen,
            sequence = prevSeq + 1L,
            keyGen = prevGen + 1L,
            failedAttempts = maxAttempts,
            lockoutDurationMillis = MAX_LOCKOUT_MILLIS,
            lockoutStartMonotonicMillis = now,
            lockoutUntilMonotonicMillis = now + MAX_LOCKOUT_MILLIS,
            lockoutBootId = currentBootId,
            foreignFailures = if (isForeignBucket(bucketId)) mapOf(FOREIGN_FAILURE_OVERFLOW_KEY to maxAttempts) else emptyMap()
        )
        return BucketEvaluation.NeedsHeal(healed)
    }

    // =========================================================================================
    // SERIALIZATION, SEALING, JOURNAL & ANCHOR I/O
    // =========================================================================================

    private fun formatVersionedIv(keyGen: Long, ivB64: String): String =
        if (keyGen <= 0L) ivB64 else "g$keyGen:$ivB64"

    private fun parseVersionedIv(storedIv: String): Pair<Long, String>? {
        if (!storedIv.contains(':')) {
            return if (storedIv.isEmpty()) null else (0L to storedIv)
        }
        val parts = storedIv.split(':', limit = 2)
        if (parts.size != 2 || !parts[0].startsWith("g")) return null
        val gen = parts[0].removePrefix("g").toLongOrNull() ?: return null
        if (gen < 0L || parts[1].isEmpty()) return null
        return gen to parts[1]
    }

    private fun unsealRateLimitFromPair(
        bucketId: String,
        keyGen: Long,
        ivB64: String,
        blobB64: String,
        isAnchor: Boolean
    ): RateLimitState? {
        return try {
            val iv = Base64.decode(ivB64, Base64.NO_WRAP)
            val ct = Base64.decode(blobB64, Base64.NO_WRAP)
            val aad = if (isAnchor) anchorAad(bucketId, keyGen) else rateLimitAad(bucketId, keyGen)
            val raw = vaultSealer.unsealRateLimit(
                bucketId = bucketId,
                keyGen = keyGen,
                blob = SealedBlob(iv = iv, ciphertext = ct),
                associatedData = aad
            )
            try {
                decodeRateLimitPayload(bucketId, keyGen, raw)
            } finally {
                raw.fill(0)
            }
        } catch (_: Throwable) {
            null
        }
    }

    private fun sealRateLimitBlob(
        bucketId: String,
        state: RateLimitState,
        isAnchor: Boolean
    ): Pair<String, String> {
        require(state.vaultId == bucketId && state.keyGen >= 1L && state.sequence >= 1L)
        require(state.prevSequence in 0L until Long.MAX_VALUE && state.prevKeyGen in 0L until Long.MAX_VALUE)
        require(state.sequence == state.prevSequence + 1L && state.keyGen == state.prevKeyGen + 1L) {
            "Rate-limit transitions must authenticate exactly one predecessor step"
        }
        val raw = encodeRateLimitPayload(bucketId, state)
        val aad = if (isAnchor) anchorAad(bucketId, state.keyGen) else rateLimitAad(bucketId, state.keyGen)
        val sealed = try {
            vaultSealer.sealRateLimit(
                bucketId = bucketId,
                keyGen = state.keyGen,
                plaintext = raw,
                associatedData = aad
            )
        } finally {
            raw.fill(0)
        }
        val ivB64 = Base64.encodeToString(sealed.iv, Base64.NO_WRAP)
        val blobB64 = Base64.encodeToString(sealed.ciphertext, Base64.NO_WRAP)
        return ivB64 to blobB64
    }

    private fun writeSealedRateLimit(
        prefs: MutablePreferences,
        keyGen: Long,
        sealed: Pair<String, String>
    ) {
        prefs[KEY_RATE_LIMIT_IV] = formatVersionedIv(keyGen, sealed.first)
        prefs[KEY_RATE_LIMIT_BLOB] = sealed.second
        prefs[KEY_RATE_LIMIT_KEY_GEN] = keyGen
    }

    private fun writeSealedForeignRateLimit(
        prefs: MutablePreferences,
        keyGen: Long,
        sealed: Pair<String, String>
    ) {
        prefs[KEY_FOREIGN_RATE_LIMIT_IV] = formatVersionedIv(keyGen, sealed.first)
        prefs[KEY_FOREIGN_RATE_LIMIT_BLOB] = sealed.second
        prefs[KEY_FOREIGN_RATE_LIMIT_KEY_GEN] = keyGen
    }

    private fun readAndUnsealAnchor(bucketId: String): RateLimitState? {
        if (bucketId.isEmpty()) return null
        val packed = anchorSharedPreferences.getString(ANCHOR_KEY_PREFIX + bucketId, null) ?: return null
        val parts = packed.split(':')
        return when (parts.size) {
            2 -> {
                // Legacy v2 format: "<ivB64>:<blobB64>" at keyGen = 0L
                unsealRateLimitFromPair(
                    bucketId = bucketId,
                    keyGen = 0L,
                    ivB64 = parts[0],
                    blobB64 = parts[1],
                    isAnchor = true
                )
            }
            3 -> {
                // Versioned v3 format: "g<keyGen>:<ivB64>:<blobB64>"
                if (!parts[0].startsWith("g")) return null
                val gen = parts[0].removePrefix("g").toLongOrNull() ?: return null
                if (gen < 1L) return null
                unsealRateLimitFromPair(
                    bucketId = bucketId,
                    keyGen = gen,
                    ivB64 = parts[1],
                    blobB64 = parts[2],
                    isAnchor = true
                )
            }
            else -> null
        }
    }

    private fun readAndUnsealJournal(bucketId: String): JournalReadResult {
        if (bucketId.isEmpty()) return JournalReadResult.Absent
        val packed = anchorSharedPreferences.getString(JOURNAL_KEY_PREFIX + bucketId, null)
            ?: return JournalReadResult.Absent
        val parts = packed.split(':')
        if (parts.size != 8) return JournalReadResult.Corrupted

        val headerPrevSeq = parts[0].toLongOrNull() ?: return JournalReadResult.Corrupted
        val headerPrevGen = parts[1].toLongOrNull() ?: return JournalReadResult.Corrupted
        val headerNextSeq = parts[2].toLongOrNull() ?: return JournalReadResult.Corrupted
        val headerNextGen = parts[3].toLongOrNull() ?: return JournalReadResult.Corrupted
        val dsIvB64 = parts[4]
        val dsBlobB64 = parts[5]
        val anchorIvB64 = parts[6]
        val anchorBlobB64 = parts[7]

        if (headerNextGen < 1L || headerNextSeq < 1L || headerPrevGen < 0L || headerPrevSeq < 0L) {
            return JournalReadResult.Corrupted
        }

        val unsealedDs = unsealRateLimitFromPair(
            bucketId = bucketId,
            keyGen = headerNextGen,
            ivB64 = dsIvB64,
            blobB64 = dsBlobB64,
            isAnchor = false
        ) ?: return JournalReadResult.Corrupted

        val unsealedAnchor = unsealRateLimitFromPair(
            bucketId = bucketId,
            keyGen = headerNextGen,
            ivB64 = anchorIvB64,
            blobB64 = anchorBlobB64,
            isAnchor = true
        ) ?: return JournalReadResult.Corrupted

        // Cryptographically verify that both sealed blobs match each other AND match the header's
        // predecessor (prevSequence, prevKeyGen) and successor (sequence, keyGen) metadata.
        val isAuthentic = unsealedDs == unsealedAnchor &&
            unsealedDs.vaultId == bucketId &&
            unsealedDs.prevSequence == headerPrevSeq &&
            unsealedDs.prevKeyGen == headerPrevGen &&
            unsealedDs.sequence == headerNextSeq &&
            unsealedDs.keyGen == headerNextGen &&
            unsealedDs.sequence == unsealedDs.prevSequence + 1L &&
            unsealedDs.keyGen == unsealedDs.prevKeyGen + 1L

        if (!isAuthentic) {
            return JournalReadResult.Corrupted
        }

        return JournalReadResult.Valid(
            StagedJournalEntry(
                bucketId = bucketId,
                state = unsealedDs,
                dsIvB64 = dsIvB64,
                dsBlobB64 = dsBlobB64,
                anchorIvB64 = anchorIvB64,
                anchorBlobB64 = anchorBlobB64
            )
        )
    }

    private fun writeJournalChecked(
        bucketId: String,
        nextState: RateLimitState,
        sealedDs: Pair<String, String>,
        sealedAnchor: Pair<String, String>,
        installIdToPersist: String? = null
    ) {
        if (bucketId.isEmpty()) return
        val packedJournal = buildString {
            append(nextState.prevSequence).append(':')
            append(nextState.prevKeyGen).append(':')
            append(nextState.sequence).append(':')
            append(nextState.keyGen).append(':')
            append(sealedDs.first).append(':')
            append(sealedDs.second).append(':')
            append(sealedAnchor.first).append(':')
            append(sealedAnchor.second)
        }
        val editor = anchorSharedPreferences.edit()
            .putString(JOURNAL_KEY_PREFIX + bucketId, packedJournal)
        if (!installIdToPersist.isNullOrEmpty()) {
            editor.putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, installIdToPersist)
        }
        val committed = editor.commit()
        if (!committed) {
            throw IOException("SharedPreferences.commit() returned false while writing rate-limit journal for $bucketId")
        }
        if (anchorSharedPreferences.getString(JOURNAL_KEY_PREFIX + bucketId, null) != packedJournal ||
            (!installIdToPersist.isNullOrEmpty() &&
                anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null) != installIdToPersist)
        ) {
            throw IOException("Rate-limit journal read-back failed for $bucketId")
        }
    }

    private fun promoteAnchorAndClearJournalChecked(
        bucketId: String,
        keyGen: Long,
        sealedAnchor: Pair<String, String>,
        installIdToPersist: String? = null
    ) {
        if (bucketId.isEmpty()) return
        val packedAnchor = if (keyGen <= 0L) {
            "${sealedAnchor.first}:${sealedAnchor.second}"
        } else {
            "g$keyGen:${sealedAnchor.first}:${sealedAnchor.second}"
        }
        val editor = anchorSharedPreferences.edit()
            .putString(ANCHOR_KEY_PREFIX + bucketId, packedAnchor)
            .remove(JOURNAL_KEY_PREFIX + bucketId)
        if (!installIdToPersist.isNullOrEmpty()) {
            editor.putString(ANCHOR_FOREIGN_INSTALL_ID_KEY, installIdToPersist)
        }
        val committed = editor.commit()
        if (!committed) {
            throw IOException("SharedPreferences.commit() returned false while promoting rate-limit anchor for $bucketId")
        }
        if (anchorSharedPreferences.getString(ANCHOR_KEY_PREFIX + bucketId, null) != packedAnchor ||
            anchorSharedPreferences.contains(JOURNAL_KEY_PREFIX + bucketId) ||
            (!installIdToPersist.isNullOrEmpty() &&
                anchorSharedPreferences.getString(ANCHOR_FOREIGN_INSTALL_ID_KEY, null) != installIdToPersist)
        ) {
            throw IOException("Rate-limit anchor promotion read-back failed for $bucketId")
        }
    }

    private fun removeAnchorAndJournal(bucketId: String) {
        if (bucketId.isEmpty()) return
        anchorSharedPreferences.edit()
            .remove(ANCHOR_KEY_PREFIX + bucketId)
            .remove(JOURNAL_KEY_PREFIX + bucketId)
            .commit()
    }

    private fun computeRemainingLockoutMillis(state: RateLimitState, now: Long): Long {
        if (state.lockoutDurationMillis <= 0L || state.lockoutUntilMonotonicMillis <= 0L) return 0L
        val activeBoot = currentBootId
        val bootChanged = state.lockoutBootId.isNotEmpty() &&
            activeBoot.isNotEmpty() &&
            state.lockoutBootId != activeBoot
        return if (bootChanged || now < state.lockoutStartMonotonicMillis) {
            // Device rebooted since lockout began: monotonic clock restarted at 0 on the new boot.
            // Enforce remaining lockout from the new boot's monotonic uptime bounded by MAX_LOCKOUT_MILLIS.
            (state.lockoutDurationMillis - now.coerceAtLeast(0L)).coerceIn(0L, MAX_LOCKOUT_MILLIS)
        } else {
            (state.lockoutUntilMonotonicMillis - now).coerceAtLeast(0L)
        }
    }

    private fun hasConfiguredVaultMaterial(prefs: Preferences): Boolean {
        val schema = prefs[KEY_BLOB_SCHEMA] ?: 0
        val vaultId = prefs[KEY_VAULT_ID].orEmpty()
        return !prefs[KEY_SEALED_BLOB].isNullOrEmpty() ||
            !prefs[KEY_SEALED_IV].isNullOrEmpty() ||
            schema != 0 ||
            vaultId.isNotEmpty()
    }

    private fun generateVaultId(): String {
        val bytes = ByteArray(16)
        secureRandom.nextBytes(bytes)
        return bytes.toHexString()
    }

    private fun envelopeAad(vaultId: String): ByteArray =
        "cipherkey_vault_envelope_v3:$vaultId".toByteArray(StandardCharsets.UTF_8)

    private fun rateLimitAad(bucketId: String, keyGen: Long): ByteArray =
        if (keyGen <= 0L) {
            "cipherkey_rate_limit_v3:$bucketId".toByteArray(StandardCharsets.UTF_8)
        } else {
            "cipherkey_rate_limit_v4:$bucketId:g$keyGen".toByteArray(StandardCharsets.UTF_8)
        }

    private fun anchorAad(bucketId: String, keyGen: Long): ByteArray =
        if (keyGen <= 0L) {
            "cipherkey_rate_limit_anchor_v3:$bucketId".toByteArray(StandardCharsets.UTF_8)
        } else {
            "cipherkey_rate_limit_anchor_v4:$bucketId:g$keyGen".toByteArray(StandardCharsets.UTF_8)
        }

    /**
     * Returns [outcome] only if no lock or clear happened since the request started, reading BOTH stamps in ONE
     * [withSecurityGate] call (not two separate reads). Otherwise the outcome was computed from a key the lock was wiping:
     * a [DecryptionResult.Success] is wiped here (nothing else holds it) and the result is
     * `Failure("Decryption aborted — vault was locked while verifying passphrase", isAuthFailure = false)` WHATEVER the
     * provider returned (a provider Failure is replaced too, so a lock never reads as a failed authentication).
     * Never throws, never records a failed authentication, never touches rate-limit state.
     */
    private fun finishLocalDecryptIfCurrent(
        outcome: DecryptionResult,
        lockSeqAtRequestStart: Long,
        clearEpochAtRequestStart: Long
    ): DecryptionResult {
        val (currentLockSeq, currentClearEpoch) = withSecurityGate { lockSeq, clearEpoch, _ -> lockSeq to clearEpoch }
        if (lockSeqAtRequestStart == currentLockSeq && clearEpochAtRequestStart == currentClearEpoch) {
            return outcome
        }
        if (outcome is DecryptionResult.Success) {
            outcome.wipe()
        }
        return DecryptionResult.Failure(reason = "Decryption aborted — vault was locked while verifying passphrase", isAuthFailure = false)
    }

    private fun tryActivateSessionIfRequestValid(
        subkey: ByteArray,
        salt: ByteArray,
        saltPreview: String,
        expectedLockSeq: Long,
        expectedClearEpoch: Long
    ): Long? {
        synchronized(sessionLock) {
            if (_vaultLockEventFlow.value != expectedLockSeq ||
                clearEpochSequence.get() != expectedClearEpoch
            ) {
                return null
            }
            activeEncryptionSubkey?.fill(0)
            activeVaultSalt?.fill(0)
            activeEncryptionSubkey = subkey.copyOf()
            activeVaultSalt = salt.copyOf()
            return scheduleSessionExpiryLocked(saltPreview)
        }
    }

    /**
     * Copies of the live session key and salt for ONE encrypt or decrypt call, together with the lock sequence and
     * clear epoch that were current when the copies were made. Both arrays are registered temporary leases from the
     * moment this object exists; release them with [releaseSessionMaterial].
     */
    private class SessionMaterialLease(
        val subkey: ByteArray,
        val salt: ByteArray,
        val lockSeq: Long,
        val clearEpoch: Long
    )

    /**
     * Validates the session, copies the session key and salt, registers both copies as temporary leases and takes the
     * lock/clear stamp, all inside ONE `sessionLock` section (follow-up Finding 1).
     *
     * The copies used to be returned first and registered by the caller afterwards. A `lockVault()` landing in
     * between wiped nothing, and the operation then ran on a live key after the lock had returned. Registration now
     * happens before the gate is released, so every live copy is either registered, and wiped by any later lock
     * transition before it returns, or was never made because the session was already locked.
     *
     * Allocation failure between the first copy and the last registration wipes and unregisters whatever was made.
     * Expiry jobs that an expired session produced are cancelled after the gate is released, never inside it.
     */
    private fun acquireAndRegisterSessionMaterial(): SessionMaterialLease? {
        var jobsToCancel: List<Job> = emptyList()
        val lease = synchronized(sessionLock) {
            val (unlocked, expiryJobs) = checkLocalSessionUnlockedAndExpireLocked()
            jobsToCancel = expiryJobs
            if (!unlocked) return@synchronized null
            val liveKey = activeEncryptionSubkey ?: return@synchronized null
            val liveSalt = activeVaultSalt ?: return@synchronized null
            scheduleSessionExpiryLocked(sessionStateFlow.value.saltPreviewHex)
            var keyCopy: ByteArray? = null
            var saltCopy: ByteArray? = null
            try {
                keyCopy = liveKey.copyOf()
                saltCopy = liveSalt.copyOf()
                activeTemporaryByteLeases.add(keyCopy)
                activeTemporaryByteLeases.add(saltCopy)
                SessionMaterialLease(keyCopy, saltCopy, _vaultLockEventFlow.value, clearEpochSequence.get())
            } catch (t: Throwable) {
                keyCopy?.fill(0)
                saltCopy?.fill(0)
                activeTemporaryByteLeases.removeAll { it === keyCopy || it === saltCopy }
                throw t
            }
        }
        for (job in jobsToCancel) {
            job.cancel()
        }
        return lease
    }

    /** True while no lock transition and no clear has happened since [lease] was acquired. */
    private fun isSessionMaterialCurrent(lease: SessionMaterialLease): Boolean =
        synchronized(sessionLock) {
            _vaultLockEventFlow.value == lease.lockSeq && clearEpochSequence.get() == lease.clearEpoch
        }

    private fun releaseSessionMaterial(lease: SessionMaterialLease) {
        unregisterAndWipeTemporaryByteLease(lease.subkey)
        unregisterAndWipeTemporaryByteLease(lease.salt)
    }

    private fun scheduleSessionExpiryLocked(saltPreview: String): Long {
        sessionExpiryJob?.cancel()
        val expiresAt = clockMillis() + sessionTimeoutMillis
        sessionStateFlow.value = SessionSnapshot(
            isUnlocked = true,
            expiresAtMillis = expiresAt,
            saltPreviewHex = saltPreview
        )
        sessionExpiryJob = repoScope.launch {
            delay(sessionTimeoutMillis)
            lockVault()
        }
        return expiresAt
    }

    private suspend fun isVaultConfigured(): Boolean {
        val prefs = dataStore.data.first()
        val schema = prefs[KEY_BLOB_SCHEMA] ?: 0
        return schema == VAULT_BLOB_VERSION &&
            !prefs[KEY_VAULT_ID].isNullOrEmpty() &&
            !prefs[KEY_SEALED_IV].isNullOrEmpty() &&
            !prefs[KEY_SEALED_BLOB].isNullOrEmpty()
    }

    private fun unsealHardwareEnvelopeFromPrefs(prefs: Preferences): SealedKeyEnvelope? {
        val schema = prefs[KEY_BLOB_SCHEMA] ?: return null
        if (schema != VAULT_BLOB_VERSION) return null
        val vaultId = prefs[KEY_VAULT_ID] ?: return null
        if (vaultId.isEmpty()) return null
        val ivB64 = prefs[KEY_SEALED_IV] ?: return null
        val blobB64 = prefs[KEY_SEALED_BLOB] ?: return null

        val iv = Base64.decode(ivB64, Base64.NO_WRAP)
        val ciphertext = Base64.decode(blobB64, Base64.NO_WRAP)
        val plaintextBundle = try {
            vaultSealer.unseal(SealedBlob(iv = iv, ciphertext = ciphertext), envelopeAad(vaultId))
        } finally {
            iv.fill(0)
            ciphertext.fill(0)
        }
        return try {
            val env = deserializeEnvelope(plaintextBundle)
            require(env.vaultId == vaultId) { "Mismatched vault identifier" }
            env
        } finally {
            plaintextBundle.fill(0)
        }
    }

    private fun serializeEnvelope(
        vaultId: String,
        salt: ByteArray,
        keyVerifier: ByteArray,
        wrappedEncryptionSubkey: ByteArray
    ): ByteArray {
        val baos = ByteArrayOutputStream()
        DataOutputStream(baos).use { out ->
            out.writeInt(VAULT_BLOB_VERSION)
            out.writeUTF(vaultId)
            writeByteArray(out, salt)
            writeByteArray(out, keyVerifier)
            writeByteArray(out, wrappedEncryptionSubkey)
        }
        return baos.toByteArray()
    }

    private fun deserializeEnvelope(raw: ByteArray): SealedKeyEnvelope {
        DataInputStream(ByteArrayInputStream(raw)).use { input ->
            val version = input.readInt()
            require(version == VAULT_BLOB_VERSION) {
                "Unsupported vault bundle version: $version"
            }
            val vaultId = input.readUTF()
            require(vaultId.isNotEmpty()) { "Missing vault identifier" }
            val salt = readByteArray(input, expectedMax = 64)
            val keyVerifier = readByteArray(input, expectedMax = 64)
            val wrappedEncryptionSubkey = readByteArray(input, expectedMax = 128)
            return SealedKeyEnvelope(
                vaultId = vaultId,
                salt = salt,
                keyVerifier = keyVerifier,
                wrappedEncryptionSubkey = wrappedEncryptionSubkey
            )
        }
    }

    private fun writeByteArray(out: DataOutputStream, data: ByteArray) {
        out.writeInt(data.size)
        out.write(data)
    }

    private fun readByteArray(input: DataInputStream, expectedMax: Int): ByteArray {
        val len = input.readInt()
        require(len in 1..expectedMax) { "Invalid sealed field length: $len" }
        return ByteArray(len).also { input.readFully(it) }
    }

    private fun formatMaskedSalt(salt: ByteArray): String {
        if (salt.size < 4) return "Sealed"
        val prefix = salt.take(2).toByteArray().toHexString().uppercase()
        val suffix = salt.takeLast(2).toByteArray().toHexString().uppercase()
        return "$prefix••••$suffix (16B)"
    }
}

package com.example.crypto

import java.nio.ByteBuffer
import java.nio.CharBuffer
import java.nio.charset.CodingErrorAction
import java.nio.charset.StandardCharsets

enum class HardwareBackingLevel(val label: String, val detail: String) {
    STRONGBOX(
        label = "StrongBox HSM",
        detail = "Dedicated tamper-resistant hardware security module (StrongBox Keymaster)"
    ),
    TRUSTED_ENVIRONMENT(
        label = "Hardware TEE",
        detail = "Isolated Trusted Execution Environment via Android KeyStore"
    ),
    SOFTWARE(
        label = "Android KeyStore",
        // What the KeyStore reported, not a statement about the device: the key-creation fallback chain can end in a
        // software-backed key when a key cannot be created in StrongBox or TEE.
        detail = "Android KeyStore reported a software-backed key, not StrongBox or TEE"
    ),
    /** The security level has not been inspected yet. */
    UNKNOWN(
        label = "Checking...",
        detail = "Inspecting Android KeyStore security level"
    ),

    /**
     * The level could not be verified: the inspection itself failed, the key cannot be created, or the platform reported a
     * level that is not a verified one (it cannot tell, it says only "secure" without naming where, or it reports a value
     * this code does not know). It is NOT the same as [SOFTWARE] and not the same as [UNKNOWN]. A failed inspection may be
     * transient; a platform that always reports an unspecified level will always land here.
     */
    UNVERIFIABLE(
        label = "Unverified",
        detail = "The Android KeyStore did not report a verified security level"
    );

    /**
     * The key-protection policy, in ONE place and as an ALLOWLIST: only a verified StrongBox or TEE level counts as
     * hardware-protected. Software, "not yet checked" and "could not be verified" do not, and neither does any level
     * added later.
     */
    val isVerifiedHardware: Boolean
        get() = this == STRONGBOX || this == TRUSTED_ENVIRONMENT
}

/**
 * A NEW vault was refused because the device cannot give its keys a verified hardware protection level
 * ([level] is SOFTWARE or UNVERIFIABLE). Nothing was created and no failed authentication was recorded.
 */
class KeyProtectionUnavailableException(val level: HardwareBackingLevel, message: String) : IllegalStateException(message)

/**
 * Mutable, zeroizable plaintext character buffer that never exposes plaintext via toString()
 * and uses referential identity for equals/hashCode so secret contents are never hashed or leaked.
 */
class ZeroizableChars(val chars: CharArray) {
    @Volatile
    var isWiped: Boolean = false
        private set

    fun wipe() {
        chars.fill('\u0000')
        isWiped = true
    }

    override fun toString(): String = "[REDACTED]"

    override fun equals(other: Any?): Boolean = this === other

    override fun hashCode(): Int = System.identityHashCode(this)
}

/**
 * Direct ByteArray <-> CharArray UTF-8 codec that avoids allocating immutable JVM Strings
 * for passphrases and decrypted plaintext secrets.
 */
object ZeroizableUtf8Codec {
    fun calculateUtf8ByteLengthOrThrow(
        chars: CharArray,
        maxUtf8Bytes: Int = Int.MAX_VALUE
    ): Int {
        require(maxUtf8Bytes >= 0) { "maxUtf8Bytes must be non-negative" }
        if (chars.isEmpty()) return 0
        if (chars.size.toLong() > maxUtf8Bytes.toLong()) {
            throw IllegalArgumentException(
                "Plaintext exceeds maximum supported CipherKey size ($maxUtf8Bytes UTF-8 bytes)"
            )
        }
        var byteCount = 0L
        var i = 0
        val n = chars.size
        while (i < n) {
            val c = chars[i]
            val charBytes = when {
                c.code <= 0x7F -> 1L
                c.code <= 0x7FF -> 2L
                Character.isHighSurrogate(c) -> {
                    if (i + 1 >= n || !Character.isLowSurrogate(chars[i + 1])) {
                        throw IllegalArgumentException("Malformed UTF-16 character sequence in input")
                    }
                    i++
                    4L
                }
                Character.isLowSurrogate(c) -> {
                    throw IllegalArgumentException("Malformed UTF-16 character sequence in input")
                }
                else -> 3L
            }
            byteCount += charBytes
            if (byteCount > maxUtf8Bytes.toLong() || byteCount > Int.MAX_VALUE.toLong()) {
                throw IllegalArgumentException(
                    "Plaintext exceeds maximum supported CipherKey size ($maxUtf8Bytes UTF-8 bytes)"
                )
            }
            i++
        }
        return byteCount.toInt()
    }

    fun encodeCharsToUtf8Bytes(
        chars: CharArray,
        maxUtf8Bytes: Int = Int.MAX_VALUE
    ): ByteArray {
        if (chars.isEmpty()) return ByteArray(0)
        val exactBytes = calculateUtf8ByteLengthOrThrow(chars, maxUtf8Bytes)
        val encoder = StandardCharsets.UTF_8.newEncoder()
            .onMalformedInput(CodingErrorAction.REPORT)
            .onUnmappableCharacter(CodingErrorAction.REPORT)
        val byteBuffer = ByteBuffer.allocate(exactBytes.coerceAtLeast(1))
        val charBuffer = CharBuffer.wrap(chars)
        try {
            val encodeResult = encoder.encode(charBuffer, byteBuffer, true)
            if (encodeResult.isError || encodeResult.isOverflow) {
                throw IllegalArgumentException("Malformed UTF-16 character sequence in input")
            }
            val flushResult = encoder.flush(byteBuffer)
            if (flushResult.isError || flushResult.isOverflow) {
                throw IllegalArgumentException("Malformed UTF-16 flush in input")
            }
            byteBuffer.flip()
            val result = ByteArray(byteBuffer.remaining())
            byteBuffer.get(result)
            return result
        } finally {
            if (byteBuffer.hasArray()) {
                byteBuffer.array().fill(0)
            }
        }
    }

    fun decodeUtf8BytesToZeroizableChars(utf8Bytes: ByteArray): ZeroizableChars {
        val decoder = StandardCharsets.UTF_8.newDecoder()
            .onMalformedInput(CodingErrorAction.REPORT)
            .onUnmappableCharacter(CodingErrorAction.REPORT)
        var charBuffer: CharBuffer? = null
        try {
            val maxChars = (utf8Bytes.size * decoder.maxCharsPerByte()).toInt().coerceAtLeast(1)
            charBuffer = CharBuffer.allocate(maxChars)
            val byteBuffer = ByteBuffer.wrap(utf8Bytes)
            val decodeResult = decoder.decode(byteBuffer, charBuffer, true)
            if (decodeResult.isError) {
                throw IllegalArgumentException("Malformed UTF-8 byte sequence in decrypted payload")
            }
            val flushResult = decoder.flush(charBuffer)
            if (flushResult.isError) {
                throw IllegalArgumentException("Malformed UTF-8 flush in decrypted payload")
            }
            charBuffer.flip()
            val exactChars = CharArray(charBuffer.remaining())
            charBuffer.get(exactChars)
            return ZeroizableChars(exactChars)
        } finally {
            utf8Bytes.fill(0)
            charBuffer?.let { buf ->
                if (buf.hasArray()) {
                    buf.array().fill('\u0000')
                }
            }
        }
    }
}

data class VaultStatus(
    val isConfigured: Boolean = false,
    val isUnlocked: Boolean = false,
    val sessionExpiresAtMillis: Long = 0L,
    val hardwareBacking: HardwareBackingLevel = HardwareBackingLevel.UNKNOWN,
    val isUnlockedDeviceRequired: Boolean = false,
    val keyProtectionWarning: String? = null,
    val keyFingerprintHex: String = "",
    val saltPreviewHex: String = "",
    val kdfAlgorithm: String = "Argon2id + libsodium crypto_kdf (2-tier)",
    val cipherAlgorithm: String = "XChaCha20-Poly1305 IETF",
    val updatedAtMillis: Long = 0L,
    val failedAuthAttempts: Int = 0,
    val lockoutUntilMillis: Long = 0L,
    val lockoutRemainingMillis: Long = 0L,
    val foreignFailedAuthAttempts: Int = 0,
    val foreignLockoutRemainingMillis: Long = 0L,
    val hasCompletedImeEncrypt: Boolean = false,
    val hasCompletedImeDecryptPeek: Boolean = false
) {
    /** Whether the "Hardware Key Storage" checklist item may show as done. */
    val isHardwareKeyStorageVerified: Boolean
        get() = (hardwareBacking.isVerifiedHardware || hardwareBacking == HardwareBackingLevel.SOFTWARE) && isUnlockedDeviceRequired /*MUTATION-T3b*/
}

data class CiphertextMetadata(
    val prefix: String,
    val nonceHex: String,
    val totalPayloadBytes: Int,
    val isValidEnvelope: Boolean,
    val saltBytes: ByteArray = ByteArray(0),
    val saltHex: String = "",
    val isPortableV2: Boolean = false,
    /**
     * Identity of the token for the foreign-token throttle: the first 16 bytes of SHA-256 over the whole decoded envelope
     * (salt, nonce, ciphertext and tag), as 32 lowercase hex characters. It is computed on the decoded bytes, so two
     * spellings of one envelope (padded or not, either base64 alphabet) have the same value, and it is not the salt,
     * because a caller can build a token with any salt. Empty for a v1 token or an invalid envelope.
     */
    val envelopeDigestHex: String = ""
) {
    override fun equals(other: Any?): Boolean {
        if (this === other) return true
        if (other !is CiphertextMetadata) return false
        return prefix == other.prefix &&
            nonceHex == other.nonceHex &&
            totalPayloadBytes == other.totalPayloadBytes &&
            isValidEnvelope == other.isValidEnvelope &&
            saltBytes.contentEquals(other.saltBytes) &&
            saltHex == other.saltHex &&
            isPortableV2 == other.isPortableV2 &&
            envelopeDigestHex == other.envelopeDigestHex
    }

    override fun hashCode(): Int {
        var result = prefix.hashCode()
        result = 31 * result + nonceHex.hashCode()
        result = 31 * result + totalPayloadBytes
        result = 31 * result + isValidEnvelope.hashCode()
        result = 31 * result + saltBytes.contentHashCode()
        result = 31 * result + saltHex.hashCode()
        result = 31 * result + isPortableV2.hashCode()
        result = 31 * result + envelopeDigestHex.hashCode()
        return result
    }
}

sealed class EncryptionResult {
    data class Success(
        val ciphertext: String,
        val noncePreviewHex: String,
        val inputCharCount: Int
    ) : EncryptionResult()

    data class Failure(val reason: String) : EncryptionResult()
}

sealed class DecryptionResult {
    data class Success(
        val plaintext: ZeroizableChars,
        val isPortableV2: Boolean = false,
        val saltBytes: ByteArray = ByteArray(0)
    ) : DecryptionResult() {
        fun wipe() {
            plaintext.wipe()
            saltBytes.fill(0)
        }

        override fun equals(other: Any?): Boolean {
            if (this === other) return true
            if (other !is Success) return false
            return plaintext == other.plaintext &&
                isPortableV2 == other.isPortableV2 &&
                saltBytes.contentEquals(other.saltBytes)
        }

        override fun hashCode(): Int {
            var result = plaintext.hashCode()
            result = 31 * result + isPortableV2.hashCode()
            result = 31 * result + saltBytes.contentHashCode()
            return result
        }
    }

    data class Failure(
        val reason: String,
        val isLockedOut: Boolean = false,
        val lockoutRemainingMillis: Long = 0L,
        val isAuthFailure: Boolean = true
    ) : DecryptionResult()
}

data class DerivedSecrets(
    val salt: ByteArray,
    val masterKey: ByteArray,
    val encryptionSubkey: ByteArray,
    val vaultWrapSubkey: ByteArray,
    val keyVerifier: ByteArray,
    val fingerprintHex: String
) {
    fun wipe() {
        salt.fill(0)
        masterKey.fill(0)
        encryptionSubkey.fill(0)
        vaultWrapSubkey.fill(0)
        keyVerifier.fill(0)
    }
}

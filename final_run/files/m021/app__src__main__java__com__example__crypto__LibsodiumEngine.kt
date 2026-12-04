package com.example.crypto

import android.util.Base64
import com.goterl.lazysodium.LazySodiumAndroid
import com.goterl.lazysodium.Sodium
import com.goterl.lazysodium.SodiumAndroid
import com.goterl.lazysodium.interfaces.AEAD
import com.goterl.lazysodium.interfaces.KeyDerivation
import com.goterl.lazysodium.interfaces.PwHash
import com.sun.jna.NativeLong
import java.nio.charset.StandardCharsets
import java.security.MessageDigest

interface SodiumCryptoProvider {
    fun deriveFromPassword(passwordBytes: ByteArray, existingSalt: ByteArray? = null): DerivedSecrets
    fun sealSubkey(subkeyToWrap: ByteArray, vaultWrapSubkey: ByteArray): ByteArray
    fun unsealSubkey(wrappedPayload: ByteArray, vaultWrapSubkey: ByteArray): ByteArray?
    fun encrypt(plaintextChars: CharArray, encryptionSubkey: ByteArray, salt: ByteArray? = null): EncryptionResult
    fun decrypt(ciphertextToken: String, encryptionSubkey: ByteArray): DecryptionResult
    fun inspectEnvelope(token: String): CiphertextMetadata?
}

class LibsodiumEngine(
    private val sodiumFactory: () -> Sodium = {
        val sodium = SodiumAndroid()
        LazySodiumAndroid(sodium) // triggers sodium_init() safely
        sodium
    }
) : SodiumCryptoProvider {

    companion object {
        const val ENVELOPE_PREFIX_V1 = "CK1:"
        const val ENVELOPE_PREFIX_V2 = "CK2:"
        const val ENVELOPE_PREFIX = ENVELOPE_PREFIX_V2
        const val MAX_TOKEN_CHARS = 65_536
        private const val ENVELOPE_DIGEST_BYTES = 16

        val TOKEN_FINDER_REGEX = Regex("""(?:CK2:|CK1:)[A-Za-z0-9_+/=-]+""")
        private val URL_SAFE_B64_REGEX = Regex("""^[A-Za-z0-9_-]+={0,2}$""")
        private val STD_B64_REGEX = Regex("""^[A-Za-z0-9+/]+={0,2}$""")

        private val KDF_CONTEXT = "CIPHERKY".toByteArray(StandardCharsets.US_ASCII) // Exactly 8 bytes
        private const val SUBKEY_ID_AEAD = 1L
        private const val SUBKEY_ID_VAULT_WRAP = 2L
        private const val SUBKEY_ID_VERIFIER = 3L

        private val AEAD_ASSOCIATED_DATA_V1 = "CIPHERKEY_IME_V1".toByteArray(StandardCharsets.UTF_8)
        private val AEAD_ASSOCIATED_DATA_V2_PREFIX = "CIPHERKEY_IME_V2".toByteArray(StandardCharsets.UTF_8)
        private val VAULT_WRAP_AAD = "CIPHERKEY_VAULT_WRAP_V2".toByteArray(StandardCharsets.UTF_8)

        const val ARGON2_SALT_BYTES = PwHash.ARGON2ID_SALTBYTES // 16 bytes
        const val KDF_KEY_BYTES = KeyDerivation.MASTER_KEY_BYTES // 32 bytes
        const val AEAD_KEY_BYTES = AEAD.XCHACHA20POLY1305_IETF_KEYBYTES // 32 bytes
        const val VERIFIER_BYTES = 32
        private const val AEAD_NPUB_BYTES = AEAD.XCHACHA20POLY1305_IETF_NPUBBYTES // 24 bytes
        private const val AEAD_ABYTES = AEAD.XCHACHA20POLY1305_IETF_ABYTES // 16 bytes

        const val CK2_ENVELOPE_OVERHEAD_BYTES = ARGON2_SALT_BYTES + AEAD_NPUB_BYTES + AEAD_ABYTES // 56 bytes
        const val CK1_ENVELOPE_OVERHEAD_BYTES = AEAD_NPUB_BYTES + AEAD_ABYTES // 40 bytes
        const val MAX_BASE64_PAYLOAD_CHARS = MAX_TOKEN_CHARS - ENVELOPE_PREFIX_V2.length // 65,532 chars
        const val MAX_PACKED_PAYLOAD_BYTES = (MAX_BASE64_PAYLOAD_CHARS / 4) * 3 // 49,149 bytes
        const val MAX_PLAINTEXT_UTF8_BYTES = MAX_PACKED_PAYLOAD_BYTES - CK2_ENVELOPE_OVERHEAD_BYTES // 49,093 bytes

        /**
         * Overflow-safe calculation of the unpadded Base64 token length (including prefix)
         * produced by encrypting [plaintextUtf8Bytes] UTF-8 bytes.
         */
        fun calculateProjectedTokenChars(
            plaintextUtf8Bytes: Long,
            isPortableV2: Boolean = true
        ): Long {
            if (plaintextUtf8Bytes <= 0L) return 0L
            val overhead = if (isPortableV2) {
                CK2_ENVELOPE_OVERHEAD_BYTES.toLong()
            } else {
                CK1_ENVELOPE_OVERHEAD_BYTES.toLong()
            }
            val prefixLen = if (isPortableV2) {
                ENVELOPE_PREFIX_V2.length.toLong()
            } else {
                ENVELOPE_PREFIX_V1.length.toLong()
            }
            val safePlaintext = plaintextUtf8Bytes.coerceAtMost((Long.MAX_VALUE / 4L) - overhead - 4L)
            val packedBytes = safePlaintext + overhead
            val unpaddedBase64Chars = ((packedBytes * 4L) + 2L) / 3L
            return prefixLen + unpaddedBase64Chars
        }

        /**
         * Overflow-safe preflight check verifying that [text] is non-empty and its UTF-8
         * representation can be encrypted into a valid CK2 token of at most [MAX_TOKEN_CHARS] chars.
         */
        fun canEncryptWithinTokenLimit(text: CharSequence): Boolean {
            if (text.isEmpty()) return false
            if (text.length.toLong() > MAX_PLAINTEXT_UTF8_BYTES.toLong()) return false
            var utf8Bytes = 0L
            var i = 0
            val n = text.length
            while (i < n) {
                val c = text[i]
                val added = when {
                    c.code <= 0x7F -> 1L
                    c.code <= 0x7FF -> 2L
                    Character.isHighSurrogate(c) -> {
                        if (i + 1 < n && Character.isLowSurrogate(text[i + 1])) {
                            i++
                            4L
                        } else {
                            3L
                        }
                    }
                    else -> 3L
                }
                utf8Bytes += added
                if (utf8Bytes > MAX_PLAINTEXT_UTF8_BYTES.toLong()) return false
                i++
            }
            return calculateProjectedTokenChars(utf8Bytes, isPortableV2 = true) <= MAX_TOKEN_CHARS.toLong()
        }

        fun isEncryptedToken(text: CharSequence): Boolean {
            val trimmed = trimWhitespace(text)
            if (trimmed.isEmpty() || trimmed.length > MAX_TOKEN_CHARS) return false
            val isV2 = trimmed.startsWith(ENVELOPE_PREFIX_V2)
            val isV1 = trimmed.startsWith(ENVELOPE_PREFIX_V1)
            if (!isV2 && !isV1) return false
            val payload = trimmed.subSequence(4, trimmed.length)
            if (payload.isEmpty()) return false
            for (i in 0 until payload.length) {
                val c = payload[i]
                val validChar = c in 'A'..'Z' || c in 'a'..'z' || c in '0'..'9' ||
                    c == '-' || c == '_' || c == '+' || c == '/' || c == '='
                if (!validChar) return false
            }
            return true
        }

        fun countEncryptedTokens(text: CharSequence): Int {
            if (text.length > MAX_TOKEN_CHARS * 4) return 0
            return TOKEN_FINDER_REGEX.findAll(text).count()
        }

        private fun trimWhitespace(cs: CharSequence): CharSequence {
            var start = 0
            var end = cs.length
            while (start < end && cs[start].isWhitespace()) start++
            while (end > start && cs[end - 1].isWhitespace()) end--
            return cs.subSequence(start, end)
        }

        fun ByteArray.toHexString(): String =
            joinToString(separator = "") { "%02x".format(it) }

        /**
         * Computes a 32-byte cryptographic digest over [chars] without allocating a JVM String
         * and zeroes the temporary UTF-8 byte buffer immediately in finally.
         */
        fun computeCharsDigest(chars: CharArray): ByteArray {
            if (chars.isEmpty()) return ByteArray(32)
            val utf8Bytes = ZeroizableUtf8Codec.encodeCharsToUtf8Bytes(chars)
            return try {
                java.security.MessageDigest.getInstance("SHA-256").digest(utf8Bytes)
            } finally {
                utf8Bytes.fill(0)
            }
        }
    }

    private val sodium: Sodium by lazy { sodiumFactory() }

    override fun deriveFromPassword(
        passwordBytes: ByteArray,
        existingSalt: ByteArray?
    ): DerivedSecrets {
        require(passwordBytes.isNotEmpty()) { "Password must not be empty" }

        val salt = if (existingSalt != null) {
            require(existingSalt.size == ARGON2_SALT_BYTES) {
                "Salt must be $ARGON2_SALT_BYTES bytes"
            }
            existingSalt.copyOf()
        } else {
            ByteArray(ARGON2_SALT_BYTES).also {
                sodium.randombytes_buf(it, it.size)
            }
        }

        val masterKey = ByteArray(KDF_KEY_BYTES)
        val encryptionSubkey = ByteArray(AEAD_KEY_BYTES)
        val vaultWrapSubkey = ByteArray(AEAD_KEY_BYTES)
        val keyVerifier = ByteArray(VERIFIER_BYTES)
        val fingerprint = ByteArray(8)
        var succeeded = false

        try {
            // Step 1: Password -> 32-byte Master Key via libsodium Argon2id13
            val pwHashRc = sodium.crypto_pwhash(
                masterKey,
                masterKey.size.toLong(),
                passwordBytes,
                passwordBytes.size.toLong(),
                salt,
                PwHash.ARGON2ID_OPSLIMIT_INTERACTIVE,
                NativeLong(PwHash.ARGON2ID_MEMLIMIT_INTERACTIVE.toLong()),
                PwHash.Alg.PWHASH_ALG_ARGON2ID13.value
            )
            check(pwHashRc == 0) { "libsodium crypto_pwhash failed with code $pwHashRc" }

            // Step 2a: Master Key -> 32-byte Message Encryption Subkey (#1)
            val kdfAeadRc = sodium.crypto_kdf_derive_from_key(
                encryptionSubkey,
                encryptionSubkey.size,
                SUBKEY_ID_AEAD,
                KDF_CONTEXT,
                masterKey
            )
            check(kdfAeadRc == 0) { "libsodium crypto_kdf subkey #1 failed with code $kdfAeadRc" }

            // Step 2b: Master Key -> 32-byte Vault Wrapping Subkey (#2)
            val kdfWrapRc = sodium.crypto_kdf_derive_from_key(
                vaultWrapSubkey,
                vaultWrapSubkey.size,
                SUBKEY_ID_VAULT_WRAP,
                KDF_CONTEXT,
                masterKey
            )
            check(kdfWrapRc == 0) { "libsodium crypto_kdf subkey #2 failed with code $kdfWrapRc" }

            // Step 2c: Master Key -> 32-byte Constant-Time Password Verifier (#3)
            val kdfVerifierRc = sodium.crypto_kdf_derive_from_key(
                keyVerifier,
                keyVerifier.size,
                SUBKEY_ID_VERIFIER,
                KDF_CONTEXT,
                masterKey
            )
            check(kdfVerifierRc == 0) { "libsodium crypto_kdf subkey #3 failed with code $kdfVerifierRc" }

            // Step 3: Compute short public fingerprint via libsodium BLAKE2b generic hash
            val hashRc = sodium.crypto_generichash(
                fingerprint,
                fingerprint.size,
                encryptionSubkey,
                encryptionSubkey.size.toLong(),
                null,
                0
            )
            check(hashRc == 0) { "libsodium crypto_generichash failed with code $hashRc" }

            val fpHex = fingerprint.toHexString().uppercase()
            succeeded = true
            return DerivedSecrets(
                salt = salt,
                masterKey = masterKey,
                encryptionSubkey = encryptionSubkey,
                vaultWrapSubkey = vaultWrapSubkey,
                keyVerifier = keyVerifier,
                fingerprintHex = fpHex
            )
        } finally {
            fingerprint.fill(0)
            if (!succeeded) {
                salt.fill(0)
                masterKey.fill(0)
                encryptionSubkey.fill(0)
                vaultWrapSubkey.fill(0)
                keyVerifier.fill(0)
            }
        }
    }

    override fun sealSubkey(subkeyToWrap: ByteArray, vaultWrapSubkey: ByteArray): ByteArray {
        require(subkeyToWrap.size == AEAD_KEY_BYTES) { "Subkey to wrap must be $AEAD_KEY_BYTES bytes" }
        require(vaultWrapSubkey.size == AEAD_KEY_BYTES) { "Wrapping key must be $AEAD_KEY_BYTES bytes" }

        val nonce = ByteArray(AEAD_NPUB_BYTES).also {
            sodium.randombytes_buf(it, it.size)
        }
        val cipherBytes = ByteArray(subkeyToWrap.size + AEAD_ABYTES)
        val cipherLen = LongArray(1)

        try {
            val rc = sodium.crypto_aead_xchacha20poly1305_ietf_encrypt(
                cipherBytes,
                cipherLen,
                subkeyToWrap,
                subkeyToWrap.size.toLong(),
                VAULT_WRAP_AAD,
                VAULT_WRAP_AAD.size.toLong(),
                null,
                nonce,
                vaultWrapSubkey
            )
            check(rc == 0) { "Failed to wrap vault subkey with XChaCha20-Poly1305 (rc=$rc)" }
            val actualLen = cipherLen[0].toInt()
            val packed = ByteArray(nonce.size + actualLen)
            System.arraycopy(nonce, 0, packed, 0, nonce.size)
            System.arraycopy(cipherBytes, 0, packed, nonce.size, actualLen)
            return packed
        } finally {
            nonce.fill(0)
            cipherBytes.fill(0)
        }
    }

    override fun unsealSubkey(wrappedPayload: ByteArray, vaultWrapSubkey: ByteArray): ByteArray? {
        if (vaultWrapSubkey.size != AEAD_KEY_BYTES) return null
        if (wrappedPayload.size != AEAD_NPUB_BYTES + AEAD_KEY_BYTES + AEAD_ABYTES) return null

        val nonce = wrappedPayload.copyOfRange(0, AEAD_NPUB_BYTES)
        val cipherBytes = wrappedPayload.copyOfRange(AEAD_NPUB_BYTES, wrappedPayload.size)
        val unwrapped = ByteArray(AEAD_KEY_BYTES)
        val unwrappedLen = LongArray(1)
        var succeeded = false

        try {
            val rc = sodium.crypto_aead_xchacha20poly1305_ietf_decrypt(
                unwrapped,
                unwrappedLen,
                null,
                cipherBytes,
                cipherBytes.size.toLong(),
                VAULT_WRAP_AAD,
                VAULT_WRAP_AAD.size.toLong(),
                nonce,
                vaultWrapSubkey
            )
            if (rc != 0 || unwrappedLen[0].toInt() != AEAD_KEY_BYTES) {
                return null
            }
            succeeded = true
            return unwrapped
        } finally {
            nonce.fill(0)
            cipherBytes.fill(0)
            if (!succeeded) {
                unwrapped.fill(0)
            }
        }
    }

    override fun encrypt(
        plaintextChars: CharArray,
        encryptionSubkey: ByteArray,
        salt: ByteArray?
    ): EncryptionResult {
        val isV2 = salt != null
        var aad: ByteArray? = null
        var plaintextBytes: ByteArray? = null
        var nonce: ByteArray? = null
        var cipherBytes: ByteArray? = null
        var packed: ByteArray? = null

        return try {
            if (plaintextChars.isEmpty()) {
                return EncryptionResult.Failure("No text selected to encrypt")
            }
            if (encryptionSubkey.size != AEAD_KEY_BYTES) {
                return EncryptionResult.Failure("Invalid encryption key length")
            }
            if (salt != null && salt.size != ARGON2_SALT_BYTES) {
                return EncryptionResult.Failure("Invalid Argon2id salt length")
            }
            if (plaintextChars.size.toLong() > MAX_PLAINTEXT_UTF8_BYTES.toLong()) {
                return EncryptionResult.Failure(
                    "Plaintext exceeds maximum supported CipherKey size ($MAX_PLAINTEXT_UTF8_BYTES UTF-8 bytes / $MAX_TOKEN_CHARS token chars)"
                )
            }

            val encodedPlaintext = try {
                ZeroizableUtf8Codec.encodeCharsToUtf8Bytes(
                    chars = plaintextChars,
                    maxUtf8Bytes = MAX_PLAINTEXT_UTF8_BYTES
                )
            } catch (t: Throwable) {
                return EncryptionResult.Failure(t.message ?: "Invalid UTF-16 input")
            }
            plaintextBytes = encodedPlaintext

            val projectedCk2Chars = calculateProjectedTokenChars(
                plaintextUtf8Bytes = encodedPlaintext.size.toLong(),
                isPortableV2 = true
            )
            val projectedActualChars = calculateProjectedTokenChars(
                plaintextUtf8Bytes = encodedPlaintext.size.toLong(),
                isPortableV2 = isV2
            )
            if (encodedPlaintext.size > MAX_PLAINTEXT_UTF8_BYTES ||
                projectedCk2Chars > MAX_TOKEN_CHARS.toLong() ||
                projectedActualChars > MAX_TOKEN_CHARS.toLong()
            ) {
                return EncryptionResult.Failure(
                    "Plaintext exceeds maximum supported CipherKey size ($MAX_PLAINTEXT_UTF8_BYTES UTF-8 bytes / $MAX_TOKEN_CHARS token chars)"
                )
            }

            val inputLen = plaintextChars.size
            val activeAad = if (salt != null) buildV2Aad(salt) else AEAD_ASSOCIATED_DATA_V1
            aad = activeAad
            val activeNonce = ByteArray(AEAD_NPUB_BYTES).also {
                sodium.randombytes_buf(it, it.size)
            }
            nonce = activeNonce
            val activeCipherBytes = ByteArray(encodedPlaintext.size + AEAD_ABYTES)
            cipherBytes = activeCipherBytes
            val cipherLen = LongArray(1)

            val rc = sodium.crypto_aead_xchacha20poly1305_ietf_encrypt(
                activeCipherBytes,
                cipherLen,
                encodedPlaintext,
                encodedPlaintext.size.toLong(),
                activeAad,
                activeAad.size.toLong(),
                null,
                activeNonce,
                encryptionSubkey
            )
            if (rc != 0) {
                EncryptionResult.Failure("libsodium AEAD encryption failed (rc=$rc)")
            } else {
                val actualCipherLen = cipherLen[0].toInt()
                val saltLen = salt?.size ?: 0
                val packedBuf = ByteArray(saltLen + activeNonce.size + actualCipherLen)
                packed = packedBuf
                if (salt != null) {
                    System.arraycopy(salt, 0, packedBuf, 0, saltLen)
                }
                System.arraycopy(activeNonce, 0, packedBuf, saltLen, activeNonce.size)
                System.arraycopy(activeCipherBytes, 0, packedBuf, saltLen + activeNonce.size, actualCipherLen)

                val encoded = Base64.encodeToString(
                    packedBuf,
                    Base64.URL_SAFE or Base64.NO_WRAP or Base64.NO_PADDING
                )
                val prefix = if (isV2) ENVELOPE_PREFIX_V2 else ENVELOPE_PREFIX_V1
                val token = "$prefix$encoded"
                if (token.length > MAX_TOKEN_CHARS) {
                    EncryptionResult.Failure(
                        "Encrypted token exceeds maximum supported length ($MAX_TOKEN_CHARS chars)"
                    )
                } else {
                    EncryptionResult.Success(
                        ciphertext = token,
                        noncePreviewHex = activeNonce.take(6).toByteArray().toHexString().uppercase(),
                        inputCharCount = inputLen
                    )
                }
            }
        } catch (t: Throwable) {
            EncryptionResult.Failure(t.message ?: "Encryption error")
        } finally {
            plaintextChars.fill('\u0000')
            plaintextBytes?.fill(0)
            nonce?.fill(0)
            cipherBytes?.fill(0)
            packed?.fill(0)
            if (isV2) aad?.fill(0)
        }
    }

    override fun decrypt(ciphertextToken: String, encryptionSubkey: ByteArray): DecryptionResult {
        val trimmed = ciphertextToken.trim()
        if (trimmed.length > MAX_TOKEN_CHARS) {
            return DecryptionResult.Failure(
                reason = "CipherKey token exceeds maximum supported length ($MAX_TOKEN_CHARS chars)",
                isAuthFailure = false
            )
        }
        val isV2 = trimmed.startsWith(ENVELOPE_PREFIX_V2)
        val isV1 = trimmed.startsWith(ENVELOPE_PREFIX_V1)
        if (!isV2 && !isV1) {
            return DecryptionResult.Failure(
                reason = "Selection is not a CipherKey ($ENVELOPE_PREFIX_V2/$ENVELOPE_PREFIX_V1) token",
                isAuthFailure = false
            )
        }
        if (encryptionSubkey.size != AEAD_KEY_BYTES) {
            return DecryptionResult.Failure(
                reason = "Invalid decryption key length",
                isAuthFailure = false
            )
        }

        val prefix = if (isV2) ENVELOPE_PREFIX_V2 else ENVELOPE_PREFIX_V1
        val payloadB64 = trimmed.removePrefix(prefix)
        val packed = decodeBase64Payload(payloadB64)
            ?: return DecryptionResult.Failure(
                reason = "Malformed Base64 ciphertext",
                isAuthFailure = false
            )

        val minSize = if (isV2) {
            ARGON2_SALT_BYTES + AEAD_NPUB_BYTES + AEAD_ABYTES
        } else {
            AEAD_NPUB_BYTES + AEAD_ABYTES
        }

        if (packed.size < minSize) {
            packed.fill(0)
            return DecryptionResult.Failure(
                reason = "Ciphertext payload too short",
                isAuthFailure = false
            )
        }

        val saltOffset = if (isV2) ARGON2_SALT_BYTES else 0
        val salt = if (isV2) packed.copyOfRange(0, ARGON2_SALT_BYTES) else ByteArray(0)
        val nonce = packed.copyOfRange(saltOffset, saltOffset + AEAD_NPUB_BYTES)
        val cipherBytes = packed.copyOfRange(saltOffset + AEAD_NPUB_BYTES, packed.size)
        val aad = if (isV2) buildV2Aad(salt) else AEAD_ASSOCIATED_DATA_V1
        val decryptedBytes = ByteArray(cipherBytes.size - AEAD_ABYTES)
        val decryptedLen = LongArray(1)

        return try {
            val rc = sodium.crypto_aead_xchacha20poly1305_ietf_decrypt(
                decryptedBytes,
                decryptedLen,
                null,
                cipherBytes,
                cipherBytes.size.toLong(),
                aad,
                aad.size.toLong(),
                nonce,
                encryptionSubkey
            )
            if (rc != 0) {
                DecryptionResult.Failure(
                    reason = "Authentication failed — wrong passphrase or corrupted token",
                    isAuthFailure = true
                )
            } else {
                val actualLen = decryptedLen[0].toInt()
                val exactPlainBytes = decryptedBytes.copyOfRange(0, actualLen)
                try {
                    val zeroizableChars = ZeroizableUtf8Codec.decodeUtf8BytesToZeroizableChars(exactPlainBytes)
                    DecryptionResult.Success(
                        plaintext = zeroizableChars,
                        isPortableV2 = isV2,
                        saltBytes = salt.copyOf()
                    )
                } catch (e: IllegalArgumentException) {
                    // AEAD MAC verification succeeded, so passphrase is valid; payload is non-UTF-8 binary.
                    DecryptionResult.Failure(
                        reason = e.message ?: "Malformed UTF-8 byte sequence in decrypted payload",
                        isAuthFailure = false
                    )
                }
            }
        } catch (t: Throwable) {
            DecryptionResult.Failure(
                reason = t.message ?: "Decryption error",
                isAuthFailure = false
            )
        } finally {
            packed.fill(0)
            salt.fill(0)
            nonce.fill(0)
            cipherBytes.fill(0)
            decryptedBytes.fill(0)
            if (isV2) aad.fill(0)
        }
    }

    override fun inspectEnvelope(token: String): CiphertextMetadata? {
        val trimmed = token.trim()
        val isV2 = trimmed.startsWith(ENVELOPE_PREFIX_V2)
        val isV1 = trimmed.startsWith(ENVELOPE_PREFIX_V1)
        if (!isV2 && !isV1) return null

        val prefix = if (isV2) ENVELOPE_PREFIX_V2 else ENVELOPE_PREFIX_V1
        if (trimmed.length > MAX_TOKEN_CHARS) {
            return CiphertextMetadata(
                prefix = prefix,
                nonceHex = "Exceeds limit",
                totalPayloadBytes = 0,
                isValidEnvelope = false,
                isPortableV2 = isV2
            )
        }

        val payloadB64 = trimmed.removePrefix(prefix)
        val decoded = decodeBase64Payload(payloadB64)
            ?: return CiphertextMetadata(
                prefix = prefix,
                nonceHex = "Invalid Base64",
                totalPayloadBytes = 0,
                isValidEnvelope = false,
                isPortableV2 = isV2
            )
        try {
            val minSize = if (isV2) {
                ARGON2_SALT_BYTES + AEAD_NPUB_BYTES + AEAD_ABYTES
            } else {
                AEAD_NPUB_BYTES + AEAD_ABYTES
            }
            if (decoded.size < minSize) {
                return CiphertextMetadata(
                    prefix = prefix,
                    nonceHex = "Truncated",
                    totalPayloadBytes = decoded.size,
                    isValidEnvelope = false,
                    isPortableV2 = isV2
                )
            }
            val salt = if (isV2) decoded.copyOfRange(0, ARGON2_SALT_BYTES) else ByteArray(0)
            val nonceOffset = if (isV2) ARGON2_SALT_BYTES else 0
            val nonce = decoded.copyOfRange(nonceOffset, nonceOffset + AEAD_NPUB_BYTES)
            val nonceHex = nonce.toHexString().uppercase()
            nonce.fill(0)
            val envelopeDigestHex = if (isV2) {
                MessageDigest.getInstance("SHA-256").digest(trimmed.toByteArray()) /*MUTATION-P2*/.copyOf(ENVELOPE_DIGEST_BYTES)
                    .joinToString("") { "%02x".format(it) }
            } else {
                ""
            }
            return CiphertextMetadata(
                prefix = prefix,
                nonceHex = nonceHex,
                totalPayloadBytes = decoded.size,
                isValidEnvelope = true,
                saltBytes = salt,
                saltHex = salt.toHexString().uppercase(),
                isPortableV2 = isV2,
                envelopeDigestHex = envelopeDigestHex
            )
        } finally {
            decoded.fill(0)
        }
    }

    private fun decodeBase64Payload(payloadB64: String): ByteArray? {
        if (payloadB64.isEmpty()) return null
        val isUrlSafe = URL_SAFE_B64_REGEX.matches(payloadB64)
        val isStd = !isUrlSafe && STD_B64_REGEX.matches(payloadB64)
        if (!isUrlSafe && !isStd) return null

        val unpaddedLen = payloadB64.trimEnd('=').length
        val padCount = payloadB64.length - unpaddedLen
        if (unpaddedLen % 4 == 1) return null
        if (padCount > 0) {
            val expectedPad = (4 - (unpaddedLen % 4)) % 4
            if (padCount != expectedPad) return null
        }

        val flags = if (isUrlSafe) {
            Base64.URL_SAFE or Base64.NO_WRAP
        } else {
            Base64.NO_WRAP
        }
        return try {
            val decoded = Base64.decode(payloadB64, flags)
            // Verify canonical trailing bits when unpadded/padded
            val reencoded = Base64.encodeToString(
                decoded,
                (if (isUrlSafe) Base64.URL_SAFE else 0) or Base64.NO_WRAP or Base64.NO_PADDING
            )
            val strippedInput = payloadB64.trimEnd('=')
            if (reencoded != strippedInput) {
                decoded.fill(0)
                return null
            }
            decoded
        } catch (_: IllegalArgumentException) {
            null
        }
    }

    private fun buildV2Aad(salt: ByteArray): ByteArray {
        val aad = ByteArray(AEAD_ASSOCIATED_DATA_V2_PREFIX.size + salt.size)
        System.arraycopy(AEAD_ASSOCIATED_DATA_V2_PREFIX, 0, aad, 0, AEAD_ASSOCIATED_DATA_V2_PREFIX.size)
        System.arraycopy(salt, 0, aad, AEAD_ASSOCIATED_DATA_V2_PREFIX.size, salt.size)
        return aad
    }
}

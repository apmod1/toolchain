package com.example.ime

import android.os.SystemClock
import com.example.crypto.DecryptionResult
import com.example.crypto.LibsodiumEngine
import com.example.crypto.LibsodiumEngine.Companion.toHexString
import com.example.crypto.SecureVaultRepository
import com.example.crypto.SensitiveStateGateParticipant
import com.example.crypto.VaultStatus
import com.example.crypto.ZeroizableChars
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

data class EphemeralPeekUiState(
    val isVisible: Boolean = false,
    val isRevealed: Boolean = false,
    val secretBuffer: ZeroizableChars? = null,
    val isPortableV2: Boolean = true,
    val tokenSaltPreview: String = "",
    val remainingMillis: Long = 0L,
    val totalTimeoutMillis: Long = EphemeralPeekController.PEEK_TIMEOUT_MILLIS,
    val isPassphrasePromptActive: Boolean = false,
    val passphraseLength: Int = 0,
    val isUnicodeHexMode: Boolean = false,
    val unicodeHexLength: Int = 0,
    val unicodeHexInput: String = "",
    val pendingToken: String? = null,
    val isBusy: Boolean = false,
    val errorBanner: String? = null,
    /**
     * Monotonic count of passphrase-prompt closures (Finding B5). It is advanced by the controller's
     * single state write path every time [isPassphrasePromptActive] goes from true to false, whatever
     * the cause (cancel, submit, lock, expiry, teardown, a superseding request). Consumers key
     * transient UI state on it so the reset is delivered in the same emission as the closure, and it
     * survives StateFlow conflation of a close followed by a reopen.
     */
    val promptCloseSequence: Long = 0L
)

/**
 * Where a key, Backspace or Enter came from (follow-up Finding 1.2). The routing decision is made from the origin,
 * not from whatever the prompt state happens to be when the event is finally processed.
 *
 * Without it, a key pressed while the passphrase prompt was on screen but processed after a lock, expiry or cancel
 * had closed it was reinterpreted as ordinary typing and committed to the host editor, which can put a passphrase
 * character into another app; a stale Backspace deleted host text and a stale Enter could submit a host form.
 */
sealed interface KeyOrigin {
    /** Ordinary typing: no passphrase prompt was on screen when the key was pressed. Goes to the host editor. */
    object Host : KeyOrigin

    /**
     * Pressed while a passphrase prompt was on screen. [promptCloseSequence] identifies that prompt: it is the value of
     * [EphemeralPeekUiState.promptCloseSequence] the user's screen was showing. If that prompt is no longer the current
     * one the event is discarded; it is never forwarded to the host.
     */
    data class Passphrase(val promptCloseSequence: Long) : KeyOrigin
}

/** The origin of an event pressed while [state] was what the user saw. */
fun keyOriginOf(state: EphemeralPeekUiState): KeyOrigin =
    if (state.isPassphrasePromptActive) KeyOrigin.Passphrase(state.promptCloseSequence) else KeyOrigin.Host

/**
 * The only writer of [EphemeralPeekUiState] inside [EphemeralPeekController]. Every replacement
 * carries [EphemeralPeekUiState.promptCloseSequence] forward from the previous state and advances it
 * exactly once when the passphrase prompt closes, so no call site can forget it or reset it by
 * constructing a fresh state object.
 */
private class PeekStateHolder(initial: EphemeralPeekUiState) {
    private val flow = MutableStateFlow(initial)
    val stateFlow: StateFlow<EphemeralPeekUiState> = flow.asStateFlow()

    var value: EphemeralPeekUiState
        get() = flow.value
        set(next) {
            flow.update { previous -> withCarriedCloseSequence(previous, next) }
        }

    fun update(transform: (EphemeralPeekUiState) -> EphemeralPeekUiState) {
        flow.update { previous -> withCarriedCloseSequence(previous, transform(previous)) }
    }

    private fun withCarriedCloseSequence(
        previous: EphemeralPeekUiState,
        next: EphemeralPeekUiState
    ): EphemeralPeekUiState {
        val promptClosed = previous.isPassphrasePromptActive && !next.isPassphrasePromptActive
        return next.copy(
            promptCloseSequence = previous.promptCloseSequence + if (promptClosed) 1L else 0L
        )
    }
}

class EphemeralPeekController(
    private val scope: CoroutineScope,
    private val vaultRepository: SecureVaultRepository,
    private val peekTimeoutMillis: Long = PEEK_TIMEOUT_MILLIS,
    clockMillis: (() -> Long)? = null
) : SensitiveStateGateParticipant {
    companion object {
        const val PEEK_TIMEOUT_MILLIS = 15_000L
        const val TICK_MILLIS = 100L
        private const val INITIAL_PASSPHRASE_CAPACITY = 128
        const val MAX_PASSPHRASE_CAPACITY = 4096
        private const val MAX_UNICODE_HEX_DIGITS = 6
    }

    /**
     * Independently owned, synchronously wipeable holder for a submitted passphrase copy and salt
     * (Finding A4). Ensures that even if a queued coroutine is cancelled before its body starts on
     * a paused or delayed dispatcher, the copied passphrase and salt are deterministically zeroed.
     */
    internal class PendingPassphraseSubmission(
        val passphraseChars: CharArray,
        val saltBytes: ByteArray
    ) {
        private val lock = Any()
        private var workingPassphraseCopy: CharArray? = null

        @Volatile
        var isWiped: Boolean = false
            private set

        fun acquireWorkingPassphraseCopy(): CharArray? = synchronized(lock) {
            if (isWiped) return null
            val copy = passphraseChars.copyOf()
            passphraseChars.fill('\u0000')
            workingPassphraseCopy = copy
            copy
        }

        fun copySaltBytesIfActive(): ByteArray = synchronized(lock) {
            if (isWiped) ByteArray(0) else saltBytes.copyOf()
        }

        fun wipe() = synchronized(lock) {
            isWiped = true
            passphraseChars.fill('\u0000')
            workingPassphraseCopy?.fill('\u0000')
            workingPassphraseCopy = null
            saltBytes.fill(0)
        }

        fun isZeroed(): Boolean = synchronized(lock) {
            passphraseChars.all { it == '\u0000' } &&
                (workingPassphraseCopy?.all { it == '\u0000' } ?: true) &&
                saltBytes.all { it == 0.toByte() }
        }
    }

    private val hasCustomClock: Boolean = clockMillis != null
    private val clockMillis: () -> Long = clockMillis ?: { SystemClock.elapsedRealtime() }

    private val _state = PeekStateHolder(EphemeralPeekUiState(totalTimeoutMillis = peekTimeoutMillis))
    val state: StateFlow<EphemeralPeekUiState> = _state.stateFlow

    /**
     * Inner lock for sensitive typing/prompt/peek state.
     * Lock hierarchy: `SecureVaultRepository.sessionLock` (via `withSecurityGate`) -> `secretLock`.
     * Never call `vaultRepository.withSecurityGate` or `vaultRepository.lockVault` while holding `secretLock`.
     */
    private val secretLock = Any()

    private var countdownJob: Job? = null
    private var activeDecryptJob: Job? = null

    @Volatile
    private var requestGeneration: Long = 0L

    @Volatile
    private var peekStartClockMillis: Long = 0L

    @Volatile
    private var peekDeadlineMillis: Long = 0L

    @Volatile
    private var virtualFallbackElapsedMillis: Long = 0L

    private var passphraseBuffer = CharArray(INITIAL_PASSPHRASE_CAPACITY)
    private var passphraseCursor = 0
    private var pendingSaltBytes: ByteArray? = null
    private val unicodeHexChars = CharArray(MAX_UNICODE_HEX_DIGITS)
    private var unicodeHexCursor = 0

    @Volatile
    private var pendingSubmission: PendingPassphraseSubmission? = null

    @Volatile
    private var promptLockSeq: Long = -1L

    @Volatile
    private var promptClearEpoch: Long = -1L

    @Volatile
    internal var lastSubmissionForTest: PendingPassphraseSubmission? = null // MUTATION M3

    private var activePeekGeneration: Long = -1L
    private var activePeekLockSeq: Long = -1L
    private var activePeekClearEpoch: Long = -1L
    private var activePeekMilestoneRecorded: Boolean = false

    init {
        vaultRepository.registerSensitiveStateParticipant(this)
    }

    fun hasActiveWork(): Boolean {
        val st = _state.value
        return activeDecryptJob?.isActive == true ||
            countdownJob?.isActive == true ||
            pendingSubmission != null ||
            st.isVisible ||
            st.isPassphrasePromptActive ||
            st.isBusy
    }

    private fun closeActivePeekOnlyLocked(): Job? {
        val timerToCancel = countdownJob
        countdownJob = null
        peekStartClockMillis = 0L
        peekDeadlineMillis = 0L
        virtualFallbackElapsedMillis = 0L
        activePeekGeneration = -1L
        activePeekLockSeq = -1L
        activePeekClearEpoch = -1L
        activePeekMilestoneRecorded = false
        _state.value.secretBuffer?.wipe()
        if (_state.value.isVisible || _state.value.secretBuffer != null || _state.value.isRevealed) {
            _state.update {
                it.copy(
                    isVisible = false,
                    isRevealed = false,
                    secretBuffer = null,
                    remainingMillis = 0L
                )
            }
        }
        return timerToCancel
    }

    /**
     * Invoked synchronously inside `SecureVaultRepository`'s `sessionLock` during `lockVault()`,
     * session expiry, or authorized `clearVault()` BEFORE the lock/clear call returns (Finding B6).
     */
    override fun onSynchronousSecurityGateInvalidationLocked(): List<Job> = synchronized(secretLock) {
        requestGeneration++

        val decryptToCancel = activeDecryptJob
        activeDecryptJob = null

        val timerToCancel = countdownJob
        countdownJob = null

        peekStartClockMillis = 0L
        peekDeadlineMillis = 0L
        virtualFallbackElapsedMillis = 0L
        promptLockSeq = -1L
        promptClearEpoch = -1L
        activePeekGeneration = -1L
        activePeekLockSeq = -1L
        activePeekClearEpoch = -1L
        activePeekMilestoneRecorded = false

        wipePassphraseBufferLocked()
        wipeUnicodeHexBufferLocked()
        pendingSaltBytes?.fill(0)
        pendingSaltBytes = null
        pendingSubmission?.wipe()
        pendingSubmission = null

        _state.value.secretBuffer?.wipe()
        _state.value = EphemeralPeekUiState(totalTimeoutMillis = peekTimeoutMillis)

        listOfNotNull(decryptToCancel, timerToCancel)
    }

    /**
     * Centralized synchronous scrub routine (Findings A3, A4, B6).
     * Acquires the shared Sensitive-State Security Gate so that scrub and publication are
     * mutually exclusive across threads, then cancels any extracted jobs outside the gate.
     */
    private fun resetAndScrubAllSynchronously() {
        val jobsToCancel = vaultRepository.withSecurityGate { _, _, _ ->
            onSynchronousSecurityGateInvalidationLocked()
        }
        jobsToCancel.forEach { it.cancel() }
    }

    fun decryptSelection(
        selectedText: String,
        isPasswordField: Boolean,
        vaultStatus: VaultStatus,
        onRequireVaultSetup: () -> Unit,
        onError: (String) -> Unit
    ) {
        vaultRepository.registerSensitiveStateParticipant(this)
        // Finding A3: Always cancel any prior job, increment generation, wipe pending prompt/passphrase,
        // and scrub any visible peek BEFORE running input validation checks.
        resetAndScrubAllSynchronously()

        if (isPasswordField) {
            onError("Decryption disabled inside password fields")
            return
        }
        val trimmedToken = selectedText.trim()
        if (trimmedToken.isEmpty()) {
            onError("Select encrypted CK2: or CK1: text first")
            return
        }
        if (trimmedToken.length > LibsodiumEngine.MAX_TOKEN_CHARS) {
            onError("Selection exceeds maximum supported token size")
            return
        }
        if (LibsodiumEngine.countEncryptedTokens(trimmedToken) > 1) {
            onError("Multiple tokens selected — highlight 1 token to decrypt")
            return
        }

        val (generation, lockSeqAtStart, clearEpochAtStart) = vaultRepository.withSecurityGate { lockSeq, clearEpoch, _ ->
            synchronized(secretLock) {
                val gen = ++requestGeneration
                _state.update { it.copy(isBusy = true, errorBanner = null) }
                Triple(gen, lockSeq, clearEpoch)
            }
        }

        val job = scope.launch {
            val meta = vaultRepository.inspectEnvelopeAsync(trimmedToken)
            if (!isActive ||
                generation != requestGeneration ||
                vaultRepository.currentLockEventSequence() != lockSeqAtStart ||
                vaultRepository.currentClearEpochSequence() != clearEpochAtStart
            ) {
                if (generation == requestGeneration) resetAndScrubAllSynchronously()
                return@launch
            }
            if (meta == null || !meta.isValidEnvelope) {
                _state.update { it.copy(isBusy = false) }
                onError("Selection is not a valid CipherKey token")
                return@launch
            }

            val isLocalSaltMatch = meta.isPortableV2 && vaultRepository.isLocalVaultSalt(meta.saltBytes)
            val isForeignPortable = meta.isPortableV2 && !isLocalSaltMatch

            val lockoutRemaining = if (isForeignPortable) {
                vaultRepository.getForeignLockoutRemainingMillis()
            } else {
                vaultRepository.getLockoutRemainingMillis()
            }
            if (!isActive ||
                generation != requestGeneration ||
                vaultRepository.currentLockEventSequence() != lockSeqAtStart ||
                vaultRepository.currentClearEpochSequence() != clearEpochAtStart
            ) {
                if (generation == requestGeneration) resetAndScrubAllSynchronously()
                return@launch
            }
            if (lockoutRemaining > 0L) {
                _state.update { it.copy(isBusy = false) }
                val sec = ((lockoutRemaining + 999L) / 1000L).coerceAtLeast(1L)
                onError("Locked out for ${sec}s due to repeated failures")
                return@launch
            }

            if (meta.isPortableV2) {
                if (vaultStatus.isConfigured && vaultStatus.isUnlocked && isLocalSaltMatch) {
                    _state.update { it.copy(isBusy = true, errorBanner = null) }
                    val result = vaultRepository.decryptText(trimmedToken)
                    var transferredToPeekLease = false
                    try {
                        if (!isActive ||
                            generation != requestGeneration ||
                            vaultRepository.currentLockEventSequence() != lockSeqAtStart ||
                            vaultRepository.currentClearEpochSequence() != clearEpochAtStart
                        ) {
                            if (generation == requestGeneration) resetAndScrubAllSynchronously()
                            return@launch
                        }
                        transferredToPeekLease = publishDecryptionResultAtomically(
                            result = result,
                            fallbackSaltBytes = meta.saltBytes,
                            expectedGeneration = generation,
                            expectedLockSeq = lockSeqAtStart,
                            expectedClearEpoch = clearEpochAtStart,
                            requiresLocalSession = true,
                            onError = onError
                        )
                    } finally {
                        if (!transferredToPeekLease && result is DecryptionResult.Success) {
                            result.wipe()
                        }
                    }
                } else {
                    openPassphrasePromptAtomically(
                        trimmedToken = trimmedToken,
                        isPortableV2 = true,
                        saltBytes = meta.saltBytes,
                        tokenSaltPreview = formatSaltPreview(meta.saltBytes),
                        expectedGeneration = generation,
                        expectedLockSeq = lockSeqAtStart,
                        expectedClearEpoch = clearEpochAtStart
                    )
                }
            } else {
                // Legacy CK1 token
                if (!vaultStatus.isConfigured) {
                    _state.update { it.copy(isBusy = false) }
                    onError("Set a master password in CipherKey Vault first")
                    onRequireVaultSetup()
                    return@launch
                }
                if (vaultStatus.isUnlocked) {
                    _state.update { it.copy(isBusy = true, errorBanner = null) }
                    val result = vaultRepository.decryptText(trimmedToken)
                    var transferredToPeekLease = false
                    try {
                        if (!isActive ||
                            generation != requestGeneration ||
                            vaultRepository.currentLockEventSequence() != lockSeqAtStart ||
                            vaultRepository.currentClearEpochSequence() != clearEpochAtStart
                        ) {
                            if (generation == requestGeneration) resetAndScrubAllSynchronously()
                            return@launch
                        }
                        transferredToPeekLease = publishDecryptionResultAtomically(
                            result = result,
                            fallbackSaltBytes = ByteArray(0),
                            expectedGeneration = generation,
                            expectedLockSeq = lockSeqAtStart,
                            expectedClearEpoch = clearEpochAtStart,
                            requiresLocalSession = true,
                            onError = onError
                        )
                    } finally {
                        if (!transferredToPeekLease && result is DecryptionResult.Success) {
                            result.wipe()
                        }
                    }
                } else {
                    openPassphrasePromptAtomically(
                        trimmedToken = trimmedToken,
                        isPortableV2 = false,
                        saltBytes = ByteArray(0),
                        tokenSaltPreview = "Local Vault",
                        expectedGeneration = generation,
                        expectedLockSeq = lockSeqAtStart,
                        expectedClearEpoch = clearEpochAtStart
                    )
                }
            }
        }
        synchronized(secretLock) {
            if (requestGeneration == generation) {
                activeDecryptJob = job
            } else {
                job.cancel()
            }
        }
    }

    private fun isPromptGateValidLocked(currentLockSeq: Long, currentClearEpoch: Long): Boolean {
        val current = _state.value
        return current.isPassphrasePromptActive &&
            promptLockSeq >= 0L &&
            promptClearEpoch >= 0L &&
            currentLockSeq == promptLockSeq &&
            currentClearEpoch == promptClearEpoch
    }

    /**
     * True when [origin]'s prompt is still the current one: the prompt is active and has not been closed, and possibly
     * replaced by a newer prompt, since the user pressed the key. Caller holds the gate and [secretLock].
     */
    private fun isOriginPromptCurrentLocked(origin: KeyOrigin.Passphrase, current: EphemeralPeekUiState): Boolean =
        current.isPassphrasePromptActive && current.promptCloseSequence == origin.promptCloseSequence

    /**
     * A key from the keyboard, routed by [origin] (follow-up Finding 1.2).
     *  - [KeyOrigin.Host]: forwarded to the host editor through [fallbackCommitToHost].
     *  - [KeyOrigin.Passphrase]: appended to the passphrase (or unicode-hex) buffer if that prompt is still the current
     *    one and its lock sequence is valid; otherwise DISCARDED. It is never forwarded to the host, whatever closed
     *    the prompt (lock, expiry, cancel, window hidden, a newer prompt).
     */
    fun onKeyCommit(
        text: String,
        origin: KeyOrigin,
        onBufferLimitExceeded: ((String) -> Unit)? = null,
        fallbackCommitToHost: (String) -> Unit
    ) {
        var shouldFallbackToHost = false
        var limitReached = false
        val jobsToCancel = vaultRepository.withSecurityGate(
            enforceSessionExpiry = false
        ) { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                val current = _state.value
                if (origin is KeyOrigin.Host) {
                    shouldFallbackToHost = true
                    emptyList()
                } else if (!isOriginPromptCurrentLocked(origin as KeyOrigin.Passphrase, current)) {
                    // The prompt the user saw is gone or has been replaced: drop the key, never type it into the host.
                    emptyList()
                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {
                    onSynchronousSecurityGateInvalidationLocked()
                } else if (current.isUnicodeHexMode) {
                    for (ch in text) {
                        appendUnicodeHexCharLocked(ch)
                    }
                    val newHexLen = unicodeHexCursor
                    _state.update {
                        it.copy(
                            unicodeHexLength = newHexLen,
                            unicodeHexInput = "•".repeat(newHexLen)
                        )
                    }
                    emptyList()
                } else {
                    for (ch in text) {
                        if (!appendPassphraseCharLocked(ch)) {
                            limitReached = true
                            break
                        }
                    }
                    val newPassLen = passphraseCursor
                    _state.update { it.copy(passphraseLength = newPassLen) }
                    emptyList()
                }
            }
        }
        jobsToCancel.forEach { it.cancel() }
        if (limitReached) {
            onBufferLimitExceeded?.invoke("Passphrase reached $MAX_PASSPHRASE_CAPACITY character limit")
        }
        if (shouldFallbackToHost) {
            fallbackCommitToHost(text)
        }
    }

    /**
     * Entry-snapshot form: the origin is the prompt state at the moment of this call, read BEFORE waiting for the
     * gate, so a key that is already waiting when a lock lands is still passphrase-origin and is discarded. It cannot
     * know what the user's screen showed; the keyboard UI passes that through the overload above.
     */
    fun onKeyCommit(
        text: String,
        onBufferLimitExceeded: ((String) -> Unit)? = null,
        fallbackCommitToHost: (String) -> Unit
    ) {
        onKeyCommit(text, keyOriginOf(_state.value), onBufferLimitExceeded, fallbackCommitToHost)
    }

    fun onKeyCommit(text: String, fallbackCommitToHost: (String) -> Unit) {
        onKeyCommit(text = text, onBufferLimitExceeded = null, fallbackCommitToHost = fallbackCommitToHost)
    }

    fun toggleUnicodeHexMode() {
        val jobsToCancel = vaultRepository.withSecurityGate(
            enforceSessionExpiry = false
        ) { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                val current = _state.value
                if (!current.isPassphrasePromptActive) {
                    emptyList()
                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {
                    onSynchronousSecurityGateInvalidationLocked()
                } else {
                    wipeUnicodeHexBufferLocked()
                    _state.update {
                        it.copy(
                            isUnicodeHexMode = !it.isUnicodeHexMode,
                            unicodeHexLength = 0,
                            unicodeHexInput = ""
                        )
                    }
                    emptyList()
                }
            }
        }
        jobsToCancel.forEach { it.cancel() }
    }

    fun commitUnicodeHexCodePoint(
        onError: (String) -> Unit,
        onBufferLimitExceeded: ((String) -> Unit)? = null
    ) {
        var errorMessage: String? = null
        var limitExceeded = false
        val jobsToCancel = vaultRepository.withSecurityGate(
            enforceSessionExpiry = false
        ) { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                val current = _state.value
                if (!current.isPassphrasePromptActive || !current.isUnicodeHexMode) {
                    emptyList()
                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {
                    onSynchronousSecurityGateInvalidationLocked()
                } else if (unicodeHexCursor == 0) {
                    errorMessage = "Enter 1–6 hex digits (e.g. 00E9 for é)"
                    emptyList()
                } else {
                    val codePoint = parseHexCodePoint(unicodeHexChars, unicodeHexCursor)
                    if (codePoint == null || !Character.isValidCodePoint(codePoint) ||
                        (codePoint <= Char.MAX_VALUE.code && Character.isSurrogate(codePoint.toChar()))
                    ) {
                        wipeUnicodeHexBufferLocked()
                        _state.update { it.copy(unicodeHexLength = 0, unicodeHexInput = "") }
                        errorMessage = "Invalid Unicode code point (must be 0000..10FFFF, non-surrogate)"
                        emptyList()
                    } else {
                        val utf16Chars = Character.toChars(codePoint)
                        try {
                            if (passphraseCursor + utf16Chars.size > MAX_PASSPHRASE_CAPACITY) {
                                limitExceeded = true
                            } else {
                                for (ch in utf16Chars) {
                                    appendPassphraseCharLocked(ch)
                                }
                                val updatedLength = passphraseCursor
                                _state.update {
                                    it.copy(
                                        passphraseLength = updatedLength,
                                        isUnicodeHexMode = false,
                                        unicodeHexLength = 0,
                                        unicodeHexInput = ""
                                    )
                                }
                            }
                        } finally {
                            utf16Chars.fill('\u0000')
                            wipeUnicodeHexBufferLocked()
                        }
                        emptyList()
                    }
                }
            }
        }
        jobsToCancel.forEach { it.cancel() }
        errorMessage?.let { onError(it) }
        if (limitExceeded) {
            onBufferLimitExceeded?.invoke("Passphrase reached $MAX_PASSPHRASE_CAPACITY character limit")
        }
    }

    /** Entry-snapshot form; see the matching [onKeyCommit] overload. */
    fun onBackspace(fallbackBackspaceHost: () -> Unit) {
        onBackspace(keyOriginOf(_state.value), fallbackBackspaceHost)
    }

    /** Backspace routed by [origin], like [onKeyCommit]: a stale passphrase-origin Backspace is discarded, never sent to the host. */
    fun onBackspace(origin: KeyOrigin, fallbackBackspaceHost: () -> Unit) {
        var shouldFallbackToHost = false
        val jobsToCancel = vaultRepository.withSecurityGate(
            enforceSessionExpiry = false
        ) { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                val current = _state.value
                if (origin is KeyOrigin.Host) {
                    shouldFallbackToHost = true
                    emptyList()
                } else if (!isOriginPromptCurrentLocked(origin as KeyOrigin.Passphrase, current)) {
                    emptyList()
                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {
                    onSynchronousSecurityGateInvalidationLocked()
                } else if (current.isUnicodeHexMode) {
                    var hadDigits = false
                    if (unicodeHexCursor > 0) {
                        hadDigits = true
                        unicodeHexCursor--
                        unicodeHexChars[unicodeHexCursor] = '\u0000'
                    }
                    val remainingDigits = unicodeHexCursor
                    if (hadDigits) {
                        _state.update {
                            it.copy(
                                unicodeHexLength = remainingDigits,
                                unicodeHexInput = "•".repeat(remainingDigits)
                            )
                        }
                    } else {
                        _state.update {
                            it.copy(isUnicodeHexMode = false, unicodeHexLength = 0, unicodeHexInput = "")
                        }
                    }
                    emptyList()
                } else {
                    if (passphraseCursor > 0) {
                        passphraseCursor--
                        passphraseBuffer[passphraseCursor] = '\u0000'
                    }
                    val remainingChars = passphraseCursor
                    _state.update { it.copy(passphraseLength = remainingChars) }
                    emptyList()
                }
            }
        }
        jobsToCancel.forEach { it.cancel() }
        if (shouldFallbackToHost) {
            fallbackBackspaceHost()
        }
    }

    /** Entry-snapshot form; see the matching [onKeyCommit] overload. */
    fun onEnter(fallbackEnterHost: () -> Unit, onError: (String) -> Unit) {
        onEnter(keyOriginOf(_state.value), fallbackEnterHost, onError)
    }

    /**
     * Enter routed by [origin], like [onKeyCommit]. A stale passphrase-origin Enter is discarded: forwarded to the
     * host it would perform the editor action (send, go, search) or insert a newline in an app the user never meant.
     */
    fun onEnter(origin: KeyOrigin, fallbackEnterHost: () -> Unit, onError: (String) -> Unit) {
        var action = 0 // 0 = none/invalidated/discarded, 1 = fallbackHost, 2 = commitHex, 3 = submitPassphrase
        val jobsToCancel = vaultRepository.withSecurityGate(
            enforceSessionExpiry = false
        ) { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                val current = _state.value
                if (origin is KeyOrigin.Host) {
                    action = 1
                    emptyList()
                } else if (!isOriginPromptCurrentLocked(origin as KeyOrigin.Passphrase, current)) {
                    emptyList()
                } else if (!isPromptGateValidLocked(currentLockSeq, currentClearEpoch)) {
                    onSynchronousSecurityGateInvalidationLocked()
                } else if (current.isUnicodeHexMode) {
                    action = 2
                    emptyList()
                } else {
                    action = 3
                    emptyList()
                }
            }
        }
        jobsToCancel.forEach { it.cancel() }
        when (action) {
            1 -> fallbackEnterHost()
            2 -> commitUnicodeHexCodePoint(onError = onError)
            3 -> submitPassphrase(onError)
        }
    }

    private data class PassphraseSubmitCapture(
        val submission: PendingPassphraseSubmission?,
        val generation: Long,
        val lockSeqAtStart: Long,
        val clearEpochAtStart: Long,
        val isStaleGate: Boolean,
        val jobsToCancel: List<Job>
    )

    fun submitPassphrase(onError: (String) -> Unit) {
        vaultRepository.registerSensitiveStateParticipant(this)
        val current = _state.value
        val token = current.pendingToken ?: return
        val isV2 = current.isPortableV2

        // Finding B6: Capture passphrase and validate prompt creation-time lockSeq & clearEpoch
        // atomically inside the shared Sensitive-State Security Gate.
        val capture = vaultRepository.withSecurityGate { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                val expectedLockSeq = promptLockSeq
                val expectedClearEpoch = promptClearEpoch
                if (expectedLockSeq < 0L ||
                    currentLockSeq != expectedLockSeq ||
                    expectedClearEpoch < 0L ||
                    currentClearEpoch != expectedClearEpoch
                ) {
                    val jobs = onSynchronousSecurityGateInvalidationLocked()
                    PassphraseSubmitCapture(
                        submission = null,
                        generation = requestGeneration,
                        lockSeqAtStart = currentLockSeq,
                        clearEpochAtStart = currentClearEpoch,
                        isStaleGate = true,
                        jobsToCancel = jobs
                    )
                } else if (passphraseCursor == 0) {
                    PassphraseSubmitCapture(
                        submission = null,
                        generation = requestGeneration,
                        lockSeqAtStart = expectedLockSeq,
                        clearEpochAtStart = expectedClearEpoch,
                        isStaleGate = false,
                        jobsToCancel = emptyList()
                    )
                } else {
                    val enteredChars = passphraseBuffer.copyOfRange(0, passphraseCursor)
                    val cachedSalt = pendingSaltBytes?.copyOf() ?: ByteArray(0)
                    wipePassphraseBufferLocked()
                    wipeUnicodeHexBufferLocked()
                    pendingSaltBytes?.fill(0)
                    pendingSaltBytes = null
                    promptLockSeq = -1L
                    promptClearEpoch = -1L
                    pendingSubmission?.wipe()
                    val created = PendingPassphraseSubmission(
                        passphraseChars = enteredChars,
                        saltBytes = cachedSalt
                    )
                    pendingSubmission = created

                    val timerToCancel = closeActivePeekOnlyLocked()
                    val decryptToCancel = activeDecryptJob
                    activeDecryptJob = null
                    val gen = ++requestGeneration

                    _state.update {
                        it.copy(
                            isPassphrasePromptActive = false,
                            passphraseLength = 0,
                            isUnicodeHexMode = false,
                            unicodeHexLength = 0,
                            unicodeHexInput = "",
                            pendingToken = null,
                            isBusy = true,
                            errorBanner = null
                        )
                    }

                    PassphraseSubmitCapture(
                        submission = created,
                        generation = gen,
                        lockSeqAtStart = expectedLockSeq,
                        clearEpochAtStart = expectedClearEpoch,
                        isStaleGate = false,
                        jobsToCancel = listOfNotNull(timerToCancel, decryptToCancel)
                    )
                }
            }
        }

        capture.jobsToCancel.forEach { it.cancel() }

        if (capture.isStaleGate) {
            return
        }
        val submission = capture.submission
        if (submission == null) {
            onError("Enter passphrase to decrypt")
            return
        }

        val generation = capture.generation
        val lockSeqAtStart = capture.lockSeqAtStart
        val clearEpochAtStart = capture.clearEpochAtStart

        val job = scope.launch {
            try {
                if (!isActive ||
                    generation != requestGeneration ||
                    submission.isWiped ||
                    vaultRepository.currentLockEventSequence() != lockSeqAtStart ||
                    vaultRepository.currentClearEpochSequence() != clearEpochAtStart
                ) {
                    submission.wipe()
                    if (generation == requestGeneration) resetAndScrubAllSynchronously()
                    return@launch
                }
                val workingChars = submission.acquireWorkingPassphraseCopy() ?: return@launch
                val result = try {
                    vaultRepository.decryptWithPassphrase(token, workingChars)
                } finally {
                    workingChars.fill('\u0000')
                }
                var transferredToPeekLease = false
                try {
                    if (!isActive ||
                        generation != requestGeneration ||
                        submission.isWiped ||
                        vaultRepository.currentLockEventSequence() != lockSeqAtStart ||
                        vaultRepository.currentClearEpochSequence() != clearEpochAtStart
                    ) {
                        submission.wipe()
                        if (generation == requestGeneration) resetAndScrubAllSynchronously()
                        return@launch
                    }
                    val saltForPreview = if (isV2) submission.copySaltBytesIfActive() else ByteArray(0)
                    try {
                        transferredToPeekLease = publishDecryptionResultAtomically(
                            result = result,
                            fallbackSaltBytes = saltForPreview,
                            expectedGeneration = generation,
                            expectedLockSeq = lockSeqAtStart,
                            expectedClearEpoch = clearEpochAtStart,
                            requiresLocalSession = false,
                            onError = onError
                        )
                    } finally {
                        saltForPreview.fill(0)
                    }
                } finally {
                    if (!transferredToPeekLease && result is DecryptionResult.Success) {
                        result.wipe()
                    }
                }
            } finally {
                submission.wipe()
                clearPendingSubmission(submission)
            }
        }
        job.invokeOnCompletion {
            submission.wipe()
            clearPendingSubmission(submission)
        }
        synchronized(secretLock) {
            if (requestGeneration == generation && !submission.isWiped) {
                activeDecryptJob = job
            } else if (requestGeneration != generation) {
                job.cancel()
            }
        }
    }

    private fun clearPendingSubmission(submission: PendingPassphraseSubmission) {
        synchronized(secretLock) {
            if (pendingSubmission === submission) {
                pendingSubmission = null
            }
        }
    }

    fun cancelPassphrasePrompt() {
        resetAndScrubAllSynchronously()
    }

    /**
     * Verifies that all internal passphrase buffers, Unicode hex buffers, pending salt buffers,
     * and any pending submitted passphrase copies are completely zeroed (Finding A4).
     */
    fun isInternalPassphraseBufferZeroed(): Boolean = synchronized(secretLock) {
        passphraseBuffer.all { it == '\u0000' } &&
            passphraseCursor == 0 &&
            unicodeHexChars.all { it == '\u0000' } &&
            unicodeHexCursor == 0 &&
            (pendingSaltBytes?.all { it == 0.toByte() } ?: true) &&
            (pendingSubmission?.isZeroed() ?: true)
    }

    fun onHoldToRevealStart() {
        // Finding A8: Synchronously enforce the monotonic deadline before allowing reveal
        if (expireIfPastDeadline()) return
        val current = _state.value
        val buf = current.secretBuffer
        if (current.isVisible && buf != null && !buf.isWiped) {
            _state.update { it.copy(isRevealed = true) }
        }
    }

    fun onHoldToRevealEnd() {
        if (expireIfPastDeadline()) return
        _state.update { it.copy(isRevealed = false) }
    }

    /**
     * Checks the monotonic peek deadline (`SystemClock.elapsedRealtime()`) and immediately scrubs
     * if the active peek has reached or exceeded its timeout (Finding A8).
     */
    fun expireIfPastDeadline(): Boolean {
        val current = _state.value
        val deadline = peekDeadlineMillis
        if (!current.isVisible && current.secretBuffer == null && deadline <= 0L) {
            return false
        }
        val remaining = computeRemainingPeekMillis()
        if (remaining <= 0L) {
            scrubAndClose()
            return true
        }
        if (current.isVisible && current.remainingMillis != remaining) {
            _state.update { it.copy(remainingMillis = remaining) }
        }
        return false
    }

    fun scrubAndClose() {
        resetAndScrubAllSynchronously()
    }

    fun onInputViewResumed(restarting: Boolean = false) {
        if (restarting) {
            scrubAndClose()
        } else {
            expireIfPastDeadline()
        }
    }

    fun onWindowShown() {
        expireIfPastDeadline()
    }

    fun onWindowHidden() = scrubAndClose()
    fun onFinishInputView() = scrubAndClose()
    fun onFinishInput() = scrubAndClose()
    fun onSelectionChanged() = scrubAndClose()
    fun onVaultLocked() = scrubAndClose()
    fun onDestroy() {
        scrubAndClose()
        vaultRepository.unregisterSensitiveStateParticipant(this)
    }

    private fun appendPassphraseCharLocked(ch: Char): Boolean {
        if (passphraseCursor >= MAX_PASSPHRASE_CAPACITY) return false
        if (passphraseCursor == passphraseBuffer.size) {
            val newCapacity = (passphraseBuffer.size * 2).coerceAtMost(MAX_PASSPHRASE_CAPACITY)
            val expanded = CharArray(newCapacity)
            passphraseBuffer.copyInto(expanded, endIndex = passphraseCursor)
            passphraseBuffer.fill('\u0000')
            passphraseBuffer = expanded
        }
        passphraseBuffer[passphraseCursor++] = ch
        return true
    }

    private fun appendUnicodeHexCharLocked(ch: Char) {
        val upper = ch.uppercaseChar()
        val isHex = upper in '0'..'9' || upper in 'A'..'F'
        if (!isHex || unicodeHexCursor >= MAX_UNICODE_HEX_DIGITS) return
        unicodeHexChars[unicodeHexCursor++] = upper
    }

    private fun parseHexCodePoint(chars: CharArray, length: Int): Int? {
        if (length <= 0) return null
        var value = 0
        for (i in 0 until length) {
            val digit = when (val c = chars[i]) {
                in '0'..'9' -> c - '0'
                in 'A'..'F' -> 10 + (c - 'A')
                in 'a'..'f' -> 10 + (c - 'a')
                else -> return null
            }
            value = (value shl 4) or digit
        }
        return value
    }

    private fun openPassphrasePromptAtomically(
        trimmedToken: String,
        isPortableV2: Boolean,
        saltBytes: ByteArray,
        tokenSaltPreview: String,
        expectedGeneration: Long,
        expectedLockSeq: Long,
        expectedClearEpoch: Long
    ) {
        val jobsToCancel = vaultRepository.withSecurityGate { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                if (expectedGeneration != requestGeneration ||
                    currentLockSeq != expectedLockSeq ||
                    currentClearEpoch != expectedClearEpoch
                ) {
                    if (expectedGeneration == requestGeneration) {
                        onSynchronousSecurityGateInvalidationLocked()
                    } else {
                        emptyList()
                    }
                } else {
                    val timerToCancel = closeActivePeekOnlyLocked()
                    wipePassphraseBufferLocked()
                    wipeUnicodeHexBufferLocked()
                    pendingSaltBytes?.fill(0)
                    pendingSaltBytes = saltBytes.copyOf()
                    promptLockSeq = expectedLockSeq
                    promptClearEpoch = expectedClearEpoch

                    _state.update {
                        it.copy(
                            isVisible = false,
                            isRevealed = false,
                            secretBuffer = null,
                            isPassphrasePromptActive = true,
                            passphraseLength = 0,
                            isUnicodeHexMode = false,
                            unicodeHexLength = 0,
                            unicodeHexInput = "",
                            pendingToken = trimmedToken,
                            isPortableV2 = isPortableV2,
                            tokenSaltPreview = tokenSaltPreview,
                            isBusy = false,
                            errorBanner = null
                        )
                    }
                    listOfNotNull(timerToCancel)
                }
            }
        }
        jobsToCancel.forEach { it.cancel() }
    }

    /**
     * Called by the rendered Compose `EphemeralPeekPanelCard` when the peek overlay is actually
     * mounted and displaying a non-wiped decrypted buffer (Finding 5 / B4 / S6).
     *
     * Verifies inside the shared security gate that the active peek lease is still valid and
     * belongs to the current `(lockSeq, clearEpoch)` before persisting the decrypt peek milestone,
     * and reports any DataStore persistence failure via [onError] and `errorBanner`.
     */
    fun onPeekPanelDisplayed(onError: ((String) -> Unit)? = null) {
        var shouldRecord = false
        var generationToRecord = -1L
        var clearEpochToRecord = -1L
        val jobsToCancel = vaultRepository.withSecurityGate(
            enforceSessionExpiry = false
        ) { currentLockSeq, currentClearEpoch, _ ->
            synchronized(secretLock) {
                val current = _state.value
                val buf = current.secretBuffer
                val isValidActivePeek = current.isVisible &&
                    buf != null &&
                    !buf.isWiped &&
                    !activePeekMilestoneRecorded &&
                    activePeekGeneration >= 0L &&
                    requestGeneration == activePeekGeneration &&
                    currentLockSeq == activePeekLockSeq &&
                    currentClearEpoch == activePeekClearEpoch
                if (isValidActivePeek) {
                    activePeekMilestoneRecorded = true
                    shouldRecord = true
                    generationToRecord = activePeekGeneration
                    clearEpochToRecord = activePeekClearEpoch
                }
                emptyList<Job>()
            }
        }
        jobsToCancel.forEach { it.cancel() }
        if (!shouldRecord) return

        scope.launch {
            try {
                val recorded = vaultRepository.recordImeDecryptPeekCompleted(clearEpochToRecord)
                if (!recorded) {
                    synchronized(secretLock) {
                        if (requestGeneration == generationToRecord) {
                            activePeekMilestoneRecorded = false
                        }
                    }
                }
            } catch (_: Throwable) {
                val msg = "Decrypted peek shown, but setup milestone could not be saved"
                synchronized(secretLock) {
                    if (requestGeneration == generationToRecord) {
                        activePeekMilestoneRecorded = false
                        _state.update { it.copy(errorBanner = msg) }
                    }
                }
                onError?.invoke(msg)
            }
        }
    }

    /**
     * Atomically validates `(generation, lockSeq, clearEpoch, localSession)` and publishes the
     * decrypted `ZeroizableChars` into the active peek lease inside `vaultRepository.withSecurityGate`.
     * Returns `true` if and only if ownership of a `DecryptionResult.Success` buffer was transferred
     * into `_state.value.secretBuffer`.
     */
    private fun publishDecryptionResultAtomically(
        result: DecryptionResult,
        fallbackSaltBytes: ByteArray,
        expectedGeneration: Long,
        expectedLockSeq: Long,
        expectedClearEpoch: Long,
        requiresLocalSession: Boolean,
        onError: (String) -> Unit
    ): Boolean {
        return when (result) {
            is DecryptionResult.Failure -> {
                var shouldReportError = false
                val jobsToCancel = vaultRepository.withSecurityGate(
                    enforceSessionExpiry = requiresLocalSession
                ) { currentLockSeq, currentClearEpoch, isLocalSessionUnlocked ->
                    synchronized(secretLock) {
                        val valid = expectedGeneration == requestGeneration &&
                            currentLockSeq == expectedLockSeq &&
                            currentClearEpoch == expectedClearEpoch &&
                            (!requiresLocalSession || isLocalSessionUnlocked)
                        if (!valid) {
                            if (expectedGeneration == requestGeneration) {
                                onSynchronousSecurityGateInvalidationLocked()
                            } else {
                                emptyList()
                            }
                        } else {
                            shouldReportError = true
                            _state.update { it.copy(isBusy = false) }
                            emptyList()
                        }
                    }
                }
                jobsToCancel.forEach { it.cancel() }
                if (shouldReportError) {
                    onError(result.reason)
                }
                false
            }
            is DecryptionResult.Success -> {
                val effectiveSalt = if (result.saltBytes.isNotEmpty()) result.saltBytes else fallbackSaltBytes
                var published = false
                val jobsToCancel = vaultRepository.withSecurityGate(
                    enforceSessionExpiry = requiresLocalSession
                ) { currentLockSeq, currentClearEpoch, isLocalSessionUnlocked ->
                    synchronized(secretLock) {
                        val valid = expectedGeneration == requestGeneration &&
                            currentLockSeq == expectedLockSeq &&
                            currentClearEpoch == expectedClearEpoch &&
                            (!requiresLocalSession || isLocalSessionUnlocked) &&
                            !result.plaintext.isWiped
                        if (!valid) {
                            result.plaintext.wipe()
                            if (expectedGeneration == requestGeneration) {
                                onSynchronousSecurityGateInvalidationLocked()
                            } else {
                                emptyList()
                            }
                        } else {
                            val priorTimer = countdownJob
                            countdownJob = null
                            _state.value.secretBuffer?.wipe()

                            val startClock = clockMillis()
                            peekStartClockMillis = startClock
                            peekDeadlineMillis = startClock + peekTimeoutMillis
                            virtualFallbackElapsedMillis = 0L
                            activePeekGeneration = expectedGeneration
                            activePeekLockSeq = expectedLockSeq
                            activePeekClearEpoch = expectedClearEpoch
                            activePeekMilestoneRecorded = false

                            _state.value = EphemeralPeekUiState(
                                isVisible = true,
                                isRevealed = false,
                                secretBuffer = result.plaintext,
                                isPortableV2 = result.isPortableV2,
                                tokenSaltPreview = if (result.isPortableV2) {
                                    formatSaltPreview(effectiveSalt)
                                } else {
                                    "Legacy CK1"
                                },
                                remainingMillis = peekTimeoutMillis,
                                totalTimeoutMillis = peekTimeoutMillis
                            )
                            published = true
                            listOfNotNull(priorTimer)
                        }
                    }
                }
                jobsToCancel.forEach { it.cancel() }

                if (published) {
                    val timerJob = scope.launch {
                        while (isActive) {
                            val remainingBeforeDelay = computeRemainingPeekMillis()
                            if (remainingBeforeDelay <= 0L) {
                                break
                            }
                            val stepMs = minOf(TICK_MILLIS, remainingBeforeDelay)
                            delay(stepMs)
                            virtualFallbackElapsedMillis += stepMs
                            val remainingAfterDelay = computeRemainingPeekMillis()
                            _state.update { it.copy(remainingMillis = remainingAfterDelay) }
                            if (remainingAfterDelay <= 0L) {
                                break
                            }
                        }
                        scrubAndClose()
                    }
                    synchronized(secretLock) {
                        if (requestGeneration == expectedGeneration && _state.value.isVisible) {
                            countdownJob = timerJob
                        } else {
                            timerJob.cancel()
                        }
                    }
                }
                published
            }
        }
    }

    private fun computeRemainingPeekMillis(): Long {
        val deadline = peekDeadlineMillis
        if (deadline <= 0L) return 0L
        val clockNow = clockMillis()
        if (clockNow < peekStartClockMillis) {
            // Fail closed if clock ever moves backward
            return 0L
        }
        val clockElapsed = clockNow - peekStartClockMillis
        val effectiveElapsed = if (hasCustomClock) {
            clockElapsed
        } else {
            maxOf(clockElapsed, virtualFallbackElapsedMillis)
        }
        return (peekTimeoutMillis - effectiveElapsed).coerceAtLeast(0L)
    }

    private fun wipePassphraseBufferLocked() {
        passphraseBuffer.fill('\u0000')
        passphraseCursor = 0
    }

    private fun wipeUnicodeHexBufferLocked() {
        unicodeHexChars.fill('\u0000')
        unicodeHexCursor = 0
    }

    private fun formatSaltPreview(salt: ByteArray): String {
        if (salt.size < 4) return "16B Salt"
        val prefix = salt.take(2).toByteArray().toHexString().uppercase()
        val suffix = salt.takeLast(2).toByteArray().toHexString().uppercase()
        return "$prefix…$suffix"
    }
}

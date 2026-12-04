package com.example.ime

import android.content.Intent
import android.inputmethodservice.InputMethodService
import android.os.Build
import android.text.InputType
import android.view.KeyEvent
import android.view.View
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.ExtractedTextRequest
import android.view.inputmethod.InputConnection
import android.view.inputmethod.InputMethodManager
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.platform.ViewCompositionStrategy
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.ViewModelStore
import androidx.lifecycle.ViewModelStoreOwner
import androidx.lifecycle.setViewTreeLifecycleOwner
import androidx.lifecycle.setViewTreeViewModelStoreOwner
import androidx.savedstate.SavedStateRegistry
import androidx.savedstate.SavedStateRegistryController
import androidx.savedstate.SavedStateRegistryOwner
import androidx.savedstate.setViewTreeSavedStateRegistryOwner
import com.example.MainActivity
import com.example.crypto.EncryptionResult
import com.example.crypto.LibsodiumEngine
import com.example.crypto.SecureVaultRepository
import com.example.ui.theme.CipherKeyTheme
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.security.MessageDigest

open class CipherKeyImeService :
    InputMethodService(),
    LifecycleOwner,
    SavedStateRegistryOwner,
    ViewModelStoreOwner {

    private val lifecycleRegistry = LifecycleRegistry(this)
    private val savedStateRegistryController = SavedStateRegistryController.create(this)
    private val store = ViewModelStore()

    override val lifecycle: Lifecycle
        get() = lifecycleRegistry

    override val savedStateRegistry: SavedStateRegistry
        get() = savedStateRegistryController.savedStateRegistry

    override val viewModelStore: ViewModelStore
        get() = store

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private lateinit var vaultRepository: SecureVaultRepository
    internal lateinit var peekController: EphemeralPeekController
        private set
    private val uiState = MutableStateFlow(ImeUiState())
    internal val imeUiState: StateFlow<ImeUiState> = uiState.asStateFlow()
    private var bannerClearJob: Job? = null
    private var selectionInspectJob: Job? = null
    private var activeEncryptJob: Job? = null
    private var encryptGeneration: Long = 0L
    private var activeEncryptGuard: EncryptRequestGuard? = null
    private var lastKnownSelStart: Int = -1
    private var lastKnownSelEnd: Int = -1
    private var wasVaultUnlocked = false
    private var lastObservedLockSeq: Long = 0L
    private var activePeekTokenSnapshot: String? = null

    private data class SelectionSnapshot(
        val text: CharSequence,
        val start: Int,
        val end: Int,
        val fromExtractedText: Boolean,
        val hasKnownRange: Boolean = false
    )

    private class EncryptRequestGuard(
        val generation: Long,
        val lockSeqAtStart: Long,
        val clearEpochAtStart: Long,
        val inputConnection: InputConnection,
        val editorPackage: String?,
        val editorFieldId: Int,
        val editorInputType: Int,
        val fromExtractedText: Boolean,
        val hasKnownRange: Boolean,
        val start: Int,
        val end: Int,
        val charLength: Int,
        val selectionDigest: ByteArray
    ) {
        fun wipe() {
            selectionDigest.fill(0)
        }
    }

    protected open fun createVaultRepository(): SecureVaultRepository =
        SecureVaultRepository.getInstance(applicationContext)

    protected open fun createPeekClockMillis(): (() -> Long)? = null

    override fun onCreate() {
        super.onCreate()
        savedStateRegistryController.performRestore(null)
        lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_CREATE)

        vaultRepository = createVaultRepository()
        lastObservedLockSeq = vaultRepository.currentLockEventSequence()
        peekController = EphemeralPeekController(
            scope = serviceScope,
            vaultRepository = vaultRepository,
            clockMillis = createPeekClockMillis()
        )

        serviceScope.launch {
            vaultRepository.vaultLockEventFlow.collect { seq ->
                if (seq > lastObservedLockSeq) {
                    lastObservedLockSeq = seq
                    if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
                        cancelActiveEncrypt(
                            reason = "Encryption cancelled — vault session locked before commit",
                            showErrorBanner = true
                        )
                    }
                    activePeekTokenSnapshot = null
                    peekController.onVaultLocked()
                }
            }
        }

        serviceScope.launch {
            vaultRepository.vaultStatusFlow.collect { status ->
                if (!status.isUnlocked) {
                    if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
                        cancelActiveEncrypt(
                            reason = "Encryption cancelled — vault session locked before commit",
                            showErrorBanner = true
                        )
                    }
                    // Priority 1 (B2 & B6): Only scrub peek/prompt on a genuine unlocked -> locked
                    // session transition. Do NOT scrub a valid foreign-token peek merely because
                    // a status/countdown/milestone update reports an already-locked local vault.
                    if (wasVaultUnlocked) {
                        peekController.onVaultLocked()
                        activePeekTokenSnapshot = null
                    }
                }
                wasVaultUnlocked = status.isUnlocked
                val currentMeta = uiState.value.selectionMetadata
                val saltMatch = status.isUnlocked &&
                    currentMeta != null &&
                    currentMeta.isValidEnvelope &&
                    currentMeta.isPortableV2 &&
                    vaultRepository.isLocalVaultSalt(currentMeta.saltBytes)
                uiState.update {
                    it.copy(
                        vaultStatus = status,
                        isLocalVaultSaltMatch = saltMatch
                    )
                }
            }
        }

        serviceScope.launch {
            peekController.state.collect { peek ->
                if (!peek.isVisible && !peek.isPassphrasePromptActive && !peek.isBusy && !peekController.hasActiveWork()) {
                    activePeekTokenSnapshot = null
                }
                uiState.update { it.copy(peekState = peek.copy(promptCloseSequence = 0L)) } // MUTATION M6
            }
        }
    }

    override fun onEvaluateFullscreenMode(): Boolean {
        // Keep the target input field visible above the keyboard so text selection remains clear
        return false
    }

    override fun onCreateInputView(): View {
        applySecureWindowFlag()
        window?.window?.decorView?.let { decor ->
            decor.setViewTreeLifecycleOwner(this)
            decor.setViewTreeSavedStateRegistryOwner(this)
            decor.setViewTreeViewModelStoreOwner(this)
        }

        return ComposeView(this).apply {
            setViewTreeLifecycleOwner(this@CipherKeyImeService)
            setViewTreeSavedStateRegistryOwner(this@CipherKeyImeService)
            setViewTreeViewModelStoreOwner(this@CipherKeyImeService)
            setViewCompositionStrategy(ViewCompositionStrategy.DisposeOnViewTreeLifecycleDestroyed)
            setContent {
                val currentState by uiState.collectAsState()
                CipherKeyTheme {
                    CipherKeyImePanel(
                        state = currentState,
                        onEncryptClick = ::handleEncryptSelection,
                        onDecryptClick = ::handleDecryptSelection,
                        onSelectAllClick = ::handleSelectAll,
                        onLockVaultClick = ::handleLockVault,
                        onOpenVaultClick = ::openVaultApp,
                        onCommitChar = ::commitTextInput,
                        onBackspace = ::handleBackspace,
                        onEnter = ::handleEnter,
                        onSwitchKeyboard = ::switchKeyboard,
                        onHoldToRevealStart = peekController::onHoldToRevealStart,
                        onHoldToRevealEnd = peekController::onHoldToRevealEnd,
                        onScrubPeek = {
                            activePeekTokenSnapshot = null
                            peekController.scrubAndClose()
                        },
                        onSubmitPassphrase = {
                            peekController.submitPassphrase { msg ->
                                postBanner(msg, isError = true)
                            }
                        },
                        onCancelPassphrase = {
                            activePeekTokenSnapshot = null
                            peekController.cancelPassphrasePrompt()
                        },
                        onToggleUnicodeHex = peekController::toggleUnicodeHexMode,
                        onCommitUnicodeHex = {
                            peekController.commitUnicodeHexCodePoint(
                                onError = { msg -> postBanner(msg, isError = true) },
                                onBufferLimitExceeded = { msg -> postBanner(msg, isError = true) }
                            )
                        },
                        onPeekDisplayed = {
                            peekController.onPeekPanelDisplayed { msg ->
                                postBanner(msg, isError = true)
                            }
                        }
                    )
                }
            }
        }
    }

    override fun onWindowShown() {
        super.onWindowShown()
        applySecureWindowFlag()
        peekController.onWindowShown()
    }

    override fun onWindowHidden() {
        if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
            cancelActiveEncrypt(
                reason = "Encryption cancelled — keyboard window hidden before commit",
                showErrorBanner = true
            )
        }
        activePeekTokenSnapshot = null
        peekController.onWindowHidden()
        super.onWindowHidden()
    }

    override fun onStartInputView(editorInfo: EditorInfo?, restarting: Boolean) {
        super.onStartInputView(editorInfo, restarting)
        applySecureWindowFlag()
        if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
            cancelActiveEncrypt(
                reason = "Encryption cancelled — input field restarted or focus changed",
                showErrorBanner = true
            )
        }
        if (restarting) {
            activePeekTokenSnapshot = null
        }
        peekController.onInputViewResumed(restarting = restarting)
        lastKnownSelStart = editorInfo?.initialSelStart ?: -1
        lastKnownSelEnd = editorInfo?.initialSelEnd ?: -1
        lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_START)
        lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME)
        refreshSelectionSnapshot(lastKnownSelStart, lastKnownSelEnd)
        val currentSel = uiState.value.selectedText.trim()
        if (activePeekTokenSnapshot != null && currentSel != activePeekTokenSnapshot) {
            activePeekTokenSnapshot = null
            peekController.onSelectionChanged()
        }
    }

    override fun onFinishInputView(finishingInput: Boolean) {
        if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
            cancelActiveEncrypt(
                reason = "Encryption cancelled — input view closed before commit",
                showErrorBanner = true
            )
        }
        // Immediately wipe cached selection text and any decrypted ephemeral peek secret
        activePeekTokenSnapshot = null
        lastKnownSelStart = -1
        lastKnownSelEnd = -1
        peekController.onFinishInputView()
        clearSelectionState()
        super.onFinishInputView(finishingInput)
        if (lifecycleRegistry.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
            lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_PAUSE)
        }
        if (lifecycleRegistry.currentState.isAtLeast(Lifecycle.State.STARTED)) {
            lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_STOP)
        }
    }

    override fun onFinishInput() {
        if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
            cancelActiveEncrypt(
                reason = "Encryption cancelled — input connection finished before commit",
                showErrorBanner = false
            )
        }
        activePeekTokenSnapshot = null
        lastKnownSelStart = -1
        lastKnownSelEnd = -1
        if (::peekController.isInitialized) {
            peekController.onFinishInput()
        }
        clearSelectionState()
        super.onFinishInput()
    }

    override fun onUpdateSelection(
        oldSelStart: Int,
        oldSelEnd: Int,
        newSelStart: Int,
        newSelEnd: Int,
        candidatesStart: Int,
        candidatesEnd: Int
    ) {
        super.onUpdateSelection(
            oldSelStart,
            oldSelEnd,
            newSelStart,
            newSelEnd,
            candidatesStart,
            candidatesEnd
        )
        lastKnownSelStart = newSelStart
        lastKnownSelEnd = newSelEnd

        val guard = activeEncryptGuard
        if (guard != null && (activeEncryptJob?.isActive == true || uiState.value.isBusy)) {
            val newMin = minOf(newSelStart, newSelEnd)
            val newMax = maxOf(newSelStart, newSelEnd)
            val rangeChanged = newSelStart >= 0 && newSelEnd >= 0 &&
                guard.hasKnownRange &&
                (newMin != guard.start || newMax != guard.end)
            val selectionCollapsed = newSelStart >= 0 && newSelEnd >= 0 && newMin == newMax
            if (rangeChanged || selectionCollapsed || !doesCurrentSelectionMatchGuard(guard, newSelStart, newSelEnd)) {
                cancelActiveEncrypt(
                    reason = "Encryption cancelled — selection changed before commit",
                    showErrorBanner = true
                )
            }
        }

        refreshSelectionSnapshot(newSelStart, newSelEnd)

        val currentPeek = peekController.state.value
        if (currentPeek.isVisible ||
            currentPeek.isPassphrasePromptActive ||
            currentPeek.isBusy ||
            peekController.hasActiveWork()
        ) {
            val currentSel = uiState.value.selectedText.trim()
            if (activePeekTokenSnapshot == null || currentSel != activePeekTokenSnapshot) {
                activePeekTokenSnapshot = null
                peekController.onSelectionChanged()
            }
        }
    }

    override fun onDestroy() {
        cancelActiveEncrypt(
            reason = "Encryption cancelled — service destroyed",
            showErrorBanner = false
        )
        selectionInspectJob?.cancel()
        activePeekTokenSnapshot = null
        peekController.onDestroy()
        clearSelectionState()
        super.onDestroy()
        lifecycleRegistry.handleLifecycleEvent(Lifecycle.Event.ON_DESTROY)
        store.clear()
        serviceScope.cancel()
    }

    private fun cancelActiveEncrypt(reason: String, showErrorBanner: Boolean) {
        encryptGeneration++
        activeEncryptJob?.cancel()
        activeEncryptJob = null
        activeEncryptGuard?.wipe()
        activeEncryptGuard = null
        uiState.update { it.copy(isBusy = false) }
        if (showErrorBanner) {
            postBanner(reason, isError = true)
        }
    }

    private fun applySecureWindowFlag() {
        window?.window?.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }

    private fun clearSelectionState() {
        selectionInspectJob?.cancel()
        uiState.update {
            it.copy(
                selectedText = "",
                selectionLength = 0,
                isPasswordField = false,
                selectionMetadata = null,
                isLocalVaultSaltMatch = false,
                selectionTokenCount = 0
            )
        }
    }

    private fun isPasswordEditorField(editorInfo: EditorInfo?): Boolean {
        val inputType = editorInfo?.inputType ?: return false
        val cls = inputType and InputType.TYPE_MASK_CLASS
        val variation = inputType and InputType.TYPE_MASK_VARIATION
        if (cls == InputType.TYPE_CLASS_TEXT) {
            return variation == InputType.TYPE_TEXT_VARIATION_PASSWORD ||
                variation == InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD ||
                variation == InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD
        }
        if (cls == InputType.TYPE_CLASS_NUMBER) {
            return variation == InputType.TYPE_NUMBER_VARIATION_PASSWORD
        }
        return false
    }

    private fun refreshSelectionSnapshot(selStartHint: Int = lastKnownSelStart, selEndHint: Int = lastKnownSelEnd) {
        selectionInspectJob?.cancel()
        if (isPasswordEditorField(currentInputEditorInfo)) {
            uiState.update {
                it.copy(
                    selectedText = "",
                    selectionLength = 0,
                    isPasswordField = true,
                    selectionMetadata = null,
                    isLocalVaultSaltMatch = false,
                    selectionTokenCount = 0
                )
            }
            return
        }
        val snapshot = readCurrentSelection(selStartHint, selEndHint)
        val rawSeq = snapshot.text
        val isToken = LibsodiumEngine.isEncryptedToken(rawSeq)
        val tokenCount = if (isToken) 1 else LibsodiumEngine.countEncryptedTokens(rawSeq)
        // Only cache the selected string in UI state when it is an encrypted token (never store long plaintext)
        val uiSelectionText = if (isToken) rawSeq.toString() else ""

        uiState.update {
            val sameToken = isToken && it.selectedText == uiSelectionText
            it.copy(
                selectedText = uiSelectionText,
                selectionLength = rawSeq.length,
                isPasswordField = false,
                selectionMetadata = if (sameToken) it.selectionMetadata else null,
                isLocalVaultSaltMatch = if (sameToken) it.isLocalVaultSaltMatch else false,
                selectionTokenCount = tokenCount
            )
        }

        if (isToken) {
            val tokenStr = uiSelectionText
            selectionInspectJob = serviceScope.launch {
                val meta = vaultRepository.inspectEnvelopeAsync(tokenStr)
                val saltMatch = meta != null &&
                    meta.isValidEnvelope &&
                    meta.isPortableV2 &&
                    vaultRepository.isLocalVaultSalt(meta.saltBytes)
                uiState.update { current ->
                    if (current.selectedText != tokenStr) {
                        current
                    } else {
                        current.copy(
                            selectionMetadata = meta,
                            isLocalVaultSaltMatch = saltMatch
                        )
                    }
                }
            }
        }
    }

    private fun readCurrentSelection(
        selStartHint: Int = lastKnownSelStart,
        selEndHint: Int = lastKnownSelEnd
    ): SelectionSnapshot {
        if (isPasswordEditorField(currentInputEditorInfo)) {
            return SelectionSnapshot("", 0, 0, fromExtractedText = false, hasKnownRange = false)
        }
        val ic: InputConnection = currentInputConnection
            ?: return SelectionSnapshot("", 0, 0, fromExtractedText = false, hasKnownRange = false)

        val directSelection = ic.getSelectedText(0)
        if (!directSelection.isNullOrEmpty()) {
            val extracted = ic.getExtractedText(ExtractedTextRequest(), 0)
            if (extracted != null && extracted.selectionStart >= 0 && extracted.selectionEnd >= 0) {
                val extStart = minOf(extracted.selectionStart, extracted.selectionEnd)
                val extEnd = maxOf(extracted.selectionStart, extracted.selectionEnd)
                if (extEnd > extStart) {
                    return SelectionSnapshot(
                        text = directSelection,
                        start = extStart,
                        end = extEnd,
                        fromExtractedText = false,
                        hasKnownRange = true
                    )
                }
            }
            val hasHintRange = selStartHint >= 0 && selEndHint >= 0 && selStartHint != selEndHint
            val min = if (hasHintRange) minOf(selStartHint, selEndHint) else 0
            val max = if (hasHintRange) maxOf(selStartHint, selEndHint) else directSelection.length
            return SelectionSnapshot(
                text = directSelection,
                start = min,
                end = max,
                fromExtractedText = false,
                hasKnownRange = hasHintRange
            )
        }

        // Fallback via ExtractedTextRequest in case a host field omits getSelectedText
        val extracted = ic.getExtractedText(ExtractedTextRequest(), 0)
        if (extracted != null && extracted.text != null) {
            val start = minOf(extracted.selectionStart, extracted.selectionEnd)
            val end = maxOf(extracted.selectionStart, extracted.selectionEnd)
            if (start >= 0 && end > start && end <= extracted.text.length) {
                return SelectionSnapshot(
                    text = extracted.text.subSequence(start, end),
                    start = start,
                    end = end,
                    fromExtractedText = true,
                    hasKnownRange = true
                )
            }
        }

        return SelectionSnapshot("", 0, 0, fromExtractedText = false, hasKnownRange = false)
    }

    private fun computeSnapshotDigest(text: CharSequence): ByteArray {
        val tempChars = CharArray(text.length) { idx -> text[idx] }
        return try {
            LibsodiumEngine.computeCharsDigest(tempChars)
        } finally {
            tempChars.fill('\u0000')
        }
    }

    private fun doesCurrentSelectionMatchGuard(
        guard: EncryptRequestGuard,
        selStartHint: Int = lastKnownSelStart,
        selEndHint: Int = lastKnownSelEnd
    ): Boolean {
        val currentIc = currentInputConnection ?: return false
        if (currentIc !== guard.inputConnection) return false
        val editorInfo = currentInputEditorInfo
        if (isPasswordEditorField(editorInfo)) return false
        if (editorInfo?.packageName != guard.editorPackage ||
            (editorInfo?.fieldId ?: 0) != guard.editorFieldId ||
            (editorInfo?.inputType ?: 0) != guard.editorInputType
        ) {
            return false
        }

        val liveSnapshot = readCurrentSelection(selStartHint, selEndHint)
        if (liveSnapshot.text.isEmpty() || liveSnapshot.text.length != guard.charLength) {
            return false
        }
        if (liveSnapshot.fromExtractedText != guard.fromExtractedText) {
            return false
        }
        if (guard.fromExtractedText) {
            if (!liveSnapshot.hasKnownRange ||
                liveSnapshot.start != guard.start ||
                liveSnapshot.end != guard.end
            ) {
                return false
            }
        } else if (guard.hasKnownRange && liveSnapshot.hasKnownRange) {
            if (liveSnapshot.start != guard.start || liveSnapshot.end != guard.end) {
                return false
            }
        }

        val liveDigest = try {
            computeSnapshotDigest(liveSnapshot.text)
        } catch (_: Throwable) {
            return false
        }
        return try {
            MessageDigest.isEqual(guard.selectionDigest, liveDigest)
        } finally {
            liveDigest.fill(0)
        }
    }

    private fun revalidateBeforeEncryptCommit(guard: EncryptRequestGuard): SelectionSnapshot? {
        if (guard.generation != encryptGeneration) return null
        if (guard.lockSeqAtStart != vaultRepository.currentLockEventSequence()) return null
        if (guard.clearEpochAtStart != vaultRepository.currentClearEpochSequence()) return null
        if (!vaultRepository.isVaultSessionCurrentlyUnlocked()) return null
        if (!doesCurrentSelectionMatchGuard(guard)) return null
        val liveSnapshot = readCurrentSelection()
        if (liveSnapshot.text.isEmpty() || liveSnapshot.text.length != guard.charLength) return null
        return liveSnapshot
    }

    private enum class HostReplacementOutcome {
        FAILED,
        ACKNOWLEDGED_UNVERIFIED,
        VERIFIED_IN_PLACE
    }

    /**
     * Synchronously reconciles any external `lockVault()` events that have not yet been processed
     * by the asynchronous `vaultLockEventFlow` collector (Finding B6 Issue 1).
     * Advancing `lastObservedLockSeq` before starting a new request ensures a delayed collector
     * emission from an earlier lock cannot retroactively cancel or scrub the newly started operation.
     */
    private fun syncUnobservedLockEventsIfNeeded() {
        val currentLockSeq = vaultRepository.currentLockEventSequence()
        if (currentLockSeq > lastObservedLockSeq) {
            lastObservedLockSeq = currentLockSeq
            if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
                cancelActiveEncrypt(
                    reason = "Encryption cancelled — vault session locked before commit",
                    showErrorBanner = false
                )
            }
            activePeekTokenSnapshot = null
            peekController.onVaultLocked()
        }
    }

    private fun handleEncryptSelection() {
        syncUnobservedLockEventsIfNeeded()
        val ic = currentInputConnection
        if (ic == null) {
            postBanner("No active input field", isError = true)
            return
        }

        val editorInfo = currentInputEditorInfo
        if (isPasswordEditorField(editorInfo)) {
            postBanner("Encryption disabled inside password fields", isError = true)
            return
        }

        val status = uiState.value.vaultStatus
        if (!status.isConfigured) {
            postBanner("Set a master password in CipherKey Vault first", isError = true)
            openVaultApp()
            return
        }
        if (!status.isUnlocked || !vaultRepository.isVaultSessionCurrentlyUnlocked()) {
            postBanner("Vault session is locked — unlock in CipherKey", isError = true)
            openVaultApp()
            return
        }

        val snapshot = readCurrentSelection()
        if (snapshot.text.isEmpty()) {
            postBanner("Select text in the input field first", isError = true)
            return
        }
        if (!LibsodiumEngine.canEncryptWithinTokenLimit(snapshot.text)) {
            postBanner(
                "Plaintext exceeds maximum supported CipherKey size (${LibsodiumEngine.MAX_PLAINTEXT_UTF8_BYTES} UTF-8 bytes / ${LibsodiumEngine.MAX_TOKEN_CHARS} token chars)",
                isError = true
            )
            return
        }

        // Cancel any previous in-flight encryption before starting a new one
        activeEncryptJob?.cancel()
        activeEncryptGuard?.wipe()

        val plaintextChars = CharArray(snapshot.text.length) { idx -> snapshot.text[idx] }
        val selectionDigest = try {
            LibsodiumEngine.computeCharsDigest(plaintextChars)
        } catch (t: Throwable) {
            plaintextChars.fill('\u0000')
            postBanner(t.message ?: "Invalid UTF-16 character sequence in selection", isError = true)
            return
        }

        val generation = ++encryptGeneration
        val lockSeqAtStart = vaultRepository.currentLockEventSequence()
        val clearEpochAtStart = vaultRepository.currentClearEpochSequence()
        val guard = EncryptRequestGuard(
            generation = generation,
            lockSeqAtStart = lockSeqAtStart,
            clearEpochAtStart = clearEpochAtStart,
            inputConnection = ic,
            editorPackage = editorInfo?.packageName,
            editorFieldId = editorInfo?.fieldId ?: 0,
            editorInputType = editorInfo?.inputType ?: 0,
            fromExtractedText = snapshot.fromExtractedText,
            hasKnownRange = snapshot.hasKnownRange,
            start = snapshot.start,
            end = snapshot.end,
            charLength = plaintextChars.size,
            selectionDigest = selectionDigest
        )
        activeEncryptGuard = guard

        activeEncryptJob = serviceScope.launch {
            uiState.update { it.copy(isBusy = true) }
            val result = try {
                vaultRepository.encryptText(plaintextChars)
            } finally {
                plaintextChars.fill('\u0000')
            }
            withContext(Dispatchers.Main) {
                try {
                    if (!isActive || generation != encryptGeneration || activeEncryptGuard !== guard) {
                        return@withContext
                    }
                    uiState.update { it.copy(isBusy = false) }
                    if (guard.lockSeqAtStart != vaultRepository.currentLockEventSequence() ||
                        guard.clearEpochAtStart != vaultRepository.currentClearEpochSequence() ||
                        !vaultRepository.isVaultSessionCurrentlyUnlocked()
                    ) {
                        postBanner(
                            "Encryption cancelled — vault session locked before commit",
                            isError = true
                        )
                        return@withContext
                    }
                    when (result) {
                        is EncryptionResult.Success -> {
                            // Gate 2 (A1): Verify emitted token is within MAX_TOKEN_CHARS and passes envelope parser
                            val envelopeMeta = vaultRepository.inspectEnvelope(result.ciphertext)
                            if (result.ciphertext.length > LibsodiumEngine.MAX_TOKEN_CHARS ||
                                !LibsodiumEngine.isEncryptedToken(result.ciphertext) ||
                                envelopeMeta == null ||
                                !envelopeMeta.isValidEnvelope
                            ) {
                                postBanner(
                                    "Encrypted token exceeds maximum supported length (${LibsodiumEngine.MAX_TOKEN_CHARS} chars)",
                                    isError = true
                                )
                                return@withContext
                            }

                            // Gate 3 (A2): Revalidate connection identity, editor info, selection offsets, and 32B digest
                            val verifiedSnapshot = revalidateBeforeEncryptCommit(guard)
                            if (verifiedSnapshot == null) {
                                postBanner(
                                    "Encryption aborted — selected text or input focus changed during encryption",
                                    isError = true
                                )
                                return@withContext
                            }

                            // Gate 4 (A7 & B4): Checked host replacement + strict post-write verification
                            val writeOutcome = replaceSelectionInInput(
                                ic = ic,
                                snapshot = verifiedSnapshot,
                                expectedPlaintextDigest = guard.selectionDigest,
                                replacement = result.ciphertext
                            )
                            if (writeOutcome == HostReplacementOutcome.FAILED) {
                                postBanner(
                                    "Host app refused text replacement — plaintext was NOT encrypted",
                                    isError = true
                                )
                                return@withContext
                            }
                            if (writeOutcome == HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED) {
                                refreshSelectionSnapshot()
                                postBanner(
                                    "Encrypted token sent — host field did not verify in-place replacement",
                                    isError = true
                                )
                                return@withContext
                            }

                            // Finding B4 Issue 3: Only award the Step 4 encryption milestone when
                            // positive post-write inspection confirms the ciphertext token is present in
                            // the host field at the expected replacement location (VERIFIED_IN_PLACE)
                            // and the request's lockSeq, clearEpoch, session, and editor identity remain valid.
                            if (writeOutcome == HostReplacementOutcome.VERIFIED_IN_PLACE &&
                                isActive &&
                                generation == encryptGeneration &&
                                activeEncryptGuard === guard &&
                                guard.lockSeqAtStart == vaultRepository.currentLockEventSequence() &&
                                guard.clearEpochAtStart == vaultRepository.currentClearEpochSequence() &&
                                vaultRepository.isVaultSessionCurrentlyUnlocked() &&
                                currentInputConnection === guard.inputConnection
                            ) {
                                val expectedClearEpoch = guard.clearEpochAtStart
                                serviceScope.launch {
                                    runCatching {
                                        vaultRepository.recordImeEncryptCompleted(expectedClearEpoch)
                                    }.onFailure {
                                        postBanner(
                                            "Encrypted text replaced, but setup milestone could not be saved",
                                            isError = true
                                        )
                                    }
                                }
                            }

                            refreshSelectionSnapshot()
                            postBanner(
                                "Encrypted ${result.inputCharCount} chars (CK2 portable) · replaced selection",
                                isError = false
                            )
                        }
                        is EncryptionResult.Failure -> {
                            postBanner(result.reason, isError = true)
                        }
                    }
                } finally {
                    if (activeEncryptGuard === guard) {
                        activeEncryptGuard = null
                        activeEncryptJob = null
                    }
                    guard.wipe()
                }
            }
        }
    }

    private fun handleDecryptSelection() {
        // Finding B6 Issue 1: Reconcile any missed lock sequence before starting a new decrypt request
        // so a delayed vaultLockEventFlow emission cannot retroactively scrub this new request.
        syncUnobservedLockEventsIfNeeded()

        // Finding A3: Always clear snapshot and scrub any prior peek, prompt, or in-flight decrypt
        // even when currentInputConnection is null or selection validation fails early.
        activePeekTokenSnapshot = null
        val ic = currentInputConnection
        if (ic == null) {
            peekController.scrubAndClose()
            postBanner("No active input field", isError = true)
            return
        }

        val isPassword = isPasswordEditorField(currentInputEditorInfo)
        val snapshot = readCurrentSelection()
        val selectedStr = snapshot.text.toString()
        val trimmed = selectedStr.trim()
        if (!isPassword && trimmed.isNotEmpty()) {
            activePeekTokenSnapshot = trimmed
        }

        // Decrypted plaintext is NEVER written back to host InputConnection;
        // it is isolated inside the Ephemeral IME Peek Panel.
        peekController.decryptSelection(
            selectedText = selectedStr,
            isPasswordField = isPassword,
            vaultStatus = uiState.value.vaultStatus,
            onRequireVaultSetup = ::openVaultApp,
            onError = { msg ->
                activePeekTokenSnapshot = null
                postBanner(msg, isError = true)
            }
        )
    }

    private fun handleLockVault() {
        if (activeEncryptJob?.isActive == true || activeEncryptGuard != null) {
            cancelActiveEncrypt(
                reason = "Encryption cancelled — vault locked before commit",
                showErrorBanner = true
            )
        }
        activePeekTokenSnapshot = null
        peekController.onVaultLocked()
        vaultRepository.lockVault()
        lastObservedLockSeq = vaultRepository.currentLockEventSequence()
        clearSelectionState()
        postBanner("Vault locked · keys & peek buffers wiped", isError = false)
    }

    private fun replaceSelectionInInput(
        ic: InputConnection,
        snapshot: SelectionSnapshot,
        expectedPlaintextDigest: ByteArray,
        replacement: String
    ): HostReplacementOutcome {
        ic.beginBatchEdit()
        val committedOk = try {
            if (snapshot.fromExtractedText) {
                if (snapshot.end <= snapshot.start) {
                    return HostReplacementOutcome.FAILED
                }
                if (!ic.setSelection(snapshot.start, snapshot.end)) {
                    return HostReplacementOutcome.FAILED
                }
            }
            ic.commitText(replacement, 1)
        } finally {
            ic.endBatchEdit()
        }
        if (!committedOk) {
            return HostReplacementOutcome.FAILED
        }

        // Post-write verification (Finding B4 Issue 3): when the host editor supports getExtractedText,
        // verify the committed token appears at the exact expected replacement offsets (when known)
        // or immediately precedes the post-commit cursor. A token merely appearing elsewhere in the
        // editor does not satisfy location-known replacement verification.
        val originalLen = snapshot.text.length
        if (originalLen <= 0) {
            return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED
        }

        val postExtracted = ic.getExtractedText(ExtractedTextRequest(), 0)
        if (postExtracted != null && postExtracted.text != null) {
            val fullText = postExtracted.text
            if (snapshot.hasKnownRange && snapshot.start >= 0) {
                val expectedEnd = snapshot.start + replacement.length
                val matchesAtExpectedRange = expectedEnd <= fullText.length &&
                    fullText.subSequence(snapshot.start, expectedEnd).toString() == replacement
                if (!matchesAtExpectedRange) {
                    return HostReplacementOutcome.FAILED
                }
                val shiftedPlaintextRemainsAfter = expectedEnd + originalLen <= fullText.length &&
                    matchesExpectedPlaintextDigest(
                        fullText.subSequence(expectedEnd, expectedEnd + originalLen),
                        expectedPlaintextDigest
                    )
                val unreplacedPlaintextRemainsBefore = snapshot.start >= originalLen &&
                    matchesExpectedPlaintextDigest(
                        fullText.subSequence(snapshot.start - originalLen, snapshot.start),
                        expectedPlaintextDigest
                    )
                return if (shiftedPlaintextRemainsAfter || unreplacedPlaintextRemainsBefore) {
                    HostReplacementOutcome.FAILED
                } else {
                    HostReplacementOutcome.VERIFIED_IN_PLACE
                }
            } else {
                val postSelStart = minOf(postExtracted.selectionStart, postExtracted.selectionEnd)
                val postSelEnd = maxOf(postExtracted.selectionStart, postExtracted.selectionEnd)
                val tokenStart = when {
                    postSelStart >= replacement.length &&
                        postSelStart <= fullText.length &&
                        fullText.subSequence(postSelStart - replacement.length, postSelStart).toString() == replacement ->
                        postSelStart - replacement.length
                    postSelStart >= 0 &&
                        postSelEnd == postSelStart + replacement.length &&
                        postSelEnd <= fullText.length &&
                        fullText.subSequence(postSelStart, postSelEnd).toString() == replacement ->
                        postSelStart
                    else -> -1
                }
                if (tokenStart < 0) {
                    return HostReplacementOutcome.FAILED
                }
                val tokenEnd = tokenStart + replacement.length
                val plaintextBefore = tokenStart >= originalLen &&
                    matchesExpectedPlaintextDigest(
                        fullText.subSequence(tokenStart - originalLen, tokenStart),
                        expectedPlaintextDigest
                    )
                val plaintextAfter = tokenEnd + originalLen <= fullText.length &&
                    matchesExpectedPlaintextDigest(
                        fullText.subSequence(tokenEnd, tokenEnd + originalLen),
                        expectedPlaintextDigest
                    )
                return if (plaintextBefore || plaintextAfter) {
                    HostReplacementOutcome.FAILED
                } else {
                    HostReplacementOutcome.VERIFIED_IN_PLACE
                }
            }
        }

        // Fallback when getExtractedText is unsupported by the host editor (Finding 4 / B4 / S5):
        // A token merely appearing immediately before the cursor is NOT sufficient unless we also
        // confirm that the original plaintext selection was cleared and does NOT remain immediately
        // before or after the committed replacement token.

        val postSelected = ic.getSelectedText(0)
        if (!postSelected.isNullOrEmpty()) {
            if (postSelected.length == originalLen && matchesExpectedPlaintextDigest(postSelected, expectedPlaintextDigest) &&
                postSelected.toString() != replacement
            ) {
                return HostReplacementOutcome.FAILED
            }
            // Any non-empty post-commit selection cannot prove in-place replacement without full ExtractedText offsets
            return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED
        }

        val lookbackLen = originalLen + replacement.length
        val beforeWindow = ic.getTextBeforeCursor(lookbackLen, 0)?.toString()
            ?: return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED
        val afterWindow = ic.getTextAfterCursor(originalLen, 0)?.toString()
            ?: return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED

        if (!beforeWindow.endsWith(replacement)) {
            return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED
        }

        val prefixBeforeToken = beforeWindow.removeSuffix(replacement)
        if (prefixBeforeToken.length >= originalLen) {
            val trailingPrefix = prefixBeforeToken.takeLast(originalLen)
            if (matchesExpectedPlaintextDigest(trailingPrefix, expectedPlaintextDigest)) {
                // Original plaintext still immediately precedes the committed token (append instead of replace)
                return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED
            }
        }
        if (afterWindow.length >= originalLen) {
            val leadingSuffix = afterWindow.take(originalLen)
            if (matchesExpectedPlaintextDigest(leadingSuffix, expectedPlaintextDigest)) {
                // Original plaintext still immediately follows the committed token (insert instead of replace)
                return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED
            }
        }
        if (snapshot.hasKnownRange && snapshot.start in 0..originalLen && prefixBeforeToken.length != snapshot.start) {
            return HostReplacementOutcome.ACKNOWLEDGED_UNVERIFIED
        }

        return HostReplacementOutcome.VERIFIED_IN_PLACE
    }

    private fun matchesExpectedPlaintextDigest(candidate: CharSequence, expectedDigest: ByteArray): Boolean {
        val candidateDigest = try {
            computeSnapshotDigest(candidate)
        } catch (_: Throwable) {
            return false
        }
        return try {
            MessageDigest.isEqual(expectedDigest, candidateDigest)
        } finally {
            candidateDigest.fill(0)
        }
    }

    private fun handleSelectAll() {
        val ic = currentInputConnection ?: return
        ic.performContextMenuAction(android.R.id.selectAll)
        serviceScope.launch {
            delay(50)
            refreshSelectionSnapshot()
        }
    }

    private fun commitTextInput(text: String, origin: KeyOrigin) {
        peekController.onKeyCommit(
            text = text,
            origin = origin,
            onBufferLimitExceeded = { msg -> postBanner(msg, isError = true) },
            fallbackCommitToHost = { hostText ->
                currentInputConnection?.commitText(hostText, 1)
                refreshSelectionSnapshot()
            }
        )
    }

    private fun handleBackspace(origin: KeyOrigin) {
        peekController.onBackspace(origin) {
            val ic = currentInputConnection ?: return@onBackspace
            val selected = ic.getSelectedText(0)
            if (!selected.isNullOrEmpty()) {
                ic.commitText("", 1)
            } else {
                ic.deleteSurroundingText(1, 0)
            }
            refreshSelectionSnapshot()
        }
    }

    private fun handleEnter(origin: KeyOrigin) {
        peekController.onEnter(
            origin = origin,
            fallbackEnterHost = {
                val ic = currentInputConnection ?: return@onEnter
                val editorInfo = currentInputEditorInfo
                val actionId = editorInfo?.imeOptions?.and(EditorInfo.IME_MASK_ACTION) ?: EditorInfo.IME_ACTION_NONE
                val isMultiLine = (editorInfo?.inputType ?: 0) and EditorInfo.TYPE_TEXT_FLAG_MULTI_LINE != 0
                if (!isMultiLine && actionId != EditorInfo.IME_ACTION_NONE && actionId != EditorInfo.IME_ACTION_UNSPECIFIED) {
                    ic.performEditorAction(actionId)
                } else {
                    ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, KeyEvent.KEYCODE_ENTER))
                    ic.sendKeyEvent(KeyEvent(KeyEvent.ACTION_UP, KeyEvent.KEYCODE_ENTER))
                }
            },
            onError = { msg -> postBanner(msg, isError = true) }
        )
    }

    private fun switchKeyboard() {
        if (peekController.state.value.isPassphrasePromptActive) {
            postBanner(
                "Use ÀÉ or U+ hex for Unicode while Passphrase Prompt is active (or tap Cancel)",
                isError = false
            )
            return
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            val switched = switchToNextInputMethod(false)
            if (switched) return
        }
        val imm = getSystemService(INPUT_METHOD_SERVICE) as? InputMethodManager
        imm?.showInputMethodPicker()
    }

    private fun openVaultApp() {
        val intent = Intent(this, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        }
        startActivity(intent)
    }

    private fun postBanner(message: String, isError: Boolean) {
        bannerClearJob?.cancel()
        uiState.update { it.copy(bannerMessage = message, isErrorBanner = isError) }
        bannerClearJob = serviceScope.launch {
            delay(3600)
            uiState.update { it.copy(bannerMessage = null, isErrorBanner = false) }
        }
    }
}

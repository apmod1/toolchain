package com.example.ime

import android.content.Context
import android.graphics.Paint
import android.graphics.Typeface
import androidx.core.content.res.ResourcesCompat
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Backspace
import androidx.compose.material.icons.automirrored.filled.KeyboardReturn
import androidx.compose.material.icons.filled.ArrowUpward
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Key
import androidx.compose.material.icons.filled.Keyboard
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.LockOpen
import androidx.compose.material.icons.filled.SelectAll
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.SpaceBar
import androidx.compose.material.icons.filled.Timer
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material.icons.filled.WarningAmber
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.ripple
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.R
import com.example.crypto.CiphertextMetadata
import com.example.crypto.HardwareBackingLevel
import com.example.crypto.LibsodiumEngine
import com.example.crypto.VaultStatus
import com.example.crypto.ZeroizableChars
import com.example.ui.theme.JetBrainsMonoFontFamily
import java.util.Locale

data class ImeUiState(
    val vaultStatus: VaultStatus = VaultStatus(),
    val selectedText: String = "",
    val selectionLength: Int = 0,
    val isPasswordField: Boolean = false,
    val selectionMetadata: CiphertextMetadata? = null,
    val isLocalVaultSaltMatch: Boolean = false,
    val selectionTokenCount: Int = 0,
    val isBusy: Boolean = false,
    val bannerMessage: String? = null,
    val isErrorBanner: Boolean = false,
    val peekState: EphemeralPeekUiState = EphemeralPeekUiState()
)

private enum class ShiftMode { OFF, SINGLE, CAPS_LOCK }

internal fun formatSelectionBadgeText(state: ImeUiState, isEncryptedSelection: Boolean): String {
    if (state.isPasswordField) return "Protected password field"
    if (state.selectionTokenCount > 1) {
        return "${state.selectionTokenCount} tokens selected · select 1"
    }
    val meta = state.selectionMetadata
    if (meta != null && isEncryptedSelection) {
        if (!meta.isValidEnvelope) {
            return "${meta.prefix} · Invalid (${meta.nonceHex})"
        }
        return if (meta.isPortableV2) {
            val statusPart = when {
                !state.vaultStatus.isConfigured -> "Passphrase"
                !state.vaultStatus.isUnlocked -> "Locked · Passphrase"
                state.isLocalVaultSaltMatch -> "Local Salt"
                else -> "Foreign Salt"
            }
            "${meta.prefix} · ${meta.totalPayloadBytes}B · $statusPart"
        } else {
            val statusPart = when {
                !state.vaultStatus.isConfigured -> "Needs Vault"
                !state.vaultStatus.isUnlocked -> "Local Vault · Locked"
                else -> "Local Vault"
            }
            "${meta.prefix} · ${meta.totalPayloadBytes}B · $statusPart"
        }
    }
    if (isEncryptedSelection) {
        return "CipherKey token · ${state.selectionLength} chars"
    }
    if (state.selectionLength > 0) {
        return "${state.selectionLength} chars selected"
    }
    return when {
        !state.vaultStatus.isConfigured -> "Set password in Vault"
        !state.vaultStatus.isUnlocked -> "Vault Locked · Tap to Unlock"
        else -> "Select text to encrypt"
    }
}

internal fun computeCharArrayLineRanges(
    chars: CharArray,
    maxWidthPx: Float,
    breakTextFn: (CharArray, Int, Int, Float) -> Int
): List<IntRange> {
    if (chars.isEmpty()) return emptyList()
    val ranges = mutableListOf<IntRange>()
    var index = 0
    val len = chars.size
    while (index < len) {
        if (chars[index] == '\n') {
            ranges.add(index until index)
            index++
            continue
        }
        var newlineIdx = index
        while (newlineIdx < len && chars[newlineIdx] != '\n') {
            newlineIdx++
        }
        var segStart = index
        while (segStart < newlineIdx) {
            val remaining = newlineIdx - segStart
            val fitted = if (maxWidthPx > 0f) {
                breakTextFn(chars, segStart, remaining, maxWidthPx).coerceIn(1, remaining)
            } else {
                remaining.coerceAtMost(32)
            }
            val segEnd = segStart + fitted
            ranges.add(segStart until segEnd)
            segStart = segEnd
        }
        index = if (newlineIdx < len && chars[newlineIdx] == '\n') newlineIdx + 1 else newlineIdx
    }
    return ranges
}

@Composable
fun CipherKeyImePanel(
    state: ImeUiState,
    onEncryptClick: () -> Unit,
    onDecryptClick: () -> Unit,
    onSelectAllClick: () -> Unit,
    onLockVaultClick: () -> Unit,
    onOpenVaultClick: () -> Unit,
    onCommitChar: (String, KeyOrigin) -> Unit,
    onBackspace: (KeyOrigin) -> Unit,
    onEnter: (KeyOrigin) -> Unit,
    onSwitchKeyboard: () -> Unit,
    onHoldToRevealStart: () -> Unit = {},
    onHoldToRevealEnd: () -> Unit = {},
    onScrubPeek: () -> Unit = {},
    onSubmitPassphrase: () -> Unit = {},
    onCancelPassphrase: () -> Unit = {},
    onToggleUnicodeHex: () -> Unit = {},
    onCommitUnicodeHex: () -> Unit = {},
    onPeekDisplayed: () -> Unit = {}
) {
    val haptic = LocalHapticFeedback.current
    // Follow-up Finding 1.2: the origin of every key is the prompt the user SAW, that is, the state this composition
    // rendered, not whatever the controller's state is when the tap is finally processed. A lock can close the prompt
    // between the frame the user looked at and the tap; the tap then still says "passphrase" and the controller drops
    // it instead of typing it into the host editor. These wrappers are recreated on every recomposition (never
    // remembered), so they always carry the origin of the latest composed frame.
    val keyOrigin = keyOriginOf(state.peekState)
    val commitChar: (String) -> Unit = { ch -> onCommitChar(ch, keyOrigin) }
    val backspaceKey: () -> Unit = { onBackspace(keyOrigin) }
    val enterKey: () -> Unit = { onEnter(keyOrigin) }
    var shiftMode by remember { mutableStateOf(ShiftMode.OFF) }
    // Finding B5: the layout state is keyed on the controller's prompt-close counter, so when the prompt
    // closes for any reason (including lock, expiry or teardown) the reset happens in the very same
    // composition that renders the closed prompt, with no frame in symbols/accents mode. Keying on the
    // counter rather than on isPassphrasePromptActive means opening a prompt, or an unrelated status
    // emission, never resets the user's layout, and a close-then-reopen that StateFlow conflated into
    // one emission still resets.
    val promptCloseSequence = state.peekState.promptCloseSequence
    var symbolsMode by remember(promptCloseSequence) { mutableStateOf(false) }
    var accentsMode by remember(promptCloseSequence) { mutableStateOf(false) }
    var symbolPage by remember(promptCloseSequence) { mutableIntStateOf(0) }

    // Secondary safeguard for states that did not come through the controller's write path.
    LaunchedEffect(state.peekState.isPassphrasePromptActive) {
        if (!state.peekState.isPassphrasePromptActive) {
            accentsMode = false
            symbolsMode = false
            symbolPage = 0
        }
    }

    val isEncryptedSelection = remember(state.selectedText) {
        LibsodiumEngine.isEncryptedToken(state.selectedText)
    }
    val combinedBusy = state.isBusy || state.peekState.isBusy
    val badgeText = remember(state, isEncryptedSelection) {
        formatSelectionBadgeText(state, isEncryptedSelection)
    }

    val colorScheme = MaterialTheme.colorScheme

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(colorScheme.background)
            .border(
                width = 1.dp,
                color = colorScheme.outlineVariant
            )
            .windowInsetsPadding(WindowInsets.navigationBars)
            .padding(horizontal = 6.dp, vertical = 6.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        // Ephemeral Peek Panel OR In-IME Passphrase Prompt OR Standard Action Toolbar
        if (state.peekState.isVisible) {
            EphemeralPeekPanelCard(
                peekState = state.peekState,
                onHoldToRevealStart = {
                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                    onHoldToRevealStart()
                },
                onHoldToRevealEnd = onHoldToRevealEnd,
                onScrubPeek = {
                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                    onScrubPeek()
                },
                onPeekDisplayed = onPeekDisplayed
            )
        } else {
            // 1. Cryptographic Action Toolbar
            Surface(
                color = colorScheme.surface,
                shape = RoundedCornerShape(14.dp),
                tonalElevation = 2.dp,
                modifier = Modifier
                    .fillMaxWidth()
                    .border(1.dp, colorScheme.outline, RoundedCornerShape(14.dp))
            ) {
                Column(
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    if (state.peekState.isPassphrasePromptActive) {
                        InImePassphrasePromptBar(
                            peekState = state.peekState,
                            isAccentsActive = accentsMode,
                            onToggleAccents = {
                                if (state.peekState.isUnicodeHexMode) {
                                    onToggleUnicodeHex()
                                }
                                accentsMode = !accentsMode
                                if (accentsMode) {
                                    symbolsMode = false
                                    symbolPage = 0
                                }
                            },
                            onToggleUnicodeHex = {
                                accentsMode = false
                                onToggleUnicodeHex()
                            },
                            onCommitUnicodeHex = onCommitUnicodeHex,
                            onSubmit = {
                                haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                accentsMode = false
                                symbolsMode = false
                                symbolPage = 0
                                onSubmitPassphrase()
                            },
                            onCancel = {
                                accentsMode = false
                                symbolsMode = false
                                symbolPage = 0
                                onCancelPassphrase()
                            }
                        )
                    } else {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            // Vault / Hardware status or Selection readout
                            if (!state.vaultStatus.isConfigured) {
                                Row(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clip(RoundedCornerShape(10.dp))
                                        .background(colorScheme.tertiaryContainer)
                                        .clickable { onOpenVaultClick() }
                                        .padding(horizontal = 10.dp, vertical = 8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    Icon(
                                        imageVector = Icons.Filled.WarningAmber,
                                        contentDescription = stringResource(R.string.cd_vault_settings),
                                        tint = colorScheme.onTertiaryContainer,
                                        modifier = Modifier.size(16.dp)
                                    )
                                    Text(
                                        text = badgeText,
                                        style = MaterialTheme.typography.labelMedium,
                                        color = colorScheme.onTertiaryContainer,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.testTag("ime_selection_badge")
                                    )
                                }
                            } else if (!state.vaultStatus.isUnlocked) {
                                Row(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clip(RoundedCornerShape(10.dp))
                                        .background(colorScheme.tertiaryContainer)
                                        .clickable { onOpenVaultClick() }
                                        .padding(horizontal = 10.dp, vertical = 8.dp)
                                        .testTag("ime_unlock_vault_chip"),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    Icon(
                                        imageVector = Icons.Filled.Lock,
                                        contentDescription = stringResource(R.string.cd_vault_settings),
                                        tint = colorScheme.onTertiaryContainer,
                                        modifier = Modifier.size(16.dp)
                                    )
                                    Text(
                                        text = badgeText,
                                        style = MaterialTheme.typography.labelMedium,
                                        color = colorScheme.onTertiaryContainer,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.testTag("ime_selection_badge")
                                    )
                                }
                            } else {
                                Column(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clickable { onOpenVaultClick() }
                                ) {
                                    Row(
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                                    ) {
                                        Icon(
                                            imageVector = Icons.Filled.Shield,
                                            contentDescription = null,
                                            tint = if (state.vaultStatus.keyProtectionWarning == null) {
                                                colorScheme.primary
                                            } else {
                                                colorScheme.tertiary
                                            },
                                            modifier = Modifier.size(13.dp)
                                        )
                                        val backingText = if (state.vaultStatus.hardwareBacking == HardwareBackingLevel.STRONGBOX) {
                                            "Unlocked · StrongBox"
                                        } else {
                                            "Unlocked · ${state.vaultStatus.hardwareBacking.label}"
                                        }
                                        Text(
                                            text = if (state.vaultStatus.keyProtectionWarning != null) {
                                                "$backingText (Unbound)"
                                            } else {
                                                backingText
                                            },
                                            style = MaterialTheme.typography.labelSmall,
                                            color = if (state.vaultStatus.keyProtectionWarning == null) {
                                                colorScheme.primary
                                            } else {
                                                colorScheme.tertiary
                                            },
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis
                                        )
                                    }
                                    Text(
                                        text = badgeText,
                                        style = MaterialTheme.typography.bodySmall,
                                        color = if (state.selectionLength > 0) {
                                            colorScheme.onSurface
                                        } else {
                                            colorScheme.onSurfaceVariant
                                        },
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.testTag("ime_selection_badge")
                                    )
                                }

                                // Quick Lock Session button when unlocked
                                IconButton(
                                    onClick = {
                                        haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                        onLockVaultClick()
                                    },
                                    modifier = Modifier
                                        .size(40.dp)
                                        .clip(RoundedCornerShape(10.dp))
                                        .background(colorScheme.surfaceContainerHigh)
                                        .testTag("ime_lock_vault_button")
                                ) {
                                    Icon(
                                        imageVector = Icons.Filled.Lock,
                                        contentDescription = "Lock Vault Session",
                                        tint = colorScheme.tertiary,
                                        modifier = Modifier.size(18.dp)
                                    )
                                }
                            }

                            // Select All shortcut chip
                            IconButton(
                                onClick = {
                                    haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                    onSelectAllClick()
                                },
                                modifier = Modifier
                                    .size(40.dp)
                                    .clip(RoundedCornerShape(10.dp))
                                    .background(colorScheme.surfaceContainerHigh)
                                    .testTag("ime_select_all_button")
                            ) {
                                Icon(
                                    imageVector = Icons.Filled.SelectAll,
                                    contentDescription = "Select all text",
                                    tint = colorScheme.onSurfaceVariant,
                                    modifier = Modifier.size(18.dp)
                                )
                            }

                            // Decrypt (Peek) button — isolated in-IME peek (supports local + cross-device CK2)
                            if (isEncryptedSelection) {
                                OutlinedButton(
                                    onClick = {
                                        haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                        onDecryptClick()
                                    },
                                    enabled = !combinedBusy && !state.isPasswordField,
                                    shape = RoundedCornerShape(10.dp),
                                    contentPadding = PaddingValues(horizontal = 10.dp, vertical = 0.dp),
                                    modifier = Modifier
                                        .height(40.dp)
                                        .testTag("ime_decrypt_button")
                                ) {
                                    Icon(
                                        imageVector = Icons.Filled.LockOpen,
                                        contentDescription = stringResource(R.string.cd_decrypt_selection),
                                        modifier = Modifier.size(15.dp)
                                    )
                                    Spacer(modifier = Modifier.width(4.dp))
                                    Text(
                                        text = stringResource(R.string.action_decrypt),
                                        style = MaterialTheme.typography.labelLarge,
                                        fontSize = 13.sp
                                    )
                                }
                            }

                            // Primary ENCRYPT button
                            Button(
                                onClick = {
                                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                    onEncryptClick()
                                },
                                enabled = !combinedBusy && !state.isPasswordField,
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = colorScheme.primary,
                                    contentColor = colorScheme.onPrimary
                                ),
                                shape = RoundedCornerShape(10.dp),
                                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 0.dp),
                                modifier = Modifier
                                    .height(40.dp)
                                    .testTag("ime_encrypt_button")
                            ) {
                                if (combinedBusy) {
                                    CircularProgressIndicator(
                                        strokeWidth = 2.dp,
                                        color = colorScheme.onPrimary,
                                        modifier = Modifier.size(15.dp)
                                    )
                                } else {
                                    Icon(
                                        imageVector = Icons.Filled.Lock,
                                        contentDescription = stringResource(R.string.cd_encrypt_selection),
                                        modifier = Modifier.size(15.dp)
                                    )
                                }
                                Spacer(modifier = Modifier.width(5.dp))
                                Text(
                                    text = stringResource(R.string.action_encrypt),
                                    style = MaterialTheme.typography.labelLarge,
                                    fontSize = 13.sp,
                                    fontWeight = FontWeight.Bold
                                )
                            }
                        }
                    }

                    // Inline feedback status banner
                    AnimatedVisibility(
                        visible = !state.bannerMessage.isNullOrBlank(),
                        enter = fadeIn(),
                        exit = fadeOut()
                    ) {
                        val msg = state.bannerMessage.orEmpty()
                        val bgColor = if (state.isErrorBanner) {
                            colorScheme.errorContainer
                        } else {
                            colorScheme.primaryContainer
                        }
                        val fgColor = if (state.isErrorBanner) {
                            colorScheme.onErrorContainer
                        } else {
                            colorScheme.onPrimaryContainer
                        }
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(8.dp))
                                .background(bgColor)
                                .padding(horizontal = 8.dp, vertical = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            Icon(
                                imageVector = Icons.Filled.Key,
                                contentDescription = null,
                                tint = fgColor,
                                modifier = Modifier.size(13.dp)
                            )
                            Text(
                                text = msg,
                                style = MaterialTheme.typography.labelSmall,
                                color = fgColor,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    }
                }
            }
        }

        // 2. Interactive QWERTY / Symbols / Accents / Unicode Hex Keyboard Rows (hidden while Ephemeral Peek Panel is active)
        if (!state.peekState.isVisible) {
            if (state.peekState.isPassphrasePromptActive && state.peekState.isUnicodeHexMode) {
                val hexRow1 = listOf("0", "1", "2", "3", "4", "5", "6", "7")
                val hexRow2 = listOf("8", "9", "A", "B", "C", "D", "E", "F")
                KeyRow(
                    keys = hexRow1,
                    isUpper = false,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                    }
                )
                KeyRow(
                    keys = hexRow2,
                    isUpper = false,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                    }
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.5f)
                            .testTag("ime_unicode_cancel_button"),
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            onToggleUnicodeHex()
                        }
                    ) {
                        Text("ABC", style = MaterialTheme.typography.labelLarge, fontSize = 12.sp)
                    }
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(3.5f)
                            .testTag("ime_unicode_insert_button"),
                        containerColor = colorScheme.primaryContainer,
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                            onCommitUnicodeHex()
                        }
                    ) {
                        Text(
                            text = if (state.peekState.unicodeHexInput.isEmpty()) {
                                "Insert U+ Codepoint"
                            } else {
                                "Insert U+${state.peekState.unicodeHexInput}"
                            },
                            style = MaterialTheme.typography.labelLarge,
                            color = colorScheme.onPrimaryContainer
                        )
                    }
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_backspace_key"),
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            backspaceKey()
                        }
                    ) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.Backspace,
                            contentDescription = stringResource(R.string.cd_backspace),
                            tint = colorScheme.onSurface,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }
            } else if (accentsMode) {
                val acc1 = listOf("á", "à", "â", "ä", "é", "è", "ê", "ë", "í", "î")
                val acc2 = listOf("ó", "ò", "ô", "ö", "ú", "ù", "û", "ü", "ñ", "ç")
                val acc3 = listOf("ã", "å", "æ", "ø", "œ", "ß", "ÿ")

                KeyRow(
                    keys = acc1,
                    isUpper = shiftMode != ShiftMode.OFF,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                        if (shiftMode == ShiftMode.SINGLE) shiftMode = ShiftMode.OFF
                    }
                )
                KeyRow(
                    keys = acc2,
                    isUpper = shiftMode != ShiftMode.OFF,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                        if (shiftMode == ShiftMode.SINGLE) shiftMode = ShiftMode.OFF
                    }
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_shift_key"),
                        isHighlighted = shiftMode != ShiftMode.OFF,
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            shiftMode = when (shiftMode) {
                                ShiftMode.OFF -> ShiftMode.SINGLE
                                ShiftMode.SINGLE -> ShiftMode.CAPS_LOCK
                                ShiftMode.CAPS_LOCK -> ShiftMode.OFF
                            }
                        }
                    ) {
                        Icon(
                            imageVector = Icons.Filled.ArrowUpward,
                            contentDescription = stringResource(R.string.cd_shift),
                            tint = if (shiftMode != ShiftMode.OFF) colorScheme.primary else colorScheme.onSurface,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                    acc3.forEach { key ->
                        val label = if (shiftMode != ShiftMode.OFF && key != "ß") key.uppercase() else key
                        CharKeyCap(
                            label = label,
                            modifier = Modifier.weight(1f),
                            onClick = {
                                haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                commitChar(label)
                                if (shiftMode == ShiftMode.SINGLE) shiftMode = ShiftMode.OFF
                            }
                        )
                    }
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_backspace_key"),
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            backspaceKey()
                        }
                    ) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.Backspace,
                            contentDescription = stringResource(R.string.cd_backspace),
                            tint = colorScheme.onSurface,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }
            } else if (!symbolsMode) {
                val row1 = listOf("q", "w", "e", "r", "t", "y", "u", "i", "o", "p")
                val row2 = listOf("a", "s", "d", "f", "g", "h", "j", "k", "l")
                val row3 = listOf("z", "x", "c", "v", "b", "n", "m")

                KeyRow(
                    keys = row1,
                    isUpper = shiftMode != ShiftMode.OFF,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                        if (shiftMode == ShiftMode.SINGLE) shiftMode = ShiftMode.OFF
                    }
                )

                KeyRow(
                    keys = row2,
                    isUpper = shiftMode != ShiftMode.OFF,
                    horizontalInset = 14.dp,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                        if (shiftMode == ShiftMode.SINGLE) shiftMode = ShiftMode.OFF
                    }
                )

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_shift_key"),
                        isHighlighted = shiftMode != ShiftMode.OFF,
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            shiftMode = when (shiftMode) {
                                ShiftMode.OFF -> ShiftMode.SINGLE
                                ShiftMode.SINGLE -> ShiftMode.CAPS_LOCK
                                ShiftMode.CAPS_LOCK -> ShiftMode.OFF
                            }
                        }
                    ) {
                        Icon(
                            imageVector = Icons.Filled.ArrowUpward,
                            contentDescription = stringResource(R.string.cd_shift),
                            tint = if (shiftMode != ShiftMode.OFF) colorScheme.primary else colorScheme.onSurface,
                            modifier = Modifier.size(18.dp)
                        )
                    }

                    row3.forEach { key ->
                        val label = if (shiftMode != ShiftMode.OFF) key.uppercase() else key
                        CharKeyCap(
                            label = label,
                            modifier = Modifier.weight(1f),
                            onClick = {
                                haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                commitChar(label)
                                if (shiftMode == ShiftMode.SINGLE) shiftMode = ShiftMode.OFF
                            }
                        )
                    }

                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_backspace_key"),
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            backspaceKey()
                        }
                    ) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.Backspace,
                            contentDescription = stringResource(R.string.cd_backspace),
                            tint = colorScheme.onSurface,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }
            } else if (symbolPage == 0) {
                val sym1 = listOf("1", "2", "3", "4", "5", "6", "7", "8", "9", "0")
                val sym2 = listOf("@", "#", "$", "_", "&", "-", "+", "(", ")", "/")
                val sym3 = listOf("*", "\"", "'", ":", ";", "!", "?", ",")

                KeyRow(
                    keys = sym1,
                    isUpper = false,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                    }
                )
                KeyRow(
                    keys = sym2,
                    isUpper = false,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                    }
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_symbol_page_toggle"),
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            symbolPage = 1
                        }
                    ) {
                        Text("=\\<", style = MaterialTheme.typography.labelLarge, fontSize = 12.sp)
                    }
                    sym3.forEach { sym ->
                        CharKeyCap(
                            label = sym,
                            modifier = Modifier.weight(1f),
                            onClick = {
                                haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                commitChar(sym)
                            }
                        )
                    }
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_backspace_key"),
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            backspaceKey()
                        }
                    ) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.Backspace,
                            contentDescription = stringResource(R.string.cd_backspace),
                            tint = colorScheme.onSurface,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }
            } else {
                // Symbol Page 2: covers all remaining ASCII symbols (~ ` | ^ % = < > [ ] { } \)
                val ext1 = listOf("~", "`", "|", "^", "%", "=", "<", ">", "[", "]")
                val ext2 = listOf("{", "}", "\\", "€", "£", "¥", "°", "•", "±", "§")
                val ext3 = listOf("*", "\"", "'", ":", ";", "!", "?", ",")

                KeyRow(
                    keys = ext1,
                    isUpper = false,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                    }
                )
                KeyRow(
                    keys = ext2,
                    isUpper = false,
                    onKeyPress = { ch ->
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(ch)
                    }
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_symbol_page_toggle"),
                        isHighlighted = true,
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            symbolPage = 0
                        }
                    ) {
                        Text("?123", style = MaterialTheme.typography.labelLarge, fontSize = 12.sp)
                    }
                    ext3.forEach { sym ->
                        CharKeyCap(
                            label = sym,
                            modifier = Modifier.weight(1f),
                            onClick = {
                                haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                commitChar(sym)
                            }
                        )
                    }
                    ActionKeyCap(
                        modifier = Modifier
                            .weight(1.35f)
                            .testTag("ime_backspace_key"),
                        onClick = {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            backspaceKey()
                        }
                    ) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.Backspace,
                            contentDescription = stringResource(R.string.cd_backspace),
                            tint = colorScheme.onSurface,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }
            }

            // Bottom Spacebar Row
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(5.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                ActionKeyCap(
                    modifier = Modifier
                        .weight(1.35f)
                        .testTag("ime_symbols_toggle"),
                    onClick = {
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        if (accentsMode) {
                            accentsMode = false
                            symbolsMode = false
                        } else {
                            symbolsMode = !symbolsMode
                            if (!symbolsMode) symbolPage = 0
                        }
                    }
                ) {
                    Text(
                        text = if (symbolsMode || accentsMode) "ABC" else "?123",
                        style = MaterialTheme.typography.labelLarge,
                        fontSize = 13.sp,
                        color = colorScheme.onSurface
                    )
                }

                ActionKeyCap(
                    modifier = Modifier
                        .weight(1f)
                        .testTag("ime_switch_keyboard_key"),
                    onClick = {
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        onSwitchKeyboard()
                    }
                ) {
                    Icon(
                        imageVector = Icons.Filled.Keyboard,
                        contentDescription = stringResource(R.string.cd_switch_keyboard),
                        tint = colorScheme.secondary,
                        modifier = Modifier.size(18.dp)
                    )
                }

                ActionKeyCap(
                    modifier = Modifier
                        .weight(4.2f)
                        .testTag("ime_space_key"),
                    onClick = {
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(" ")
                    }
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Filled.SpaceBar,
                            contentDescription = "Space",
                            tint = colorScheme.onSurfaceVariant,
                            modifier = Modifier.size(16.dp)
                        )
                        Text(
                            text = if (state.peekState.isPassphrasePromptActive) {
                                "Passphrase Space"
                            } else {
                                "CipherKey"
                            },
                            style = MaterialTheme.typography.labelSmall,
                            color = colorScheme.onSurfaceVariant
                        )
                    }
                }

                CharKeyCap(
                    label = ".",
                    modifier = Modifier.weight(0.95f),
                    onClick = {
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        commitChar(".")
                    }
                )

                ActionKeyCap(
                    modifier = Modifier
                        .weight(1.5f)
                        .testTag("ime_enter_key"),
                    containerColor = colorScheme.primaryContainer,
                    onClick = {
                        haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                        if (state.peekState.isPassphrasePromptActive &&
                            !state.peekState.isUnicodeHexMode &&
                            state.peekState.passphraseLength > 0
                        ) {
                            accentsMode = false
                            symbolsMode = false
                            symbolPage = 0
                        }
                        enterKey()
                    }
                ) {
                    Icon(
                        imageVector = Icons.AutoMirrored.Filled.KeyboardReturn,
                        contentDescription = stringResource(R.string.cd_enter),
                        tint = colorScheme.onPrimaryContainer,
                        modifier = Modifier.size(18.dp)
                    )
                }
            }
        }
    }
}

@Composable
private fun EphemeralPeekPanelCard(
    peekState: EphemeralPeekUiState,
    onHoldToRevealStart: () -> Unit,
    onHoldToRevealEnd: () -> Unit,
    onScrubPeek: () -> Unit,
    onPeekDisplayed: () -> Unit = {}
) {
    val colorScheme = MaterialTheme.colorScheme
    val progress = if (peekState.totalTimeoutMillis > 0L) {
        (peekState.remainingMillis.toFloat() / peekState.totalTimeoutMillis.toFloat()).coerceIn(0f, 1f)
    } else {
        0f
    }
    val secondsLabel = String.format(Locale.US, "%.1fs", peekState.remainingMillis / 1000f)

    Surface(
        color = colorScheme.surface,
        shape = RoundedCornerShape(16.dp),
        tonalElevation = 3.dp,
        modifier = Modifier
            .fillMaxWidth()
            .border(1.dp, colorScheme.primary.copy(alpha = 0.7f), RoundedCornerShape(16.dp))
            .testTag("ime_ephemeral_peek_panel")
    ) {
        Column(
            modifier = Modifier.padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    Icon(
                        imageVector = Icons.Filled.Shield,
                        contentDescription = null,
                        tint = colorScheme.primary,
                        modifier = Modifier.size(16.dp)
                    )
                    Text(
                        text = "Ephemeral Peek · Host Isolated",
                        style = MaterialTheme.typography.labelLarge,
                        color = colorScheme.onSurface
                    )
                }

                Surface(
                    color = colorScheme.secondaryContainer,
                    shape = RoundedCornerShape(50)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Filled.Timer,
                            contentDescription = "Auto-wipe countdown",
                            tint = colorScheme.onSecondaryContainer,
                            modifier = Modifier.size(13.dp)
                        )
                        Text(
                            text = secondsLabel,
                            style = MaterialTheme.typography.labelSmall,
                            color = colorScheme.onSecondaryContainer,
                            modifier = Modifier.testTag("ime_peek_countdown_text")
                        )
                    }
                }
            }

            LinearProgressIndicator(
                progress = { progress },
                color = colorScheme.secondary,
                trackColor = colorScheme.surfaceContainerHigh,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(4.dp)
                    .clip(RoundedCornerShape(2.dp))
            )

            // Verified MAC & Salt metadata pill
            Text(
                text = if (peekState.isPortableV2) {
                    "Verified Poly1305 MAC · 16B Salt Bound (${peekState.tokenSaltPreview})"
                } else {
                    "Verified Poly1305 MAC · Legacy CK1"
                },
                style = MaterialTheme.typography.labelSmall,
                color = colorScheme.primary
            )

            // Shielded / Hold-to-Reveal Plaintext Box:
            // Draws directly from CharArray via nativeCanvas.drawText(char[], ...) with ZERO JVM String allocation.
            val buf = peekState.secretBuffer
            val canReveal = peekState.isRevealed && buf != null && !buf.isWiped

            LaunchedEffect(peekState.isVisible, buf) {
                if (peekState.isVisible && buf != null && !buf.isWiped) {
                    onPeekDisplayed()
                }
            }

            if (!peekState.errorBanner.isNullOrBlank()) {
                Text(
                    text = peekState.errorBanner,
                    style = MaterialTheme.typography.labelSmall,
                    color = colorScheme.error,
                    modifier = Modifier.testTag("ime_peek_error_banner")
                )
            }

            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(
                        if (canReveal) {
                            colorScheme.primaryContainer.copy(alpha = 0.45f)
                        } else {
                            colorScheme.surfaceContainerHigh
                        }
                    )
                    .border(
                        width = 1.dp,
                        color = if (canReveal) colorScheme.primary else colorScheme.outlineVariant,
                        shape = RoundedCornerShape(12.dp)
                    )
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                if (peekState.isRevealed && buf != null && !buf.isWiped) {
                    ZeroStringCharArrayCanvas(
                        secretBuffer = buf,
                        textColor = colorScheme.onSurface,
                        modifier = Modifier
                            .fillMaxWidth()
                            .testTag("ime_peek_plaintext_display")
                    )
                } else {
                    Text(
                        text = "•••• •••• •••• ••••",
                        style = MaterialTheme.typography.bodyLarge.copy(
                            fontFamily = JetBrainsMonoFontFamily
                        ),
                        color = colorScheme.onSurfaceVariant,
                        modifier = Modifier.testTag("ime_peek_plaintext_display")
                    )
                }
                Text(
                    text = if (canReveal) {
                        "Revealing from zeroizable CharArray — release to re-mask"
                    } else {
                        "Plaintext shielded in RAM · Hold button below to peek"
                    },
                    style = MaterialTheme.typography.labelSmall,
                    color = colorScheme.onSurfaceVariant
                )
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .weight(1f)
                        .height(48.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(
                            if (peekState.isRevealed) colorScheme.primary else colorScheme.primaryContainer
                        )
                        .border(1.dp, colorScheme.primary, RoundedCornerShape(12.dp))
                        .pointerInput(Unit) {
                            detectTapGestures(
                                onPress = {
                                    onHoldToRevealStart()
                                    try {
                                        tryAwaitRelease()
                                    } finally {
                                        onHoldToRevealEnd()
                                    }
                                }
                            )
                        }
                        .testTag("ime_peek_reveal_button"),
                    contentAlignment = Alignment.Center
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        Icon(
                            imageVector = if (peekState.isRevealed) {
                                Icons.Filled.Visibility
                            } else {
                                Icons.Filled.VisibilityOff
                            },
                            contentDescription = "Hold to reveal plaintext",
                            tint = if (peekState.isRevealed) {
                                colorScheme.onPrimary
                            } else {
                                colorScheme.onPrimaryContainer
                            },
                            modifier = Modifier.size(18.dp)
                        )
                        Text(
                            text = if (peekState.isRevealed) "Revealing..." else "Hold to Reveal",
                            style = MaterialTheme.typography.labelLarge,
                            color = if (peekState.isRevealed) {
                                colorScheme.onPrimary
                            } else {
                                colorScheme.onPrimaryContainer
                            }
                        )
                    }
                }

                OutlinedButton(
                    onClick = onScrubPeek,
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier
                        .height(48.dp)
                        .testTag("ime_peek_scrub_button")
                ) {
                    Icon(
                        imageVector = Icons.Filled.Close,
                        contentDescription = "Scrub plaintext and close",
                        modifier = Modifier.size(18.dp)
                    )
                    Spacer(modifier = Modifier.width(4.dp))
                    Text("Scrub Now")
                }
            }
        }
    }
}

internal fun resolveJetBrainsMonoTypeface(context: Context): Typeface {
    return runCatching { ResourcesCompat.getFont(context, R.font.jetbrains_mono) }
        .getOrNull() ?: Typeface.MONOSPACE
}

/**
 * Renders a ZeroizableChars CharArray directly onto the native Android Canvas without ever
 * allocating an immutable java.lang.String or emitting plaintext into Compose Semantics.
 */
@Composable
internal fun ZeroStringCharArrayCanvas(
    secretBuffer: ZeroizableChars,
    textColor: Color,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    val density = LocalDensity.current
    val textSizePx = with(density) { 16.sp.toPx() }
    val lineHeightPx = textSizePx * 1.35f
    val argb = textColor.toArgb()
    val jetBrainsTypeface = remember(context) { resolveJetBrainsMonoTypeface(context) }

    val paint = remember(textSizePx, argb, jetBrainsTypeface) {
        Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = argb
            textSize = textSizePx
            typeface = jetBrainsTypeface
        }
    }

    BoxWithConstraints(modifier = modifier) {
        val maxWidthPx = with(density) { maxWidth.toPx() }
        val chars = secretBuffer.chars
        val lineRanges = remember(secretBuffer, secretBuffer.isWiped, maxWidthPx) {
            if (secretBuffer.isWiped) {
                emptyList()
            } else {
                computeCharArrayLineRanges(chars, maxWidthPx) { buf, start, count, maxW ->
                    paint.breakText(buf, start, count, maxW, null)
                }
            }
        }
        val heightDp = with(density) {
            (lineRanges.size.coerceAtLeast(1) * lineHeightPx).toDp()
        }

        Canvas(
            modifier = Modifier
                .fillMaxWidth()
                .height(heightDp)
        ) {
            if (!secretBuffer.isWiped) {
                val fm = paint.fontMetrics
                var baselineY = -fm.ascent
                drawIntoCanvas { canvas ->
                    val native = canvas.nativeCanvas
                    for (range in lineRanges) {
                        val count = range.last - range.first + 1
                        if (count > 0 && range.first >= 0 && range.first + count <= chars.size) {
                            native.drawText(chars, range.first, count, 0f, baselineY, paint)
                        }
                        baselineY += lineHeightPx
                    }
                }
            }
        }
    }
}

@Composable
private fun InImePassphrasePromptBar(
    peekState: EphemeralPeekUiState,
    isAccentsActive: Boolean,
    onToggleAccents: () -> Unit,
    onToggleUnicodeHex: () -> Unit,
    onCommitUnicodeHex: () -> Unit,
    onSubmit: () -> Unit,
    onCancel: () -> Unit
) {
    val colorScheme = MaterialTheme.colorScheme
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .testTag("ime_passphrase_prompt"),
        verticalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                modifier = Modifier.weight(1f)
            ) {
                Icon(
                    imageVector = Icons.Filled.Key,
                    contentDescription = null,
                    tint = colorScheme.tertiary,
                    modifier = Modifier.size(16.dp)
                )
                Text(
                    text = if (peekState.isPortableV2) {
                        "In-IME Passphrase (Salt ${peekState.tokenSaltPreview})"
                    } else {
                        "In-IME Passphrase (Local Vault)"
                    },
                    style = MaterialTheme.typography.labelMedium,
                    color = colorScheme.onSurface,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }

            Row(
                horizontalArrangement = Arrangement.spacedBy(4.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                TextButton(
                    onClick = onToggleAccents,
                    contentPadding = PaddingValues(horizontal = 8.dp, vertical = 2.dp),
                    modifier = Modifier.testTag("ime_accents_toggle")
                ) {
                    Text(
                        text = if (isAccentsActive) "ABC" else "ÀÉ",
                        color = if (isAccentsActive) colorScheme.primary else colorScheme.secondary
                    )
                }
                TextButton(
                    onClick = onToggleUnicodeHex,
                    contentPadding = PaddingValues(horizontal = 8.dp, vertical = 2.dp),
                    modifier = Modifier.testTag("ime_unicode_hex_toggle")
                ) {
                    Text(
                        text = "U+",
                        color = if (peekState.isUnicodeHexMode) colorScheme.primary else colorScheme.secondary
                    )
                }
                TextButton(
                    onClick = onCancel,
                    contentPadding = PaddingValues(horizontal = 8.dp, vertical = 2.dp),
                    modifier = Modifier.testTag("ime_passphrase_cancel_button")
                ) {
                    Text("Cancel")
                }
            }
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Box(
                modifier = Modifier
                    .weight(1f)
                    .height(42.dp)
                    .clip(RoundedCornerShape(10.dp))
                    .background(colorScheme.surfaceContainerHigh)
                    .border(1.dp, colorScheme.outlineVariant, RoundedCornerShape(10.dp))
                    .padding(horizontal = 12.dp),
                contentAlignment = Alignment.CenterStart
            ) {
                Text(
                    text = when {
                        peekState.isUnicodeHexMode ->
                            "Unicode Hex: U+${peekState.unicodeHexInput}"
                        peekState.passphraseLength == 0 ->
                            "Type passphrase below (isolated RAM)..."
                        else ->
                            "•".repeat(peekState.passphraseLength)
                    },
                    style = MaterialTheme.typography.bodyMedium,
                    color = if (peekState.passphraseLength == 0 && !peekState.isUnicodeHexMode) {
                        colorScheme.onSurfaceVariant
                    } else {
                        colorScheme.onSurface
                    },
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }

            Button(
                onClick = if (peekState.isUnicodeHexMode) onCommitUnicodeHex else onSubmit,
                enabled = if (peekState.isUnicodeHexMode) {
                    peekState.unicodeHexInput.isNotEmpty()
                } else {
                    peekState.passphraseLength > 0 && !peekState.isBusy
                },
                shape = RoundedCornerShape(10.dp),
                modifier = Modifier
                    .height(42.dp)
                    .testTag("ime_passphrase_submit_button")
            ) {
                Text(if (peekState.isUnicodeHexMode) "Add" else "Peek")
            }
        }
    }
}

@Composable
private fun KeyRow(
    keys: List<String>,
    isUpper: Boolean,
    horizontalInset: Dp = 0.dp,
    onKeyPress: (String) -> Unit
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = horizontalInset),
        horizontalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        keys.forEach { key ->
            val label = if (isUpper) key.uppercase() else key
            CharKeyCap(
                label = label,
                modifier = Modifier.weight(1f),
                onClick = { onKeyPress(label) }
            )
        }
    }
}

@Composable
private fun CharKeyCap(
    label: String,
    modifier: Modifier = Modifier,
    onClick: () -> Unit
) {
    val colorScheme = MaterialTheme.colorScheme
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = modifier
            .height(44.dp)
            .clip(RoundedCornerShape(8.dp))
            .background(colorScheme.surfaceContainerHigh)
            .border(0.5.dp, colorScheme.outlineVariant, RoundedCornerShape(8.dp))
            .clickable(
                interactionSource = interactionSource,
                indication = ripple(bounded = true),
                onClick = onClick
            ),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.titleMedium,
            fontSize = 18.sp,
            fontWeight = FontWeight.Medium,
            color = colorScheme.onSurface
        )
    }
}

@Composable
private fun ActionKeyCap(
    modifier: Modifier = Modifier,
    isHighlighted: Boolean = false,
    containerColor: Color? = null,
    onClick: () -> Unit,
    content: @Composable () -> Unit
) {
    val colorScheme = MaterialTheme.colorScheme
    val interactionSource = remember { MutableInteractionSource() }
    val bg = containerColor ?: if (isHighlighted) {
        colorScheme.primaryContainer
    } else {
        colorScheme.surfaceContainer
    }
    Box(
        modifier = modifier
            .height(44.dp)
            .clip(RoundedCornerShape(8.dp))
            .background(bg)
            .border(0.5.dp, colorScheme.outline, RoundedCornerShape(8.dp))
            .clickable(
                interactionSource = interactionSource,
                indication = ripple(bounded = true),
                onClick = onClick
            ),
        contentAlignment = Alignment.Center
    ) {
        content()
    }
}

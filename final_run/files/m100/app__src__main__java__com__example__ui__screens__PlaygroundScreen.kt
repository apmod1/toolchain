package com.example.ui.screens

import android.content.ClipData
import android.content.ClipDescription
import android.content.ClipboardManager
import android.content.Context
import android.os.Build
import android.os.PersistableBundle
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Keyboard
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.SelectAll
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material.icons.filled.WarningAmber
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.example.crypto.LibsodiumEngine
import com.example.ui.MainUiState

@Composable
fun PlaygroundScreen(
    uiState: MainUiState,
    onFieldValueChange: (TextFieldValue) -> Unit,
    onResetSample: () -> Unit,
    onOpenImeSettings: () -> Unit,
    onSwitchIme: () -> Unit,
    onGoToVault: () -> Unit,
    // Decides which CK2:/CK1: matches are real envelopes. The default accepts nothing, so a caller that
    // forgets to supply the parser can copy nothing instead of copying look-alike plaintext.
    isValidEnvelope: (String) -> Boolean = { false },
    modifier: Modifier = Modifier
) {
    val colorScheme = MaterialTheme.colorScheme
    val context = LocalContext.current
    val focusRequester = remember { FocusRequester() }
    val field = uiState.playgroundField

    // Parsed once per change to the field, not on every recomposition.
    val copyableCiphertext = remember(field.text, isValidEnvelope) {
        encryptedTextForClipboard(field.text, isValidEnvelope)
    }

    val selectedSnippet = remember(field) {
        val start = minOf(field.selection.start, field.selection.end).coerceIn(0, field.text.length)
        val end = maxOf(field.selection.start, field.selection.end).coerceIn(start, field.text.length)
        field.text.substring(start, end)
    }

    Column(
        modifier = modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // IME Status Banner
        Surface(
            color = when {
                !uiState.vaultStatus.isConfigured || !uiState.vaultStatus.isUnlocked -> colorScheme.tertiaryContainer
                uiState.isImeActive -> colorScheme.primaryContainer
                else -> colorScheme.secondaryContainer
            },
            shape = RoundedCornerShape(16.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Icon(
                        imageVector = when {
                            !uiState.vaultStatus.isConfigured -> Icons.Filled.WarningAmber
                            !uiState.vaultStatus.isUnlocked -> Icons.Filled.Lock
                            uiState.isImeActive -> Icons.Filled.CheckCircle
                            else -> Icons.Filled.Keyboard
                        },
                        contentDescription = null,
                        tint = when {
                            !uiState.vaultStatus.isConfigured || !uiState.vaultStatus.isUnlocked -> colorScheme.onTertiaryContainer
                            uiState.isImeActive -> colorScheme.onPrimaryContainer
                            else -> colorScheme.onSecondaryContainer
                        }
                    )
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = when {
                                !uiState.vaultStatus.isConfigured -> "Vault password required"
                                !uiState.vaultStatus.isUnlocked -> "Vault session is locked"
                                uiState.isImeActive -> "CipherKey Keyboard Active"
                                uiState.isImeEnabled -> "Switch to CipherKey Keyboard"
                                else -> "Enable CipherKey Keyboard first"
                            },
                            style = MaterialTheme.typography.titleMedium,
                            color = when {
                                !uiState.vaultStatus.isConfigured || !uiState.vaultStatus.isUnlocked -> colorScheme.onTertiaryContainer
                                uiState.isImeActive -> colorScheme.onPrimaryContainer
                                else -> colorScheme.onSecondaryContainer
                            }
                        )
                        Text(
                            text = when {
                                !uiState.vaultStatus.isConfigured ->
                                    "Set a 12+ character password in Vault so the IME can derive your libsodium key."
                                !uiState.vaultStatus.isUnlocked ->
                                    "Unlock your Vault session before encrypting or decrypting text in the IME."
                                uiState.isImeActive ->
                                    "Tap the text box below, highlight any text, and press Encrypt on the keyboard."
                                uiState.isImeEnabled ->
                                    "Tap Switch Keyboard below and choose CipherKey Crypto Keyboard."
                                else ->
                                    "Turn on CipherKey in Android Keyboard Settings, then switch to it."
                            },
                            style = MaterialTheme.typography.bodySmall,
                            color = when {
                                !uiState.vaultStatus.isConfigured || !uiState.vaultStatus.isUnlocked -> colorScheme.onTertiaryContainer
                                uiState.isImeActive -> colorScheme.onPrimaryContainer
                                else -> colorScheme.onSecondaryContainer
                            }
                        )
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (!uiState.vaultStatus.isConfigured || !uiState.vaultStatus.isUnlocked) {
                        Button(
                            onClick = onGoToVault,
                            modifier = Modifier.height(48.dp),
                            shape = RoundedCornerShape(12.dp)
                        ) {
                            Text(if (!uiState.vaultStatus.isConfigured) "Open Vault Setup" else "Unlock Vault")
                        }
                    } else if (!uiState.isImeEnabled) {
                        Button(
                            onClick = onOpenImeSettings,
                            modifier = Modifier.height(48.dp),
                            shape = RoundedCornerShape(12.dp)
                        ) {
                            Text("Open Keyboard Settings")
                        }
                    } else if (!uiState.isImeActive) {
                        Button(
                            onClick = onSwitchIme,
                            modifier = Modifier.height(48.dp),
                            shape = RoundedCornerShape(12.dp)
                        ) {
                            Icon(
                                imageVector = Icons.Filled.Keyboard,
                                contentDescription = null,
                                modifier = Modifier.size(18.dp)
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Text("Switch Keyboard")
                        }
                    }
                }
            }
        }

        // Interactive Playground Text Box
        Card(
            colors = CardDefaults.cardColors(containerColor = colorScheme.surface),
            shape = RoundedCornerShape(18.dp),
            modifier = Modifier
                .fillMaxWidth()
                .border(1.dp, colorScheme.outlineVariant, RoundedCornerShape(18.dp))
        ) {
            Column(
                modifier = Modifier.padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "IME Encryption Sandbox",
                        style = MaterialTheme.typography.titleMedium
                    )
                    Row {
                        IconButton(
                            onClick = {
                                focusRequester.requestFocus()
                                onFieldValueChange(
                                    field.copy(selection = TextRange(0, field.text.length))
                                )
                            }
                        ) {
                            Icon(
                                imageVector = Icons.Filled.SelectAll,
                                contentDescription = "Select all text in sandbox"
                            )
                        }
                        IconButton(
                            onClick = {
                                // Only ciphertext ever reaches the clipboard, never the plaintext around it.
                                copyableCiphertext?.let { encrypted ->
                                    copySensitiveTextToClipboard(context, encrypted)
                                }
                            },
                            enabled = copyableCiphertext != null,
                            modifier = Modifier.testTag("copy_sandbox_button")
                        ) {
                            Icon(
                                imageVector = Icons.Filled.ContentCopy,
                                contentDescription = "Copy encrypted text (marked sensitive)"
                            )
                        }
                    }
                }

                OutlinedTextField(
                    value = field,
                    onValueChange = onFieldValueChange,
                    label = { Text("Select any text & tap Encrypt on the IME") },
                    minLines = 4,
                    maxLines = 8,
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier
                        .fillMaxWidth()
                        .focusRequester(focusRequester)
                        .testTag("playground_text_field")
                )

                // Live Selection Readout
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .background(colorScheme.surfaceContainerHigh, RoundedCornerShape(10.dp))
                        .padding(horizontal = 12.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = Icons.Filled.Lock,
                        contentDescription = null,
                        tint = if (selectedSnippet.isNotEmpty()) {
                            colorScheme.primary
                        } else {
                            colorScheme.onSurfaceVariant
                        },
                        modifier = Modifier.size(16.dp)
                    )
                    Text(
                        text = when {
                            selectedSnippet.isEmpty() ->
                                "No text highlighted — drag handles or tap Select All"
                            LibsodiumEngine.isEncryptedToken(selectedSnippet) ->
                                "Encrypted selection (${selectedSnippet.length} chars) — tap Decrypt to peek inside IME"
                            else ->
                                "Selected (${selectedSnippet.length} chars) ready for in-place encryption"
                        },
                        style = MaterialTheme.typography.labelSmall,
                        color = colorScheme.onSurface,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f)
                    )
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    TextButton(onClick = onResetSample) {
                        Icon(
                            imageVector = Icons.Filled.Refresh,
                            contentDescription = null,
                            modifier = Modifier.size(16.dp)
                        )
                        Spacer(modifier = Modifier.width(4.dp))
                        Text("Reset Sample")
                    }

                    OutlinedButton(
                        onClick = {
                            focusRequester.requestFocus()
                            onSwitchIme()
                        },
                        modifier = Modifier.height(44.dp),
                        shape = RoundedCornerShape(10.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Filled.Keyboard,
                            contentDescription = null,
                            modifier = Modifier.size(16.dp)
                        )
                        Spacer(modifier = Modifier.width(6.dp))
                        Text("Picker")
                    }
                }
            }
        }

        // Detected Ciphertext Envelopes Inspector
        Card(
            colors = CardDefaults.cardColors(containerColor = colorScheme.surface),
            shape = RoundedCornerShape(18.dp),
            modifier = Modifier
                .fillMaxWidth()
                .border(1.dp, colorScheme.outlineVariant, RoundedCornerShape(18.dp))
        ) {
            Column(
                modifier = Modifier.padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = Icons.Filled.Verified,
                        contentDescription = null,
                        tint = colorScheme.secondary,
                        modifier = Modifier.size(20.dp)
                    )
                    Text(
                        text = "XChaCha20-Poly1305 Inspector",
                        style = MaterialTheme.typography.titleMedium
                    )
                }

                if (uiState.detectedTokens.isEmpty()) {
                    Text(
                        text = "No CK2:/CK1: encrypted envelopes in the field yet. Highlight text above and press Encrypt on the CipherKey keyboard. Decryption opens an isolated Ephemeral IME Peek Panel without ever writing plaintext into this box.",
                        style = MaterialTheme.typography.bodySmall,
                        color = colorScheme.onSurfaceVariant
                    )
                } else {
                    uiState.detectedTokens.forEachIndexed { idx, meta ->
                        Column(
                            modifier = Modifier
                                .fillMaxWidth()
                                .background(
                                    colorScheme.surfaceContainerHigh,
                                    RoundedCornerShape(12.dp)
                                )
                                .padding(12.dp),
                            verticalArrangement = Arrangement.spacedBy(4.dp)
                        ) {
                            Text(
                                text = "Token #${idx + 1} (${meta.prefix}) · ${if (meta.isValidEnvelope) "Valid AEAD Envelope" else "Malformed"}",
                                style = MaterialTheme.typography.labelLarge,
                                fontWeight = FontWeight.SemiBold,
                                color = if (meta.isValidEnvelope) colorScheme.primary else colorScheme.error
                            )
                            if (meta.isPortableV2 && meta.saltHex.isNotEmpty()) {
                                Text(
                                    text = "16B AAD-Bound Salt: ${meta.saltHex}",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = colorScheme.secondary,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                            Text(
                                text = "24B Nonce: ${meta.nonceHex}",
                                style = MaterialTheme.typography.labelSmall,
                                color = colorScheme.onSurfaceVariant,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = if (meta.isPortableV2) {
                                    "Payload (16B salt + 24B nonce + ciphertext + 16B Poly1305 tag): ${meta.totalPayloadBytes} bytes"
                                } else {
                                    "Payload (24B nonce + ciphertext + 16B Poly1305 tag): ${meta.totalPayloadBytes} bytes"
                                },
                                style = MaterialTheme.typography.labelSmall,
                                color = colorScheme.onSurface
                            )
                        }
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(12.dp))
    }
}

/**
 * The only text the Playground may put on the clipboard: the encrypted CK2:/CK1: envelopes found in
 * [fieldText], one per line. Plaintext in the field is never included, and when the field holds no
 * valid envelope the result is null and nothing is copied.
 *
 * A match counts only if [isValidEnvelope], the real envelope parser, accepts it. The prefix and
 * character check alone is not enough: plaintext such as "CK2:hunter2" has the right shape, and
 * copying it would put a secret on the clipboard.
 */
internal fun encryptedTextForClipboard(fieldText: String, isValidEnvelope: (String) -> Boolean): String? {
    val envelopes = LibsodiumEngine.TOKEN_FINDER_REGEX.findAll(fieldText)
        .map { it.value }
        .filter { LibsodiumEngine.isEncryptedToken(it) } // MUTATION M2: format-only filter
        .toList()
    return if (envelopes.isEmpty()) null else envelopes.joinToString("\n")
}

private fun copySensitiveTextToClipboard(context: Context, text: String) {
    val clipboard = context.getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager ?: return
    val clipData = ClipData.newPlainText("CipherKey Sandbox", text)
    val extras = PersistableBundle().apply {
        val sensitiveKey = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ClipDescription.EXTRA_IS_SENSITIVE
        } else {
            "android.content.extra.IS_SENSITIVE"
        }
        putBoolean(sensitiveKey, true)
    }
    clipData.description.extras = extras
    clipboard.setPrimaryClip(clipData)
}

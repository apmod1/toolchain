package com.example.ui.components

import android.os.Build
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.text.method.HideReturnsTransformationMethod
import android.text.method.PasswordTransformationMethod
import android.util.TypedValue
import android.view.Gravity
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.EditText
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView

/**
 * Controller for a native EditText-backed secret input that extracts characters directly
 * into a mutable CharArray without ever allocating an immutable JVM String, and overwrites
 * the Editable buffer with '\u0000' on wipe.
 */
@Stable
class ZeroizableSecretFieldController {
    companion object {
        private const val ZERO_PAD = "\u0000"
        private val EMPTY_CHARS = CharArray(0)
    }

    internal var editText: EditText? = null
    internal var isWiping: Boolean = false
    internal var onWipedCallback: (() -> Unit)? = null
    internal var onOtherCallback: (() -> Unit)? = null /*MUTATION-H4*/
    var length by mutableIntStateOf(0)
        internal set

    fun extractAndWipe(): CharArray {
        val et = editText ?: return CharArray(0)
        val editable = et.text ?: return CharArray(0)
        val len = editable.length
        val out = CharArray(len)
        if (len > 0) {
            editable.getChars(0, len, out, 0)
        }
        wipe()
        return out
    }

    fun wipe() {
        val et = editText
        isWiping = true
        try {
            if (et != null) {
                val editable = et.text
                if (editable != null) {
                    val len = editable.length
                    for (i in 0 until len) {
                        editable.replace(i, i + 1, ZERO_PAD)
                    }
                    editable.clear()
                }
                et.setText(EMPTY_CHARS, 0, 0)
            }
            length = 0
        } finally {
            isWiping = false
        }
        onWipedCallback?.invoke()
    }
}

@Composable
fun rememberZeroizableSecretFieldController(): ZeroizableSecretFieldController =
    remember { ZeroizableSecretFieldController() }

@Composable
fun ZeroizableSecretField(
    controller: ZeroizableSecretFieldController,
    label: String,
    modifier: Modifier = Modifier,
    showSecret: Boolean = false,
    imeAction: Int = EditorInfo.IME_ACTION_DONE,
    inputTag: String = "",
    onEditableChanged: ((CharSequence) -> Unit)? = null,
    trailingIcon: (@Composable () -> Unit)? = null
) {
    val colorScheme = MaterialTheme.colorScheme
    var isFocused by remember { mutableStateOf(false) }

    val textColorArgb = colorScheme.onSurface.toArgb()
    val hintColorArgb = colorScheme.onSurfaceVariant.toArgb()
    val borderColor = if (isFocused) colorScheme.primary else colorScheme.outline

    DisposableEffect(controller) {
        controller.onWipedCallback = {
            onEditableChanged?.invoke("")
        }
        onDispose {
            controller.wipe()
            controller.editText = null
            controller.onWipedCallback = null
        }
    }

    Column(
        modifier = modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelSmall,
            color = if (isFocused) colorScheme.primary else colorScheme.onSurfaceVariant
        )
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 52.dp)
                .clip(RoundedCornerShape(12.dp))
                .background(colorScheme.surface)
                .border(1.dp, borderColor, RoundedCornerShape(12.dp))
                .padding(start = 12.dp, end = if (trailingIcon != null) 4.dp else 12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            AndroidView(
                modifier = Modifier
                    .weight(1f)
                    .padding(vertical = 8.dp)
                    .let { base -> if (inputTag.isNotEmpty()) base.testTag(inputTag) else base },
                factory = { ctx ->
                    EditText(ctx).apply {
                        background = null
                        setPadding(0, 4, 0, 4)
                        gravity = Gravity.CENTER_VERTICAL
                        setTextSize(TypedValue.COMPLEX_UNIT_SP, 15f)
                        setTextColor(textColorArgb)
                        setHintTextColor(hintColorArgb)
                        isSingleLine = true
                        maxLines = 1
                        importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                            importantForContentCapture = View.IMPORTANT_FOR_CONTENT_CAPTURE_NO
                        }
                        imeOptions = imeAction or EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING
                        contentDescription = label
                        inputType = InputType.TYPE_CLASS_TEXT or
                            InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS or
                            if (showSecret) {
                                InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
                            } else {
                                InputType.TYPE_TEXT_VARIATION_PASSWORD
                            }
                        transformationMethod = if (showSecret) {
                            HideReturnsTransformationMethod.getInstance()
                        } else {
                            PasswordTransformationMethod.getInstance()
                        }
                        tag = showSecret

                        setOnFocusChangeListener { _, hasFocus ->
                            isFocused = hasFocus
                        }

                        addTextChangedListener(object : TextWatcher {
                            override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
                            override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {}
                            override fun afterTextChanged(s: Editable?) {
                                if (controller.isWiping) return
                                val seq: CharSequence = s ?: ""
                                controller.length = seq.length
                                onEditableChanged?.invoke(seq)
                            }
                        })

                        controller.editText = this
                    }
                },
                update = { et ->
                    controller.editText = et
                    controller.onWipedCallback = {
                        onEditableChanged?.invoke("")
                    }
                    et.setTextColor(textColorArgb)
                    et.setHintTextColor(hintColorArgb)
                    val prevShow = et.tag as? Boolean
                    if (prevShow != showSecret) {
                        val selStart = et.selectionStart.coerceAtLeast(0)
                        val selEnd = et.selectionEnd.coerceAtLeast(selStart)
                        et.inputType = InputType.TYPE_CLASS_TEXT or
                            InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS or
                            if (showSecret) {
                                InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD
                            } else {
                                InputType.TYPE_TEXT_VARIATION_PASSWORD
                            }
                        et.transformationMethod = if (showSecret) {
                            HideReturnsTransformationMethod.getInstance()
                        } else {
                            PasswordTransformationMethod.getInstance()
                        }
                        et.tag = showSecret
                        val maxLen = et.text?.length ?: 0
                        et.setSelection(selStart.coerceAtMost(maxLen), selEnd.coerceAtMost(maxLen))
                    }
                },
                onRelease = { et ->
                    if (controller.editText === et) {
                        controller.wipe()
                        controller.editText = null
                    }
                }
            )
            if (trailingIcon != null) {
                trailingIcon()
            }
        }
    }
}

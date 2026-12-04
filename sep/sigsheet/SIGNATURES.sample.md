# CipherKey observable signature sheet

GENERATED FILE - do not edit. Regenerate with gen_signatures.py.

- Revision: origin/main (747ed8f83574)
- Generated: 2026-12-04

Scope: public names and signatures, persisted state, documented guarantees. Nothing else is observable.

## com.example.AppDestination

- Kind: enum class
- Constructor: `(labelRes: Int, selectedIcon: ImageVector, unselectedIcon: ImageVector, tag: String)`
- Entries: VAULT, PLAYGROUND, KEYBOARD

### Properties

- `val labelRes: Int`
- `val selectedIcon: ImageVector`
- `val tag: String`
- `val unselectedIcon: ImageVector`

## com.example.MainActivity

- Kind: class
- Supertypes: `ComponentActivity`

### Functions

- `override fun onCreate(savedInstanceState: Bundle?)`

## com.example.crypto.CiphertextMetadata

- Kind: data class
- Constructor: `(prefix: String, nonceHex: String, totalPayloadBytes: Int, isValidEnvelope: Boolean, saltBytes: ByteArray = ..., saltHex: String = ..., isPortableV2: Boolean = ..., envelopeDigestHex: String = ...)`

### Properties

- `val envelopeDigestHex: String`
- `val isPortableV2: Boolean`
- `val isValidEnvelope: Boolean`
- `val nonceHex: String`
- `val prefix: String`
- `val saltBytes: ByteArray`
- `val saltHex: String`
- `val totalPayloadBytes: Int`

### Functions

- `override fun equals(other: Any?): Boolean`
- `override fun hashCode(): Int`

## com.example.crypto.DecryptionResult

- Kind: sealed class

## com.example.crypto.DecryptionResult.Failure

- Kind: data class
- Supertypes: `DecryptionResult`
- Constructor: `(reason: String, isLockedOut: Boolean = ..., lockoutRemainingMillis: Long = ..., isAuthFailure: Boolean = ...)`

### Properties

- `val isAuthFailure: Boolean`
- `val isLockedOut: Boolean`
- `val lockoutRemainingMillis: Long`
- `val reason: String`

## com.example.crypto.DecryptionResult.Success

- Kind: data class
- Supertypes: `DecryptionResult`
- Constructor: `(plaintext: ZeroizableChars, isPortableV2: Boolean = ..., saltBytes: ByteArray = ...)`

### Properties

- `val isPortableV2: Boolean`
- `val plaintext: ZeroizableChars`
- `val saltBytes: ByteArray`

### Functions

- `override fun equals(other: Any?): Boolean`
- `override fun hashCode(): Int`
- `fun wipe()`

## com.example.crypto.DerivedSecrets

- Kind: data class
- Constructor: `(salt: ByteArray, masterKey: ByteArray, encryptionSubkey: ByteArray, vaultWrapSubkey: ByteArray, keyVerifier: ByteArray, fingerprintHex: String)`

### Properties

- `val encryptionSubkey: ByteArray`
- `val fingerprintHex: String`
- `val keyVerifier: ByteArray`
- `val masterKey: ByteArray`
- `val salt: ByteArray`
- `val vaultWrapSubkey: ByteArray`

### Functions

- `fun wipe()`

## com.example.crypto.EncryptionResult

- Kind: sealed class

## com.example.crypto.EncryptionResult.Failure

- Kind: data class
- Supertypes: `EncryptionResult`
- Constructor: `(reason: String)`

### Properties

- `val reason: String`

## com.example.crypto.EncryptionResult.Success

- Kind: data class
- Supertypes: `EncryptionResult`
- Constructor: `(ciphertext: String, noncePreviewHex: String, inputCharCount: Int)`

### Properties

- `val ciphertext: String`
- `val inputCharCount: Int`
- `val noncePreviewHex: String`

## com.example.crypto.HardwareBackingLevel

- Kind: enum class
- Constructor: `(label: String, detail: String)`
- Entries: STRONGBOX, TRUSTED_ENVIRONMENT, SOFTWARE, UNKNOWN, UNVERIFIABLE

### Properties

- `val detail: String`
- `val isVerifiedHardware: Boolean`
- `val label: String`

## com.example.crypto.KeyProtectionUnavailableException

- Kind: class
- Supertypes: `IllegalStateException`
- Constructor: `(level: HardwareBackingLevel, message: String)`

### Properties

- `val level: HardwareBackingLevel`

## com.example.crypto.VaultStatus

- Kind: data class
- Constructor: `(isConfigured: Boolean = ..., isUnlocked: Boolean = ..., sessionExpiresAtMillis: Long = ..., hardwareBacking: HardwareBackingLevel = ..., isUnlockedDeviceRequired: Boolean = ..., keyProtectionWarning: String? = ..., keyFingerprintHex: String = ..., saltPreviewHex: String = ..., kdfAlgorithm: String = ..., cipherAlgorithm: String = ..., updatedAtMillis: Long = ..., failedAuthAttempts: Int = ..., lockoutUntilMillis: Long = ..., lockoutRemainingMillis: Long = ..., foreignFailedAuthAttempts: Int = ..., foreignLockoutRemainingMillis: Long = ..., hasCompletedImeEncrypt: Boolean = ..., hasCompletedImeDecryptPeek: Boolean = ...)`

### Properties

- `val cipherAlgorithm: String`
- `val failedAuthAttempts: Int`
- `val foreignFailedAuthAttempts: Int`
- `val foreignLockoutRemainingMillis: Long`
- `val hardwareBacking: HardwareBackingLevel`
- `val hasCompletedImeDecryptPeek: Boolean`
- `val hasCompletedImeEncrypt: Boolean`
- `val isConfigured: Boolean`
- `val isHardwareKeyStorageVerified: Boolean`
- `val isUnlocked: Boolean`
- `val isUnlockedDeviceRequired: Boolean`
- `val kdfAlgorithm: String`
- `val keyFingerprintHex: String`
- `val keyProtectionWarning: String?`
- `val lockoutRemainingMillis: Long`
- `val lockoutUntilMillis: Long`
- `val saltPreviewHex: String`
- `val sessionExpiresAtMillis: Long`
- `val updatedAtMillis: Long`

## com.example.crypto.ZeroizableChars

- Kind: class
- Constructor: `(chars: CharArray)`

### Properties

- `val chars: CharArray`
- `val isWiped: Boolean`

### Functions

- `override fun equals(other: Any?): Boolean`
- `override fun hashCode(): Int`
- `override fun toString(): String`
- `fun wipe()`

## com.example.crypto.ZeroizableUtf8Codec

- Kind: object

### Functions

- `fun calculateUtf8ByteLengthOrThrow(chars: CharArray, maxUtf8Bytes: Int = ...): Int`
- `fun decodeUtf8BytesToZeroizableChars(utf8Bytes: ByteArray): ZeroizableChars`
- `fun encodeCharsToUtf8Bytes(chars: CharArray, maxUtf8Bytes: Int = ...): ByteArray`

## com.example.crypto.LibsodiumEngine

- Kind: class
- Supertypes: `SodiumCryptoProvider`
- Constructor: `(sodiumFactory: () -> Sodium = ...)`

### Functions

- `override fun decrypt(ciphertextToken: String, encryptionSubkey: ByteArray): DecryptionResult`
- `override fun deriveFromPassword(passwordBytes: ByteArray, existingSalt: ByteArray?): DerivedSecrets`
- `override fun encrypt(plaintextChars: CharArray, encryptionSubkey: ByteArray, salt: ByteArray?): EncryptionResult`
- `override fun inspectEnvelope(token: String): CiphertextMetadata?`
- `override fun sealSubkey(subkeyToWrap: ByteArray, vaultWrapSubkey: ByteArray): ByteArray`
- `override fun unsealSubkey(wrappedPayload: ByteArray, vaultWrapSubkey: ByteArray): ByteArray?`

### Companion object (accessed as `LibsodiumEngine.<name>`)

- `val TOKEN_FINDER_REGEX: (inferred)`
- `fun calculateProjectedTokenChars(plaintextUtf8Bytes: Long, isPortableV2: Boolean = ...): Long`
- `fun canEncryptWithinTokenLimit(text: CharSequence): Boolean`
- `fun computeCharsDigest(chars: CharArray): ByteArray`
- `fun countEncryptedTokens(text: CharSequence): Int`
- `fun isEncryptedToken(text: CharSequence): Boolean`
- `fun ByteArray.toHexString(): String`
- `const val AEAD_KEY_BYTES: (inferred)` = (not a literal)
- `const val ARGON2_SALT_BYTES: (inferred)` = (not a literal)
- `const val CK1_ENVELOPE_OVERHEAD_BYTES: (inferred)` = (not a literal)
- `const val CK2_ENVELOPE_OVERHEAD_BYTES: (inferred)` = (not a literal)
- `const val ENVELOPE_PREFIX: (inferred)` = `"CK2:"`
- `const val ENVELOPE_PREFIX_V1: String` = `"CK1:"`
- `const val ENVELOPE_PREFIX_V2: String` = `"CK2:"`
- `const val KDF_KEY_BYTES: (inferred)` = (not a literal)
- `const val MAX_BASE64_PAYLOAD_CHARS: (inferred)` = (not a literal)
- `const val MAX_PACKED_PAYLOAD_BYTES: (inferred)` = (not a literal)
- `const val MAX_PLAINTEXT_UTF8_BYTES: (inferred)` = (not a literal)
- `const val MAX_TOKEN_CHARS: Int` = `65536`
- `const val VERIFIER_BYTES: Int` = `32`

## com.example.crypto.SodiumCryptoProvider

- Kind: interface

### Functions

- `fun decrypt(ciphertextToken: String, encryptionSubkey: ByteArray): DecryptionResult`
- `fun deriveFromPassword(passwordBytes: ByteArray, existingSalt: ByteArray? = ...): DerivedSecrets`
- `fun encrypt(plaintextChars: CharArray, encryptionSubkey: ByteArray, salt: ByteArray? = ...): EncryptionResult`
- `fun inspectEnvelope(token: String): CiphertextMetadata?`
- `fun sealSubkey(subkeyToWrap: ByteArray, vaultWrapSubkey: ByteArray): ByteArray`
- `fun unsealSubkey(wrappedPayload: ByteArray, vaultWrapSubkey: ByteArray): ByteArray?`

## com.example.crypto.SecureVaultRepository

- Kind: class
- Constructor: `(context: Context, cryptoProvider: SodiumCryptoProvider = ..., vaultSealer: HardwareVaultSealer = ..., sessionTimeoutMillis: Long = ..., clockMillis: () -> Long = ..., wallClockMillis: () -> Long = ..., dataStore: DataStore<Preferences> = ..., anchorSharedPreferences: SharedPreferences = ..., workDispatcher: CoroutineDispatcher = ..., ioDispatcher: CoroutineDispatcher = ..., bootIdProvider: () -> String = ...)`

### Properties

- `val vaultLockEventFlow: StateFlow<Long>`
- `val vaultStatusFlow: Flow<VaultStatus>`

### Functions

- `suspend fun clearVault(): (inferred)`
- `suspend fun clearVaultResult(): Result<Unit>`
- `suspend fun configurePassword(passwordChars: CharArray): Result<VaultStatus>`
- `fun currentClearEpochSequence(): Long`
- `fun currentLockEventSequence(): Long`
- `suspend fun decryptText(ciphertextToken: String): DecryptionResult`
- `suspend fun decryptWithPassphrase(ciphertextToken: String, passphraseChars: CharArray): DecryptionResult`
- `suspend fun encryptText(plaintextChars: CharArray): EncryptionResult`
- `suspend fun getForeignLockoutRemainingMillis(): Long`
- `suspend fun getHardwareBackingLevel(): HardwareBackingLevel`
- `suspend fun getLockoutRemainingMillis(): Long`
- `fun inspectEnvelope(token: String): CiphertextMetadata?`
- `suspend fun inspectEnvelopeAsync(token: String): CiphertextMetadata?`
- `fun isLocalVaultSalt(tokenSalt: ByteArray): Boolean`
- `fun lockVault()`
- `suspend fun unlockVault(passwordChars: CharArray): Result<Boolean>`
- `suspend fun verifyPasswordDiagnostic(candidateChars: CharArray): Result<Boolean>`
- `suspend fun verifyStoredPassword(candidateChars: CharArray): Result<Boolean>`

### Companion object (accessed as `SecureVaultRepository.<name>`)

- `fun getInstance(context: Context): SecureVaultRepository`
- `const val ANCHOR_FOREIGN_INSTALL_ID_KEY: String` = `"foreign_install_id_hex"`
- `const val ANCHOR_KEY_PREFIX: String` = `"anchor_"`
- `const val ANCHOR_PREFS_NAME: String` = `"cipherkey_ratelimit_anchor"`
- `const val DEFAULT_SESSION_TIMEOUT_MILLIS: Long` = `300000`
- `const val FOREIGN_BUCKET_ID: String` = `"foreign_ck2_bucket"`
- `const val JOURNAL_KEY_PREFIX: String` = `"journal_"`
- `const val MIN_PASSWORD_LENGTH: Int` = `12`

## com.example.crypto.HardwareVaultSealer

- Kind: interface

### Functions

- `fun deleteForeignInstallMarker(installId: String)`
- `fun deleteKeysExcept(preserveRateLimitBuckets: Set<String>, preserveForeignInstallIds: Set<String>)`
- `fun deleteRateLimitBucketKeys(bucketId: String)`
- `fun discardUnadoptedWrappingKey()`
- `fun ensureForeignInstallMarker(installId: String)`
- `fun getHardwareBackingLevel(): HardwareBackingLevel`
- `fun getKeyProtectionWarning(): String?`
- `fun getMaxRateLimitKeyGen(bucketId: String): Long?`
- `fun getRateLimitKeyBackingLevel(bucketId: String, keyGen: Long): HardwareBackingLevel`
- `fun getRateLimitKeyGenerations(bucketId: String): Set<Long>`
- `fun getRegisteredForeignInstallIds(): Set<String>`
- `fun isUnlockedDeviceRequired(): Boolean`
- `fun listRateLimitBuckets(): Set<String>`
- `fun prepareRateLimitKey(bucketId: String, keyGen: Long)`
- `fun prepareWrappingKey(): HardwareBackingLevel`
- `fun retireOlderRateLimitKeys(bucketId: String, keepMinKeyGen: Long)`
- `fun seal(plaintext: ByteArray): SealedBlob`
- `fun seal(plaintext: ByteArray, associatedData: ByteArray): SealedBlob`
- `fun sealRateLimit(bucketId: String, keyGen: Long, plaintext: ByteArray, associatedData: ByteArray): SealedBlob`
- `fun unseal(blob: SealedBlob): ByteArray`
- `fun unseal(blob: SealedBlob, associatedData: ByteArray): ByteArray`
- `fun unsealRateLimit(bucketId: String, keyGen: Long, blob: SealedBlob, associatedData: ByteArray): ByteArray`

### Companion object (accessed as `HardwareVaultSealer.<name>`)

- `val DEFAULT_AAD: ByteArray`

## com.example.crypto.SealedBlob

- Kind: class
- Constructor: `(iv: ByteArray, ciphertext: ByteArray)`

### Properties

- `val ciphertext: ByteArray`
- `val iv: ByteArray`

### Functions

- `override fun equals(other: Any?): Boolean`
- `override fun hashCode(): Int`
- `override fun toString(): String`

## com.example.crypto.StrongBoxKeyStoreManager

- Kind: class
- Supertypes: `HardwareVaultSealer`
- Constructor: `(context: Context)`

### Functions

- `override fun deleteForeignInstallMarker(installId: String)`
- `override fun deleteKeysExcept(preserveRateLimitBuckets: Set<String>, preserveForeignInstallIds: Set<String>)`
- `override fun deleteRateLimitBucketKeys(bucketId: String)`
- `override fun discardUnadoptedWrappingKey()`
- `override fun ensureForeignInstallMarker(installId: String)`
- `override fun getHardwareBackingLevel(): HardwareBackingLevel`
- `override fun getKeyProtectionWarning(): String?`
- `override fun getMaxRateLimitKeyGen(bucketId: String): Long?`
- `override fun getRateLimitKeyBackingLevel(bucketId: String, keyGen: Long): HardwareBackingLevel`
- `override fun getRateLimitKeyGenerations(bucketId: String): Set<Long>`
- `override fun getRegisteredForeignInstallIds(): Set<String>`
- `override fun isUnlockedDeviceRequired(): Boolean`
- `override fun listRateLimitBuckets(): Set<String>`
- `override fun prepareRateLimitKey(bucketId: String, keyGen: Long)`
- `override fun prepareWrappingKey(): HardwareBackingLevel`
- `override fun retireOlderRateLimitKeys(bucketId: String, keepMinKeyGen: Long)`
- `override fun seal(plaintext: ByteArray, associatedData: ByteArray): SealedBlob`
- `override fun sealRateLimit(bucketId: String, keyGen: Long, plaintext: ByteArray, associatedData: ByteArray): SealedBlob`
- `override fun unseal(blob: SealedBlob, associatedData: ByteArray): ByteArray`
- `override fun unsealRateLimit(bucketId: String, keyGen: Long, blob: SealedBlob, associatedData: ByteArray): ByteArray`

### Companion object (accessed as `StrongBoxKeyStoreManager.<name>`)

- `const val FOREIGN_INSTALL_MARKER_PREFIX: String` = `"cipherkey_foreign_install_marker_v1_"`
- `const val KEYSTORE_PROVIDER: String` = `"AndroidKeyStore"`
- `const val KEY_ALIAS: String` = `"cipherkey_strongbox_wrap_v2"`
- `const val RATE_LIMIT_KEY_ALIAS: String` = `"cipherkey_ratelimit_wrap_v1"`

## com.example.ime.CipherKeyImeService

- Kind: open class
- Supertypes: `InputMethodService`, `LifecycleOwner`, `SavedStateRegistryOwner`, `ViewModelStoreOwner`

### Properties

- `override val lifecycle: Lifecycle`
- `override val savedStateRegistry: SavedStateRegistry`
- `override val viewModelStore: ViewModelStore`

### Functions

- `override fun onCreate()`
- `override fun onCreateInputView(): View`
- `override fun onDestroy()`
- `override fun onEvaluateFullscreenMode(): Boolean`
- `override fun onFinishInput()`
- `override fun onFinishInputView(finishingInput: Boolean)`
- `override fun onStartInputView(editorInfo: EditorInfo?, restarting: Boolean)`
- `override fun onUpdateSelection(oldSelStart: Int, oldSelEnd: Int, newSelStart: Int, newSelEnd: Int, candidatesStart: Int, candidatesEnd: Int)`
- `override fun onWindowHidden()`
- `override fun onWindowShown()`

## com.example.ime.EphemeralPeekController

- Kind: class
- Supertypes: `SensitiveStateGateParticipant`
- Constructor: `(scope: CoroutineScope, vaultRepository: SecureVaultRepository, peekTimeoutMillis: Long = ..., clockMillis: (() -> Long)? = ...)`

### Properties

- `val state: StateFlow<EphemeralPeekUiState>`

### Functions

- `fun cancelPassphrasePrompt()`
- `fun commitUnicodeHexCodePoint(onError: (String) -> Unit, onBufferLimitExceeded: ((String) -> Unit)? = ...)`
- `fun decryptSelection(selectedText: String, isPasswordField: Boolean, vaultStatus: VaultStatus, onRequireVaultSetup: () -> Unit, onError: (String) -> Unit)`
- `fun expireIfPastDeadline(): Boolean`
- `fun hasActiveWork(): Boolean`
- `fun isInternalPassphraseBufferZeroed(): Boolean`
- `fun onBackspace(fallbackBackspaceHost: () -> Unit)`
- `fun onBackspace(origin: KeyOrigin, fallbackBackspaceHost: () -> Unit)`
- `fun onDestroy()`
- `fun onEnter(fallbackEnterHost: () -> Unit, onError: (String) -> Unit)`
- `fun onEnter(origin: KeyOrigin, fallbackEnterHost: () -> Unit, onError: (String) -> Unit)`
- `fun onFinishInput(): (inferred)`
- `fun onFinishInputView(): (inferred)`
- `fun onHoldToRevealEnd()`
- `fun onHoldToRevealStart()`
- `fun onInputViewResumed(restarting: Boolean = ...)`
- `fun onKeyCommit(text: String, fallbackCommitToHost: (String) -> Unit)`
- `fun onKeyCommit(text: String, onBufferLimitExceeded: ((String) -> Unit)? = ..., fallbackCommitToHost: (String) -> Unit)`
- `fun onKeyCommit(text: String, origin: KeyOrigin, onBufferLimitExceeded: ((String) -> Unit)? = ..., fallbackCommitToHost: (String) -> Unit)`
- `fun onPeekPanelDisplayed(onError: ((String) -> Unit)? = ...)`
- `fun onSelectionChanged(): (inferred)`
- `override fun onSynchronousSecurityGateInvalidationLocked(): List<Job>`
- `fun onVaultLocked(): (inferred)`
- `fun onWindowHidden(): (inferred)`
- `fun onWindowShown()`
- `fun scrubAndClose()`
- `fun submitPassphrase(onError: (String) -> Unit)`
- `fun toggleUnicodeHexMode()`

### Companion object (accessed as `EphemeralPeekController.<name>`)

- `const val MAX_PASSPHRASE_CAPACITY: Int` = `4096`
- `const val PEEK_TIMEOUT_MILLIS: Long` = `15000`
- `const val TICK_MILLIS: Long` = `100`

## com.example.ime.EphemeralPeekUiState

- Kind: data class
- Constructor: `(isVisible: Boolean = ..., isRevealed: Boolean = ..., secretBuffer: ZeroizableChars? = ..., isPortableV2: Boolean = ..., tokenSaltPreview: String = ..., remainingMillis: Long = ..., totalTimeoutMillis: Long = ..., isPassphrasePromptActive: Boolean = ..., passphraseLength: Int = ..., isUnicodeHexMode: Boolean = ..., unicodeHexLength: Int = ..., unicodeHexInput: String = ..., pendingToken: String? = ..., isBusy: Boolean = ..., errorBanner: String? = ..., promptCloseSequence: Long = ...)`

### Properties

- `val errorBanner: String?`
- `val isBusy: Boolean`
- `val isPassphrasePromptActive: Boolean`
- `val isPortableV2: Boolean`
- `val isRevealed: Boolean`
- `val isUnicodeHexMode: Boolean`
- `val isVisible: Boolean`
- `val passphraseLength: Int`
- `val pendingToken: String?`
- `val promptCloseSequence: Long`
- `val remainingMillis: Long`
- `val secretBuffer: ZeroizableChars?`
- `val tokenSaltPreview: String`
- `val totalTimeoutMillis: Long`
- `val unicodeHexInput: String`
- `val unicodeHexLength: Int`

## com.example.ime.KeyOrigin

- Kind: sealed interface

## com.example.ime.KeyOrigin.Host

- Kind: object
- Supertypes: `KeyOrigin`

## com.example.ime.KeyOrigin.Passphrase

- Kind: data class
- Supertypes: `KeyOrigin`
- Constructor: `(promptCloseSequence: Long)`

### Properties

- `val promptCloseSequence: Long`

## com.example.ime.ImeUiState

- Kind: data class
- Constructor: `(vaultStatus: VaultStatus = ..., selectedText: String = ..., selectionLength: Int = ..., isPasswordField: Boolean = ..., selectionMetadata: CiphertextMetadata? = ..., isLocalVaultSaltMatch: Boolean = ..., selectionTokenCount: Int = ..., isBusy: Boolean = ..., bannerMessage: String? = ..., isErrorBanner: Boolean = ..., peekState: EphemeralPeekUiState = ...)`

### Properties

- `val bannerMessage: String?`
- `val isBusy: Boolean`
- `val isErrorBanner: Boolean`
- `val isLocalVaultSaltMatch: Boolean`
- `val isPasswordField: Boolean`
- `val peekState: EphemeralPeekUiState`
- `val selectedText: String`
- `val selectionLength: Int`
- `val selectionMetadata: CiphertextMetadata?`
- `val selectionTokenCount: Int`
- `val vaultStatus: VaultStatus`

## com.example.ui.MainUiState

- Kind: data class
- Constructor: `(vaultStatus: VaultStatus = ..., isImeEnabled: Boolean = ..., isImeActive: Boolean = ..., isDerivingKey: Boolean = ..., isUnlocking: Boolean = ..., vaultFeedback: String? = ..., isVaultError: Boolean = ..., verifyMessage: String? = ..., verifyMatched: Boolean? = ..., playgroundField: TextFieldValue = ..., detectedTokens: List<CiphertextMetadata> = ...)`

### Properties

- `val detectedTokens: List<CiphertextMetadata>`
- `val isDerivingKey: Boolean`
- `val isImeActive: Boolean`
- `val isImeEnabled: Boolean`
- `val isUnlocking: Boolean`
- `val isVaultError: Boolean`
- `val playgroundField: TextFieldValue`
- `val vaultFeedback: String?`
- `val vaultStatus: VaultStatus`
- `val verifyMatched: Boolean?`
- `val verifyMessage: String?`

## com.example.ui.MainViewModel

- Kind: class
- Supertypes: `AndroidViewModel`
- Constructor: `(application: Application, vaultRepository: SecureVaultRepository)`
- Constructor: `(application: Application)`

### Properties

- `val uiState: StateFlow<MainUiState>`

### Functions

- `fun isValidEnvelope(token: String): Boolean`
- `fun lockVault()`
- `fun refreshImeStatus()`
- `fun saveMasterPassword(passChars: CharArray, confirmChars: CharArray)`
- `fun selectSamplePhrase()`
- `fun unlockVault(passChars: CharArray)`
- `fun updatePlaygroundField(newValue: TextFieldValue)`
- `fun verifyStoredPassword(candidateChars: CharArray)`
- `fun wipeVault()`

## com.example.ui.components.ZeroizableSecretFieldController

- Kind: class

### Properties

- `val length: (inferred)`

### Functions

- `fun extractAndWipe(): CharArray`
- `fun wipe()`

## com.example (package-level declarations)

### Functions

- `fun CipherKeyApp(viewModel: MainViewModel = ...)`

## com.example.ime (package-level declarations)

### Functions

- `fun CipherKeyImePanel(state: ImeUiState, onEncryptClick: () -> Unit, onDecryptClick: () -> Unit, onSelectAllClick: () -> Unit, onLockVaultClick: () -> Unit, onOpenVaultClick: () -> Unit, onCommitChar: (String, KeyOrigin) -> Unit, onBackspace: (KeyOrigin) -> Unit, onEnter: (KeyOrigin) -> Unit, onSwitchKeyboard: () -> Unit, onHoldToRevealStart: () -> Unit = ..., onHoldToRevealEnd: () -> Unit = ..., onScrubPeek: () -> Unit = ..., onSubmitPassphrase: () -> Unit = ..., onCancelPassphrase: () -> Unit = ..., onToggleUnicodeHex: () -> Unit = ..., onCommitUnicodeHex: () -> Unit = ..., onPeekDisplayed: () -> Unit = ...)`
- `fun keyOriginOf(state: EphemeralPeekUiState): KeyOrigin`

## com.example.ui.components (package-level declarations)

### Functions

- `fun ZeroizableSecretField(controller: ZeroizableSecretFieldController, label: String, modifier: Modifier = ..., showSecret: Boolean = ..., imeAction: Int = ..., inputTag: String = ..., onEditableChanged: ((CharSequence) -> Unit)? = ..., trailingIcon: (@Composable () -> Unit)? = ...)`
- `fun rememberZeroizableSecretFieldController(): ZeroizableSecretFieldController`

## com.example.ui.screens (package-level declarations)

### Functions

- `fun KeyboardSetupScreen(uiState: MainUiState, onOpenImeSettings: () -> Unit, onSwitchIme: () -> Unit, onGoToVault: () -> Unit, onGoToPlayground: () -> Unit, modifier: Modifier = ...)`
- `fun PlaygroundScreen(uiState: MainUiState, onFieldValueChange: (TextFieldValue) -> Unit, onResetSample: () -> Unit, onOpenImeSettings: () -> Unit, onSwitchIme: () -> Unit, onGoToVault: () -> Unit, isValidEnvelope: (String) -> Boolean = ..., modifier: Modifier = ...)`
- `fun VaultScreen(uiState: MainUiState, onSavePassword: (CharArray, CharArray) -> Unit, onUnlockVault: (CharArray) -> Unit, onLockVault: () -> Unit, onVerifyPassword: (CharArray) -> Unit, onWipeVault: () -> Unit, onOpenImeSettings: () -> Unit, onSwitchIme: () -> Unit, onGoToPlayground: () -> Unit, modifier: Modifier = ...)`

## com.example.ui.theme (package-level declarations)

### Properties

- `val AmberContainer: (inferred)`
- `val AmberContainerLight: (inferred)`
- `val AmberOnContainer: (inferred)`
- `val AmberOnContainerLight: (inferred)`
- `val AmberOnTertiary: (inferred)`
- `val AmberTertiary: (inferred)`
- `val AmberTertiaryLight: (inferred)`
- `val CipherKeyShapes: (inferred)`
- `val CipherKeyTypography: (inferred)`
- `val CyanContainer: (inferred)`
- `val CyanContainerLight: (inferred)`
- `val CyanOnContainer: (inferred)`
- `val CyanOnContainerLight: (inferred)`
- `val CyanOnSecondary: (inferred)`
- `val CyanSecondary: (inferred)`
- `val CyanSecondaryLight: (inferred)`
- `val EmeraldBright: (inferred)`
- `val EmeraldContainer: (inferred)`
- `val EmeraldContainerLight: (inferred)`
- `val EmeraldOnContainer: (inferred)`
- `val EmeraldOnContainerLight: (inferred)`
- `val EmeraldOnPrimary: (inferred)`
- `val EmeraldPrimary: (inferred)`
- `val EmeraldPrimaryLight: (inferred)`
- `val ErrorContainerDark: (inferred)`
- `val ErrorRed: (inferred)`
- `val JetBrainsMonoFontFamily: (inferred)`
- `val LabBg: (inferred)`
- `val LabBorder: (inferred)`
- `val LabSurface: (inferred)`
- `val LabSurfaceVariant: (inferred)`
- `val ObsidianBg: (inferred)`
- `val OnErrorContainerDark: (inferred)`
- `val PlusJakartaSansFontFamily: (inferred)`
- `val SlateBorder: (inferred)`
- `val SlateSurface: (inferred)`
- `val SlateSurfaceElevated: (inferred)`
- `val SlateSurfaceHighest: (inferred)`
- `val SpaceGroteskFontFamily: (inferred)`
- `val TextPrimaryDark: (inferred)`
- `val TextPrimaryLight: (inferred)`
- `val TextSecondaryDark: (inferred)`
- `val TextSecondaryLight: (inferred)`

### Functions

- `fun CipherKeyTheme(darkTheme: Boolean = ..., content: @Composable () -> Unit)`

## Persisted state

Preference key strings, preference file names and KeyStore aliases that the code reads or writes. Strings are exact. The last column gives the class or package that declares each row.

| Kind | Value | Declared in |
|---|---|---|
| DataStore file name | `cipherkey_vault` | com.example.crypto |
| DataStore key (Boolean) | `completed_ime_decrypt_peek_v1` | com.example.crypto.SecureVaultRepository |
| DataStore key (Boolean) | `completed_ime_encrypt_v1` | com.example.crypto.SecureVaultRepository |
| DataStore key (Int) | `failed_auth_attempts` | com.example.crypto.SecureVaultRepository |
| DataStore key (Int) | `vault_blob_schema` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `lockout_until_millis` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `sealed_foreign_rate_limit_key_gen` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `sealed_rate_limit_key_gen` | com.example.crypto.SecureVaultRepository |
| DataStore key (Long) | `vault_updated_at` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `argon2_salt_hex` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `foreign_install_id_hex` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `key_fingerprint_hex` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_blob_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_foreign_rate_limit_blob_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_foreign_rate_limit_iv_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_iv_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_rate_limit_blob_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `sealed_rate_limit_iv_b64` | com.example.crypto.SecureVaultRepository |
| DataStore key (String) | `vault_id_hex` | com.example.crypto.SecureVaultRepository |
| Id used inside keys and aliases | `foreign_ck2_bucket` | com.example.crypto.SecureVaultRepository |
| Id used inside keys and aliases | `tampered_vault` | com.example.crypto.SecureVaultRepository |
| KeyStore alias | `cipherkey_ratelimit_wrap_v1` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias | `cipherkey_strongbox_wrap_v1` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias | `cipherkey_strongbox_wrap_v2` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias prefix | `cipherkey_foreign_install_marker_v1_` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias prefix | `cipherkey_ratelimit_wrap_v1_` | com.example.crypto.StrongBoxKeyStoreManager |
| KeyStore alias prefix | `foreign_ck2_bucket_unconfigured_` | com.example.crypto.SecureVaultRepository |
| SharedPreferences file name | `cipherkey_keystore_meta` | com.example.crypto.StrongBoxKeyStoreManager |
| SharedPreferences file name | `cipherkey_ratelimit_anchor` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `anchor_` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `foreign_install_id_hex` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `journal_` | com.example.crypto.SecureVaultRepository |
| SharedPreferences key | `key_protection_warning_v2` | com.example.crypto.StrongBoxKeyStoreManager |
| SharedPreferences key | `unlocked_device_required_v2` | com.example.crypto.StrongBoxKeyStoreManager |
| SharedPreferences key | `wrapping_key_provisional_v2` | com.example.crypto.StrongBoxKeyStoreManager |

## Documented guarantees

First KDoc paragraph of each public class and public function that has one.

- `com.example.crypto.KeyProtectionUnavailableException`: A NEW vault was refused because the device cannot give its keys a verified hardware protection level ([level] is SOFTWARE or UNVERIFIABLE). Nothing was created and no failed authentication was recorded.
- `com.example.crypto.ZeroizableChars`: Mutable, zeroizable plaintext character buffer that never exposes plaintext via toString() and uses referential identity for equals/hashCode so secret contents are never hashed or leaked.
- `com.example.crypto.ZeroizableUtf8Codec`: Direct ByteArray <-> CharArray UTF-8 codec that avoids allocating immutable JVM Strings for passphrases and decrypted plaintext secrets.
- `com.example.crypto.LibsodiumEngine: fun calculateProjectedTokenChars(plaintextUtf8Bytes: Long, isPortableV2: Boolean = ...): Long`: Overflow-safe calculation of the unpadded Base64 token length (including prefix) produced by encrypting [plaintextUtf8Bytes] UTF-8 bytes.
- `com.example.crypto.LibsodiumEngine: fun canEncryptWithinTokenLimit(text: CharSequence): Boolean`: Overflow-safe preflight check verifying that [text] is non-empty and its UTF-8 representation can be encrypted into a valid CK2 token of at most [MAX_TOKEN_CHARS] chars.
- `com.example.crypto.LibsodiumEngine: fun computeCharsDigest(chars: CharArray): ByteArray`: Computes a 32-byte cryptographic digest over [chars] without allocating a JVM String and zeroes the temporary UTF-8 byte buffer immediately in finally.
- `com.example.crypto.SecureVaultRepository: suspend fun decryptWithPassphrase(ciphertextToken: String, passphraseChars: CharArray): DecryptionResult`: Cross-device & locked-vault decryption from a mutable CharArray passphrase.
- `com.example.crypto.HardwareVaultSealer: fun deleteKeysExcept(preserveRateLimitBuckets: Set<String>, preserveForeignInstallIds: Set<String>)`: Deletes every sealer key (the vault wrapping keys, the shared legacy rate-limit key, every rate-limit bucket key and every foreign install marker) EXCEPT the rate-limit buckets named in [preserveRateLimitBuckets] and the install markers named in [preserveForeignInstallIds] (follow-up Finding 3). Passing two empty sets deletes everything; there is no separate delete-all method. An authorized wipe uses it to keep the foreign-token throttle it has just carried into a fresh bucket. It tries every alias, clears the protection metadata only when the wrapping key is gone (a surviving key keeps the metadata that describes it), and throws after the loop if any deletion failed. No default body: every implementation must say what it does.
- `com.example.crypto.HardwareVaultSealer: fun discardUnadoptedWrappingKey()`: Removes the vault wrapping key if, and only if, it has never been used to seal anything (it is still "unadopted": generated by this sealer and not yet used by [seal]). Used when a NEW vault is refused because the key reads as software-backed or unverifiable, so that the next attempt generates a fresh key instead of reusing that one. A key without the unadopted marker, which this sealer cannot prove is unused, is never touched. The marker is the only evidence. If the commit that adopts the key fails, a process-wide pending flag makes the next [seal] commit it again, so a key is not sealed under while its stored marker still says unadopted. The sealer cannot tell whether a vault depends on the key (the sealed envelope is kept by the repository), so a caller must call this only when no vault exists (the repository does so only for a vault that is not yet configured). Does nothing when there is no key. Throws if an unadopted key could not be removed; the key and its marker then stay, so a later call tries again. No default body: every implementation must say what it does.
- `com.example.crypto.HardwareVaultSealer: fun getHardwareBackingLevel(): HardwareBackingLevel`: The protection level of the existing vault wrapping key. Inspection only: it never creates, replaces or deletes a key and never writes the metadata preferences. UNKNOWN means that no wrapping key exists; UNVERIFIABLE means that a key exists but it or its KeyInfo cannot be read. Use [prepareWrappingKey] to create the key.
- `com.example.crypto.HardwareVaultSealer: fun getRateLimitKeyBackingLevel(bucketId: String, keyGen: Long): HardwareBackingLevel`: The protection level of an EXISTING rate-limit key. UNVERIFIABLE if the key does not exist or cannot be inspected. This differs on purpose from [getHardwareBackingLevel], which reports UNKNOWN for a missing wrapping key: a missing rate-limit key is treated as a key that cannot be verified. Used when a new vault is created, to apply the key-protection policy to the keys that vault will use.
- `com.example.crypto.HardwareVaultSealer: fun isUnlockedDeviceRequired(): Boolean`: Whether the key protecting the vault is bound to the device being unlocked. Inspection only; false when no wrapping key exists. No default body: an implementation must say what it does, so none can claim protection by omission.
- `com.example.crypto.HardwareVaultSealer: fun prepareWrappingKey(): HardwareBackingLevel`: Creates the vault wrapping key if it does not exist (removing the legacy v1 key first) and returns the level of the key. An existing key is reused, never regenerated. Never throws: any failure is reported as UNVERIFIABLE, and the result is never UNKNOWN. No default body: an implementation must say what it does.
- `com.example.crypto.SealedBlob`: An AES-GCM IV and its ciphertext.
- `com.example.crypto.StrongBoxKeyStoreManager`: Android KeyStore implementation of [HardwareVaultSealer].
- `com.example.crypto.StrongBoxKeyStoreManager: override fun getHardwareBackingLevel(): HardwareBackingLevel`: Inspection only: UNKNOWN when no wrapping key exists, never creates a key. See [HardwareVaultSealer.getHardwareBackingLevel].
- `com.example.crypto.StrongBoxKeyStoreManager: override fun getRateLimitKeyBackingLevel(bucketId: String, keyGen: Long): HardwareBackingLevel`: UNVERIFIABLE for a missing key (see the interface; unlike [getHardwareBackingLevel], which reports UNKNOWN).
- `com.example.crypto.StrongBoxKeyStoreManager: override fun isUnlockedDeviceRequired(): Boolean`: Inspection only: the stored binding, false when no wrapping key exists or the key has no stored metadata.
- `com.example.ime.EphemeralPeekController: fun expireIfPastDeadline(): Boolean`: Checks the monotonic peek deadline (`SystemClock.elapsedRealtime()`) and immediately scrubs if the active peek has reached or exceeded its timeout (Finding A8).
- `com.example.ime.EphemeralPeekController: fun isInternalPassphraseBufferZeroed(): Boolean`: Verifies that all internal passphrase buffers, Unicode hex buffers, pending salt buffers, and any pending submitted passphrase copies are completely zeroed (Finding A4).
- `com.example.ime.EphemeralPeekController: fun onBackspace(fallbackBackspaceHost: () -> Unit)`: Entry-snapshot form; see the matching [onKeyCommit] overload.
- `com.example.ime.EphemeralPeekController: fun onBackspace(origin: KeyOrigin, fallbackBackspaceHost: () -> Unit)`: Backspace routed by [origin], like [onKeyCommit]: a stale passphrase-origin Backspace is discarded, never sent to the host.
- `com.example.ime.EphemeralPeekController: fun onEnter(fallbackEnterHost: () -> Unit, onError: (String) -> Unit)`: Entry-snapshot form; see the matching [onKeyCommit] overload.
- `com.example.ime.EphemeralPeekController: fun onEnter(origin: KeyOrigin, fallbackEnterHost: () -> Unit, onError: (String) -> Unit)`: Enter routed by [origin], like [onKeyCommit]. A stale passphrase-origin Enter is discarded: forwarded to the host it would perform the editor action (send, go, search) or insert a newline in an app the user never meant.
- `com.example.ime.KeyOrigin`: Where a key, Backspace or Enter came from (follow-up Finding 1.2). The routing decision is made from the origin, not from whatever the prompt state happens to be when the event is finally processed.
- `com.example.ime.KeyOrigin.Host`: Ordinary typing: no passphrase prompt was on screen when the key was pressed. Goes to the host editor.
- `com.example.ui.MainViewModel: fun isValidEnvelope(token: String): Boolean`: True only when [token] parses as a real CipherKey envelope, not merely when it looks like one.
- `com.example.ui.components.ZeroizableSecretFieldController`: Controller for a native EditText-backed secret input that extracts characters directly into a mutable CharArray without ever allocating an immutable JVM String, and overwrites the Editable buffer with '\u0000' on wipe.
- `com.example.ime: fun keyOriginOf(state: EphemeralPeekUiState): KeyOrigin`: The origin of an event pressed while [state] was what the user saw.

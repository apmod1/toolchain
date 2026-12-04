package com.example

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import androidx.datastore.preferences.core.Preferences
import androidx.test.core.app.ApplicationProvider
import com.example.crypto.HardwareBackingLevel
import com.example.crypto.SecureVaultRepository
import com.example.crypto.StrongBoxKeyStoreManager
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File
import java.security.KeyStore

/**
 * Observes one thing through the public API: whether collecting the repository's `vaultStatusFlow` creates the wrapping key
 * (alias [StrongBoxKeyStoreManager.KEY_ALIAS]) in the fake AndroidKeyStore. The key's presence is read from the KeyStore
 * itself, not from the repository.
 *
 * A "second repository" is a new repository object over the same context, the same DataStore instance, the same
 * SharedPreferences files and the same fake KeyStore. It is not a process restart: the key manager's process-wide state is
 * also shared between the two repositories. Unless a test says otherwise, only the first emission of the flow is collected.
 *
 * What these tests do NOT show: anything about a real device or a real AndroidKeyStore, and anything about other code
 * paths that use the sealer.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class VaultStatusFlowKeyAbsenceTest {

    @get:Rule
    val tempFolder = TemporaryFolder()

    private lateinit var context: Context
    private lateinit var dataStore: DataStore<Preferences>

    @Before
    fun setUp() {
        // A fresh fake KeyStore: no wrapping key from an earlier test.
        RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()
        context = ApplicationProvider.getApplicationContext()
        context.getSharedPreferences(SecureVaultRepository.ANCHOR_PREFS_NAME, Context.MODE_PRIVATE).edit().clear().commit()
        dataStore = PreferenceDataStoreFactory.create(
            scope = CoroutineScope(Dispatchers.IO),
            produceFile = { File(tempFolder.newFolder(), "vault.preferences_pb") }
        )
    }

    @After
    fun tearDown() {
        ConcurrencyTestKit.tearDownKeyState(context)
    }

    private fun newRepository(): SecureVaultRepository = SecureVaultRepository(
        context = context,
        cryptoProvider = RobolectricSecurityTestSupport.createRealLibsodiumEngine(),
        vaultSealer = StrongBoxKeyStoreManager(context),
        dataStore = dataStore,
        workDispatcher = Dispatchers.Default,
        ioDispatcher = Dispatchers.IO
    )

    private fun wrappingKeyPresent(): Boolean =
        KeyStore.getInstance("AndroidKeyStore").apply { load(null) }.containsAlias(StrongBoxKeyStoreManager.KEY_ALIAS)

    private fun isConfiguredAfterCollecting(repo: SecureVaultRepository): Boolean =
        runBlocking { repo.vaultStatusFlow.first() }.isConfigured

    @Test
    fun `T1 - with no vault and no wrapping key, collecting the status flow leaves the key absent and the status not configured`() {
        assertFalse("Precondition: no wrapping key before the first collection", wrappingKeyPresent())

        assertFalse("First collection: status must read not configured", isConfiguredAfterCollecting(newRepository()))
        assertFalse("The wrapping key must still be absent after the first collection", wrappingKeyPresent())

        assertFalse("Collection through a new repository: status must read not configured", isConfiguredAfterCollecting(newRepository()))
        assertFalse("The wrapping key must still be absent after the second collection", wrappingKeyPresent())
    }

    @Test
    fun `T2 - after a created vault is cleared, collecting the status flow leaves the key absent and the status not configured`() {
        val repo = newRepository()
        assertTrue("Fixture: the vault is created", runBlocking { repo.configurePassword(PASSWORD) }.isSuccess)
        assertTrue("Positive control: creating the vault leaves the wrapping key present", wrappingKeyPresent())

        runBlocking { repo.clearVault() }
        assertFalse("Precondition: clearing the vault removed the wrapping key", wrappingKeyPresent())

        assertFalse("First collection: status must read not configured", isConfiguredAfterCollecting(repo))
        assertFalse("The wrapping key must still be absent after the first collection", wrappingKeyPresent())

        assertFalse("Collection through a new repository: status must read not configured", isConfiguredAfterCollecting(newRepository()))
        assertFalse("The wrapping key must still be absent after the second collection", wrappingKeyPresent())
    }

    @Test
    fun `T3 - with a created vault, collecting the status flow leaves the key present and the status configured`() {
        val repo = newRepository()
        assertTrue("Fixture: the vault is created", runBlocking { repo.configurePassword(PASSWORD) }.isSuccess)
        assertTrue("Precondition: the wrapping key is present", wrappingKeyPresent())

        assertTrue("Collection through the creating repository: status must read configured", isConfiguredAfterCollecting(repo))
        assertTrue("The wrapping key must still be present after the first collection", wrappingKeyPresent())

        assertTrue("Collection through a new repository: status must read configured", isConfiguredAfterCollecting(newRepository()))
        assertTrue("The wrapping key must still be present after the second collection", wrappingKeyPresent())
    }

    private fun keyStore(): KeyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }

    @Test
    fun `T4 - with a key and no vault, collecting the status flow leaves the key present, the status not configured and reports the key's level`() {
        val sealer = StrongBoxKeyStoreManager(context)
        sealer.prepareWrappingKey()
        assertTrue("Fixture: the wrapping key was created through the sealer", wrappingKeyPresent())
        val sealerLevel = sealer.getHardwareBackingLevel()
        assertNotEquals("Fixture: the sealer reports a known level for its key", HardwareBackingLevel.UNKNOWN, sealerLevel)

        for ((round, repo) in listOf("first repository" to newRepository(), "second repository" to newRepository())) {
            val status = runBlocking { repo.vaultStatusFlow.first() }
            assertFalse("$round: status must read not configured", status.isConfigured)
            assertTrue("$round: the wrapping key must still be present after collecting", wrappingKeyPresent())
            assertEquals("$round: the level in the status must equal the level the sealer reports for the key", sealerLevel, status.hardwareBacking)
            assertNotEquals("$round: the level in the status must not be UNKNOWN", HardwareBackingLevel.UNKNOWN, status.hardwareBacking)
        }
    }

    @Test
    fun `T5 - with a created vault whose key was deleted from the KeyStore, collecting the status flow leaves the key absent and the status configured`() {
        val repo = newRepository()
        assertTrue("Fixture: the vault is created", runBlocking { repo.configurePassword(PASSWORD) }.isSuccess)
        assertTrue("Positive control: creating the vault leaves the wrapping key present", wrappingKeyPresent())

        keyStore().deleteEntry(StrongBoxKeyStoreManager.KEY_ALIAS)
        assertFalse("Precondition: the key was deleted from the KeyStore directly", wrappingKeyPresent())

        assertTrue("First collection (same repository): status must read configured", isConfiguredAfterCollecting(repo))
        assertFalse("The wrapping key must still be absent after the first collection", wrappingKeyPresent())

        assertTrue("Collection through a new repository: status must read configured", isConfiguredAfterCollecting(newRepository()))
        assertFalse("The wrapping key must still be absent after the second collection", wrappingKeyPresent())
    }

    @Test
    fun `T6a - the repository's getHardwareBackingLevel with no key returns UNKNOWN and leaves the key absent`() {
        assertFalse("Precondition: no wrapping key", wrappingKeyPresent())

        val level = runBlocking { newRepository().getHardwareBackingLevel() }

        assertEquals(HardwareBackingLevel.UNKNOWN, level)
        assertFalse("The wrapping key must still be absent after the call", wrappingKeyPresent())
    }

    // The key is compared by its encoded bytes (as the fake KeyStore returns them) and by the KeyStore's creation date.
    @Test
    fun `T6b - the repository's getHardwareBackingLevel with an existing key returns the sealer's level and leaves the same key present`() {
        val sealer = StrongBoxKeyStoreManager(context)
        sealer.prepareWrappingKey()
        val sealerLevel = sealer.getHardwareBackingLevel()
        val keyBefore = keyStore().getKey(StrongBoxKeyStoreManager.KEY_ALIAS, null)
        assertNotNull("Fixture: the key can be read from the KeyStore", keyBefore)
        assertNotNull("Fixture: the fake key exposes its encoded bytes", keyBefore.encoded)
        val createdBefore = keyStore().getCreationDate(StrongBoxKeyStoreManager.KEY_ALIAS)

        val level = runBlocking { newRepository().getHardwareBackingLevel() }

        assertEquals(sealerLevel, level)
        assertTrue("The wrapping key must still be present after the call", wrappingKeyPresent())
        assertArrayEquals("The key bytes must be unchanged", keyBefore.encoded, keyStore().getKey(StrongBoxKeyStoreManager.KEY_ALIAS, null).encoded)
        assertEquals("The creation date must be unchanged", createdBefore, keyStore().getCreationDate(StrongBoxKeyStoreManager.KEY_ALIAS))
    }

    private companion object {
        const val PASSWORD = "correct-horse-battery-staple-42"
    }
}

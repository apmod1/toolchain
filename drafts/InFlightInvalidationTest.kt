package com.example

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import androidx.datastore.preferences.core.Preferences
import androidx.test.core.app.ApplicationProvider
import com.example.crypto.EncryptionResult
import com.example.crypto.LibsodiumEngine
import com.example.crypto.SecureVaultRepository
import com.example.crypto.StrongBoxKeyStoreManager
import com.example.crypto.VaultStatus
import com.example.ime.EphemeralPeekController
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File
import java.util.concurrent.atomic.AtomicBoolean

/**
 * Closes the partial coverage for two acceptance-matrix rows.
 *
 * T05 (milestone write racing clearVault, serialized by authMutex): a DataStore that parks inside a write
 * lets the test hold either side of the race at an exact point, so both interleavings are forced
 * deterministically instead of being left to thread scheduling.
 *
 * T14 (session expiry, service teardown and editor switch during an in-flight request): a request that is
 * still suspended when the invalidating event arrives must publish nothing, and its pending buffers must
 * already be zeroed when the event returns.
 */
@OptIn(ExperimentalCoroutinesApi::class)
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class InFlightInvalidationTest {

    @get:Rule
    val tempFolder = TemporaryFolder()

    private lateinit var realEngine: LibsodiumEngine

    @Before
    fun setUp() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        context.getSharedPreferences(SecureVaultRepository.ANCHOR_PREFS_NAME, Context.MODE_PRIVATE)
            .edit()
            .clear()
            .commit()
        RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()
        realEngine = RobolectricSecurityTestSupport.createRealLibsodiumEngine()
    }

    // ---------------------------------------------------------------------------------------------
    // T05
    // ---------------------------------------------------------------------------------------------

    /** Parks the next write until [gate] completes, so a test can hold a writer at a known point. */
    private class GatingDataStore(private val delegate: DataStore<Preferences>) : DataStore<Preferences> {
        @Volatile
        var gate: CompletableDeferred<Unit>? = null
        val entered = AtomicBoolean(false)

        override val data = delegate.data

        override suspend fun updateData(transform: suspend (t: Preferences) -> Preferences): Preferences {
            val parked = gate
            if (parked != null) {
                entered.set(true)
                parked.await()
            }
            return delegate.updateData(transform)
        }
    }

    @Test
    fun `T05 - a milestone write already in flight when clearVault starts is serialized before the wipe and cannot survive it`() = runTest {
        val dispatcher = StandardTestDispatcher(testScheduler)
        val store = GatingDataStore(newDataStore(dispatcher))
        val repo = newRepo(dispatcher, store)
        repo.configurePassword(LOCAL_PASSWORD).getOrThrow()
        val epoch = repo.currentClearEpochSequence()

        val gate = CompletableDeferred<Unit>()
        store.gate = gate
        val milestone = async { repo.recordImeEncryptCompleted(epoch) }
        runCurrent()
        assertTrue("Precondition: the milestone write is parked inside its DataStore edit", store.entered.get())

        val clear = async { repo.clearVaultResult() }
        runCurrent()
        assertFalse("clearVault must wait for the in-flight milestone write (authMutex)", clear.isCompleted)

        store.gate = null
        gate.complete(Unit)
        runCurrent()
        milestone.await()

        assertTrue("The authorized wipe completes after the milestone write", clear.await().isSuccess)
        val status = repo.vaultStatusFlow.first()
        assertFalse("The wipe must erase a milestone written just before it", status.hasCompletedImeEncrypt)
        assertFalse(status.hasCompletedImeDecryptPeek)
        assertTrue("DataStore must be empty after the wipe", store.data.first().asMap().isEmpty())
    }

    @Test
    fun `T05 - a stale-epoch milestone that arrives while clearVault is mid-wipe is rejected and the flags stay false`() = runTest {
        val dispatcher = StandardTestDispatcher(testScheduler)
        val store = GatingDataStore(newDataStore(dispatcher))
        val repo = newRepo(dispatcher, store)
        repo.configurePassword(LOCAL_PASSWORD).getOrThrow()
        val staleEpoch = repo.currentClearEpochSequence()

        val gate = CompletableDeferred<Unit>()
        store.gate = gate
        val clear = async { repo.clearVaultResult() }
        runCurrent()
        assertTrue("Precondition: the wipe is parked inside its DataStore edit", store.entered.get())
        assertEquals("The epoch is bumped before any storage I/O", staleEpoch + 1, repo.currentClearEpochSequence())

        val staleMilestone = async { repo.recordImeEncryptCompleted(staleEpoch) }
        runCurrent()
        assertTrue("A milestone from before the clear must be rejected at once, not queued", staleMilestone.isCompleted)

        store.gate = null
        gate.complete(Unit)
        runCurrent()

        assertTrue(clear.await().isSuccess)
        val status = repo.vaultStatusFlow.first()
        assertFalse("A pre-clear milestone must never set a flag after the wipe", status.hasCompletedImeEncrypt)
        assertFalse(status.hasCompletedImeDecryptPeek)
        assertTrue(store.data.first().asMap().isEmpty())
    }

    // ---------------------------------------------------------------------------------------------
    // T14
    // ---------------------------------------------------------------------------------------------

    private class Fixture(
        val repo: SecureVaultRepository,
        val controller: EphemeralPeekController,
        val localToken: String,
        val foreignToken: String,
        val unlockedStatus: VaultStatus
    )

    private suspend fun newFixture(
        dispatcher: CoroutineDispatcher,
        sessionTimeoutMillis: Long? = null,
        clock: (() -> Long)? = null
    ): Fixture {
        val repo = newRepo(dispatcher, newDataStore(dispatcher), sessionTimeoutMillis, clock)
        val status = repo.configurePassword(LOCAL_PASSWORD).getOrThrow()
        val localToken = (repo.encryptText("T14 local payload") as EncryptionResult.Success).ciphertext

        val foreignRepo = newRepo(dispatcher, newDataStore(dispatcher))
        foreignRepo.configurePassword(FOREIGN_PASSPHRASE).getOrThrow()
        val foreignToken = (foreignRepo.encryptText("T14 foreign payload") as EncryptionResult.Success).ciphertext

        return Fixture(repo, EphemeralPeekController(CoroutineScope(dispatcher), repo), localToken, foreignToken, status)
    }

    private fun Fixture.startLocalDecrypt() = controller.decryptSelection(
        selectedText = localToken,
        isPasswordField = false,
        vaultStatus = unlockedStatus,
        onRequireVaultSetup = {},
        onError = {}
    )

    private fun assertNothingPublished(controller: EphemeralPeekController) {
        val state = controller.state.value
        assertFalse("No peek may be published", state.isVisible)
        assertNull("No decrypted buffer may be reachable", state.secretBuffer)
        assertFalse("No prompt may be left open", state.isPassphrasePromptActive)
    }

    private suspend fun TestScope.assertInFlightLocalDecryptInvalidatedBy(event: (EphemeralPeekController) -> Unit) {
        val f = newFixture(StandardTestDispatcher(testScheduler))
        f.startLocalDecrypt() // suspended: nothing has run yet
        event(f.controller)
        runCurrent()
        assertNothingPublished(f.controller)
    }

    private suspend fun TestScope.assertInFlightSubmitInvalidatedBy(event: (EphemeralPeekController) -> Unit) {
        val f = newFixture(StandardTestDispatcher(testScheduler))
        f.repo.lockVault()
        val lockedStatus = f.repo.vaultStatusFlow.first()
        f.controller.decryptSelection(f.foreignToken, false, lockedStatus, {}, {})
        runCurrent()
        assertTrue("Precondition: passphrase prompt open", f.controller.state.value.isPassphrasePromptActive)

        FOREIGN_PASSPHRASE.forEach { f.controller.onKeyCommit(it.toString()) {} }
        f.controller.submitPassphrase {} // decrypt is queued, not yet run
        val submission = f.controller.pendingSubmissionSnapshot()
        assertNotNull("Precondition: a pending submission holds the passphrase", submission)
        assertFalse(submission!!.isZeroed())

        event(f.controller)

        assertTrue(
            "The pending passphrase must be zeroed before the invalidating event returns",
            submission.isZeroed()
        )
        runCurrent()
        assertNothingPublished(f.controller)
        assertTrue(f.controller.isInternalPassphraseBufferZeroed())
    }

    @Test
    fun `T14 control - an uninterrupted local decrypt does open the peek`() = runTest {
        val f = newFixture(StandardTestDispatcher(testScheduler))
        f.startLocalDecrypt()
        runCurrent()
        assertTrue("Without an invalidating event the request must succeed, or the tests below prove nothing", f.controller.state.value.isVisible)
    }

    @Test
    fun `T14 - a selection change during an in-flight local decrypt publishes nothing`() = runTest {
        assertInFlightLocalDecryptInvalidatedBy { it.onSelectionChanged() }
    }

    @Test
    fun `T14 - an editor switch during an in-flight local decrypt publishes nothing`() = runTest {
        assertInFlightLocalDecryptInvalidatedBy { it.onFinishInput() }
    }

    @Test
    fun `T14 - service teardown during an in-flight local decrypt publishes nothing`() = runTest {
        assertInFlightLocalDecryptInvalidatedBy { it.onDestroy() }
    }

    @Test
    fun `T14 - a selection change during an in-flight submit zeroes the passphrase and publishes nothing`() = runTest {
        assertInFlightSubmitInvalidatedBy { it.onSelectionChanged() }
    }

    @Test
    fun `T14 - an editor switch during an in-flight submit zeroes the passphrase and publishes nothing`() = runTest {
        assertInFlightSubmitInvalidatedBy { it.onFinishInput() }
    }

    @Test
    fun `T14 - service teardown during an in-flight submit zeroes the passphrase and publishes nothing`() = runTest {
        assertInFlightSubmitInvalidatedBy { it.onDestroy() }
    }

    @Test
    fun `T14 - session expiry during an in-flight local decrypt publishes nothing`() = runTest {
        var clock = CLOCK_START
        val f = newFixture(StandardTestDispatcher(testScheduler), sessionTimeoutMillis = 1_000L, clock = { clock })
        f.startLocalDecrypt()

        // The clock passes expiry while the request is still queued; the expiry job has not run.
        clock += 2_000L
        runCurrent()

        assertFalse("Precondition: the local session is expired", f.repo.isVaultSessionCurrentlyUnlocked())
        assertNothingPublished(f.controller)
    }

    private fun newDataStore(dispatcher: CoroutineDispatcher): DataStore<Preferences> =
        PreferenceDataStoreFactory.create(
            scope = CoroutineScope(dispatcher),
            produceFile = { File(tempFolder.newFolder(), "vault.preferences_pb") }
        )

    private fun newRepo(
        dispatcher: CoroutineDispatcher,
        dataStore: DataStore<Preferences>,
        sessionTimeoutMillis: Long? = null,
        clock: (() -> Long)? = null
    ): SecureVaultRepository {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val sealer = StrongBoxKeyStoreManager(context)
        return when {
            sessionTimeoutMillis != null && clock != null -> SecureVaultRepository(
                context = context, cryptoProvider = realEngine, vaultSealer = sealer,
                sessionTimeoutMillis = sessionTimeoutMillis, clockMillis = clock,
                dataStore = dataStore, workDispatcher = dispatcher, ioDispatcher = dispatcher
            )
            else -> SecureVaultRepository(
                context = context, cryptoProvider = realEngine, vaultSealer = sealer,
                dataStore = dataStore, workDispatcher = dispatcher, ioDispatcher = dispatcher
            )
        }
    }

    private companion object {
        const val LOCAL_PASSWORD = "LocalMasterVault2026!"
        const val FOREIGN_PASSPHRASE = "ForeignDevicePass2026!"
        const val CLOCK_START = 60_000_000L
    }
}

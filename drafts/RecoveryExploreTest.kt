package com.example

import android.content.Context
import android.util.Base64
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import androidx.datastore.preferences.core.Preferences
import androidx.test.core.app.ApplicationProvider
import com.example.crypto.HardwareVaultSealer
import com.example.crypto.LibsodiumEngine
import com.example.crypto.SecureVaultRepository
import com.example.crypto.StrongBoxKeyStoreManager
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.runTest
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File
import java.io.IOException

/** TEMPORARY exploration: prints observed behavior; deleted before commit. */
@OptIn(ExperimentalCoroutinesApi::class)
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class RecoveryExploreTest {

    @get:Rule
    val tempFolder = TemporaryFolder()

    private lateinit var realEngine: LibsodiumEngine

    private class FaultSealer(private val delegate: HardwareVaultSealer) : HardwareVaultSealer by delegate {
        @Volatile var failDeleteKey = false
        override fun deleteKey() {
            if (failDeleteKey) throw IOException("injected deleteKey failure")
            delegate.deleteKey()
        }
    }

    private class FaultDataStore(private val delegate: DataStore<Preferences>) : DataStore<Preferences> {
        @Volatile var failWrites = false
        override val data = delegate.data
        override suspend fun updateData(transform: suspend (t: Preferences) -> Preferences): Preferences {
            if (failWrites) throw IOException("injected DataStore write failure")
            return delegate.updateData(transform)
        }
    }

    @Before
    fun setUp() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        context.getSharedPreferences(SecureVaultRepository.ANCHOR_PREFS_NAME, Context.MODE_PRIVATE).edit().clear().commit()
        RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()
        realEngine = RobolectricSecurityTestSupport.createRealLibsodiumEngine()
    }

    private fun forgedForeignToken(): String {
        val packed = ByteArray(16) { 0x99.toByte() } + ByteArray(48) { 0x55.toByte() }
        return "CK2:" + Base64.encodeToString(packed, Base64.URL_SAFE or Base64.NO_WRAP or Base64.NO_PADDING)
    }

    private fun ds(dispatcher: CoroutineDispatcher): DataStore<Preferences> =
        PreferenceDataStoreFactory.create(
            scope = CoroutineScope(dispatcher),
            produceFile = { File(tempFolder.newFolder(), "v.preferences_pb") }
        )

    private fun repo(
        dispatcher: CoroutineDispatcher,
        dataStore: DataStore<Preferences>,
        sealer: HardwareVaultSealer,
        clock: () -> Long
    ): SecureVaultRepository {
        val context = ApplicationProvider.getApplicationContext<Context>()
        return SecureVaultRepository(
            context = context,
            cryptoProvider = realEngine,
            vaultSealer = sealer,
            clockMillis = clock,
            dataStore = dataStore,
            workDispatcher = dispatcher,
            ioDispatcher = dispatcher
        )
    }

    @Test
    fun `EXPLORE recovery from a partial wipe without clearVault`() = runTest {
        val dispatcher = StandardTestDispatcher(testScheduler)
        var clock = 50_000_000L
        val context = ApplicationProvider.getApplicationContext<Context>()
        val realSealer = StrongBoxKeyStoreManager(context)
        val sealer = FaultSealer(realSealer)
        val store = ds(dispatcher)
        val r = repo(dispatcher, store, sealer) { clock }
        r.configurePassword("LocalMasterVault2026!").getOrThrow()
        sealer.failDeleteKey = true
        println("EXPLORE fault clear failure=${r.clearVaultResult().isFailure}")
        sealer.failDeleteKey = false
        val restarted = repo(dispatcher, store, sealer) { clock }
        println("EXPLORE restarted: configured=${restarted.vaultStatusFlow.first().isConfigured} localLockout=${restarted.getLockoutRemainingMillis()} buckets=${realSealer.listRateLimitBuckets()} markers=${realSealer.getRegisteredForeignInstallIds()}")
        println("EXPLORE configurePassword during lockout: ${restarted.configurePassword("NewMasterVault2026!!").let { if (it.isSuccess) "success" else it.exceptionOrNull().toString() }}")
        clock += 900_001L
        println("EXPLORE after 15 min: localLockout=${restarted.getLockoutRemainingMillis()}")
        val cfg = restarted.configurePassword("NewMasterVault2026!!")
        println("EXPLORE configurePassword after 15 min: ${if (cfg.isSuccess) "success" else cfg.exceptionOrNull().toString()}")
        println("EXPLORE after configure: configured=${restarted.vaultStatusFlow.first().isConfigured} buckets=${realSealer.listRateLimitBuckets()} markers=${realSealer.getRegisteredForeignInstallIds()}")
        val lock = restarted.getLockoutRemainingMillis()
        println("EXPLORE lockout after configure=$lock unlock new=${restarted.unlockVault("NewMasterVault2026!!").getOrNull()}")
        // wipe of the new, configured vault leaves no leftovers
        val wipe = restarted.clearVaultResult()
        println("EXPLORE wipe new vault: success=${wipe.isSuccess} ex=${wipe.exceptionOrNull()} buckets=${realSealer.listRateLimitBuckets()} markers=${realSealer.getRegisteredForeignInstallIds()}")
    }
}

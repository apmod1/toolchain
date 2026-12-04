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
class ClearExploreTest {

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
    fun `EXPLORE deleteKey failure then restart and retry`() = runTest {
        val dispatcher = StandardTestDispatcher(testScheduler)
        var clock = 40_000_000L
        val context = ApplicationProvider.getApplicationContext<Context>()
        val realSealer = StrongBoxKeyStoreManager(context)
        val sealer = FaultSealer(realSealer)
        val store = ds(dispatcher)
        val r = repo(dispatcher, store, sealer) { clock }
        r.configurePassword("LocalMasterVault2026!").getOrThrow()
        repeat(2) { r.decryptWithPassphrase(forgedForeignToken(), "wrong-$it".toCharArray()) }
        println("EXPLORE before: foreignFails=${r.vaultStatusFlow.first().foreignFailedAuthAttempts} buckets=${realSealer.listRateLimitBuckets()} markers=${realSealer.getRegisteredForeignInstallIds()}")

        sealer.failDeleteKey = true
        val res = r.clearVaultResult()
        println("EXPLORE clear w/ deleteKey fault: failure=${res.isFailure} ex=${res.exceptionOrNull()}")
        val st = r.vaultStatusFlow.first()
        println("EXPLORE after fault: configured=${st.isConfigured} unlocked=${st.isUnlocked} foreignFails=${st.foreignFailedAuthAttempts} ds=${store.data.first().asMap().keys} buckets=${realSealer.listRateLimitBuckets()} markers=${realSealer.getRegisteredForeignInstallIds()}")
        val hs = SecureVaultRepository::class.java.getDeclaredField("highestSequenceByVault").also { it.isAccessible = true }
        println("EXPLORE highestSequenceByVault size after fault=${(hs.get(r) as Map<*, *>).size}")

        val restarted = repo(dispatcher, store, sealer) { clock }
        println("EXPLORE restarted: localLockout=${restarted.getLockoutRemainingMillis()} foreignLockout=${restarted.getForeignLockoutRemainingMillis()} configured=${restarted.vaultStatusFlow.first().isConfigured}")

        sealer.failDeleteKey = false
        val retry = restarted.clearVaultResult()
        println("EXPLORE retry on restarted: success=${retry.isSuccess} ex=${retry.exceptionOrNull()} buckets=${realSealer.listRateLimitBuckets()} markers=${realSealer.getRegisteredForeignInstallIds()}")
        val retry2 = r.clearVaultResult()
        println("EXPLORE retry on same repo: success=${retry2.isSuccess} ex=${retry2.exceptionOrNull()} buckets=${realSealer.listRateLimitBuckets()}")
        clock += 900_001L
        val retry3 = r.clearVaultResult()
        println("EXPLORE retry after 15 min: success=${retry3.isSuccess} ex=${retry3.exceptionOrNull()} buckets=${realSealer.listRateLimitBuckets()} markers=${realSealer.getRegisteredForeignInstallIds()} configured=${r.vaultStatusFlow.first().isConfigured}")
    }

    @Test
    fun `EXPLORE DataStore write failure then restart and unlock`() = runTest {
        val dispatcher = StandardTestDispatcher(testScheduler)
        var clock = 41_000_000L
        val context = ApplicationProvider.getApplicationContext<Context>()
        val realSealer = StrongBoxKeyStoreManager(context)
        val store = FaultDataStore(ds(dispatcher))
        val r = repo(dispatcher, store, realSealer) { clock }
        r.configurePassword("LocalMasterVault2026!").getOrThrow()

        store.failWrites = true
        val res = r.clearVaultResult()
        store.failWrites = false
        println("EXPLORE clear w/ DataStore fault: failure=${res.isFailure} ex=${res.exceptionOrNull()}")
        val st = r.vaultStatusFlow.first()
        println("EXPLORE after: configured=${st.isConfigured} unlocked=${st.isUnlocked} buckets=${realSealer.listRateLimitBuckets()}")
        val unlocked = r.unlockVault("LocalMasterVault2026!")
        println("EXPLORE unlock after DataStore fault: ${unlocked} localLockout=${r.getLockoutRemainingMillis()}")
        val restarted = repo(dispatcher, store, realSealer) { clock }
        println("EXPLORE restarted unlock: ${restarted.unlockVault("LocalMasterVault2026!")} localLockout=${restarted.getLockoutRemainingMillis()}")
        clock += 900_001L
        println("EXPLORE unlock after 15 min: ${restarted.unlockVault("LocalMasterVault2026!")} localLockout=${restarted.getLockoutRemainingMillis()}")
    }

    @Test
    fun `EXPLORE unconfigured clearVault versus foreign lockout`() = runTest {
        val dispatcher = StandardTestDispatcher(testScheduler)
        var clock = 42_000_000L
        val context = ApplicationProvider.getApplicationContext<Context>()
        val realSealer = StrongBoxKeyStoreManager(context)
        val r = repo(dispatcher, ds(dispatcher), realSealer) { clock }
        repeat(3) { r.decryptWithPassphrase(forgedForeignToken(), "wrong-$it".toCharArray()) }
        println("EXPLORE unconfigured before clear: foreignLockout=${r.getForeignLockoutRemainingMillis()} fails=${r.vaultStatusFlow.first().foreignFailedAuthAttempts} markers=${realSealer.getRegisteredForeignInstallIds().size}")
        val res = r.clearVaultResult()
        println("EXPLORE unconfigured clear: success=${res.isSuccess} ex=${res.exceptionOrNull()}")
        println("EXPLORE unconfigured after clear: foreignLockout=${r.getForeignLockoutRemainingMillis()} fails=${r.vaultStatusFlow.first().foreignFailedAuthAttempts} markers=${realSealer.getRegisteredForeignInstallIds().size}")
    }
}

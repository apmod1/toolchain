package com.example

import android.content.Context
import android.content.pm.PackageManager
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import androidx.test.core.app.ApplicationProvider
import com.example.crypto.StrongBoxKeyStoreManager
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows
import org.robolectric.annotation.Config
import java.nio.charset.StandardCharsets
import javax.crypto.KeyGenerator

/**
 * Probe for the manager's process-wide pending-adoption state. It plants a wrapping key in the fake KeyStore, gives a
 * new counting preferences double that reads "adopted", seals once and expects no commit on that double. It passes when
 * no earlier test in the same JVM left the pending state set, and fails on the commit count when one did.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class PendingAdoptionLeakProbeTest {

    private val payload = "payload".toByteArray(StandardCharsets.UTF_8)
    private val aad = "aad".toByteArray(StandardCharsets.UTF_8)
    private lateinit var context: Context

    @Before
    fun setUp() {
        RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()
        context = ApplicationProvider.getApplicationContext()
        Shadows.shadowOf(context.packageManager).setSystemFeature(PackageManager.FEATURE_STRONGBOX_KEYSTORE, true)
    }

    @After
    fun tearDown() {
        RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()
    }

    // Observable: one seal under a planted key whose status preferences read adopted makes no commit on them.
    @Test
    fun `a seal under a planted key with adopted status preferences makes no commit`() {
        plantWrappingKey()
        val counting = FailingCommitPrefs.memoryFirst(mapOf("wrapping_key_provisional_v2" to false))

        StrongBoxKeyStoreManager(MetaPrefsContext(context, counting)).seal(payload, aad)

        assertEquals("commits on the new status preferences", 0, counting.commitCalls)
    }

    private fun plantWrappingKey() {
        val generator = KeyGenerator.getInstance("AES", "AndroidKeyStore")
        generator.init(
            KeyGenParameterSpec.Builder(
                StrongBoxKeyStoreManager.KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            ).setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build()
        )
        generator.generateKey()
    }
}

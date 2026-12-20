package com.example.agent

import org.junit.Test

// OD9 baseline probe: the test JVM calls System.exit. Invented class; no production code involved.
class ExitProbeTest {
    @Test
    fun exits() {
        System.exit(3)
    }
}

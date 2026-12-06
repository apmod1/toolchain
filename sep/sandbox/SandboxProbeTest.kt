package com.example

import java.io.File
import java.net.InetAddress
import java.net.NetworkInterface
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** PROTOTYPE probe, copied only into the sandbox's throwaway tree. It checks what test code can see and leave behind. */
class SandboxProbeTest {
    @Test
    fun noNetwork() {
        assertEquals(listOf("lo"), NetworkInterface.getNetworkInterfaces().toList().map { it.name })
        assertTrue("a host name resolved", runCatching { InetAddress.getByName("repo.maven.apache.org") }.isFailure)
    }

    @Test
    fun nothingCarriedOver() {
        val dirs = listOf("/tmp", "/var/tmp", "/dev/shm", System.getProperty("user.home"), System.getenv("GRADLE_USER_HOME"), System.getProperty("java.io.tmpdir"))
        val found = dirs.map { File(it, "ck-probe-marker") }.filter { it.exists() }
        dirs.forEach { runCatching { File(it, "ck-probe-marker").writeText("x") } }
        assertEquals("markers from an earlier run", emptyList<File>(), found)
    }

    @Test
    fun hostIsHidden() {
        assertTrue("/home/vboxuser is listable", File("/home/vboxuser").list().isNullOrEmpty())
        assertEquals(listOf("temp_storage"), File("/media").list()?.toList())
        assertTrue("pid 1 is visible", runCatching { File("/proc/1/cmdline").readText() }.isFailure)
    }

    @Test
    fun leaveAChildBehind() {
        val nul = File("/dev/null")
        assertEquals(0, ProcessBuilder("setsid", "-f", "sleep", "600").redirectOutput(nul).redirectError(nul).start().waitFor())
    }
}

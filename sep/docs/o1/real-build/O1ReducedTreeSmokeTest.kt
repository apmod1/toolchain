package com.example.agent

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

// Throwaway end-to-end check of the O1 reduced tree (owner-run, 2026-12-15). Delete after the run.
// This is the file that was placed in ~/agent-ws/ck-test/app/src/test/java/com/example/agent/ for runs 2 and 3
// (re-created here from the same text; the original was deleted from the workspace afterwards).
class O1ReducedTreeSmokeTest {
    @Test
    fun arithmeticStillWorks() {
        assertEquals(4, 2 + 2)
    }

    @Test
    fun reducedTreeHasTheBuildFilesButNoDocuments() {
        // the unit-test working directory is the app module folder; its parent is the build's project root
        val root = File("..").canonicalFile
        assertTrue("build file kept", File(root, "build.gradle.kts").isFile)
        assertTrue("settings kept", File(root, "settings.gradle.kts").isFile)
        assertFalse("README must not be in the ck-test tree", File(root, "README.md").exists())
        assertFalse("docs/ must not be in the ck-test tree", File(root, "docs").exists())
        assertFalse("scripts/ must not be in the ck-test tree", File(root, "scripts").exists())
    }
}

package com.example

import org.junit.runner.Description
import org.junit.runner.Request
import org.junit.runner.RunWith
import org.junit.runner.Runner
import org.junit.runner.manipulation.Filter
import org.junit.runners.Suite
import org.junit.runners.model.RunnerBuilder

/** Holder class for [GapTestOneThenProbeRunner]; it has no tests of its own. */
@RunWith(GapTestOneThenProbeRunner::class)
class GapTestOneThenProbeSuite

/**
 * Runs exactly one test of KeyInspectionGapTest, then all of PendingAdoptionLeakProbeTest, in this order in one JVM.
 * The Gap test leaves a failed adoption behind; the probe shows whether that state is still set when it runs.
 */
class GapTestOneThenProbeRunner(klass: Class<*>, builder: RunnerBuilder) : Suite(klass, runners()) {

    companion object {
        private const val GAP_TEST =
            "same process - discard keeps the key after a failed adoption when the status preferences were then cleared"

        private fun runners(): List<Runner> {
            val onlyOne = object : Filter() {
                override fun shouldRun(description: Description): Boolean =
                    if (description.isTest) description.methodName == GAP_TEST else true

                override fun describe(): String = "only $GAP_TEST"
            }
            val gap = Request.aClass(KeyInspectionGapTest::class.java).filterWith(onlyOne).runner
            val probe = Request.aClass(PendingAdoptionLeakProbeTest::class.java).runner
            return listOf(gap, probe)
        }
    }
}

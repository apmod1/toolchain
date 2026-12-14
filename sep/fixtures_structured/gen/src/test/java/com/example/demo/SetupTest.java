package com.example.demo;

import org.junit.BeforeClass;
import org.junit.Test;

/** A class-level failure: Gradle reports it as a test named classMethod (checked in real runs). */
public class SetupTest {
    @BeforeClass public static void setUpClass() {
        IllegalStateException e = new IllegalStateException("setup failed");
        e.setStackTrace(new StackTraceElement[] { new StackTraceElement("com.example.demo.SetupTest", "setUpClass", "CartTest.kt", 5), CartTest.RUNNER });
        throw e;
    }
    @Test public void neverRuns() { }
}

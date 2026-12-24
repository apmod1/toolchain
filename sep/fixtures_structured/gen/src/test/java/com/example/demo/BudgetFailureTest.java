package com.example.demo;

import org.junit.Test;

/** Over and under the listener's per-failure frame budget (20000): 26 nodes of 930 frames = 24180, and 4 nodes = 3720. */
public class BudgetFailureTest {
    @Test public void longChain25() throws Throwable { throw Chains.chain(26, "long"); }
    @Test public void chain3() throws Throwable { throw Chains.chain(4, "short"); }
}

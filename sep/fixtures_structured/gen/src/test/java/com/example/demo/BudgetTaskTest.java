package com.example.demo;

import org.junit.Test;

/** Six failures of 15 nodes x 930 frames = 13950 each (under the per-failure budget): together 83700, over the per-task budget of 60000. */
public class BudgetTaskTest {
    @Test public void bulk1() throws Throwable { throw Chains.chain(15, "bulk1"); }
    @Test public void bulk2() throws Throwable { throw Chains.chain(15, "bulk2"); }
    @Test public void bulk3() throws Throwable { throw Chains.chain(15, "bulk3"); }
    @Test public void bulk4() throws Throwable { throw Chains.chain(15, "bulk4"); }
    @Test public void bulk5() throws Throwable { throw Chains.chain(15, "bulk5"); }
    @Test public void bulk6() throws Throwable { throw Chains.chain(15, "bulk6"); }
}

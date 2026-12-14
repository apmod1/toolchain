package com.example.demo;

import java.util.ArrayList;
import java.util.List;

/** Invented cause chains of long traces: every node has 930 frames, of which the last 925 are shared with the enclosing trace (so the real XML stays small). */
final class Chains {
    static final int NODE_FRAMES = 930, SHARED = 925;
    static StackTraceElement[] frames(int k) {
        List<StackTraceElement> l = new ArrayList<>();
        for (int i = 0; i < NODE_FRAMES - SHARED; i++) l.add(new StackTraceElement("com.example.demo.BudgetTest", "node" + k, "BudgetTest.kt", 100 * k + i + 1));
        for (int j = 0; j < SHARED; j++) l.add(new StackTraceElement("com.example.demo.Base", "r" + j, "Base.kt", j + 1));
        return l.toArray(new StackTraceElement[0]);
    }
    /** A chain of n nodes (the top and n - 1 causes), every node of NODE_FRAMES frames. */
    static Throwable chain(int n, String name) {
        Throwable cause = null;
        for (int k = n - 1; k >= 0; k--) {
            Throwable t = k == 0 ? new AssertionError(name + " top", cause) : new IllegalStateException(name + " cause " + k, cause);
            t.setStackTrace(frames(k));
            cause = t;
        }
        return cause;
    }
}

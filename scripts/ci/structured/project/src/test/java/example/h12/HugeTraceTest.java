package example.h12;

import org.junit.Test;

/**
 * Traces at and beyond the JVM's own cap of 1024 frames per exception, so that the arithmetic for cut and omitted frames is exercised
 * for real. accept.py computes its expectations from the XML trace of each failure, not from numbers written here.
 */
public class HugeTraceTest {
    private static int sink;

    private static void recurseForever(int n) {
        sink += n;
        recurseForever(n + 1);
    }

    // two different recursive methods: consecutive causes then share no frames, so Java prints all of them (no "... n more")
    private static void diveA(int levels, Throwable cause, String label) {
        if (levels <= 0) throw new IllegalStateException(label, cause);
        diveA(levels - 1, cause, label);
    }

    private static void diveB(int levels, Throwable cause, String label) {
        if (levels <= 0) throw new IllegalStateException(label, cause);
        diveB(levels - 1, cause, label);
    }

    private static Throwable capture(boolean useA, int levels, Throwable cause, String label) {
        try {
            if (useA) diveA(levels, cause, label); else diveB(levels, cause, label);
        } catch (IllegalStateException e) {
            return e;
        }
        return null;
    }

    /** StackOverflowError: the JVM keeps 1024 frames, all of them in this file. */
    @Test
    public void stackOverflow() {
        recurseForever(0);
    }

    /** Four exceptions chained as causes, each with about 600 frames: more than 1024 frames in the whole printed trace. */
    @Test
    public void wrappedCauses() {
        Throwable t = null;
        for (int i = 0; i < 4; i++) t = capture(i % 2 == 0, 600, t, "wrapped level " + i);
        throw (IllegalStateException) t;
    }

    /** One exception whose trace is set by hand to 1500 frames (more than the JVM itself ever records). */
    @Test
    public void syntheticOver1024Frames() {
        IllegalStateException e = new IllegalStateException("synthetic long trace");
        StackTraceElement[] st = new StackTraceElement[1500];
        for (int i = 0; i < st.length; i++) st[i] = new StackTraceElement("example.h12.HugeTraceTest", "synthetic" + i, "HugeTraceTest.java", 100 + i % 50);
        e.setStackTrace(st);
        throw e;
    }
}

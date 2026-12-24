package example.h10real;

import org.junit.Test;

/** Caps: more than 10 visible frames, more than 3 causes, a cause message over 300 characters, a top message over 400. */
public class CapsTest {
    private static void recurse(int n) {
        if (n == 0) throw new IllegalStateException("bottom of the recursion");
        recurse(n - 1);
    }

    private static String repeat(String s, int n) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < n; i++) b.append(s);
        return b.toString();
    }

    @Test
    public void manyVisibleFrames() {
        recurse(14);
    }

    @Test
    public void mixedVisibleAndProductionFrames() {
        Engine.callBack(() -> recurse(6));
    }

    @Test
    public void fiveCauses() {
        Throwable t = new IllegalStateException("cause five");
        t = new IllegalArgumentException("cause four", t);
        t = new UnsupportedOperationException("cause three", t);
        t = new IllegalStateException("cause two", t);
        t = new IllegalArgumentException("cause one", t);
        throw new AssertionError("five causes below", t);
    }

    @Test
    public void longCauseMessage() {
        throw new AssertionError("short top", new IllegalStateException("long-" + repeat("0123456789", 45)));
    }

    @Test
    public void longTopMessage() {
        throw new AssertionError("top-" + repeat("abcdefghij", 100));
    }
}

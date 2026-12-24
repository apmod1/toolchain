package example.h12;

import org.junit.Test;

public class SuppressedTest {
    @Test
    public void twoSuppressed() {
        RuntimeException top = new RuntimeException("top with suppressed");
        top.addSuppressed(new IllegalStateException("first suppressed", new IllegalArgumentException("inside suppressed")));
        top.addSuppressed(new UnsupportedOperationException("second suppressed"));
        throw top;
    }

    @Test
    public void suppressedAndCause() {
        RuntimeException top = new RuntimeException("outer", new IllegalStateException("real cause"));
        top.addSuppressed(new IllegalArgumentException("one suppressed"));
        throw top;
    }
}

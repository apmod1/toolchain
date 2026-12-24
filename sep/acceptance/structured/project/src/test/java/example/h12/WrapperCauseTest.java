package example.h12;

import org.junit.Test;

public class WrapperCauseTest {
    @Test
    public void wrapperWithoutOwnMessage() {
        // getMessage() of the wrapper is the cause's toString()
        throw new RuntimeException(new IllegalStateException("inner problem"));
    }

    @Test
    public void threeLevels() {
        throw new RuntimeException("outer", new IllegalArgumentException("middle", new IllegalStateException("root")));
    }

    @Test
    public void fiveLevels() {
        Throwable t = new IllegalStateException("level five");
        for (int i = 4; i >= 1; i--) t = new RuntimeException("level " + i, t);
        throw (RuntimeException) t;
    }
}

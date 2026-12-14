package example.h12.risky;

import org.junit.Test;

public class BrokenToStringTest {
    static class BrokenToString extends RuntimeException {
        BrokenToString() {
            super("message of the broken-toString exception");
        }

        @Override
        public String toString() {
            throw new IllegalStateException("toString exploded");
        }
    }

    @Test
    public void toStringThrows() {
        throw new BrokenToString();
    }
}

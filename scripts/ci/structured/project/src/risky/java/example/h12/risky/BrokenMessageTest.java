package example.h12.risky;

import org.junit.Test;

public class BrokenMessageTest {
    static class BrokenMessage extends RuntimeException {
        @Override
        public String getMessage() {
            throw new IllegalStateException("getMessage exploded");
        }
    }

    @Test
    public void getMessageThrows() {
        throw new BrokenMessage();
    }
}

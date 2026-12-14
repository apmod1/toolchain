package example.h12;

import org.junit.Test;

/** Extra case (not in the owner's list): DESIGN.md section 5 (a), a cause with an empty message and one with no message. */
public class EmptyCauseMessageTest {
    @Test
    public void emptyMessage() {
        throw new RuntimeException("outer", new IllegalStateException(""));
    }

    @Test
    public void nullMessage() {
        throw new RuntimeException("outer", new IllegalStateException((String) null));
    }
}

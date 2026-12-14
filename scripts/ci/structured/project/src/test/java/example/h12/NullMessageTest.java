package example.h12;

import org.junit.Test;

/** An exception with a NULL message: the XML message is the bare class name, and the listener's xm must have no ": null". */
public class NullMessageTest {
    @Test
    public void nullMessageTop() {
        throw new IllegalStateException();
    }

    @Test
    public void nullMessageWithCause() {
        throw new IllegalStateException(new IllegalArgumentException("inner of a null-message wrapper"));
    }
}

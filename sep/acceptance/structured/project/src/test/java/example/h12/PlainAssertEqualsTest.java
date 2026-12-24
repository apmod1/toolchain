package example.h12;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.fail;

import org.junit.Test;

public class PlainAssertEqualsTest {
    @Test
    public void withMessage() {
        assertEquals("sum mismatch", 5, Engine.add(2, 2));
    }

    @Test
    public void withoutMessage() {
        assertEquals(2, Engine.add(1, 2));
    }

    @Test
    public void multiLineMessage() {
        fail("first line of the message\nsecond line of the message");
    }
}

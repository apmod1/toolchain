package example.h12;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

/** A failing test next to a passing one in the same class and task. */
public class MixedTest {
    @Test
    public void passesFirst() {
        assertEquals(4, Engine.add(2, 2));
    }

    @Test
    public void failsNext() {
        assertEquals("mixed failure", 5, Engine.add(2, 2));
    }
}

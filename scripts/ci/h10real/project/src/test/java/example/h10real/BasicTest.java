package example.h10real;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Assume;
import org.junit.Test;

/** Ordinary failures: the three rows are checked against a model computed from the real XML. */
public class BasicTest {
    @Test
    public void passes() {
        assertEquals(1, 1);
    }

    @Test
    public void skipped() {
        Assume.assumeTrue(false);
    }

    @Test
    public void comparisonFails() {
        assertEquals("expected text", "actual text");
    }

    @Test
    public void assertTrueFails() {
        assertTrue("flag was false", false);
    }

    @Test
    public void nullMessage() {
        throw new AssertionError();
    }

    @Test
    public void nullPointer() {
        String s = null;
        s.length();
    }

    @Test
    public void failsInsideProduction() {
        Engine.run(7, "deep in production");
    }

    @Test
    public void suppressedAndCause() {
        RuntimeException top = new RuntimeException("top failure", new IllegalArgumentException("the cause"));
        top.addSuppressed(new IllegalStateException("suppressed one", new IllegalStateException("cause of suppressed")));
        throw top;
    }
}

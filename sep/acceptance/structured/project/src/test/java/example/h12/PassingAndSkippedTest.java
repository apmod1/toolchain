package example.h12;

import static org.junit.Assert.assertEquals;

import org.junit.Assume;
import org.junit.Ignore;
import org.junit.Test;

/** For contrast: nothing here may produce a FAIL row. */
public class PassingAndSkippedTest {
    @Test
    public void passes() {
        assertEquals(4, Engine.add(2, 2));
    }

    @Ignore("skipped on purpose")
    @Test
    public void ignored() {
        throw new AssertionError("never runs");
    }

    @Test
    public void assumptionFails() {
        Assume.assumeTrue(false);
    }
}

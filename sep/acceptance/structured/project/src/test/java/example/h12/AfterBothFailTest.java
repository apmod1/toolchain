package example.h12;

import org.junit.After;
import org.junit.Test;

/** The test body fails and so does its @After: two failures on ONE test. */
public class AfterBothFailTest {
    @Test
    public void bodyFails() {
        throw new AssertionError("body failed first");
    }

    @After
    public void cleanUp() {
        throw new IllegalStateException("cleanup failed second");
    }
}

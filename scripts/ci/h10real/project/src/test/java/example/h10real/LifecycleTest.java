package example.h10real;

import org.junit.After;
import org.junit.Test;

/** A failing test whose @After also fails: two failure elements in one testcase. */
public class LifecycleTest {
    @After
    public void tearDown() {
        throw new IllegalStateException("after failed too");
    }

    @Test
    public void bodyFailsFirst() {
        throw new AssertionError("body failed first");
    }
}

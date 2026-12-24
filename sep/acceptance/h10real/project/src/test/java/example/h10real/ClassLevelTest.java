package example.h10real;

import org.junit.BeforeClass;
import org.junit.Test;

/** A failing @BeforeClass: Gradle reports it as the testcase classMethod. */
public class ClassLevelTest {
    @BeforeClass
    public static void setUpClass() {
        throw new IllegalStateException("class setup failed");
    }

    @Test
    public void neverRuns() {}
}

package example.h12;

import org.junit.BeforeClass;
import org.junit.Test;

/** A failure outside any test method: Gradle names it "classMethod". */
public class BeforeClassFailureTest {
    @BeforeClass
    public static void setUpAll() {
        throw new IllegalStateException("fixture setup broke");
    }

    @Test
    public void neverRuns() {
    }

    @Test
    public void alsoNeverRuns() {
    }
}

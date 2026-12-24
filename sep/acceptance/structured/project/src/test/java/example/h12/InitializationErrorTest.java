package example.h12;

import org.junit.Test;

/** Extra case: JUnit rejects the class itself (a non-public test method), which Gradle names "initializationError". */
public class InitializationErrorTest {
    @Test
    void notPublic() {
    }
}

package example.h12;

import org.junit.Test;

public class CustomExceptionTest {
    static class LocalProblem extends RuntimeException {
        LocalProblem(String message, Throwable cause) {
            super(message, cause);
        }
    }

    @Test
    public void nestedClassAsTop() {
        throw new LocalProblem("nested class thrown", null);
    }

    @Test
    public void nestedClassAsCause() {
        throw new IllegalStateException("outer", new LocalProblem("nested class as cause", null));
    }

    @Test
    public void topLevelTestClass() {
        throw new FixtureProblem("top-level test class thrown");
    }
}

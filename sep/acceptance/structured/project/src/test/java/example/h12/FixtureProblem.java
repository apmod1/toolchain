package example.h12;

/** A top-level exception class that exists only in the test sources (the Gradle JVM does not have it). */
public class FixtureProblem extends RuntimeException {
    public FixtureProblem(String message) {
        super(message);
    }
}

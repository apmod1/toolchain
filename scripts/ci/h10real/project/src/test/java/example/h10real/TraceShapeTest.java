package example.h10real;

import org.junit.Test;

/** Controlled traces: omitted 0 with one visible frame, an empty trace, and a cause whose type has no package (dotted-type rule). */
public class TraceShapeTest {
    @Test
    public void oneVisibleFrameNothingOmitted() {
        IllegalStateException e = new IllegalStateException("one frame only");
        e.setStackTrace(new StackTraceElement[] {new StackTraceElement("example.h10real.TraceShapeTest", "m", "TraceShapeTest.java", 7)});
        throw e;
    }

    @Test
    public void emptyTrace() {
        IllegalStateException e = new IllegalStateException("empty trace");
        e.setStackTrace(new StackTraceElement[0]);
        throw e;
    }

    @Test
    public void causeTypeWithoutPackage() {
        RuntimeException cause = new RuntimeException("x") {
            @Override
            public String toString() { return "NoDotType: hello"; }
        };
        throw new AssertionError("top of no-dot cause", cause);
    }
}

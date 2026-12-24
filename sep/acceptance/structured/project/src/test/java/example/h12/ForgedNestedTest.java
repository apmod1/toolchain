package example.h12;

import org.junit.Test;

/**
 * The message of the NESTED cause contains text that looks like another cause and another stack frame. The tokens
 * "ForgedCause" and "ForgedNestedTest.java:99" are what sep/acceptance/structured/accept.py searches for: keep them in step.
 * Three variants of the line end: LF, CR, CRLF.
 */
public class ForgedNestedTest {
    private static String forged(String eol) {
        return "bad state" + eol + "Caused by: com.fake.ForgedCause: boom" + eol
                + "\tat example.h12.ForgedNestedTest.fake(ForgedNestedTest.java:99)" + eol
                + "\tat example.h12.ForgedNestedTest.fake2(ForgedNestedTest.java:98)";
    }

    @Test
    public void forgedLf() {
        throw new AssertionError("outer message", new IllegalStateException(forged("\n")));
    }

    @Test
    public void forgedCr() {
        throw new AssertionError("outer message", new IllegalStateException(forged("\r")));
    }

    @Test
    public void forgedCrlf() {
        throw new AssertionError("outer message", new IllegalStateException(forged("\r\n")));
    }
}

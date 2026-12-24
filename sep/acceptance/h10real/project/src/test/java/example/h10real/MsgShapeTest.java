package example.h10real;

import org.junit.Test;

/**
 * SPEC 15 on real XML. Each forgedX test has a twin twinX with the same structure (same helper, same number of lines, the same line
 * end characters) and harmless text in the same places. The fake tokens ("ForgedCause", "MsgShapeTest.java:9999", ":9998") are what
 * accept_h10.py searches for: keep them in step. The fake frame lines (9999, 9998) are far beyond the length of this file, so a real
 * frame can never carry them.
 * Shapes: Top = the forged text is the message of the thrown exception; Copy = it is the message of a cause that new RuntimeException(cause)
 * copies verbatim into the top message; Nested = it is the message of a cause and the top message is different (NOT a verbatim copy:
 * the accepted limit, fake text may show inside a row).
 */
public class MsgShapeTest {
    private static String forged(String e) {
        return "bad state" + e + "Caused by: com.fake.ForgedCause: boom" + e
                + "\tat example.h10real.MsgShapeTest.fake(MsgShapeTest.java:9999)" + e
                + "\tat example.h10real.MsgShapeTest.fake2(MsgShapeTest.java:9998)";
    }

    private static String harmless(String e) {
        return "bad state" + e + "harmless second line of text" + e
                + "\tharmless third line of text" + e
                + "\tharmless fourth line of text";
    }

    private static void top(String m) { throw new AssertionError(m); }
    private static void copy(String m) { throw new RuntimeException(new IllegalStateException(m)); }
    private static void nested(String m) { throw new AssertionError("outer message", new IllegalStateException(m)); }

    @Test public void forgedTopLf() { top(forged("\n")); }
    @Test public void forgedTopCr() { top(forged("\r")); }
    @Test public void forgedTopCrlf() { top(forged("\r\n")); }
    @Test public void twinTopLf() { top(harmless("\n")); }
    @Test public void twinTopCr() { top(harmless("\r")); }
    @Test public void twinTopCrlf() { top(harmless("\r\n")); }

    @Test public void forgedCopyLf() { copy(forged("\n")); }
    @Test public void forgedCopyCr() { copy(forged("\r")); }
    @Test public void forgedCopyCrlf() { copy(forged("\r\n")); }
    @Test public void twinCopyLf() { copy(harmless("\n")); }
    @Test public void twinCopyCr() { copy(harmless("\r")); }
    @Test public void twinCopyCrlf() { copy(harmless("\r\n")); }

    @Test public void forgedNestedLf() { nested(forged("\n")); }
    @Test public void forgedNestedCr() { nested(forged("\r")); }
    @Test public void forgedNestedCrlf() { nested(forged("\r\n")); }
    @Test public void twinNestedLf() { nested(harmless("\n")); }
    @Test public void twinNestedCr() { nested(harmless("\r")); }
    @Test public void twinNestedCrlf() { nested(harmless("\r\n")); }
}

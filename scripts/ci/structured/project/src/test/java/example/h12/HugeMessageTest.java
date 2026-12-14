package example.h12;

import org.junit.Test;

/** Messages longer than 8000 characters (the listener caps a message at 8000). */
public class HugeMessageTest {
    private static String words(int n) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; sb.length() < n; i++) sb.append("word").append(i).append(' ');
        return sb.toString();
    }

    @Test
    public void hugeTopMessage() {
        throw new AssertionError("huge-top " + words(12000));
    }

    @Test
    public void hugeCauseMessage() {
        throw new AssertionError("outer", new IllegalStateException("huge-cause " + words(12000)));
    }

    @Test
    public void hugeMultiLineMessage() {
        throw new AssertionError(words(5000) + "\n" + words(5000));
    }
}

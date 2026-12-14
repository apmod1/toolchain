package example.h12;

import org.junit.Test;

/** Which of getMessage() and toString() the XML message attribute carries is the question these answer. */
public class CustomToStringTest {
    static class OddForms extends RuntimeException {
        @Override
        public String getMessage() {
            return "message-form";
        }

        @Override
        public String toString() {
            return "ToStringForm<custom>";
        }
    }

    static class NoMessage extends RuntimeException {
        @Override
        public String getMessage() {
            return null;
        }

        @Override
        public String toString() {
            return "NoMessageForm";
        }
    }

    static class TwoLineString extends RuntimeException {
        @Override
        public String getMessage() {
            return "one line";
        }

        @Override
        public String toString() {
            return "TwoLineForm first line\nTwoLineForm second line";
        }
    }

    @Test
    public void differentForms() {
        throw new OddForms();
    }

    @Test
    public void nullMessageCustomString() {
        throw new NoMessage();
    }

    @Test
    public void multiLineToString() {
        throw new TwoLineString();
    }

    @Test
    public void customFormAsCause() {
        throw new RuntimeException("outer", new OddForms());
    }
}
